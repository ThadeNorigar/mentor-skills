"""KI-Muster in den englischen Skill-Texten (Epic mentor-skills-crb, ADR 0008).

Quellen der Muster: blader/humanizer (MIT) und Wikipedia „Signs of AI writing“; der deutsche
Maßstab steht in docs/schreibregeln.md. Geprüft wird jede .md und jedes agents/openai.yaml eines
Bereichs in BEREICHE. Jedes Muster hat ein Beispiel, das es finden muss. „Not X but Y“ und
Dreierketten bleiben Urteil: Ein echter Unterschied („a link, not proof of a cause“) ist Inhalt.

Ein Bereich kommt dazu, wenn sein Kind des Epics die Texte überarbeitet hat (crb.3: assistant).
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BEREICHE = ("assistant",)

I = re.IGNORECASE
MUSTER = {
    "werbewoerter": (re.compile(r"\b(seamless\w*|robust\w*|leverag\w*|delv\w*|crucial\w*|pivotal|vital|"
                                r"empower\w*|game-chang\w*|cutting-edge|unlock\w*|elevat\w*|streamlin\w*|"
                                r"tapestry|landscape|holistic\w*|journey)\b", I),
                     "The skill fits seamlessly into your day."),
    "verstaerker": (re.compile(r"\b(honestly|truly|really|simply|actually|genuinely)\b", I),
                    "Say honestly that there is no skill for it."),
    "bedeutung": (re.compile(r"\b(plays? an? (?:key|vital|central|crucial) role|is a testament|stands as|"
                             r"the only truth)\b", I),
                  "board.md (the only truth)"),
    "gedankenstrich": (re.compile(r"\s[–—]\s|—"), "The coach asks — and you answer."),
    "ankuendigung": (re.compile(r"\b(Here is|Here are|Let's|Below you will find|In this section)\b"),
                     "Let's look at the board."),
    "chat_reste": (re.compile(r"(I hope this helps|Great question|Feel free to|Happy to help)", I),
                   "I hope this helps with your slides."),
    # Eigenbezeichnungen, die nur dieses Projekt kennt; „Mirror“ ist im Coach ein Begriff (ADR 0012)
    # und gehört nicht als Schrittname in den Assistenten.
    "kunstwoerter": (re.compile(r"\b(Mirror|Heal(?:ing)?|Gegenwind\w*)\b"), "## 4. Mirror"),
}


def texte():
    for bereich in BEREICHE:
        for pfad in sorted((ROOT / "skills" / bereich).rglob("*")):
            if pfad.is_symlink() or not pfad.is_file():
                continue
            if pfad.suffix == ".md" or pfad.name == "openai.yaml":
                yield pfad


@pytest.mark.parametrize("schluessel", sorted(MUSTER))
def test_jedes_muster_findet_sein_beispiel(schluessel):
    ausdruck, beispiel = MUSTER[schluessel]
    assert ausdruck.search(beispiel), schluessel


def test_bereiche_haben_texte():
    assert list(texte())


@pytest.mark.parametrize("schluessel", sorted(MUSTER))
def test_skill_texte_ohne_ki_muster(schluessel):
    ausdruck, _ = MUSTER[schluessel]
    treffer = []
    for pfad in texte():
        for nr, zeile in enumerate(pfad.read_text(encoding="utf-8").splitlines(), 1):
            for m in ausdruck.finditer(zeile):
                treffer.append(f"{pfad.relative_to(ROOT)}:{nr}: {m.group(0)!r}")
    assert not treffer, "\n".join(treffer)


# Sichtbare Texte der Board-Ansicht (deutsch): ausgeschriebene Tage, kein „Besitzer“ einer Karte.
BOARD = ROOT / "skills" / "assistant" / "tasks" / "assets" / "board-template.html"


def test_board_ansicht_schreibt_tage_aus_und_nennt_zustaendige():
    text = BOARD.read_text(encoding="utf-8")
    de = re.search(r"\bde: \{.*?\n\s*\}", text, re.DOTALL).group(0)
    assert "Besitzer" not in de
    assert not re.search(r"\{d\} T\b", de)
    assert "zuständig" in de
