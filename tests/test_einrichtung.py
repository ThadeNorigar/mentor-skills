"""Tests für die Einrichtung des Backoffice (backoffice/einrichtung.py, mentor-skills-83b.6).

Die Einstellungen liegen unter `backoffice/einstellungen/` im Arbeitsordner; Ausgangspunkt ist die
erfundene Beispielfirma unter `backoffice/beispielfirma/`. Firma, Kunden und Personen sind erfunden.
"""

import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import skripte_spiegeln as sp  # noqa: E402
SCRIPT = ROOT / "backoffice/einrichtung.py"
BEISPIEL = ROOT / "backoffice/beispielfirma"
_spec = importlib.util.spec_from_file_location("einrichtung", SCRIPT)
er = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(er)

sys.path.insert(0, str(ROOT / "scripts"))
import lauf_pruefung  # noqa: E402

KONTEXT = {
    "firma": {"name": "Feldahorn Beratung", "inhaber": "Mara Feldahorn", "strasse": "Beispielweg 12",
              "plz_ort": "00000 Ahornstadt", "mail": "angebote@feldahorn-beratung.example"},
    "kunde": {"name": "Kranich & Söhne GmbH", "kontakt": "Lena Mohn", "strasse": "Uferstraße 3",
              "plz_ort": "00000 Kranichfeld"},
    "angebot": {"nummer": "A-2027-004", "datum": "04.01.2027", "gueltig_bis": "03.02.2027",
                "zahlungsziel": "14 Tage nach Rechnung"},
    "leistungsart": "Team-Workshop",
    "einleitung": "vielen Dank für Ihre Anfrage zum Teamtag im Frühjahr.",
    "posten": [{"text": "Workshop ganzer Tag", "menge": "1", "einheit": "Tag", "preis": "1.650,00 €",
                "betrag": "1.650,00 €"},
               {"text": "Fahrtkosten", "menge": "80", "einheit": "km", "preis": "0,40 €", "betrag": "32,00 €"}],
    "summe": {"netto": "1.682,00 €", "ust_satz": "19 %", "ust": "319,58 €", "brutto": "2.001,58 €"},
    "person": {"name": "Jonas Birkner", "strasse": "Wiesenpfad 7", "plz_ort": "00000 Ahornstadt",
               "mail": "jonas.birkner@beispiel.example"},
    "projekt": {"name": "Teamtag Frühjahr", "kunde": "Kranich & Söhne GmbH", "beginn": "01.03.2027",
                "ende": "31.03.2027", "leistung": "Co-Moderation des Teamtags"},
    "verguetung": {"satz": "700,00 €", "einheit": "Tag", "budget": "1.400,00 €"},
    "abrechnung": {"rhythmus": "nach Abschluss", "zahlungsziel": "14 Tage"},
    "zeiterfassung": {"werkzeug": "Zeiterfassung der Firma", "projekt": "Kranich Teamtag"},
    "vertrag": {"datum": "15.02.2027"},
}


def run(work, *args):
    out = io.StringIO()
    with redirect_stdout(out):
        code = er.main(["--root", str(work), *args])
    return code, json.loads(out.getvalue())


@pytest.fixture
def work(tmp_path):
    return tmp_path


@pytest.fixture
def eingerichtet(work):
    code, data = run(work, "beispiel")
    assert code == 0, data
    return work / "backoffice/einstellungen"


def kopf_setzen(datei: Path, key: str, value: str) -> None:
    text = datei.read_text(encoding="utf-8")
    neu, n = re.subn(rf"(?m)^{key}:.*$", f"{key}: {value}" if value else f"{key}:", text, count=1)
    assert n == 1, key
    datei.write_text(neu, encoding="utf-8")


def docx_ersetzen(datei: Path, alt: str, neu: str) -> None:
    """Text in document.xml ersetzen, alle anderen Teile bleiben."""
    tmp = datei.with_suffix(".tmp")
    with zipfile.ZipFile(datei) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "word/document.xml":
                text = data.decode("utf-8")
                assert alt in text, alt
                data = text.replace(alt, neu).encode("utf-8")
            zout.writestr(item, data)
    tmp.replace(datei)


# --- Beispielfirma ------------------------------------------------------------------------------

def test_ohne_einstellungen_meldet_pruefen_nicht_eingerichtet(work):
    code, data = run(work, "pruefen")
    assert code == 1
    assert data["ok"] is False
    assert data["eingerichtet"] is False


def test_beispiel_kopiert_die_beispielfirma_vollstaendig(work):
    code, data = run(work, "beispiel")
    assert code == 0, data
    ziel = work / "backoffice/einstellungen"
    for name in ("einstellungen.md", "leistungsarten.md", "vorlagen/angebot.docx", "vorlagen/vertrag.docx",
                 "vorlagen/nachfrage.md", "vorlagen/follow-up.md"):
        assert (ziel / name).is_file(), name
    assert sorted(data["dateien"]) == sorted(
        p.relative_to(BEISPIEL).as_posix() for p in BEISPIEL.rglob("*") if p.is_file())


def test_beispiel_ueberschreibt_keine_vorhandenen_einstellungen(eingerichtet, work):
    datei = eingerichtet / "einstellungen.md"
    kopf_setzen(datei, "firma", "Eigene Firma")
    (eingerichtet / "vorlagen/vertrag.docx").unlink()
    code, data = run(work, "beispiel")
    assert code == 0, data
    assert data["dateien"] == ["vorlagen/vertrag.docx"]
    assert "einstellungen.md" in data["behalten"]
    assert "firma: Eigene Firma" in datei.read_text(encoding="utf-8")


def test_beispiel_ergaenzt_einen_ordner_mit_eigener_vorlage(work):
    """Ein Ordner mit nur der eigenen Vorlage ist noch nicht eingerichtet; die Einrichtung läuft trotzdem an."""
    eigene = work / "backoffice/einstellungen/vorlagen/angebot.docx"
    eigene.parent.mkdir(parents=True)
    shutil.copyfile(BEISPIEL / "vorlagen/vertrag.docx", eigene)
    assert run(work, "pruefen")[1]["eingerichtet"] is False
    code, data = run(work, "beispiel")
    assert code == 0 and data["behalten"] == ["vorlagen/angebot.docx"]
    assert eigene.read_bytes() == (BEISPIEL / "vorlagen/vertrag.docx").read_bytes()


def test_beispielfirma_besteht_die_pruefung_mit_allen_bereichen(eingerichtet, work):
    code, data = run(work, "pruefen")
    assert code == 0, data
    assert data["eingerichtet"] is True
    assert data["fehler"] == []
    e = data["einstellungen"]
    assert e["firma"]["name"] == "Feldahorn Beratung"
    assert e["follow_up_tage"] == 28
    assert e["zeiterfassung"] == "keiner"
    assert set(e["cc"]) == {"angebot", "nachfrage", "follow-up", "vertrag"}
    assert len(data["leistungsarten"]) >= 3
    for art in data["leistungsarten"]:
        assert art["pflichtangaben"], art["name"]
        assert art["konditionen"].strip(), art["name"]
    assert set(data["vorlagen"]) == {"angebot", "vertrag", "nachfrage", "follow-up"}
    for name, v in data["vorlagen"].items():
        assert v["platzhalter"], name
        assert v["unbekannt"] == [], name


def test_pruefen_gibt_die_anschrift_nicht_aus(eingerichtet, work):
    """o0v: Straße und Ort braucht nur das Skript für die Vorlage; die Ausgabe sagt nur, ob sie gesetzt sind."""
    code, data = run(work, "pruefen")
    assert code == 0, data
    roh = json.dumps(data, ensure_ascii=False)
    assert "Beispielweg 12" not in roh and "00000 Ahornstadt" not in roh
    assert data["einstellungen"]["firma"]["anschrift"] == "gesetzt"
    assert "strasse" not in data["einstellungen"]["firma"]


def test_pruefen_meldet_fehlende_anschrift(eingerichtet, work):
    kopf_setzen(eingerichtet / "einstellungen.md", "plz_ort", "")
    code, data = run(work, "pruefen")
    assert code == 1
    assert data["einstellungen"]["firma"]["anschrift"] == "fehlt"
    assert any("plz_ort" in f for f in data["fehler"])


def test_einstellungen_liefert_den_skripten_die_anschrift(eingerichtet):
    """Die Vorlagen brauchen Straße und Ort: `einstellungen()` liefert sie den Skripten weiter."""
    werte, fehler = er.einstellungen(eingerichtet / "einstellungen.md")
    assert fehler == []
    assert werte["firma"]["strasse"] == "Beispielweg 12"


def test_beispielfirma_ist_erfunden_ohne_telefonnummer():
    for path in BEISPIEL.rglob("*"):
        if path.suffix == ".md":
            texte = [path.read_text(encoding="utf-8")]
        elif path.suffix == ".docx":
            texte = er.docx_absaetze(path)
        else:
            continue
        for text in texte:
            assert not lauf_pruefung.phone_numbers(text), (path.name, text)
            for mail in re.findall(r"[\w.+-]+@[\w.-]+", text):
                assert mail.endswith(".example"), mail


# --- Word-Vorlagen in docxtpl-Syntax ------------------------------------------------------------

@pytest.mark.parametrize("name", ["angebot", "vertrag"])
def test_word_vorlage_fuellt_mit_docxtpl_jeden_platzhalter(name, tmp_path):
    import docxtpl
    vorlage = docxtpl.DocxTemplate(BEISPIEL / f"vorlagen/{name}.docx")
    vorlage.render(KONTEXT, autoescape=True)  # ohne autoescape verschwindet das & aus „Kranich & Söhne“
    ziel = tmp_path / f"{name}.docx"
    vorlage.save(ziel)
    text = "\n".join(er.docx_absaetze(ziel))
    assert "{{" not in text and "{%" not in text and "}}" not in text
    assert "Feldahorn Beratung" in text
    if name == "angebot":
        assert "Kranich & Söhne GmbH" in text and "Fahrtkosten" in text and "2.001,58 €" in text
    else:
        assert "Jonas Birkner" in text and "Kranich Teamtag" in text and "1.400,00 €" in text


@pytest.mark.parametrize("name", ["angebot", "vertrag"])
def test_docxtpl_kennt_genau_die_variablen_aus_der_pruefung(name, eingerichtet, work):
    import docxtpl
    _, data = run(work, "pruefen")
    wurzeln = {p.split(".")[0] for p in data["vorlagen"][name]["platzhalter"]}
    assert docxtpl.DocxTemplate(BEISPIEL / f"vorlagen/{name}.docx").get_undeclared_template_variables() == wurzeln


@pytest.mark.parametrize("name", ["nachfrage", "follow-up"])
def test_textvorlage_fuellt_mit_jinja(name):
    import jinja2
    text = (BEISPIEL / f"vorlagen/{name}.md").read_text(encoding="utf-8")
    out = jinja2.Template(text, undefined=jinja2.StrictUndefined).render(
        anrede="Guten Tag Frau Mohn", fehlend=["Anzahl der Teilnehmenden", "Ort"], follow_up_nr=2, **KONTEXT)
    assert "{{" not in out and "{%" not in out
    assert "Mara Feldahorn" in out


def test_generator_erzeugt_die_vorlagen_im_repo(tmp_path):
    subprocess.run([sys.executable, str(ROOT / "scripts/beispielfirma_vorlagen.py"), str(tmp_path)], check=True)
    for name in ("angebot.docx", "vertrag.docx"):
        assert er.docx_absaetze(tmp_path / name) == er.docx_absaetze(BEISPIEL / "vorlagen" / name), name


# --- Prüfung eigener Einstellungen --------------------------------------------------------------

def test_zerschnittener_platzhalter_ist_ein_fehler(eingerichtet, work):
    datei = eingerichtet / "vorlagen/angebot.docx"
    docx_ersetzen(datei, "{{ kunde.name }}", "{{ kunde.na</w:t></w:r><w:r><w:t>me }")
    code, data = run(work, "pruefen")
    assert code == 1
    assert any("angebot.docx" in f and "kunde.na" in f for f in data["fehler"]), data["fehler"]


def test_offene_schleife_ist_ein_fehler(eingerichtet, work):
    datei = eingerichtet / "vorlagen/nachfrage.md"
    text = datei.read_text(encoding="utf-8")
    datei.write_text(text.replace("{% endfor %}", ""), encoding="utf-8")
    code, data = run(work, "pruefen")
    assert code == 1
    assert any("nachfrage.md" in f and "for" in f for f in data["fehler"]), data["fehler"]


def test_unbekannter_platzhalter_ist_ein_hinweis_kein_fehler(eingerichtet, work):
    docx_ersetzen(eingerichtet / "vorlagen/angebot.docx", "{{ kunde.name }}", "{{ kundenname }}")
    code, data = run(work, "pruefen")
    assert code == 0, data
    assert data["vorlagen"]["angebot"]["unbekannt"] == ["kundenname"]
    assert data["vorlagen"]["angebot"]["fehlend"] == ["kunde.name"]
    assert any("kundenname" in h for h in data["hinweise"])


def test_vertippter_platzhalter_ist_ein_hinweis(eingerichtet, work):
    docx_ersetzen(eingerichtet / "vorlagen/angebot.docx", "{{ summe.brutto }}", "{{ summe.bruto }}")
    _, data = run(work, "pruefen")
    v = data["vorlagen"]["angebot"]
    assert v["unbekannt"] == ["summe.bruto"] and v["fehlend"] == ["summe.brutto"]


@pytest.mark.parametrize("tag,namen", [
    ("{{ a if b else c }}", ["a", "b", "c"]),
    ("{{ posten[0].preis }}", ["posten.preis"]),
    ("{{ x|default(y) }}", ["x", "y"]),
    ("{{ 'text' ~ kunde.name|upper }}", ["kunde.name"]),
    ("{% for k, v in d.items() %}{{ k }}{{ v }}{% endfor %}", ["d"]),
    ("{% for i in range(3) %}{{ i }}{% endfor %}", []),
    ("{% set n = kunde.name %}{{ n }}", ["kunde.name"]),
])
def test_platzhalter_liest_jinja_ausdruecke(tag, namen):
    assert er.platzhalter("t", [tag]) == (namen, [])


def test_fehlende_vorlage_ist_ein_fehler(eingerichtet, work):
    (eingerichtet / "vorlagen/vertrag.docx").unlink()
    code, data = run(work, "pruefen")
    assert code == 1
    assert any("vertrag.docx" in f for f in data["fehler"])


def test_keine_word_datei_ist_ein_fehler(eingerichtet, work):
    (eingerichtet / "vorlagen/angebot.docx").write_text("kein Word", encoding="utf-8")
    code, data = run(work, "pruefen")
    assert code == 1
    assert any("angebot.docx" in f for f in data["fehler"])


@pytest.mark.parametrize("key,value,teil", [
    ("follow_up_tage", "0", "follow_up_tage"),
    ("follow_up_tage", "vier Wochen", "follow_up_tage"),
    ("zeiterfassung", "excel", "zeiterfassung"),
    ("cc_angebot", "buero-ohne-at", "cc_angebot"),
    ("firma", "", "firma"),
    ("ust_satz", "neunzehn", "ust_satz"),
])
def test_falsche_kopfdaten_sind_fehler(eingerichtet, work, key, value, teil):
    kopf_setzen(eingerichtet / "einstellungen.md", key, value)
    code, data = run(work, "pruefen")
    assert code == 1
    assert any(teil in f for f in data["fehler"]), data["fehler"]


def test_unbekannter_kopfschluessel_ist_ein_fehler(eingerichtet, work):
    datei = eingerichtet / "einstellungen.md"
    datei.write_text(datei.read_text(encoding="utf-8").replace("---\n", "---\nfarbe: blau\n", 1), encoding="utf-8")
    code, data = run(work, "pruefen")
    assert code == 1
    assert any("farbe" in f for f in data["fehler"])


def test_cc_regel_mit_mehreren_adressen(eingerichtet, work):
    kopf_setzen(eingerichtet / "einstellungen.md", "cc_vertrag", "buero@feldahorn-beratung.example, a@b.example")
    _, data = run(work, "pruefen")
    assert data["einstellungen"]["cc"]["vertrag"] == ["buero@feldahorn-beratung.example", "a@b.example"]


def test_leistungsart_ohne_pflichtangaben_ist_ein_fehler(eingerichtet, work):
    datei = eingerichtet / "leistungsarten.md"
    datei.write_text(datei.read_text(encoding="utf-8") + "\n## Supervision\n\n### Konditionen\n\n90 € je Stunde.\n",
                     encoding="utf-8")
    code, data = run(work, "pruefen")
    assert code == 1
    assert any("Supervision" in f and "Pflichtangaben" in f for f in data["fehler"]), data["fehler"]


def test_leistungsart_ohne_konditionen_ist_ein_fehler(eingerichtet, work):
    datei = eingerichtet / "leistungsarten.md"
    datei.write_text(datei.read_text(encoding="utf-8") + "\n## Supervision\n\n### Pflichtangaben\n\n- Termin\n",
                     encoding="utf-8")
    code, data = run(work, "pruefen")
    assert code == 1
    assert any("Supervision" in f and "Konditionen" in f for f in data["fehler"]), data["fehler"]


def test_doppelte_leistungsart_ist_ein_fehler(eingerichtet, work):
    datei = eingerichtet / "leistungsarten.md"
    text = datei.read_text(encoding="utf-8")
    erste = re.search(r"(?ms)^## .*?(?=^## |\Z)", text).group(0)
    datei.write_text(text + "\n" + erste, encoding="utf-8")
    code, data = run(work, "pruefen")
    assert code == 1
    assert any("twice" in f for f in data["fehler"]), data["fehler"]


def test_ausgabe_ist_immer_json_auch_bei_falschem_aufruf(work):
    code, data = run(work, "unbekannt")
    assert code == 1 and data["ok"] is False


def test_skript_laeuft_als_programm_ohne_fremde_pakete(work):
    proc = subprocess.run([sys.executable, "-I", str(SCRIPT), "--root", str(work), "beispiel"],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert json.loads(proc.stdout)["ok"] is True


def test_skill_bringt_skript_und_beispielfirma_als_kopie_mit():
    skill = ROOT / "skills/backoffice/backoffice-setup"
    for name in ("einrichtung.py", "beispielfirma"):
        kopie = skill / "scripts" / name
        assert kopie.exists() and not kopie.is_symlink(), name
        assert sp.kopie_von(skill, name) == f"backoffice/{name}", name  # gleich: tests/test_skripte_spiegeln.py


def test_kopie_wie_im_lauf_findet_die_beispielfirma(tmp_path, work):
    """lauf.py kopiert Skills mit aufgelösten Links; das Skript findet die Beispielfirma neben sich."""
    kopie = tmp_path / "skill"
    shutil.copytree(ROOT / "skills/backoffice/backoffice-setup", kopie, symlinks=False)
    ziel = tmp_path / "arbeit"
    ziel.mkdir()
    proc = subprocess.run([sys.executable, "-I", str(kopie / "scripts/einrichtung.py"), "--root", str(ziel),
                           "beispiel"], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout
    assert (ziel / "backoffice/einstellungen/vorlagen/angebot.docx").is_file()


def test_fixture_fuer_den_lauf_gleicht_der_beispielfirma():
    import filecmp
    fixture = ROOT / "tests/fixtures/add/backoffice-eingerichtet/backoffice/einstellungen"
    namen = sorted(p.relative_to(BEISPIEL).as_posix() for p in BEISPIEL.rglob("*") if p.is_file())
    assert namen == sorted(p.relative_to(fixture).as_posix() for p in fixture.rglob("*") if p.is_file())
    for name in namen:
        assert filecmp.cmp(BEISPIEL / name, fixture / name, shallow=False), name


def test_einstellungen_mit_windows_zeilenenden_bestehen(eingerichtet, work):
    for name in ("einstellungen.md", "leistungsarten.md", "vorlagen/nachfrage.md"):
        datei = eingerichtet / name
        datei.write_bytes(datei.read_bytes().replace(b"\n", b"\r\n"))
    code, data = run(work, "pruefen")
    assert code == 0, data["fehler"]
    assert data["einstellungen"]["follow_up_tage"] == 28
