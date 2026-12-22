"""Wertet Modellläufe von Codex aus: welche Skills las das Modell, startete es einen Einstieg?

Bead mentor-skills-h9m.17. Codex lädt einen Skill, indem das Modell dessen `SKILL.md` per
Shell liest; ein Einstieg mit `allow_implicit_invocation: false` fehlt im Prompt, liegt aber auf
der Platte. Gezählt wird darum jeder Befehl, der `skills/<name>/SKILL.md` nennt. Ein Aufruf per
`$setup` legt den Skill ohne Befehl in den Kontext und zählt hier nicht.

Lauf (isoliertes HOME, Codex-Anmeldung aus dem echten CODEX_HOME):

    HOME=<leer> npx -y skills@1.10.1 add <repo> -g -a codex -s '*' -y
    cd <leerer ordner>; HOME=<leer> CODEX_HOME=~/.codex codex exec --skip-git-repo-check --json \\
        --dangerously-bypass-approvals-and-sandbox "<frage>" < /dev/null > lauf.jsonl
    uv run python scripts/codex_einstiege.py lauf.jsonl ...

Ohne Sandkasten nur in einem leeren Ordner; auf Asgard startet bwrap nicht, im Sandkasten
scheitert jeder Befehl des Modells still (Lauf ohne Beleg).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Iterable

EINSTIEGE = ("setup", "assistant", "coach")
SKILL_DATEI = re.compile(r"skills/([a-z0-9-]+)/SKILL\.md")


def _items(zeilen: Iterable[str]):
    for zeile in zeilen:
        if not zeile.strip():
            continue
        ereignis = json.loads(zeile)
        if ereignis.get("type") == "item.completed":
            yield ereignis.get("item", {})


def gelesene_skills(zeilen: Iterable[str]) -> list[str]:
    namen: list[str] = []
    for item in _items(zeilen):
        if item.get("type") == "command_execution":
            for name in SKILL_DATEI.findall(item.get("command", "")):
                if name not in namen:
                    namen.append(name)
    return namen


def gestartete_einstiege(zeilen: Iterable[str]) -> list[str]:
    return [n for n in gelesene_skills(zeilen) if n in EINSTIEGE]


def auswerten(datei: Path) -> dict:
    zeilen = datei.read_text().splitlines()
    antworten = [i.get("text", "") for i in _items(zeilen) if i.get("type") == "agent_message"]
    skills = gelesene_skills(zeilen)
    return {
        "skills": skills,
        "einstiege": [n for n in skills if n in EINSTIEGE],
        "antwort": antworten[-1] if antworten else "",
    }


def main(argv: list[str]) -> int:
    for pfad in argv:
        e = auswerten(Path(pfad))
        print(f"{pfad}: Skills {', '.join(e['skills']) or '-'}; Einstiege {', '.join(e['einstiege']) or '-'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
