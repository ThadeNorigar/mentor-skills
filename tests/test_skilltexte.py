"""KI-Muster in den englischen Skill-Texten (Epic mentor-skills-crb, ADR 0008).

Quellen der Muster: blader/humanizer (MIT) und Wikipedia „Signs of AI writing“; der deutsche
Maßstab steht in docs/schreibregeln.md. Geprüft wird jede .md und jedes agents/openai.yaml eines
Bereichs in BEREICHE, dazu die Vorlage `template.yaml` von team-rules. Jedes Muster hat ein
Beispiel, das es finden muss. „Not X but Y“ und Dreierketten bleiben Urteil: Ein echter Unterschied („a link, not proof of a cause“) ist Inhalt.

Ein Bereich kommt dazu, wenn sein Kind des Epics die Texte überarbeitet hat (crb.3: assistant,
crb.2: base und coach, crb.4: guardrails, crb.5: backoffice). Die deutschen Texte der Beispielfirma
(jede .md unter `backoffice/beispielfirma`: Mailvorlagen, Einstellungen, Leistungsarten; nicht die Word-Vorlagen) prüft dieser Test mit den deutschen Mustern
aus `tests/test_schreibregeln.py`.
"""

import re
from pathlib import Path

import pytest
from test_schreibregeln import MUSTER as MUSTER_DE

ROOT = Path(__file__).resolve().parent.parent
BEREICHE = ("assistant", "backoffice", "base", "coach", "guardrails")

# Wörtliche Nutzerzitate und feste Formate, an denen ein Muster bewusst stehen bleibt, je Muster und Datei. Ein Zitat in der
# description zeigt dem Modell, wie ein Mensch fragt; „does the block really hold?“ sagt man so im Büro,
# ohne „really“ klingt die Frage nach einem Formular. In einer Regel des Skills ist „really“ weiter verboten.
ZITATE = {
    ("verstaerker", "skills/guardrails/rollout/SKILL.md"): ('"does the block really hold?"',),
    # Der Projektname „Kunde – Leistungsart“ ist ein Format, das vertrag.py und die Zeiterfassung teilen, kein Bindeglied.
    ("gedankenstrich", "skills/backoffice/backoffice-project/SKILL.md"): ('"<customer> – <service type>"',),
    # pushback liest die alte Zeile des leichten Modus weiter (crb.6); tests/test_widerspruch.py hält die Zeile fest.
    ("kunstwoerter", "skills/coach/pushback/SKILL.md"): ('"Gegenwind: …"',),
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


def flach(pfad):
    """Ganzer Text mit flachem Leerraum: Ein Muster über einen Zeilenumbruch fällt auch auf."""
    return " ".join(pfad.read_text(encoding="utf-8").split())


def treffer(ausdruck, pfade, schluessel=None, root=ROOT):
    """Fundstellen von ausdruck; die Zitate aus ZITATE zum Muster schluessel zählen nicht."""
    gefunden = []
    for pfad in pfade:
        text = flach(pfad)
        name = pfad.relative_to(root).as_posix() if pfad.is_relative_to(root) else pfad.name
        for zitat in ZITATE.get((schluessel, name), ()):
            text = text.replace(zitat, " ")
        gefunden += [f"{name}: {m.group(0)!r}" for m in ausdruck.finditer(text)]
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


@pytest.mark.parametrize("schluessel, datei", sorted(ZITATE))
def test_jedes_zitat_steht_noch_in_seiner_datei(schluessel, datei):
    """Eine Ausnahme ohne ihr Zitat wäre ein Loch im Test."""
    assert schluessel in MUSTER
    text = flach(ROOT / datei)
    for zitat in ZITATE[(schluessel, datei)]:
        assert zitat in text, zitat


def test_zitat_nimmt_nur_sich_selbst_aus(tmp_path):
    ordner = tmp_path / "skills" / "guardrails" / "rollout"
    ordner.mkdir(parents=True)
    pfad = ordner / "SKILL.md"
    pfad.write_text('Users ask "does the block really hold?" and it really holds.\n', encoding="utf-8")
    assert treffer(MUSTER["verstaerker"][0], [pfad], "verstaerker", tmp_path) == [
        "skills/guardrails/rollout/SKILL.md: 'really'"]
    # Für ein anderes Muster gilt die Ausnahme nicht.
    assert len(treffer(MUSTER["verstaerker"][0], [pfad], "werbewoerter", tmp_path)) == 2


def test_bereiche_haben_texte():
    assert list(texte())


@pytest.mark.parametrize("schluessel", sorted(MUSTER))
def test_skill_texte_ohne_ki_muster(schluessel):
    ausdruck, _ = MUSTER[schluessel]
    gefunden = treffer(ausdruck, texte(), schluessel)
    assert not gefunden, "\n".join(gefunden)


@pytest.mark.parametrize("schluessel", sorted(NUR_IM_BEREICH))
def test_skill_texte_ohne_bereichsmuster(schluessel):
    bereiche, ausdruck, _ = NUR_IM_BEREICH[schluessel]
    gefunden = treffer(ausdruck, texte(bereiche))
    assert not gefunden, "\n".join(gefunden)


BEISPIELFIRMA = ROOT / "backoffice" / "beispielfirma"


def texte_beispielfirma():
    return sorted(p for p in BEISPIELFIRMA.rglob("*.md") if p.is_file())


def test_beispielfirma_hat_texte():
    assert len(texte_beispielfirma()) >= 4


@pytest.mark.parametrize("schluessel", sorted(MUSTER_DE))
def test_beispielfirma_ohne_deutsche_ki_muster(schluessel):
    ausdruck, _ = MUSTER_DE[schluessel]
    gefunden = treffer(ausdruck, texte_beispielfirma())
    assert not gefunden, "\n".join(gefunden)


# Die Kurzbeschreibung in agents/openai.yaml liest ein Mensch in der Liste der Skills. „after a yes“ ist dort
# eine gestelzte Formel wie „nach Ihrem Ja“ (docs/schreibregeln.md); in den Regeln des SKILL.md bleibt „the
# user's yes“ der Begriff für die Freigabe.
JA_FORMEL = (re.compile(r"\b(?:after|without|on) (?:a|your|the user's) yes\b", I), "PDF, send after a yes")


def test_ja_formel_findet_ihr_beispiel():
    assert JA_FORMEL[0].search(JA_FORMEL[1])


def test_kurzbeschreibungen_ohne_ja_formel():
    pfade = [p for p in texte() if p.name == "openai.yaml"]
    assert pfade
    gefunden = treffer(JA_FORMEL[0], pfade)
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
