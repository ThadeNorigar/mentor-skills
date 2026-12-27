"""KI-Muster in den englischen Skill-Texten (Epic mentor-skills-crb, ADR 0008).

Quellen der Muster: blader/humanizer (MIT) und Wikipedia „Signs of AI writing“; der deutsche
Maßstab steht in docs/schreibregeln.md. Geprüft wird jede .md und jedes agents/openai.yaml eines
Bereichs in BEREICHE. Jedes Muster hat ein Beispiel, das es finden muss. „Not X but Y“ und
Dreierketten bleiben Urteil: Ein echter Unterschied („a link, not proof of a cause“) ist Inhalt.

Ein Bereich kommt dazu, wenn sein Kind des Epics die Texte überarbeitet hat (crb.3: assistant,
crb.2: base und coach, crb.4: guardrails). Mitgeliefert und mitgeprüft ist auch die Vorlage
`template.yaml` von team-rules.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BEREICHE = ("assistant", "base", "coach", "guardrails")

# Wörtliche Nutzerzitate, an denen ein Muster bewusst stehen bleibt. Ein Zitat in der description zeigt dem
# Modell, wie ein Mensch fragt; „does the block really hold?“ sagt man so im Büro, ohne „really“ klingt
# die Frage nach einem Formular. In einer Regel des Skills ist „really“ weiter verboten.
ZITATE = {
    "skills/guardrails/rollout/SKILL.md": ('"does the block really hold?"',),
}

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
    "kunstwoerter": (re.compile(r"\b(Heal(?:ing)?|Gegenwind\w*)\b"), "Heal: every card records its column."),
}
# Muster nur für einzelne Bereiche: „Mirror“ ist im Coach ein Begriff (ADR 0012) und gehört nicht als
# Schrittname in den Assistenten.
NUR_IM_BEREICH = {
    "mirror": (("assistant",), re.compile(r"\bMirror\b"), "## 4. Mirror"),
}


def texte(bereiche=BEREICHE):
    for bereich in bereiche:
        for pfad in sorted((ROOT / "skills" / bereich).rglob("*")):
            if pfad.is_symlink() or not pfad.is_file():
                continue
            if pfad.suffix == ".md" or pfad.name in ("openai.yaml", "template.yaml"):
                yield pfad


def treffer(ausdruck, pfade):
    """Ganzer Text mit flachem Leerraum: Ein Muster über einen Zeilenumbruch fällt auch auf."""
    gefunden = []
    for pfad in pfade:
        flach = " ".join(pfad.read_text(encoding="utf-8").split())
        name = pfad.relative_to(ROOT) if pfad.is_relative_to(ROOT) else pfad.name
        for zitat in ZITATE.get(str(name), ()):
            flach = flach.replace(zitat, " ")
        gefunden += [f"{name}: {m.group(0)!r}" for m in ausdruck.finditer(flach)]
    return gefunden


@pytest.mark.parametrize("schluessel", sorted(MUSTER))
def test_jedes_muster_findet_sein_beispiel(schluessel):
    ausdruck, beispiel = MUSTER[schluessel]
    assert ausdruck.search(beispiel), schluessel


@pytest.mark.parametrize("schluessel", sorted(NUR_IM_BEREICH))
def test_jedes_bereichsmuster_findet_sein_beispiel(schluessel):
    _, ausdruck, beispiel = NUR_IM_BEREICH[schluessel]
    assert ausdruck.search(beispiel), schluessel


def test_muster_ueber_einen_zeilenumbruch_faellt_auf(tmp_path):
    pfad = tmp_path / "SKILL.md"
    pfad.write_text("Everything works, I hope\nthis helps.\n", encoding="utf-8")
    assert treffer(MUSTER["chat_reste"][0], [pfad]) == ["SKILL.md: 'I hope this helps'"]


@pytest.mark.parametrize("datei", sorted(ZITATE))
def test_jedes_zitat_steht_noch_in_seiner_datei(datei):
    """Eine Ausnahme ohne ihr Zitat wäre ein Loch im Test."""
    flach = " ".join((ROOT / datei).read_text(encoding="utf-8").split())
    for zitat in ZITATE[datei]:
        assert zitat in flach, zitat


def test_zitat_nimmt_nur_sich_selbst_aus(tmp_path, monkeypatch):
    ordner = tmp_path / "skills" / "guardrails" / "rollout"
    ordner.mkdir(parents=True)
    pfad = ordner / "SKILL.md"
    pfad.write_text('Users ask "does the block really hold?" and it really holds.\n', encoding="utf-8")
    monkeypatch.setitem(globals(), "ROOT", tmp_path)
    assert treffer(MUSTER["verstaerker"][0], [pfad]) == ["skills/guardrails/rollout/SKILL.md: 'really'"]


def test_bereiche_haben_texte():
    assert list(texte())


@pytest.mark.parametrize("schluessel", sorted(MUSTER))
def test_skill_texte_ohne_ki_muster(schluessel):
    ausdruck, _ = MUSTER[schluessel]
    gefunden = treffer(ausdruck, texte())
    assert not gefunden, "\n".join(gefunden)


@pytest.mark.parametrize("schluessel", sorted(NUR_IM_BEREICH))
def test_skill_texte_ohne_bereichsmuster(schluessel):
    bereiche, ausdruck, _ = NUR_IM_BEREICH[schluessel]
    gefunden = treffer(ausdruck, texte(bereiche))
    assert not gefunden, "\n".join(gefunden)


# Sichtbare Texte der Board-Ansicht (deutsch): ausgeschriebene Tage, kein „Besitzer“ einer Karte.
BOARD = ROOT / "skills" / "assistant" / "tasks" / "assets" / "board-template.html"


def test_board_ansicht_schreibt_tage_aus_und_nennt_zustaendige():
    text = BOARD.read_text(encoding="utf-8")
    de = re.search(r"\bde: \{.*?\n\s*\}", text, re.DOTALL).group(0)
    assert "Besitzer" not in de
    assert not re.search(r"\{d\} T\b", de)
    assert "zuständig" in de


def test_glossar_nennt_bei_der_karte_die_zustaendige_person():
    """Wie die Board-Ansicht seit crb.3: „zuständig“, nicht „Besitzer“ (crb.2)."""
    zeilen = [z for z in (ROOT / "GLOSSARY.md").read_text(encoding="utf-8").splitlines()
              if z.startswith("| **Karte** |")]
    assert len(zeilen) == 1, "Glossar ohne Eintrag „Karte“"
    zeile = zeilen[0]
    assert "Besitzer" not in zeile
    assert "zuständige Person" in zeile
