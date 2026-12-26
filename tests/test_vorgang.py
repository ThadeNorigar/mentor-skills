"""Tests für die Vorgangs-Skripte des Backoffice (backoffice/vorgang.py, mentor-skills-83b.5).

Ein Vorgang ist ein Ordner unter `backoffice/vorgaenge/` im Arbeitsordner, Kopfdaten in
`vorgang.md`, geschrieben nur vom Skript. Firma, Kunden und Personen sind erfunden.
"""

import importlib.util
import io
import json
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "backoffice/vorgang.py"
_spec = importlib.util.spec_from_file_location("vorgang", SCRIPT)
vg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vg)


def run(work, *args):
    out = io.StringIO()
    with redirect_stdout(out):
        code = vg.main(["--root", str(work), *args])
    return code, json.loads(out.getvalue())


@pytest.fixture
def work(tmp_path):
    return tmp_path


def eingabe(work, **werte):
    """Die Eingabe eines neuen Vorgangs, wie sie der Skill mit Write schreibt (83b.17: nie auf die Befehlszeile)."""
    datei = work / "backoffice/vorgang-eingabe.json"
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_text(json.dumps({k: v for k, v in werte.items() if v is not None}, ensure_ascii=False),
                     encoding="utf-8")
    return datei


def create(work, datum=None, **werte):
    eingabe(work, **werte)
    return run(work, "create", *(["--datum", datum] if datum else []))


def anlegen(work, **extra):
    werte = {"kunde": "Kranich & Söhne GmbH", "kontakt": "lena.mohn@kranich-beispiel.de",
             "leistungsart": "workshop", "kurz": "Teamtag Frühjahr", "datum": "2026-12-01"}
    werte.update(extra)
    code, data = create(work, **werte)
    assert code == 0, data
    return data["vorgang"]


def test_anlegen_legt_ordner_an_und_lesen_liefert_kopfdaten(work):
    name = anlegen(work, thread="<a1@kranich-beispiel.de>")
    assert name == "2026-12-01-kranich-soehne-gmbh-teamtag-fruehjahr"
    assert (work / "backoffice/vorgaenge" / name / "vorgang.md").is_file()
    code, data = run(work, "read", name)
    assert code == 0
    kopf = data["kopfdaten"]
    assert kopf["status"] == "anfrage"
    assert kopf["kunde"] == "Kranich & Söhne GmbH"
    assert kopf["kontakt"] == "lena.mohn@kranich-beispiel.de"
    assert kopf["leistungsart"] == "workshop"
    assert kopf["thread"] == "<a1@kranich-beispiel.de>"
    assert kopf["angelegt"] == "2026-12-01"
    assert kopf["versendet"] == ""


@pytest.mark.parametrize("fehlt", ["kunde", "kontakt", "leistungsart", "kurz"])
def test_anlegen_ohne_pflichtangabe_wird_abgelehnt(work, fehlt):
    werte = {"kunde": "Kranich GmbH", "kontakt": "info@kranich-beispiel.de", "leistungsart": "coaching",
             "kurz": "Führung"}
    del werte[fehlt]
    code, data = create(work, **werte)
    assert code == 1 and data["ok"] is False
    assert fehlt in data["error"]
    assert not (work / "backoffice/vorgaenge").exists() or not any((work / "backoffice/vorgaenge").iterdir())


def kopf_ersetzen(work, name, alt, neu):
    datei = work / "backoffice/vorgaenge" / name / "vorgang.md"
    datei.write_text(datei.read_text(encoding="utf-8").replace(alt, neu, 1), encoding="utf-8")


def test_lesen_mit_fehlender_kopfzeile_meldet_sie(work):
    name = anlegen(work)
    kopf_ersetzen(work, name, "leistungsart: workshop\n", "")
    code, data = run(work, "read", name)
    assert code == 1
    assert "head data missing" in data["error"] and "leistungsart" in data["error"]


def test_lesen_mit_leerem_pflichtwert_meldet_ihn(work):
    name = anlegen(work)
    kopf_ersetzen(work, name, "kunde: Kranich & Söhne GmbH", "kunde:")
    code, data = run(work, "read", name)
    assert code == 1 and "kunde" in data["error"]


def test_lesen_ohne_kopf_meldet_kaputte_datei(work):
    name = anlegen(work)
    (work / "backoffice/vorgaenge" / name / "vorgang.md").write_text("Nur Text.\n", encoding="utf-8")
    code, data = run(work, "read", name)
    assert code == 1 and "head" in data["error"]


@pytest.mark.parametrize("name", ["../draussen", "a/b", "..", ""])
def test_lesen_nimmt_nur_ordnernamen(work, name):
    code, data = run(work, "read", name)
    assert code == 1 and data["ok"] is False


# Entscheidung Adrian 25.12.2026 (Notiz an mentor-skills-83b.5), hier unabhängig vom Skript abgeschrieben.
ALLE = ["anfrage", "klaerung", "angebot-entwurf", "angebot-versendet", "beauftragt",
        "vertrag-versendet", "abgeschlossen", "abgesagt", "geschlossen"]
ERLAUBT = {
    ("anfrage", "klaerung"), ("anfrage", "angebot-entwurf"),
    ("klaerung", "angebot-entwurf"),
    ("angebot-entwurf", "angebot-versendet"),
    ("angebot-versendet", "angebot-entwurf"), ("angebot-versendet", "beauftragt"),
    ("angebot-versendet", "abgesagt"),
    ("beauftragt", "vertrag-versendet"), ("beauftragt", "abgeschlossen"),
    ("vertrag-versendet", "abgeschlossen"),
} | {(s, "geschlossen") for s in ["anfrage", "klaerung", "angebot-entwurf", "angebot-versendet",
                                   "beauftragt", "vertrag-versendet"]}


def setze_status(work, name, status):
    """Schreibt den Status direkt, als Ausgangslage für einen Wechsel."""
    datei = work / "backoffice/vorgaenge" / name / "vorgang.md"
    text = datei.read_text(encoding="utf-8")
    import re
    datei.write_text(re.sub(r"^status: .*$", f"status: {status}", text, count=1, flags=re.M), encoding="utf-8")


@pytest.mark.parametrize("alt,neu", sorted(ERLAUBT))
def test_erlaubter_statuswechsel(work, alt, neu):
    name = anlegen(work)
    setze_status(work, name, alt)
    code, data = run(work, "status", name, neu, "--datum", "2026-12-10")
    assert code == 0, data
    assert data["kopfdaten"]["status"] == neu
    assert run(work, "read", name)[1]["kopfdaten"]["status"] == neu


@pytest.mark.parametrize("alt,neu", sorted((a, n) for a in ALLE for n in ALLE if (a, n) not in ERLAUBT))
def test_ungueltiger_statuswechsel_wird_abgelehnt_und_aendert_nichts(work, alt, neu):
    name = anlegen(work)
    setze_status(work, name, alt)
    vorher = (work / "backoffice/vorgaenge" / name / "vorgang.md").read_text(encoding="utf-8")
    code, data = run(work, "status", name, neu)
    assert code == 1
    assert "not allowed" in data["error"]
    assert (work / "backoffice/vorgaenge" / name / "vorgang.md").read_text(encoding="utf-8") == vorher


def test_unbekannter_status_wird_abgelehnt(work):
    name = anlegen(work)
    code, data = run(work, "status", name, "erledigt")
    assert code == 1 and "unknown status" in data["error"]


def test_statuswechsel_laesst_den_text_stehen(work):
    name = anlegen(work)
    datei = work / "backoffice/vorgaenge" / name / "vorgang.md"
    datei.write_text(datei.read_text(encoding="utf-8") + "\n## Notizen\nTermin im März gewünscht.\n", encoding="utf-8")
    run(work, "status", name, "klaerung")
    assert "Termin im März gewünscht." in run(work, "read", name)[1]["text"]


def versendet(work, tag="2026-12-01", **extra):
    name = anlegen(work, **extra)
    run(work, "status", name, "angebot-entwurf")
    code, data = run(work, "status", name, "angebot-versendet", "--datum", tag)
    assert code == 0, data
    return name


def test_versand_setzt_versanddatum_und_frist_28_tage(work):
    name = versendet(work, "2026-12-01")
    kopf = run(work, "read", name)[1]["kopfdaten"]
    assert kopf["versendet"] == "2026-12-01"
    assert kopf["follow_up_faellig"] == "2026-12-29"


def test_frist_ist_einstellbar(work):
    name = anlegen(work)
    run(work, "status", name, "angebot-entwurf")
    run(work, "status", name, "angebot-versendet", "--datum", "2026-12-01", "--frist-tage", "14")
    assert run(work, "read", name)[1]["kopfdaten"]["follow_up_faellig"] == "2026-12-15"


@pytest.mark.parametrize("tage", ["0", "-3"])
def test_frist_muss_positiv_sein(work, tage):
    name = anlegen(work)
    run(work, "status", name, "angebot-entwurf")
    code, data = run(work, "status", name, "angebot-versendet", "--frist-tage", tage)
    assert code == 1 and "frist" in data["error"]


def test_follow_up_zaehlt_und_setzt_neue_frist_ab_follow_up(work):
    name = versendet(work, "2026-12-01")
    code, data = run(work, "follow-up", name, "--datum", "2026-12-30")
    assert code == 0, data
    kopf = data["kopfdaten"]
    assert kopf["follow_ups"] == "2026-12-30"
    assert kopf["follow_up_faellig"] == "2027-01-27"
    kopf = run(work, "follow-up", name, "--datum", "2027-01-28")[1]["kopfdaten"]
    assert kopf["follow_ups"] == "2026-12-30, 2027-01-28"
    assert kopf["follow_up_faellig"] == "2027-02-25"


def test_drittes_follow_up_wird_abgelehnt(work):
    name = versendet(work)
    run(work, "follow-up", name, "--datum", "2026-12-30")
    run(work, "follow-up", name, "--datum", "2027-01-28")
    code, data = run(work, "follow-up", name, "--datum", "2027-02-26")
    assert code == 1 and "2" in data["error"]


def test_follow_up_nur_bei_versendetem_angebot(work):
    name = anlegen(work)
    code, data = run(work, "follow-up", name)
    assert code == 1 and "angebot-versendet" in data["error"]


def test_follow_up_vor_dem_letzten_kontakt_wird_abgelehnt(work):
    name = versendet(work, "2026-12-01")
    code, data = run(work, "follow-up", name, "--datum", "2026-11-30")
    assert code == 1 and "before" in data["error"]


def test_faellig_listet_nur_faellige_und_schlaegt_schliessen_vor(work):
    frueh = versendet(work, "2026-11-01", kunde="Amsel AG")
    spaet = versendet(work, "2026-12-20", kunde="Buchfink KG")
    zweimal = versendet(work, "2026-10-01", kunde="Dohle eG")
    run(work, "follow-up", zweimal, "--datum", "2026-10-29")
    run(work, "follow-up", zweimal, "--datum", "2026-11-26")
    offen = anlegen(work, kunde="Elster GmbH")
    code, data = run(work, "due", "--datum", "2026-12-24")
    assert code == 0, data
    assert [v["vorgang"] for v in data["follow_up"]] == [frueh]
    assert data["follow_up"][0]["follow_up_nr"] == 1
    assert data["follow_up"][0]["faellig_seit"] == "2026-11-29"
    assert [v["vorgang"] for v in data["schliessen"]] == [zweimal]
    assert spaet not in json.dumps(data) and offen not in json.dumps(data)


def test_schliessen_erst_eine_frist_nach_dem_zweiten_follow_up(work):
    name = versendet(work, "2026-10-01")
    run(work, "follow-up", name, "--datum", "2026-10-29")
    run(work, "follow-up", name, "--datum", "2026-12-10")
    assert run(work, "due", "--datum", "2026-12-24")[1]["schliessen"] == []
    assert [v["vorgang"] for v in run(work, "due", "--datum", "2027-01-07")[1]["schliessen"]] == [name]


def test_faellig_am_stichtag_selbst(work):
    name = versendet(work, "2026-12-01")
    assert run(work, "due", "--datum", "2026-12-28")[1]["follow_up"] == []
    assert [v["vorgang"] for v in run(work, "due", "--datum", "2026-12-29")[1]["follow_up"]] == [name]


def test_neuer_entwurf_nach_aenderungswunsch_startet_frist_beim_neuen_versand(work):
    name = versendet(work, "2026-11-01")
    run(work, "follow-up", name, "--datum", "2026-11-29")
    run(work, "status", name, "angebot-entwurf")
    assert run(work, "due", "--datum", "2026-12-24")[1]["follow_up"] == []
    kopf = run(work, "status", name, "angebot-versendet", "--datum", "2026-12-05")[1]["kopfdaten"]
    assert kopf["versendet"] == "2026-12-05" and kopf["follow_ups"] == ""
    assert kopf["follow_up_faellig"] == "2027-01-02"


def test_beauftragt_beendet_die_frist(work):
    name = versendet(work, "2026-11-01")
    kopf = run(work, "status", name, "beauftragt")[1]["kopfdaten"]
    assert kopf["follow_up_faellig"] == "" and kopf["versendet"] == "2026-11-01"
    assert run(work, "due", "--datum", "2026-12-24")[1]["follow_up"] == []


def test_faellig_meldet_kaputten_vorgang_ohne_abbruch(work):
    gut = versendet(work, "2026-11-01", kunde="Amsel AG")
    kaputt = anlegen(work, kunde="Buchfink KG")
    (work / "backoffice/vorgaenge" / kaputt / "vorgang.md").write_text("kaputt\n", encoding="utf-8")
    code, data = run(work, "due", "--datum", "2026-12-24")
    assert code == 0
    assert [v["vorgang"] for v in data["follow_up"]] == [gut]
    assert [f["vorgang"] for f in data["fehler"]] == [kaputt]


def test_liste_aller_vorgaenge(work):
    a = anlegen(work, kunde="Amsel AG")
    b = versendet(work, kunde="Buchfink KG")
    code, data = run(work, "list")
    assert code == 0
    assert {v["vorgang"]: v["kopfdaten"]["status"] for v in data["vorgaenge"]} == {
        a: "anfrage", b: "angebot-versendet"}


def test_liste_ohne_ablage_ist_leer(work):
    code, data = run(work, "list")
    assert code == 0 and data["vorgaenge"] == [] and data["fehler"] == []


def test_kommandozeile_mit_json(work):
    eingabe(work, kunde="Kranich GmbH", kontakt="info@kranich-beispiel.de", leistungsart="coaching", kurz="Führung")
    proc = subprocess.run([sys.executable, str(SCRIPT), "--root", str(work), "create", "--datum", "2026-12-01"],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout)["vorgang"] == "2026-12-01-kranich-gmbh-fuehrung"
    proc = subprocess.run([sys.executable, str(SCRIPT), "--root", str(work), "status",
                           "2026-12-01-kranich-gmbh-fuehrung", "beauftragt"], capture_output=True, text=True)
    assert proc.returncode == 1 and json.loads(proc.stdout)["ok"] is False


def test_doppelter_vorgang_wird_nicht_ueberschrieben(work):
    anlegen(work)
    code, data = create(work, kunde="Kranich & Söhne GmbH", kontakt="x@kranich-beispiel.de",
                        leistungsart="workshop", kurz="Teamtag Frühjahr", datum="2026-12-01")
    assert code == 1 and "exists" in data["error"]
    # Review 83b.17: die Eingabe gilt einmal, auch beim Fehler; ein späteres create nimmt nie diese Kundendaten
    assert not (work / "backoffice/vorgang-eingabe.json").exists()
    code, data = run(work, "create", "--datum", "2026-12-02")
    assert code == 1 and "vorgang-eingabe.json missing" in data["error"]


def test_mehrzeiliger_wert_wird_abgelehnt(work):
    code, data = create(work, kunde="Kranich\nstatus: beauftragt", kontakt="x@kranich-beispiel.de",
                        leistungsart="workshop", kurz="Teamtag")
    assert code == 1 and "single line" in data["error"]


def test_falsches_datum_wird_abgelehnt(work):
    code, data = create(work, kunde="Kranich GmbH", kontakt="x@kranich-beispiel.de", leistungsart="workshop",
                        kurz="Teamtag", datum="1.12.2026")
    assert code == 1 and "ISO" in data["error"]


# Review mentor-skills-83b.5: jede Antwort ist JSON, und ein von Hand verbogener Kopf gilt als kaputt.

def test_bedienfehler_kommt_als_json(work):
    code, data = run(work, "status")
    assert code == 1 and data["ok"] is False and "usage" in data["error"]


def test_abgekuerzte_option_gilt_nicht(work):
    eingabe(work, kunde="Kranich GmbH", kontakt="x@kranich-beispiel.de", leistungsart="workshop", kurz="Teamtag")
    code, data = run(work, "create", "--dat", "2026-12-01")
    assert code == 1 and "usage" in data["error"]


def test_frist_nur_wo_sie_wirkt(work):
    code, data = run(work, "due", "--frist-tage", "14")
    assert code == 1 and "usage" in data["error"]


def test_unerwarteter_fehler_kommt_als_json(work):
    name = anlegen(work)
    (work / "backoffice/vorgaenge" / name / "vorgang.md").write_bytes(b"---\nstatus: \xff\n---\n")
    code, data = run(work, "read", name)
    assert code == 1 and data["ok"] is False


@pytest.mark.parametrize("feld,wert", [("versendet", "2026-1-5"), ("follow_up_faellig", "morgen"),
                                       ("angelegt", "1.12.2026"), ("follow_ups", "2026-12-30, bald")])
def test_datum_im_kopf_muss_iso_sein(work, feld, wert):
    name = versendet(work)
    datei = work / "backoffice/vorgaenge" / name / "vorgang.md"
    import re
    datei.write_text(re.sub(rf"^{feld}:.*$", f"{feld}: {wert}", datei.read_text(encoding="utf-8"), count=1,
                            flags=re.M), encoding="utf-8")
    code, data = run(work, "read", name)
    assert code == 1 and feld in data["error"]


@pytest.mark.parametrize("zusatz", ["status: beauftragt\n", "notiz: von Hand\n"])
def test_doppelter_oder_fremder_kopfschluessel_ist_kaputt(work, zusatz):
    name = anlegen(work)
    kopf_ersetzen(work, name, "kunde:", zusatz + "kunde:")
    code, data = run(work, "read", name)
    assert code == 1 and zusatz.split(":")[0] in data["error"]


@pytest.mark.parametrize("zeichen", ["\x0b", "\x0c", " ", "\x1c"])
def test_wert_mit_zeilentrenner_wird_abgelehnt(work, zeichen):
    code, data = create(work, kunde=f"Kranich{zeichen}GmbH", kontakt="x@kranich-beispiel.de",
                        leistungsart="workshop", kurz="Teamtag")
    assert code == 1 and "single line" in data["error"]


def test_datei_mit_bom_bleibt_lesbar(work):
    name = anlegen(work)
    datei = work / "backoffice/vorgaenge" / name / "vorgang.md"
    datei.write_bytes(b"\xef\xbb\xbf" + datei.read_bytes())
    code, data = run(work, "read", name)
    assert code == 0 and data["kopfdaten"]["status"] == "anfrage"


def test_versendet_ohne_frist_steht_unter_fehler(work):
    name = versendet(work, "2026-11-01")
    kopf_ersetzen(work, name, "follow_up_faellig: 2026-11-29", "follow_up_faellig:")
    data = run(work, "due", "--datum", "2026-12-24")[1]
    assert data["follow_up"] == [] and [f["vorgang"] for f in data["fehler"]] == [name]


def test_kunde_und_kurz_ohne_buchstaben_werden_abgelehnt(work):
    code, data = create(work, kunde="!!!", kontakt="x@kranich-beispiel.de", leistungsart="workshop", kurz="???",
                        datum="2026-12-01")
    assert code == 1 and "name" in data["error"]


# --- Frist aus den Einstellungen (mentor-skills-83b.6) -------------------------------------------

def einstellungen(work, zeile):
    datei = work / "backoffice/einstellungen/einstellungen.md"
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_text(f"---\nfirma: Feldahorn Beratung\n{zeile}\nzeiterfassung: keiner\n---\n\n# Einstellungen\n",
                     encoding="utf-8")


def test_frist_kommt_aus_den_einstellungen(work):
    einstellungen(work, "follow_up_tage: 21")
    name = anlegen(work)
    run(work, "status", name, "angebot-entwurf")
    data = run(work, "status", name, "angebot-versendet", "--datum", "2026-12-01")[1]
    assert data["kopfdaten"]["follow_up_faellig"] == "2026-12-22"
    data = run(work, "follow-up", name, "--datum", "2026-12-22")[1]
    assert data["kopfdaten"]["follow_up_faellig"] == "2027-01-12"


def test_frist_tage_im_aufruf_geht_vor_den_einstellungen(work):
    einstellungen(work, "follow_up_tage: 21")
    name = anlegen(work)
    run(work, "status", name, "angebot-entwurf")
    data = run(work, "status", name, "angebot-versendet", "--datum", "2026-12-01", "--frist-tage", "14")[1]
    assert data["kopfdaten"]["follow_up_faellig"] == "2026-12-15"


@pytest.mark.parametrize("zeile", ["follow_up_tage: vier Wochen", "follow_up_tage: 0", "follow_up_tage:"])
def test_kaputte_frist_in_den_einstellungen_wird_gemeldet(work, zeile):
    einstellungen(work, zeile)
    name = anlegen(work)
    run(work, "status", name, "angebot-entwurf")
    code, data = run(work, "status", name, "angebot-versendet", "--datum", "2026-12-01")
    assert code == 1 and "follow_up_tage" in data["error"]


def test_einstellungen_ohne_frist_nehmen_die_vorgabe(work):
    einstellungen(work, "inhaber: Mara Feldahorn")
    name = anlegen(work)
    run(work, "status", name, "angebot-entwurf")
    data = run(work, "status", name, "angebot-versendet", "--datum", "2026-12-01")[1]
    assert data["kopfdaten"]["follow_up_faellig"] == "2026-12-29"


@pytest.mark.parametrize("zeile", ["follow_up_tage : 21", "  follow_up_tage:21"])
def test_frist_aus_den_einstellungen_mit_leerzeichen(work, zeile):
    einstellungen(work, zeile)
    name = anlegen(work)
    run(work, "status", name, "angebot-entwurf")
    data = run(work, "status", name, "angebot-versendet", "--datum", "2026-12-01")[1]
    assert data["kopfdaten"]["follow_up_faellig"] == "2026-12-22"


def test_frist_aus_einstellungen_mit_windows_zeilenenden(work):
    einstellungen(work, "follow_up_tage: 21")
    datei = work / "backoffice/einstellungen/einstellungen.md"
    datei.write_bytes(datei.read_bytes().replace(b"\n", b"\r\n"))
    name = anlegen(work)
    run(work, "status", name, "angebot-entwurf")
    data = run(work, "status", name, "angebot-versendet", "--datum", "2026-12-01")[1]
    assert data["kopfdaten"]["follow_up_faellig"] == "2026-12-22"


def test_einstellungen_ohne_lesbaren_kopf_werden_gemeldet(work):
    datei = work / "backoffice/einstellungen/einstellungen.md"
    datei.parent.mkdir(parents=True)
    datei.write_text("follow_up_tage: 21\n", encoding="utf-8")
    name = anlegen(work)
    run(work, "status", name, "angebot-entwurf")
    code, data = run(work, "status", name, "angebot-versendet", "--datum", "2026-12-01")
    assert code == 1 and "head" in data["error"]


# --- Stand für den Einstieg /backoffice (mentor-skills-83b.7) ---------------------------------------


def test_stand_zaehlt_offene_vorgaenge_je_gruppe(work):
    neu = anlegen(work, kunde="Amsel AG")
    klaerung = anlegen(work, kunde="Buchfink KG")
    run(work, "status", klaerung, "klaerung")
    entwurf = anlegen(work, kunde="Dohle eG")
    run(work, "status", entwurf, "angebot-entwurf")
    faellig = versendet(work, "2026-11-01", kunde="Elster GmbH")
    wartet = versendet(work, "2026-12-20", kunde="Fink OHG")
    auftrag = versendet(work, "2026-11-01", kunde="Gimpel AG")
    run(work, "status", auftrag, "beauftragt")
    zu = anlegen(work, kunde="Häher KG")
    run(work, "status", zu, "geschlossen")
    code, data = run(work, "stand", "--datum", "2026-12-24")
    assert code == 0, data
    assert data["stichtag"] == "2026-12-24"
    assert data["zahlen"] == {"anfragen": 2, "entwuerfe": 1, "versendet": 2, "follow_up": 1,
                              "schliessen": 0, "beauftragt": 1, "fehler": 0}
    assert data["vorgaenge"]["anfragen"] == sorted([neu, klaerung])
    assert data["vorgaenge"]["versendet"] == sorted([faellig, wartet])
    assert data["vorgaenge"]["follow_up"] == [faellig]
    assert zu not in json.dumps(data)


def test_stand_nimmt_follow_ups_und_schliessen_aus_due(work):
    zweimal = versendet(work, "2026-10-01", kunde="Dohle eG")
    run(work, "follow-up", zweimal, "--datum", "2026-10-29")
    run(work, "follow-up", zweimal, "--datum", "2026-11-26")
    stand = run(work, "stand", "--datum", "2026-12-24")[1]
    due = run(work, "due", "--datum", "2026-12-24")[1]
    assert stand["vorgaenge"]["schliessen"] == [v["vorgang"] for v in due["schliessen"]] == [zweimal]
    assert stand["zahlen"]["follow_up"] == 0 and stand["zahlen"]["schliessen"] == 1


def test_stand_ohne_ablage_ist_null_ueberall(work):
    code, data = run(work, "stand")
    assert code == 0
    assert set(data["zahlen"].values()) == {0}
    assert data["fehler"] == []


def test_stand_meldet_kaputten_vorgang_einmal(work):
    gut = versendet(work, "2026-11-01", kunde="Amsel AG")
    kaputt = anlegen(work, kunde="Buchfink KG")
    (work / "backoffice/vorgaenge" / kaputt / "vorgang.md").write_text("kaputt\n", encoding="utf-8")
    code, data = run(work, "stand", "--datum", "2026-12-24")
    assert code == 0
    assert data["zahlen"]["fehler"] == 1 and [f["vorgang"] for f in data["fehler"]] == [kaputt]
    assert data["vorgaenge"]["follow_up"] == [gut]


def test_gruppen_decken_jeden_offenen_status_genau_einmal():
    status = [s for gruppe in vg.GRUPPEN.values() for s in gruppe]
    assert len(status) == len(set(status))
    assert set(status) == set(vg.STATUS) - vg.ENDE


# --- Rückfrage des Kunden (Entscheidung Adrian 26.12.2026, mentor-skills-83b.10) -------------------------


def test_rueckfrage_startet_die_frist_ab_ihrem_datum_neu(work):
    name = versendet(work, "2026-12-01")
    code, data = run(work, "rueckfrage", name, "--datum", "2026-12-20")
    assert code == 0, data
    kopf = data["kopfdaten"]
    assert kopf["follow_up_faellig"] == "2027-01-17"
    assert kopf["status"] == "angebot-versendet" and kopf["versendet"] == "2026-12-01"
    assert run(work, "due", "--datum", "2026-12-29")[1]["follow_up"] == []
    assert [v["vorgang"] for v in run(work, "due", "--datum", "2027-01-17")[1]["follow_up"]] == [name]


def test_rueckfrage_laesst_die_zahl_der_follow_ups_stehen(work):
    name = versendet(work, "2026-10-01")
    run(work, "follow-up", name, "--datum", "2026-10-29")
    run(work, "follow-up", name, "--datum", "2026-11-26")
    kopf = run(work, "rueckfrage", name, "--datum", "2026-12-10")[1]["kopfdaten"]
    assert kopf["follow_ups"] == "2026-10-29, 2026-11-26"
    assert kopf["follow_up_faellig"] == "2027-01-07"
    assert run(work, "due", "--datum", "2026-12-24")[1]["schliessen"] == []


def test_rueckfrage_vor_dem_letzten_follow_up_verschiebt_die_frist_nicht_nach_vorn(work):
    """Eine spät verbuchte Rückfrage, älter als das letzte Follow-up: Es zählt der letzte Kontakt."""
    name = versendet(work, "2026-11-01")
    run(work, "follow-up", name, "--datum", "2026-12-05")
    kopf = run(work, "rueckfrage", name, "--datum", "2026-11-20")[1]["kopfdaten"]
    assert kopf["follow_up_faellig"] == "2027-01-02"


def test_rueckfrage_nimmt_die_frist_aus_den_einstellungen(work):
    name = versendet(work, "2026-12-01")
    (work / "backoffice/einstellungen").mkdir(parents=True)
    (work / "backoffice/einstellungen/einstellungen.md").write_text("---\nfollow_up_tage: 14\n---\n", encoding="utf-8")
    kopf = run(work, "rueckfrage", name, "--datum", "2026-12-20")[1]["kopfdaten"]
    assert kopf["follow_up_faellig"] == "2027-01-03"


def test_rueckfrage_vor_dem_versand_wird_abgelehnt(work):
    name = versendet(work, "2026-12-01")
    code, data = run(work, "rueckfrage", name, "--datum", "2026-11-30")
    assert code == 1 and "before" in data["error"]


@pytest.mark.parametrize("status", ["anfrage", "beauftragt"])
def test_rueckfrage_nur_bei_versendetem_angebot(work, status):
    name = anlegen(work)
    setze_status(work, name, status)
    code, data = run(work, "rueckfrage", name, "--datum", "2026-12-20")
    assert code == 1 and "angebot-versendet" in data["error"]


def test_rueckfrage_steht_im_kopf_und_due_nennt_den_letzten_kontakt(work):
    """Review 83b.10: Der Skill liest den Thread ab dem letzten Kontakt; die Rückfrage gehört dazu, sonst fände er
    sie bei jeder Fälligkeit wieder und fasste nie nach."""
    name = versendet(work, "2026-12-01")
    kopf = run(work, "rueckfrage", name, "--datum", "2026-12-20")[1]["kopfdaten"]
    assert kopf["rueckfrage"] == "2026-12-20"
    eintrag = run(work, "due", "--datum", "2027-01-17")[1]["follow_up"][0]
    assert eintrag["letzter_kontakt"] == "2026-12-20"
    kopf = run(work, "follow-up", name, "--datum", "2027-01-18")[1]["kopfdaten"]
    assert run(work, "due", "--datum", "2027-02-15")[1]["follow_up"][0]["letzter_kontakt"] == "2027-01-18"


def test_follow_up_vor_der_rueckfrage_wird_abgelehnt(work):
    name = versendet(work, "2026-12-01")
    run(work, "rueckfrage", name, "--datum", "2026-12-20")
    code, data = run(work, "follow-up", name, "--datum", "2026-12-19")
    assert code == 1 and "before" in data["error"]


def test_neuer_versand_vergisst_die_rueckfrage(work):
    name = versendet(work, "2026-12-01")
    run(work, "rueckfrage", name, "--datum", "2026-12-20")
    run(work, "status", name, "angebot-entwurf")
    kopf = run(work, "status", name, "angebot-versendet", "--datum", "2026-12-22")[1]["kopfdaten"]
    assert kopf["rueckfrage"] == "" and kopf["follow_up_faellig"] == "2027-01-19"


def test_vorgang_ohne_zeile_rueckfrage_bleibt_lesbar(work):
    """Vorgänge von vor 83b.10 haben die Kopfzeile nicht; geschrieben wird sie beim nächsten Wechsel."""
    name = versendet(work, "2026-12-01")
    kopf_ersetzen(work, name, "rueckfrage: \n", "")
    code, data = run(work, "read", name)
    assert code == 0, data
    assert data["kopfdaten"]["rueckfrage"] == ""
    run(work, "rueckfrage", name, "--datum", "2026-12-20")
    assert "rueckfrage: 2026-12-20\n" in (work / "backoffice/vorgaenge" / name / "vorgang.md").read_text(encoding="utf-8")


# --- Gesamt-Review 83b (mentor-skills-83b.17) -----------------------------------------------------

def test_werte_aus_der_mail_brechen_nicht_aus_der_befehlszeile_aus(work):
    """Befund 1: O'Reilly, $(…) und Backticks kommen über die Eingabedatei; der Befehl des Skills trägt sie nicht."""
    kunde = "O'Reilly & Co. $(touch gehackt) `touch gehackt2`"
    eingabe(work, kunde=kunde, kontakt="o'reilly@oreilly.example", leistungsart="workshop", kurz="Tag $(id)",
            thread="<a'1$(touch gehackt3)@oreilly.example>")
    befehl = f"'{sys.executable}' '{SCRIPT}' create --datum '2026-12-01'"  # die Form aus dem Skill, mit Shell
    proc = subprocess.run(befehl, shell=True, cwd=work, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    data = json.loads(proc.stdout)
    assert data["kopfdaten"]["kunde"] == kunde
    assert data["kopfdaten"]["thread"] == "<a'1$(touch gehackt3)@oreilly.example>"
    assert not list(work.glob("gehackt*"))
    ordner = work / "backoffice/vorgaenge" / data["vorgang"]
    assert (ordner / "vorgang-eingabe.json").is_file() and not (work / "backoffice/vorgang-eingabe.json").exists()


@pytest.mark.parametrize("option", ["--kunde", "--kontakt", "--leistungsart", "--kurz", "--thread"])
def test_werte_auf_der_befehlszeile_gibt_es_nicht_mehr(work, option):
    eingabe(work, kunde="Kranich GmbH", kontakt="x@kranich-beispiel.de", leistungsart="workshop", kurz="Teamtag")
    code, data = run(work, "create", option, "Kranich")
    assert code == 1 and "usage" in data["error"]


def test_create_ohne_eingabedatei_nennt_sie(work):
    code, data = run(work, "create")
    assert code == 1 and "backoffice/vorgang-eingabe.json" in data["error"]


@pytest.mark.parametrize("inhalt,teil", [("[]", "object"), ("{kein json", "JSON"),
                                         ('{"kunde": 3, "kontakt": "x@y.de", "leistungsart": "a", "kurz": "b"}', "text"),
                                         ('{"kunde": "A", "kontakt": "x@y.de", "leistungsart": "a", "kurz": "b", '
                                          '"status": "beauftragt"}', "unknown")])
def test_kaputte_eingabe_wird_abgelehnt(work, inhalt, teil):
    datei = work / "backoffice/vorgang-eingabe.json"
    datei.parent.mkdir(parents=True)
    datei.write_text(inhalt, encoding="utf-8")
    code, data = run(work, "create")
    assert code == 1 and teil in data["error"]


def test_rueckfrage_mit_datum_in_der_zukunft_wird_abgelehnt(work, monkeypatch):
    """Befund 6."""
    name = versendet(work, "2026-12-01")
    monkeypatch.setattr(vg, "heute", lambda: vg.dt.date(2026, 12, 10))
    code, data = run(work, "rueckfrage", name, "--datum", "2026-12-11")
    assert code == 1 and "future" in data["error"]
    code, data = run(work, "rueckfrage", name, "--datum", "2026-12-10")
    assert code == 0 and data["kopfdaten"]["rueckfrage"] == "2026-12-10"


def test_versendet_ohne_versanddatum_landet_unter_fehler_und_stand_laeuft(work):
    """Befund 7: max() über eine leere Folge brach due und stand ab."""
    kaputt = versendet(work, "2026-11-01")
    kopf_ersetzen(work, kaputt, "versendet: 2026-11-01", "versendet:")
    heil = versendet(work, "2026-11-02", kurz="Zweiter Tag")
    data = run(work, "due", "--datum", "2026-12-24")[1]
    assert [f["vorgang"] for f in data["fehler"]] == [kaputt]
    assert [f["vorgang"] for f in data["follow_up"]] == [heil]
    code, data = run(work, "stand", "--datum", "2026-12-24")
    assert code == 0 and data["zahlen"]["fehler"] == 1 and data["vorgaenge"]["follow_up"] == [heil]
    code, data = run(work, "list")
    assert code == 0 and "letzter_kontakt" not in next(v for v in data["vorgaenge"] if v["vorgang"] == kaputt)
    for befehl in ("follow-up", "rueckfrage"):
        code, data = run(work, befehl, kaputt, "--datum", "2026-12-01")
        assert code == 1 and "without versendet" in data["error"]


def test_list_und_read_nennen_den_letzten_kontakt_eines_versendeten_angebots(work):
    """Befund 5: backoffice-order liest den Thread ab letzter_kontakt, wie das Follow-up."""
    name = versendet(work, "2026-11-01")
    run(work, "rueckfrage", name, "--datum", "2026-11-20")
    offen = anlegen(work, kurz="Offen")
    data = run(work, "list")[1]
    nach_name = {v["vorgang"]: v for v in data["vorgaenge"]}
    assert nach_name[name]["letzter_kontakt"] == "2026-11-20"
    assert "letzter_kontakt" not in nach_name[offen]
    assert run(work, "read", name)[1]["letzter_kontakt"] == "2026-11-20"


def test_versand_zaehlt_hoch_und_alter_vorgang_ohne_zeile_gilt_als_einmal_versendet(work):
    name = versendet(work, "2026-12-01")
    assert run(work, "read", name)[1]["kopfdaten"]["versand_nr"] == "1"
    run(work, "status", name, "angebot-entwurf")
    run(work, "status", name, "angebot-versendet", "--datum", "2026-12-01")
    kopf = run(work, "read", name)[1]["kopfdaten"]
    assert kopf["versand_nr"] == "2"
    datei = work / "backoffice/vorgaenge" / name / "vorgang.md"
    datei.write_text(datei.read_text(encoding="utf-8").replace("versand_nr: 2\n", ""), encoding="utf-8")
    kopf = run(work, "read", name)[1]["kopfdaten"]
    assert kopf["versand_nr"] == "" and vg.versand_nr(kopf) == 1


def test_angebote_in_der_reihenfolge_ihres_entstehens(work):
    """Review 83b.17: ein Sortieren nach Namen stellt `-2` vor die erste Fassung und `-10` vor `-2`."""
    name = anlegen(work)
    ordner = work / "backoffice/vorgaenge" / name
    for stamm, nr in (("angebot-2026-12-10-2", "B"), ("angebot-2026-12-10", "A"), ("angebot-2026-12-10-10", "D"),
                      ("angebot-2026-12-10-3", "C"), ("angebot-2026-12-09", "0")):
        (ordner / f"{stamm}.json").write_text(json.dumps({"nummer": nr, "datum": stamm[8:18]}), encoding="utf-8")
    (ordner / "angebot-eingabe.json").write_text("{}", encoding="utf-8")
    assert [d["nummer"] for d in vg.angebote(ordner)] == ["0", "A", "B", "C", "D"]


def test_gesendetes_angebot_ist_das_vor_dem_letzten_versand(work):
    name = anlegen(work)
    ordner = work / "backoffice/vorgaenge" / name
    for stamm, nr, davor in (("angebot-2026-12-10", "01", 0), ("angebot-2026-12-10-2", "02", 1),
                             ("angebot-2026-12-10-3", "02", 1)):
        (ordner / f"{stamm}.json").write_text(json.dumps({"nummer": nr, "datum": "2026-12-10", "versand_davor": davor}),
                                              encoding="utf-8")
    kopf = dict.fromkeys(vg.KOPF, "")
    assert vg.gesendetes_angebot(ordner, kopf) is None
    kopf.update(versendet="2026-12-10", versand_nr="1")
    assert vg.gesendetes_angebot(ordner, kopf)["nummer"] == "01"
    kopf["versand_nr"] = "2"
    assert vg.gesendetes_angebot(ordner, kopf)["nummer"] == "02"
