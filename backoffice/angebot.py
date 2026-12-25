#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["docxtpl>=0.20.2", "jinja2>=3.1", "pypdf>=5"]
# ///
"""Quotes of the backoffice: fill the Word template for one case, compute the sums, make the PDF.

Output is always JSON. Run from the user's working folder:
`uv run '<path>/angebot.py' <command> …`. Nothing is sent: the quote lands in the case folder and goes
from there to the skill `mail`, which shows it and sends it only after the user's yes.

The model decides the items from the service type's conditions and writes them, with how each one follows
from the conditions, to `angebot-eingabe.json` in the case folder (`EINGABE`):

    {"kunde": {"kontakt": "<contact person>", "strasse": "…", "plz_ort": "…"},
     "einleitung": "<one paragraph>",
     "posten": [{"text": "…", "menge": 1, "einheit": "Tag", "preis": 1650, "herleitung": "…"}]}

`kunde.name` may override the customer from the case head. Prices are net, in euros, never negative.
This script does every sum: amount per item, net, VAT from `ust_satz`, gross. Commands:

- `erstellen <case> [--datum]`: for a case in status `anfrage`, `klaerung` or `angebot-entwurf`. Writes
  `angebot-<date>.docx`, `.pdf` and `.json` into the case folder (a second one the same day becomes
  `angebot-<date>-2.*`, an earlier one stays), sets the status `angebot-entwurf`, and prints `docx`, `pdf`,
  `nummer`, `rechenweg` (the lines to show), `summe`, `an` (the case's contact), `cc` (rule `cc_angebot`),
  `thread` and `hinweise`. A new draft of the same case keeps its quote number.

The template is `vorlagen/angebot.docx` of the settings, filled with docxtpl and `autoescape=True` (without
it an `&` in a customer's name breaks the document). The PDF comes from LibreOffice headless with a profile
of its own per run (docs/research/2026-12-25-docx-zu-pdf.md). Without LibreOffice the Word file is still
written, `pdf` is null and `libreoffice_fehlt` says how to get it without admin rights.

LibreOffice is searched in this order: `libreoffice` in the settings head (a path), the environment variable
`BACKOFFICE_LIBREOFFICE`, `soffice` or `libreoffice` on the PATH, then the usual places per system.
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

HIER = Path(__file__).resolve().parent
EINGABE = "angebot-eingabe.json"
STATUS = ("anfrage", "klaerung", "angebot-entwurf")
KUNDE_FELDER = ("kontakt", "strasse", "plz_ort")
UMGEBUNG = "BACKOFFICE_LIBREOFFICE"
ZEIT = 180  # seconds for one conversion; the first start with a new profile took one second
CENT = Decimal("0.01")
# Office fonts and their metric twins, which LibreOffice brings along: no shifted line breaks.
ZWILLINGE = {"calibri": "carlito", "cambria": "caladea", "arial": "liberationsans", "helvetica": "liberationsans",
             "timesnewroman": "liberationserif", "couriernew": "liberationmono"}


def _modul(name: str):
    spec = importlib.util.spec_from_file_location(f"backoffice_{name}", HIER / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vorgang = _modul("vorgang")
einrichtung = _modul("einrichtung")


class Fail(Exception):
    """An error for the user: JSON `{"ok": false, "error": …}`, exit code 1."""


# --- numbers ---------------------------------------------------------------------------------------------

def zahl(wert, was: str) -> Decimal:
    """A number from the input: JSON number, or text like `1320`, `1.320,00` or `0,40`."""
    if isinstance(wert, bool) or wert is None:
        raise Fail(f"{was}: a number is missing")
    if isinstance(wert, (int, float)):
        d = Decimal(str(wert))
    elif isinstance(wert, str):
        t = wert.strip().replace("€", "").replace(" ", "")
        if "," in t and "." in t:  # the later sign separates the cents: 1.320,00 or 1,320.00
            t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
        elif "," in t:
            t = t.replace(",", ".")
        elif re.fullmatch(r"\d{1,3}(\.\d{3})+", t):  # 1.650 is thousands, not 1,65
            t = t.replace(".", "")
        try:
            d = Decimal(t)
        except InvalidOperation:
            raise Fail(f"{was}: '{wert}' is not a number") from None
    else:
        raise Fail(f"{was}: '{wert}' is not a number")
    if not d.is_finite():
        raise Fail(f"{was}: '{wert}' is not a number")
    return d


def euro(betrag: Decimal) -> str:
    """German money format: 1.650,00 €."""
    q = betrag.quantize(CENT, rounding=ROUND_HALF_UP)
    ganz, _, cent = f"{abs(q):.2f}".partition(".")
    ganz = f"{int(ganz):,}".replace(",", ".")
    return f"{'-' if q < 0 else ''}{ganz},{cent} €"


def menge_text(menge: Decimal) -> str:
    if menge == menge.to_integral_value():
        return f"{int(menge):,}".replace(",", ".")
    return f"{menge.normalize():f}".replace(".", ",")


def prozent(satz: str) -> Decimal:
    return Decimal(satz.replace(",", "."))


# --- input -----------------------------------------------------------------------------------------------

def text(wert, was: str, mehrzeilig: bool = False) -> str:
    if not isinstance(wert, str) or not wert.strip():
        raise Fail(f"{EINGABE}: {was} is missing")
    if mehrzeilig:
        return " ".join(wert.split())
    return vorgang.einzeilig(wert, f"{EINGABE}: {was}")


class Posten:
    """One item; a plain class, as the skills load this file without registering it as a module."""

    def __init__(self, text: str, menge: Decimal, einheit: str, preis: Decimal, herleitung: str):
        self.text, self.menge, self.einheit, self.preis, self.herleitung = text, menge, einheit, preis, herleitung

    @property
    def betrag(self) -> Decimal:
        return (self.menge * self.preis).quantize(CENT, rounding=ROUND_HALF_UP)


def eingabe_lesen(path: Path) -> dict:
    datei = path / EINGABE
    if not datei.is_file():
        raise Fail(f"{EINGABE} missing in the case folder: write the items there first")
    try:
        daten = json.loads(datei.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise Fail(f"{EINGABE} is not valid JSON: {e}") from None
    if not isinstance(daten, dict):
        raise Fail(f"{EINGABE} must be one JSON object")
    kunde = daten.get("kunde")
    if not isinstance(kunde, dict):
        raise Fail(f"{EINGABE}: kunde is missing (kontakt, strasse, plz_ort)")
    k = {f: text(kunde.get(f), f"kunde.{f}") for f in KUNDE_FELDER}
    if kunde.get("name") is not None:
        k["name"] = text(kunde.get("name"), "kunde.name")
    roh = daten.get("posten")
    if not isinstance(roh, list) or not roh:
        raise Fail(f"{EINGABE}: posten is missing, at least one item")
    posten = []
    for i, p in enumerate(roh, 1):
        if not isinstance(p, dict):
            raise Fail(f"{EINGABE}: item {i} must be an object")
        menge = zahl(p.get("menge"), f"{EINGABE}: item {i} menge")
        preis = zahl(p.get("preis"), f"{EINGABE}: item {i} preis")
        if menge <= 0:
            raise Fail(f"{EINGABE}: item {i} menge must be more than 0")
        if preis < 0:
            raise Fail(f"{EINGABE}: item {i} preis is negative; a discount is not part of the conditions")
        posten.append(Posten(text(p.get("text"), f"item {i} text"), menge, text(p.get("einheit"), f"item {i} einheit"),
                             preis, text(p.get("herleitung"), f"item {i} herleitung", mehrzeilig=True)))
    return {"kunde": k, "einleitung": text(daten.get("einleitung"), "einleitung", mehrzeilig=True), "posten": posten}


# --- files -----------------------------------------------------------------------------------------------

def stamm_waehlen(path: Path, tag: dt.date) -> str:
    """`angebot-<date>`, or `-2` and so on, so that no earlier docx, pdf or json is overwritten."""
    basis, n = f"angebot-{tag.isoformat()}", 1
    stamm = basis
    while any((path / f"{stamm}{endung}").exists() for endung in (".docx", ".pdf", ".json")):
        n += 1
        stamm = f"{basis}-{n}"
    return stamm


def fruehere_angebote(path: Path) -> list[dict]:
    out = []
    for datei in sorted(path.glob("angebot-*.json")):
        if datei.name == EINGABE:
            continue
        try:
            daten = json.loads(datei.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(daten, dict) and isinstance(daten.get("nummer"), str):
            out.append(daten)
    return out


def nummer(root: Path, path: Path, tag: dt.date, versendet: bool) -> str:
    """The earlier number of an unsent draft, else `<year>-<NN>`: one more than the highest of that year in any
    case. After a sent quote a new one gets a new number, so two different quotes never share one."""
    eigene = fruehere_angebote(path)
    if eigene and not versendet:
        return eigene[-1]["nummer"]
    hoechste = 0
    for anderer in sorted((root / vorgang.ORDNER).iterdir()):
        if anderer.is_dir():
            for daten in fruehere_angebote(anderer):
                m = re.fullmatch(rf"{tag.year}-(\d+)", daten["nummer"])
                if m:
                    hoechste = max(hoechste, int(m.group(1)))
    return f"{tag.year}-{hoechste + 1:02d}"


# --- LibreOffice -----------------------------------------------------------------------------------------

def orte(system: str, home: Path, env: dict) -> list[Path]:
    """The usual places of LibreOffice per system, also those without admin rights (research 83b.3)."""
    if system == "Windows":
        out = [Path(env[v]) / "LibreOffice/program/soffice.exe"
               for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA") if env.get(v)]
        for basis in (home, home / "Desktop", home / "Downloads", home / "PortableApps"):
            out.append(basis / "LibreOfficePortable/App/libreoffice/program/soffice.exe")
        return out
    if system == "Darwin":
        return [home / "Applications/LibreOffice.app/Contents/MacOS/soffice",
                Path("/Applications/LibreOffice.app/Contents/MacOS/soffice")]
    out = [Path("/usr/bin/soffice"), Path("/usr/local/bin/soffice"), Path("/snap/bin/libreoffice")]
    out += sorted(Path("/opt").glob("libreoffice*/program/soffice"))
    for basis in (home / "Applications", home / "Downloads", home / ".local/bin", home):
        out += sorted(basis.glob("LibreOffice*.AppImage")) if basis.is_dir() else []
    return out


def ausfuehrbar(p: Path) -> bool:
    return p.is_file() and (os.access(p, os.X_OK) or p.suffix.lower() in (".exe", ".com"))


def konsole(p: Path) -> Path:
    """On Windows `soffice.com` next to `soffice.exe` is the console launcher, which waits for the result."""
    com = p.with_suffix(".com")
    return com if p.suffix.lower() == ".exe" and com.is_file() else p


def soffice_finden(eingestellt: str, env: dict | None = None, system: str | None = None,
                   home: Path | None = None) -> tuple[Path | None, list[str]]:
    """LibreOffice to call, and hints (a configured path that is not there)."""
    env = os.environ if env is None else env
    system = system or platform.system()
    home = home or Path.home()
    hinweise = []
    for quelle, wert in (("libreoffice in the settings", eingestellt), (UMGEBUNG, env.get(UMGEBUNG, ""))):
        if wert:
            p = Path(wert).expanduser()
            if ausfuehrbar(p):
                return konsole(p), hinweise
            hinweise.append(f"{quelle} names '{wert}', which is no program here")
    for name in ("soffice", "libreoffice"):
        gefunden = shutil.which(name, path=env.get("PATH"))
        if gefunden:
            return konsole(Path(gefunden)), hinweise
    for p in orte(system, home, env):
        if ausfuehrbar(p):
            return konsole(p), hinweise
    return None, hinweise


def installieren(system: str | None = None) -> str:
    """How to get LibreOffice without admin rights on this system, for the user."""
    system = system or platform.system()
    wege = {
        "Windows": "Windows: get LibreOffice Portable (https://www.libreoffice.org/download/portable-versions/), "
                   "install it into your user folder, e.g. Documents\\LibreOfficePortable; no admin rights needed.",
        "Darwin": "macOS: download the LibreOffice disk image (https://www.libreoffice.org/download/download-libreoffice/), "
                  "open it and drag LibreOffice into the folder Applications in your home folder (~/Applications).",
    }
    weg = wege.get(system, "Linux: download the LibreOffice AppImage (https://www.libreoffice.org/download/appimage/), "
                           "make it executable and put it into ~/Applications; or install the package of your "
                           "distribution (needs admin rights).")
    return (f"LibreOffice was not found, so there is no PDF yet; the Word file is ready. {weg} "
            "Then run this step again. A LibreOffice in another place: write its path as "
            "'libreoffice: <path>' into the head of backoffice/einstellungen/einstellungen.md.")


def ohne_fremdbezug(quelle: Path, ziel: Path) -> None:
    """Copy of the Word file without external references other than hyperlinks: LibreOffice loads nothing."""
    with zipfile.ZipFile(quelle) as rein, zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED) as raus:
        for info in rein.infolist():
            daten = rein.read(info.filename)
            if info.filename.endswith(".rels"):
                daten = re.sub(rb"<Relationship\b(?=[^>]*TargetMode=\"External\")(?![^>]*/hyperlink\")[^>]*/>",
                               b"", daten)
            raus.writestr(info, daten)


def pdf_machen(soffice: Path, docx: Path, ziel: Path) -> str | None:
    """Convert `docx` to `ziel`; None on success, else the reason."""
    tmp = Path(tempfile.mkdtemp(prefix="backoffice-pdf-"))
    try:
        rein = tmp / "ein" / docx.name
        rein.parent.mkdir()
        ohne_fremdbezug(docx, rein)
        env = dict(os.environ, SAL_USE_VCLPLUGIN="svp")
        if soffice.suffix.lower() == ".appimage":
            env["APPIMAGE_EXTRACT_AND_RUN"] = "1"  # also without FUSE
        befehl = [str(soffice), "--headless", "--norestore", "--nologo",
                  f"-env:UserInstallation={(tmp / 'profil').as_uri()}",
                  "--convert-to", "pdf", "--outdir", str(tmp / "aus"), str(rein)]
        try:
            lauf = subprocess.run(befehl, capture_output=True, text=True, errors="replace",
                                  timeout=ZEIT, env=env)
        except subprocess.TimeoutExpired:
            return f"LibreOffice gave no PDF within {ZEIT} seconds"
        except OSError as e:
            return f"LibreOffice could not start: {e}"
        fertig = tmp / "aus" / f"{docx.stem}.pdf"
        if not fertig.is_file():
            letzte = (lauf.stderr or lauf.stdout or "").strip().splitlines()[-1:] or ["no message"]
            return f"LibreOffice gave no PDF (exit {lauf.returncode}: {letzte[0][:200]})"
        shutil.move(str(fertig), ziel)
        return None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --- checks of the result --------------------------------------------------------------------------------

def _norm(name: str) -> str:
    """`ABCDEF+Calibri-Light` -> `calibrilight`, `Arial,Bold` -> `arial`: subset prefix and style list off."""
    name = name.split("+", 1)[-1].split(",", 1)[0]
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _rfonts(element) -> set[str]:
    w = einrichtung.WORDML
    return {wert for r in element.iter(f"{w}rFonts") for wert in (r.get(f"{w}ascii"), r.get(f"{w}hAnsi")) if wert}


def schriften_docx(docx: Path) -> set[str]:
    """Fonts the document uses: in its text, its defaults and the styles it uses (with their bases)."""
    from xml.etree import ElementTree

    w = einrichtung.WORDML
    namen, benutzt = set(), set()
    with zipfile.ZipFile(docx) as z:
        for teil in z.namelist():
            if re.fullmatch(r"word/(document|header\d*|footer\d*)\.xml", teil):
                baum = ElementTree.fromstring(z.read(teil))
                namen |= _rfonts(baum)
                benutzt |= {e.get(f"{w}val") for tag in ("pStyle", "rStyle", "tblStyle") for e in baum.iter(f"{w}{tag}")}
        stile = ElementTree.fromstring(z.read("word/styles.xml")) if "word/styles.xml" in z.namelist() else None
    if stile is None:
        return namen
    for vorgabe in stile.iter(f"{w}docDefaults"):
        namen |= _rfonts(vorgabe)
    nach_id = {s.get(f"{w}styleId"): s for s in stile.iter(f"{w}style")}
    benutzt |= {i for i, s in nach_id.items() if s.get(f"{w}default") in ("1", "true")}
    offen = list(benutzt)
    while offen:
        stil = nach_id.get(offen.pop())
        if stil is None:
            continue
        namen |= _rfonts(stil)
        for basis in stil.iter(f"{w}basedOn"):
            offen.append(basis.get(f"{w}val"))
    return namen


def schriften_pdf(pdf: Path) -> set[str]:
    from pypdf import PdfReader

    namen = set()
    for seite in PdfReader(str(pdf)).pages:
        fonts = (seite.get("/Resources") or {}).get("/Font") or {}
        for ref in fonts.values():
            font = ref.get_object()
            namen.add(_norm(str(font.get("/BaseFont", ""))))
            for teil in font.get("/DescendantFonts") or []:
                namen.add(_norm(str(teil.get_object().get("/BaseFont", ""))))
    return namen


def schrift_hinweise(docx: Path, pdf: Path) -> list[str]:
    """A template font that is neither in the PDF nor replaced by its metric twin: line breaks may shift."""
    im_pdf = schriften_pdf(pdf)

    def da(n: str) -> bool:  # PDF names carry more: ArialMT, Carlito-Bold, TimesNewRomanPSMT
        return any(p.startswith(n) for p in im_pdf)

    out = []
    for name in sorted(schriften_docx(docx)):
        n = _norm(name)
        zwilling = next((z for k, z in ZWILLINGE.items() if n.startswith(k)), None)
        if n and not da(n) and not (zwilling and da(zwilling)):
            out.append(f"font '{name}' of the template is not installed here and was replaced in the PDF; "
                       "install it, or line breaks may differ from Word")
    return out


def rest_hinweise(docx: Path) -> list[str]:
    reste = [a.strip()[:80] for a in einrichtung.docx_absaetze(docx) if einrichtung.UEBRIG.search(a)]
    return [f"placeholder left unfilled in '{r}' (cut by Word into pieces?)" for r in reste]


# --- the command -----------------------------------------------------------------------------------------

def einstellungen(root: Path) -> dict:
    datei = root / einrichtung.ORDNER / einrichtung.DATEI
    if not datei.is_file():
        raise Fail(f"{einrichtung.ORDNER / einrichtung.DATEI} missing: the backoffice is not set up")
    werte, fehler = einrichtung.einstellungen(datei)
    if fehler:
        raise Fail("settings broken: " + "; ".join(fehler))
    return werte


def fuellen_und_pdf(root: Path, art: str, kontext: dict, docx: Path, pdf: Path, werte: dict) -> dict:
    """Fill the template `art` of the settings into `docx` and make `pdf`; also for vertrag.py. Returns `hinweise`
    and how the PDF went (`libreoffice`, `libreoffice_fehlt`, `pdf_fehler`); without LibreOffice only the Word file."""
    from docxtpl import DocxTemplate
    from jinja2.sandbox import SandboxedEnvironment

    doc = DocxTemplate(str(root / einrichtung.ORDNER / einrichtung.VORLAGEN[art]))
    try:
        doc.render(kontext, jinja_env=SandboxedEnvironment(autoescape=True), autoescape=True)
    except Exception as e:  # a broken tag in the owner's template
        raise Fail(f"{einrichtung.VORLAGEN[art]}: {e}") from None
    doc.save(str(docx))
    hinweise = rest_hinweise(docx)

    soffice, gesucht = soffice_finden(werte.get("libreoffice", ""))
    hinweise += gesucht
    fehlt, pdf_fehler = None, None
    if soffice is None:
        fehlt = installieren()
    else:
        pdf_fehler = pdf_machen(soffice, docx, pdf)
        if pdf_fehler is None:
            try:
                hinweise += schrift_hinweise(docx, pdf)
            except Exception as e:  # noqa: BLE001 - a check of the result, never a reason to lose it
                hinweise.append(f"fonts of the PDF not checked: {type(e).__name__}")
    return {"hinweise": hinweise, "libreoffice": str(soffice) if soffice else None, "libreoffice_fehlt": fehlt,
            "pdf_fehler": pdf_fehler}


def erstellen(root: Path, a: argparse.Namespace) -> dict:
    werte = einstellungen(root)
    path = vorgang.ordner(root, a.vorgang)
    kopf, _ = vorgang.lesen(path)
    if kopf["status"] not in STATUS:
        raise Fail(f"case '{path.name}' is in status '{kopf['status']}'; a quote only in {', '.join(STATUS)}. "
                   "After a sent quote, a new one needs the user's yes and "
                   f"'vorgang.py status {path.name} angebot-entwurf' first")
    vorlage = root / einrichtung.ORDNER / einrichtung.VORLAGEN["angebot"]
    if not vorlage.is_file():
        raise Fail(f"{einrichtung.VORLAGEN['angebot']} missing")
    ein = eingabe_lesen(path)
    tag = vorgang.datum(a.datum)
    satz = prozent(werte["ust_satz"])
    netto = sum((p.betrag for p in ein["posten"]), Decimal(0))
    ust = (netto * satz / 100).quantize(CENT, rounding=ROUND_HALF_UP)
    satz_text = f"{menge_text(satz)} %"
    summe = {"netto": euro(netto), "ust_satz": satz_text, "ust": euro(ust), "brutto": euro(netto + ust)}
    nr = nummer(root, path, tag, bool(kopf["versendet"]))
    kunde = {"name": ein["kunde"].get("name", kopf["kunde"]), **{k: ein["kunde"][k] for k in KUNDE_FELDER}}
    posten = [{"text": p.text, "menge": menge_text(p.menge), "einheit": p.einheit, "preis": euro(p.preis),
               "betrag": euro(p.betrag)} for p in ein["posten"]]
    kontext = {
        "firma": werte["firma"], "kunde": kunde, "leistungsart": kopf["leistungsart"], "einleitung": ein["einleitung"],
        "posten": posten, "summe": summe,
        "angebot": {"nummer": nr, "datum": f"{tag:%d.%m.%Y}",
                    "gueltig_bis": f"{tag + dt.timedelta(days=werte['angebot_gueltig_tage']):%d.%m.%Y}",
                    "zahlungsziel": f"{werte['zahlungsziel_tage']} Tage"},
    }
    rechenweg = [f"{p.text}: {menge_text(p.menge)} {p.einheit} × {euro(p.preis)} = {euro(p.betrag)} ({p.herleitung})"
                 for p in ein["posten"]]
    rechenweg += [f"Summe netto: {summe['netto']}", f"Umsatzsteuer {satz_text}: {summe['ust']}",
                  f"Gesamt: {summe['brutto']}"]

    stamm = stamm_waehlen(path, tag)
    docx, pdf = path / f"{stamm}.docx", path / f"{stamm}.pdf"
    ergebnis = fuellen_und_pdf(root, "angebot", kontext, docx, pdf, werte)
    (path / f"{stamm}.json").write_text(json.dumps({
        "nummer": nr, "datum": tag.isoformat(), "kunde": kunde, "einleitung": ein["einleitung"],
        "posten": [{**q, "herleitung": p.herleitung} for q, p in zip(posten, ein["posten"])],
        "summe": summe, "rechenweg": rechenweg}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if kopf["status"] != "angebot-entwurf":
        vorgang.status(root, argparse.Namespace(vorgang=path.name, neu="angebot-entwurf", datum=None, frist_tage=None))

    def rel(p: Path) -> str:
        return str(p.relative_to(root))

    return {"vorgang": path.name, "nummer": nr, "docx": rel(docx), "pdf": rel(pdf) if pdf.is_file() else None,
            "rechenweg": rechenweg, "summe": summe, "an": kopf["kontakt"], "cc": werte["cc"]["angebot"],
            "thread": kopf["thread"], "status": "angebot-entwurf", **ergebnis}


class Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message):
        raise Fail(f"usage: {message}")


def main(argv: list[str] | None = None) -> int:
    parser = Parser(prog="angebot.py")
    parser.add_argument("--root", default=".", help="working folder (default: current folder)")
    sub = parser.add_subparsers(dest="cmd", required=True, parser_class=Parser)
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
