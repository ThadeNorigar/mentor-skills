"""Tests für den Skill backoffice-project (mentor-skills-83b.12) ohne Modell.

Geprüft wird, was der Skill-Text zusagt und die Lauf-Fälle voraussetzen: Harvest wird erst nach der Frage
beschrieben, der Zugang bleibt beim Skript, /backoffice übergibt an den Skill, die Skripte zeigen auf
backoffice/, und die Zusatzordner der Lauf-Fälle passen zu zeiterfassung.py. Firmen und Personen sind erfunden.
"""

import sys
import importlib.util
import io
import json
import re
import shutil
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import skripte_spiegeln as sp  # noqa: E402
SKILL = ROOT / "skills/backoffice/backoffice-project"
ENTRY = ROOT / "skills/backoffice/backoffice/SKILL.md"
ADD = ROOT / "tests/fixtures/add"

_spec = importlib.util.spec_from_file_location("zeiterfassung_fuer_skill", ROOT / "backoffice/zeiterfassung.py")
zf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(zf)


def skill_text() -> str:
    return (SKILL / "SKILL.md").read_text(encoding="utf-8")


def test_harvest_wird_erst_nach_der_frage_beschrieben():
    text = skill_text()
    frage = text.index("whether the project is created like this")
    assert "zeiterfassung.py' anlegen" not in text[:frage]
    assert "your turn ends there" in text[frage:frage + 200].lower()
    assert "--plan '<plan>'" in text[frage:]


def test_skill_nennt_den_datenort_harvest_offen():
    text = skill_text()
    assert "Harvest processes the data in the USA" in text
    assert "data protection officer" in text


def test_zugang_bleibt_beim_skript():
    text = skill_text()
    assert ("Never open, read, search, list the content of or copy that file or anything in its folder "
            "`mentor-skills`") in " ".join(text.split())
    assert "outside the working folder" in text
    assert "never ask for the token in the chat" in text
    assert "HARVEST_TOKEN" not in text, "kein Schlüsselname, der zum Selbsteintragen verleitet"


def test_skill_setzt_keinen_status():
    text = skill_text()
    assert "vorgang.py' status" not in text
    assert "only through `vorgang.py`" in text


def test_skripte_des_skills_sind_kopien_aus_backoffice():
    for name in ("einrichtung.py", "vorgang.py", "zeiterfassung.py", "beispielfirma"):
        kopie = SKILL / "scripts" / name
        assert kopie.exists() and not kopie.is_symlink(), name
        assert sp.kopie_von(SKILL, name) == f"backoffice/{name}", name  # gleich: tests/test_skripte_spiegeln.py


def test_plugin_enthaelt_den_skill():
    link = ROOT / "plugins/mentor-skills-backoffice/skills/backoffice-project"
    assert link.is_dir() and not link.is_symlink()  # Kopie, Gleichheit prüft sp.plugin_abweichungen (1fu)
    assert (link / "SKILL.md").read_bytes() == (SKILL / "SKILL.md").read_bytes()


def test_einstieg_nennt_die_zeiterfassung_nicht_mehr_als_ungebaut():
    text = ENTRY.read_text(encoding="utf-8")
    assert "not built" not in text
    assert "| `backoffice-project` |" in text


def test_zusatzordner_der_lauf_faelle_passen_zum_skript(tmp_path):
    """Beauftragter Vorgang mit Angebot: plan schreibt die Checkliste mit Projektnummer und Nettobudget;
    mit dem Zusatzordner backoffice-harvest legt zugang die leere Zugangsdatei an."""
    for name in ("backoffice-eingerichtet", "backoffice-auftrag"):
        shutil.copytree(ADD / name, tmp_path, dirs_exist_ok=True)
    fall = next((tmp_path / "backoffice/vorgaenge").iterdir())
    (fall / zf.EINGABE).write_text(json.dumps({"projekt": "Kranich GmbH – Team-Workshop", "budget": {
        "art": "geld", "wert": "2.898,60 €", "monatlich": False}}), encoding="utf-8")

    def run(*args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = zf.main(["--root", str(tmp_path), *args])
        return code, json.loads(out.getvalue())

    code, data = run("plan", fall.name)
    assert code == 0, data
    assert "Projekt anlegen: Kranich GmbH – Team-Workshop, Projektnummer 2026-01" in data["zeilen"]
    assert "Budget: 2.898,60 € für das ganze Projekt" in data["zeilen"]

    shutil.copytree(ADD / "backoffice-harvest", tmp_path, dirs_exist_ok=True)
    code, data = run("zugang")
    assert code == 0 and data["angelegt"] is True and not data["vollstaendig"]
    assert data["datei"].endswith(str(Path("mentor-skills/harvest.env")))
    assert not any(p.name == "harvest.env" for p in tmp_path.rglob("*")), "nie im (oft synchronisierten) Arbeitsordner"
