"""Skripte der Skills als Kopien statt Symlinks (mentor-skills-ydk).

npx skills@1.10.1 übernimmt keine Symlinks. Die Quelle bleibt backoffice/ und guardrails/;
scripts/skripte_spiegeln.py kopiert die Dateien in die Skill-Ordner, check.py meldet jede Kopie,
die von der Quelle abweicht, und jeden Symlink, der zurückkommt.
"""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import skripte_spiegeln as sp  # noqa: E402


def test_skills_tragen_keine_symlinks():
    links = [p.relative_to(ROOT) for p in (ROOT / "skills").rglob("*") if p.is_symlink()]
    assert links == []


def test_jede_kopie_gleicht_ihrer_quelle():
    assert sp.abweichungen(ROOT) == []


@pytest.fixture
def kopie(tmp_path):
    """Das Repo ohne Werkzeuge, mit den Kopien wie im Stand."""
    for name in ("skills", "backoffice", "guardrails", "plugins", ".claude-plugin", "tests", "docs", "scripts"):
        shutil.copytree(ROOT / name, tmp_path / name, symlinks=True,
                        ignore=shutil.ignore_patterns("__pycache__", ".lauf"))
    return tmp_path


def pruefe(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(ROOT / "scripts/check.py"), str(root)],
                          capture_output=True, text=True)


VORGANG = "skills/backoffice/backoffice-quote/scripts/vorgang.py"
KERN = "skills/guardrails/rollout/scripts/guardrails/hook/kern.py"


def test_check_ist_auf_der_kopie_gruen(kopie):
    lauf = pruefe(kopie)
    assert lauf.returncode == 0, lauf.stdout


@pytest.mark.parametrize("datei", [VORGANG, KERN])
def test_abweichende_kopie_laesst_check_scheitern(kopie, datei):
    (kopie / datei).write_text("# von Hand geändert\n", encoding="utf-8")
    lauf = pruefe(kopie)
    assert lauf.returncode == 1 and f"{datei}: differs from" in lauf.stdout


def test_zurueckgekehrter_symlink_laesst_check_scheitern(kopie):
    (kopie / VORGANG).unlink()
    (kopie / VORGANG).symlink_to("../../../../backoffice/vorgang.py")
    lauf = pruefe(kopie)
    assert lauf.returncode == 1 and f"{VORGANG}: symlink" in lauf.stdout


def test_fremde_datei_im_gespiegelten_ordner_wird_gemeldet(kopie):
    fremd = "skills/guardrails/audit/scripts/guardrails/alt.py"
    (kopie / fremd).write_text("", encoding="utf-8")
    assert f"{fremd}: not in guardrails, remove it" in sp.abweichungen(kopie)


def test_fehlende_kopie_wird_gemeldet(kopie):
    shutil.rmtree(kopie / "skills/backoffice/backoffice-setup/scripts/beispielfirma")
    assert sp.abweichungen(kopie) == [
        "skills/backoffice/backoffice-setup/scripts/beispielfirma: copy of backoffice/beispielfirma missing"]


def test_spiegeln_folgt_einer_aenderung_der_quelle(kopie):
    (kopie / "backoffice/vorgang.py").write_text("# neu\n", encoding="utf-8")
    (kopie / "skills/guardrails/audit/scripts/guardrails/alt.py").write_text("", encoding="utf-8")
    (kopie / VORGANG).unlink()
    (kopie / VORGANG).symlink_to("../../../../backoffice/vorgang.py")
    assert sp.abweichungen(kopie)
    sp.spiegeln(kopie)
    assert sp.abweichungen(kopie) == []
    assert not (kopie / VORGANG).is_symlink()
    assert (kopie / VORGANG).read_text(encoding="utf-8") == "# neu\n"
    assert not (kopie / "skills/guardrails/audit/scripts/guardrails/alt.py").exists()


def test_fehlende_quelle_wird_gemeldet_auch_mit_ihrem_ordner(kopie):
    shutil.rmtree(kopie / "backoffice")
    fehler = sp.abweichungen(kopie)
    assert "skills/backoffice/backoffice-quote/scripts/geld.py: source backoffice/geld.py missing, " \
           "fix SPIEGEL in scripts/skripte_spiegeln.py" in fehler


def test_abweichendes_ausfuehrungsrecht_wird_gemeldet(kopie):
    (kopie / VORGANG).chmod(0o755)
    assert sp.abweichungen(kopie) == [f"{VORGANG}: differs from backoffice/vorgang.py"]


def test_spiegeln_ohne_abweichung_meldet_nichts(kopie):
    assert sp.spiegeln(kopie) == []
