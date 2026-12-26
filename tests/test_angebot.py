"""Tests für das Angebot des Backoffice (backoffice/angebot.py, mentor-skills-83b.9).

`angebot.py erstellen` füllt die Word-Vorlage der Einstellungen für einen Vorgang aus den Posten, die das
Modell in `angebot-eingabe.json` schreibt, rechnet alle Summen und macht mit LibreOffice das PDF. Ohne
LibreOffice entsteht nur die Word-Datei, und das Skript sagt, wie man es ohne Admin-Rechte holt.
Die PDF-Tests laufen nur mit LibreOffice (`BACKOFFICE_LIBREOFFICE`, PATH oder üblicher Ort), sonst werden
sie übersprungen. Firma, Kunden und Personen sind erfunden.
"""

import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

import pytest

import vorgang_neu

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "backoffice/angebot.py"
SKILL = ROOT / "skills/backoffice/backoffice-quote"
TAG = "2026-12-20"


def _laden(name, pfad):
    spec = importlib.util.spec_from_file_location(name, pfad)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ag = _laden("angebot", SCRIPT)
vg = _laden("vorgang_fuer_angebot", ROOT / "backoffice/vorgang.py")
er = _laden("einrichtung_fuer_angebot", ROOT / "backoffice/einrichtung.py")
SOFFICE, _ = ag.soffice_finden("")
mit_libreoffice = pytest.mark.skipif(SOFFICE is None, reason="LibreOffice nicht gefunden (BACKOFFICE_LIBREOFFICE)")

EINGABE = {
    "kunde": {"name": "Kranich & Söhne GmbH", "kontakt": "Jonas Kranich", "strasse": "Uferweg 3",
              "plz_ort": "00000 Seestadt"},
    "einleitung": "vielen Dank für Ihre Anfrage zum Workshop mit Ihrem Vertriebsteam.",
    "posten": [
        {"text": "Team-Workshop, ganzer Tag", "menge": 1, "einheit": "Tag", "preis": 1650,
         "herleitung": "ganzer Tag bis zwölf Teilnehmende"},
        {"text": "Zweite Moderation", "menge": 1, "einheit": "Tag", "preis": "1.155,00",
         "herleitung": "14 Teilnehmende, 70 Prozent von 1.650 €"},
        {"text": "Fahrtkosten", "menge": 84, "einheit": "km", "preis": "0,40",
         "herleitung": "42 km einfach, Hin- und Rückweg"},
        {"text": "Reisezeit", "menge": 1, "einheit": "Stunde", "preis": 60,
         "herleitung": "knapp eine Stunde Hinweg, angefangene Stunde"},
    ],
}


def run(work, *args):
    out = io.StringIO()
    with redirect_stdout(out):
        code = ag.main(["--root", str(work), *args])
    return code, json.loads(out.getvalue())


def still(mod, work, *args):
    out = io.StringIO()
    with redirect_stdout(out):
        assert mod.main(["--root", str(work), *args]) == 0, out.getvalue()
    return json.loads(out.getvalue())


def neuer_vorgang(work, kunde="Kranich GmbH", kurz="Vertriebsworkshop"):
    data = vorgang_neu.anlegen(vg, work, "2026-12-16", kunde=kunde, kontakt="j.kranich@kranich-gmbh.example",
                               leistungsart="Team-Workshop", kurz=kurz, thread="<workshop-1@kranich-gmbh.example>")
    return data["vorgang"]


def eingabe(work, name, daten=EINGABE):
    (work / vg.ORDNER / name / ag.EINGABE).write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")


@pytest.fixture
def work(tmp_path):
    still(er, tmp_path, "beispiel")
    return tmp_path


@pytest.fixture
def ohne_lo(monkeypatch):
    """Kein LibreOffice: leerer PATH, keine Variable, keine üblichen Orte."""
    monkeypatch.setenv("PATH", "")
    monkeypatch.delenv(ag.UMGEBUNG, raising=False)
    monkeypatch.setattr(ag, "orte", lambda *a: [])


@pytest.fixture
def fall(work, ohne_lo):
    name = neuer_vorgang(work)
    eingabe(work, name)
    return name


def texte(docx: Path) -> str:
    return "\n".join(er.docx_absaetze(docx))


# --- Summen und Rechenweg ---------------------------------------------------------------------------------

def test_erstellen_rechnet_alle_summen_und_fuellt_die_vorlage(work, fall):
    code, data = run(work, "erstellen", fall, "--datum", TAG)
    assert code == 0, data
    assert data["summe"] == {"netto": "2.898,60 €", "ust_satz": "19 %", "ust": "550,73 €", "brutto": "3.449,33 €"}
    inhalt = texte(work / data["docx"])
    for teil in ("Kranich & Söhne GmbH", "Jonas Kranich", "Uferweg 3", "Team-Workshop", "1.155,00 €", "33,60 €",
                 "2.898,60 €", "3.449,33 €", "Angebot 2026-01", "20.12.2026", "19.01.2027", "14 Tage",
                 "Feldahorn Beratung", "vielen Dank für Ihre Anfrage"):
        assert teil in inhalt, teil
    assert "{{" not in inhalt and "{%" not in inhalt


def test_rechenweg_zeigt_jeden_posten_mit_herleitung_und_die_summen(work, fall):
    _, data = run(work, "erstellen", fall, "--datum", TAG)
    assert data["rechenweg"] == [
        "Team-Workshop, ganzer Tag: 1 Tag × 1.650,00 € = 1.650,00 € (ganzer Tag bis zwölf Teilnehmende)",
        "Zweite Moderation: 1 Tag × 1.155,00 € = 1.155,00 € (14 Teilnehmende, 70 Prozent von 1.650 €)",
        "Fahrtkosten: 84 km × 0,40 € = 33,60 € (42 km einfach, Hin- und Rückweg)",
        "Reisezeit: 1 Stunde × 60,00 € = 60,00 € (knapp eine Stunde Hinweg, angefangene Stunde)",
        "Summe netto: 2.898,60 €", "Umsatzsteuer 19 %: 550,73 €", "Gesamt: 3.449,33 €"]


def test_ausgabe_nennt_empfaenger_cc_und_thread_aus_vorgang_und_regel(work, fall):
    _, data = run(work, "erstellen", fall, "--datum", TAG)
    assert data["an"] == "j.kranich@kranich-gmbh.example"
    assert data["cc"] == ["buero@feldahorn-beratung.example"]
    assert data["thread"] == "<workshop-1@kranich-gmbh.example>"


def test_ohne_kundennamen_in_der_eingabe_gilt_der_kunde_des_vorgangs(work, ohne_lo):
    name = neuer_vorgang(work)
    daten = json.loads(json.dumps(EINGABE))
    del daten["kunde"]["name"]
    eingabe(work, name, daten)
    _, data = run(work, "erstellen", name, "--datum", TAG)
    assert "Kranich GmbH" in texte(work / data["docx"])


def test_kleinunternehmer_ohne_umsatzsteuer(work, fall):
    datei = work / er.ORDNER / er.DATEI
    datei.write_text(datei.read_text(encoding="utf-8").replace("ust_satz: 19", "ust_satz: 0"), encoding="utf-8")
    _, data = run(work, "erstellen", fall, "--datum", TAG)
    assert data["summe"] == {"netto": "2.898,60 €", "ust_satz": "0 %", "ust": "0,00 €", "brutto": "2.898,60 €"}


@pytest.mark.parametrize("wert, erwartet", [
    (1, "1"), ("7", "7"), ("1.320,00", "1320.00"), ("0,40", "0.40"), (2.5, "2.5"), ("2.5", "2.5"),
    ("1.650", "1650"), ("1.234.567", "1234567"), ("1,650.00", "1650.00"), ("1.650 €", "1650")])
def test_zahl_liest_json_zahlen_und_deutsche_schreibweise(wert, erwartet):
    assert ag.zahl(wert, "x") == ag.Decimal(erwartet)


@pytest.mark.parametrize("wert, erwartet", [("1650", "1.650,00 €"), ("0.4", "0,40 €"), ("1234567.891", "1.234.567,89 €"),
                                            ("0.005", "0,01 €")])
def test_euro_im_deutschen_format(wert, erwartet):
    assert ag.euro(ag.Decimal(wert)) == erwartet


# --- Dateien, Nummer und Status ---------------------------------------------------------------------------

def test_erstellen_legt_docx_und_daten_ab_und_setzt_den_entwurf(work, fall):
    _, data = run(work, "erstellen", fall, "--datum", TAG)
    ordner = work / vg.ORDNER / fall
    assert data["docx"] == f"{vg.ORDNER}/{fall}/angebot-{TAG}.docx"
    gespeichert = json.loads((ordner / f"angebot-{TAG}.json").read_text(encoding="utf-8"))
    assert gespeichert["nummer"] == "2026-01" and gespeichert["rechenweg"] == data["rechenweg"]
    assert vg.lesen(ordner)[0]["status"] == "angebot-entwurf"
    assert data["status"] == "angebot-entwurf"


def test_zweiter_entwurf_behaelt_den_ersten_und_seine_nummer(work, fall):
    _, erster = run(work, "erstellen", fall, "--datum", TAG)
    daten = json.loads(json.dumps(EINGABE))
    daten["posten"] = daten["posten"][:1]
    eingabe(work, fall, daten)
    code, zweiter = run(work, "erstellen", fall, "--datum", TAG)
    assert code == 0, zweiter
    assert zweiter["docx"].endswith(f"angebot-{TAG}-2.docx")
    assert (work / erster["docx"]).is_file()
    assert zweiter["nummer"] == erster["nummer"] == "2026-01"
    assert zweiter["summe"]["netto"] == "1.650,00 €"


def test_nummer_zaehlt_ueber_alle_vorgaenge_des_jahres(work, fall):
    run(work, "erstellen", fall, "--datum", TAG)
    anderer = neuer_vorgang(work, kunde="Lerche AG", kurz="Klausur")
    eingabe(work, anderer)
    _, data = run(work, "erstellen", anderer, "--datum", TAG)
    assert data["nummer"] == "2026-02"


def test_nach_dem_versand_bekommt_ein_neues_angebot_eine_neue_nummer(work, fall):
    _, erster = run(work, "erstellen", fall, "--datum", TAG)
    still(vg, work, "status", fall, "angebot-versendet")
    still(vg, work, "status", fall, "angebot-entwurf")
    _, zweiter = run(work, "erstellen", fall, "--datum", TAG)
    assert erster["nummer"] == "2026-01" and zweiter["nummer"] == "2026-02"


def test_dritter_entwurf_nach_dem_versand_behaelt_die_neue_nummer(work, fall):
    """Gesamt-Review 83b, Befund 8: nur der erste Entwurf nach einem Versand bekommt eine neue Nummer; jeder
    weitere unversendete Entwurf behält sie, auch am selben Tag."""
    _, erster = run(work, "erstellen", fall, "--datum", TAG)
    still(vg, work, "status", fall, "angebot-versendet", "--datum", TAG)
    still(vg, work, "status", fall, "angebot-entwurf")
    _, zweiter = run(work, "erstellen", fall, "--datum", TAG)
    _, dritter = run(work, "erstellen", fall, "--datum", TAG)
    assert (erster["nummer"], zweiter["nummer"], dritter["nummer"]) == ("2026-01", "2026-02", "2026-02")
    still(vg, work, "status", fall, "angebot-versendet", "--datum", "2026-12-22")
    still(vg, work, "status", fall, "angebot-entwurf")
    _, vierter = run(work, "erstellen", fall, "--datum", "2026-12-22")
    assert vierter["nummer"] == "2026-03"


def test_zweiter_versand_am_selben_tag_gibt_dem_naechsten_entwurf_eine_neue_nummer(work, fall):
    """Review 83b.17: der Versand zählt als Ereignis (versand_nr), nicht als Tag."""
    nummern = []
    for _ in range(2):
        nummern.append(run(work, "erstellen", fall, "--datum", TAG)[1]["nummer"])
        still(vg, work, "status", fall, "angebot-versendet", "--datum", TAG)
        still(vg, work, "status", fall, "angebot-entwurf")
    nummern.append(run(work, "erstellen", fall, "--datum", TAG)[1]["nummer"])
    assert nummern == ["2026-01", "2026-02", "2026-03"]


def test_alte_angebotsdatei_ohne_merker_zaehlt_nach_dem_datum(work, fall):
    """Angebote von vor 83b.17 tragen `versand_davor` nicht: gesendet ist, was bis zum Versandtag entstand."""
    ordner = work / "backoffice/vorgaenge" / fall
    (ordner / "angebot-2026-12-10.json").write_text(json.dumps({"nummer": "2026-05", "datum": "2026-12-10"}),
                                                    encoding="utf-8")
    still(vg, work, "status", fall, "angebot-entwurf")
    still(vg, work, "status", fall, "angebot-versendet", "--datum", "2026-12-12")
    still(vg, work, "status", fall, "angebot-entwurf")
    (ordner / "angebot-2026-12-14.json").write_text(json.dumps({"nummer": "2026-06", "datum": "2026-12-14"}),
                                                    encoding="utf-8")
    _, data = run(work, "erstellen", fall, "--datum", TAG)
    assert data["nummer"] == "2026-06"


def test_nummer_beginnt_im_neuen_jahr_bei_eins(work, fall):
    run(work, "erstellen", fall, "--datum", TAG)
    anderer = neuer_vorgang(work, kunde="Lerche AG", kurz="Klausur")
    eingabe(work, anderer)
    _, data = run(work, "erstellen", anderer, "--datum", "2027-01-04")
    assert data["nummer"] == "2027-01"


@pytest.mark.parametrize("status", ["angebot-versendet", "beauftragt", "geschlossen"])
def test_kein_angebot_nach_dem_versand_oder_am_ende(work, fall, status):
    weg = {"angebot-versendet": ["angebot-entwurf", "angebot-versendet"],
           "beauftragt": ["angebot-entwurf", "angebot-versendet", "beauftragt"], "geschlossen": ["geschlossen"]}
    for schritt in weg[status]:
        still(vg, work, "status", fall, schritt)
    code, data = run(work, "erstellen", fall, "--datum", TAG)
    assert code == 1 and status in data["error"]
    assert not list((work / vg.ORDNER / fall).glob("angebot-2*"))


def test_angebot_auch_aus_der_klaerung(work, fall):
    still(vg, work, "status", fall, "klaerung")
    code, data = run(work, "erstellen", fall, "--datum", TAG)
    assert code == 0 and data["status"] == "angebot-entwurf"


# --- Eingabe prüfen ---------------------------------------------------------------------------------------

def test_ohne_eingabe_ein_fehler(work, ohne_lo):
    name = neuer_vorgang(work)
    code, data = run(work, "erstellen", name)
    assert code == 1 and ag.EINGABE in data["error"]


@pytest.mark.parametrize("aendern, teil", [
    (lambda d: d["posten"][0].update(preis=-100), "discount"),
    (lambda d: d["posten"][0].update(menge=0), "more than 0"),
    (lambda d: d["posten"][0].update(preis="viel"), "not a number"),
    (lambda d: d["posten"][0].pop("herleitung"), "herleitung"),
    (lambda d: d.update(posten=[]), "posten"),
    (lambda d: d["kunde"].pop("strasse"), "kunde.strasse"),
    (lambda d: d["kunde"].update(kontakt="Jonas\nKranich"), "single line"),
    (lambda d: d.pop("einleitung"), "einleitung"),
])
def test_falsche_eingabe_ist_ein_fehler_ohne_datei(work, ohne_lo, aendern, teil):
    name = neuer_vorgang(work)
    daten = json.loads(json.dumps(EINGABE))
    aendern(daten)
    eingabe(work, name, daten)
    code, data = run(work, "erstellen", name)
    assert code == 1 and teil in data["error"], data
    assert not list((work / vg.ORDNER / name).glob("angebot-2*"))
    assert vg.lesen(work / vg.ORDNER / name)[0]["status"] == "anfrage"


def test_kein_pfad_als_vorgang(work, ohne_lo):
    code, data = run(work, "erstellen", "../einstellungen")
    assert code == 1 and data["ok"] is False


def test_ausgabe_ist_immer_json_auch_bei_falschem_aufruf(work):
    code, data = run(work, "unbekannt")
    assert code == 1 and data["ok"] is False


def test_ohne_einstellungen_ein_fehler(tmp_path, ohne_lo):
    code, data = run(tmp_path, "erstellen", "irgendwas")
    assert code == 1 and "not set up" in data["error"]


# --- LibreOffice finden und fehlen ------------------------------------------------------------------------

def test_ohne_libreoffice_nur_word_und_der_weg_zum_installieren(work, fall):
    code, data = run(work, "erstellen", fall, "--datum", TAG)
    assert code == 0 and data["ok"] is True
    assert data["pdf"] is None and data["libreoffice"] is None
    assert (work / data["docx"]).is_file()
    assert data["libreoffice_fehlt"] == ag.installieren()
    assert "libreoffice:" in data["libreoffice_fehlt"]
    assert not list((work / vg.ORDNER / fall).glob("*.pdf"))


@pytest.mark.parametrize("system, teil", [("Windows", "Portable"), ("Darwin", "~/Applications"),
                                          ("Linux", "AppImage")])
def test_installationsweg_je_system_ohne_admin(system, teil):
    weg = ag.installieren(system)
    assert teil in weg and "https://www.libreoffice.org/" in weg


def _programm(pfad: Path) -> Path:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text("#!/bin/sh\n", encoding="utf-8")
    pfad.chmod(0o755)
    return pfad


def test_suche_einstellung_vor_variable_vor_path_vor_orten(tmp_path):
    eingestellt = _programm(tmp_path / "a/soffice")
    variable = _programm(tmp_path / "b/soffice")
    im_path = _programm(tmp_path / "c/soffice")
    env = {ag.UMGEBUNG: str(variable), "PATH": str(im_path.parent)}
    assert ag.soffice_finden(str(eingestellt), env, "Linux", tmp_path)[0] == eingestellt
    assert ag.soffice_finden("", env, "Linux", tmp_path)[0] == variable
    assert ag.soffice_finden("", {"PATH": str(im_path.parent)}, "Linux", tmp_path)[0] == im_path


def test_eingestellter_pfad_ohne_programm_ist_ein_hinweis(tmp_path):
    im_path = _programm(tmp_path / "c/soffice")
    gefunden, hinweise = ag.soffice_finden(str(tmp_path / "fehlt"), {"PATH": str(im_path.parent)}, "Linux", tmp_path)
    assert gefunden == im_path
    assert hinweise and "settings" in hinweise[0]


def test_appimage_im_eigenen_ordner_wird_gefunden(tmp_path):
    bild = _programm(tmp_path / "Applications/LibreOffice-fresh.basic-x86_64.AppImage")
    assert ag.soffice_finden("", {"PATH": ""}, "Linux", tmp_path)[0] == bild


def test_portable_unter_windows_und_app_unter_macos(tmp_path):
    win = ag.orte("Windows", tmp_path, {"ProgramFiles": "C:/Programme"})
    assert tmp_path / "LibreOfficePortable/App/libreoffice/program/soffice.exe" in win
    assert Path("C:/Programme/LibreOffice/program/soffice.exe") in win
    assert tmp_path / "Applications/LibreOffice.app/Contents/MacOS/soffice" in ag.orte("Darwin", tmp_path, {})


def test_unter_windows_die_konsole_soffice_com(tmp_path):
    exe = _programm(tmp_path / "program/soffice.exe")
    com = _programm(tmp_path / "program/soffice.com")
    assert ag.konsole(exe) == com
    assert ag.konsole(tmp_path / "soffice") == tmp_path / "soffice"


def test_einstellung_libreoffice_ist_optional_und_wird_gelesen(work):
    datei = work / er.ORDNER / er.DATEI
    werte, fehler = er.einstellungen(datei)
    assert not fehler and werte["libreoffice"] == ""
    datei.write_text(datei.read_text(encoding="utf-8").replace("zeiterfassung: keiner",
                                                               "zeiterfassung: keiner\nlibreoffice: /opt/lo/soffice"),
                     encoding="utf-8")
    werte, fehler = er.einstellungen(datei)
    assert not fehler and werte["libreoffice"] == "/opt/lo/soffice"


def test_externe_verweise_ausser_links_fallen_vor_dem_pdf_weg(tmp_path):
    quelle, ziel = tmp_path / "a.docx", tmp_path / "b.docx"
    rels = ('<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://x/officeDocument/2006/relationships/image" '
            'Target="http://example.invalid/bild.png" TargetMode="External"/>'
            '<Relationship Id="rId2" Type="http://x/officeDocument/2006/relationships/hyperlink" '
            'Target="https://feldahorn-beratung.example" TargetMode="External"/>'
            '<Relationship Id="rId3" Type="http://x/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
            '</Relationships>')
    with zipfile.ZipFile(quelle, "w") as z:
        z.writestr("word/_rels/document.xml.rels", rels)
        z.writestr("word/document.xml", "<w:document/>")
    ag.ohne_fremdbezug(quelle, ziel)
    with zipfile.ZipFile(ziel) as z:
        neu = z.read("word/_rels/document.xml.rels").decode()
        assert z.read("word/document.xml") == b"<w:document/>"
    assert "bild.png" not in neu and "feldahorn-beratung.example" in neu and "styles.xml" in neu


def test_ersetzte_schrift_ist_ein_hinweis_der_zwilling_nicht(tmp_path, monkeypatch):
    monkeypatch.setattr(ag, "schriften_docx", lambda p: {"Calibri", "Hausschrift Pro"})
    monkeypatch.setattr(ag, "schriften_pdf", lambda p: {"carlito", "dejavusans"})
    hinweise = ag.schrift_hinweise(tmp_path / "a.docx", tmp_path / "a.pdf")
    assert len(hinweise) == 1 and "Hausschrift Pro" in hinweise[0]


def test_zerschnittener_platzhalter_der_eigenen_vorlage_ist_ein_hinweis(work, fall):
    from docx import Document
    vorlage = work / er.ORDNER / er.VORLAGEN["angebot"]
    doc = Document(str(vorlage))
    absatz = doc.add_paragraph()
    absatz.add_run("Projekt: {{ projekt")
    absatz.add_run(".name }}")
    doc.save(str(vorlage))
    code, data = run(work, "erstellen", fall, "--datum", TAG)
    assert code == 1 or any("unfilled" in h for h in data["hinweise"]), data


# --- mit LibreOffice --------------------------------------------------------------------------------------

@mit_libreoffice
def test_pdf_mit_libreoffice_traegt_summen_und_schrift(work):
    from pypdf import PdfReader
    name = neuer_vorgang(work)
    eingabe(work, name)
    code, data = run(work, "erstellen", name, "--datum", TAG)
    assert code == 0, data
    assert data["pdf"] == f"{vg.ORDNER}/{name}/angebot-{TAG}.pdf", data
    seiten = PdfReader(str(work / data["pdf"])).pages
    text = "\n".join(s.extract_text() for s in seiten)
    for teil in ("Kranich & Söhne GmbH", "2.898,60 €", "3.449,33 €", "Angebot 2026-01"):
        assert teil in text, teil
    assert data["hinweise"] == [] and data["pdf_fehler"] is None
    assert "carlito" in ag.schriften_pdf(work / data["pdf"])


@mit_libreoffice
def test_pdf_auch_wenn_libreoffice_schon_offen_ist(work, tmp_path):
    """Eigenes Profil je Lauf: eine laufende Instanz mit Standardprofil schluckt den Aufruf nicht."""
    name = neuer_vorgang(work)
    eingabe(work, name)
    profil = tmp_path / "standardprofil"
    offen = subprocess.Popen([str(SOFFICE), "--headless", f"-env:UserInstallation={profil.as_uri()}",
                              "--norestore"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        code, data = run(work, "erstellen", name, "--datum", TAG)
    finally:
        offen.terminate()
        offen.wait(timeout=30)
    assert code == 0 and data["pdf"], data


@mit_libreoffice
def test_kaputtes_libreoffice_meldet_den_grund_und_behaelt_das_word(work, monkeypatch, tmp_path):
    kaputt = _programm(tmp_path / "kaputt/soffice")
    kaputt.write_text("#!/bin/sh\necho kaputt >&2\nexit 3\n", encoding="utf-8")
    monkeypatch.setenv(ag.UMGEBUNG, str(kaputt))
    name = neuer_vorgang(work)
    eingabe(work, name)
    code, data = run(work, "erstellen", name, "--datum", TAG)
    assert code == 0 and data["pdf"] is None and "exit 3" in data["pdf_fehler"]
    assert (work / data["docx"]).is_file()


# --- Skill und Lauf ---------------------------------------------------------------------------------------

def test_skill_findet_skript_und_nachbarn_ueber_den_link():
    scripts = SKILL / "scripts"
    assert (scripts / "angebot.py").resolve() == SCRIPT.resolve()
    assert (scripts / "vorgang.py").resolve() == (ROOT / "backoffice/vorgang.py").resolve()
    assert (scripts / "einrichtung.py").resolve() == (ROOT / "backoffice/einrichtung.py").resolve()
    assert (scripts / "beispielfirma").resolve() == (ROOT / "backoffice/beispielfirma").resolve()


def test_pruefen_aus_der_kopie_des_skills_besteht(tmp_path, work):
    """einrichtung.py pruefen vergleicht mit der Beispielfirma neben sich; ohne den Link brach der Lauf ab."""
    kopie = tmp_path / "skill"
    shutil.copytree(SKILL, kopie, symlinks=False)
    proc = subprocess.run([sys.executable, "-I", str(kopie / "scripts/einrichtung.py"), "--root", str(work), "pruefen"],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout


def test_kopie_wie_im_lauf_erstellt_das_angebot(tmp_path, work, monkeypatch):
    """lauf.py kopiert Skills mit aufgelösten Links; das Skript findet vorgang.py und einrichtung.py neben sich."""
    kopie = tmp_path / "skill"
    shutil.copytree(SKILL, kopie, symlinks=False)
    name = neuer_vorgang(work)
    eingabe(work, name)
    env = dict(os.environ, PATH=os.path.dirname(sys.executable))
    env.pop(ag.UMGEBUNG, None)
    proc = subprocess.run([sys.executable, str(kopie / "scripts/angebot.py"), "--root", str(work), "erstellen", name,
                           "--datum", TAG], capture_output=True, text=True, env=env)
    data = json.loads(proc.stdout)
    assert proc.returncode == 0 and data["ok"], data
    assert (work / data["docx"]).is_file()


def test_skript_nennt_seine_pakete_fuer_uv():
    kopf = SCRIPT.read_text(encoding="utf-8").split("# ///", 2)[1]
    assert "docxtpl" in kopf and "pypdf" in kopf


@pytest.mark.parametrize("docx, pdf", [({"Arial"}, {"arialmt"}), ({"Times New Roman"}, {"timesnewromanpsmt"}),
                                       ({"Calibri Light"}, {"carlito"}), ({"Calibri Light"}, {"calibrilight"})])
def test_echte_schrift_oder_zwilling_im_pdf_ist_kein_hinweis(tmp_path, monkeypatch, docx, pdf):
    monkeypatch.setattr(ag, "schriften_docx", lambda p: docx)
    monkeypatch.setattr(ag, "schriften_pdf", lambda p: pdf)
    assert ag.schrift_hinweise(tmp_path / "a.docx", tmp_path / "a.pdf") == []


def test_kaputte_schriftpruefung_kostet_das_angebot_nicht(work, fall, monkeypatch, tmp_path):
    monkeypatch.setenv(ag.UMGEBUNG, str(_programm(tmp_path / "lo/soffice")))
    monkeypatch.setattr(ag, "pdf_machen", lambda s, d, z: z.write_bytes(b"%PDF-kaputt") and None)
    code, data = run(work, "erstellen", fall, "--datum", TAG)
    assert code == 0 and data["pdf"], data
    assert any("not checked" in h for h in data["hinweise"])
    assert vg.lesen(work / vg.ORDNER / fall)[0]["status"] == "angebot-entwurf"


def test_schriften_der_beispielvorlage_nur_die_benutzte():
    """Nur Schriften aus Text, Vorgaben und benutzten Stilen; ungenutzte Stile (Courier im Makrostil) zählen nicht."""
    assert ag.schriften_docx(ROOT / "backoffice/beispielfirma/vorlagen/angebot.docx") == {"Calibri"}
