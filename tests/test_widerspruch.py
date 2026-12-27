"""Anzeigename „Widerspruch“ statt „Gegenwind“ (Epic mentor-skills-crb, Kind crb.1).

Der technische Name des Skills bleibt `pushback`. In Texten, die Menschen lesen (Glossar, README,
Doku, deutsche Wörter in Skill-Texten und Testfällen), heißt die Haltung Widerspruch. Historische
Dokumente bleiben, wie sie entschieden wurden; das Glossar sagt in einer Zeile, dass ältere ADRs
noch „Gegenwind“ schreiben.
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
# Dateien, die das alte Wort nennen müssen, um es zu verbieten oder zu erklären.
AUSNAHMEN = {
    "tests/test_widerspruch.py": "dieser Test",
    "tests/test_schreibregeln.py": "Wortliste, die das Wort auf der Landkarte verbietet",
}


def dateien() -> list[str]:
    aus = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True)
    return [p for p in aus.stdout.decode("utf-8").split("\0") if p]


def treffer() -> list[str]:
    gefunden = []
    for pfad in dateien():
        if pfad.startswith(HISTORISCH + (ABNAHME,)) or pfad in AUSNAHMEN or pfad.startswith(".beads/"):
            continue
        datei = ROOT / pfad
        if datei.is_symlink() or not datei.is_file():
            continue
        try:
            text = datei.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for nr, zeile in enumerate(text.splitlines(), 1):
            if ALT.search(zeile) and not (pfad == "GLOSSARY.md" and glossar_hinweis(zeile)):
                gefunden.append(f"{pfad}:{nr}: {zeile.strip()[:100]}")
    return gefunden


def glossar_hinweis(zeile: str) -> bool:
    return "ADR" in zeile and "Widerspruch" in zeile


def test_kein_gegenwind_ausserhalb_der_historischen_dokumente():
    assert treffer() == []


def test_glossar_nennt_den_alten_namen_genau_einmal_als_hinweis_auf_alte_adrs():
    zeilen = [z for z in (ROOT / "GLOSSARY.md").read_text(encoding="utf-8").splitlines() if ALT.search(z)]
    assert len(zeilen) == 1 and glossar_hinweis(zeilen[0]), zeilen


def test_glossar_fuehrt_widerspruch_mit_dem_technischen_namen_pushback():
    text = (ROOT / "GLOSSARY.md").read_text(encoding="utf-8")
    assert re.search(r"^\| \*\*Widerspruch\*\* \| pushback \|", text, re.MULTILINE)


def test_waechter_findet_das_alte_wort_in_einer_skill_datei():
    # Ein Wächter, der nie einen bekannten Treffer fand, prüft nichts.
    assert ALT.search('the line "Gegenwind: Erlaubnis ja"')
    assert not glossar_hinweis("| **Gegenwind** | pushback | Grundhaltung |")
    assert "docs/adr/0012-gegenwind-stufen-und-spiegel.md" in dateien()
