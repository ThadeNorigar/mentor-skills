"""Die Einstiege aus ADR 0011 stehen gleich in ADR, CLAUDE.md und Glossar (mentor-skills-83b.1).

Einstiege sind die Skills, die der Nutzer gezielt aufruft; alle anderen springen von selbst an.
Kommt ein Einstieg dazu (zuletzt `/backoffice` für das Plugin mentor-skills-backoffice), müssen
alle drei Stellen ihn nennen, sonst lesen Agent und Mensch verschiedene Listen.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
EINSTIEGE = {"/setup", "/assistant", "/coach", "/guardrails", "/backoffice"}
BEFEHL = re.compile(r"`(/[a-z-]+)`")


def zeile(datei: Path, anfang: str) -> str:
    treffer = [z for z in datei.read_text(encoding="utf-8").splitlines() if z.startswith(anfang)]
    assert len(treffer) == 1, f"{datei.name}: genau eine Zeile mit {anfang!r} erwartet"
    return treffer[0]


def test_glossar_nennt_alle_einstiege():
    assert set(BEFEHL.findall(zeile(ROOT / "GLOSSARY.md", "| **Einstieg** |"))) == EINSTIEGE


def test_claude_md_nennt_alle_einstiege():
    assert set(BEFEHL.findall(zeile(ROOT / "CLAUDE.md", "- Einstiege:"))) == EINSTIEGE


@pytest.mark.parametrize("einstieg", sorted(EINSTIEGE - {"/assistant"}))
def test_adr_0011_nennt_jeden_einstieg(einstieg):
    # ADR 0011 schreibt den Assistenten noch deutsch (`/assistent`, vor ADR 0008 englischer Namen).
    text = (ROOT / "docs" / "adr" / "0011-skills-springen-selbst-an.md").read_text(encoding="utf-8")
    assert f"`{einstieg}`" in text


def test_backoffice_hat_einen_glossareintrag():
    assert "`/backoffice`" in zeile(ROOT / "GLOSSARY.md", "| **Backoffice** |")
