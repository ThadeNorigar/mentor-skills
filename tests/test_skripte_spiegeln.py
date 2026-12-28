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


# --- Plugins als Kopien (mentor-skills-1fu) ------------------------------
# Unter Windows mit core.symlinks=false wird ein Symlink beim Klonen zur Textdatei; das Plugin kam
# dann ohne einen einzigen Skill an. Darum liegt jeder Skill eines Plugins als echte Kopie seines
# Ordners unter skills/<bereich>/ in plugins/<plugin>/skills/.

COACH = "plugins/mentor-skills-coach/skills/coach"
QUOTE = "plugins/mentor-skills-backoffice/skills/backoffice-quote"


def test_plugins_tragen_keine_symlinks():
    links = [p.relative_to(ROOT) for p in (ROOT / "plugins").rglob("*") if p.is_symlink()]
    assert links == []


def test_jeder_skill_liegt_als_kopie_in_seinem_plugin():
    for plugin, bereich in sp.PLUGINS.items():
        for skill in (p for p in (ROOT / "skills" / bereich).iterdir() if p.is_dir()):
            kopie = ROOT / "plugins" / plugin / "skills" / skill.name
            assert kopie.is_dir() and not kopie.is_symlink(), kopie
            assert (kopie / "SKILL.md").read_bytes() == (skill / "SKILL.md").read_bytes(), kopie


def test_geaenderte_plugin_kopie_laesst_check_scheitern(kopie):
    (kopie / COACH / "SKILL.md").write_text("von Hand geändert\n", encoding="utf-8")
    lauf = pruefe(kopie)
    assert lauf.returncode == 1
    assert f"{COACH}/SKILL.md: differs from skills/coach/coach/SKILL.md" in lauf.stdout


def test_plugin_eintrag_als_textdatei_wird_gemeldet(kopie):
    """So sieht ein Symlink nach einem Klon unter Windows mit core.symlinks=false aus."""
    shutil.rmtree(kopie / COACH)
    (kopie / COACH).write_text("../../../skills/coach/coach", encoding="utf-8")
    assert f"{COACH}: not a folder, copy skills/coach/coach (scripts/skripte_spiegeln.py)" in sp.plugin_abweichungen(kopie)


def test_symlink_im_plugin_wird_gemeldet(kopie):
    shutil.rmtree(kopie / COACH)
    (kopie / COACH).symlink_to("../../../skills/coach/coach")
    lauf = pruefe(kopie)
    assert lauf.returncode == 1 and f"{COACH}: symlink, copy the folder instead" in lauf.stdout


def test_fehlender_und_fremder_skill_im_plugin_werden_gemeldet(kopie):
    shutil.rmtree(kopie / COACH)
    shutil.copytree(kopie / "skills/assistant/minutes", kopie / "plugins/mentor-skills-coach/skills/minutes")
    fehler = sp.plugin_abweichungen(kopie)
    assert "plugins/mentor-skills-coach: skill coach missing" in fehler
    assert "plugins/mentor-skills-coach/skills/minutes: does not belong in mentor-skills-coach" in fehler


def test_fremde_und_fehlende_datei_in_der_plugin_kopie(kopie):
    (kopie / COACH / "alt.md").write_text("", encoding="utf-8")
    (kopie / QUOTE / "scripts/geld.py").unlink()
    fehler = sp.plugin_abweichungen(kopie)
    assert f"{COACH}/alt.md: not in skills/coach/coach, remove it" in fehler
    assert f"{QUOTE}/scripts/geld.py: copy of skills/backoffice/backoffice-quote/scripts/geld.py missing" in fehler


def test_spiegeln_bringt_jede_aenderung_bis_ins_plugin(kopie):
    """Erst die Skripte in die Skills, dann die Skills in die Plugins: eine Änderung an backoffice/
    kommt in einem Lauf bis in plugins/ an."""
    (kopie / "backoffice/vorgang.py").write_text("# neu\n", encoding="utf-8")
    (kopie / "skills/coach/coach/SKILL.md").write_text("neu\n", encoding="utf-8")
    shutil.rmtree(kopie / COACH)
    (kopie / COACH).write_text("../../../skills/coach/coach", encoding="utf-8")
    shutil.copytree(kopie / "skills/assistant/minutes", kopie / "plugins/mentor-skills-coach/skills/minutes")
    sp.spiegeln(kopie)
    assert sp.abweichungen(kopie) + sp.plugin_abweichungen(kopie) == []
    assert (kopie / QUOTE / "scripts/vorgang.py").read_text(encoding="utf-8") == "# neu\n"
    assert (kopie / COACH / "SKILL.md").read_text(encoding="utf-8") == "neu\n"
    assert not (kopie / "plugins/mentor-skills-coach/skills/minutes").exists()


def test_fehlender_bereich_loescht_das_plugin_nicht(kopie):
    """Review 1fu: Fehlt skills/<bereich> ganz (Tippfehler in PLUGINS, halber Checkout), meldet das Skript es
    und lässt die Kopien im Plugin stehen, statt sie als fremd zu löschen."""
    shutil.rmtree(kopie / "skills/coach")
    sp.plugins_spiegeln(kopie)
    assert (kopie / COACH / "SKILL.md").is_file()
    assert "skills/coach: folder missing, fix PLUGINS in scripts/skripte_spiegeln.py" in sp.plugin_abweichungen(kopie)


def test_fremder_symlink_im_plugin_wird_einmal_gemeldet(kopie):
    (kopie / "plugins/mentor-skills-coach/skills/alt").symlink_to("../../../skills/coach/coach")
    fehler = [f for f in sp.plugin_abweichungen(kopie) if "skills/alt" in f]
    assert fehler == ["plugins/mentor-skills-coach/skills/alt: does not belong in mentor-skills-coach"]
