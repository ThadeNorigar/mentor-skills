#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Case files (Vorgänge) of the backoffice: create, read, set status, compute follow-up dates.

Output is always JSON. Run from the user's working folder:
`uv run '<path>/vorgang.py' <command> …` (`python3` works too; standard library only).

A case is a folder `backoffice/vorgaenge/<date>-<customer>-<short>/` with `vorgang.md`: a head
between `---` lines (key: value, one per line) and a free body below. Only this script writes the
head; the model writes the body. Commands:

- `create --kunde --kontakt --leistungsart --kurz [--thread] [--datum]`: new case, status `anfrage`.
- `read <case>`: head and body.
- `list`: every case with its head.
- `status <case> <new> [--datum]`: change status; only the allowed transitions (`ERLAUBT`).
  `angebot-versendet` sets the send date and the first follow-up date.
- `follow-up <case> [--datum]`: record a follow-up sent (at most `MAX_FOLLOW_UPS`).
- `due [--datum]`: open quotes whose follow-up is due, and those to suggest closing.

`--frist-tage` (default 28) sets the follow-up period; dates are ISO (YYYY-MM-DD), default today.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import unicodedata
from pathlib import Path

ORDNER = Path("backoffice/vorgaenge")
DATEI = "vorgang.md"
FRIST_TAGE = 28
MAX_FOLLOW_UPS = 2

STATUS = ("anfrage", "klaerung", "angebot-entwurf", "angebot-versendet", "beauftragt",
          "vertrag-versendet", "abgeschlossen", "abgesagt", "geschlossen")
ENDE = {"abgeschlossen", "abgesagt", "geschlossen"}
# Decision Adrian 25.12.2026 (mentor-skills-83b.5); plus `geschlossen` from every open status.
ERLAUBT = {
    "anfrage": {"klaerung", "angebot-entwurf"},
    "klaerung": {"angebot-entwurf"},
    "angebot-entwurf": {"angebot-versendet"},
    "angebot-versendet": {"angebot-entwurf", "beauftragt", "abgesagt"},
    "beauftragt": {"vertrag-versendet", "abgeschlossen"},
    "vertrag-versendet": {"abgeschlossen"},
}
for _alt in STATUS:
    if _alt not in ENDE:
        ERLAUBT.setdefault(_alt, set()).add("geschlossen")

# Head keys in file order. All must be present; values may be empty unless listed in PFLICHT.
KOPF = ("status", "kunde", "kontakt", "leistungsart", "thread", "angelegt", "versendet",
        "follow_ups", "follow_up_faellig")
PFLICHT = ("status", "kunde", "kontakt", "leistungsart", "angelegt")


class Fail(Exception):
    """An error for the user: JSON `{"ok": false, "error": …}`, exit code 1."""


def slug(text: str) -> str:
    text = text.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.replace(a, b)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def datum(raw: str | None, what: str = "date") -> dt.date:
    if not raw:
        return dt.date.today()
    try:
        return dt.date.fromisoformat(raw)
    except ValueError:
        raise Fail(f"{what} '{raw}' is not an ISO date (YYYY-MM-DD)") from None


def einzeilig(value: str, what: str) -> str:
    value = value.strip()
    if "\n" in value or "\r" in value:
        raise Fail(f"{what} must be a single line")
    return value


def ordner(root: Path, name: str) -> Path:
    """The case folder for `name`; only a plain folder name, never a path."""
    if not name or name != Path(name).name or name in (".", ".."):
        raise Fail(f"case '{name}' is not a case folder name")
    path = root / ORDNER / name
    if not (path / DATEI).is_file():
        raise Fail(f"case '{name}' not found")
    return path


def lesen(path: Path) -> tuple[dict[str, str], str]:
    text = (path / DATEI).read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n?(.*)\Z", text, re.S)
    if not match:
        raise Fail(f"{path.name}/{DATEI}: head missing or broken")
    kopf = {}
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(":")
        if not sep:
            raise Fail(f"{path.name}/{DATEI}: head line '{line}' has no 'key: value'")
        kopf[key.strip()] = value.strip()
    fehlt = [k for k in KOPF if k not in kopf] + [k for k in PFLICHT if k in kopf and not kopf[k]]
    if fehlt:
        raise Fail(f"{path.name}/{DATEI}: head data missing: {', '.join(fehlt)}")
    if kopf["status"] not in STATUS:
        raise Fail(f"{path.name}/{DATEI}: unknown status '{kopf['status']}'")
    return {k: kopf[k] for k in KOPF}, match.group(2)


def schreiben(path: Path, kopf: dict[str, str], body: str) -> None:
    head = "\n".join(f"{k}: {kopf[k]}" for k in KOPF)
    (path / DATEI).write_text(f"---\n{head}\n---\n{body}", encoding="utf-8")


def create(root: Path, a: argparse.Namespace) -> dict:
    werte = {k: einzeilig(getattr(a, k) or "", k) for k in ("kunde", "kontakt", "leistungsart", "kurz", "thread")}
    fehlt = [k for k in ("kunde", "kontakt", "leistungsart", "kurz") if not werte[k]]
    if fehlt:
        raise Fail(f"head data missing: {', '.join(fehlt)}")
    tag = datum(a.datum)
    name = "-".join(p for p in (tag.isoformat(), slug(werte["kunde"]), slug(werte["kurz"])) if p)
    path = root / ORDNER / name
    if path.exists():
        raise Fail(f"case '{name}' exists already")
    path.mkdir(parents=True)
    kopf = dict.fromkeys(KOPF, "")
    kopf.update(status="anfrage", kunde=werte["kunde"], kontakt=werte["kontakt"],
                leistungsart=werte["leistungsart"], thread=werte["thread"], angelegt=tag.isoformat())
    schreiben(path, kopf, "")
    return {"vorgang": name, "pfad": str(path), "kopfdaten": kopf}


def read(root: Path, a: argparse.Namespace) -> dict:
    path = ordner(root, a.vorgang)
    kopf, body = lesen(path)
    return {"vorgang": path.name, "pfad": str(path), "kopfdaten": kopf, "text": body}


def faellig_ab(start: dt.date, frist: int) -> str:
    return (start + dt.timedelta(days=frist)).isoformat()


def status(root: Path, a: argparse.Namespace) -> dict:
    path = ordner(root, a.vorgang)
    kopf, body = lesen(path)
    alt, neu = kopf["status"], a.neu
    if neu not in STATUS:
        raise Fail(f"unknown status '{neu}', known: {', '.join(STATUS)}")
    if neu not in ERLAUBT.get(alt, set()):
        erlaubt = ", ".join(s for s in STATUS if s in ERLAUBT.get(alt, set())) or "none"
        raise Fail(f"change {alt} -> {neu} not allowed; from {alt}: {erlaubt}")
    kopf["status"] = neu
    if neu == "angebot-versendet":
        tag = datum(a.datum)
        kopf.update(versendet=tag.isoformat(), follow_ups="", follow_up_faellig=faellig_ab(tag, a.frist_tage))
    elif alt == "angebot-versendet":
        kopf["follow_up_faellig"] = ""
    schreiben(path, kopf, body)
    return {"vorgang": path.name, "von": alt, "kopfdaten": kopf}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".", help="working folder (default: current folder)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("create")
    for k in ("kunde", "kontakt", "leistungsart", "kurz", "thread", "datum"):
        p.add_argument(f"--{k}")
    p = sub.add_parser("read")
    p.add_argument("vorgang")
    p = sub.add_parser("status")
    p.add_argument("vorgang")
    p.add_argument("neu")
    p.add_argument("--datum")
    for p in sub.choices.values():
        p.add_argument("--frist-tage", type=int, default=FRIST_TAGE, dest="frist_tage")
    a = parser.parse_args(argv)
    root = Path(a.root).resolve()
    try:
        result = {"create": create, "read": read, "status": status}[a.cmd](root, a)
    except Fail as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
        return 1
    print(json.dumps({"ok": True, **result}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
