#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Settings of the backoffice: copy the example company, check the settings and their templates.

Output is always JSON. Run from the user's working folder:
`uv run '<path>/einrichtung.py' <command>` (`python3` works too; standard library only).

The settings live in `backoffice/einstellungen/`:

- `einstellungen.md`: a head between `---` lines (key: value, the keys in `KOPF`, optionally those in
  `OPTIONAL`) and a free body.
- `leistungsarten.md`: one `## <name>` section per service type, each with `### Pflichtangaben`
  (one `- ` line per required detail) and `### Konditionen` (free text the model prices from).
- `vorlagen/`: the templates in `VORLAGEN`, Word for documents, Markdown for mail texts. Placeholders
  are Jinja as docxtpl reads them: `{{ kunde.name }}`, `{%tr for p in posten %}` for table rows.

Commands:

- `beispiel`: copy the invented example company (`beispielfirma/` next to this script) into
  `backoffice/einstellungen/`, file by file; a file already there stays (`behalten`).
- `pruefen`: check everything and print the settings (the address only as `anschrift`: `gesetzt` or
  `fehlt`), service types and placeholders. Exit code 1 on any error; placeholders unknown to the
  example or missing against it are hints only (`hinweise`).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

ORDNER = Path("backoffice/einstellungen")
BEISPIEL = Path(__file__).resolve().parent / "beispielfirma"
DATEI = "einstellungen.md"
LEISTUNGSARTEN = "leistungsarten.md"

# Head keys in file order. All must be present; values may be empty only for the CC rules.
KOPF = ("firma", "inhaber", "strasse", "plz_ort", "mail", "ust_satz", "angebot_gueltig_tage",
        "zahlungsziel_tage", "follow_up_tage", "zeiterfassung", "cc_angebot", "cc_nachfrage",
        "cc_follow_up", "cc_vertrag")
# Optional head keys: may be missing. `libreoffice` is the path to LibreOffice for the PDF (angebot.py).
OPTIONAL = ("libreoffice",)
# The address: the scripts fill it into the templates, `pruefen` prints only whether it is set (o0v).
ANSCHRIFT = ("strasse", "plz_ort")
ZAHLEN = ("angebot_gueltig_tage", "zahlungsziel_tage", "follow_up_tage")
CC = {"angebot": "cc_angebot", "nachfrage": "cc_nachfrage", "follow-up": "cc_follow_up", "vertrag": "cc_vertrag"}
ZEITERFASSUNG = ("keiner", "harvest", "kimai")
MAIL = re.compile(r"[^@\s,]+@[^@\s,]+\.[^@\s,]+")

# Template name and file. The placeholders the skills fill are those of the example company's file of the
# same name: one source of truth. Others, and ones the template lacks, are hints, not errors.
VORLAGEN = {
    "angebot": "vorlagen/angebot.docx",
    "vertrag": "vorlagen/vertrag.docx",
    "nachfrage": "vorlagen/nachfrage.md",
    "follow-up": "vorlagen/follow-up.md",
}

WORDML = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
TEILE = re.compile(r"word/(document|header\d*|footer\d*)\.xml")
TAG = re.compile(r"\{\{(.*?)\}\}|\{%-?(.*?)-?%\}|\{#.*?#\}", re.S)
UEBRIG = re.compile(r"\{\{|\{%|\}\}|%\}")
NAME = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*")
# A docxtpl block tag may carry a level after the percent sign: tr, tc, p, r.
BLOCK = re.compile(r"\s*(?:(?:tr|tc|p|r)\s+)?(for|endfor|if|elif|else|endif|set)\b(.*)", re.S)
FOR = re.compile(r"\s*(\w+(?:\s*,\s*\w+)*)\s+in\s+(.+)", re.S)
WORTE = {"and", "or", "not", "in", "is", "if", "else", "true", "false", "none", "True", "False", "None", "loop"}


class Fail(Exception):
    """An error for the user: JSON `{"ok": false, "error": …}`, exit code 1."""


def docx_absaetze(path: Path) -> list[str]:
    """The text of every paragraph in body, headers and footers; a placeholder must lie in one."""
    try:
        with zipfile.ZipFile(path) as z:
            teile = sorted(n for n in z.namelist() if TEILE.fullmatch(n))
            if "word/document.xml" not in teile:
                raise Fail(f"{path.name}: not a Word file (word/document.xml missing)")
            out = []
            for teil in teile:
                root = ElementTree.fromstring(z.read(teil))
                for p in root.iter(f"{WORDML}p"):
                    out.append("".join(t.text or "" for t in p.iter(f"{WORDML}t")))
            return out
    except (zipfile.BadZipFile, ElementTree.ParseError) as e:
        raise Fail(f"{path.name}: not a Word file ({e})") from None


def namen_in(ausdruck: str) -> set[str]:
    """Variable names in a Jinja expression, dotted; without strings, indexes, filters and called methods."""
    a = re.sub(r"'[^']*'|\"[^\"]*\"", "", ausdruck)
    a = re.sub(r"\[[^\]]*\]", "", a)  # posten[0].preis -> posten.preis
    a = re.sub(r"\|\s*\w+", "|", a)  # a filter's name, its arguments stay
    out = set()
    for m in re.finditer(NAME.pattern + r"(\s*\()?", a):
        n = m.group(0).rstrip("( \t\n")
        if m.group(1):  # d.items() -> d; range(3) -> nothing
            n = n.rpartition(".")[0]
        if n and n.split(".")[0] not in WORTE:
            out.add(n)
    return out


def platzhalter(name: str, absaetze: list[str]) -> tuple[list[str], list[str]]:
    """Placeholders (dotted names, without loop variables) and errors of one template."""
    namen, fehler, offen, lokal = set(), [], [], set()
    for absatz in absaetze:
        if UEBRIG.search(TAG.sub("", absatz)):
            fehler.append(f"{name}: placeholder cut or not closed in '{absatz.strip()[:80]}'")
        for m in TAG.finditer(absatz):
            ausdruck, block = m.group(1), m.group(2)
            if block is not None:
                b = BLOCK.match(block)
                if not b:
                    fehler.append(f"{name}: unknown tag '{m.group(0)}'")
                    continue
                wort, rumpf = b.groups()
                if wort in ("for", "if"):
                    offen.append(wort)
                elif wort in ("endfor", "endif"):
                    if not offen or offen[-1] != wort[3:]:
                        fehler.append(f"{name}: '{wort}' without its '{wort[3:]}'")
                    else:
                        offen.pop()
                if wort == "for":
                    f = FOR.match(rumpf)
                    if not f:
                        fehler.append(f"{name}: for loop '{m.group(0)}' unreadable")
                        continue
                    lokal.update(v.strip() for v in f.group(1).split(","))
                    namen.update(namen_in(f.group(2)))
                    continue
                if wort == "set":
                    ziel, _, rumpf = rumpf.partition("=")
                    lokal.add(ziel.strip())
                ausdruck = rumpf
            if ausdruck is None:
                continue
            namen.update(namen_in(ausdruck))
    for wort in offen:
        fehler.append(f"{name}: '{wort}' without 'end{wort}'")
    return sorted(n for n in namen if n.split(".")[0] not in lokal), fehler


def text_lesen(path: Path) -> str:
    """A file as saved by any editor: without byte order mark, with plain line breaks."""
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def kopf_lesen(path: Path) -> tuple[dict[str, str], list[str]]:
    text = text_lesen(path)
    match = re.match(r"---\n(.*?)\n---\n?", text, re.S)
    if not match:
        return {}, [f"{DATEI}: head missing or broken"]
    kopf, fehler = {}, []
    for line in match.group(1).split("\n"):
        key, sep, value = line.partition(":")
        key = key.strip()
        if not sep:
            fehler.append(f"{DATEI}: head line '{line}' has no 'key: value'")
        elif key not in KOPF and key not in OPTIONAL:
            fehler.append(f"{DATEI}: unknown head key '{key}'")
        elif key in kopf:
            fehler.append(f"{DATEI}: head key '{key}' twice")
        else:
            kopf[key] = value.strip()
    return kopf, fehler


def einstellungen(path: Path) -> tuple[dict, list[str]]:
    kopf, fehler = kopf_lesen(path)
    if not kopf:
        return {}, fehler
    for key in KOPF:
        if key not in kopf:
            fehler.append(f"{DATEI}: head key '{key}' missing")
        elif not kopf[key] and not key.startswith("cc_"):
            fehler.append(f"{DATEI}: '{key}' is empty")
    zahlen = {}
    for key in ZAHLEN:
        value = kopf.get(key, "")
        if value and not (value.isdigit() and int(value) >= 1):
            fehler.append(f"{DATEI}: '{key}' must be a whole number of days, at least 1, not '{value}'")
        zahlen[key] = int(value) if value.isdigit() else None
    ust = kopf.get("ust_satz", "")
    if ust and not re.fullmatch(r"\d+(,\d+)?", ust):
        fehler.append(f"{DATEI}: 'ust_satz' must be a percentage like 19 or 7 or 0, not '{ust}'")
    if kopf.get("zeiterfassung") and kopf["zeiterfassung"] not in ZEITERFASSUNG:
        fehler.append(f"{DATEI}: 'zeiterfassung' must be one of {', '.join(ZEITERFASSUNG)}, "
                      f"not '{kopf['zeiterfassung']}'")
    if kopf.get("mail") and not MAIL.fullmatch(kopf["mail"]):
        fehler.append(f"{DATEI}: 'mail' is not a mail address: '{kopf['mail']}'")
    cc = {}
    for art, key in CC.items():
        adressen = [a.strip() for a in kopf.get(key, "").split(",") if a.strip()]
        for a in adressen:
            if not MAIL.fullmatch(a):
                fehler.append(f"{DATEI}: '{key}' holds '{a}', not a mail address")
        cc[art] = adressen
    return {
        "firma": {"name": kopf.get("firma", ""), "inhaber": kopf.get("inhaber", ""),
                  "strasse": kopf.get("strasse", ""), "plz_ort": kopf.get("plz_ort", ""),
                  "mail": kopf.get("mail", "")},
        "ust_satz": ust,
        **zahlen,
        "zeiterfassung": kopf.get("zeiterfassung", ""),
        "libreoffice": kopf.get("libreoffice", ""),
        "cc": cc,
    }, fehler


def leistungsarten(path: Path) -> tuple[list[dict], list[str]]:
    text = text_lesen(path)
    arten, fehler = [], []
    for m in re.finditer(r"(?ms)^## (.+?)\n(.*?)(?=^## |\Z)", text):
        name, rumpf = m.group(1).strip(), m.group(2)
        teile = {t.group(1).strip().lower(): t.group(2)
                 for t in re.finditer(r"(?ms)^### (.+?)\n(.*?)(?=^### |\Z)", rumpf)}
        pflicht = [z[2:].strip() for z in teile.get("pflichtangaben", "").splitlines()
                   if z.startswith("- ") and z[2:].strip()]
        konditionen = teile.get("konditionen", "").strip()
        if not pflicht:
            fehler.append(f"{LEISTUNGSARTEN}: '{name}' has no Pflichtangaben (one '- ' line each)")
        if not konditionen:
            fehler.append(f"{LEISTUNGSARTEN}: '{name}' has no Konditionen")
        if any(a["name"].lower() == name.lower() for a in arten):
            fehler.append(f"{LEISTUNGSARTEN}: '{name}' twice")
        arten.append({"name": name, "pflichtangaben": pflicht, "konditionen": konditionen})
    if not arten:
        fehler.append(f"{LEISTUNGSARTEN}: no service type ('## <name>' sections)")
    return arten, fehler


def vorlage_lesen(path: Path) -> tuple[list[str], list[str]]:
    absaetze = docx_absaetze(path) if path.suffix == ".docx" else text_lesen(path).split("\n\n")
    return platzhalter(path.name, absaetze)


def vorlagen(base: Path) -> tuple[dict, list[str], list[str]]:
    out, fehler, hinweise = {}, [], []
    for name, datei in VORLAGEN.items():
        path = base / datei
        if not path.is_file():
            fehler.append(f"{datei} missing")
            continue
        try:
            namen, probleme = vorlage_lesen(path)
            bekannt = set(vorlage_lesen(BEISPIEL / datei)[0])
        except Fail as e:
            fehler.append(f"{datei}: {e}")
            continue
        fehler += probleme
        unbekannt = sorted(set(namen) - bekannt)
        fehlend = sorted(bekannt - set(namen))
        if unbekannt:
            hinweise.append(f"{datei}: placeholders the skills do not fill: {', '.join(unbekannt)}")
        if fehlend:
            hinweise.append(f"{datei}: placeholders of the example this template lacks: {', '.join(fehlend)}")
        out[name] = {"datei": datei, "platzhalter": namen, "unbekannt": unbekannt, "fehlend": fehlend}
    return out, fehler, hinweise


def pruefen(root: Path, a: argparse.Namespace) -> dict:
    base = root / ORDNER
    if not (base / DATEI).is_file():
        return {"ok": False, "eingerichtet": False,
                "fehler": [f"{ORDNER / DATEI} missing: the backoffice is not set up"]}
    werte, fehler = einstellungen(base / DATEI)
    arten, probleme = leistungsarten(base / LEISTUNGSARTEN) if (base / LEISTUNGSARTEN).is_file() else \
        ([], [f"{LEISTUNGSARTEN} missing"])
    fehler += probleme
    stand, probleme, hinweise = vorlagen(base)
    fehler += probleme
    return {"ok": not fehler, "eingerichtet": True, "fehler": fehler, "hinweise": hinweise,
            "einstellungen": ohne_anschrift(werte), "leistungsarten": arten, "vorlagen": stand}


def ohne_anschrift(werte: dict) -> dict:
    """The settings as `pruefen` prints them: street and town only as `gesetzt` or `fehlt` (o0v).

    The scripts fill the templates themselves; the model never needs the address, and what a tool prints
    stays in the agent's log.
    """
    if not werte:
        return werte
    firma = {k: v for k, v in werte["firma"].items() if k not in ANSCHRIFT}
    firma["anschrift"] = "gesetzt" if all(werte["firma"][k] for k in ANSCHRIFT) else "fehlt"
    return {**werte, "firma": firma}


def beispiel(root: Path, a: argparse.Namespace) -> dict:
    """Copy every file of the example company that the settings lack; a file there is never overwritten."""
    if not (BEISPIEL / DATEI).is_file():
        raise Fail(f"example company not found next to the script ({BEISPIEL})")
    ziel = root / ORDNER
    kopiert, behalten = [], []
    for quelle in sorted(p for p in BEISPIEL.rglob("*") if p.is_file()):
        rel = quelle.relative_to(BEISPIEL)
        if (ziel / rel).exists():
            behalten.append(rel.as_posix())
            continue
        (ziel / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(quelle, ziel / rel)
        kopiert.append(rel.as_posix())
    return {"ok": True, "ordner": str(ORDNER), "dateien": kopiert, "behalten": behalten}


class Parser(argparse.ArgumentParser):
    """Usage errors as JSON, not argparse's text on stderr; options only spelled out."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message):
        raise Fail(f"usage: {message}")


def main(argv: list[str] | None = None) -> int:
    parser = Parser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".", help="working folder (default: current folder)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("beispiel")
    sub.add_parser("pruefen")
    try:
        a = parser.parse_args(argv)
        result = {"beispiel": beispiel, "pruefen": pruefen}[a.cmd](Path(a.root).resolve(), a)
    except Fail as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
        return 1
    except Exception as e:  # noqa: BLE001 - every answer is JSON, also an unexpected one
        print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    # Windows consoles often expect cp1252, where a name like 'Łódź' would crash the output (o0v).
    for strom in (sys.stdout, sys.stderr):
        strom.reconfigure(encoding="utf-8")
    sys.exit(main())
