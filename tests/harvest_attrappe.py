"""Attrappe der Harvest-REST-API v2 für die Tests von backoffice/zeiterfassung.py (mentor-skills-83b.12).

Ein HTTP-Server auf 127.0.0.1 mit Zustand im Speicher: Kunden, Projekte, Personen, Aufgaben und ihre
Zuweisungen. Er prüft, was Harvest verlangt (Bearer-Token, `Harvest-Account-Id`, `User-Agent`), blättert
mit `links.next` in Seiten zu `SEITE` Einträgen und protokolliert jede Anfrage in `anfragen`. Formen nach
der Doku (docs/research/2026-12-25-zeiterfassung.md); ein echtes Konto gab es nicht. Alles erfunden.
"""

from __future__ import annotations

import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOKEN = "pat-attrappe-0123456789abcdef"
KONTO = "424242"
SEITE = 2


class Attrappe:
    def __init__(self):
        self.rollen = ["administrator"]
        self.daten = {"clients": [], "projects": [], "tasks": [], "users": [
            {"id": 501, "email": "mara@feldahorn-beratung.example", "is_active": True},
            {"id": 502, "email": "tom.esche@feldahorn-beratung.example", "is_active": True},
            {"id": 503, "email": "alt@feldahorn-beratung.example", "is_active": False},
        ]}
        self.user_assignments: dict[int, list[dict]] = {}
        self.task_assignments: dict[int, list[dict]] = {}
        self.anfragen: list[dict] = []
        self.fehler: dict[tuple[str, str], tuple[int, dict]] = {}  # (Methode, Pfad) -> (Code, Body), einmal
        self.naechste_id = 1000
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        self._thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()

    def schreibende(self) -> list[tuple[str, str]]:
        return [(a["methode"], a["pfad"]) for a in self.anfragen if a["methode"] != "GET"]

    def neue_id(self) -> int:
        self.naechste_id += 1
        return self.naechste_id

    def kunde(self, name: str) -> dict:
        c = {"id": self.neue_id(), "name": name, "is_active": True}
        self.daten["clients"].append(c)
        return c

    def aufgabe(self, name: str) -> dict:
        t = {"id": self.neue_id(), "name": name, "is_active": True}
        self.daten["tasks"].append(t)
        return t

    def _handler(self):
        attrappe = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _antwort(self, code: int, body: dict, kopf: dict | None = None):
                roh = json.dumps(body).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(roh)))
                for k, v in (kopf or {}).items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(roh)

            def _bearbeiten(self, methode: str):
                teile = urllib.parse.urlsplit(self.path)
                query = dict(urllib.parse.parse_qsl(teile.query))
                laenge = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(laenge)) if laenge else None
                attrappe.anfragen.append({"methode": methode, "pfad": teile.path, "query": query, "body": body,
                                          "kopf": dict(self.headers)})
                if not self.headers.get("User-Agent"):
                    return self._antwort(400, {"error": "user_agent_required"})
                if self.headers.get("Authorization") != f"Bearer {TOKEN}" or \
                        self.headers.get("Harvest-Account-Id") != KONTO:
                    return self._antwort(401, {"error": "invalid_token",
                                               "error_description": "The access token provided is invalid"})
                fehler = attrappe.fehler.pop((methode, teile.path), None)
                if fehler:
                    kopf = {"Retry-After": "1"} if fehler[0] == 429 else None
                    if fehler[0] in (301, 302, 307, 308):
                        kopf = {"Location": fehler[1]["location"]}
                    return self._antwort(fehler[0], fehler[1], kopf)
                code, antwort = attrappe._route(methode, teile.path, query, body)
                return self._antwort(code, antwort)

            def do_GET(self):
                self._bearbeiten("GET")

            def do_POST(self):
                self._bearbeiten("POST")

        return Handler

    def _liste(self, feld: str, eintraege: list[dict], pfad: str, query: dict):
        seite = int(query.get("page", 1))
        stueck = eintraege[(seite - 1) * SEITE: seite * SEITE]
        weiter = None
        if seite * SEITE < len(eintraege):
            q = dict(query, page=str(seite + 1))
            weiter = f"{self.url}{pfad}?{urllib.parse.urlencode(q)}"
        return 200, {feld: stueck, "per_page": SEITE, "page": seite, "links": {"next": weiter}}

    def _route(self, methode: str, pfad: str, query: dict, body: dict | None):
        teile = pfad.strip("/").split("/")
        if teile[0] != "v2":
            return 404, {"message": "not found"}
        rest = teile[1:]
        if methode == "GET" and rest == ["users", "me"]:
            return 200, {"id": 501, "email": "mara@feldahorn-beratung.example", "access_roles": self.rollen}
        if methode == "GET" and len(rest) == 1 and rest[0] in self.daten:
            eintraege = self.daten[rest[0]]
            if rest[0] == "projects" and "client_id" in query:
                eintraege = [p for p in eintraege if str(p["client"]["id"]) == query["client_id"]]
            return self._liste(rest[0], eintraege, pfad, query)
        if methode == "POST" and rest in (["clients"], ["tasks"]):
            if not (body or {}).get("name"):
                return 422, {"message": "Name can't be blank"}
            neu = self.kunde(body["name"]) if rest == ["clients"] else self.aufgabe(body["name"])
            return 201, neu
        if methode == "POST" and rest == ["projects"]:
            fehlt = [k for k in ("client_id", "name", "is_billable", "bill_by", "budget_by") if k not in body]
            if fehlt:
                return 422, {"message": f"missing {', '.join(fehlt)}"}
            client = next((c for c in self.daten["clients"] if c["id"] == body["client_id"]), None)
            if not client:
                return 422, {"message": "Client must exist"}
            p = {"id": self.neue_id(), **body, "client": {"id": client["id"], "name": client["name"]}}
            p.pop("client_id")
            self.daten["projects"].append(p)
            return 201, p
        if len(rest) == 3 and rest[0] == "projects" and rest[2] in ("user_assignments", "task_assignments"):
            pid = int(rest[1])
            if not any(p["id"] == pid for p in self.daten["projects"]):
                return 404, {"message": "project not found"}
            tabelle = self.user_assignments if rest[2] == "user_assignments" else self.task_assignments
            if methode == "GET":
                return self._liste(rest[2], tabelle.get(pid, []), pfad, query)
            if rest[2] == "user_assignments":
                eintrag = {"id": self.neue_id(), "user": {"id": body["user_id"]}}
            else:
                eintrag = {"id": self.neue_id(), "task": {"id": body["task_id"]}}
            tabelle.setdefault(pid, []).append(eintrag)
            return 201, eintrag
        return 404, {"message": "not found"}
