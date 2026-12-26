#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Time tracking of the backoffice: the step "create the project" after an order, for one case.

Output is always JSON. Run from the user's working folder:
`uv run '<path>/zeiterfassung.py' <command> …` (`python3` works too; standard library only).

The connector is `zeiterfassung` in the settings (`keiner`, `harvest`, `kimai`). Every connector takes the same
input, which the model writes to `zeiterfassung-eingabe.json` in the case folder (`EINGABE`):

    {"projekt": "<project name>", "code": "<project number, optional>",
     "budget": {"art": "stunden" | "geld", "wert": 16, "monatlich": false},
     "beginn": "YYYY-MM-DD", "ende": "YYYY-MM-DD", "stundensatz": 165,
     "mitarbeitende": ["<mail>", …], "aufgaben": ["<task name>", …]}

Only `projekt` is required. The customer is the case's `kunde`; `code` defaults to the number of the case's
newest quote (`angebot-*.json`). Commands:

- `zugang`: whether the access of the connector is there, as `gesetzt` or `fehlt`, never the value. Creates the
  access file with empty lines if it is missing; the user fills it in themself. Nothing in this script prints a
  token, also not in an error. The file lies outside the working folder, which is often synchronised, in the
  user's configuration folder (decision Adrian 26.12.2026, mentor-skills-83b.17): `$XDG_CONFIG_HOME` or
  `~/.config` on Linux and macOS, `%APPDATA%` on Windows, then `mentor-skills/<connector>.env`; folder and file
  for the owner only (0700, 0600).
- `plan <case> [--datum]`: for a case in `beauftragt` or `vertrag-versendet`. Without a connector (`keiner`, or
  one not built yet), writes the checklist `zeiterfassung-checkliste.md` into the case folder and is done. With
  Harvest, a dry run: checks the token holder's rights, reads clients, projects, people and tasks, and prints
  every write call it would make (`aufrufe`) plus the lines it cannot do (`offen`), and a `plan` id.
  Nothing is written to Harvest.
- `anlegen <case> --plan <id> [--datum]`: after the user's yes, makes the calls of that plan. If the plan
  changed since (`plan` id differs), it writes nothing and says so. Only what is missing is created, so a
  second run changes nothing. Writes `zeiterfassung.json` (ids) and, if there are lines left, the checklist.

Harvest REST API v2 (docs/research/2026-12-25-zeiterfassung.md): Bearer token, `Harvest-Account-Id`, a
`User-Agent` with a contact. Harvest processes data in the USA. For the headless runs only, `BACKOFFICE_HARVEST_API`
may point to the stand-in on this computer (`http://127.0.0.1:<port>`, tests/harvest_attrappe.py); any other value
is refused, so the token never goes anywhere else.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import os
import platform
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from decimal import Decimal
from pathlib import Path

HIER = Path(__file__).resolve().parent
EINGABE = "zeiterfassung-eingabe.json"
CHECKLISTE = "zeiterfassung-checkliste.md"
ERGEBNIS = "zeiterfassung.json"
STATUS = ("beauftragt", "vertrag-versendet")
KONFIG = "mentor-skills"
API_UMGEBUNG = "BACKOFFICE_HARVEST_API"
# Connectors with an adapter. Every other value of `zeiterfassung` (keiner, kimai) gives the checklist.
ADAPTER = ("harvest",)
ZUGANG = {"harvest": ("HARVEST_TOKEN", "HARVEST_ACCOUNT_ID")}
ZUGANG_KOPF = {
    "harvest": [
        "# Access to Harvest for the backoffice. Fill in here only, never in a chat or a mail.",
        "# Token: https://id.getharvest.com/developers > Create new personal access token;",
        "# the account ID is shown next to it.",
    ],
}
MAIL = re.compile(r"[^@\s,]+@[^@\s,]+\.[^@\s,]+")
ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


def _modul(name: str):
    spec = importlib.util.spec_from_file_location(f"backoffice_{name}", HIER / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vorgang = _modul("vorgang")
einrichtung = _modul("einrichtung")
geld = _modul("geld")
euro = geld.euro


class Fail(Exception):
    """An error for the user: JSON `{"ok": false, "error": …}`, exit code 1."""


# --- input -----------------------------------------------------------------------------------------------

def betrag(wert, was: str) -> Decimal:
    if isinstance(wert, (int, float, str)) and not isinstance(wert, bool):
        try:
            d = geld.zahl(wert, f"{EINGABE}: {was}")
        except geld.Fail:
            d = None
    else:
        d = None
    if d is None:
        raise Fail(f"{EINGABE}: {was} '{wert}' is not a number")
    if d <= 0:
        raise Fail(f"{EINGABE}: {was} must be more than 0, not '{wert}'")
    return d


def tag(wert, was: str) -> dt.date | None:
    if wert in (None, ""):
        return None
    if not isinstance(wert, str) or not ISO.fullmatch(wert):
        raise Fail(f"{EINGABE}: {was} '{wert}' is not an ISO date (YYYY-MM-DD)")
    try:
        return dt.date.fromisoformat(wert)
    except ValueError:
        raise Fail(f"{EINGABE}: {was} '{wert}' is not an ISO date (YYYY-MM-DD)") from None


def text(wert, was: str) -> str:
    if not isinstance(wert, str) or not wert.strip() or wert.strip().splitlines() != [wert.strip()]:
        raise Fail(f"{EINGABE}: {was} must be one line of text")
    return wert.strip()


def letzte_angebotsnummer(path: Path) -> str:
    daten = []
    for datei in path.glob("angebot-*.json"):
        if datei.name == "angebot-eingabe.json":
            continue
        try:
            d = json.loads(datei.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and isinstance(d.get("nummer"), str):
            daten.append((str(d.get("datum", "")), datei.name, d["nummer"]))
    return max(daten)[2] if daten else ""


def eingabe_lesen(path: Path, kopf: dict) -> dict:
    datei = path / EINGABE
    if not datei.is_file():
        raise Fail(f"{path.name}/{EINGABE} missing: write the project's details there first")
    try:
        ein = json.loads(datei.read_text(encoding="utf-8-sig"))
    except ValueError as e:
        raise Fail(f"{path.name}/{EINGABE}: not JSON ({e})") from None
    if not isinstance(ein, dict):
        raise Fail(f"{path.name}/{EINGABE}: not a JSON object")
    bekannt = {"projekt", "code", "budget", "beginn", "ende", "stundensatz", "mitarbeitende", "aufgaben"}
    fremd = sorted(set(ein) - bekannt)
    if fremd:
        raise Fail(f"{EINGABE}: unknown fields {', '.join(fremd)}")
    out = {"kunde": kopf["kunde"], "projekt": text(ein.get("projekt"), "projekt")}
    out["code"] = text(ein["code"], "code") if ein.get("code") else letzte_angebotsnummer(path)
    budget = ein.get("budget")
    if budget:
        if not isinstance(budget, dict) or budget.get("art") not in ("stunden", "geld"):
            raise Fail(f"{EINGABE}: budget.art must be 'stunden' or 'geld'")
        if not isinstance(budget.get("monatlich", False), bool):
            raise Fail(f"{EINGABE}: budget.monatlich must be true or false")
        out["budget"] = {"art": budget["art"], "wert": betrag(budget.get("wert"), "budget.wert"),
                         "monatlich": budget.get("monatlich", False)}
    else:
        out["budget"] = None
    out["beginn"], out["ende"] = tag(ein.get("beginn"), "beginn"), tag(ein.get("ende"), "ende")
    if out["beginn"] and out["ende"] and out["ende"] < out["beginn"]:
        raise Fail(f"{EINGABE}: ende lies before beginn")
    satz = ein.get("stundensatz")
    out["stundensatz"] = betrag(satz, "stundensatz") if satz not in (None, "") else None
    for feld in ("mitarbeitende", "aufgaben"):
        if not isinstance(ein.get(feld, []), list):
            raise Fail(f"{EINGABE}: {feld} must be a list")
    personen = []
    for m in ein.get("mitarbeitende", []):
        m = text(m, "mitarbeitende").lower()
        if not MAIL.fullmatch(m):
            raise Fail(f"{EINGABE}: mitarbeitende holds '{m}', not a mail address")
        if m not in personen:
            personen.append(m)
    aufgaben = []
    for a in ein.get("aufgaben", []):
        a = text(a, "aufgaben")
        if a.lower() not in (x.lower() for x in aufgaben):
            aufgaben.append(a)
    out["mitarbeitende"], out["aufgaben"] = personen, aufgaben
    return out


# --- checklist -------------------------------------------------------------------------------------------

def zahl_text(d: Decimal) -> str:
    return f"{d.normalize():f}".replace(".", ",")


def deutsch(d: dt.date) -> str:
    return f"{d:%d.%m.%Y}"


def budget_text(b: dict) -> str:
    wert = f"{zahl_text(b['wert'])} Stunden" if b["art"] == "stunden" else euro(b["wert"])
    return wert + (" je Monat" if b["monatlich"] else " für das ganze Projekt")


def zeilen(ein: dict) -> list[str]:
    """Every detail as one line to tick off, in the order a person sets the project up by hand."""
    out = [f"Kunde anlegen oder wählen: {ein['kunde']}",
           f"Projekt anlegen: {ein['projekt']}" + (f", Projektnummer {ein['code']}" if ein["code"] else "")]
    if ein["budget"]:
        out.append(f"Budget: {budget_text(ein['budget'])}")
    if ein["beginn"] or ein["ende"]:
        von = deutsch(ein["beginn"]) if ein["beginn"] else "offen"
        bis = deutsch(ein["ende"]) if ein["ende"] else "offen"
        out.append(f"Zeitraum: {von} bis {bis}")
    if ein["stundensatz"]:
        out.append(f"Stundensatz: {euro(ein['stundensatz'])}")
    out += [f"Person zuweisen: {m}" for m in ein["mitarbeitende"]]
    out += [f"Aufgabe anlegen oder zuweisen: {a}" for a in ein["aufgaben"]]
    return out


def checkliste_schreiben(path: Path, ein: dict, offen: list[str], anschluss: str, heute: dt.date,
                         titel: str) -> Path:
    kopf = [f"# {titel}", "",
            f"Vorgang {path.name}, Stand {deutsch(heute)}. Zeiterfassung: {anschluss}.", ""]
    datei = path / CHECKLISTE
    datei.write_text("\n".join(kopf + [f"- [ ] {z}" for z in offen]) + "\n", encoding="utf-8")
    return datei


# --- access ----------------------------------------------------------------------------------------------

def konfig_ordner(env: dict | None = None, system: str | None = None, home: Path | None = None) -> Path:
    """The user's configuration folder for mentor-skills, outside the working folder (never synchronised)."""
    env = os.environ if env is None else env
    system = system or platform.system()
    home = home or Path.home()
    if system == "Windows":
        basis = Path(env["APPDATA"]) if env.get("APPDATA") else home / "AppData" / "Roaming"
    else:
        xdg = env.get("XDG_CONFIG_HOME", "")
        basis = Path(xdg) if xdg and Path(xdg).is_absolute() else home / ".config"
    return basis / KONFIG


def zugang_datei(anschluss: str) -> Path:
    return konfig_ordner() / f"{anschluss}.env"


def zugang_lesen(anschluss: str) -> dict[str, str]:
    """The values of the access file. Never printed: callers report only `gesetzt` or `fehlt`."""
    datei = zugang_datei(anschluss)
    werte = {}
    if datei.is_file():
        for zeile in datei.read_text(encoding="utf-8-sig").splitlines():
            key, sep, value = zeile.strip().partition("=")
            if sep and not key.startswith("#"):
                werte[key.strip()] = value.strip().strip("'\"")
    return {k: werte.get(k, "") for k in ZUGANG[anschluss]}


def zugang_stand(anschluss: str) -> dict:
    werte = zugang_lesen(anschluss)
    return {"datei": str(zugang_datei(anschluss)),
            "werte": {k: "gesetzt" if v else "fehlt" for k, v in werte.items()},
            "vollstaendig": all(werte.values())}


def zugang(root: Path, a: argparse.Namespace) -> dict:
    anschluss = einstellungen(root)["zeiterfassung"]
    if anschluss not in ADAPTER:
        return {"anschluss": anschluss, "noetig": False}
    datei = zugang_datei(anschluss)
    angelegt = False
    if not datei.exists():
        datei.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if platform.system() != "Windows":
            datei.parent.chmod(0o700)  # also when the folder was there already
        inhalt = "\n".join(ZUGANG_KOPF[anschluss] + [f"{k}=" for k in ZUGANG[anschluss]]) + "\n"
        # Owner only from the start; Windows ignores the mode, the user's profile protects the folder there.
        fd = os.open(datei, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(inhalt)
        angelegt = True
    return {"anschluss": anschluss, "noetig": True, "angelegt": angelegt, **zugang_stand(anschluss)}


# --- Harvest ---------------------------------------------------------------------------------------------

class _KeineUmleitung(urllib.request.HTTPRedirectHandler):
    """urllib copies the Authorization header into a redirect, to any host: refuse every redirect instead."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise Fail(f"Harvest answered {code} with a redirect; the token goes nowhere else")


_OEFFNER = urllib.request.build_opener(_KeineUmleitung)


class Harvest:
    """The few calls of Harvest's REST API v2 that the step needs. `API` is the only address it talks to."""

    API = "https://api.harvestapp.com"
    WARTEN_HOECHSTENS = 15  # seconds; Harvest allows 100 requests per 15 seconds

    def __init__(self, token: str, konto: str, kontakt: str):
        attrappe = os.environ.get(API_UMGEBUNG, "")
        if attrappe:
            if not re.fullmatch(r"http://127\.0\.0\.1:\d{1,5}", attrappe):
                raise Fail(f"{API_UMGEBUNG} may only name the stand-in on this computer (http://127.0.0.1:<port>)")
            self.API = attrappe
        self._token = token
        self._kopf = {"Authorization": f"Bearer {token}", "Harvest-Account-Id": konto,
                      "User-Agent": f"mentor-skills-backoffice ({kontakt})", "Accept": "application/json"}
        self.anfragen = 0

    def _ohne_token(self, s: str) -> str:
        return s.replace(self._token, "***") if self._token else s

    def _url(self, pfad: str) -> str:
        url = pfad if pfad.startswith(self.API + "/") else self.API + pfad
        if not url.startswith(self.API + "/v2/"):
            raise Fail("Harvest pointed to another address; the token goes nowhere else")
        return url

    def rufe(self, methode: str, pfad: str, daten: dict | None = None) -> dict:
        url = self._url(pfad)
        body = json.dumps(daten).encode() if daten is not None else None
        kopf = dict(self._kopf, **({"Content-Type": "application/json"} if body is not None else {}))
        for versuch in (1, 2):
            self.anfragen += 1
            req = urllib.request.Request(url, data=body, headers=kopf, method=methode)
            try:
                with _OEFFNER.open(req, timeout=30) as antwort:
                    inhalt = antwort.read()
                    return json.loads(inhalt) if inhalt else {}
            except urllib.error.HTTPError as e:
                if e.code == 429 and versuch == 1:
                    try:
                        warten = int(e.headers.get("Retry-After", "1"))
                    except ValueError:
                        warten = 1
                    time.sleep(min(max(warten, 1), self.WARTEN_HOECHSTENS))
                    continue
                raise Fail(self._fehler(methode, url, e)) from None
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                grund = getattr(e, "reason", e)
                raise Fail(self._ohne_token(f"Harvest not reached ({methode} {urllib.parse.urlsplit(url).path}): "
                                            f"{grund}")) from None
        raise Fail("Harvest: too many requests, try again in a minute")

    def _fehler(self, methode: str, url: str, e: urllib.error.HTTPError) -> str:
        pfad = urllib.parse.urlsplit(url).path
        try:
            daten = json.loads(e.read() or b"{}")
            meldung = daten.get("message") or daten.get("error_description") or daten.get("error") or ""
        except (ValueError, AttributeError):
            meldung = ""
        grund = {401: "token or account ID wrong", 403: "the token holder lacks the right for this",
                 404: "not found", 422: "Harvest refused the details"}.get(e.code, "")
        teile = [f"Harvest answered {e.code} to {methode} {pfad}", grund, str(meldung)[:200]]
        return self._ohne_token(": ".join(t for t in teile if t))

    def alle(self, pfad: str, feld: str) -> list[dict]:
        trenner = "&" if "?" in pfad else "?"
        seite = self.rufe("GET", f"{pfad}{trenner}per_page=2000")
        out = list(seite.get(feld, []))
        while (seite.get("links") or {}).get("next"):
            seite = self.rufe("GET", seite["links"]["next"])
            out += seite.get(feld, [])
        return out


# Roles of a Harvest user (`access_roles` of /v2/users/me). An administrator may do everything; a manager
# needs the single rights (research 83b.2, names from Harvest's Users API, 70 %).
RECHT_KUNDE_AUFGABE = "client_and_task_manager"
RECHT_PROJEKT = "project_creator"
RECHT_SAETZE = "billable_rates_manager"


def rechte_fehlen(rollen: list[str], schritte: list[dict]) -> list[str]:
    if "administrator" in rollen:
        return []
    if "manager" not in rollen:
        return ["the token holder is neither administrator nor manager in Harvest"]
    noetig = set()
    for s in schritte:
        if s["art"] in ("kunde", "aufgabe"):
            noetig.add(RECHT_KUNDE_AUFGABE)
        if s["art"] == "projekt":
            noetig.add(RECHT_PROJEKT)
            if "cost_budget" in s["daten"] or "hourly_rate" in s["daten"]:
                noetig.add(RECHT_SAETZE)
    return [f"the token holder lacks the Harvest right '{r}'" for r in sorted(noetig - set(rollen))]


def gleich(a: str, b: str) -> bool:
    return " ".join(a.split()).casefold() == " ".join(b.split()).casefold()


def projekt_daten(ein: dict) -> dict:
    d = {"name": ein["projekt"], "is_billable": True,
         "bill_by": "Project" if ein["stundensatz"] else "none", "budget_by": "none"}
    if ein["code"]:
        d["code"] = ein["code"]
    if ein["stundensatz"]:
        d["hourly_rate"] = float(ein["stundensatz"])
    b = ein["budget"]
    if b:
        if b["art"] == "stunden":
            d["budget_by"], d["budget"] = "project", float(b["wert"])
        else:
            d["budget_by"], d["cost_budget"] = "project_cost", float(b["wert"])
        d["budget_is_monthly"] = b["monatlich"]
    if ein["beginn"]:
        d["starts_on"] = ein["beginn"].isoformat()
    if ein["ende"]:
        d["ends_on"] = ein["ende"].isoformat()
    return d


def abweichungen(projekt: dict, soll: dict) -> list[str]:
    """Details of a project already in Harvest that differ from the input: lines for the checklist, never a
    silent change (research 83b.2)."""
    out = []
    for feld in ("budget", "cost_budget", "hourly_rate", "budget_is_monthly", "starts_on", "ends_on"):
        if feld in soll and projekt.get(feld) != soll[feld]:
            out.append(f"Im Projekt in Harvest prüfen: {feld} ist {projekt.get(feld)}, laut Vorgang {soll[feld]}")
    return out


def harvest_plan(h: Harvest, ein: dict) -> dict:
    """Read Harvest and list the write calls for what is missing. `kunde` and `projekt` stand for ids that a
    call earlier in the list creates. A project is found by its number in any client, else by name in the
    customer's client."""
    rollen = h.rufe("GET", "/v2/users/me").get("access_roles", [])
    schritte, offen = [], []
    projekt = None
    if ein["code"]:
        projekt = next((p for p in h.alle("/v2/projects", "projects") if p.get("code") == ein["code"]), None)
    kunde = (projekt or {}).get("client") or next(
        (c for c in h.alle("/v2/clients", "clients") if gleich(c.get("name", ""), ein["kunde"])), None)
    if kunde and not projekt:
        projekt = next((p for p in h.alle(f"/v2/projects?client_id={kunde['id']}", "projects")
                        if gleich(p.get("name", ""), ein["projekt"])), None)
    if not kunde:
        schritte.append({"art": "kunde", "aufruf": "POST /v2/clients", "daten": {"name": ein["kunde"]},
                         "was": f"Kunde anlegen: {ein['kunde']}"})
    vorhanden_personen, vorhanden_aufgaben = set(), set()
    if projekt:
        offen += abweichungen(projekt, projekt_daten(ein))
        vorhanden_personen = {(u.get("user") or {}).get("id") for u in
                              h.alle(f"/v2/projects/{projekt['id']}/user_assignments", "user_assignments")}
        vorhanden_aufgaben = {(t.get("task") or {}).get("id") for t in
                              h.alle(f"/v2/projects/{projekt['id']}/task_assignments", "task_assignments")}
    else:
        daten = projekt_daten(ein)
        daten["client_id"] = kunde["id"] if kunde else "kunde"
        schritte.append({"art": "projekt", "aufruf": "POST /v2/projects", "daten": daten,
                         "was": f"Projekt anlegen: {ein['projekt']}"})
    ziel = projekt["id"] if projekt else "projekt"
    if ein["mitarbeitende"]:
        nutzer = {(u.get("email") or "").lower(): u for u in h.alle("/v2/users", "users")}
        for m in ein["mitarbeitende"]:
            u = nutzer.get(m)
            if not u:
                offen.append(f"Person in Harvest einladen und dem Projekt zuweisen: {m}")
            elif not u.get("is_active", True):
                offen.append(f"Person in Harvest wieder aktivieren und dem Projekt zuweisen: {m}")
            elif u["id"] not in vorhanden_personen:
                schritte.append({"art": "person", "aufruf": f"POST /v2/projects/{ziel}/user_assignments",
                                 "daten": {"user_id": u["id"]}, "was": f"Person zuweisen: {m}"})
    if ein["aufgaben"]:
        aufgaben = h.alle("/v2/tasks", "tasks")
        for a in ein["aufgaben"]:
            gleiche = [t for t in aufgaben if gleich(t.get("name", ""), a)]
            t = next((t for t in gleiche if t.get("is_active", True)), None)
            if gleiche and not t:
                offen.append(f"Aufgabe in Harvest wieder aktivieren und dem Projekt zuweisen: {a}")
                continue
            if not t:
                schritte.append({"art": "aufgabe", "aufruf": "POST /v2/tasks", "daten": {"name": a},
                                 "was": f"Aufgabe anlegen: {a}"})
            if not t or t["id"] not in vorhanden_aufgaben:
                schritte.append({"art": "aufgabe_zuweisen", "aufruf": f"POST /v2/projects/{ziel}/task_assignments",
                                 "daten": {"task_id": t["id"] if t else f"aufgabe:{a}"},
                                 "was": f"Aufgabe zuweisen: {a}"})
    return {"schritte": schritte, "checkliste": offen, "rechte_fehlen": rechte_fehlen(rollen, schritte),
            "kunde_id": kunde["id"] if kunde else None, "projekt_id": projekt["id"] if projekt else None}


def plan_id(anschluss: str, ein: dict, schritte: list[dict], offen: list[str]) -> str:
    roh = json.dumps([anschluss, zeilen(ein), schritte, offen], ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(roh.encode()).hexdigest()[:12]


def harvest_anlegen(h: Harvest, plan: dict) -> dict:
    ids = {"kunde": plan["kunde_id"], "projekt": plan["projekt_id"]}
    aufgaben, erledigt = {}, []

    def los(wert):
        if wert in ("kunde", "projekt"):
            return ids[wert]
        if isinstance(wert, str) and wert.startswith("aufgabe:"):
            return aufgaben[wert]
        return wert

    for s in plan["schritte"]:
        daten = {k: los(v) for k, v in s["daten"].items()}
        methode, pfad = s["aufruf"].split(" ", 1)
        pfad = pfad.replace("/projekt/", f"/{ids['projekt']}/")
        try:
            antwort = h.rufe(methode, pfad, daten)
            if s["art"] in ("kunde", "projekt"):
                ids[s["art"]] = antwort["id"]
            elif s["art"] == "aufgabe":
                aufgaben[f"aufgabe:{s['daten']['name']}"] = antwort["id"]
        except Exception as e:  # noqa: BLE001 - also an answer without id must not lose what was done
            grund = str(e) if isinstance(e, Fail) else f"Harvest's answer to {s['aufruf']} unreadable ({type(e).__name__})"
            raise Fail(f"{grund}. Done before: {'; '.join(erledigt) or 'nothing'}. A new plan and run add only "
                       "what is still missing") from None
        erledigt.append(s["was"])
    return {"kunde_id": ids["kunde"], "projekt_id": ids["projekt"], "erledigt": erledigt}


# --- commands --------------------------------------------------------------------------------------------

def einstellungen(root: Path) -> dict:
    base = root / einrichtung.ORDNER
    if not (base / einrichtung.DATEI).is_file():
        raise Fail("the backoffice is not set up (backoffice/einstellungen/einstellungen.md missing)")
    werte, fehler = einrichtung.einstellungen(base / einrichtung.DATEI)
    if fehler:
        raise Fail("; ".join(fehler))
    return werte


def vorbereiten(root: Path, a: argparse.Namespace) -> tuple[Path, dict, dict, dt.date]:
    werte = einstellungen(root)
    path = vorgang.ordner(root, a.vorgang)
    kopf, _ = vorgang.lesen(path)
    if kopf["status"] not in STATUS:
        raise Fail(f"case '{path.name}' has status '{kopf['status']}'; a project is created after the order "
                   f"({' or '.join(STATUS)})")
    return path, werte, eingabe_lesen(path, kopf), vorgang.datum(a.datum)


def harvest_verbinden(root: Path, werte: dict) -> Harvest:
    stand = zugang_stand("harvest")
    if not stand["vollstaendig"]:
        fehlt = ", ".join(k for k, v in stand["werte"].items() if v == "fehlt")
        raise Fail(f"access to Harvest incomplete ({fehlt} fehlt in {stand['datei']}); run 'zugang'")
    z = zugang_lesen("harvest")
    return Harvest(z["HARVEST_TOKEN"], z["HARVEST_ACCOUNT_ID"], werte["firma"]["mail"])


def rel(root: Path, p: Path) -> str:
    return p.relative_to(root).as_posix()


def plan(root: Path, a: argparse.Namespace) -> dict:
    path, werte, ein, heute = vorbereiten(root, a)
    anschluss = werte["zeiterfassung"]
    if anschluss not in ADAPTER:
        alle = zeilen(ein)
        datei = checkliste_schreiben(path, ein, alle, anschluss, heute, "Projekt in der Zeiterfassung anlegen")
        hinweise = [] if anschluss == "keiner" else [f"'{anschluss}' has no connector yet: the checklist instead"]
        return {"vorgang": path.name, "anschluss": anschluss, "aufrufe": [], "checkliste": rel(root, datei),
                "zeilen": alle, "hinweise": hinweise}
    h = harvest_verbinden(root, werte)
    p = harvest_plan(h, ein)
    return {"vorgang": path.name, "anschluss": anschluss, "plan": plan_id(anschluss, ein, p["schritte"], p["checkliste"]),
            "aufrufe": [{"aufruf": s["aufruf"], "was": s["was"], "daten": s["daten"]} for s in p["schritte"]],
            "offen": p["checkliste"], "rechte_fehlen": p["rechte_fehlen"], "zeilen": zeilen(ein),
            "anfragen": h.anfragen, "datenort": "USA"}


def anlegen(root: Path, a: argparse.Namespace) -> dict:
    path, werte, ein, heute = vorbereiten(root, a)
    anschluss = werte["zeiterfassung"]
    if anschluss not in ADAPTER:
        raise Fail(f"'{anschluss}' has no connector: there is nothing to create, use the checklist from 'plan'")
    h = harvest_verbinden(root, werte)
    p = harvest_plan(h, ein)
    jetzt = plan_id(anschluss, ein, p["schritte"], p["checkliste"])
    if jetzt != a.plan:
        raise Fail(f"the plan changed since it was shown (now {jetzt}); nothing was written. Run 'plan' again "
                   "and show it to the user")
    if p["rechte_fehlen"]:
        raise Fail("; ".join(p["rechte_fehlen"]) + "; nothing was written")
    ergebnis = harvest_anlegen(h, p)
    (path / ERGEBNIS).write_text(json.dumps({
        "anschluss": anschluss, "datum": heute.isoformat(), "kunde": ein["kunde"], "projekt": ein["projekt"],
        "code": ein["code"], "kunde_id": ergebnis["kunde_id"], "projekt_id": ergebnis["projekt_id"],
        "erledigt": ergebnis["erledigt"], "checkliste": p["checkliste"]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    checkliste = None
    if p["checkliste"]:
        checkliste = rel(root, checkliste_schreiben(path, ein, p["checkliste"], anschluss, heute,
                                                    "Noch von Hand in der Zeiterfassung"))
    return {"vorgang": path.name, "anschluss": anschluss, "erledigt": ergebnis["erledigt"],
            "projekt_id": ergebnis["projekt_id"], "ergebnis": rel(root, path / ERGEBNIS),
            "checkliste": checkliste, "offen": p["checkliste"]}


class Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message):
        raise Fail(f"usage: {message}")


def main(argv: list[str] | None = None) -> int:
    parser = Parser(prog="zeiterfassung.py")
    parser.add_argument("--root", default=".", help="working folder (default: current folder)")
    sub = parser.add_subparsers(dest="cmd", required=True, parser_class=Parser)
    sub.add_parser("zugang")
    p = sub.add_parser("plan")
    p.add_argument("vorgang")
    p.add_argument("--datum")
    p = sub.add_parser("anlegen")
    p.add_argument("vorgang")
    p.add_argument("--plan", required=True)
    p.add_argument("--datum")
    try:
        a = parser.parse_args(argv)
        out = {"ok": True, **{"zugang": zugang, "plan": plan, "anlegen": anlegen}[a.cmd](Path(a.root).resolve(), a)}
        code = 0
    except (Fail, vorgang.Fail, einrichtung.Fail) as e:
        out, code = {"ok": False, "error": str(e)}, 1
    except Exception as e:  # noqa: BLE001 - every answer is JSON, also an unexpected one
        out, code = {"ok": False, "error": f"{type(e).__name__}"}, 1  # no message: it might carry the token
    print(json.dumps(out, ensure_ascii=False, default=str))
    return code


if __name__ == "__main__":
    sys.exit(main())
