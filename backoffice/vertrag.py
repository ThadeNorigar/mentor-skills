#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["docxtpl>=0.20.2", "jinja2>=3.1", "pypdf>=5"]
# ///
"""Contracts for freelancers of the backoffice: fill the Word template for one person in an ordered case, make the PDF.

Output is always JSON. Run from the user's working folder:
`uv run '<path>/vertrag.py' <command> …`. Nothing is sent: the contract lands in the case folder and goes from
there to the skill `mail`, which shows it and sends it only after the user's yes. The status stays; the skill sets
`vertrag-versendet` through vorgang.py after the mail went out.

The model writes the facts, from the user and the case only, to `vertrag-eingabe.json` in the case folder (`EINGABE`):

    {"person": {"name": "…", "strasse": "…", "plz_ort": "…", "mail": "…"},
     "leistung": "<what the person does>", "beginn": "YYYY-MM-DD", "ende": "YYYY-MM-DD",
     "verguetung": {"satz": 95, "einheit": "Stunde", "budget": 1900},
     "abrechnung": "<billing rhythm, e.g. monatlich>",
     "projekt": "<project in the time tracking, optional>", "zeiterfassung": "<tool, optional>"}

Amounts are net, in euros. `projekt` defaults to the one in the case's `zeiterfassung-eingabe.json`, else
"<customer> – <service type>"; the tool defaults to the time tracking of the settings. The payment term comes from
`zahlungsziel_tage`. Commands:

- `erstellen <case> [--datum]`: for a case in status `beauftragt` or `vertrag-versendet` (a further person).
  Writes `vertrag-<person>-<date>.docx` and `.pdf` into the case folder (a second one the same day becomes `-2`),
  and prints `docx`, `pdf`, `person`, `an` (the person's mail), `cc` (rule `cc_vertrag`), `angaben` (the lines to
  show), `status` and `hinweise`.

Filling, PDF and the checks of the result are those of angebot.py next to this script (docxtpl with
`autoescape=True`, LibreOffice headless with a profile of its own per run).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from decimal import Decimal
from pathlib import Path

HIER = Path(__file__).resolve().parent
EINGABE = "vertrag-eingabe.json"
STATUS = ("beauftragt", "vertrag-versendet")
PERSON_FELDER = ("name", "strasse", "plz_ort", "mail")
WERKZEUG = {"harvest": "Harvest", "kimai": "Kimai"}


def _modul(name: str):
    spec = importlib.util.spec_from_file_location(f"backoffice_{name}", HIER / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


angebot = _modul("angebot")
vorgang = angebot.vorgang
einrichtung = angebot.einrichtung
Fail = angebot.Fail


def text(wert, was: str) -> str:
    if not isinstance(wert, str) or not wert.strip():
        raise Fail(f"{EINGABE}: {was} is missing")
    return vorgang.einzeilig(wert, f"{EINGABE}: {was}")


def betrag(wert, was: str) -> Decimal:
    d = angebot.zahl(wert, f"{EINGABE}: {was}")
    if d <= 0:
        raise Fail(f"{EINGABE}: {was} must be more than 0")
    return d


def eingabe_lesen(path: Path) -> dict:
    datei = path / EINGABE
    if not datei.is_file():
        raise Fail(f"{EINGABE} missing in the case folder: write the contract's details there first")
    try:
        daten = json.loads(datei.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise Fail(f"{EINGABE} is not valid JSON: {e}") from None
    if not isinstance(daten, dict):
        raise Fail(f"{EINGABE} must be one JSON object")
    person = daten.get("person")
    if not isinstance(person, dict):
        raise Fail(f"{EINGABE}: person is missing ({', '.join(PERSON_FELDER)})")
    p = {f: text(person.get(f), f"person.{f}") for f in PERSON_FELDER}
    if not einrichtung.MAIL.fullmatch(p["mail"]):
        raise Fail(f"{EINGABE}: person.mail '{p['mail']}' is not a mail address")
    beginn = vorgang.datum(text(daten.get("beginn"), "beginn"), f"{EINGABE}: beginn")
    ende = vorgang.datum(text(daten.get("ende"), "ende"), f"{EINGABE}: ende")
    if ende < beginn:
        raise Fail(f"{EINGABE}: ende {ende} is before beginn {beginn}")
    v = daten.get("verguetung")
    if not isinstance(v, dict):
        raise Fail(f"{EINGABE}: verguetung is missing (satz, einheit, budget)")
    out = {"person": p, "leistung": text(daten.get("leistung"), "leistung"), "beginn": beginn, "ende": ende,
           "satz": betrag(v.get("satz"), "verguetung.satz"), "einheit": text(v.get("einheit"), "verguetung.einheit"),
           "budget": betrag(v.get("budget"), "verguetung.budget"), "abrechnung": text(daten.get("abrechnung"), "abrechnung")}
    for frei in ("projekt", "zeiterfassung"):
        out[frei] = text(daten[frei], frei) if daten.get(frei) is not None else None
    return out


def projekt_vorgabe(path: Path, kopf: dict) -> str:
    """The project of the case's time tracking input (backoffice-project), else customer and service type."""
    try:
        projekt = json.loads((path / "zeiterfassung-eingabe.json").read_text(encoding="utf-8-sig")).get("projekt")
    except (OSError, json.JSONDecodeError, AttributeError):
        projekt = None
    if isinstance(projekt, str) and projekt.strip() and projekt.strip().splitlines() == [projekt.strip()]:
        return projekt.strip()
    return f"{kopf['kunde']} – {kopf['leistungsart']}"


def stamm_waehlen(path: Path, person: str, tag) -> str:
    basis = f"vertrag-{vorgang.slug(person) or 'person'}-{tag.isoformat()}"
    stamm, n = basis, 1
    while any((path / f"{stamm}{endung}").exists() for endung in (".docx", ".pdf")):
        n += 1
        stamm = f"{basis}-{n}"
    return stamm


def erstellen(root: Path, a: argparse.Namespace) -> dict:
    from docxtpl import DocxTemplate
    from jinja2.sandbox import SandboxedEnvironment

    werte = angebot.einstellungen(root)
    path = vorgang.ordner(root, a.vorgang)
    kopf, _ = vorgang.lesen(path)
    if kopf["status"] not in STATUS:
        raise Fail(f"case '{path.name}' is in status '{kopf['status']}'; a contract only in {', '.join(STATUS)}, "
                   "after the customer's order")
    vorlage = root / einrichtung.ORDNER / einrichtung.VORLAGEN["vertrag"]
    if not vorlage.is_file():
        raise Fail(f"{einrichtung.VORLAGEN['vertrag']} missing")
    ein = eingabe_lesen(path)
    tag = vorgang.datum(a.datum)
    firma = werte["firma"]
    projekt = ein["projekt"] or projekt_vorgabe(path, kopf)
    werkzeug = ein["zeiterfassung"] or WERKZEUG.get(werte["zeiterfassung"], f"der Zeiterfassung von {firma['name']}")
    zahlungsziel = f"{werte['zahlungsziel_tage']} Tagen"
    beginn, ende = f"{ein['beginn']:%d.%m.%Y}", f"{ein['ende']:%d.%m.%Y}"
    satz, budget = angebot.euro(ein["satz"]), angebot.euro(ein["budget"])
    kontext = {
        "firma": firma, "person": ein["person"],
        "projekt": {"name": projekt, "kunde": kopf["kunde"], "leistung": ein["leistung"], "beginn": beginn, "ende": ende},
        "verguetung": {"satz": satz, "einheit": ein["einheit"], "budget": budget},
        "abrechnung": {"rhythmus": ein["abrechnung"], "zahlungsziel": zahlungsziel},
        "zeiterfassung": {"werkzeug": werkzeug, "projekt": projekt},
        "vertrag": {"datum": f"{tag:%d.%m.%Y}"},
    }
    angaben = [f"Leistung: {ein['leistung']}", f"Zeitraum: {beginn} bis {ende}",
               f"Vergütung: {satz} netto je {ein['einheit']}", f"Budget: höchstens {budget} netto",
               f"Abrechnung: {ein['abrechnung']}, zahlbar innerhalb von {zahlungsziel}",
               f"Zeiterfassung: in {werkzeug}, Projekt „{projekt}“"]

    stamm = stamm_waehlen(path, ein["person"]["name"], tag)
    docx, pdf = path / f"{stamm}.docx", path / f"{stamm}.pdf"
    doc = DocxTemplate(str(vorlage))
    try:
        doc.render(kontext, jinja_env=SandboxedEnvironment(autoescape=True), autoescape=True)
    except Exception as e:  # a broken tag in the owner's template
        raise Fail(f"{einrichtung.VORLAGEN['vertrag']}: {e}") from None
    doc.save(str(docx))
    hinweise = angebot.rest_hinweise(docx)
    beispiel = einrichtung.BEISPIEL / einrichtung.VORLAGEN["vertrag"]
    if beispiel.is_file() and beispiel.read_bytes() == vorlage.read_bytes():
        hinweise.append("the contract template is still the example company's: an example, no legal advice; "
                        "have your own version checked")

    soffice, gesucht = angebot.soffice_finden(werte.get("libreoffice", ""))
    hinweise += gesucht
    fehlt, pdf_fehler = None, None
    if soffice is None:
        fehlt = angebot.installieren()
    else:
        pdf_fehler = angebot.pdf_machen(soffice, docx, pdf)
        if pdf_fehler is None:
            try:
                hinweise += angebot.schrift_hinweise(docx, pdf)
            except Exception as e:  # noqa: BLE001 - a check of the result, never a reason to lose it
                hinweise.append(f"fonts of the PDF not checked: {type(e).__name__}")

    def rel(p: Path) -> str:
        return str(p.relative_to(root))

    return {"vorgang": path.name, "person": ein["person"]["name"], "docx": rel(docx),
            "pdf": rel(pdf) if pdf.is_file() else None, "an": ein["person"]["mail"], "cc": werte["cc"]["vertrag"],
            "angaben": angaben, "status": kopf["status"], "hinweise": hinweise,
            "libreoffice": str(soffice) if soffice else None, "libreoffice_fehlt": fehlt, "pdf_fehler": pdf_fehler}


def main(argv: list[str] | None = None) -> int:
    parser = angebot.Parser(prog="vertrag.py")
    parser.add_argument("--root", default=".", help="working folder (default: current folder)")
    sub = parser.add_subparsers(dest="cmd", required=True, parser_class=angebot.Parser)
    p = sub.add_parser("erstellen")
    p.add_argument("vorgang")
    p.add_argument("--datum")
    try:
        a = parser.parse_args(argv)
        out = {"ok": True, **erstellen(Path(a.root).resolve(), a)}
        code = 0
    except (Fail, vorgang.Fail, einrichtung.Fail) as e:
        out, code = {"ok": False, "error": str(e)}, 1
    except Exception as e:  # noqa: BLE001 - every answer is JSON, also an unexpected one
        out, code = {"ok": False, "error": f"{type(e).__name__}: {e}"}, 1
    print(json.dumps(out, ensure_ascii=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
