#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["jinja2>=3.1"]
# ///
"""Mail texts of the backoffice: fill a Markdown template from the settings for one case.

Output is always JSON. Run from the user's working folder:
`uv run '<path>/mailtext.py' <command> …`. Nothing is sent: the text lands as a file in the case
folder and goes from there to the skill `mail`, which shows it and sends it only after the user's yes.

A mail template (`backoffice/einstellungen/vorlagen/<name>.md`) starts with a subject line,
`Betreff: …` or `Subject: …`, then an empty line and the text. Placeholders are Jinja as in the Word
templates; einrichtung.py checks them. Values from a mail (salutation, details) are data and are
never read as a template. Commands:

- `nachfrage <case> --anrede <salutation> --fehlend <detail> [--fehlend …]`: the request for missing
  details (`vorlagen/nachfrage.md`) for a case in status `anfrage` or `klaerung`. Placeholders:
  `anrede`, `fehlend` (list), `leistungsart`, `kunde.name`, `kunde.kontakt`, `firma.*`.
  Writes `nachfrage-<date>.md` into the case folder (subject line, empty line, text; a second one
  the same day becomes `nachfrage-<date>-2.md`, an earlier one stays) and prints `datei`, `an` (the case's contact), `cc` (rule `cc_nachfrage`), `betreff`,
  `text`, `thread`. `--datum` sets the date (ISO), default today.

Head data and settings come from vorgang.py and einrichtung.py next to this script.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
BETREFF = re.compile(r"(Betreff|Subject):[ \t]*(.*)")
NACHFRAGE_STATUS = ("anfrage", "klaerung")


def _modul(name: str):
    spec = importlib.util.spec_from_file_location(f"backoffice_{name}", HIER / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vorgang = _modul("vorgang")
einrichtung = _modul("einrichtung")


class Fail(Exception):
    """An error for the user: JSON `{"ok": false, "error": …}`, exit code 1."""


def einstellungen(root: Path) -> dict:
    datei = root / einrichtung.ORDNER / einrichtung.DATEI
    if not datei.is_file():
        raise Fail(f"{einrichtung.ORDNER / einrichtung.DATEI} missing: the backoffice is not set up")
    werte, fehler = einrichtung.einstellungen(datei)
    if fehler:
        raise Fail("settings broken: " + "; ".join(fehler))
    return werte


def fuellen(root: Path, name: str, werte: dict) -> tuple[str, str, str]:
    """Subject word (`Betreff` or `Subject`), subject and text of template `name`, filled with `werte`."""
    from jinja2.sandbox import SandboxedEnvironment

    rel = einrichtung.VORLAGEN[name]
    datei = root / einrichtung.ORDNER / rel
    if not datei.is_file():
        raise Fail(f"{rel} missing")
    quelle = datei.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    kopf, _, rumpf = quelle.partition("\n")
    m = BETREFF.fullmatch(kopf.strip())
    if not m:
        raise Fail(f"{rel}: the first line must be the subject ('Betreff: …' or 'Subject: …')")
    env = SandboxedEnvironment(autoescape=False, keep_trailing_newline=True)
    try:
        betreff = env.from_string(m.group(2)).render(werte).strip()
        text = env.from_string(rumpf.lstrip("\n")).render(werte).strip()
    except Exception as e:  # a broken tag in the owner's template
        raise Fail(f"{rel}: {e}") from None
    return m.group(1), betreff, text


def neue_datei(path: Path, stamm: str) -> Path:
    """`<stamm>.md` in the case folder, or `<stamm>-2.md` and so on: an earlier text, perhaps sent, stays."""
    datei, n = path / f"{stamm}.md", 1
    while datei.exists():
        n += 1
        datei = path / f"{stamm}-{n}.md"
    return datei


def nachfrage(root: Path, a: argparse.Namespace) -> dict:
    fehlend = [d for d in (vorgang.einzeilig(f, "--fehlend") for f in a.fehlend or []) if d]
    if not fehlend:
        raise Fail("no missing detail given (--fehlend): a complete request needs no follow-up request")
    anrede = vorgang.einzeilig(a.anrede or "", "--anrede").rstrip(",").rstrip()  # the template adds the comma
    if not anrede:
        raise Fail("salutation missing (--anrede)")
    werte = einstellungen(root)
    path = vorgang.ordner(root, a.vorgang)
    kopf, _ = vorgang.lesen(path)
    if kopf["status"] not in NACHFRAGE_STATUS:
        raise Fail(f"case '{path.name}' is in status '{kopf['status']}'; a follow-up request only in "
                   f"{' or '.join(NACHFRAGE_STATUS)}")
    wort, betreff, text = fuellen(root, "nachfrage", {
        "anrede": anrede, "fehlend": fehlend, "leistungsart": kopf["leistungsart"],
        "kunde": {"name": kopf["kunde"], "kontakt": kopf["kontakt"]}, "firma": werte["firma"]})
    datei = neue_datei(path, f"nachfrage-{vorgang.datum(a.datum).isoformat()}")
    datei.write_text(f"{wort}: {betreff}\n\n{text}\n", encoding="utf-8")
    return {"vorgang": path.name, "datei": str(datei.relative_to(root)), "vorlage": einrichtung.VORLAGEN["nachfrage"],
            "an": kopf["kontakt"],
            "cc": werte["cc"]["nachfrage"], "betreff": betreff, "text": text, "thread": kopf["thread"]}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Fail(f"usage: {message}")


def main(argv: list[str] | None = None) -> int:
    parser = Parser(prog="mailtext.py")
    parser.add_argument("--root", default=".", help="working folder (default: current folder)")
    sub = parser.add_subparsers(dest="cmd", required=True, parser_class=Parser)
    p = sub.add_parser("nachfrage")
    p.add_argument("vorgang")
    p.add_argument("--anrede")
    p.add_argument("--fehlend", action="append")
    p.add_argument("--datum")
    try:
        a = parser.parse_args(argv)
        out = {"ok": True, **nachfrage(Path(a.root), a)}
        code = 0
    except (Fail, vorgang.Fail, einrichtung.Fail) as e:
        out, code = {"ok": False, "error": str(e)}, 1
    except Exception as e:  # noqa: BLE001 - every answer is JSON, also an unexpected one
        out, code = {"ok": False, "error": f"{type(e).__name__}: {e}"}, 1
    print(json.dumps(out, ensure_ascii=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
