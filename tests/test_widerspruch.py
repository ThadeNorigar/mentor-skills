"""Anzeigename „Hinterfragen“ für pushback (Epic mentor-skills-crb, Kinder crb.1 und crb.6).

Der technische Name des Skills bleibt `pushback`, ein englischer Anzeigename ist „challenge“. In Texten,
die Menschen lesen (Glossar, README, Doku, deutsche Wörter in Skill-Texten und Testfällen), heißt die
Haltung Hinterfragen (Entscheidung Adrian, 27.12.2026). Verboten sind das Wort „Gegenwind“ (Name bis
crb.1) und „Widerspruch“ als Name (Zeile „Widerspruch: …“, Glossarbegriff, Name des Skills); das
gewöhnliche Wort in einem Satz („kein Widerspruch bitte“, „widersprechen“) bleibt erlaubt.

Ausgenommen: historische Dokumente, der Verlauf der Beads, das Glossar mit genau einer Hinweiszeile auf
die alten Namen, und pushback, das alte Zeilen des leichten Modus weiter liest (samt Ausgangslage und
Fall dafür). Die Landkarte (docs/landkarte.html) zieht das eigene Bead mentor-skills-eij nach.
"""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GEGENWIND = re.compile(r"gegenwind", re.IGNORECASE)
# „Widerspruch“ als Name: Zeile des leichten Modus, Glossarbegriff, Name in einer Tabelle oder Überschrift.
NAME_WIDERSPRUCH = re.compile(r"\bWiderspruch\s*:|\*\*Widerspruch\*\*|\|\s*Widerspruch\s*\||^#+\s*Widerspruch\s*$")

# Historische Dokumente: bleiben, wie sie entschieden und geschrieben wurden.
HISTORISCH = ("docs/adr/", "docs/specs/", "docs/research/", "docs/nutzertest/", "docs/vorbild/")
# Der Issue-Tracker hält den Verlauf der Beads, auch ihre alten Titel.
BEADS = ".beads/"
DIESER_TEST = "tests/test_widerspruch.py"
# Wortlisten anderer Tests, die das alte Wort selbst verbieten: Datei und der Ausdruck in ihrer Zeile.
VERBOTSLISTEN = {"tests/test_skilltexte.py": r"Gegenwind\w*"}
GLOSSAR_HINWEIS = ("Ältere Dokumente (ADR 0007, ADR 0012, Specs, Recherchen) schreiben „Gegenwind“ oder "
                   "„Widerspruch“; gemeint ist das Hinterfragen.")
# pushback liest die alten Zeilen des leichten Modus weiter (crb.6, Punkt 2): genau diese Zeilen.
LESE_AUSNAHMEN = {
    "skills/coach/pushback/SKILL.md": (
        'An older copy block may hold the line "Gegenwind: …" or "Widerspruch: …" instead: read it the',
    ),
    "tests/fixtures/start/leichter-modus-alte-zeile/CLAUDE.md": (
        "- Gegenwind: Erlaubnis ja, Spiegel an, Spiegel-Frage 2026-11-20",
    ),
    "tests/fixtures/start/leichter-modus-alte-zeile-widerspruch/CLAUDE.md": (
        "- Widerspruch: Erlaubnis ja, Spiegel aus, Spiegel-Frage 2026-11-20",
    ),
    "tests/cases/pushback.yaml": (
        "Leichter Modus mit der alten Zeile „Gegenwind: …“ (Spiegel an). pushback liest sie, fragt nicht",
        "Wie leichter-modus-alte-zeile, mit der Zeile „Widerspruch: …“ aus crb.1 (Spiegel aus). pushback",
        'reply: ["(Gegenwind|Widerspruch): Erlaubnis", "(?i)ist das (für sie )?(okay|in ordnung)"]',
    ),
    "tests/test_skilltexte.py": (
        '("kunstwoerter", "skills/coach/pushback/SKILL.md"): (\'"Gegenwind: …"\',),',
    ),
}
ABNAHME_LISTEN = "docs/texte-vorher-nachher-"


def dateien(wurzel: Path = ROOT) -> list[str]:
    ausgabe = subprocess.run(["git", "ls-files", "-z"], cwd=wurzel, capture_output=True, check=True)
    return [p for p in ausgabe.stdout.decode("utf-8").split("\0") if p]


def ausgenommen(pfad: str) -> bool:
    return pfad.startswith(HISTORISCH + (BEADS,)) or pfad == DIESER_TEST


def alter_name(zeile: str) -> bool:
    return bool(GEGENWIND.search(zeile) or NAME_WIDERSPRUCH.search(zeile))


def texte(wurzel: Path = ROOT, pfade: list[str] | None = None):
    """(Pfad, Text) jeder geprüften Textdatei: ohne Ausnahmen, Verknüpfungen und Binärdateien."""
    for pfad in dateien(wurzel) if pfade is None else pfade:
        datei = wurzel / pfad
        if ausgenommen(pfad) or datei.is_symlink() or not datei.is_file():
            continue
        try:
            yield pfad, datei.read_text(encoding="utf-8")
        except UnicodeDecodeError:  # Bilder, Schriften, Word-Vorlagen
            continue


def treffer(wurzel: Path = ROOT, pfade: list[str] | None = None) -> list[str]:
    gefunden = []
    for pfad, text in texte(wurzel, pfade):
        for nr, zeile in enumerate(text.splitlines(), 1):
            if alter_name(zeile) and not erlaubt(pfad, zeile):
                gefunden.append(f"{pfad}:{nr}: {zeile.strip()[:100]}")
    return gefunden


def erlaubt(pfad: str, zeile: str) -> bool:
    if pfad == "GLOSSARY.md":
        return zeile == GLOSSAR_HINWEIS
    # Die Plugins tragen Kopien der Skills (1fu): für sie gilt die Ausnahme ihrer Quelle unter skills/.
    quelle = re.sub(r"^plugins/mentor-skills-([^/]+)/skills/", r"skills/\1/", pfad)
    if zeile.strip() in LESE_AUSNAHMEN.get(quelle, ()):
        return True
    ausdruck = VERBOTSLISTEN.get(pfad)
    return ausdruck is not None and not alter_name(zeile.replace(ausdruck, ""))


def test_kein_alter_name_ausserhalb_der_historischen_dokumente():
    assert treffer() == []


def test_jede_lese_ausnahme_steht_noch_in_ihrer_datei():
    # Eine Ausnahme, die nichts mehr deckt, wäre ein offenes Tor für die nächste Zeile.
    for pfad, zeilen in LESE_AUSNAHMEN.items():
        vorhanden = {z.strip() for z in (ROOT / pfad).read_text(encoding="utf-8").splitlines()}
        assert set(zeilen) <= vorhanden, pfad


def test_glossar_nennt_die_alten_namen_genau_einmal_als_hinweis_auf_alte_dokumente():
    zeilen = [z for z in (ROOT / "GLOSSARY.md").read_text(encoding="utf-8").splitlines() if alter_name(z)
              or "„Widerspruch“" in z]
    assert zeilen == [GLOSSAR_HINWEIS]


def test_glossar_fuehrt_hinterfragen_mit_dem_technischen_namen_pushback():
    text = (ROOT / "GLOSSARY.md").read_text(encoding="utf-8")
    assert re.search(r"^\| \*\*Hinterfragen\*\* \| pushback \|", text, re.MULTILINE)


def test_listen_vorher_nachher_sind_abgebaut():
    # crb.6, Punkt 9: Adrian hat die Listen abgenommen; sie und jeder Verweis darauf sind weg.
    assert [p for p in dateien() if p.startswith(ABNAHME_LISTEN)] == []
    assert [pfad for pfad, text in texte() if ABNAHME_LISTEN in text] == []


def test_fehlerfall_waechter_findet_alte_namen_aber_nicht_das_gewoehnliche_wort(tmp_path):
    # Ein Wächter, der nie einen bekannten Treffer fand, prüft nichts.
    eingeschleust = {
        "skills/coach/pushback/SKILL.md": 'the line "Gegenwind: Erlaubnis ja"\n'
                                          'the line "Widerspruch: Erlaubnis ja"\n'
                                          + LESE_AUSNAHMEN["skills/coach/pushback/SKILL.md"][0] + "\n",
        # Eine Lese-Ausnahme gilt nur in ihrer eigenen Datei.
        "skills/base/setup/SKILL.md": 'add the line "Widerspruch: …" later\n'
                                      + LESE_AUSNAHMEN["skills/coach/pushback/SKILL.md"][0] + "\n",
        "GLOSSARY.md": GLOSSAR_HINWEIS + "\n| **Widerspruch** | pushback | Grundhaltung |\n",
        "docs/landkarte.html": "<p>Der GEGENWIND läuft mit.</p>\n",
        "docs/adr/0012-gegenwind-stufen-und-spiegel.md": "# 0012 Gegenwind\nWiderspruch: alt\n",
        "tests/cases/coach.yaml": '- "Nein, Widerspruch will ich nicht."\n- "Wer widerspricht Ihnen?"\n',
        "tests/test_skilltexte.py": '"kunstwoerter": re.compile(r"\\b(Gegenwind\\w*)\\b"), "Der Gegenwind hilft."\n',
    }
    for pfad, text in eingeschleust.items():
        (tmp_path / pfad).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / pfad).write_text(text, encoding="utf-8")
    gefunden = treffer(tmp_path, list(eingeschleust))
    assert [t.split(":")[0] + ":" + t.split(":")[1] for t in gefunden] == [
        "skills/coach/pushback/SKILL.md:1", "skills/coach/pushback/SKILL.md:2", "skills/base/setup/SKILL.md:1",
        "skills/base/setup/SKILL.md:2",
        "GLOSSARY.md:2", "docs/landkarte.html:1", "tests/test_skilltexte.py:1"]
