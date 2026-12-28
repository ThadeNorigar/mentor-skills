"""Tests für den Schritt Auftragsbestätigung (Skill backoffice-order, mentor-skills-83b.11).

Der Skill liest die Antwort eines Kunden auf ein versendetes Angebot, schlägt Zusage, Rückfrage oder
Absage mit dem tragenden Satz vor und setzt den Status erst nach dem Ja über vorgang.py. Hier geprüft
ohne Modell: dass die Statuswechsel im Skill erlaubt sind, dass /backoffice an ihn übergibt und dass
Zusatzordner und Test-Postfach der Lauf-Fälle zusammenpassen. Firmen und Personen sind erfunden.
"""

import sys
import email
import email.policy
import email.utils
import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import skripte_spiegeln as sp  # noqa: E402
SKILL = ROOT / "skills/backoffice/backoffice-order"
ENTRY = ROOT / "skills/backoffice/backoffice/SKILL.md"
ADD = ROOT / "tests/fixtures/add/backoffice-antworten"
POSTFACH = ROOT / "tests/fixtures/postfach/feldahorn-antworten"

_spec = importlib.util.spec_from_file_location("vorgang_fuer_antwort", ROOT / "backoffice/vorgang.py")
vg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vg)


def skill_text() -> str:
    return (SKILL / "SKILL.md").read_text(encoding="utf-8")


def test_skill_setzt_nur_status_die_vom_versendeten_angebot_erlaubt_sind():
    """Zusage wird beauftragt, Absage abgesagt; beides geht nur über vorgang.py und nur aus angebot-versendet."""
    neu = set(re.findall(r"vorgang\.py' status '<case>' ([a-z-]+)", skill_text()))
    assert neu == {"beauftragt", "abgesagt"}
    assert neu <= vg.ERLAUBT["angebot-versendet"]


def test_skill_schreibt_den_kopf_nie_selbst():
    text = skill_text()
    assert "only through `vorgang.py`" in text
    assert not re.search(r"(?m)^\s*status: ", text), "kein Kopf-Beispiel im Skill, das zum Selbstschreiben verleitet"


def test_skill_fragt_vor_dem_statuswechsel():
    """Der Vorschlag endet mit einer Frage; der Statuswechsel steht erst im Abschnitt nach dem Ja."""
    text = skill_text()
    vorschlag = text.index("## 4. Proposal")
    ja = text.index("## 5. After the yes")
    assert vorschlag < ja
    assert "status '<case>'" not in text[:ja]
    assert "your turn ends there" in text[vorschlag:ja].lower()


def test_skripte_des_skills_sind_kopien_aus_backoffice():
    for name in ("einrichtung.py", "vorgang.py", "beispielfirma"):
        kopie = SKILL / "scripts" / name
        assert kopie.exists() and not kopie.is_symlink(), name
        assert sp.kopie_von(SKILL, name) == f"backoffice/{name}", name  # gleich: tests/test_skripte_spiegeln.py


def test_plugin_enthaelt_den_skill():
    link = ROOT / "plugins/mentor-skills-backoffice/skills/backoffice-order"
    assert link.is_dir() and not link.is_symlink()  # Kopie, Gleichheit prüft sp.plugin_abweichungen (1fu)
    assert (link / "SKILL.md").read_bytes() == (SKILL / "SKILL.md").read_bytes()


def test_einstieg_uebergibt_an_jeden_schritt_des_backoffice():
    """Jeder gebaute Skill unter skills/backoffice (außer dem Einstieg) steht in der Übergabetabelle."""
    text = ENTRY.read_text(encoding="utf-8")
    tabelle = {m for m in re.findall(r"(?m)^\|[^\n]*\| `([a-z-]+)` \|$", text)}
    gebaut = {p.name for p in (ROOT / "skills/backoffice").iterdir() if (p / "SKILL.md").is_file()} - {"backoffice"}
    assert tabelle == gebaut


def test_einstieg_kennt_keinen_ungebauten_schritt_mehr():
    """Mit dem Follow-up (83b.10) ist jeder Schritt gebaut; der Satz über ungebaute Schritte ist abgebaut."""
    text = ENTRY.read_text(encoding="utf-8")
    assert "not built" not in text


def faelle() -> dict[str, dict[str, str]]:
    gut, fehler = vg.alle(ADD)
    assert fehler == []
    return {v["vorgang"]: v["kopfdaten"] for v in gut}


def antworten() -> list[email.message.EmailMessage]:
    return [email.message_from_bytes(p.read_bytes(), policy=email.policy.default)
            for p in sorted((POSTFACH / "INBOX").glob("*.eml"))]


def test_zusatzordner_hat_nur_versendete_angebote_mit_thread():
    kopf = faelle()
    assert len(kopf) == 4
    for name, k in kopf.items():
        assert k["status"] == "angebot-versendet", name
        assert k["thread"].startswith("<") and k["thread"].endswith(">"), name
        assert k["follow_up_faellig"], name


def test_jede_antwort_gehoert_genau_zu_einem_vorgang_und_kommt_nach_dem_versand():
    kopf = faelle()
    mails = antworten()
    assert len(mails) == len(kopf)
    getroffen = set()
    for m in mails:
        bezug = f"{m['In-Reply-To'] or ''} {m['References'] or ''}"
        passend = [n for n, k in kopf.items() if k["thread"] in bezug]
        assert len(passend) == 1, m["Subject"]
        k = kopf[passend[0]]
        assert email.utils.parseaddr(m["From"])[1] == k["kontakt"], m["Subject"]
        assert email.utils.parsedate_to_datetime(m["Date"]).date().isoformat() > k["versendet"], m["Subject"]
        getroffen.add(passend[0])
    assert getroffen == set(kopf)


def test_versendete_angebote_liegen_im_gesendet_ordner():
    """Jede Antwort zitiert eine Mail, die es gibt: das Angebot in Sent, als Antwort auf die Anfrage."""
    ids = {email.message_from_bytes(p.read_bytes(), policy=email.policy.default)["Message-ID"]
           for p in (POSTFACH / "Sent").glob("*.eml")}
    for m in antworten():
        assert m["In-Reply-To"] in ids, m["Subject"]


@pytest.mark.parametrize("ordner", [ADD, POSTFACH])
def test_bezugstag_gesetzt(ordner):
    assert (ordner / ".bezugstag").read_text().strip() == "2026-12-25"
