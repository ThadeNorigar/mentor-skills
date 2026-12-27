"""Anzeigename „Widerspruch“ statt „Gegenwind“ (Epic mentor-skills-crb, Kind crb.1).

Der technische Name des Skills bleibt `pushback`. In Texten, die Menschen lesen (Glossar, README,
Doku, Landkarte, deutsche Wörter in Skill-Texten und Testfällen), heißt die Haltung Widerspruch.
Historische Dokumente bleiben, wie sie entschieden wurden; das Glossar sagt in einer Zeile, dass
ältere ADRs noch „Gegenwind“ schreiben. Dieser Test ersetzt für die Landkarte auch den Eintrag in der
Wortliste von tests/test_schreibregeln.py.
"""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALT = re.compile(r"gegenwind", re.IGNORECASE)

# Historische Dokumente: bleiben, wie sie entschieden und geschrieben wurden.
HISTORISCH = ("docs/adr/", "docs/specs/", "docs/research/", "docs/nutzertest/", "docs/vorbild/")
# Listen vorher/nachher zur Abnahme (Epic mentor-skills-crb); ein Folge-Bead löscht sie.
ABNAHME = "docs/texte-vorher-nachher-"
# Der Issue-Tracker hält den Verlauf der Beads, auch ihre alten Titel.
BEADS = ".beads/"
DIESER_TEST = "tests/test_widerspruch.py"
# Wortlisten anderer Tests, die das alte Wort selbst verbieten: Datei und der Ausdruck in ihrer Zeile.
VERBOTSLISTEN = {"tests/test_skilltexte.py": r"Gegenwind\w*"}
GLOSSAR_HINWEIS = ("Ältere Dokumente (ADR 0007, ADR 0012, Specs, Recherchen) schreiben „Gegenwind“; "
                   "gemeint ist der Widerspruch.")


def dateien(wurzel: Path = ROOT) -> list[str]:
    ausgabe = subprocess.run(["git", "ls-files", "-z"], cwd=wurzel, capture_output=True, check=True)
    return [p for p in ausgabe.stdout.decode("utf-8").split("\0") if p]


def ausgenommen(pfad: str) -> bool:
    return pfad.startswith(HISTORISCH + (ABNAHME, BEADS)) or pfad == DIESER_TEST


def treffer(wurzel: Path = ROOT, pfade: list[str] | None = None) -> list[str]:
    gefunden = []
    for pfad in dateien(wurzel) if pfade is None else pfade:
        datei = wurzel / pfad
        if ausgenommen(pfad) or datei.is_symlink() or not datei.is_file():
            continue
        try:
            text = datei.read_text(encoding="utf-8")
        except UnicodeDecodeError:  # Bilder, Schriften, Word-Vorlagen
            continue
        for nr, zeile in enumerate(text.splitlines(), 1):
            if ALT.search(zeile) and not erlaubt(pfad, zeile):
                gefunden.append(f"{pfad}:{nr}: {zeile.strip()[:100]}")
    return gefunden


def erlaubt(pfad: str, zeile: str) -> bool:
    if pfad == "GLOSSARY.md":
        return zeile == GLOSSAR_HINWEIS
    ausdruck = VERBOTSLISTEN.get(pfad)
    return ausdruck is not None and not ALT.search(zeile.replace(ausdruck, ""))


def test_kein_gegenwind_ausserhalb_der_historischen_dokumente():
    assert treffer() == []


def test_glossar_nennt_den_alten_namen_genau_einmal_als_hinweis_auf_alte_adrs():
    zeilen = [z for z in (ROOT / "GLOSSARY.md").read_text(encoding="utf-8").splitlines() if ALT.search(z)]
    assert zeilen == [GLOSSAR_HINWEIS]


def test_glossar_fuehrt_widerspruch_mit_dem_technischen_namen_pushback():
    text = (ROOT / "GLOSSARY.md").read_text(encoding="utf-8")
    assert re.search(r"^\| \*\*Widerspruch\*\* \| pushback \|", text, re.MULTILINE)


def test_fehlerfall_waechter_findet_das_alte_wort_in_skill_glossar_und_landkarte(tmp_path):
    # Ein Wächter, der nie einen bekannten Treffer fand, prüft nichts.
    eingeschleust = {
        "skills/coach/pushback/SKILL.md": 'the line "Gegenwind: Erlaubnis ja"\n',
        "GLOSSARY.md": GLOSSAR_HINWEIS + "\n| **Gegenwind** | pushback | Grundhaltung |\n",
        "docs/landkarte.html": "<p>Der GEGENWIND läuft mit.</p>\n",
        "docs/adr/0012-gegenwind-stufen-und-spiegel.md": "# 0012 Gegenwind\n",
        "docs/texte-vorher-nachher-test.md": "Gegenwind | Widerspruch\n",
        "tests/test_skilltexte.py": '"kunstwoerter": re.compile(r"\\b(Gegenwind\\w*)\\b"), "Der Gegenwind hilft."\n',
    }
    for pfad, text in eingeschleust.items():
        (tmp_path / pfad).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / pfad).write_text(text, encoding="utf-8")
    gefunden = treffer(tmp_path, list(eingeschleust))
    assert [t.split(":")[0] for t in gefunden] == ["skills/coach/pushback/SKILL.md", "GLOSSARY.md",
                                                  "docs/landkarte.html", "tests/test_skilltexte.py"]
    assert "GLOSSARY.md:2:" in gefunden[1]
