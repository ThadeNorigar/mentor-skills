"""Check-first mit vorhandener Datenart (mentor-skills-qnb.26, Befund 1), ohne Modell.

Der Prüfweg ließ `data_kind` und `decision_on_site` weg: Schrieb er den Vermerk neu, fehlte die
Datenart und /mail las sensible Mails ohne Entscheidung. Umgekehrt fragte er nie nach der
Entscheidung, `open` blieb für immer. Die Fälle in tests/cases/ai-access.yaml prüfen das Verhalten.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = (ROOT / "skills/base/ai-access/SKILL.md").read_text(encoding="utf-8")


def section(title: str) -> str:
    m = re.search(rf"^## {re.escape(title)}\n(.*?)(?=^## |\Z)", TEXT, re.MULTILINE | re.DOTALL)
    assert m, f"Abschnitt {title} fehlt"
    return " ".join(m.group(1).split())


def test_check_first_laesst_die_datenart_nicht_weg():
    note = section("The plan note")
    assert "check-first path skip" not in note
    assert "Only an approved company AI (question 1) skips question 2: leave both fields out" in note
    assert "The check keeps `data_kind` and `decision_on_site` of an existing note unchanged" in note


def test_check_schreibt_den_vermerk_mit_der_datenart():
    check = section("Check")
    assert "keep `data_kind` and `decision_on_site` as they stand" in check


def test_check_fragt_bei_offener_entscheidung_nach():
    check = section("Check")
    m = re.search(r"\*\*Decision on site\.\*\* (.*?)\d\. \*\*Result", check)
    assert m, "Schritt Decision on site vor Result fehlt"
    step = m.group(1)
    assert "`data_kind: sensitive` with `decision_on_site: open`" in step
    assert "data protection officer" in step and "management" in step
    assert "`decision_on_site: yes`" in step
    assert "leave `open`" in step
