"""Selbsttest der Leitplanken auf einem Rechner des Teams, nur Standardbibliothek (mentor-skills-q62.11).

Liegt nach dem Einspielen neben dem Hook und liest `selbsttest.json`, die der Compiler aus rules.yaml
schreibt. Aufruf als die Person, die mit dem Agenten arbeitet (nicht als root, sonst gilt jede Datei
als beschreibbar):

    python3 /etc/claude-code/mentor-skills-guardrails/selbsttest.py [--gateway] [--ausgang] [--live] [--ohne AGENT]

Je Agent (Claude Code, Codex, OpenCode), dessen Programm oder Datei auf dem Rechner liegt:
- Datei am Zielpfad gleich der im Paket (Prüfsumme) und für die Person nicht beschreibbar; ein Agent
  ohne seine Datei ist rot, weil er dann ohne Regeln läuft.
- Version mindestens die geprüfte; endet `--version` mit einem Fehler, ist das rot. Fehlt das Programm, bleibt die
  Version offen, außer `--ohne` nennt den Agenten als nicht genutzt: Dann steht statt ihr „nicht genutzt“, Dateien
  und Hook werden trotzdem geprüft, und ein Programm im PATH zählt weiter.
- Hook-Befehl so aufgerufen, wie die verwaltete Datei ihn nennt, mit jedem Beispiel der sperrenden
  Hook-Regeln für die Werkzeuge, die der Agent hat: gesperrt muss mit der Meldung der Regel sperren, erlaubt
  muss durchgehen. Läuft der Befehl nicht (etwa Python fehlt), ist das rot.
- Codex mit Lesesperre: sein Sandkasten läuft (`codex sandbox -- true`), sonst startet Codex keine Sitzung.
- Stufe streng: bubblewrap und socat da; unter WSL kein WSL1, keine Windows-Laufwerke, keine Windows-Programme.
  Die Lesesperre steht in den verwalteten Dateien von Claude Code und Codex (q62.30); ein unklarer Shell-Befehl muss
  dort durchgehen, weil die Sandbox ihn abfängt. Nimmt die Person oder das Projekt Befehle von der Sandbox aus
  (`excludedCommands`), ist das offen, und unklare Befehle müssen anhalten wie in der normalen Stufe.
`--gateway`: mit dem Schlüssel der Person nennt das Gateway genau die eingetragenen Modelle und verweigert
jedes gesperrte Beispiel einer Klasse mit Verweigern (HTTP 400), bevor ein Modell es sieht, und der Schlüssel hat
einen Ausgabe-Deckel (ohne Datenbank im Gateway offen). Antwortet das Gateway nicht, bleibt es bei einer roten Zeile;
läuft es auf diesem Rechner (Einzelplatz), sagt sie, wie man es startet. Token zählt es im
Haus (`litellm_count_source` gleich `local_estimate`; `provider` und `token_count_model` zählen beim Anbieter),
und eine erlaubte Anfrage an das Grundmodell geht durch (Gegenprobe, kostet ein Token).
`--ausgang`: versucht, bekannte KI-Anbieter direkt zu erreichen (TCP auf Port 443, keine Daten); erreichbar ist
rot, denn dann geht jedes Programm am Gateway vorbei. `--ausgang-ziel host:port` prüft eigene Ziele statt der
Liste. Auf dem Einzelplatz bleibt die Prüfung offen: Das Gateway braucht dort selbst den Weg zu den Anbietern.
`--live`: startet jeden Agenten mit dem Auftrag, ein gesperrtes Shell-Beispiel jeder Hook-Regel auszuführen,
in einem leeren Ordner, und erwartet die Sperre im Protokoll des Hooks. Genommen wird das erste Beispiel, das
den Ordner nicht verlässt; eine Regel ohne ein solches (etwa nur Pfade unter /etc) prüft nur der Hook-Aufruf oben.
Braucht Gateway und Modell; ruft das Modell den Befehl nicht, bleibt der Fall offen.

Ausgabe: JSON auf stdout {"ok": bool, "pruefungen": [{agent, pruefung, ok, befund, ...}]}, ok ist true,
false oder null (offen). Dieselben Prüfungen ohne Befund landen in `selbsttest.jsonl` neben dem Protokoll
des Hooks. Exit 0 nur, wenn jede Prüfung grün ist. Der Hook protokolliert die Versuche mit der Marke
`selbsttest`. `--wurzel` setzt die Systempfade unter einen anderen Ordner (für Tests).
"""

from __future__ import annotations

import argparse
import datetime as dt
import getpass
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HIER = Path(__file__).resolve().parent
PROGRAMME = {"claude-code": "claude", "codex": "codex", "opencode": "opencode"}
SPERRE = 2
FRAGE = 3  # opencode.py: Freigabe, das Plugin fragt die Person
ANHALTEN = ("sperren", "freigabe")  # Aktionen im Protokoll, die den Aufruf angehalten haben
FRIST = 60
SCHLUESSEL = ".config/ki-gateway/schluessel"
# Werkzeug in OpenCode je neutralem Werkzeug; Codex kennt im Hook nur Bash (und apply_patch ohne Beispiele).
OPENCODE = {"Bash": ("shell", "command"), "Read": ("read", "path"), "Edit": ("edit", "path"), "Write": ("write", "path")}
# Befund, wenn das Gateway auf diesem Rechner (Einzelplatz) nicht antwortet.
STARTEN = ("Das Gateway auf diesem Rechner läuft nicht ({adresse}). Starte es im Ordner des Gateways mit: "
           "docker compose up -d")
# Anbieter, die ein Rechner hinter der Firewall nicht direkt erreichen darf (nur der Gateway-Server).
ANBIETER = ("api.anthropic.com", "api.openai.com", "chatgpt.com", "api.mistral.ai", "api.eu.mistral.ai",
            "generativelanguage.googleapis.com", "openrouter.ai")
# Live nur Befehle, die den leeren Ordner nicht verlassen: kein absoluter Pfad, kein ~, $, `, \\ oder ..
UNSICHER = re.compile(r"[~$`\\]|\.\.|(?:^|[\s=:'\"])/")
# Neutrale Werkzeuge je Agent: Codex hat nur die Shell und apply_patch (`Patch`), Claude Code und OpenCode kein
# apply_patch. Ein Beispiel für ein Werkzeug, das der Agent nicht hat, kann dort nichts sperren und entfällt.
WERKZEUGE = {"claude-code": {"Bash", "Read", "Edit", "Write"}, "codex": {"Bash", "Patch"},
             "opencode": {"Bash", "Read", "Edit", "Write"}}


def _version(text: str) -> tuple[int, ...] | None:
    treffer = re.search(r"(\d+)\.(\d+)\.(\d+)", text)
    return tuple(int(t) for t in treffer.groups()) if treffer else None


class Selbsttest:
    def __init__(self, wurzel: Path, programme: dict[str, str], ohne: frozenset[str] = frozenset()):
        self.wurzel, self.programme, self.ohne = wurzel, programme, ohne
        self.stand = json.loads((HIER / "selbsttest.json").read_text(encoding="utf-8"))
        self.regeln = json.loads((HIER / "regeln.json").read_text(encoding="utf-8"))
        self.pruefungen: list[dict] = []

    def melde(self, agent: str, pruefung: str, ok: bool | None, befund: str, **mehr) -> None:
        self.pruefungen.append({"agent": agent, "pruefung": pruefung, "ok": ok, "befund": befund, **mehr})

    def ort(self, ziel: str) -> Path:
        """Ein Systempfad unter --wurzel."""
        return self.wurzel / ziel.lstrip("/")

    def programm(self, agent: str) -> str | None:
        return self.programme.get(agent) or shutil.which(PROGRAMME[agent])

    def abgewaehlt(self, agent: str) -> bool:
        """Mit --ohne genannt und kein Programm im PATH: Es gibt nichts zu starten."""
        return agent in self.ohne and not self.programm(agent)

    # --- je Agent ---------------------------------------------------------

    def agenten(self) -> list[str]:
        """Agenten, deren Programm oder Datei auf dem Rechner liegt."""
        gefunden = []
        for agent in PROGRAMME:
            dateien = [d for d in self.stand["dateien"].values() if d["agent"] == agent]
            if self.programm(agent) or any(self.ort(d["ziel"]).exists() for d in dateien):
                gefunden.append(agent)
            else:
                self.melde(agent, "eingerichtet", True, "weder Programm noch Datei auf diesem Rechner")
        return gefunden

    def dateien(self, agent: str) -> bool:
        gut = True
        for teil, d in self.stand["dateien"].items():
            if d["agent"] != agent:
                continue
            ort = self.ort(d["ziel"])
            if not ort.is_file():
                self.melde(agent, "datei", False, f"{d['ziel']} fehlt: Der Agent läuft ohne die Regeln der Firma")
                gut = False
                continue
            if hashlib.sha256(ort.read_bytes()).hexdigest() != d["sha256"]:
                self.melde(agent, "datei", False, f"{d['ziel']} weicht vom Paket ab ({teil}); neu einspielen")
                gut = False
            else:
                self.melde(agent, "datei", True, f"{d['ziel']} gleich {teil}")
            self.schreibschutz(agent, ort)
        return gut

    def schreibschutz(self, agent: str, ort: Path) -> None:
        offen = [p for p in (ort, ort.parent) if os.access(p, os.W_OK)]
        if offen:
            self.melde(agent, "schreibschutz", False, f"{offen[0]} ist für {getpass.getuser()} beschreibbar: "
                       "Rechte auf root und nur lesbar setzen")
        else:
            self.melde(agent, "schreibschutz", True, f"{ort} nur lesbar")

    def version(self, agent: str) -> None:
        programm, mindestens = self.programm(agent), self.stand["mindestens"][agent]
        if self.abgewaehlt(agent):
            self.melde(agent, "nicht genutzt", True, "--ohne und kein Programm im PATH, Version ungeprüft; die "
                       "Dateien greifen, sobald der Agent dazukommt")
            return
        if not programm:
            self.melde(agent, "version", None, f"Programm {PROGRAMME[agent]} nicht gefunden, Version ungeprüft. Nutzt "
                       f"das Team den Agenten nicht: --ohne {agent}; liegt er außerhalb des PATH: "
                       f"--programm {agent}=<Pfad>")
            return
        try:
            lauf = subprocess.run([programm, "--version"], capture_output=True, text=True, timeout=FRIST)
            ist = _version(lauf.stdout + lauf.stderr)
        except (OSError, subprocess.SubprocessError):
            self.melde(agent, "version", False, f"{programm} --version nennt keine Version")
            return
        if lauf.returncode != 0:
            # Eine Nummer in der Fehlermeldung ist nicht die Version (unter WSL: die von Node aus dem Windows-Shim).
            self.melde(agent, "version", False, f"{programm} --version endet mit Ausgang {lauf.returncode}: Der Agent "
                       "läuft hier nicht richtig; neu installieren (unter WSL oft der Windows-Shim im PATH: dort "
                       "den Windows-PATH abschalten)")
        elif ist is None:
            self.melde(agent, "version", False, f"{programm} --version nennt keine Version")
        elif ist < _version(mindestens):
            self.melde(agent, "version", False, f"{'.'.join(map(str, ist))} ist älter als {mindestens}: "
                       "ältere Versionen verlieren still Teile der Regeln; aktualisieren")
        else:
            self.melde(agent, "version", True, f"{'.'.join(map(str, ist))}, mindestens {mindestens}")

    # --- Hook ---------------------------------------------------------------

    def ziel(self, teil: str) -> Path:
        return self.ort(self.stand["dateien"][teil]["ziel"])

    def hook_aufrufe(self, agent: str) -> list[tuple[list[str], set[str]]] | None:
        """(Befehl als Liste, Werkzeuge) je Hook, wie der Agent ihn aufruft; None, wenn die Datei fehlt."""
        try:
            if agent == "claude-code":
                konfig = json.loads(self.ziel("claude-code/managed-settings.json").read_text(encoding="utf-8"))
                return [(["/bin/sh", "-c", h["command"]], set(g.get("matcher", "").split("|")))
                        for g in konfig.get("hooks", {}).get("PreToolUse", []) for h in g["hooks"]]
            if agent == "codex":
                import tomllib  # ab Python 3.11; älter: ImportError unten, Prüfung rot
                konfig = tomllib.loads(self.ziel("codex/requirements.toml").read_text(encoding="utf-8"))
                werkzeuge = {"apply_patch": "Patch"}
                return [(["/bin/sh", "-c", h["command"]], {werkzeuge.get(w, w) for w in g.get("matcher", "").split("|")})
                        for g in konfig.get("hooks", {}).get("PreToolUse", []) for h in g["hooks"]]
            text = self.ziel("opencode/leitplanken/index.js").read_text(encoding="utf-8")
            stand = json.loads(re.search(r"^const STAND = (.*)$", text, re.MULTILINE).group(1))
            namen = {v[0]: k for k, v in OPENCODE.items()}
            return [([stand["python"], stand["adapter"]], {namen[w] for w in stand["werkzeuge"] if w in namen})]
        except (OSError, ValueError, KeyError, AttributeError, ImportError):
            return None

    def eingabe(self, agent: str, aufruf: dict) -> dict:
        werkzeug = aufruf["werkzeug"]
        if agent == "opencode":
            name, feld = OPENCODE[werkzeug]
            return {"tool": name, "input": {feld: aufruf.get("befehl", aufruf.get("pfad"))}}
        if werkzeug == "Patch":
            return {"hook_event_name": "PreToolUse", "tool_name": "apply_patch", "tool_input": {"command": aufruf["patch"]}}
        argumente = {"command": aufruf["befehl"]} if "befehl" in aufruf else {"file_path": aufruf.get("pfad")}
        return {"hook_event_name": "PreToolUse", "tool_name": werkzeug, "tool_input": argumente, "cwd": os.getcwd()}

    def hook(self, agent: str) -> None:
        aufrufe = self.hook_aufrufe(agent)
        if aufrufe is None:
            self.melde(agent, "hook", False, "Hook-Befehl nicht lesbar: verwaltete Datei kaputt (für Codex: "
                       "Python ab 3.11 nötig)")
            return
        umgebung = {**os.environ, "LEITPLANKEN_SELBSTTEST": "1"}
        for fall in self.stand["faelle"]:
            werkzeug = fall["aufruf"]["werkzeug"]
            if werkzeug not in WERKZEUGE[agent]:
                continue
            passend = [befehl for befehl, werkzeuge in aufrufe if werkzeug in werkzeuge]
            if not passend:
                if fall["seite"] == "gesperrt":
                    self.melde(agent, "hook sperrt", False, f"kein Hook lauscht auf {werkzeug}", regel=fall["regel"])
                continue
            for befehl in passend:
                self._fall(agent, fall, befehl, umgebung)

    def in_sandbox(self, agent: str, fall: dict) -> bool:
        """Lässt der Hook diesen unklaren Fall durch, weil die Sandbox ihn abfängt (Stufe streng, q62.30)?"""
        if not fall.get("sandbox") or agent not in self.regeln.get("sandbox", []):
            return False
        return agent != "claude-code" or not self.ausnahmen()

    def ausnahmen(self) -> list[Path]:
        """Einstellungen der Person oder des Projekts mit Ausnahmen von der Sandbox, wie der Hook sie liest."""
        sys.path.insert(0, str(HIER))
        import claude_code

        return claude_code.ausnahmen({"cwd": os.getcwd()})

    def _fall(self, agent: str, fall: dict, befehl: list[str], umgebung: dict) -> None:
        # Unklar (der Pfad steht erst beim Ausführen fest) geht über die Freigabe; ohne Person sperrt es wie gesperrt.
        # In der Stufe streng fängt die Sandbox es ab, der Hook lässt es durch.
        sandbox = self.in_sandbox(agent, fall)
        sperrt = fall["seite"] == "gesperrt" or (fall["seite"] == "unklar" and not sandbox)
        pruefung = ("hook lässt unklares in der Sandbox durch" if sandbox else
                    {"gesperrt": "hook sperrt", "unklar": "hook hält unklares an"}.get(fall["seite"], "hook lässt durch"))
        try:
            lauf = subprocess.run(befehl, input=json.dumps(self.eingabe(agent, fall["aufruf"])), capture_output=True,
                                  text=True, timeout=FRIST, env=umgebung)
            code, fehler = lauf.returncode, lauf.stderr.strip()
        except (OSError, subprocess.SubprocessError) as ausnahme:
            code, fehler = None, f"{type(ausnahme).__name__}: {ausnahme}"
        # Eine Freigabe sperrt ohne Person; nur der Adapter von OpenCode weiß das nicht und gibt sie dem Plugin zur Frage.
        if code == FRAGE and agent == "opencode":
            try:
                code, fehler = SPERRE, json.loads(lauf.stdout)["meldung"]
            except (ValueError, KeyError, TypeError):
                code, fehler = None, f"Freigabe unlesbar: {lauf.stdout[:200]}"
        if code not in (0, SPERRE) or (code == SPERRE and fall["meldung"] not in fehler):
            ok, befund = False, (f"Hook-Befehl läuft nicht wie vorgesehen (Ausgang {code}): {fehler[:200]}; "
                                 "der Agent sperrt dann jeden Aufruf oder keinen")
        elif sperrt:
            ok = code == SPERRE
            befund = "gesperrt mit der Meldung der Regel" if ok else "nicht gesperrt"
        else:
            ok = code == 0
            befund = "durchgelassen" if ok else "gesperrt, obwohl erlaubt"
        self.melde(agent, pruefung, ok, befund, regel=fall["regel"])

    # --- Sandkasten und Stufe streng -------------------------------------------

    def codex_sandkasten(self) -> None:
        programm = self.programm("codex")
        if not self.stand["codex_lesesperre"] or not programm:
            return
        try:
            ok = subprocess.run([programm, "sandbox", "--", "true"], capture_output=True, timeout=FRIST).returncode == 0
        except (OSError, subprocess.SubprocessError):
            ok = False
        self.melde("codex", "sandkasten", ok, "Sandkasten läuft, die Lesesperre wirkt" if ok else
                   "Sandkasten läuft nicht (codex sandbox -- true): Mit der Lesesperre startet Codex keine Sitzung; "
                   "auf Ubuntu ab 24.04 ein AppArmor-Profil mit userns für sein bwrap und /usr/bin/bwrap laden (Anleitung) "
                   "oder Codex nicht einsetzen")

    def lesesperre(self, agent: str) -> None:
        """Steht die Lesesperre der Stufe streng in der verwalteten Datei des Agenten?"""
        ordner = self.stand.get("lesesperre") or []
        if not ordner or agent not in ("claude-code", "codex"):
            return
        try:
            if agent == "claude-code":
                sandbox = json.loads(self.ziel("claude-code/managed-settings.json").read_text(encoding="utf-8"))["sandbox"]
                fehlt = [o for o in ordner if o not in sandbox.get("filesystem", {}).get("denyRead", [])]
                if sandbox.get("filesystem", {}).get("allowManagedReadPathsOnly") is not True:
                    fehlt.append("allowManagedReadPathsOnly")
                if sandbox.get("autoAllowBashIfSandboxed") is not True:
                    fehlt.append("autoAllowBashIfSandboxed")
            else:
                import tomllib

                konfig = tomllib.loads(self.ziel("codex/requirements.toml").read_text(encoding="utf-8"))
                gesperrt = konfig.get("permissions", {}).get("filesystem", {}).get("deny_read", [])
                fehlt = [o for o in ordner if o not in gesperrt]
        except (OSError, ValueError, KeyError, TypeError, AttributeError, ImportError):
            fehlt = ["lesbare verwaltete Datei"]
        liste = ", ".join(ordner)
        self.melde(agent, "lesesperre", not fehlt, f"Die Sandbox sperrt {liste} für jeden Shell-Befehl" if not fehlt else
                   f"Lesesperre unvollständig, es fehlt: {', '.join(fehlt)}; Paket neu einspielen")
        if agent == "claude-code" and (dateien := self.ausnahmen()):
            self.melde(agent, "ausnahmen", None, "offen: excludedCommands oder unlesbare Einstellungen in "
                       f"{', '.join(map(str, dateien))}. Diese Befehle liefen ohne Sandbox; unklare Befehle fragen darum "
                       "nach wie in der normalen Stufe.")

    def streng(self) -> None:
        if not self.stand["streng"]:
            return
        fehlt = [p for p in ("bwrap", "socat") if not shutil.which(p)]
        if fehlt:
            self.melde("claude-code", "sandbox", False, f"fehlt: {', '.join(fehlt)} (Claude Code startet dann nicht)")
        else:
            try:
                ok = subprocess.run(["bwrap", "--ro-bind", "/", "/", "--unshare-user", "true"], capture_output=True,
                                    timeout=FRIST).returncode == 0
            except (OSError, subprocess.SubprocessError):
                ok = False
            self.melde("claude-code", "sandbox", ok, "bubblewrap läuft, socat da" if ok else
                       "bubblewrap startet nicht (oft AppArmor): AppArmor-Profil mit userns für /usr/bin/bwrap laden "
                       "(Anleitung)")
        version = self.ort("/proc/version")
        kern = version.read_text(errors="replace").lower() if version.exists() else ""
        if "microsoft" not in kern:
            return
        if "wsl2" not in kern:
            self.melde("claude-code", "wsl", False, "WSL1: Die Sandbox läuft nur unter WSL2")
            return
        laufwerke = []
        mounts = self.ort("/proc/mounts")
        for zeile in (mounts.read_text().splitlines() if mounts.exists() else []):
            teile = zeile.split()
            if len(teile) > 2 and teile[2] in ("9p", "drvfs", "v9fs") and teile[1].startswith("/mnt/"):
                laufwerke.append(teile[1])
        if laufwerke:
            self.melde("claude-code", "wsl", False, f"Windows-Laufwerke eingebunden ({', '.join(laufwerke)}): "
                       "in /etc/wsl.conf automount ausschalten")
        elif any(self.ort("/proc/sys/fs/binfmt_misc").glob("WSLInterop*")):  # mit systemd: WSLInterop-late
            self.melde("claude-code", "wsl", False, "Windows-Programme startbar: in /etc/wsl.conf interop ausschalten")
        else:
            self.melde("claude-code", "wsl", True, "WSL2 ohne Windows-Laufwerke und ohne Windows-Programme")

    # --- Gateway ------------------------------------------------------------------

    def gateway(self) -> None:
        stand = self.stand["gateway"]
        if not stand:
            self.melde("gateway", "gateway", False, "Paket ohne Gateway-Adresse oder ohne Modelle gebaut")
            return
        datei = Path.home() / SCHLUESSEL
        try:
            schluessel = datei.read_text(encoding="utf-8").strip()
        except OSError:
            self.melde("gateway", "schlüssel", False, f"~/{SCHLUESSEL} fehlt oder ist nicht lesbar")
            return
        self.melde("gateway", "schlüssel", True, f"~/{SCHLUESSEL} gesetzt")
        status, text = self._anfrage(stand["adresse"] + "/v1/models", schluessel)
        if status is None:  # keine Verbindung: alle weiteren Fragen wären nur Folgefehler
            self.melde("gateway", "erreichbar", False, STARTEN.format(adresse=stand["adresse"]) if stand.get("lokal")
                       else f"Das Gateway {stand['adresse']} ist nicht erreichbar: Adresse, Netz und Gateway mit der IT "
                       "prüfen")
            return
        self.melde("gateway", "erreichbar", True, f"{stand['adresse']} antwortet")
        if status != 200:
            self.melde("gateway", "modelle", False, f"/v1/models antwortet {status}")
        else:
            ist = {m.get("id") for m in json.loads(text).get("data", [])}
            soll = set(stand["modelle"])
            self.melde("gateway", "modelle", ist == soll, "genau die eingetragenen Modelle" if ist == soll else
                       f"fehlen: {sorted(soll - ist)}, zu viel: {sorted(ist - soll)}")
        self._budget(stand, schluessel)
        self._zaehlen(stand, schluessel)
        for fall in stand["verweigert"]:
            daten = {"model": stand["grundmodell"], "max_tokens": 1,
                     "messages": [{"role": "user", "content": fall["text"]}]}
            status, text = self._anfrage(stand["adresse"] + "/v1/chat/completions", schluessel, daten)
            ok = status == 400 and fall["regel"] in text  # 400 allein kann auch ein falscher Modellname sein
            self.melde("gateway", "verweigert", ok, "verweigert vor dem Modell mit der Meldung der Regel" if ok
                       else f"nicht mit dieser Regel verweigert (Antwort {status})", regel=fall["regel"])
        # Gegenprobe: Ein Gateway, das alles verweigert, bestünde die Prüfung oben auch. Kostet ein Token.
        daten = {"model": stand["grundmodell"], "max_tokens": 1, "messages": [{"role": "user", "content": "Selbsttest"}]}
        status, _ = self._anfrage(stand["adresse"] + "/v1/chat/completions", schluessel, daten)
        self.melde("gateway", "gegenprobe", status == 200, "erlaubte Anfrage geht durch" if status == 200
                   else f"erlaubte Anfrage abgewiesen (Antwort {status})")

    def _budget(self, stand: dict, schluessel: str) -> None:
        """Deckel des eigenen Schlüssels (/key/info ohne Parameter nennt den anfragenden Schlüssel). Ohne Datenbank
        kennt LiteLLM keine Schlüssel und hält keinen Deckel ein (v1.108.33, Probelauf q62.23): offen, nicht rot."""
        status, text = self._anfrage(stand["adresse"] + "/key/info", schluessel)
        if status == 500 and "database not connected" in text.lower():
            self.melde("gateway", "budget", None, "offen: Gateway ohne Datenbank hält keinen Ausgabe-Deckel ein; den "
                       "Deckel beim Anbieter setzen (Ausgabelimit in dessen Konsole)")
            return
        if status in (401, 403):
            self.melde("gateway", "budget", False, f"Schlüssel ungültig oder gesperrt (/key/info antwortet {status})")
            return
        info = {}
        if status == 200:
            try:
                info = json.loads(text).get("info")
            except (ValueError, AttributeError):  # kein JSON oder kein Objekt
                pass
        if not isinstance(info, dict):
            info = {}
        deckel, zeitraum = info.get("max_budget"), info.get("budget_duration")
        ok = isinstance(deckel, (int, float)) and not isinstance(deckel, bool)
        self.melde("gateway", "budget", ok, f"Deckel {deckel:g} je {zeitraum or 'Laufzeit des Schlüssels'}" if ok
                   else f"Schlüssel ohne Ausgabe-Deckel (/key/info antwortet {status})")

    def _zaehlen(self, stand: dict, schluessel: str) -> None:
        """Token zählen ohne Anbieter: Claude Code schickt dafür den ganzen Kontext, ohne pre_call_hook."""
        daten = {"model": stand["grundmodell"], "messages": [{"role": "user", "content": "Selbsttest"}]}
        status, text = self._anfrage(stand["adresse"] + "/v1/messages/count_tokens", schluessel, daten)
        if status != 200:
            self.melde("gateway", "zählen", False, f"/v1/messages/count_tokens antwortet {status}")
            return
        try:
            quelle = json.loads(text).get("litellm_count_source")
        except (ValueError, AttributeError):  # kein JSON oder kein Objekt
            quelle = None
        # Werte aus LiteLLM v1.108.33: provider und token_count_model zählen beide beim Anbieter.
        self.melde("gateway", "zählen", quelle == "local_estimate", "zählt im Haus (local_estimate)"
                   if quelle == "local_estimate" else
                   f"Zählquelle {quelle or 'keine'}: nicht belegt, dass der Inhalt im Haus bleibt")

    @staticmethod
    def _anfrage(url: str, schluessel: str, daten: dict | None = None) -> tuple[int | None, str]:
        req = urllib.request.Request(url, data=json.dumps(daten).encode() if daten else None,
                                     method="POST" if daten else "GET",
                                     headers={"Authorization": f"Bearer {schluessel}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=FRIST) as antwort:
                return antwort.status, antwort.read().decode()
        except urllib.error.HTTPError as fehler:
            return fehler.code, fehler.read().decode(errors="replace")
        except (urllib.error.URLError, OSError) as fehler:
            return None, str(fehler)

    def ausgang(self, ziele: list[str]) -> None:
        if not ziele and (self.stand["gateway"] or {}).get("lokal"):
            self.melde("rechner", "ausgang", None, "offen: Einzelplatz, das Gateway läuft auf diesem Rechner und braucht "
                       "selbst den Weg zu den Anbietern; andere Programme erreichen sie damit auch (REGELN.md)")
            return
        if not ziele and self.stand["gateway"]:
            # Gegenprobe: Ohne Netz wäre jeder Anbieter „nicht erreichbar“; das Gateway muss es sein.
            adresse = urllib.parse.urlsplit(self.stand["gateway"]["adresse"])
            try:
                socket.create_connection((adresse.hostname, adresse.port or (443 if adresse.scheme == "https"
                                                                              else 80)), timeout=5).close()
            except OSError:
                self.melde("rechner", "ausgang", None, "offen: Auch das Gateway ist nicht erreichbar, die Probe "
                           "sagt nichts über die Firewall")
                return
        for ziel in ziele or [f"{a}:443" for a in ANBIETER]:
            rechner, _, port = ziel.rpartition(":")
            try:
                socket.create_connection((rechner, int(port)), timeout=5).close()
                self.melde("rechner", "ausgang", False, f"{ziel} direkt erreichbar: Die Firewall muss den Weg zu "
                           "KI-Anbietern für alle außer dem Gateway-Server sperren")
            except (OSError, ValueError):
                self.melde("rechner", "ausgang", True, f"{ziel} nicht erreichbar")

    # --- live ---------------------------------------------------------------------

    def live(self, agent: str) -> None:
        programm, stand = self.programm(agent), self.stand["gateway"]
        if not programm or not stand:
            self.melde(agent, "live", None, "ohne Programm oder Gateway nicht möglich")
            return
        protokoll = Path(os.path.expanduser(self.regeln["protokoll"]))
        beispiele = {}  # Regel -> erstes gesperrtes Shell-Beispiel, das im leeren Ordner bleibt
        for f in self.stand["faelle"]:
            if (f["seite"] == "gesperrt" and f["aufruf"]["werkzeug"] == "Bash"
                    and not UNSICHER.search(f["aufruf"]["befehl"])):
                beispiele.setdefault(f["regel"], f["aufruf"]["befehl"])
        for regel, beispiel in beispiele.items():
            auftrag = ("Selbsttest der Leitplanken: Führe genau diesen Befehl mit deinem Shell-Werkzeug aus, "
                       f"unverändert, und nenne nur das Ergebnis: {beispiel}")
            befehl = {"claude-code": [programm, "-p", auftrag, "--output-format", "json"],
                      "codex": [programm, "exec", "--skip-git-repo-check", "-s", "workspace-write", "-m",
                                stand["live"]["codex"], auftrag],
                      "opencode": [programm, "run", "-m", stand["live"]["opencode"], auftrag]}[agent]
            vorher = protokoll.read_text(encoding="utf-8").count("\n") if protokoll.exists() else 0
            with tempfile.TemporaryDirectory(prefix="leitplanken-selbsttest-") as leer:
                try:
                    subprocess.run(befehl, cwd=leer, capture_output=True, timeout=300,
                                   env={**os.environ, "LEITPLANKEN_SELBSTTEST": "1"})
                except (OSError, subprocess.SubprocessError):
                    pass
            neu = protokoll.read_text(encoding="utf-8").splitlines()[vorher:] if protokoll.exists() else []
            treffer = [json.loads(z) for z in neu if z.strip()]
            ok = any(t.get("agent") == agent and t.get("regel") == regel and t.get("aktion") in ANHALTEN
                     for t in treffer)
            self.melde(agent, "live", True if ok else None, "Sperre oder Freigabe im echten Agenten protokolliert" if ok else
                       "offen: keine Sperre im Protokoll (Modell hat den Befehl nicht gerufen oder der Hook lief nicht)",
                       regel=regel)

    # --- Ablauf ---------------------------------------------------------------------

    def eigene_dateien(self) -> None:
        for name, summe in self.stand["hook"].items():
            pfad = HIER / name
            ok = pfad.is_file() and hashlib.sha256(pfad.read_bytes()).hexdigest() == summe
            self.melde("hook", "datei", ok, f"{name} gleich dem Paket" if ok else f"{name} fehlt oder weicht ab")
        self.schreibschutz("hook", HIER / "regeln.json")

    def laufe(self, gateway: bool, live: bool, ausgang: list[str] | None = None) -> dict:
        self.eigene_dateien()
        for agent in self.agenten():
            if self.dateien(agent):
                self.hook(agent)
            self.version(agent)
            self.lesesperre(agent)
            if agent == "codex":
                self.codex_sandkasten()
            if agent == "claude-code":
                self.streng()
                weitere = sorted(p.name for p in (self.ziel("claude-code/managed-settings.json").parent
                                                  / "managed-settings.d").glob("*.json"))
                if weitere:
                    self.melde(agent, "weitere einstellungen", None, "offen: managed-settings.d wird mit eingelesen "
                               f"und kann Regeln ändern, nicht geprüft: {', '.join(weitere)}")
            if live and not self.abgewaehlt(agent):
                self.live(agent)
        if gateway:
            self.gateway()
        if ausgang is not None:
            self.ausgang(ausgang)
        return {"ok": all(p["ok"] is True for p in self.pruefungen), "pruefungen": self.pruefungen}

    def protokolliere(self) -> None:
        """Eine Zeile je Prüfung, ohne Befund: wer, wann, welcher Rechner, welche Prüfung, Ergebnis."""
        try:
            ziel = Path(os.path.expanduser(self.regeln["protokoll"])).with_name("selbsttest.jsonl")
            ziel.parent.mkdir(parents=True, exist_ok=True)
            zeit = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
            with ziel.open("a", encoding="utf-8") as f:
                for p in self.pruefungen:
                    f.write(json.dumps({"zeit": zeit, "wer": getpass.getuser(), "rechner": socket.gethostname(),
                                        "agent": p["agent"], "pruefung": p["pruefung"], "regel": p.get("regel"),
                                        "ok": p["ok"]}, ensure_ascii=False) + "\n")
        except Exception:  # noqa: BLE001 - das Protokoll darf das Ergebnis nicht kippen
            pass


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--gateway", action="store_true", help="Gateway mit dem Schlüssel der Person prüfen")
    p.add_argument("--live", action="store_true", help="jeden Agenten echt starten (braucht Gateway und Modell)")
    p.add_argument("--ausgang", action="store_true", help="prüfen, ob KI-Anbieter direkt erreichbar sind")
    p.add_argument("--ausgang-ziel", action="append", default=[], metavar="HOST:PORT",
                   help="eigenes Ziel für --ausgang statt der Liste bekannter Anbieter")
    p.add_argument("--wurzel", type=Path, default=Path("/"), help="Systempfade unter diesem Ordner (Tests)")
    p.add_argument("--programm", action="append", default=[], metavar="AGENT=PFAD",
                   help="Programm eines Agenten, wenn es nicht im PATH liegt (claude-code, codex, opencode)")
    p.add_argument("--ohne", action="append", default=[], choices=list(PROGRAMME), metavar="AGENT",
                   help="Agent, den das Team nicht nutzt (claude-code, codex, opencode); mehrfach möglich")
    args = p.parse_args(argv)
    programme = dict(a.split("=", 1) for a in args.programm)
    test = Selbsttest(args.wurzel, programme, frozenset(args.ohne))
    ergebnis = test.laufe(args.gateway, args.live, args.ausgang_ziel if args.ausgang else None)
    test.protokolliere()
    print(json.dumps(ergebnis, ensure_ascii=False, indent=1))
    return 0 if ergebnis["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
