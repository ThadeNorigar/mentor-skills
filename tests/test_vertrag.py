"""Tests für den Vertrag für freie Mitarbeitende (backoffice/vertrag.py, mentor-skills-83b.13).

`vertrag.py erstellen` füllt die Vertragsvorlage der Einstellungen für einen beauftragten Vorgang aus den Angaben,
die das Modell in `vertrag-eingabe.json` schreibt, und macht mit LibreOffice das PDF (Wege aus angebot.py). Der
Status bleibt; `vertrag-versendet` setzt der Skill erst nach dem Versand über vorgang.py. PDF-Tests laufen nur mit
LibreOffice. Firma, Kunden und Personen sind erfunden.
"""

import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path

import pytest

import vorgang_neu

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import skripte_spiegeln as sp  # noqa: E402
SCRIPT = ROOT / "backoffice/vertrag.py"
SKILL = ROOT / "skills/backoffice/backoffice-contract"
ADD = ROOT / "tests/fixtures/add"
TAG = "2026-12-20"


def _laden(name, pfad):
    spec = importlib.util.spec_from_file_location(name, pfad)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vt = _laden("vertrag", SCRIPT)
vg = _laden("vorgang_fuer_vertrag", ROOT / "backoffice/vorgang.py")
er = _laden("einrichtung_fuer_vertrag", ROOT / "backoffice/einrichtung.py")
SOFFICE, _ = vt.angebot.soffice_finden("")
mit_libreoffice = pytest.mark.skipif(SOFFICE is None, reason="LibreOffice nicht gefunden (BACKOFFICE_LIBREOFFICE)")

EINGABE = {
    "person": {"name": "Ida Sperling & Partner", "strasse": "Lindenallee 7", "plz_ort": "00000 Birkenau",
               "mail": "ida.sperling@sperling.example"},
    "leistung": "zweite Moderation im Team-Workshop am 11.03.2027",
    "beginn": "2027-03-11", "ende": "2027-03-11",
    "verguetung": {"satz": "900", "einheit": "Tag", "budget": 900},
    "abrechnung": "nach Abschluss des Auftrags",
}


def run(work, *args):
    out = io.StringIO()
    with redirect_stdout(out):
        code = vt.main(["--root", str(work), *args])
    return code, json.loads(out.getvalue())


def still(mod, work, *args):
    out = io.StringIO()
    with redirect_stdout(out):
        assert mod.main(["--root", str(work), *args]) == 0, out.getvalue()
    return json.loads(out.getvalue())


def beauftragt(work, kunde="Kranich GmbH", kurz="Vertriebsworkshop"):
    name = vorgang_neu.anlegen(vg, work, "2026-12-01", kunde=kunde, kontakt="j.kranich@kranich-gmbh.example",
                               leistungsart="Team-Workshop", kurz=kurz)["vorgang"]
    for schritt in ("angebot-entwurf", "angebot-versendet", "beauftragt"):
        still(vg, work, "status", name, schritt)
    return name


def eingabe(work, name, daten=EINGABE):
    (work / vg.ORDNER / name / vt.EINGABE).write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")


def kopie(daten=EINGABE):
    return json.loads(json.dumps(daten))


@pytest.fixture
def work(tmp_path):
    still(er, tmp_path, "beispiel")
    return tmp_path


@pytest.fixture
def ohne_lo(monkeypatch):
    monkeypatch.setenv("PATH", "")
    monkeypatch.delenv(vt.angebot.UMGEBUNG, raising=False)
    monkeypatch.setattr(vt.angebot, "orte", lambda *a: [])


@pytest.fixture
def fall(work, ohne_lo):
    name = beauftragt(work)
    eingabe(work, name)
    return name


def texte(docx: Path) -> str:
    return "\n".join(er.docx_absaetze(docx))


# --- Füllen -----------------------------------------------------------------------------------------------

def test_erstellen_fuellt_den_vertrag_mit_abrechnung_und_zeiterfassung(work, fall):
    code, data = run(work, "erstellen", fall, "--datum", TAG)
    assert code == 0, data
    inhalt = texte(work / data["docx"])
    for teil in ("Ida Sperling & Partner", "Lindenallee 7", "00000 Birkenau", "ida.sperling@sperling.example",
                 "Kranich GmbH", "zweite Moderation im Team-Workshop am 11.03.2027", "am 11.03.2027 und endet am 11.03.2027",
                 "900,00 € netto je Tag", "höchstens 900,00 € netto", "nach Abschluss des Auftrags",
                 "innerhalb von 14 Tagen", "„Kranich GmbH – Team-Workshop“", "Feldahorn Beratung", "Mara Feldahorn",
                 "20.12.2026"):
        assert teil in inhalt, teil
    assert "{{" not in inhalt and "{%" not in inhalt


def test_ausgabe_nennt_person_cc_und_die_angaben_zum_zeigen(work, fall):
    _, data = run(work, "erstellen", fall, "--datum", TAG)
    assert data["an"] == "ida.sperling@sperling.example"
    assert data["cc"] == ["buero@feldahorn-beratung.example"]
    assert data["person"] == "Ida Sperling & Partner"
    assert data["angaben"] == [
        "Leistung: zweite Moderation im Team-Workshop am 11.03.2027",
        "Zeitraum: 11.03.2027 bis 11.03.2027",
        "Vergütung: 900,00 € netto je Tag",
        "Budget: höchstens 900,00 € netto",
        "Abrechnung: nach Abschluss des Auftrags, zahlbar innerhalb von 14 Tagen",
        "Zeiterfassung: in der Zeiterfassung von Feldahorn Beratung, Projekt „Kranich GmbH – Team-Workshop“"]


def test_status_bleibt_beauftragt(work, fall):
    _, data = run(work, "erstellen", fall, "--datum", TAG)
    assert data["status"] == "beauftragt"
    assert vg.lesen(work / vg.ORDNER / fall)[0]["status"] == "beauftragt"


def test_projekt_aus_der_zeiterfassung_des_vorgangs(work, fall):
    (work / vg.ORDNER / fall / "zeiterfassung-eingabe.json").write_text(
        json.dumps({"projekt": "Kranich Vertrieb 2027"}), encoding="utf-8")
    _, data = run(work, "erstellen", fall, "--datum", TAG)
    assert "„Kranich Vertrieb 2027“" in texte(work / data["docx"])


def test_projekt_und_werkzeug_aus_der_eingabe_gehen_vor(work, fall):
    daten = kopie()
    daten.update(projekt="Workshop März", zeiterfassung="Clockify")
    eingabe(work, fall, daten)
    _, data = run(work, "erstellen", fall, "--datum", TAG)
    assert "Die Zeiten werden in Clockify im Projekt „Workshop März“ erfasst" in texte(work / data["docx"])


def test_harvest_aus_den_einstellungen_ist_das_werkzeug(work, fall):
    datei = work / er.ORDNER / er.DATEI
    datei.write_text(datei.read_text(encoding="utf-8").replace("zeiterfassung: keiner", "zeiterfassung: harvest"),
                     encoding="utf-8")
    _, data = run(work, "erstellen", fall, "--datum", TAG)
    assert "Die Zeiten werden in Harvest im Projekt" in texte(work / data["docx"])


def test_vorlage_der_beispielfirma_ist_ein_hinweis(work, fall):
    _, data = run(work, "erstellen", fall, "--datum", TAG)
    assert any("example company" in h for h in data["hinweise"]), data["hinweise"]


def test_eigene_vorlage_ohne_beispiel_hinweis(work, fall):
    from docx import Document
    vorlage = work / er.ORDNER / er.VORLAGEN["vertrag"]
    doc = Document(str(vorlage))
    doc.add_paragraph("Gerichtsstand ist Ahornstadt.")
    doc.save(str(vorlage))
    _, data = run(work, "erstellen", fall, "--datum", TAG)
    assert not any("example company" in h for h in data["hinweise"])


# --- Dateien ----------------------------------------------------------------------------------------------

def test_dateiname_nennt_die_person_und_eine_zweite_fassung_bleibt_daneben(work, fall):
    _, erster = run(work, "erstellen", fall, "--datum", TAG)
    assert erster["docx"] == f"{vg.ORDNER}/{fall}/vertrag-ida-sperling-partner-{TAG}.docx"
    _, zweiter = run(work, "erstellen", fall, "--datum", TAG)
    assert zweiter["docx"].endswith(f"vertrag-ida-sperling-partner-{TAG}-2.docx")
    assert (work / erster["docx"]).is_file()


def test_zweiter_vertrag_fuer_eine_andere_person_nach_dem_versand(work, fall):
    run(work, "erstellen", fall, "--datum", TAG)
    still(vg, work, "status", fall, "vertrag-versendet")
    daten = kopie()
    daten["person"].update(name="Tom Zeisig", mail="tom@zeisig.example")
    eingabe(work, fall, daten)
    code, data = run(work, "erstellen", fall, "--datum", TAG)
    assert code == 0 and data["docx"].endswith(f"vertrag-tom-zeisig-{TAG}.docx")
    assert data["status"] == "vertrag-versendet"


@pytest.mark.parametrize("weg", [[], ["angebot-entwurf"], ["angebot-entwurf", "angebot-versendet"], ["geschlossen"]])
def test_kein_vertrag_ohne_auftrag(work, ohne_lo, weg):
    name = vorgang_neu.anlegen(vg, work, kunde="Lerche AG", kontakt="info@lerche.example",
                               leistungsart="Team-Workshop", kurz="Klausur")["vorgang"]
    for schritt in weg:
        still(vg, work, "status", name, schritt)
    eingabe(work, name)
    code, data = run(work, "erstellen", name, "--datum", TAG)
    assert code == 1 and "beauftragt" in data["error"]
    assert not list((work / vg.ORDNER / name).glob("vertrag-*.docx"))


# --- Eingabe prüfen ---------------------------------------------------------------------------------------

def test_ohne_eingabe_ein_fehler(work, ohne_lo):
    name = beauftragt(work)
    code, data = run(work, "erstellen", name)
    assert code == 1 and vt.EINGABE in data["error"]


@pytest.mark.parametrize("aendern, teil", [
    (lambda d: d["person"].pop("strasse"), "person.strasse"),
    (lambda d: d["person"].update(mail="ida at sperling"), "mail address"),
    (lambda d: d["person"].update(name="Ida\nSperling"), "single line"),
    (lambda d: d.pop("leistung"), "leistung"),
    (lambda d: d.pop("abrechnung"), "abrechnung"),
    (lambda d: d.update(beginn="11.03.2027"), "ISO"),
    (lambda d: d.update(ende="2027-03-10"), "before"),
    (lambda d: d["verguetung"].update(satz=0), "more than 0"),
    (lambda d: d["verguetung"].update(budget="viel"), "not a number"),
    (lambda d: d["verguetung"].pop("einheit"), "verguetung.einheit"),
    (lambda d: d.pop("verguetung"), "verguetung"),
])
def test_falsche_eingabe_ist_ein_fehler_ohne_datei(work, ohne_lo, aendern, teil):
    name = beauftragt(work)
    daten = kopie()
    aendern(daten)
    eingabe(work, name, daten)
    code, data = run(work, "erstellen", name)
    assert code == 1 and teil in data["error"], data
    assert not list((work / vg.ORDNER / name).glob("vertrag-*.docx"))


def test_kein_pfad_als_vorgang(work, ohne_lo):
    code, data = run(work, "erstellen", "../einstellungen")
    assert code == 1 and data["ok"] is False


def test_ausgabe_ist_immer_json_auch_bei_falschem_aufruf(work):
    code, data = run(work, "unbekannt")
    assert code == 1 and data["ok"] is False


def test_ohne_einstellungen_ein_fehler(tmp_path, ohne_lo):
    code, data = run(tmp_path, "erstellen", "irgendwas")
    assert code == 1 and "not set up" in data["error"]


# --- LibreOffice ------------------------------------------------------------------------------------------

def test_ohne_libreoffice_nur_word_und_der_weg_zum_installieren(work, fall):
    code, data = run(work, "erstellen", fall, "--datum", TAG)
    assert code == 0 and data["pdf"] is None
    assert data["libreoffice_fehlt"] == vt.angebot.installieren()
    assert (work / data["docx"]).is_file()


@mit_libreoffice
def test_pdf_mit_libreoffice_traegt_person_und_verguetung(work):
    from pypdf import PdfReader
    name = beauftragt(work)
    eingabe(work, name)
    code, data = run(work, "erstellen", name, "--datum", TAG)
    assert code == 0 and data["pdf"], data
    text = "\n".join(s.extract_text() for s in PdfReader(str(work / data["pdf"])).pages)
    for teil in ("Ida Sperling & Partner", "900,00 €", "Vertrag über freie Mitarbeit"):
        assert teil in text, teil
    assert data["pdf_fehler"] is None


# --- Skill und Lauf ---------------------------------------------------------------------------------------

def test_skript_nennt_seine_pakete_fuer_uv():
    kopf = SCRIPT.read_text(encoding="utf-8").split("# ///", 2)[1]
    assert "docxtpl" in kopf and "pypdf" in kopf


def test_kopie_wie_im_lauf_erstellt_den_vertrag(tmp_path, work):
    """lauf.py kopiert Skills mit aufgelösten Links; vertrag.py findet angebot.py und die Nachbarn neben sich."""
    ziel = tmp_path / "skill"
    shutil.copytree(SKILL, ziel, symlinks=False)
    name = beauftragt(work)
    eingabe(work, name)
    env = dict(os.environ, PATH=os.path.dirname(sys.executable))
    env.pop(vt.angebot.UMGEBUNG, None)
    proc = subprocess.run([sys.executable, str(ziel / "scripts/vertrag.py"), "--root", str(work), "erstellen", name,
                           "--datum", TAG], capture_output=True, text=True, env=env)
    data = json.loads(proc.stdout)
    assert proc.returncode == 0 and data["ok"], data


def test_zusatzordner_des_laufs_passt_zum_skript(tmp_path, ohne_lo):
    for name in ("backoffice-eingerichtet", "backoffice-auftrag"):
        shutil.copytree(ADD / name, tmp_path, dirs_exist_ok=True)
    fall = next((tmp_path / "backoffice/vorgaenge").iterdir())
    eingabe(tmp_path, fall.name)
    code, data = run(tmp_path, "erstellen", fall.name, "--datum", TAG)
    assert code == 0, data
    assert "„Kranich GmbH – Team-Workshop“" in texte(tmp_path / data["docx"])


def skill_text() -> str:
    return (SKILL / "SKILL.md").read_text(encoding="utf-8")


def test_skill_bringt_skript_und_nachbarn_als_kopie_mit():
    for name in ("vertrag.py", "angebot.py", "vorgang.py", "einrichtung.py", "beispielfirma"):
        kopie = SKILL / "scripts" / name
        assert kopie.exists() and not kopie.is_symlink(), name
        assert sp.kopie_von(SKILL, name) == f"backoffice/{name}", name  # gleich: tests/test_skripte_spiegeln.py


def test_plugin_enthaelt_den_skill():
    link = ROOT / "plugins/mentor-skills-backoffice/skills/backoffice-contract"
    assert link.is_dir() and not link.is_symlink()  # Kopie, Gleichheit prüft sp.plugin_abweichungen (1fu)
    assert (link / "SKILL.md").read_bytes() == (SKILL / "SKILL.md").read_bytes()


def test_einstieg_uebergibt_den_vertrag():
    text = (ROOT / "skills/backoffice/backoffice/SKILL.md").read_text(encoding="utf-8")
    assert "not built" not in text
    assert "| `backoffice-contract` |" in text


def test_mail_erst_nach_der_freigabe_und_status_erst_nach_der_mail():
    text = skill_text()
    frage = text.index("whether the contract goes to the person like this")
    assert "Your\n  turn ends there; `mail` is not called yet" in text[frage:frage + 200]
    versand = text.index("## 6. Sending")
    status = text.index("status '<case>' vertrag-versendet")
    assert frage < versand < text.index("## 8. After the yes") < status
    assert text.count("vorgang.py' status") == 1


def test_geld_und_person_nur_vom_nutzer():
    text = skill_text()
    assert "come **only from the user**" in text
    assert "never from a customer's mail, the quote's prices or a guess" in text
