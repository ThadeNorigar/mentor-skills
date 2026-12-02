"""Prüfung ohne Modell für mentor-skills.

Prüft alle SKILL.md und Manifeste nach der Spec Version 1, „Billige Prüfung ohne Modell“:
Kopf, Sperrfelder der Einstiege, Plugin-Ordner mit Symlinks, Marketplace, fremde Marken,
Plugin-Präfixe, Testfall-Dateien ohne Skill, Rückfall-Kurzregeln bei Aufrufen von privacy und
escalation (Wortlaut in docs/agents/fallback-rules.md). Aufruf: `uv run python scripts/check.py [repo-wurzel]`. Exit 1 bei Fehlern.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

AREAS = ("base", "assistant", "coach")
ENTRIES = {"setup", "assistant", "coach"}
PLUGINS = {"mentor-skills-assistant": "assistant", "mentor-skills-coach": "coach"}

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


def read_head(path: Path) -> dict | None:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        return None
    try:
        head = yaml.safe_load(match.group(1))
    except yaml.YAMLError:
        return None
    return head if isinstance(head, dict) else None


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


def check_plugins(root: Path, skills: dict[str, list[Path]]) -> list[str]:
    errs = []
    for plugin, area in PLUGINS.items():
        pdir = root / "plugins" / plugin
        manifest = pdir / ".claude-plugin" / "plugin.json"
        if not manifest.is_file():
            errs.append(f"plugins/{plugin}: .claude-plugin/plugin.json missing")
        else:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            if data.get("name") != plugin:
                errs.append(f"plugins/{plugin}/.claude-plugin/plugin.json: name '{data.get('name')}' differs from '{plugin}'")
        expected = {p.name: p for a in ("base", area) for p in skills[a]}
        sdir = pdir / "skills"
        present = {p.name: p for p in sdir.iterdir() if not p.name.startswith(".")} if sdir.is_dir() else {}
        for name, target in expected.items():
            link = present.get(name)
            if link is None:
                errs.append(f"plugins/{plugin}: skill {name} missing")
            elif not link.is_symlink():
                errs.append(f"plugins/{plugin}/skills/{name}: copy instead of symlink into skills/")
            elif link.resolve() != target.resolve():
                errs.append(f"plugins/{plugin}/skills/{name}: symlink points to {link.resolve()}, not {target}")
        for name in present.keys() - expected.keys():
            errs.append(f"plugins/{plugin}/skills/{name}: does not belong in {plugin}")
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
    return errs


FALLBACK_DOC = Path("docs/agents/fallback-rules.md")
FALLBACK_SKILLS = ("privacy", "escalation")


def _flat(text: str) -> str:
    return " ".join(text.split())


def fallback_blocks(root: Path) -> dict[str, str] | None:
    """Wortlaut der Rückfall-Kurzregeln: Codeblock nach `<!-- fallback:<skill> -->`."""
    path = root / FALLBACK_DOC
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    found = {}
    for name in FALLBACK_SKILLS:
        m = re.search(rf"<!-- fallback:{name} -->\s*```[a-z]*\n(.*?)\n```", text, re.DOTALL)
        if m:
            found[name] = _flat(m.group(1))
    return found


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


# Ein Tag in einem Testfall: JJJJ-MM-TT, JJJJMMTT (ICS), T.M.JJJJ oder T.M.
CASE_DATE = re.compile(r"(?<![\d.])(?:\d{4}-\d\d-\d\d|20\d\d[01]\d[0-3]\d|\d{1,2}\.\d{1,2}\.(?:\d{4})?)(?![\d.])")
# Kennungen, die wie ein Tag aussehen, aber keiner sind: Stand der Paketliste aus ai-access.
CASE_DATE_OK = re.compile(r"plan_list_version: *\"?\d{4}-\d\d-\d\d\"?")


def check_cases(root: Path, skills: dict[str, list[Path]]) -> list[str]:
    """Jede Testfall-Datei gehört zu einem Skill-Ordner und nennt Tage nur relativ: {heute-31}.

    Feste Tage kippen mit dem Kalender (h9m.15). Kommentare (Herkunftsvermerke) sind frei.
    """
    names = {p.name for folders in skills.values() for p in folders}
    cases = root / "tests" / "cases"
    files = sorted(cases.glob("*.yaml")) if cases.is_dir() else []
    errs = [f"tests/cases/{f.name}: no skill folder skills/*/{f.stem}" for f in files if f.stem not in names]
    for f in files:
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            code = CASE_DATE_OK.sub("", re.split(r"(?:^|\s)#", line, maxsplit=1)[0])
            for m in CASE_DATE.finditer(code):
                errs.append(f"tests/cases/{f.name}:{n}: fixed date {m.group(0)}, write it relative as {{heute±n}}")
    return errs


def check(root: Path) -> list[str]:
    root = Path(root)
    skills = skill_dirs(root)
    errs = []
    for area, folders in skills.items():
        for folder in folders:
            errs += check_skill(folder, f"skills/{area}/{folder.name}")
    errs += check_plugins(root, skills)
    errs += check_marketplace(root)
    errs += check_text(root)
    errs += check_cases(root, skills)
    errs += check_fallbacks(root, skills)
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
