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

- `create [--datum]`: new case, status `anfrage`, from `backoffice/vorgang-eingabe.json` (`EINGABE`), which the
  model writes with its Write tool: `{"kunde": …, "kontakt": …, "leistungsart": …, "kurz": …, "thread": …}`
  (`thread` optional). Values from a mail never go on a command line, where a quote or `$(…)` in them would
  break out (mentor-skills-83b.17). On success the file moves into the new case folder.
- `read <case>`: head and body.
- `list`: every case with its head; a sent quote also with `letzter_kontakt`.
- `status <case> <new> [--datum]`: change status; only the allowed transitions (`ERLAUBT`).
  `angebot-versendet` sets the send date and the first follow-up date and counts `versand_nr` up (one per
  sending, so a quote made before it is known as sent, also on the same day). The quote files of a case
  (`angebot-*.json`) are read only through `angebote`, `unversendet` and `gesendetes_angebot` here.
- `follow-up <case> [--datum]`: record a follow-up sent (at most `MAX_FOLLOW_UPS`); the next
  date is one period after it.
- `rueckfrage <case> [--datum]`: record the customer's question on a sent quote (the date of their
  mail); the status stays and the follow-up period starts again from that date (decision Adrian
  26.12.2026), never earlier than one period after the last follow-up. The count of follow-ups stays;
  the head keeps the date (`rueckfrage`), so the next follow-up looks for mails only after it. A date after
  today is refused.
- `due [--datum]`: sent quotes whose date has come: `follow_up` (with its number) or, one period
  after the last follow-up, `schliessen` (suggest closing); each with `letzter_kontakt`. Broken cases land in `fehler`.
- `stand [--datum]`: the overview for `/backoffice`: open cases per group (`GRUPPEN`) plus `due`'s
  `follow_up` and `schliessen`, as names (`vorgaenge`) and counts (`zahlen`). Ended cases are left out.

`--frist-tage` sets the follow-up period; without it, `follow_up_tage` from the settings
(`backoffice/einstellungen/einstellungen.md`, written by einrichtung.py), else 28; dates are ISO (YYYY-MM-DD), default today.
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
EINGABE = Path("backoffice/vorgang-eingabe.json")
EINGABE_FELDER = ("kunde", "kontakt", "leistungsart", "kurz", "thread")
FRIST_TAGE = 28
EINSTELLUNGEN = Path("backoffice/einstellungen/einstellungen.md")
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
        "follow_ups", "follow_up_faellig", "rueckfrage", "versand_nr")
PFLICHT = ("status", "kunde", "kontakt", "leistungsart", "angelegt")
# Added after cases existed (83b.10, 83b.17): missing on read means empty; written with the next change.
# `versand_nr` counts the sendings of a quote; empty in an older case means 1 if it was sent, else 0.
SPAETER = ("rueckfrage", "versand_nr")
ANGEBOT = re.compile(r"angebot-(\d{4}-\d{2}-\d{2})(?:-(\d+))?\.json")
DATUMSFELDER = ("angelegt", "versendet", "follow_up_faellig", "rueckfrage")
ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


class Fail(Exception):
    """An error for the user: JSON `{"ok": false, "error": …}`, exit code 1."""


def slug(text: str) -> str:
    text = text.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.replace(a, b)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def heute() -> dt.date:
    return dt.date.today()


def datum(raw: str | None, what: str = "date") -> dt.date:
    if not raw:
        return heute()
    try:
        if not ISO.fullmatch(raw):
            raise ValueError
        return dt.date.fromisoformat(raw)
    except ValueError:
        raise Fail(f"{what} '{raw}' is not an ISO date (YYYY-MM-DD)") from None


def einzeilig(value: str, what: str) -> str:
    value = value.strip()
    if value and value.splitlines() != [value]:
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
    text = (path / DATEI).read_text(encoding="utf-8-sig")
    match = re.match(r"---\n(.*?)\n---\n?(.*)\Z", text, re.S)
    if not match:
        raise Fail(f"{path.name}/{DATEI}: head missing or broken")
    kopf = {}
    for line in match.group(1).split("\n"):
        key, sep, value = line.partition(":")
        key = key.strip()
        if not sep:
            raise Fail(f"{path.name}/{DATEI}: head line '{line}' has no 'key: value'")
        if key not in KOPF:
            raise Fail(f"{path.name}/{DATEI}: unknown head key '{key}' (head data only via this script)")
        if key in kopf:
            raise Fail(f"{path.name}/{DATEI}: head key '{key}' twice")
        kopf[key] = value.strip()
    for key in SPAETER:
        kopf.setdefault(key, "")
    fehlt = [k for k in KOPF if k not in kopf] + [k for k in PFLICHT if k in kopf and not kopf[k]]
    if fehlt:
        raise Fail(f"{path.name}/{DATEI}: head data missing: {', '.join(fehlt)}")
    if kopf["status"] not in STATUS:
        raise Fail(f"{path.name}/{DATEI}: unknown status '{kopf['status']}'")
    for feld in DATUMSFELDER:
        if kopf[feld]:
            datum(kopf[feld], f"{path.name}/{DATEI}: {feld}")
    for tag in follow_ups(kopf):
        datum(tag, f"{path.name}/{DATEI}: follow_ups")
    if kopf["versand_nr"] and not kopf["versand_nr"].isdigit():
        raise Fail(f"{path.name}/{DATEI}: versand_nr '{kopf['versand_nr']}' is not a whole number")
    return {k: kopf[k] for k in KOPF}, match.group(2)


def schreiben(path: Path, kopf: dict[str, str], body: str) -> None:
    head = "\n".join(f"{k}: {kopf[k]}" for k in KOPF)
    (path / DATEI).write_text(f"---\n{head}\n---\n{body}", encoding="utf-8")


def eingabe_lesen(root: Path) -> dict[str, str]:
    """The head data of a new case from `EINGABE`: one JSON object of single-line texts."""
    datei = root / EINGABE
    if not datei.is_file():
        raise Fail(f"{EINGABE.as_posix()} missing: write the case's details there first (Write tool)")
    try:
        daten = json.loads(datei.read_text(encoding="utf-8-sig"))
    except ValueError as e:
        raise Fail(f"{EINGABE.as_posix()}: not JSON ({e})") from None
    if not isinstance(daten, dict):
        raise Fail(f"{EINGABE.as_posix()}: not a JSON object")
    fremd = sorted(set(daten) - set(EINGABE_FELDER))
    if fremd:
        raise Fail(f"{EINGABE.as_posix()}: unknown fields {', '.join(fremd)}")
    werte = {}
    for k in EINGABE_FELDER:
        wert = daten.get(k)
        if wert is not None and not isinstance(wert, str):
            raise Fail(f"{EINGABE.as_posix()}: {k} must be text")
        werte[k] = einzeilig(wert or "", k)
    return werte


def create(root: Path, a: argparse.Namespace) -> dict:
    """A new case from `EINGABE`. The file is used once: it moves into the case, or on an error it is removed, so a
    later `create` never takes an earlier customer's details."""
    try:
        return anlegen(root, a)
    finally:
        (root / EINGABE).unlink(missing_ok=True)


def anlegen(root: Path, a: argparse.Namespace) -> dict:
    werte = eingabe_lesen(root)
    fehlt = [k for k in ("kunde", "kontakt", "leistungsart", "kurz") if not werte[k]]
    if fehlt:
        raise Fail(f"head data missing: {', '.join(fehlt)}")
    tag = datum(a.datum)
    teile = [p for p in (slug(werte["kunde"]), slug(werte["kurz"])) if p]
    if not teile:
        raise Fail("kunde and kurz give no folder name; use letters or digits")
    name = "-".join([tag.isoformat(), *teile])
    path = root / ORDNER / name
    if path.exists():
        raise Fail(f"case '{name}' exists already")
    path.mkdir(parents=True)
    kopf = dict.fromkeys(KOPF, "")
    kopf.update(status="anfrage", kunde=werte["kunde"], kontakt=werte["kontakt"],
                leistungsart=werte["leistungsart"], thread=werte["thread"], angelegt=tag.isoformat())
    schreiben(path, kopf, "")
    (root / EINGABE).replace(path / EINGABE.name)
    return {"vorgang": name, "pfad": str(path), "kopfdaten": kopf}


def read(root: Path, a: argparse.Namespace) -> dict:
    path = ordner(root, a.vorgang)
    kopf, body = lesen(path)
    return {"vorgang": path.name, "pfad": str(path), "kopfdaten": kopf, **kontakt_feld(kopf), "text": body}


def faellig_ab(start: dt.date, frist: int) -> str:
    return (start + dt.timedelta(days=frist)).isoformat()


def frist(root: Path, a: argparse.Namespace) -> int:
    if a.frist_tage is not None:
        if a.frist_tage < 1:
            raise Fail(f"frist-tage must be at least 1, got {a.frist_tage}")
        return a.frist_tage
    return frist_aus_einstellungen(root)


def frist_aus_einstellungen(root: Path) -> int:
    """`follow_up_tage` from the head of the settings; no settings or no such line: `FRIST_TAGE`.

    Only this one line is read here; the whole file is checked by einrichtung.py (`pruefen`)."""
    path = root / EINSTELLUNGEN
    if not path.is_file():
        return FRIST_TAGE
    text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    match = re.match(r"---\n(.*?)\n---", text, re.S)
    if not match:
        raise Fail(f"{EINSTELLUNGEN}: head missing or broken")
    zeile = re.search(r"(?m)^[ \t]*follow_up_tage[ \t]*:(.*)$", match.group(1))
    if not zeile:
        return FRIST_TAGE
    wert = zeile.group(1).strip()
    if not wert.isdigit() or int(wert) < 1:
        raise Fail(f"{EINSTELLUNGEN}: follow_up_tage must be a whole number of days, at least 1, not '{wert}'")
    return int(wert)


def versand_nr(kopf: dict[str, str]) -> int:
    """How often a quote of the case went out; an older case without the line: 1 if it was sent, else 0."""
    if kopf.get("versand_nr"):
        return int(kopf["versand_nr"])
    return 1 if kopf["versendet"] else 0


def angebote(path: Path) -> list[dict]:
    """The quotes of a case (`angebot-<date>[-n].json`, written by angebot.py) in the order they were made: by date,
    then `-2`, `-3` (a sort by name puts `-2` first). The one reader of these files for every script (83b.17)."""
    out = []
    for datei in path.glob("angebot-*.json"):
        m = ANGEBOT.fullmatch(datei.name)
        if not m:
            continue
        try:
            daten = json.loads(datei.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(daten, dict) and isinstance(daten.get("nummer"), str):
            out.append(((m.group(1), int(m.group(2) or 1)), daten))
    return [d for _, d in sorted(out, key=lambda f: f[0])]


def unversendet(daten: dict, kopf: dict[str, str]) -> bool:
    """Whether a quote has not gone out: it keeps `versand_davor`, the case's `versand_nr` when it was made, and every
    sending counts one up. An older quote without it: unsent when made after `versendet`."""
    if isinstance(daten.get("versand_davor"), int):
        return daten["versand_davor"] == versand_nr(kopf)
    return not kopf["versendet"] or str(daten.get("datum", "")) > kopf["versendet"]


def gesendetes_angebot(path: Path, kopf: dict[str, str]) -> dict | None:
    """The quote that went out with the newest sending: the newest made before it (`versand_davor` one less than
    `versand_nr`; an older one: made on or before `versendet`)."""
    n = versand_nr(kopf)
    if not n:
        return None

    def mit(d: dict) -> bool:
        if isinstance(d.get("versand_davor"), int):
            return d["versand_davor"] == n - 1
        return str(d.get("datum", "")) <= kopf["versendet"]

    gesendet = [d for d in angebote(path) if mit(d)]
    return gesendet[-1] if gesendet else None


def follow_ups(kopf: dict[str, str]) -> list[str]:
    return [d.strip() for d in kopf["follow_ups"].split(",") if d.strip()]


def letzter_kontakt(kopf: dict[str, str]) -> str:
    """The newest of sending, follow-ups and the customer's question: the thread is read from this day on.
    Empty when nothing was sent; a sent quote without `versendet` is broken (`kaputt`)."""
    return max((d for d in (kopf["versendet"], *follow_ups(kopf), kopf["rueckfrage"]) if d), default="")


def kaputt(kopf: dict[str, str]) -> str:
    """Why a sent quote's head cannot be worked with, or empty."""
    if kopf["status"] != "angebot-versendet":
        return ""
    if not kopf["versendet"]:
        return "angebot-versendet without versendet"
    if not kopf["follow_up_faellig"]:
        return "angebot-versendet without follow_up_faellig"
    return ""


def kontakt_feld(kopf: dict[str, str]) -> dict:
    """`letzter_kontakt` for a sent quote, so the skills read the thread from the same day as `due`."""
    if kopf["status"] != "angebot-versendet" or kaputt(kopf):
        return {}
    return {"letzter_kontakt": letzter_kontakt(kopf)}


def gesendet_pruefen(path: Path, kopf: dict[str, str]) -> None:
    if kopf["status"] != "angebot-versendet":
        return
    grund = kaputt(kopf)
    if grund:
        raise Fail(f"{path.name}/{DATEI}: {grund}")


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
        kopf.update(versendet=tag.isoformat(), follow_ups="", rueckfrage="", versand_nr=str(versand_nr(kopf) + 1),
                    follow_up_faellig=faellig_ab(tag, frist(root, a)))
    elif alt == "angebot-versendet":
        kopf["follow_up_faellig"] = ""
    schreiben(path, kopf, body)
    return {"vorgang": path.name, "von": alt, "kopfdaten": kopf}


def follow_up(root: Path, a: argparse.Namespace) -> dict:
    path = ordner(root, a.vorgang)
    kopf, body = lesen(path)
    if kopf["status"] != "angebot-versendet":
        raise Fail(f"follow-up only for status angebot-versendet, case is {kopf['status']}")
    gesendet_pruefen(path, kopf)
    bisher = follow_ups(kopf)
    if len(bisher) >= MAX_FOLLOW_UPS:
        raise Fail(f"already {MAX_FOLLOW_UPS} follow-ups; suggest closing the case instead")
    tag = datum(a.datum)
    letzter = letzter_kontakt(kopf)
    if tag.isoformat() < letzter:
        raise Fail(f"follow-up date {tag.isoformat()} is before the last contact {letzter}")
    kopf["follow_ups"] = ", ".join([*bisher, tag.isoformat()])
    kopf["follow_up_faellig"] = faellig_ab(tag, frist(root, a))
    schreiben(path, kopf, body)
    return {"vorgang": path.name, "kopfdaten": kopf}


def rueckfrage(root: Path, a: argparse.Namespace) -> dict:
    path = ordner(root, a.vorgang)
    kopf, body = lesen(path)
    if kopf["status"] != "angebot-versendet":
        raise Fail(f"a question on the quote only for status angebot-versendet, case is {kopf['status']}")
    gesendet_pruefen(path, kopf)
    tag = datum(a.datum)
    if tag > heute():
        raise Fail(f"date of the question {tag.isoformat()} lies in the future; take the date of the customer's mail")
    if tag.isoformat() < kopf["versendet"]:
        raise Fail(f"date of the question {tag.isoformat()} is before the quote was sent {kopf['versendet']}")
    kopf["rueckfrage"] = max(tag.isoformat(), kopf["rueckfrage"])
    kopf["follow_up_faellig"] = faellig_ab(dt.date.fromisoformat(letzter_kontakt(kopf)), frist(root, a))
    schreiben(path, kopf, body)
    return {"vorgang": path.name, "kopfdaten": kopf}


def alle(root: Path) -> tuple[list[dict], list[dict]]:
    """Every case with its head; broken ones go to the error list instead of stopping the run."""
    gut, fehler = [], []
    base = root / ORDNER
    for path in sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []:
        try:
            kopf, _ = lesen(path)
        except (Fail, OSError, UnicodeDecodeError) as e:
            fehler.append({"vorgang": path.name, "error": str(e)})
            continue
        gut.append({"vorgang": path.name, "kopfdaten": kopf, **kontakt_feld(kopf)})
    return gut, fehler


def list_(root: Path, a: argparse.Namespace) -> dict:
    gut, fehler = alle(root)
    return {"vorgaenge": gut, "fehler": fehler}


def due(root: Path, a: argparse.Namespace) -> dict:
    """Sent quotes whose follow-up date has come: a follow-up text, or after the last one, closing."""
    return faellige(*alle(root), datum(a.datum).isoformat())


def faellige(gut: list[dict], fehler: list[dict], heute: str) -> dict:
    """`due` on cases already read, so `stand` reads the folder once."""
    fehler = list(fehler)
    nachfassen, schliessen = [], []
    for v in gut:
        kopf = v["kopfdaten"]
        seit = kopf["follow_up_faellig"]
        if kopf["status"] != "angebot-versendet":
            continue
        if kaputt(kopf):
            fehler.append({"vorgang": v["vorgang"], "error": kaputt(kopf)})
            continue
        if seit > heute:
            continue
        anzahl = len(follow_ups(kopf))
        eintrag = {**v, "faellig_seit": seit, "letzter_kontakt": letzter_kontakt(kopf)}
        if anzahl >= MAX_FOLLOW_UPS:
            schliessen.append(eintrag)
        else:
            nachfassen.append({**eintrag, "follow_up_nr": anzahl + 1})
    return {"stichtag": heute, "follow_up": nachfassen, "schliessen": schliessen, "fehler": fehler}


# Groups of the overview (mentor-skills-83b.7): open statuses only; follow_up and schliessen come from `due`.
GRUPPEN = {
    "anfragen": ("anfrage", "klaerung"),
    "entwuerfe": ("angebot-entwurf",),
    "versendet": ("angebot-versendet",),
    "beauftragt": ("beauftragt", "vertrag-versendet"),
}


def stand(root: Path, a: argparse.Namespace) -> dict:
    """Overview for the entry /backoffice: names and counts, so no number comes from the model."""
    gut, fehler = alle(root)
    faellig = faellige(gut, fehler, datum(a.datum).isoformat())
    vorgaenge = {g: [v["vorgang"] for v in gut if v["kopfdaten"]["status"] in s] for g, s in GRUPPEN.items()}
    vorgaenge["follow_up"] = [v["vorgang"] for v in faellig["follow_up"]]
    vorgaenge["schliessen"] = [v["vorgang"] for v in faellig["schliessen"]]
    zahlen = {g: len(n) for g, n in vorgaenge.items()}
    zahlen["fehler"] = len(faellig["fehler"])
    return {"stichtag": faellig["stichtag"], "zahlen": zahlen, "vorgaenge": vorgaenge, "fehler": faellig["fehler"]}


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
    p = sub.add_parser("create")
    p.add_argument("--datum")
    p = sub.add_parser("read")
    p.add_argument("vorgang")
    p = sub.add_parser("status")
    p.add_argument("vorgang")
    p.add_argument("neu")
    p.add_argument("--datum")
    for name in ("follow-up", "rueckfrage"):
        p = sub.add_parser(name)
        p.add_argument("vorgang")
        p.add_argument("--datum")
    sub.add_parser("list")
    p = sub.add_parser("due")
    p.add_argument("--datum")
    p = sub.add_parser("stand")
    p.add_argument("--datum")
    for p in (sub.choices["status"], sub.choices["follow-up"], sub.choices["rueckfrage"]):
        p.add_argument("--frist-tage", type=int, default=None, dest="frist_tage")
    try:
        a = parser.parse_args(argv)
        root = Path(a.root).resolve()
        result = {"create": create, "read": read, "status": status,
                  "follow-up": follow_up, "rueckfrage": rueckfrage, "list": list_, "due": due, "stand": stand}[a.cmd](root, a)
    except Fail as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
        return 1
    except Exception as e:  # noqa: BLE001 - every answer is JSON, also an unexpected one
        print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}, ensure_ascii=False))
        return 1
    print(json.dumps({"ok": True, **result}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    # Windows consoles often expect cp1252, where a name like 'Łódź' would crash the output (o0v).
    for strom in (sys.stdout, sys.stderr):
        strom.reconfigure(encoding="utf-8")
    sys.exit(main())
