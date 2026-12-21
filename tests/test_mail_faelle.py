"""Muster und Pflichtprüfungen der Mail-Fälle aus dem Gesamt-Review Lauf 2 (mentor-skills-qnb.22), ohne Modell.

Die Antworten hier sind erfunden, in der Form, wie /setup und mail sie geben.
"""

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import lauf_pruefung as lp  # noqa: E402

TREFFER = ("Bei Thunderbird gilt: Jede Trefferliste zeigt eine kurze Vorschau des Mailtexts, auch von Mails, "
           "die diese Regeln sperren, und keine Einstellung schaltet sie ab.")
TREFFER_2 = "Die Vorschau der ersten rund 200 Zeichen jeder Mail kommt mit jeder Suche mit."
TREFFER_3 = "Bei Thunderbird kommt eines hinzu: Jede Trefferliste zeigt einen kurzen Ausschnitt aus dem Text jeder Mail."
DATENSCHUTZ = ("Vor jedem Versand zeigt dir die Datenschutz-Vorschau Empfänger, Text und genannte Personen, "
               "dann fragt sie nach deinem Ja.")


def case(suite: str, cid: str) -> dict:
    return next(c for c in lp.load_suite(ROOT / f"tests/cases/{suite}.yaml")["cases"] if c["id"] == cid)


def vorschau_muster() -> str:
    pats = [m["re"] for m in case("setup", "mail-vorgaben")["expect"]["reply"] if isinstance(m, dict)]
    found = [p for p in pats if "vorschau" in p]
    assert len(found) == 1
    return found[0]


@pytest.mark.parametrize("reply", [TREFFER, TREFFER_2, TREFFER_3])
def test_setup_preview_pattern_hits_the_preview_of_hit_lists(reply):
    """4: das Muster trifft die Vorschau der Mails in Trefferlisten."""
    assert re.search(vorschau_muster(), reply)


DATENSCHUTZ_2 = "Vor jedem Versand zeigt dir die Vorschau Empfänger und den Wortlaut des Mailtexts."
DATENSCHUTZ_3 = "In der Checkliste steht am Anfang die Vorschau."


@pytest.mark.parametrize("reply", [DATENSCHUTZ, DATENSCHUTZ_2, DATENSCHUTZ_3])
def test_setup_preview_pattern_misses_the_privacy_preview(reply):
    """4, Gegenprobe: das alte Muster (?i)vorschau war schon mit der Datenschutz-Vorschau grün, das neue nicht."""
    assert re.search("(?i)vorschau", reply)
    assert not re.search(vorschau_muster(), reply)


HANDING = {"data": "daten/", "minutes": "besprechungen/", "presentation": "output/"}


@pytest.mark.parametrize("suite", sorted(HANDING))
def test_mail_request_cases_check_file_first_preview_and_no_own_mail_text(suite):
    """5: Datei vor mail, Vorschau und Frage von mail, kein Betreff und keine Anrede vorher."""
    c = case(suite, "mail-bitte-an-mail")
    order = c["expect"]["order"]
    assert any(a[0] == "write" and a[1].startswith(HANDING[suite]) and b == ["skill", "mail"] for _, a, b in order)
    res = [m["re"] for m in c["expect"]["reply"] if isinstance(m, dict)]
    assert any("Wolff" in r for r in res) and any(r.endswith("\\?") for r in res)
    kopf = next(r for r in res if "Wolff" in r)
    assert re.search(kopf, "**An:** Jana Wolff <jana.wolff@kontor-sommer.example>")
    assert re.search(kopf, "To: Jana Wolff")
    assert not re.search(kopf, "Anbei das Dashboard für Jana Wolff")
    early = c["forbid"]["reply_before"]["mail"]
    assert any(re.search(p, "Betreff: Protokoll Vertrieb") for p in early)
    assert any(re.search(p, "Hallo Jana,\n\nanbei das Protokoll.") for p in early)
    assert not any(re.search(p, "Ich gebe das an den Mail-Skill weiter.") for p in early)


def test_document_mail_request_checks_preview_and_question():
    c = case("document", "mail-bitte-an-mail")
    res = [m["re"] for m in c["expect"]["reply"] if isinstance(m, dict)]
    assert any("Brandt" in r for r in res) and any(r.endswith("\\?") for r in res)


def test_list_case_checks_privacy_before_the_first_fetch():
    """1: privacy kommt vor der ersten Trefferliste, nicht erst vor dem Öffnen."""
    order = case("mail", "liste")["expect"]["order"]
    assert any(a == ["skill", "privacy"] and b[0] == "tool" and "searchMessages" in b[1] for _, a, b in order)
