"""Sperre bei sensiblen Daten und Verschlusssachen in privacy „read“ (mentor-skills-qnb.25), ohne Modell.

Die Läufe (tests/cases/privacy.yaml, minutes.yaml, mail.yaml) prüfen das Verhalten; hier steht der
Wortlaut, auf dem es beruht. Entscheidung Adrian 21. und 22.12.2026 (Notizen am Bead).
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = (ROOT / "skills/base/privacy/SKILL.md").read_text(encoding="utf-8")
FALLBACK = (ROOT / "docs/agents/fallback-rules.md").read_text(encoding="utf-8")


def section(title: str) -> str:
    m = re.search(rf"^## {re.escape(title)}\n(.*?)(?=^## |\Z)", TEXT, re.MULTILINE | re.DOTALL)
    assert m, f"Abschnitt {title} fehlt"
    return " ".join(m.group(1).split())


READ = "read: a file, transcript, table or slide from the user, or mails"


def test_plan_note_is_checked_before_the_hint():
    step = section(READ)
    assert "`data_kind: classified`" in step and "`data_kind: sensitive`" in step
    assert step.index("`data_kind: classified`") < step.index("**Plan note present**")
    assert step.index("`data_kind: sensitive`") < step.index("**Plan note present**")


def test_classified_blocks_all_content_work_and_refers_to_it():
    """Verschlusssache: kein Skill liest etwas, auch keine neue Mail; nur Verweis an die IT (ai-access: kein Paket passt)."""
    step = section(READ)
    block = step[step.index("`data_kind: classified`"):step.index("`data_kind: sensitive`")]
    assert "no plan" in block and "IT" in block
    assert "no content work" in block
    assert "no new mail" in block
    assert "for the rest of the session" in block


def test_sensitive_without_decision_reads_nothing_but_lets_a_new_mail_go_on():
    step = section(READ)
    block = step[step.index("`data_kind: sensitive`"):step.index("**Plan note present**")]
    assert "`decision_on_site` not `yes`" in block
    assert "read nothing" in block
    assert "data protection officer" in block and "management" in block
    assert "check my AI access" in block
    assert "a new mail" in block


def test_caller_with_nothing_to_read_gets_only_the_plan_note_check():
    """/mail ruft privacy auch vor einer neuen Mail; dann kein Hinweis, nur die Prüfung des Vermerks."""
    step = section(READ)
    assert "nothing to read" in step
    assert "only this check applies" in step


def test_fallback_carries_the_block_too():
    """Lädt privacy nicht, hält der gemeinsame Rückfall-Block die Sperre (Wortlaut für alle Skills)."""
    m = re.search(r"<!-- fallback:privacy -->\n```\n(.*?)```", FALLBACK, re.S)
    assert m
    block = m.group(1)
    assert "data_kind: classified" in block and "data_kind: sensitive" in block
    assert "IT" in block and "data protection officer" in block


def test_meeting_transcript_gets_the_hint_without_looking():
    """Lauf minutes-geschaeftsdaten: privacy kommt vor dem Lesen, also kein Blick in die Datei möglich."""
    step = section(READ)
    assert "(the caller is `minutes`) name the participants: give the hint without looking too" in step
