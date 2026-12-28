"""Prüfung ohne Modell für mentor-skills.

Prüft alle SKILL.md und Manifeste nach der Spec Version 1, „Billige Prüfung ohne Modell“:
Kopf, Sperrfelder der Einstiege, Plugin-Ordner mit Kopien ihrer Skills, Skripte als Kopien ihrer Quelle (beides skripte_spiegeln.py), Marketplace, fremde Marken,
Plugin-Präfixe, Testfall-Dateien ohne Skill, Rückfall-Kurzregeln bei Aufrufen von privacy und
escalation (Wortlaut in docs/agents/fallback-rules.md), Entscheidung vor Ort (ADR 0014), Skill-Katalog mit Lizenz und Prüfdatum, eine Werkzeugdatei je
Mail-Werkzeug (qnb.10), Regelwerke der Leitplanken unter guardrails/beispiele (ADR 0017: Pflichtfeld
durchsetzung, nur Regel mit warum, erzwungen mit Beispielen für Sperre und Durchlassen). Aufruf: `uv run python scripts/check.py [repo-wurzel]`. Exit 1 bei Fehlern.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parent.parent))
import lauf_datum as ld  # noqa: E402
import skripte_spiegeln  # noqa: E402
from guardrails import regelwerk  # noqa: E402

AREAS = ("base", "assistant", "coach", "guardrails", "backoffice")
ENTRIES = {"setup", "assistant", "coach", "guardrails", "backoffice"}  # ADR 0011
PLUGINS = skripte_spiegeln.PLUGINS  # Plugin -> Bereich, einzige Quelle im Spiegel-Skript (1fu)
# 5zh: Die Basis ist ein eigenes Plugin, jedes Set setzt es voraus. Lägen die Basis-Skills in jedem Set,
# zeigte Claude Code sie nach der Installation von GitHub einmal je Set (docs/research/2026-12-27-basis-skills-doppelt.md).
BASE_PLUGIN = "mentor-skills-base"

# ADR 0004 und Spec: keine fremden Marken. DiSC und DISC nur in dieser Schreibung,
# damit „disc“ als englisches Wort durchgeht.
BRANDS = [
    re.compile(r"\bDISG\b", re.IGNORECASE),
    re.compile(r"\bDiSC\b|\bDISC\b"),
    re.compile(r"\binsights?\b", re.IGNORECASE),
    re.compile(r"\bpersolog\b", re.IGNORECASE),
    re.compile(r"\b(fiery red|cool blue|earth green|sunshine yellow)\b", re.IGNORECASE),
    re.compile(r"\bsocial styles?\b", re.IGNORECASE),
    re.compile(r"\bresponsibility process\b", re.IGNORECASE),
]
PREFIX = re.compile(r"\b(" + "|".join(map(re.escape, PLUGINS)) + r"):[a-z]")


def head_text(path: Path) -> str | None:
    """Der Kopf zwischen den beiden `---`, ungeparst."""
    match = re.match(r"---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.DOTALL)
    return match.group(1) if match else None


def read_head(path: Path) -> dict | None:
    text = head_text(path)
    if text is None:
        return None
    try:
        head = yaml.safe_load(text)
    except yaml.YAMLError:
        return None
    return head if isinstance(head, dict) else None


ONE_LINE = ("name", "description")


def check_head_lines(path: Path, rel: str) -> list[str]:
    """name und description stehen je auf ihrer Kopfzeile, ganz (0iw).

    Kiro liest den Kopf zeilenweise ohne YAML: Von `description: >-` sah das Modell nur „>-“,
    Anführungszeichen sieht es mit. Darum gilt ein Wert nur, wenn die Zeile allein ihn ergibt."""
    text = head_text(path)
    head = read_head(path)
    if text is None or head is None:
        return []
    lines = text.split("\n")
    errs = []
    for key in ONE_LINE:
        if key not in head:
            continue
        own = next((line for line in lines if line.startswith(f"{key}:")), "")
        try:
            alone = yaml.safe_load(own)
        except yaml.YAMLError:
            alone = None
        if alone != {key: head[key]}:
            errs.append(f"{rel}: {key} must stay on one line, no block scalar (>-, |) or continuation line, "
                        "Kiro reads only that line (0iw)")
    return errs


def skill_dirs(root: Path) -> dict[str, list[Path]]:
    found = {}
    for area in AREAS:
        base = root / "skills" / area
        found[area] = sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []
    return found


def check_skill(folder: Path, rel: str) -> list[str]:
    errs = []
    name = folder.name
    skill_md = folder / "SKILL.md"
    if not skill_md.is_file():
        return [f"{rel}: SKILL.md missing"]
    head = read_head(skill_md)
    if head is None:
        return [f"{rel}/SKILL.md: YAML head missing or broken"]
    if head.get("name") != name:
        errs.append(f"{rel}/SKILL.md: name '{head.get('name')}' differs from folder '{name}'")
    desc = head.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errs.append(f"{rel}/SKILL.md: description missing")
    errs += check_head_lines(skill_md, f"{rel}/SKILL.md")

    openai = folder / "agents" / "openai.yaml"
    policy = {}
    if openai.is_file():
        policy = (yaml.safe_load(openai.read_text(encoding="utf-8")) or {}).get("policy") or {}
    if name in ENTRIES:
        if head.get("disable-model-invocation") is not True:
            errs.append(f"{rel}/SKILL.md: entry skill lacks disable-model-invocation: true")
        if not openai.is_file():
            errs.append(f"{rel}: entry skill lacks agents/openai.yaml")
        elif policy.get("allow_implicit_invocation") is not False:
            errs.append(f"{rel}/agents/openai.yaml: entry skill lacks allow_implicit_invocation: false")
    else:
        if "disable-model-invocation" in head:
            errs.append(f"{rel}/SKILL.md: not an entry skill but carries a lock (disable-model-invocation)")
        if "allow_implicit_invocation" in policy:
            errs.append(f"{rel}/agents/openai.yaml: not an entry skill but carries a lock (allow_implicit_invocation)")
    return errs


def check_text(root: Path) -> list[str]:
    errs = []
    paths = [p for p in (root / "skills").rglob("*") if p.is_file()] if (root / "skills").is_dir() else []
    paths += [p for p in (root / "plugins").rglob("*.json")] if (root / "plugins").is_dir() else []
    paths += [p for p in (root / ".claude-plugin").glob("*.json")]
    for path in sorted(paths):
        if path.is_symlink():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(root)
        for pattern in BRANDS:
            for m in pattern.finditer(text):
                errs.append(f"{rel}: foreign brand '{m.group(0)}' (ADR 0004)")
        for m in PREFIX.finditer(text):
            errs.append(f"{rel}: plugin prefix '{m.group(1)}:' in text, name skills without prefix")
    return errs


def check_plugins(root: Path) -> list[str]:
    """Manifeste der Plugins; ihre Skills als Kopien prüft skripte_spiegeln.plugin_abweichungen (1fu)."""
    errs = skripte_spiegeln.plugin_abweichungen(root)
    for plugin in PLUGINS:
        pdir = root / "plugins" / plugin
        manifest = pdir / ".claude-plugin" / "plugin.json"
        if not manifest.is_file():
            errs.append(f"plugins/{plugin}: .claude-plugin/plugin.json missing")
        else:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            rel = f"plugins/{plugin}/.claude-plugin/plugin.json"
            if data.get("name") != plugin:
                errs.append(f"{rel}: name '{data.get('name')}' differs from '{plugin}'")
            want = [] if plugin == BASE_PLUGIN else [BASE_PLUGIN]
            if data.get("dependencies", []) != want:
                errs.append(f"{rel}: dependencies {data.get('dependencies')} instead of {want} (5zh)")
            if "version" in data:
                errs.append(f"{rel}: field version blocks updates, leave it out so each commit counts (5zh)")
    return errs


def check_marketplace(root: Path) -> list[str]:
    path = root / ".claude-plugin" / "marketplace.json"
    if not path.is_file():
        return [".claude-plugin/marketplace.json missing"]
    data = json.loads(path.read_text(encoding="utf-8"))
    errs = []
    entries = {p.get("name"): p for p in data.get("plugins", [])}
    for plugin in PLUGINS:
        entry = entries.get(plugin)
        if entry is None:
            errs.append(f"marketplace.json: plugin {plugin} missing")
        elif entry.get("source") != f"./plugins/{plugin}":
            errs.append(f"marketplace.json: {plugin} has source '{entry.get('source')}' instead of ./plugins/{plugin} (nm6.29)")
    for name, entry in entries.items():
        if "version" in entry:
            errs.append(f"marketplace.json: {name} has field version, leave it out so each commit counts (5zh)")
    return errs


FALLBACK_DOC = Path("docs/agents/fallback-rules.md")
FALLBACK_SKILLS = ("privacy", "escalation")


def _flat(text: str) -> str:
    return " ".join(text.split())


def doc_blocks_raw(path: Path, kind: str, names) -> dict[str, str] | None:
    """Fester Blöcke in einer Doku, wie sie stehen: Codeblock nach `<!-- <kind>:<name> -->`."""
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    found = {}
    for name in names:
        m = re.search(rf"<!-- {kind}:{name}(?: [^>]*)? -->\s*```[a-z]*\n(.*?)\n```", text, re.DOTALL)
        if m:
            found[name] = m.group(1)
    return found


def doc_blocks(path: Path, kind: str, names) -> dict[str, str] | None:
    """Wortlaut fester Blöcke in einer Doku, Leerraum flach."""
    raw = doc_blocks_raw(path, kind, names)
    return None if raw is None else {name: _flat(block) for name, block in raw.items()}


def fallback_blocks(root: Path) -> dict[str, str] | None:
    """Wortlaut der Rückfall-Kurzregeln: Codeblock nach `<!-- fallback:<skill> -->`."""
    return doc_blocks(root / FALLBACK_DOC, "fallback", FALLBACK_SKILLS)


def check_fallbacks(root: Path, skills: dict[str, list[Path]]) -> list[str]:
    """Wer privacy oder escalation aufruft, trägt deren Kurzregel wörtlich (Spec, Querschnitts-Aufrufe)."""
    errs, blocks = [], None
    for area, folders in skills.items():
        for folder in folders:
            skill_md = folder / "SKILL.md"
            if not skill_md.is_file():
                continue
            text = skill_md.read_text(encoding="utf-8")
            for name in FALLBACK_SKILLS:
                if name == folder.name or not re.search(rf'Skill\s+tool\s+with\s+"{name}"', text):
                    continue
                if blocks is None:
                    blocks = fallback_blocks(root)
                if blocks is None:
                    return [f"{FALLBACK_DOC} missing, but skills/{area}/{folder.name} calls {name}"]
                if name not in blocks:
                    errs.append(f"{FALLBACK_DOC}: block <!-- fallback:{name} --> missing")
                elif blocks[name] not in _flat(text):
                    errs.append(f"skills/{area}/{folder.name}/SKILL.md: calls {name} but lacks the {name} fallback "
                                f"from {FALLBACK_DOC} word for word")
    return errs


BACKOFFICE_ENTRY = "backoffice"


def check_backoffice_privacy(root: Path, skills: dict[str, list[Path]]) -> list[str]:
    """Jeder Backoffice-Schritt liest Kundendaten: er ruft privacy, und check_fallbacks verlangt dann dessen ganzen
    Rückfall samt der Zeile zu data_kind classified. Der Einstieg, der nur zählt, trägt wenigstens diese erste Zeile
    (ADR 0014, 83b.17)."""
    errs = []
    for folder in skills.get("backoffice", []):
        skill_md = folder / "SKILL.md"
        if not skill_md.is_file():
            continue
        text = skill_md.read_text(encoding="utf-8")
        rel = f"skills/backoffice/{folder.name}/SKILL.md"
        if folder.name != BACKOFFICE_ENTRY:
            if not re.search(r'Skill\s+tool\s+with\s+"privacy"', text):
                errs.append(f"{rel}: reads customers' data but never calls the Skill tool with \"privacy\" (ADR 0014)")
            continue
        block = (doc_blocks_raw(root / FALLBACK_DOC, "fallback", ["privacy"]) or {}).get("privacy")
        if block is None:
            errs.append(f"{FALLBACK_DOC}: block <!-- fallback:privacy --> missing, but {rel} needs its first line")
        elif _flat(block.splitlines()[0]) not in _flat(text):
            errs.append(f"{rel}: lacks the line on data_kind classified from {FALLBACK_DOC} word for word")
    return errs


HANDOVER_DOC = Path("docs/agents/mail-handover.md")
# Ein Absatz, der mit **Mail:** beginnt, auch als Listenpunkt oder Zitat; er endet an einer Leerzeile.
MAIL_PARAGRAPH = re.compile(r"^[ \t]*(?:[-*+>][ \t]*)?\*\*Mail:\*\*.*?(?=\n[ \t]*\n|\Z)", re.MULTILINE | re.DOTALL)


def handover_skills(root: Path) -> tuple[list[str], list[str]]:
    """Skills, die den Absatz tragen müssen: `<!-- handover:mail skills=a,b -->` in der Doku, und Fehler.

    Ein Marker, der so nicht lesbar ist (etwa `skills=a, b`), ist ein Fehler, keine leere Liste (qnb.26)."""
    path = root / HANDOVER_DOC
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    m = re.search(r"<!-- handover:mail skills=([a-z0-9,-]+) -->", text)
    if m:
        return m.group(1).split(","), []
    bad = next((mk for mk in re.findall(r"<!--\s*handover[^>]*-->", text) if mk != "<!-- handover:mail -->"), None)
    if bad:
        return [], [f"{HANDOVER_DOC}: marker {bad!r} unreadable, write <!-- handover:mail skills=a,b --> without spaces"]
    return [], []


def check_mail_handover(root: Path, skills: dict[str, list[Path]]) -> list[str]:
    """Wer eine Mail-Bitte an mail gibt, trägt den Absatz „Mail:“ wörtlich, und es gibt keine zweite Fassung (qnb.22).

    Gesucht wird in jeder .md des Skills (qnb.26); der Absatz selbst gehört in SKILL.md."""
    names, errs = handover_skills(root)
    required, missing_doc = set(names), False
    block = (doc_blocks(root / HANDOVER_DOC, "handover", ["mail"]) or {}).get("mail")
    present = {folder.name for folders in skills.values() for folder in folders}
    for name in sorted(required - present):
        errs.append(f"{HANDOVER_DOC}: names skill {name}, which does not exist")
    for area, folders in skills.items():
        for folder in folders:
            skill_md = folder / "SKILL.md"
            if folder.name == "mail" or not skill_md.is_file():
                continue
            rel = f"skills/{area}/{folder.name}/SKILL.md"
            texts = {md: md.read_text(encoding="utf-8") for md in sorted(folder.rglob("*.md"))}
            own = MAIL_PARAGRAPH.findall(texts[skill_md])
            others = {f"skills/{area}/{folder.name}/{md.relative_to(folder).as_posix()}": MAIL_PARAGRAPH.findall(text)
                      for md, text in texts.items() if md != skill_md}
            calls = any(re.search(r'Skill\s+tool\s+with\s+"mail"', text) for text in texts.values())
            if not own and not any(others.values()) and not calls and folder.name not in required:
                continue
            if block is None and not missing_doc:
                missing_doc = True
                errs.append(f"{HANDOVER_DOC} (block <!-- handover:mail -->) missing, but {rel} hands mails to mail")
            for other, found in others.items():
                if found:
                    errs.append(f"{other}: second paragraph **Mail:**, keep only the one in SKILL.md from {HANDOVER_DOC}")
            if len(own) > 1:
                errs.append(f"{rel}: second paragraph **Mail:**, keep only the one from {HANDOVER_DOC}")
            elif not own:
                errs.append(f"{rel}: paragraph **Mail:** from {HANDOVER_DOC} missing")
            elif block is not None and _flat(own[0]) != block:
                errs.append(f"{rel}: paragraph **Mail:** differs from the handover block in {HANDOVER_DOC}")
    return errs


def _fixed_dates(value, where: str, key: str = ""):
    """(Ort, Datum) für jeden festen Tag in einem YAML-Wert; Kommentare hat YAML schon entfernt."""
    if isinstance(value, dict):
        for k, v in value.items():
            yield from _fixed_dates(v, where, str(k))
    elif isinstance(value, list):
        for v in value:
            yield from _fixed_dates(v, where, key)
    elif isinstance(value, str) and key != "plan_list_version":  # Stand der Paketliste, kein Tag
        text = ld.PLACEHOLDER.sub("", value)
        for m in [*ld.DATE.finditer(text), *ld.MONTH.finditer(text)]:
            yield where, m.group(0)


def check_cases(root: Path, skills: dict[str, list[Path]]) -> list[str]:
    """Jede Testfall-Datei gehört zu einem Skill-Ordner und nennt Tage nur relativ: {heute-31}.

    Feste Tage kippen mit dem Kalender (h9m.15). Kommentare (Herkunftsvermerke) sind frei.
    """
    names = {p.name for folders in skills.values() for p in folders}
    cases = root / "tests" / "cases"
    files = sorted(cases.glob("*.yaml")) if cases.is_dir() else []
    errs = [f"tests/cases/{f.name}: no skill folder skills/*/{f.stem}" for f in files if f.stem not in names]
    for f in files:
        data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        for case in data.get("cases") or []:
            where = f"tests/cases/{f.name}: case {case.get('id', '?') if isinstance(case, dict) else '?'}"
            for at, date in _fixed_dates(case, where):
                errs.append(f"{at}: fixed date {date}, write it relative as {{heute±n}}")
    return errs


# ADR 0014: Ob etwas datenschutzrechtlich erlaubt ist, entscheiden DSB oder GF vor Ort. Die Skills
# mit eigener Entscheidungsstelle verweisen auf den Baustein; kein Skill erteilt selbst eine Erlaubnis.
WHO_DECIDES = Path("skills/base/privacy/who-decides.md")
DECIDERS = ("ai-access", "privacy", "setup", "escalation", "stakeholder-survey", "talk-to-ai", "team-rules")
PERMISSIONS = [
    re.compile(r"\bfine for most work\b", re.IGNORECASE),
    re.compile(r"\bGDPR[- ]compliant\b(?!\?)", re.IGNORECASE),
    re.compile(r"\b(?:you|they|the user|users) may\b", re.IGNORECASE),
    re.compile(r"\b(?:darf|dürfen)\b", re.IGNORECASE),
]


def check_who_decides(root: Path, skills: dict[str, list[Path]]) -> list[str]:
    errs = []
    if (root / WHO_DECIDES).is_file():
        for area, folders in skills.items():
            for folder in folders:
                if folder.name not in DECIDERS:
                    continue
                texts = (p.read_text(encoding="utf-8") for p in folder.rglob("*.md"))
                if not any(WHO_DECIDES.name in text for text in texts):
                    errs.append(f"skills/{area}/{folder.name}: decision point without link to {WHO_DECIDES.name}")
    for area, folders in skills.items():
        for folder in folders:
            for path in sorted(folder.rglob("*.md")):
                text = path.read_text(encoding="utf-8")
                for pattern in PERMISSIONS:
                    for m in pattern.finditer(text):
                        errs.append(f"{path.relative_to(root)}: own permission '{m.group(0)}', "
                                    f"say who decides instead ({WHO_DECIDES.name})")
    return errs


CATALOG = Path("skills/base/setup/catalog.md")


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


CATALOG_SECTIONS = ("## Skills", "## Mail tools")  # Tabellen dort brauchen Licence und Checked (qnb.18)


def check_catalog(root: Path) -> list[str]:
    """Jede Zeile einer Katalog-Tabelle mit Spalten Licence und Checked trägt beides, das Datum als JJJJ-MM-TT (qnb.10).
    Direkt unter ## Skills und ## Mail tools muss jede Tabelle beide Spalten haben (qnb.18)."""
    path = root / CATALOG
    if not path.is_file():
        return []
    errs, head, section, fenced = [], None, None, False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        if not fenced and re.match(r"#{1,6} ", line):  # Unterabschnitte (### Connect per agent) sind kein Katalog
            section = line.strip()
        if not line.lstrip().startswith("|"):
            head = None
            continue
        cells = _cells(line)
        if head is None:
            head = cells
            missing = [c for c in ("Licence", "Checked") if c not in head]
            if section in CATALOG_SECTIONS and missing:
                errs.append(f"{CATALOG}: table in {section} without column {', '.join(missing)}")
            continue
        if all(set(c) <= set("-: ") for c in cells) or "Licence" not in head or "Checked" not in head:
            continue
        row = dict(zip(head, cells))
        name = cells[0]
        if not row.get("Licence"):
            errs.append(f"{CATALOG}: {name} without licence")
        checked = row.get("Checked", "")
        try:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", checked):
                raise ValueError(checked)
            dt.date.fromisoformat(checked)
        except ValueError:
            errs.append(f"{CATALOG}: {name} without check date as YYYY-MM-DD ('{row.get('Checked', '')}')")
    return errs


MAIL_SKILL = Path("skills/base/mail/SKILL.md")
MAIL_ABILITIES = ("Read", "Attachment", "Send", "Sent or not", "Store")


def check_mail_tools(root: Path) -> list[str]:
    """Jede `tool`-Wahl im Abschnitt mail von /setup hat eine Werkzeugdatei, die mail/SKILL.md verlinkt
    und die Lesen, Anhang, Senden, Versand erkennen und Ablage nennt (Spec /mail, Werkzeuge; qnb.10)."""
    setup, mail = root / "skills/base/setup/SKILL.md", root / MAIL_SKILL
    if not setup.is_file() or not mail.is_file():
        return []
    text = setup.read_text(encoding="utf-8")
    if not re.search(r"^## mail\s*$", text, re.MULTILINE):
        return []
    m = re.search(r"^## mail[ \t]*\n(?:[ \t]*\n)*[ \t]*tool: (.+)$", text, re.MULTILINE)
    if not m:
        return ["skills/base/setup/SKILL.md: section ## mail without a `tool:` line listing the mail tools"]
    text, errs = mail.read_text(encoding="utf-8"), []
    for value in (v.strip() for v in m.group(1).split("|")):
        link = re.search(rf"`{re.escape(value)}`[^\n]*?\]\((tools/[\w-]+\.md)\)", text)
        if not link:
            errs.append(f"{MAIL_SKILL}: mail tool '{value}' without a linked tool file (tools/<name>.md)")
            continue
        path = mail.parent / link.group(1)
        if not path.is_file():
            errs.append(f"skills/base/mail/{link.group(1)}: missing, linked for '{value}'")
            continue
        body = path.read_text(encoding="utf-8")
        for ability in MAIL_ABILITIES:
            if f"**{ability}:**" not in body:
                errs.append(f"skills/base/mail/{link.group(1)}: does not name **{ability}:**")
    return errs


def check_rule_sets(root: Path) -> list[str]:
    """Jedes Regelwerk unter guardrails/beispiele/ und jede Vorlage der Leitplanken-Skills muss der
    Compiler annehmen (ADR 0017). Dass die Beispiele erzwungener Regeln auch halten, belegen
    tests/test_guardrails.py und tests/test_team_rules.py."""
    errs = []
    paths = [*(root / "guardrails" / "beispiele").glob("*/rules.yaml"),
             *(root / "skills" / "guardrails").glob("*/template.yaml")]
    for path in sorted(paths):
        rel = path.relative_to(root)
        try:
            regelwerk.pruefe_datei(path)
        except regelwerk.RegelwerkFehler as fehler:
            errs += [f"{rel}: {f}" for f in fehler.fehler]
    return errs


def check(root: Path) -> list[str]:
    root = Path(root)
    skills = skill_dirs(root)
    errs = []
    for area, folders in skills.items():
        for folder in folders:
            errs += check_skill(folder, f"skills/{area}/{folder.name}")
    errs += check_plugins(root)
    errs += check_marketplace(root)
    errs += check_text(root)
    errs += check_cases(root, skills)
    errs += check_fallbacks(root, skills)
    errs += check_backoffice_privacy(root, skills)
    errs += check_who_decides(root, skills)
    errs += check_catalog(root)
    errs += check_mail_tools(root)
    errs += check_mail_handover(root, skills)
    errs += check_rule_sets(root)
    if (root / "scripts" / "skripte_spiegeln.py").is_file():  # Probe-Repos der Tests haben keine Kopien
        errs += skripte_spiegeln.abweichungen(root)
    return errs


def main(argv: list[str]) -> int:
    root = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent.parent
    errs = check(root)
    for e in errs:
        print(e)
    if errs:
        print(f"\n{len(errs)} errors.")
        return 1
    print("check: green.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
