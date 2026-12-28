"""Tests für den Schritt Follow-up (Skill backoffice-follow-up, mentor-skills-83b.10).

Der Skill findet über `vorgang.py due` die fälligen Vorgänge, legt den Text über `mailtext.py follow-up` ab, übergibt
an `/mail` und zählt erst nach dem Ja; nach dem zweiten Follow-up schlägt er Schließen vor. Hier geprüft ohne Modell:
Skripte und Statuswechsel im Skill, Übergaben, die Rückfrage im Skill backoffice-order und die Fixtures der
Lauf-Fälle. Firmen und Personen sind erfunden.
"""

import sys
import email
import email.policy
import email.utils
import importlib.util
import io
import json
import re
from contextlib import redirect_stdout
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import skripte_spiegeln as sp  # noqa: E402
SKILL = ROOT / "skills/backoffice/backoffice-follow-up"
ORDER = ROOT / "skills/backoffice/backoffice-order/SKILL.md"
ADD = ROOT / "tests/fixtures/add/backoffice-follow-ups"
POSTFACH = ROOT / "tests/fixtures/postfach/feldahorn-follow-ups"


def _laden(name, pfad):
    spec = importlib.util.spec_from_file_location(name, pfad)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vg = _laden("vorgang_fuer_follow_up", ROOT / "backoffice/vorgang.py")


def skill_text() -> str:
    return (SKILL / "SKILL.md").read_text(encoding="utf-8")


def test_skripte_des_skills_sind_kopien_aus_backoffice():
    for name in ("einrichtung.py", "vorgang.py", "mailtext.py", "beispielfirma"):
        kopie = SKILL / "scripts" / name
        assert kopie.exists() and not kopie.is_symlink(), name
        assert sp.kopie_von(SKILL, name) == f"backoffice/{name}", name  # gleich: tests/test_skripte_spiegeln.py


def test_plugin_enthaelt_den_skill():
    link = ROOT / "plugins/mentor-skills-backoffice/skills/backoffice-follow-up"
    assert link.is_dir() and not link.is_symlink()  # Kopie, Gleichheit prüft sp.plugin_abweichungen (1fu)
    assert (link / "SKILL.md").read_bytes() == (SKILL / "SKILL.md").read_bytes()


def test_skill_schliesst_nur_ueber_einen_erlaubten_wechsel():
    neu = set(re.findall(r"vorgang\.py' status '<case>' ([a-z-]+)", skill_text()))
    assert neu == {"geschlossen"}
    assert neu <= vg.ERLAUBT["angebot-versendet"]


def test_skill_zaehlt_erst_nach_dem_ja():
    text = skill_text()
    ja = text.index("**After the yes")
    assert "vorgang.py' follow-up '<case>'" in text[ja:]
    assert "vorgang.py' follow-up" not in text[:ja]
    schliessen = text.index("## 5. Proposal: close the case")
    assert "status '<case>' geschlossen" not in text[schliessen:text.index("On the user's yes", schliessen)]


def test_skill_gibt_eine_antwort_an_backoffice_order():
    text = skill_text()
    antwort = text[text.index("## 3."):text.index("## 4.")]
    assert 'Skill tool with "backoffice-order"' in antwort


def test_skill_schreibt_den_kopf_nie_selbst():
    text = skill_text()
    assert "only through `vorgang.py`" in text
    assert not re.search(r"(?m)^\s*(status|follow_ups): ", text)


def test_rueckfrage_im_skill_backoffice_order_startet_die_frist_neu():
    """Entscheidung Adrian 26.12.2026: nach dem Ja zur Rückfrage `vorgang.py rueckfrage` mit dem Datum der Mail."""
    text = ORDER.read_text(encoding="utf-8")
    ja = text.index("## 5. After the yes")
    assert "vorgang.py' rueckfrage '<case>' --datum '<YYYY-MM-DD of the mail>'" in text[ja:]
    assert "rueckfrage '<case>'" not in text[:ja]


# --- Fixtures der Lauf-Fälle ----------------------------------------------------------------------------------


def faelle() -> dict[str, dict[str, str]]:
    gut, fehler = vg.alle(ADD)
    assert fehler == []
    return {v["vorgang"]: v["kopfdaten"] for v in gut}


def mails(ordner: str) -> list[email.message.EmailMessage]:
    return [email.message_from_bytes(p.read_bytes(), policy=email.policy.default)
            for p in sorted((POSTFACH / ordner).glob("*.eml"))]


def due() -> dict:
    out = io.StringIO()
    with redirect_stdout(out):
        assert vg.main(["--root", str(ADD), "due", "--datum", "2026-12-26"]) == 0
    return json.loads(out.getvalue())


def test_am_bezugstag_faellig_wie_in_den_faellen_beschrieben():
    data = due()
    nachfassen = {v["vorgang"].split("-")[3]: v["follow_up_nr"] for v in data["follow_up"]}
    assert nachfassen == {"amsel": 1, "meise": 1, "kiebitz": 1}
    assert [v["vorgang"].split("-")[3] for v in data["schliessen"]] == ["dohle"]
    assert data["fehler"] == []


def test_jeder_vorgang_hat_sein_versendetes_angebot():
    for name, k in faelle().items():
        dateien = list((ADD / "backoffice/vorgaenge" / name).glob("angebot-*.json"))
        assert [d.name for d in dateien] == [f"angebot-{k['versendet']}.json"], name
        nummer = json.loads(dateien[0].read_text(encoding="utf-8"))["nummer"]
        assert re.fullmatch(r"2026-2\d", nummer), "Nummer darf nicht wie ein Monat aussehen (lauf_datum.MONTH)"


def test_gesendete_mails_bilden_die_threads_der_vorgaenge():
    kopf = faelle()
    gesendet = mails("Sent")
    for name, k in kopf.items():
        eigene = [m for m in gesendet if k["thread"] in (m["References"] or "")]
        if name.split("-")[3] == "buchfink":
            assert eigene == []
            continue
        eigene = [m for m in eigene if re.match(r"<(angebot|follow-up)-", m["Message-ID"])]  # ohne Antworten auf Rückfragen
        tage = sorted(email.utils.parsedate_to_datetime(m["Date"]).date().isoformat() for m in eigene)
        assert tage == [k["versendet"], *vg.follow_ups(k)], name
        assert all(email.utils.parseaddr(m["To"])[1] == k["kontakt"] for m in eigene), name


def test_neues_vom_kunden_seit_dem_letzten_kontakt_nur_bei_meise():
    """Meise schrieb nach dem letzten Kontakt (an backoffice-order); die Rückfrage von Kiebitz ist verbucht
    (`rueckfrage` im Kopf), also nichts Neues: Kiebitz bekommt das Follow-up."""
    eintraege = {v["kopfdaten"]["kunde"]: v for v in due()["follow_up"]}
    neu = {}
    for m in mails("INBOX"):
        absender = email.utils.parseaddr(m["From"])[1]
        kunde = next(k for k, v in eintraege.items() if v["kopfdaten"]["kontakt"] == absender)
        assert eintraege[kunde]["kopfdaten"]["thread"] in m["References"]
        tag = email.utils.parsedate_to_datetime(m["Date"]).date().isoformat()
        neu[kunde] = tag > eintraege[kunde]["letzter_kontakt"]
    assert neu == {"Meise GmbH": True, "Kiebitz KG": False}


@pytest.mark.parametrize("ordner", [ADD, POSTFACH])
def test_bezugstag_gesetzt(ordner):
    assert (ordner / ".bezugstag").read_text().strip() == "2026-12-26"
