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
    assert step.index("`data_kind: classified`") < step.index("**Your access is checked**")
    assert step.index("`data_kind: sensitive`") < step.index("**Your access is checked**")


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
    block = step[step.index("`data_kind: sensitive`"):step.index("**Your access is checked**")]
    assert "`decision_on_site` not `yes`" in block
    assert "other caller reads nothing" in block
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


def test_block_covers_reply_forward_sort_and_only_sensitive_with_yes_passes():
    """Übernommen aus den qnb.12-Tests für /mail: Umfang der Sperre und wer durchgeht."""
    step = section(READ)
    assert "a summary, a reply, a forward, sorting, the sent check" in step
    assert ("Any other `data_kind` (`business`, `customer-clause`), none, or `sensitive` with "
            "`decision_on_site: yes`:** no block") in step


def test_caller_with_nothing_to_read_is_named_before_the_block_wording():
    step = section(READ)
    block = step[step.index("`data_kind: sensitive`"):]
    assert block.index("a caller with nothing to read goes on") < block.index("Say in at most three sentences")


def test_minutes_stops_when_privacy_blocks():
    text = " ".join((ROOT / "skills/assistant/minutes/SKILL.md").read_text(encoding="utf-8").split())
    assert "When `privacy` blocks the read, read nothing and write no minutes." in text


# --- Schluss-Review 24.12. (mentor-skills-qnb.29): classified sperrt jede Inhaltsarbeit ---


def _fallback_block() -> str:
    m = re.search(r"<!-- fallback:privacy -->\n```\n(.*?)```", FALLBACK, re.S)
    assert m
    return m.group(1)


def test_classified_line_holds_also_when_privacy_loaded():
    """Befund 2: Ein Skill ohne Datei (Memo in document) ruft privacy nie; die Sperre steht darum
    in jedem Skill selbst, vor dem Rückfall und ohne dessen Bedingung (Adrian, qnb.25)."""
    block = _fallback_block()
    erste = block.splitlines()[0]
    assert erste.startswith("Plan note in setup/preferences.md with data_kind: classified, whether or not")
    assert "Privacy fallback (if the privacy skill did not load)" not in erste
    for wort in ("no content work", "no memo", "no history entry", "no new mail", "no text to copy",
                 "at most two sentences", "then end", "IT"):
        assert wort in erste, wort


def test_classified_blocks_store_and_share_too():
    """Befund 2: Verlauf schreiben (store) und Versand (share) sperrt classified wie das Lesen."""
    assert "`data_kind: classified`" in section("store: writing to the coaching history")
    assert "`data_kind: classified`" in section("share: mail, cloud tool from setup/tools.md, survey to respondents")


def test_a_correction_by_ai_access_applies_from_then_on():
    """Befund 8: Korrigiert ai-access den Vermerk in derselben Sitzung, gilt der neue."""
    step = section(READ)
    block = step[step.index("`data_kind: classified`"):step.index("`data_kind: sensitive`")]
    assert "`ai-access` changes the plan note" in block and "the new note applies" in block
    erste = _fallback_block().splitlines()[0]
    assert "ai-access changes the plan note" in erste and "the new note applies" in erste
