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


def anlegen(work, **extra):
    werte = {"kunde": "Kranich & Söhne GmbH", "kontakt": "lena.mohn@kranich-beispiel.de",
             "leistungsart": "workshop", "kurz": "Teamtag Frühjahr", "datum": "2026-12-01"}
    werte.update(extra)
    args = ["create"]
    for k, v in werte.items():
        if v is not None:
            args += [f"--{k}", v]
    code, data = run(work, *args)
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
    args = ["create", "--kunde", "Kranich GmbH", "--kontakt", "info@kranich-beispiel.de",
            "--leistungsart", "coaching", "--kurz", "Führung"]
    i = args.index(f"--{fehlt}")
    del args[i:i + 2]
    code, data = run(work, *args)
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
