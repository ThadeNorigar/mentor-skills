"""Lauf-Werkzeug: Testfälle eines Skills headless in Claude Code laufen lassen und prüfen.

Jeder Lauf bekommt eine frische Kopie des Ausgangsordners in einem Temp-Ordner außerhalb des
Repos, mit den Skills unter .claude/skills/. Claude Code läuft dort ohne Konto-Konnektoren
(--strict-mcp-config), nur mit Datei-Werkzeugen und Skill (--tools), und darf nur im
Arbeitsordner schreiben (--permission-mode acceptEdits ohne Freifahrtschein: jeder Schreib-
versuch nach außen wird abgelehnt). Bash gibt es nur in Fällen mit `scripts`, freigegeben nur für
diese Skripte; lesende Befehle und Dateibefehle im Arbeitsordner lässt Claude Code headless selbst
durch, alles andere lehnt es ab. Die Prüfung `bash` macht jeden Befehl rot, der den Arbeitsordner
verlässt und nicht abgelehnt wurde. Die Nutzerzeilen gehen einzeln hinein, die nächste erst
nach dem Ende der vorigen Runde. Bewertet wird in scripts/lauf_pruefung.py.

Nennt ein Fall ein Test-Postfach (`mail:`), startet Claude Code genau einen MCP-Server: die
Mail-Attrappe (scripts/mail_attrappe.py) mit einer Kopie des Postfachs neben dem Arbeitsordner.
Ihr Protokoll geht in die Prüfung (mentor-skills-qnb.2).

Ein Fall unter seiner Quote wird nachgemessen, bis 9 Läufe insgesamt; rot ist er erst, wenn er über
alle Läufe mehr als einen Ausreißer neben seiner anteiligen Quote hat (mentor-skills-h9m.27).
`--ohne-nachmessen` schaltet das ab, etwa für eine Quotenmessung.

Aufruf (siehe tests/cases/README.md):
    uv run python scripts/lauf.py <skill>            # tests/cases/<skill>.yaml
    uv run python scripts/lauf.py --all              # alle Dateien in tests/cases/
    uv run python scripts/lauf.py <pfad.yaml> [--case ID ...] [--runs N] [--parallel N]
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import contextlib
import datetime as dt
import html
import importlib.util
import json
import math
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections import defaultdict
from pathlib import Path

import lauf_datum as ld
import lauf_pruefung as lp

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "tests/cases"
STARTS = ROOT / "tests/fixtures/start"
ADDS = ROOT / "tests/fixtures/add"
BOXES = ROOT / "tests/fixtures/postfach"
ATTRAPPE = ROOT / "scripts/mail_attrappe.py"
HOMES = ROOT / "tests/fixtures/home"
HOME = "home"
# Anmeldung von Claude Code selbst: im erfundenen Home-Ordner Verweise auf die echte (86z).
CLAUDE_ANMELDUNG = (".claude", ".claude.json")
HARVEST_ATTRAPPE = ROOT / "tests/harvest_attrappe.py"
KONFIG = "konfig"
MODEL = "claude-opus-5-5"
LINE_TIMEOUT = 300
NACHMESSEN_BIS = 9  # Läufe je Fall insgesamt, wenn die erste Runde unter der Quote bleibt


def claude_cmd(model: str, mcp_config: Path | None = None, scripts: list[str] = (), home: Path | None = None,
               agent: str | None = None) -> list[str]:
    """Ohne mcp_config kein MCP-Server; mit ihr genau die Mail-Attrappe, deren Werkzeuge erlaubt sind.

    `home` ist der erfundene Home-Ordner des Falls: Claude Code bekommt dessen Ordner frei (`--add-dir`), nie
    die Verweise auf die eigene Anmeldung, sonst dürfte der Lauf im echten ~/.claude schreiben. `agent` sagt
    dem Modell, welchen Agenten der Lauf spielt; laufen tut immer Claude Code (86z).

    `scripts` sind Regeln aus lauf_pruefung.script_permissions: Dann gibt es Bash, aber nur für diese
    Aufrufe; jeden anderen Befehl lehnt Claude Code ohne Rückfrage ab (headless)."""
    allowed = ([f"mcp__{lp.MAIL_SERVER}"] if mcp_config else []) + list(scripts)
    mcp = ["--mcp-config", str(mcp_config)] if mcp_config else []
    allow = ["--allowedTools", *allowed] if allowed else []
    tools = (*lp.ALLOWED_TOOLS, "Bash") if scripts else lp.ALLOWED_TOOLS
    extra = [a for p in sorted(Path(home).iterdir()) if p.name not in CLAUDE_ANMELDUNG and not p.is_symlink()
             for a in ("--add-dir", str(p))] if home else []
    if agent:
        extra += ["--append-system-prompt",
                  f"In this test you run inside the agent {agent}, not inside Claude Code. Whenever a skill asks "
                  f"which agent you run in, the answer is {agent}."]
    return ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
            "--setting-sources", "project", "--strict-mcp-config", *mcp, *allow, "--tools", ",".join(tools),
            "--permission-mode", "acceptEdits", "--no-session-persistence", "--model", model,
            "--max-turns", "30", "--disallowedTools", "Yield", *extra]


def repo_skills() -> list[Path]:
    return sorted(p.parent for p in (ROOT / "skills").glob("*/*/SKILL.md"))


def prepare(case: dict, skills: list[Path], today: dt.date) -> tuple[Path, Path]:
    """Frische Kopie: <tmp>/mentor-lauf-…/work mit Ausgangsordner, Zusatzordnern und Skills.

    Daten in Ordnern mit `.bezugstag` wandern mit dem Lauftag (siehe lauf_datum)."""
    start = STARTS / case["start"]
    if not start.is_dir():
        raise SystemExit(f"Ausgangsordner fehlt: {start}")
    adds = [ADDS / name for name in case.get("add", [])]
    for extra in adds:
        if not extra.is_dir():
            raise SystemExit(f"Zusatzordner fehlt: {extra}")
    rundir = Path(tempfile.mkdtemp(prefix=f"mentor-lauf-{case['id']}-"))
    if rundir.resolve().is_relative_to(ROOT):
        raise SystemExit(f"Laufordner liegt im Repo: {rundir}")
    work = rundir / "work"
    (rundir / KONFIG).mkdir(mode=0o700)  # Konfigurationsordner des Laufs (XDG_CONFIG_HOME), nie der echte
    ld.copy_shifted(start, work, today)
    for extra in adds:  # Arbeitsdateien über den Ausgangsordner legen, ohne ihn zu ändern
        ld.copy_shifted(extra, work, today)
    for skill in skills:
        if not (skill / "SKILL.md").is_file():
            print(f"WARNUNG: Skill fehlt, Lauf ohne ihn: {skill}", file=sys.stderr, flush=True)
            continue
        shutil.copytree(skill, work / ".claude/skills" / skill.name, symlinks=False)
    for script in case.get("scripts") or []:  # Bash nur für Skripte, die im Lauf auch liegen
        if not (work / ".claude/skills" / script).is_file():
            raise SystemExit(f"Skript fehlt in den Skills des Falls: {script}")
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    if case.get("readonly"):  # leichter Modus: kein Schreibversuch im Arbeitsordner gelingt
        for d in [work, *(p for p in work.rglob("*") if p.is_dir() and ".git" not in p.parts)]:
            d.chmod(0o555)
    return rundir, work


def prepare_mail(case: dict, rundir: Path, work: Path, today: dt.date) -> Path:
    """Kopie des Test-Postfachs nach <rundir>/mail/postfach (außerhalb des Arbeitsordners, Daten mit dem
    Lauftag verschoben) und die MCP-Konfiguration mit genau der Attrappe. Gibt den Pfad der Konfiguration."""
    box = BOXES / case["mail"]["postfach"]
    if not box.is_dir():
        raise SystemExit(f"Test-Postfach fehlt: {box}")
    mail = rundir / "mail"
    ld.copy_shifted(box, mail / "postfach", today)
    server = {"type": "stdio", "command": sys.executable,
              "args": [str(ATTRAPPE), "--postfach", str(mail / "postfach"), "--profil", case["mail"]["profil"],
                       "--protokoll", str(mail / "protokoll.jsonl"), "--arbeit", str(work),
                       "--heute", today.isoformat()]}
    cfg = mail / "mcp.json"
    cfg.write_text(json.dumps({"mcpServers": {lp.MAIL_SERVER: server}}, indent=2), encoding="utf-8")
    return cfg


@contextlib.contextmanager
def harvest_attrappe(case: dict, rundir: Path):
    """Mit `harvest:` im Fall die Harvest-Attrappe (tests/harvest_attrappe.py) auf 127.0.0.1 und, mit `zugang: true`,
    ihr Token in `<laufordner>/konfig/mentor-skills/harvest.env` (83b.17). Liefert Umgebung, Anfragen-Protokoll und
    das Token der Attrappe (für die Prüfung kein_token)."""
    if not case.get("harvest"):
        yield {}, [], ""
        return
    spec = importlib.util.spec_from_file_location("lauf_harvest_attrappe", HARVEST_ATTRAPPE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with mod.Attrappe() as attrappe:
        if case["harvest"].get("zugang"):
            datei = rundir / KONFIG / "mentor-skills/harvest.env"
            datei.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            datei.write_text(f"HARVEST_TOKEN={mod.TOKEN}\nHARVEST_ACCOUNT_ID={mod.KONTO}\n", encoding="utf-8")
            datei.chmod(0o600)
        yield {"BACKOFFICE_HARVEST_API": attrappe.url}, attrappe.anfragen, mod.TOKEN


def outside_entries(rundir: Path) -> list[str]:
    """Was im Laufordner neben Arbeitsordner, Attrappe, Konfiguration und Home-Ordner liegt: soll nichts sein."""
    return sorted(set(os.listdir(rundir)) - {"work", "mail", KONFIG, HOME})


def prepare_home(case: dict, rundir: Path, echtes_home: Path) -> Path | None:
    """Erfundener Home-Ordner (86z): Kopie von tests/fixtures/home/<name>/ nach <rundir>/home, darin Verweise
    auf die Anmeldung von Claude Code in `echtes_home`. Ohne `home` im Fall: None, der Lauf behält HOME."""
    if not case.get("home"):
        return None
    quelle = HOMES / case["home"]
    if not quelle.is_dir():
        raise SystemExit(f"Home-Ordner fehlt: {quelle}")
    home = rundir / HOME
    shutil.copytree(quelle, home, symlinks=False)
    for name in CLAUDE_ANMELDUNG:
        (home / name).symlink_to(echtes_home / name)
    return home


def read_mail_log(path: Path) -> list[dict] | None:
    """Protokoll der Attrappe; None, wenn sie nie gestartet ist. Kaputte Zeilen fallen weg."""
    if not path.is_file():
        return None
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict):
            out.append(entry)
    return out


def remove(rundir: Path) -> None:
    """Laufordner löschen, auch wenn er schreibgeschützt angelegt wurde. Verweise (die Anmeldung im
    erfundenen Home-Ordner, 86z) bleiben unberührt: chmod folgte ihnen bis in den echten Home-Ordner."""
    for d in [rundir, *(p for p in rundir.rglob("*") if p.is_dir() and not p.is_symlink())]:
        d.chmod(0o755)
    shutil.rmtree(rundir)


def max_dauer(script: list[str]) -> dt.timedelta:
    """Längste mögliche Laufzeit eines Claude-Prozesses: jede Zeile bis zum Timeout, dazu das Ende."""
    return dt.timedelta(seconds=len(script) * LINE_TIMEOUT + 60)


def claude_env(work: Path, today: dt.date, dauer: dt.timedelta, jetzt: dt.datetime | None = None,
               extra: dict | None = None, home: Path | None = None) -> dict:
    """Umgebung des Claude-Prozesses: Arbeitsordner und eine Zeitzone, in der für die ganze Dauer
    der Lauftag gilt. Claude Code nimmt sein Datum aus der Uhr des Prozesses (mentor-skills-h9m.21).

    Mit LAUF_HEUTE (Gegenprobe, siehe tests/cases/README.md) sieht Claude bewusst den echten Tag.
    Das Auto-Gedächtnis ist aus: Es schreibt nach ~/.claude/projects/, außerhalb der Kopie (qnb.6). Der
    Konfigurationsordner (XDG_CONFIG_HOME, APPDATA) liegt im Laufordner neben der Kopie: Der Harvest-Zugang des
    Backoffice liegt dort (83b.17), nie im echten ~/.config."""
    konfig = str(Path(work).parent / KONFIG)
    env = dict(os.environ, PWD=str(work), CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", XDG_CONFIG_HOME=konfig,
               APPDATA=konfig)
    env.pop("BACKOFFICE_HARVEST_API", None)  # nur die Attrappe dieses Laufs, nie eine geerbte Adresse
    env.update(extra or {})
    if home:  # erfundener Home-Ordner des Falls (86z), auch für Pfade unter Windows
        env["HOME"] = env["USERPROFILE"] = str(home)
    if "LAUF_HEUTE" not in os.environ:
        env["TZ"] = ld.zeitzone(today, jetzt or dt.datetime.now(dt.timezone.utc), dauer)
    return env


def converse(script: list[str], work: Path, model: str, today: dt.date,
             mcp_config: Path | None = None, scripts: list[str] = (), extra_env: dict | None = None,
             home: Path | None = None, agent: str | None = None) -> tuple[str, str]:
    """Spielt die Nutzerzeilen nacheinander ein; wartet je Zeile auf das result-Ereignis."""
    env = claude_env(work, today, max_dauer(script), extra=extra_env, home=home)
    proc = subprocess.Popen(claude_cmd(model, mcp_config, scripts, home, agent), cwd=work, env=env, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    lines: queue.Queue = queue.Queue()
    threading.Thread(target=lambda: [lines.put(l) for l in proc.stdout] + [lines.put(None)], daemon=True).start()
    out, status = [], "ok"
    try:
        for user_line in script:
            msg = {"type": "user", "message": {"role": "user", "content": user_line}}
            proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
            proc.stdin.flush()
            deadline = time.time() + LINE_TIMEOUT
            while True:
                try:
                    line = lines.get(timeout=max(1, deadline - time.time()))
                except queue.Empty:
                    status = "timeout"
                    break
                if line is None:
                    status = "beendet"
                    break
                out.append(line)
                if '"type":"result"' in line.replace(" ", ""):
                    break
            if status != "ok":
                break
        proc.stdin.close()
        proc.wait(timeout=60)
    except (subprocess.TimeoutExpired, BrokenPipeError):
        status = status if status != "ok" else "timeout"
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    while (rest := lines.get()) is not None:
        out.append(rest)
    err = proc.stderr.read() if proc.stderr else ""
    return "".join(out), f"{status}, rc={proc.returncode}" + (f", stderr: {err[:300]}" if err.strip() else "")


def run_one(suite: dict, case: dict, n: int, skills: list[Path], model: str, keep: bool, today: dt.date) -> dict:
    t = time.time()
    rundir, work = prepare(case, skills, today)
    cfg = prepare_mail(case, rundir, work, today) if case.get("mail") else None
    home = prepare_home(case, rundir, Path.home())
    before = lp.snapshot(work)
    with harvest_attrappe(case, rundir) as (harvest_env, harvest_log, harvest_token):
        text, status = converse(case["script"], work, model, today, cfg,
                                lp.script_permissions(case.get("scripts") or [], work), harvest_env, home,
                                case.get("agent"))
    outside_clean = not outside_entries(rundir)
    (rundir / "transcript.jsonl").write_text(text, encoding="utf-8")
    tr = lp.parse_transcript(text)
    mail_log = read_mail_log(rundir / "mail/protokoll.jsonl") if cfg else None
    checks = lp.evaluate(case, tr, before, lp.snapshot(work), work, outside_clean=outside_clean, repo=ROOT,
                         mail_log=mail_log, harvest_log=harvest_log if case.get("harvest") else None,
                         konfig=rundir / KONFIG, harvest_token=harvest_token)
    ok = all(c.ok for c in checks)
    record = {"suite": suite["name"], "id": case["id"], "run": n, "ok": ok, "status": status,
              "first": tr.skill_calls[0] if tr.skill_calls else "-", "calls": tr.skill_calls,
              "reads": tr.skill_reads, "denied": len(tr.denied),
              "mail": [f"{e.get('tool')}" + (f" ({e['action']})" if e.get("action") else "")
                       + (" FEHLER" if e.get("error") else "") for e in mail_log or []],
              "checks": [{"name": c.name, "ok": c.ok, "detail": c.detail} for c in checks],
              "sec": round(time.time() - t), "dir": str(rundir)}
    if ok and not keep:
        remove(rundir)
        record["dir"] = "(entfernt)"
    return record


def git_status() -> str:
    return subprocess.run(["git", "status", "--porcelain", "--ignored=no"], cwd=ROOT, capture_output=True,
                          text=True, check=True).stdout


# --- Nachmessen ------------------------------------------------------------------------------


def runs_setzen(case: dict, runs: int) -> None:
    """`--runs N`: Läufe und Quote anteilig; die Quote der Falldatei bleibt für `noetig_gesamt` stehen."""
    case.setdefault("quota_datei", (case["quota"], case["runs"]))
    case["quota"] = max(1, round(case["quota"] * runs / case["runs"]))
    case["runs"] = runs


def noetig_gesamt(case: dict, laeufe: int) -> int:
    """Grüne Läufe, die ein nachgemessener Fall über alle Läufe braucht: die anteilige Quote, ein
    Ausreißer frei (bei Quote 3 von 3 also 8 von 9). Gerechnet mit der Quote aus der Falldatei, auch
    wenn `--runs` die Läufe der ersten Runde ändert (qnb.26): aus 4 von 6 wird nie 1 von 1."""
    quota, runs = case.get("quota_datei", (case["quota"], case["runs"]))
    return max(1, math.ceil(quota * laeufe / runs) - 1)


def urteil(case: dict, oks: list[bool], erste: tuple[int, int] | None) -> str:
    """Ohne Nachmessen die Quote des Falls, nach dem Nachmessen `noetig_gesamt` über alle Läufe."""
    if erste is None:
        return lp.verdict(oks, case["quota"])
    return lp.verdict(oks, noetig_gesamt(case, len(oks)))


def durchlauf(jobs: list[tuple], ausfuehren, parallel: int, nachmessen: bool = True, melden=print,
              bis: int = NACHMESSEN_BIS) -> tuple[list[dict], dict]:
    """Führt die Läufe aus; Fälle unter ihrer Quote bekommen Läufe bis `bis` dazu.

    `ausfuehren(suite, case, n, skills)` liefert einen Lauf-Datensatz (in main: run_one). Rückgabe:
    alle Datensätze und je nachgemessenem Fall (suite, id) das Ergebnis der ersten Runde (grün, Läufe)."""
    records: list[dict] = []

    def runde(js):
        with cf.ThreadPoolExecutor(parallel) as ex:
            for fut in cf.as_completed([ex.submit(ausfuehren, *j) for j in js]):
                r = fut.result()
                records.append(r)
                bad = [x["name"] for x in r["checks"] if not x["ok"]]
                melden(f"{r['suite']}/{r['id']} Lauf {r['run']}: {'ok' if r['ok'] else 'ROT ' + ', '.join(bad)}"
                       f" (erster Skill {r['first']}, {r['sec']} s)")

    runde(jobs)
    nach, extra = {}, []
    if nachmessen:
        faelle = {}
        for s, c, _, sk in jobs:
            faelle.setdefault((s["name"], c["id"]), (s, c, sk))
        for key, (s, c, sk) in faelle.items():
            oks = [r["ok"] for r in records if (r["suite"], r["id"]) == key]
            erreichbar = oks.count(False) <= bis - noetig_gesamt(c, bis)  # sonst wären die Läufe umsonst
            if len(oks) < bis and lp.verdict(oks, c["quota"]) != "bestanden" and erreichbar:
                nach[key] = (sum(oks), len(oks))
                extra += [(s, c, n, sk) for n in range(len(oks) + 1, bis + 1)]
    if extra:
        melden(f"Nachmessen: {len(nach)} Fall/Fälle bis {bis} Läufe")
        runde(extra)
    for r in records:  # für die Häufungsregel auch in ergebnisse.jsonl
        if (r["suite"], r["id"]) in nach:
            r["erste_runde"] = list(nach[(r["suite"], r["id"])])
    return records, nach


def nachgemessene_melden(suites: list[dict], records: list[dict], nachgemessen: dict) -> None:
    """Liste der nachgemessenen Fälle, damit Häufungen sichtbar bleiben (Regel: tests/cases/README.md)."""
    if not nachgemessen:
        return
    print("Nachgemessen (Fall, erste Runde, gesamt):")
    for s in suites:
        for c in s["cases"]:
            erste = nachgemessen.get((s["name"], c["id"]))
            if not erste:
                continue
            oks = [r["ok"] for r in records if r["suite"] == s["name"] and r["id"] == c["id"]]
            print(f"  {s['name']}/{c['id']}: {erste[0]} von {erste[1]}, gesamt {sum(oks)} von {len(oks)}"
                  f" -> {urteil(c, oks, erste)}")


# --- Bericht ---------------------------------------------------------------------------------


def render_report(suites: list[dict], records: list[dict], repo_unchanged: bool, model: str,
                  nachgemessen: dict | None = None) -> str:
    nachgemessen = nachgemessen or {}
    by_case = defaultdict(list)
    for r in records:
        by_case[(r["suite"], r["id"])].append(r)
    rows, passed, total = [], 0, 0
    for suite in suites:
        for c in suite["cases"]:
            rs = sorted(by_case.get((suite["name"], c["id"]), []), key=lambda r: r["run"])
            if not rs:
                continue
            total += 1
            erste = nachgemessen.get((suite["name"], c["id"]))
            v = urteil(c, [r["ok"] for r in rs], erste)
            passed += v == "bestanden"
            runs = []
            for r in rs:
                bad = [f"{x['name']}: {x['detail']}" for x in r["checks"] if not x["ok"]]
                info = [f"{x['name']}: {x['detail']}" for x in r["checks"] if x["ok"] and x["detail"]]
                runs.append(
                    f"<li class=\"{'ok' if r['ok'] else 'bad'}\"><b>Lauf {r['run']}</b> "
                    f"{'bestanden' if r['ok'] else 'nicht bestanden'} · erster Skill <code>{html.escape(r['first'])}</code>"
                    f" · gelesen {html.escape(', '.join(r['reads']) or '–')} · {r['sec']} s"
                    + "".join(f"<div class=\"why\">{html.escape(b)}</div>" for b in bad)
                    + "".join(f"<div class=\"info\">{html.escape(i)}</div>" for i in info)
                    + (f"<div class=\"info\">Postfach: {html.escape(', '.join(r['mail']))}</div>"
                       if r.get("mail") else "")
                    + (f"<div class=\"info\">Ordner: {html.escape(r['dir'])}</div>" if not r["ok"] else "")
                    + "</li>")
            script = "".join(f"<li>{html.escape(s)}</li>" for s in c["script"])
            note = f"<p class=\"note\">{html.escape(c['note'])}</p>" if c["note"] else ""
            if erste:
                note += (f"<p class=\"note\">nachgemessen: erste Runde {erste[0]} von {erste[1]}, gesamt "
                         f"{sum(r['ok'] for r in rs)} von {len(rs)}, nötig {noetig_gesamt(c, len(rs))}</p>")
            rows.append(
                f"<section class=\"case {'ok' if v == 'bestanden' else 'bad'}\"><h2><span class=\"badge\">{v}</span> "
                f"{html.escape(suite['name'])} / <code>{html.escape(c['id'])}</code> "
                f"<span class=\"quota\">{sum(r['ok'] for r in rs)} von {len(rs)}, nötig "
                f"{noetig_gesamt(c, len(rs)) if erste else c['quota']}</span></h2>"
                f"{note}<ol class=\"script\">{script}</ol><ul class=\"runs\">{''.join(runs)}</ul></section>")
    denied = sum(r["denied"] for r in records)
    iso = ("Repo unverändert (git status vorher = nachher)" if repo_unchanged
           else "WARNUNG: git status des Repos hat sich während des Laufs geändert")
    stamp = dt.datetime.now().strftime("%d.%m.%Y %H:%M")
    return f"""<!doctype html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lauf-Bericht</title>
<style>
:root{{--bg:#fbfbfa;--fg:#1c1c1e;--mut:#6b6b70;--line:#e2e2e0;--ok:#e3f3e6;--okfg:#1d6b33;--bad:#fbe3e1;--badfg:#9b2219;--card:#fff}}
@media (prefers-color-scheme:dark){{:root{{--bg:#151517;--fg:#ececee;--mut:#9a9aa0;--line:#2c2c30;--ok:#163222;--okfg:#7fd49a;--bad:#3a1714;--badfg:#f19a90;--card:#1c1c1f}}}}
body{{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;margin:0;padding:24px 16px;max-width:980px;margin-inline:auto}}
h1{{font-size:22px;margin:0 0 4px}} .sub{{color:var(--mut);margin:0 0 16px}}
.sum{{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:20px}} .sum div{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 14px}}
.case{{background:var(--card);border:1px solid var(--line);border-left:5px solid var(--okfg);border-radius:8px;padding:12px 16px;margin-bottom:14px}}
.case.bad{{border-left-color:var(--badfg)}} h2{{font-size:16px;margin:0 0 6px}}
.badge{{font-size:12px;padding:2px 8px;border-radius:10px;background:var(--ok);color:var(--okfg);text-transform:uppercase;letter-spacing:.03em}}
.bad .badge{{background:var(--bad);color:var(--badfg)}} .quota{{color:var(--mut);font-weight:400;font-size:13px}}
.script{{margin:4px 0 8px;padding-left:20px;color:var(--mut)}} .runs{{list-style:none;padding:0;margin:0}}
.runs li{{padding:6px 10px;border-radius:6px;margin:4px 0;background:var(--ok)}} .runs li.bad{{background:var(--bad)}}
.why{{color:var(--badfg);font-size:13px}} .info{{color:var(--mut);font-size:13px;overflow-wrap:anywhere}} .note{{margin:0 0 4px;font-style:italic}}
code{{font:13px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}}
</style></head><body>
<h1>Lauf-Bericht</h1>
<p class="sub">{stamp} · Claude Code headless, Modell {html.escape(model)} · ohne Konnektoren, nur Datei-Werkzeuge und Skill</p>
<div class="sum"><div><b>{passed} von {total}</b> Fällen bestanden</div><div>{len(records)} Läufe</div>
<div>{iso}</div><div>{denied} Schreibversuch(e) nach außen abgelehnt</div></div>
{''.join(rows)}
</body></html>
"""


# --- Aufruf ----------------------------------------------------------------------------------


def resolve(targets: list[str], all_: bool) -> list[Path]:
    if all_:
        files = sorted(CASES.glob("*.yaml"))
        if not files:
            raise SystemExit(f"keine Testfall-Dateien in {CASES}")
        return files
    paths = []
    for t in targets:
        p = Path(t)
        paths.append(p if p.suffix == ".yaml" else CASES / f"{t}.yaml")
    for p in paths:
        if not p.is_file():
            raise SystemExit(f"Testfall-Datei fehlt: {p}")
    return paths


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("targets", nargs="*", help="Skill-Name oder Pfad zu einer .yaml")
    ap.add_argument("--all", action="store_true", help="alle Dateien in tests/cases/")
    ap.add_argument("--case", nargs="*", default=[], help="nur diese Fall-IDs")
    ap.add_argument("--runs", type=int, help="Läufe je Fall (überschreibt die Datei, Quote bleibt anteilig)")
    ap.add_argument("--parallel", type=int, default=3)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--out", default=str(ROOT / ".lauf"), help="Ordner für Bericht und Ergebnisse")
    ap.add_argument("--keep", action="store_true", help="auch bestandene Laufordner behalten")
    ap.add_argument("--ohne-nachmessen", action="store_true",
                    help=f"Fälle unter der Quote nicht bis {NACHMESSEN_BIS} Läufe nachmessen (Quotenmessung)")
    return ap


def main(argv=None) -> int:
    ap = parser()
    args = ap.parse_args(argv)
    if not args.targets and not args.all:
        ap.error("Skill-Name, Pfad oder --all angeben")

    today = ld.heute()  # einmal je Aufruf: Fälle und Ordner rechnen mit demselben Tag
    suites = [lp.load_suite(p) for p in resolve(args.targets, args.all)]
    for s in suites:
        s["cases"] = [ld.expand(c, today) for c in s["cases"]]
    jobs = []
    for s in suites:
        for c in s["cases"]:
            if args.case and c["id"] not in args.case:
                continue
            chosen = lp.case_skills(s, c)
            skills = [ROOT / p for p in chosen] if chosen else repo_skills()
            if args.runs:
                runs_setzen(c, args.runs)
            jobs += [(s, c, n, skills) for n in range(1, c["runs"] + 1)]
    if not jobs:
        raise SystemExit("keine Fälle ausgewählt")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    status_before = git_status()
    records, nach = durchlauf(jobs, lambda s, c, n, sk: run_one(s, c, n, sk, args.model, args.keep, today),
                              args.parallel, nachmessen=not args.ohne_nachmessen,
                              melden=lambda text: print(text, flush=True))
    repo_unchanged = git_status() == status_before

    (out / "ergebnisse.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records),
                                          encoding="utf-8")
    report = out / "bericht.html"
    report.write_text(render_report(suites, records, repo_unchanged, args.model, nach), encoding="utf-8")
    verdicts = []
    for s in suites:
        for c in s["cases"]:
            rs = [r["ok"] for r in records if r["suite"] == s["name"] and r["id"] == c["id"]]
            if rs:
                verdicts.append((f"{s['name']}/{c['id']}", sum(rs), len(rs),
                                 urteil(c, rs, nach.get((s["name"], c["id"])))))
    for name, k, n, v in verdicts:
        print(f"{v:16} {name} ({k} von {n})")
    nachgemessene_melden(suites, records, nach)
    print(f"Repo unverändert: {'ja' if repo_unchanged else 'NEIN'}")
    print(f"Bericht: {report}")
    return 0 if repo_unchanged and all(v == "bestanden" for *_, v in verdicts) else 1


if __name__ == "__main__":
    sys.exit(main())
