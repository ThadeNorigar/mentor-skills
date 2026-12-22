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
HOECHSTENS_ZEICHEN = 700
# Letzter Stand mit den vollen Anhängen; Herkunftsangaben nennen ihn.
STAND = "1a95d69"


def anhaenge():
    return sorted(ANHAENGE.glob("*.md"))


def test_es_gibt_die_achtzehn_anhaenge_der_v1_noch_als_verweis():
    # Hält auch die übrigen Tests ehrlich: ohne Anhänge liefen sie leer durch.
    assert len(anhaenge()) == 18


def test_jeder_anhang_traegt_den_vermerk():
    ohne = [p.name for p in anhaenge() if VERMERK not in p.read_text(encoding="utf-8")]
    assert ohne == []


def test_jeder_vermerk_zeigt_auf_gebaute_skill_und_testfaelle():
    for p in anhaenge():
        text = p.read_text(encoding="utf-8")
        name = p.stem
        skill = re.search(rf"skills/[\w-]+/{re.escape(name)}/SKILL\.md", text)
        assert skill, f"{p.name}: kein Verweis auf skills/<plugin>/{name}/SKILL.md"
        assert (ROOT / skill.group(0)).is_file(), f"{p.name}: {skill.group(0)} fehlt"
        faelle = f"tests/cases/{name}.yaml"
        assert faelle in text, f"{p.name}: kein Verweis auf {faelle}"
        assert (ROOT / faelle).is_file(), f"{p.name}: {faelle} fehlt"


def test_kein_anhang_traegt_noch_eine_beschreibung():
    lang = [p.name for p in anhaenge()
            if len(p.read_text(encoding="utf-8").splitlines()) > HOECHSTENS_ZEILEN
            or len(p.read_text(encoding="utf-8")) > HOECHSTENS_ZEICHEN]
    assert lang == []


def test_niemand_verweist_mehr_auf_den_inhalt_eines_anhangs():
    """Außerhalb der Spec nennt keine Datei einen Anhang als Pfad; gültig ist die SKILL.md."""
    spec = ROOT / "docs" / "specs"
    fundstellen = []
    for p in [ROOT / "CLAUDE.md", ROOT / "README.md", ROOT / "GLOSSARY.md",
              *ROOT.glob("docs/**/*.md"), *ROOT.glob("tests/cases/*.yaml"),
              *ROOT.glob("tests/fixtures/**/*.md"), *ROOT.glob("skills/**/*.md")]:
        if p.is_relative_to(spec) and p.name.startswith("2026-11-26-mentor-skills-v1"):
            continue
        if p.is_relative_to(ANHAENGE):
            continue
        if "2026-11-26-mentor-skills-v1/" in p.read_text(encoding="utf-8"):
            fundstellen.append(str(p.relative_to(ROOT)))
    assert fundstellen == []


def test_testfaelle_nennen_einen_anhang_nur_mit_stand_und_gueltiger_skill_md():
    """Herkunft „aus Anhang x.md“ ist Geschichte: Sie trägt den Stand, die Datei nennt die SKILL.md."""
    namen = {p.stem for p in anhaenge()}
    fehler = []
    for y in sorted(ROOT.glob("tests/cases/*.yaml")):
        text = y.read_text(encoding="utf-8")
        for zeile in text.splitlines():
            treffer = re.search(r"Anhang\s+#?\s*([\w-]+)\.md", zeile)
            if treffer and treffer.group(1) in namen and STAND not in zeile:
                fehler.append(f"{y.name}: {zeile.strip()}")
        if y.stem in namen and re.search(r"Anhang\s+#?\s*[\w-]+\.md", text):
            if not re.search(rf"Gültig ist skills/[\w-]+/{re.escape(y.stem)}/SKILL\.md", text):
                fehler.append(f"{y.name}: nennt die gültige SKILL.md nicht")
    assert fehler == []
