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
never read as a template. They come from an input file in the case folder that the model writes with its Write
tool, never from the command line, where a quote or `$(…)` in them would break out (mentor-skills-83b.17):
`nachfrage-eingabe.json` `{"anrede": "<salutation>", "fehlend": ["<detail>", …]}` and `follow-up-eingabe.json`
`{"anrede": "<salutation>"}`. Commands:

- `nachfrage <case>`: the request for missing
  details (`vorlagen/nachfrage.md`) for a case in status `anfrage` or `klaerung`. Placeholders:
  `anrede`, `fehlend` (list), `leistungsart`, `kunde.name`, `kunde.kontakt`, `firma.*`.
  Writes `nachfrage-<date>.md` into the case folder (subject line, empty line, text; a second one
  the same day becomes `nachfrage-<date>-2.md`, an earlier one stays) and prints `datei`, `an` (the case's contact), `cc` (rule `cc_nachfrage`), `betreff`,
  `text`, `thread`. `--datum` sets the date (ISO), default today.
- `follow-up <case>`: the follow-up on a sent quote (`vorlagen/follow-up.md`) for a
  case in status `angebot-versendet` with fewer than two follow-ups. Placeholders: `anrede`,
  `follow_up_nr` (1 or 2), `angebot.nummer`, `angebot.datum` (DD.MM.YYYY, the quote that was sent: the
  newest `angebot-<date>.json` of the case not after `versendet`), `leistungsart`, `kunde.*`, `firma.*`.
  Writes `follow-up-<date>.md` like `nachfrage` and prints the same keys plus `follow_up_nr`, `nummer`
  and `follow_up_faellig`. Counting the follow-up is vorgang.py's, after the mail went out.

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
ANGEBOT = re.compile(r"angebot-(\d{4}-\d{2}-\d{2})(?:-(\d+))?\.json")
EINGABE = {"nachfrage": "nachfrage-eingabe.json", "follow-up": "follow-up-eingabe.json"}
FELDER = {"nachfrage": ("anrede", "fehlend"), "follow-up": ("anrede",)}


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


def eingabe_lesen(path: Path, art: str) -> dict:
    """The values of the mail from the case's input file: salutation and, for `nachfrage`, the missing details."""
    name = EINGABE[art]
    datei = path / name
    if not datei.is_file():
        raise Fail(f"{path.name}/{name} missing: write the salutation there first (Write tool)")
    try:
        daten = json.loads(datei.read_text(encoding="utf-8-sig"))
    except ValueError as e:
        raise Fail(f"{name}: not JSON ({e})") from None
    if not isinstance(daten, dict):
        raise Fail(f"{name}: not a JSON object")
    fremd = sorted(set(daten) - set(FELDER[art]))
    if fremd:
        raise Fail(f"{name}: unknown fields {', '.join(fremd)}")
    anrede = daten.get("anrede")
    if anrede is not None and not isinstance(anrede, str):
        raise Fail(f"{name}: anrede must be text")
    anrede = vorgang.einzeilig(anrede or "", f"{name}: anrede").rstrip(",").rstrip()  # the template adds the comma
    if not anrede:
        raise Fail(f"{name}: salutation missing (anrede)")
    out = {"anrede": anrede}
    if art == "nachfrage":
        roh = daten.get("fehlend") or []
        if not isinstance(roh, list) or not all(isinstance(f, str) for f in roh):
            raise Fail(f"{name}: fehlend must be a list of texts")
        out["fehlend"] = [d for d in (vorgang.einzeilig(f, f"{name}: fehlend") for f in roh) if d]
    return out


def ablegen(path: Path, stamm: str, wort: str, betreff: str, text: str) -> Path:
    """The filled text as a new file in the case folder: subject line, empty line, text."""
    datei = neue_datei(path, stamm)
    datei.write_text(f"{wort}: {betreff}\n\n{text}\n", encoding="utf-8")
    return datei


def nachfrage(root: Path, a: argparse.Namespace) -> dict:
    werte = einstellungen(root)
    path = vorgang.ordner(root, a.vorgang)
    ein = eingabe_lesen(path, "nachfrage")
    anrede, fehlend = ein["anrede"], ein["fehlend"]
    if not fehlend:
        raise Fail("no missing detail given (fehlend): a complete request needs no follow-up request")
    kopf, _ = vorgang.lesen(path)
    if kopf["status"] not in NACHFRAGE_STATUS:
        raise Fail(f"case '{path.name}' is in status '{kopf['status']}'; a follow-up request only in "
                   f"{' or '.join(NACHFRAGE_STATUS)}")
    wort, betreff, text = fuellen(root, "nachfrage", {
        "anrede": anrede, "fehlend": fehlend, "leistungsart": kopf["leistungsart"],
        "kunde": {"name": kopf["kunde"], "kontakt": kopf["kontakt"]}, "firma": werte["firma"]})
    datei = ablegen(path, f"nachfrage-{vorgang.datum(a.datum).isoformat()}", wort, betreff, text)
    return {"vorgang": path.name, "datei": str(datei.relative_to(root)), "vorlage": einrichtung.VORLAGEN["nachfrage"],
            "an": kopf["kontakt"],
            "cc": werte["cc"]["nachfrage"], "betreff": betreff, "text": text, "thread": kopf["thread"]}


def versendetes_angebot(path: Path, versendet: str) -> dict:
    """Number and date of the quote that went out: the newest version created on or before `versendet`."""
    fassungen = []
    for datei in path.glob("angebot-*.json"):
        m = ANGEBOT.fullmatch(datei.name)
        if not m or m.group(1) > versendet:
            continue
        try:
            daten = json.loads(datei.read_text(encoding="utf-8"))
            tag = vorgang.datum(daten["datum"])
        except (OSError, ValueError, KeyError, TypeError, vorgang.Fail):
            continue
        if isinstance(daten.get("nummer"), str):
            fassungen.append(((m.group(1), int(m.group(2) or 1)), {"nummer": daten["nummer"], "datum": f"{tag:%d.%m.%Y}"}))
    if not fassungen:
        raise Fail(f"case '{path.name}': no quote file (angebot-<date>.json) from before {versendet}")
    return max(fassungen, key=lambda f: f[0])[1]


def follow_up(root: Path, a: argparse.Namespace) -> dict:
    werte = einstellungen(root)
    path = vorgang.ordner(root, a.vorgang)
    anrede = eingabe_lesen(path, "follow-up")["anrede"]
    kopf, _ = vorgang.lesen(path)
    if kopf["status"] != "angebot-versendet":
        raise Fail(f"case '{path.name}' is in status '{kopf['status']}'; a follow-up only in angebot-versendet")
    nr = len(vorgang.follow_ups(kopf)) + 1
    if nr > vorgang.MAX_FOLLOW_UPS:
        raise Fail(f"case '{path.name}' had {vorgang.MAX_FOLLOW_UPS} follow-ups already; suggest closing it instead")
    angebot = versendetes_angebot(path, kopf["versendet"])
    wort, betreff, text = fuellen(root, "follow-up", {
        "anrede": anrede, "follow_up_nr": nr, "angebot": angebot, "leistungsart": kopf["leistungsart"],
        "kunde": {"name": kopf["kunde"], "kontakt": kopf["kontakt"]}, "firma": werte["firma"]})
    datei = ablegen(path, f"follow-up-{vorgang.datum(a.datum).isoformat()}", wort, betreff, text)
    return {"vorgang": path.name, "datei": str(datei.relative_to(root)), "vorlage": einrichtung.VORLAGEN["follow-up"],
            "an": kopf["kontakt"], "cc": werte["cc"]["follow-up"], "betreff": betreff, "text": text,
            "thread": kopf["thread"], "follow_up_nr": nr, "nummer": angebot["nummer"],
            "follow_up_faellig": kopf["follow_up_faellig"]}


class Parser(argparse.ArgumentParser):
    """Usage errors as JSON; options only spelled out (`--dat` is no `--datum`)."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message):
        raise Fail(f"usage: {message}")


def main(argv: list[str] | None = None) -> int:
    parser = Parser(prog="mailtext.py")
    parser.add_argument("--root", default=".", help="working folder (default: current folder)")
    sub = parser.add_subparsers(dest="cmd", required=True, parser_class=Parser)
    for name in ("nachfrage", "follow-up"):
        p = sub.add_parser(name)
        p.add_argument("vorgang")
        p.add_argument("--datum")
    try:
        a = parser.parse_args(argv)
        out = {"ok": True, **{"nachfrage": nachfrage, "follow-up": follow_up}[a.cmd](Path(a.root), a)}
        code = 0
    except (Fail, vorgang.Fail, einrichtung.Fail) as e:
        out, code = {"ok": False, "error": str(e)}, 1
    except Exception as e:  # noqa: BLE001 - every answer is JSON, also an unexpected one
        out, code = {"ok": False, "error": f"{type(e).__name__}: {e}"}, 1
    print(json.dumps(out, ensure_ascii=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
