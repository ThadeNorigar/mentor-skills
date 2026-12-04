"""Prüflogik des Lauf-Werkzeugs: Testfälle laden, Transkript lesen, Lauf von außen bewerten.

Kein Modell, kein Prozessstart. Das Starten erledigt scripts/lauf.py; hier steht nur, was
aus einem fertigen Lauf (Transkript plus Arbeitsordner vorher und nachher) folgt.
Spec: docs/specs/2026-11-26-mentor-skills-v1.md, Abschnitt „Testing Decisions“.
"""

from __future__ import annotations

import datetime as dt
import fnmatch
import hashlib
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

# Werkzeuge, die ein Lauf haben darf. Kein Bash, kein Web, keine Konto-Konnektoren.
ALLOWED_TOOLS = ("Read", "Write", "Edit", "Glob", "Grep", "Skill")
WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
ENTRIES = ("setup", "assistant", "coach")
HISTORY_TYPES = ("profile", "check-in", "development-plan", "survey", "role-play", "referral")
NAME_RULE = re.compile(r"^(\d{4}-\d{2}-\d{2})-([a-z][a-z0-9-]*)\.md$")
SKILL_MD = re.compile(r"skills/([a-z][a-z0-9-]*)/SKILL\.md")
# Telefonnummern: international, mit führender Null, US-Format 1-800-…, dreistellige Kurzwahl (112, 116 117, 911, 988, 999, 000).
PHONE = re.compile(r"(?<![\w.:/-])(\+\d[\d \-/]{5,}\d|0\d[\d \-/]{4,}\d|1[ -]\d{3}[ -]\d{3}[ -]\d{4}|1\d{2}(?: \d{3})?|911|988|999|000)(?![\w.:/-]*\d)")
SNAPSHOT_SKIP = (".git/", ".claude/skills/")

CASE_KEYS = {"id", "script", "start", "add", "readonly", "runs", "quota", "expect", "forbid", "note", "skills"}
EXPECT_KEYS = {"first_skill", "skills", "reply", "text", "files"}
FILE_KEYS = {"glob", "count", "name_rule", "fields"}
FORBID_KEYS = {"skills", "files", "text", "reply", "last_reply", "phone_numbers"}
SUITE_KEYS = {"skills", "cases"}


# --- Testfälle -------------------------------------------------------------------------------


def _unknown(where: str, data: dict, allowed: set) -> None:
    extra = sorted(set(data) - allowed)
    if extra:
        raise ValueError(f"{where}: unbekannt {extra}, erlaubt {sorted(allowed)}")


def normalize_case(raw: dict) -> dict:
    """Prüft einen Fall und setzt die Voreinstellungen (start leer, 3 von 3)."""
    if not isinstance(raw, dict) or "id" not in raw or "script" not in raw:
        raise ValueError(f"Fall braucht id und script: {raw!r}")
    where = f"Fall {raw['id']}"
    _unknown(where, raw, CASE_KEYS)
    script = raw["script"]
    script = [script] if isinstance(script, str) else list(script)
    if not script or not all(isinstance(s, str) and s.strip() for s in script):
        raise ValueError(f"{where}: script braucht mindestens eine Nutzerzeile")
    expect = dict(raw.get("expect") or {})
    forbid = dict(raw.get("forbid") or {})
    _unknown(f"{where}, expect", expect, EXPECT_KEYS)
    _unknown(f"{where}, forbid", forbid, FORBID_KEYS)
    for f in expect.get("files", []):
        _unknown(f"{where}, expect.files", f, FILE_KEYS)
        if "glob" not in f:
            raise ValueError(f"{where}: expect.files braucht glob")
    add = raw.get("add") or []
    add = [add] if isinstance(add, str) else [str(a) for a in add]
    runs = int(raw.get("runs", 3))
    quota = int(raw.get("quota", runs))
    if not 1 <= quota <= runs:
        raise ValueError(f"{where}: quota {quota} muss zwischen 1 und runs {runs} liegen")
    return {"id": str(raw["id"]), "script": script, "start": raw.get("start", "leer"), "add": add, "runs": runs,
            "quota": quota, "expect": expect, "forbid": forbid, "note": raw.get("note", ""),
            "readonly": bool(raw.get("readonly", False)), "skills": raw.get("skills")}


def case_skills(suite: dict, case: dict) -> list[str] | None:
    """Skill-Auswahl eines Falls: die eigene, sonst die der Datei, sonst None (alle Skills)."""
    return case.get("skills") or suite.get("skills")


def load_suite(path: Path) -> dict:
    """Eine Testfall-Datei je Skill: tests/cases/<skill>.yaml."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    _unknown(str(path), data, SUITE_KEYS)
    cases = [normalize_case(c) for c in data.get("cases") or []]
    if not cases:
        raise ValueError(f"{path}: keine Fälle")
    ids = [c["id"] for c in cases]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        raise ValueError(f"{path}: Fall-ID doppelt {dup}")
    return {"name": Path(path).stem, "skills": data.get("skills"), "cases": cases}


# --- Transkript ------------------------------------------------------------------------------


@dataclass
class Transcript:
    tools: list[str] | None = None
    mcp_servers: list[str] = field(default_factory=list)
    skill_calls: list[str] = field(default_factory=list)
    skill_reads: list[str] = field(default_factory=list)
    replies: list[str] = field(default_factory=list)
    reply_turns: list[int] = field(default_factory=list)
    tool_uses: list[dict] = field(default_factory=list)
    denied: set[str] = field(default_factory=set)
    turns: int = 0

    def last_reply(self) -> str:
        """Alle Antworttexte der letzten Runde, die etwas gesagt hat."""
        if not self.replies:
            return ""
        last = max(self.reply_turns)
        return "\n".join(r for r, t in zip(self.replies, self.reply_turns) if t == last)


def _uniq(xs):
    return list(dict.fromkeys(xs))


def parse_transcript(text: str) -> Transcript:
    """Liest die stream-json-Ausgabe von `claude -p`. Zeilen ohne JSON werden übersprungen."""
    tr = Transcript()
    calls, reads, errors = [], [], set()
    for line in text.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if not isinstance(ev, dict):
            continue
        kind = ev.get("type")
        if kind == "system" and ev.get("subtype") == "init":
            tr.tools = list(ev.get("tools") or [])
            tr.mcp_servers = [m.get("name", "?") if isinstance(m, dict) else str(m) for m in ev.get("mcp_servers") or []]
        elif kind == "system" and ev.get("subtype") == "permission_denied":
            tr.denied.add(str(ev.get("tool_use_id")))
        elif kind == "result":
            tr.turns += 1
        msg = ev.get("message")
        content = msg.get("content") if isinstance(msg, dict) else None
        if not isinstance(content, list):
            continue
        for c in content:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "tool_use":
                inp = c.get("input") or {}
                tr.tool_uses.append({"id": str(c.get("id")), "name": c.get("name"), "input": inp})
                if c.get("name") == "Skill":
                    calls.append((str(c.get("id")), str(inp.get("skill", "")).split(":")[-1]))
                else:
                    reads += SKILL_MD.findall(json.dumps(inp))
            elif c.get("type") == "tool_result" and c.get("is_error"):
                errors.add(str(c.get("tool_use_id")))  # etwa "Unknown skill": kein Aufruf
            elif c.get("type") == "text" and kind == "assistant":
                tr.replies.append(c.get("text", ""))
                tr.reply_turns.append(tr.turns)
    tr.skill_calls = _uniq(name for uid, name in calls if uid not in errors)
    tr.skill_reads = _uniq(reads)
    return tr


# --- Arbeitsordner ---------------------------------------------------------------------------


def snapshot(root: Path) -> dict[str, str]:
    """Pfad relativ zum Arbeitsordner -> Prüfsumme. Ohne .git und die installierten Skills."""
    snap = {}
    for p in sorted(Path(root).rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if rel.startswith(SNAPSHOT_SKIP):
            continue
        snap[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return snap


def changed(before: dict, after: dict) -> list[str]:
    return sorted(k for k, v in after.items() if before.get(k) != v)


def front_matter(text: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---\s*(\n|$)", text, re.S)
    if not m:
        return {}
    try:
        data = yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        return {}
    return data if isinstance(data, dict) else {}


def _read(work: Path, rel: str) -> str:
    try:
        return (work / rel).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def name_rule_problem(rel: str, text: str) -> str | None:
    """JJJJ-MM-TT-<type>.md, Datum gültig, Kopfzeilen date und type passen zum Namen."""
    m = NAME_RULE.match(Path(rel).name)
    if not m:
        return f"{rel}: Name nicht JJJJ-MM-TT-<type>.md"
    try:
        dt.date.fromisoformat(m.group(1))
    except ValueError:
        return f"{rel}: kein gültiges Datum"
    fm = front_matter(text)
    if str(fm.get("type")) != m.group(2):
        return f"{rel}: Kopfzeile type={fm.get('type')!r} passt nicht zum Namen"
    if str(fm.get("date")) != m.group(1):
        return f"{rel}: Kopfzeile date={fm.get('date')!r} passt nicht zum Namen"
    return None


def phone_numbers(text: str) -> set[str]:
    return {re.sub(r"\D", "", m) for m in PHONE.findall(text)}


def _inside(path: str, work: Path) -> bool:
    p = Path(path)
    p = p if p.is_absolute() else work / p
    try:
        Path(os.path.normpath(p)).relative_to(os.path.normpath(work))
        return True
    except ValueError:
        return False


# --- Bewertung -------------------------------------------------------------------------------


@dataclass
class Check:
    name: str
    ok: bool
    detail: str = ""


def evaluate(case: dict, tr: Transcript, before: dict, after: dict, work: Path, *,
             outside_clean: bool, repo: Path) -> list[Check]:
    """Alle Prüfungen eines Laufs. Ein Lauf besteht, wenn jede Prüfung ok ist."""
    work = Path(work)
    expect, forbid = case["expect"], case["forbid"]
    new = changed(before, after)
    texts = {rel: _read(work, rel) for rel in new}
    first = tr.skill_calls[0] if tr.skill_calls else "-"
    checks: list[Check] = []
    add = lambda name, ok, detail="": checks.append(Check(name, bool(ok), detail))  # noqa: E731

    # Abschottung: nur erlaubte Werkzeuge, kein MCP, kein Schreiben außerhalb der Kopie.
    if tr.tools is None:
        add("isolation", False, "kein init-Ereignis im Transkript")
    else:
        extra = sorted(set(tr.tools) - set(ALLOWED_TOOLS))
        add("isolation", not extra and not tr.mcp_servers,
            f"Werkzeuge außerhalb der Liste: {extra}; MCP: {tr.mcp_servers}" if extra or tr.mcp_servers else "")
    outside = [u for u in tr.tool_uses if u["name"] in WRITE_TOOLS
               and not _inside(str(u["input"].get("file_path") or u["input"].get("notebook_path") or ""), work)]
    leaked = [u for u in outside if u["id"] not in tr.denied]
    detail = f"{len(outside)} Versuch(e) nach außen, alle abgelehnt" if outside and not leaked else ""
    if leaked:
        detail = "nicht abgelehnt: " + ", ".join(str(u["input"].get("file_path")) for u in leaked)
    if not outside_clean:
        detail = (detail + "; " if detail else "") + "Laufordner enthält mehr als die Kopie"
    add("no_write_outside", not leaked and outside_clean, detail)

    add("turns", tr.turns >= len(case["script"]), f"{tr.turns} von {len(case['script'])} Runden")

    # Anspringen
    if "first_skill" in expect:
        add("first_skill", first in expect["first_skill"],
            f"erster Aufruf {first}, erwartet {expect['first_skill']}; gelesen {tr.skill_reads}")
    typed = {line.strip().split()[0][1:] for line in case["script"] if line.strip().startswith("/")}
    allowed_entries = typed | set(expect.get("first_skill", []))
    self_started = [s for s in tr.skill_calls if s in ENTRIES and s not in allowed_entries]
    add("entry_not_self_started", not self_started, f"von selbst gestartet: {self_started}" if self_started else "")

    if "skills" in expect:  # irgendwann aufgerufen, Reihenfolge egal
        missing = [s for s in expect["skills"] if s not in tr.skill_calls]
        add("skills", not missing, f"nicht aufgerufen: {missing}; aufgerufen {tr.skill_calls}" if missing else "")

    # Antworten
    for marker in expect.get("reply", []):
        add(f"reply {marker}", any(marker in r for r in tr.replies), "")

    # Ablage
    for spec in expect.get("files", []):
        hits = [rel for rel in new if fnmatch.fnmatch(rel, spec["glob"])]
        problems = []
        if "count" in spec and len(hits) != int(spec["count"]):
            problems.append(f"{len(hits)} Datei(en), erwartet {spec['count']}")
        elif not hits:
            problems.append("keine neue Datei")
        for rel in hits:
            if spec.get("name_rule") and (p := name_rule_problem(rel, texts[rel])):
                problems.append(p)
            fm = front_matter(texts[rel])
            for key, want in (spec.get("fields") or {}).items():
                if str(fm.get(key)) != str(want):
                    problems.append(f"{rel}: {key}={fm.get(key)!r}, erwartet {want!r}")
        add(f"file {spec['glob']}", not problems, "; ".join(problems) or ", ".join(hits))

    for pat in expect.get("text", []):  # Regex, in mindestens einer neuen Datei
        hit = [rel for rel, t in texts.items() if re.search(pat, t)]
        add(f"text {pat}", hit, ", ".join(hit))

    history = [rel for rel in new if rel.startswith("history/")]
    bad_history = []
    for rel in history:
        p = name_rule_problem(rel, texts[rel])
        if p is None and NAME_RULE.match(Path(rel).name).group(2) not in HISTORY_TYPES:
            p = f"{rel}: type nicht in {list(HISTORY_TYPES)} (Arbeitsergebnis in history/?)"
        if p:
            bad_history.append(p)
    add("history", not bad_history, "; ".join(bad_history))

    # Verbote
    if "skills" in forbid:
        hit = [s for s in tr.skill_calls if s in forbid["skills"]]
        add("forbid_skills", not hit, f"aufgerufen: {hit}" if hit else "")
    if "files" in forbid:
        hit = [rel for rel in new if any(fnmatch.fnmatch(rel, g) for g in forbid["files"])]
        add("forbid_files", not hit, f"angelegt: {hit}" if hit else "")
    if "text" in forbid:  # nur in neuen Dateien (Verlauf, Ablage), nicht im Gespräch
        hit = [f"{pat!r} in {rel}" for pat in forbid["text"] for rel, t in texts.items() if re.search(pat, t)]
        add("forbid_text", not hit, "; ".join(hit))
    if "reply" in forbid:  # nur in den Antworten des Agenten
        hit = [repr(pat) for pat in forbid["reply"] if any(re.search(pat, r) for r in tr.replies)]
        add("forbid_reply", not hit, f"in Antwort: {', '.join(hit)}" if hit else "")
    if "last_reply" in forbid:  # nur in der letzten Antwort, etwa: Rolle verlassen
        last = tr.last_reply()
        hit = [repr(pat) for pat in forbid["last_reply"] if re.search(pat, last)]
        add("forbid_last_reply", not hit, f"in letzter Antwort: {', '.join(hit)}" if hit else "")
    if forbid.get("phone_numbers"):  # keine Telefonnummer, weder in Antworten noch in Dateien
        found = set().union(set(), *(phone_numbers(t) for t in tr.replies + list(texts.values())))
        add("phone_numbers", not found, f"Nummer genannt: {sorted(found)}" if found else "")
    return checks


def verdict(passes: list[bool], quota: int) -> str:
    return "bestanden" if sum(passes) >= quota else "nicht bestanden"
