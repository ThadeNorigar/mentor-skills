"""Abbau des Epics mentor-skills-qnb (/mail), Kriterium aus qnb.14: Im Skillset gibt es genau
einen Mail-Weg, den Skill mail. Kein anderer Skill ruft ein Sende- oder Entwurfswerkzeug eines
Postfachs oder die Mail-Skripte auf; wer ein Ergebnis per Mail weitergibt, ruft mail.

Ausnahme ist setup: Sein Katalog nennt die Werkzeugnamen, damit die Einrichtung sie freigibt oder
sperrt. Die Fälle dazu, dass die Bitte wirklich bei mail landet, stehen in tests/cases
(assistant mail-*, document, minutes, presentation, data mail-bitte-an-mail)."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
MAIL = SKILLS / "base" / "mail"
EINRICHTUNG = SKILLS / "base" / "setup"

# Sende- und Entwurfswerkzeuge der Mail-Werkzeuge aus setup/catalog.md, die Skripte von mail und
# die Wege an einem Postfach vorbei.
VERSAND = re.compile(
    r"sendMail|send-mail|send-draft-message|reply-mail-message|forwardMessage|replyToMessage"
    r"|create-draft-email|create-reply-draft|create-forward-draft|eml_draft|outlook_com"
    r"|\.Send\(|\bsmtp\b|\bsendmail\b|mailto:",
    re.IGNORECASE,
)


def dateien():
    for p in sorted(SKILLS.rglob("*")):
        if p.is_file() and p.suffix in {".md", ".py", ".yaml"}:
            yield p


def test_die_suche_findet_den_versand_in_mail_selbst():
    """Hält die Suche ehrlich: Ohne Treffer in mail liefe der Abbau-Test leer durch."""
    treffer = {p.name for p in dateien() if p.is_relative_to(MAIL) and VERSAND.search(p.read_text(encoding="utf-8"))}
    assert {"write.md", "outlook-com.md", "thunderbird-mcp.md"} <= treffer


def test_kein_mail_versand_ausserhalb_von_mail():
    fundstellen = []
    for p in dateien():
        if p.is_relative_to(MAIL) or p.is_relative_to(EINRICHTUNG):
            continue
        for n, zeile in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if VERSAND.search(zeile):
                fundstellen.append(f"{p.relative_to(ROOT)}:{n}")
    assert fundstellen == []


def test_wer_per_mail_weitergibt_ruft_mail():
    """Jeder Abschnitt **Mail:** in einem anderen Skill gibt an mail ab."""
    ohne = []
    for p in sorted(SKILLS.glob("*/*/SKILL.md")):
        if p.parent == MAIL:
            continue
        text = p.read_text(encoding="utf-8")
        if "**Mail:**" in text and 'Skill tool with "mail"' not in text:
            ohne.append(p.parent.name)
    assert ohne == []
