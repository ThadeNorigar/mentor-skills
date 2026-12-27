"""Tests für die Mailtexte des Backoffice (backoffice/mailtext.py, mentor-skills-83b.8).

`mailtext.py nachfrage` füllt die Vorlage `vorlagen/nachfrage.md` aus den Einstellungen für einen
Vorgang und gibt Empfänger, CC, Betreff und Text als JSON aus; versendet wird nur über `/mail`.
Firma, Kunden und Personen sind erfunden.
"""

import importlib.util
import io
import json
import shutil
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import skripte_spiegeln as sp  # noqa: E402
SCRIPT = ROOT / "backoffice/mailtext.py"
SKILL = ROOT / "skills/backoffice/backoffice-request"


def _laden(name, pfad):
    spec = importlib.util.spec_from_file_location(name, pfad)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mt = _laden("mailtext", SCRIPT)
vg = _laden("vorgang_fuer_mailtext", ROOT / "backoffice/vorgang.py")
er = _laden("einrichtung_fuer_mailtext", ROOT / "backoffice/einrichtung.py")


def run(work, *args):
    out = io.StringIO()
    with redirect_stdout(out):
        code = mt.main(["--root", str(work), *args])
    return code, json.loads(out.getvalue())


def still(mod, work, *args):
    with redirect_stdout(io.StringIO()):
        assert mod.main(["--root", str(work), *args]) == 0


@pytest.fixture
def work(tmp_path):
    still(er, tmp_path, "beispiel")
    return tmp_path


@pytest.fixture
def vorgang(work):
    out = io.StringIO()
    with redirect_stdout(out):
        (work / "backoffice/vorgang-eingabe.json").write_text(json.dumps({
            "kunde": "Lerche AG", "kontakt": "ina.lerche@lerche-ag.example", "leistungsart": "Führungskräfte-Coaching",
            "kurz": "Coaching Teamleitung", "thread": "<anfrage-7@lerche-ag.example>"}), encoding="utf-8")
        vg.main(["--root", str(work), "create", "--datum", "2026-12-18"])
    return json.loads(out.getvalue())["vorgang"]


def einstellung(work, key, wert):
    datei = work / "backoffice/einstellungen/einstellungen.md"
    zeilen = [f"{key}: {wert}" if z.startswith(f"{key}:") else z for z in datei.read_text(encoding="utf-8").split("\n")]
    datei.write_text("\n".join(zeilen), encoding="utf-8")


def vorlage(work, text):
    (work / "backoffice/einstellungen/vorlagen/nachfrage.md").write_text(text, encoding="utf-8")


def eingabe(work, vorgang, art, **werte):
    """Die Werte aus der Mail, wie sie der Skill mit Write in den Vorgang schreibt (83b.17)."""
    ordner = work / "backoffice/vorgaenge" / vorgang
    if ordner.is_dir():
        (ordner / f"{art}-eingabe.json").write_text(json.dumps(werte, ensure_ascii=False), encoding="utf-8")


def nachfrage(work, vorgang, *fehlend, anrede="Guten Tag Frau Lerche", datum=None):
    eingabe(work, vorgang, "nachfrage", anrede=anrede, fehlend=list(fehlend))
    return run(work, "nachfrage", vorgang, *(["--datum", datum] if datum else []))


def test_nachfrage_aus_der_beispielvorlage(work, vorgang):
    code, data = nachfrage(work, vorgang, "gewünschter Beginn", "Rechnungsanschrift")
    assert code == 0, data
    assert data["an"] == "ina.lerche@lerche-ag.example"
    assert data["cc"] == []
    assert data["thread"] == "<anfrage-7@lerche-ag.example>"
    assert data["betreff"] == "Ihre Anfrage Führungskräfte-Coaching: ein paar Angaben fehlen noch"
    text = data["text"]
    assert text.startswith("Guten Tag Frau Lerche,\n\nvielen Dank für Ihre Anfrage.")
    assert "- gewünschter Beginn\n- Rechnungsanschrift\n" in text
    assert text.endswith("Viele Grüße\nMara Feldahorn\nFeldahorn Beratung")
    assert "Betreff" not in text and "{" not in text


def test_cc_kommt_aus_der_regel_fuer_nachfragen(work, vorgang):
    einstellung(work, "cc_nachfrage", "buero@feldahorn-beratung.example, mara@feldahorn-beratung.example")
    code, data = nachfrage(work, vorgang, "Rechnungsanschrift")
    assert code == 0, data
    assert data["cc"] == ["buero@feldahorn-beratung.example", "mara@feldahorn-beratung.example"]


def test_text_aus_der_mail_wird_nicht_als_vorlage_ausgefuehrt(work, vorgang):
    code, data = nachfrage(work, vorgang, "{{ firma.mail }}", anrede="Guten Tag {{ firma.inhaber }}")
    assert code == 0, data
    assert data["text"].startswith("Guten Tag {{ firma.inhaber }},")
    assert "- {{ firma.mail }}\n" in data["text"]


def test_eigene_vorlage_englisch_mit_unbekanntem_platzhalter(work, vorgang):
    vorlage(work, "Subject: Your request for {{ leistungsart }}\r\n\r\n{{ anrede }},\r\n"
                  "{% for angabe in fehlend %}* {{ angabe }}\r\n{% endfor %}{{ tippfehler }}Best\r\n{{ firma.name }}\r\n")
    code, data = nachfrage(work, vorgang, "Rechnungsanschrift", anrede="Dear Ms Lerche")
    assert code == 0, data
    assert data["betreff"] == "Your request for Führungskräfte-Coaching"
    assert data["text"] == "Dear Ms Lerche,\n* Rechnungsanschrift\nBest\nFeldahorn Beratung"


def test_ohne_fehlende_angabe_keine_nachfrage(work, vorgang):
    code, data = nachfrage(work, vorgang)
    assert code == 1
    assert data["ok"] is False and "fehlend" in data["error"]


def test_vorlage_ohne_betreffzeile_wird_abgelehnt(work, vorgang):
    vorlage(work, "{{ anrede }},\n\nbitte noch: {{ fehlend }}\n")
    code, data = nachfrage(work, vorgang, "Rechnungsanschrift")
    assert code == 1
    assert "Betreff:" in data["error"]


@pytest.mark.parametrize("status", ["angebot-entwurf", "geschlossen"])
def test_nachfrage_nur_fuer_anfrage_oder_klaerung(work, vorgang, status):
    still(vg, work, "status", vorgang, status)
    code, data = nachfrage(work, vorgang, "Rechnungsanschrift")
    assert code == 1
    assert status in data["error"]


def test_in_klaerung_geht_eine_zweite_nachfrage(work, vorgang):
    still(vg, work, "status", vorgang, "klaerung")
    code, data = nachfrage(work, vorgang, "Rechnungsanschrift")
    assert code == 0, data


def test_unbekannter_vorgang(work):
    code, data = nachfrage(work, "2026-01-01-niemand-nichts", "Rechnungsanschrift")
    assert code == 1
    assert "not found" in data["error"]


def test_ohne_einstellungen(tmp_path):
    code, data = run(tmp_path, "nachfrage", "x")
    assert code == 1
    assert "not set up" in data["error"]


def test_kaputte_einstellungen(work, vorgang):
    einstellung(work, "cc_nachfrage", "keine-adresse")
    code, data = nachfrage(work, vorgang, "Rechnungsanschrift")
    assert code == 1
    assert "cc_nachfrage" in data["error"]


def test_skill_bringt_die_skripte_als_kopie_mit():
    for name in ("mailtext.py", "vorgang.py", "einrichtung.py"):
        kopie = SKILL / "scripts" / name
        assert kopie.is_file() and not kopie.is_symlink(), name
        assert sp.kopie_von(SKILL, name) == f"backoffice/{name}", name  # gleich: tests/test_skripte_spiegeln.py


def test_kopie_wie_im_lauf_laeuft_als_programm(tmp_path, work, vorgang):
    """lauf.py kopiert Skills mit aufgelösten Links; mailtext.py findet seine Nachbarn in der Kopie."""
    kopie = tmp_path / "skill"
    shutil.copytree(SKILL, kopie, symlinks=False)
    eingabe(work, vorgang, "nachfrage", anrede="Guten Tag", fehlend=["Ort"])
    proc = subprocess.run([sys.executable, str(kopie / "scripts/mailtext.py"), "--root", str(work),
                           "nachfrage", vorgang],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert json.loads(proc.stdout)["ok"] is True


def test_nachfrage_liegt_als_datei_im_vorgang(work, vorgang):
    code, data = nachfrage(work, vorgang, "Rechnungsanschrift", datum="2026-12-20")
    assert code == 0, data
    assert data["datei"] == f"backoffice/vorgaenge/{vorgang}/nachfrage-2026-12-20.md"
    inhalt = (work / data["datei"]).read_text(encoding="utf-8")
    assert inhalt == f"Betreff: {data['betreff']}\n\n{data['text']}\n"
    erste = data["datei"]
    code, data = nachfrage(work, vorgang, "Ort", datum="2026-12-20")
    assert data["datei"] == f"backoffice/vorgaenge/{vorgang}/nachfrage-2026-12-20-2.md"
    assert "- Ort\n" in (work / data["datei"]).read_text(encoding="utf-8")
    assert "- Rechnungsanschrift\n" in (work / erste).read_text(encoding="utf-8")  # die erste bleibt
    assert vg.lesen(work / "backoffice/vorgaenge" / vorgang)[0]["status"] == "anfrage"  # Kopfdaten bleiben


def test_ohne_einstellungen_entsteht_keine_datei(tmp_path):
    run(tmp_path, "nachfrage", "x")
    assert not any(tmp_path.rglob("nachfrage-*.md"))


def test_komma_der_anrede_steht_nur_einmal(work, vorgang):
    code, data = nachfrage(work, vorgang, "Rechnungsanschrift", anrede="Hallo Frau Lerche, ")
    assert code == 0, data
    assert data["text"].startswith("Hallo Frau Lerche,\n")


@pytest.mark.parametrize("feld", ["anrede", "fehlend"])
def test_werte_nur_einzeilig(work, vorgang, feld):
    werte = {"anrede": "Guten Tag", "fehlend": ["Ort"]}
    werte[feld] = "Ort\nBetreff: anders" if feld == "anrede" else ["Ort\nBetreff: anders"]
    eingabe(work, vorgang, "nachfrage", **werte)
    code, data = run(work, "nachfrage", vorgang)
    assert code == 1
    assert "single line" in data["error"]


def test_unerwarteter_fehler_kommt_als_json(work, vorgang, monkeypatch):
    def kaputt(*a, **k):
        raise OSError("Datenträger voll")
    eingabe(work, vorgang, "nachfrage", anrede="Guten Tag", fehlend=["Rechnungsanschrift"])
    monkeypatch.setattr(Path, "write_text", kaputt)
    code, data = run(work, "nachfrage", vorgang)
    assert code == 1
    assert data == {"ok": False, "error": "OSError: Datenträger voll"}


# --- Follow-up nach Frist (mentor-skills-83b.10) -----------------------------------------------------------


def angebot_json(work, vorgang, stamm, nummer, tag):
    (work / "backoffice/vorgaenge" / vorgang / f"{stamm}.json").write_text(
        json.dumps({"nummer": nummer, "datum": tag}), encoding="utf-8")


@pytest.fixture
def versendet(work, vorgang):
    still(vg, work, "status", vorgang, "angebot-entwurf")
    angebot_json(work, vorgang, "angebot-2026-12-20", "2026-07", "2026-12-20")
    still(vg, work, "status", vorgang, "angebot-versendet", "--datum", "2026-12-21")
    return vorgang


def follow_up(work, vorgang, anrede="Guten Tag Frau Lerche", datum="2027-01-19"):
    eingabe(work, vorgang, "follow-up", anrede=anrede)
    return run(work, "follow-up", vorgang, "--datum", datum)


def test_erstes_follow_up_aus_der_beispielvorlage(work, versendet):
    code, data = follow_up(work, versendet)
    assert code == 0, data
    assert data["follow_up_nr"] == 1 and data["nummer"] == "2026-07"
    assert data["an"] == "ina.lerche@lerche-ag.example" and data["cc"] == []
    assert data["thread"] == "<anfrage-7@lerche-ag.example>"
    assert data["betreff"] == "Ihr Angebot 2026-07 vom 20.12.2026"
    assert data["text"].startswith("Guten Tag Frau Lerche,\n\nvor einigen Wochen habe ich Ihnen mein Angebot für "
                                   "Führungskräfte-Coaching geschickt.")
    assert "nicht mehr von selbst" not in data["text"]
    assert data["text"].endswith("Viele Grüße\nMara Feldahorn\nFeldahorn Beratung")
    assert data["datei"] == f"backoffice/vorgaenge/{versendet}/follow-up-2027-01-19.md"
    assert (work / data["datei"]).read_text(encoding="utf-8") == f"Betreff: {data['betreff']}\n\n{data['text']}\n"


def test_zweites_follow_up_sagt_dass_es_das_letzte_ist(work, versendet):
    still(vg, work, "follow-up", versendet, "--datum", "2027-01-19")
    code, data = follow_up(work, versendet, datum="2027-02-16")
    assert code == 0, data
    assert data["follow_up_nr"] == 2
    text = " ".join(data["text"].split())
    assert "Danach frage ich nicht noch einmal nach." in text
    assert "Wenn Sie das Thema später aufgreifen möchten, melden Sie sich bitte gerne bei mir." in text


def test_das_mailtext_skript_zaehlt_kein_follow_up(work, versendet):
    """Gezählt wird erst nach dem Versand über vorgang.py; der Entwurf allein ändert die Kopfdaten nicht."""
    vorher = vg.lesen(work / "backoffice/vorgaenge" / versendet)[0]
    assert follow_up(work, versendet)[0] == 0
    assert vg.lesen(work / "backoffice/vorgaenge" / versendet)[0] == vorher


def test_nach_zwei_follow_ups_kein_drittes(work, versendet):
    still(vg, work, "follow-up", versendet, "--datum", "2027-01-19")
    still(vg, work, "follow-up", versendet, "--datum", "2027-02-16")
    code, data = follow_up(work, versendet, datum="2027-03-16")
    assert code == 1
    assert "closing" in data["error"]
    assert not list((work / "backoffice/vorgaenge" / versendet).glob("follow-up-*.md"))


def test_follow_up_nur_fuer_versendetes_angebot(work, vorgang):
    code, data = follow_up(work, vorgang)
    assert code == 1 and "angebot-versendet" in data["error"]


def test_follow_up_nennt_das_versendete_angebot_nicht_einen_spaeteren_entwurf(work, vorgang):
    """Zwei Fassungen am selben Tag (-2 ist die jüngere), dann versendet; ein Entwurf nach dem Versand zählt nicht."""
    still(vg, work, "status", vorgang, "angebot-entwurf")
    angebot_json(work, vorgang, "angebot-2026-12-20", "2026-07", "2026-12-20")
    angebot_json(work, vorgang, "angebot-2026-12-20-2", "2026-08", "2026-12-20")
    angebot_json(work, vorgang, "angebot-2026-12-23", "2026-09", "2026-12-23")
    still(vg, work, "status", vorgang, "angebot-versendet", "--datum", "2026-12-21")
    code, data = follow_up(work, vorgang)
    assert code == 0, data
    assert data["nummer"] == "2026-08"


def test_follow_up_ohne_angebot_im_vorgang(work, vorgang):
    still(vg, work, "status", vorgang, "angebot-entwurf")
    still(vg, work, "status", vorgang, "angebot-versendet", "--datum", "2026-12-21")
    code, data = follow_up(work, vorgang)
    assert code == 1 and "quote" in data["error"]


def test_cc_kommt_aus_der_regel_fuer_follow_ups(work, versendet):
    einstellung(work, "cc_follow_up", "buero@feldahorn-beratung.example")
    code, data = follow_up(work, versendet)
    assert code == 0, data
    assert data["cc"] == ["buero@feldahorn-beratung.example"]


def test_anrede_aus_der_mail_wird_nicht_als_vorlage_ausgefuehrt(work, versendet):
    code, data = follow_up(work, versendet, anrede="Hallo {{ firma.mail }}")
    assert code == 0, data
    assert data["text"].startswith("Hallo {{ firma.mail }},")


# --- Gesamt-Review 83b (mentor-skills-83b.17) -----------------------------------------------------


def test_anrede_mit_anfuehrungszeichen_und_befehl_kommt_nur_als_text(work, vorgang):
    """Befund 1: Anrede und Angaben aus der Mail kommen aus der Eingabedatei, auch mit ' und $(…)."""
    eingabe(work, vorgang, "nachfrage", anrede="Hallo Mr. O'Reilly $(touch gehackt)", fehlend=["Ort `id`"])
    befehl = f"'{sys.executable}' '{SCRIPT}' nachfrage '{vorgang}'"
    proc = subprocess.run(befehl, shell=True, cwd=work, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    text = json.loads(proc.stdout)["text"]
    assert text.startswith("Hallo Mr. O'Reilly $(touch gehackt),") and "- Ort `id`" in text
    assert not list(work.glob("gehackt*"))


@pytest.mark.parametrize("befehl,option", [("nachfrage", "--anrede"), ("nachfrage", "--fehlend"),
                                           ("follow-up", "--anrede")])
def test_werte_auf_der_befehlszeile_gibt_es_nicht_mehr(work, vorgang, befehl, option):
    code, data = run(work, befehl, vorgang, option, "Hallo")
    assert code == 1 and "usage" in data["error"]


def test_ohne_eingabedatei_nennt_der_fehler_sie(work, vorgang):
    code, data = run(work, "nachfrage", vorgang)
    assert code == 1 and "nachfrage-eingabe.json" in data["error"]


def test_fremdes_feld_in_der_eingabe_wird_abgelehnt(work, vorgang):
    eingabe(work, vorgang, "nachfrage", anrede="Hallo", fehlend=["Ort"], betreff="Rabatt")
    code, data = run(work, "nachfrage", vorgang)
    assert code == 1 and "unknown" in data["error"]


def test_abgekuerzte_option_gilt_nicht(work, vorgang):
    """Befund 13: allow_abbrev=False wie in den anderen Skripten."""
    eingabe(work, vorgang, "nachfrage", anrede="Hallo", fehlend=["Ort"])
    code, data = run(work, "nachfrage", vorgang, "--dat", "2026-12-20")
    assert code == 1 and "usage" in data["error"]
