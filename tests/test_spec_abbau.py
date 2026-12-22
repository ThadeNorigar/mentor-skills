"""Abbau der Spec-Anhänge (mentor-skills-h9m.11): Nach dem Bau gelten nur die gebauten
`SKILL.md` und die Testfälle. Jeder Anhang der Spec V1 ist ein Verweis mit dem Vermerk
„ersetzt durch skills/…“, der auf vorhandene Dateien zeigt; Inhalt trägt er keinen mehr."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANHAENGE = ROOT / "docs" / "specs" / "2026-11-26-mentor-skills-v1"
VERMERK = "ersetzt durch skills/"
# Ein Verweis hat Überschrift, Vermerk und Fundstelle der Git-Geschichte, mehr nicht.
HOECHSTENS_ZEILEN = 8


def anhaenge():
    return sorted(ANHAENGE.glob("*.md"))


def test_es_gibt_die_achtzehn_anhaenge_der_v1_noch_als_verweis():
    assert len(anhaenge()) == 18


def test_jeder_anhang_traegt_den_vermerk():
    ohne = [p.name for p in anhaenge() if VERMERK not in p.read_text(encoding="utf-8")]
    assert ohne == []


def test_jeder_vermerk_zeigt_auf_gebaute_skill_und_testfaelle():
    for p in anhaenge():
        text = p.read_text(encoding="utf-8")
        name = p.stem
        skill = re.search(rf"skills/(base|assistant|coach)/{re.escape(name)}/SKILL\.md", text)
        assert skill, f"{p.name}: kein Verweis auf skills/<plugin>/{name}/SKILL.md"
        assert (ROOT / skill.group(0)).is_file(), f"{p.name}: {skill.group(0)} fehlt"
        faelle = f"tests/cases/{name}.yaml"
        assert faelle in text, f"{p.name}: kein Verweis auf {faelle}"
        assert (ROOT / faelle).is_file(), f"{p.name}: {faelle} fehlt"


def test_kein_anhang_traegt_noch_eine_beschreibung():
    lang = [p.name for p in anhaenge()
            if len(p.read_text(encoding="utf-8").splitlines()) > HOECHSTENS_ZEILEN]
    assert lang == []


def test_niemand_verweist_mehr_auf_den_inhalt_eines_anhangs():
    """Testfälle, Fixtures und Projektanleitung nennen die gebaute SKILL.md, nicht den Anhang."""
    fundstellen = []
    for p in [ROOT / "CLAUDE.md", *ROOT.glob("tests/cases/*.yaml"),
              *ROOT.glob("tests/fixtures/**/*.md"), *ROOT.glob("skills/**/*.md")]:
        if "2026-11-26-mentor-skills-v1/" in p.read_text(encoding="utf-8"):
            fundstellen.append(str(p.relative_to(ROOT)))
    assert fundstellen == []
