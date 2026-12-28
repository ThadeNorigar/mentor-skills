"""Regelstand beim Sitzungsstart, nur Standardbibliothek (mentor-skills-q62.22, Spec Leitplanken Story 20).

Liegt neben dem Hook und liest `selbsttest.json` und `regeln.json` aus dem Paket. Aufgerufen vom Hook
`SessionStart` (Claude Code, Codex) und vom OpenCode-Plugin:

    python3 /etc/claude-code/mentor-skills-guardrails/regelstand.py --agent claude-code|codex|opencode [--still]

Prüft offline, ob die Hook-Dateien und die Dateien des Agenten am Zielpfad zum Paket passen (Prüfsummen), und
mit Gateway im Paket, ob das Gateway dieselbe Paketkennung nennt (`/v1/model/info` mit dem Schlüssel der Person,
Feld `leitplanken_paket` in `model_info`, Zeitlimit FRIST). Läuft das Gateway auf diesem Rechner (Einzelplatz) und
antwortet nicht, sagt die Meldung, wie man es startet. Meldet, sperrt nie: Exit immer 0.

Ausgabe nur, wenn es etwas zu melden gibt. Claude Code und Codex: JSON mit `systemMessage` für die Person und,
nur bei veraltetem Stand, `hookSpecificOutput.additionalContext` für das Modell (kein Agent sagt dem Hook, ob
eine Oberfläche dranhängt; ohne sie erfährt die Person es nur über das Modell). OpenCode: JSON
`{"regelstand", "meldung", "kontext"}` für das Plugin. Formate: docs/research/2026-12-25-sessionstart-regelstand.md.

Eine Zeile je Lauf in `regelstand.jsonl` neben dem Protokoll des Hooks (ohne `--still`): wer, wann, Rechner,
Agent, Regelstand (aktuell, veraltet, ungeprueft), Grund, Kennung; nie der Schlüssel. `--wurzel` setzt die
Systempfade unter einen anderen Ordner (für Tests).
"""

from __future__ import annotations

import argparse
import datetime as dt
import getpass
import hashlib
import json
import os
import socket
import sys
import urllib.error
import urllib.request
from pathlib import Path

HIER = Path(__file__).resolve().parent
FRIST = 3  # Sekunden; Codex wartet mit dem ersten Zug auf diesen Hook
SCHLUESSEL = ".config/ki-gateway/schluessel"
KENNUNG_FELD = "leitplanken_paket"  # wie compiler.KENNUNG_FELD
AKTUELL, VERALTET, UNGEPRUEFT = "aktuell", "veraltet", "ungeprueft"
IT = "Melde das der IT; sie spielt das aktuelle Paket ein."
# Einzelplatz (q62.23): Das Gateway läuft auf diesem Rechner; ohne es antwortet kein Modell.
LOKAL_AUS = ("Leitplanken: Regelstand nicht geprüft, das Gateway auf diesem Rechner läuft nicht. Starte es im Ordner "
             "des Gateways mit: docker compose up -d")
KONTEXT = ("Hinweis der Leitplanken: Die Regeln auf diesem Rechner sind veraltet. Sag das der Person einmal zu "
           "Beginn deiner nächsten Antwort, damit sie die IT informiert.")


def _summe(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def abweichende_dateien(stand: dict, agent: str, wurzel: Path) -> list[str]:
    """Namen der Dateien, die fehlen oder vom Paket abweichen: Hook-Dateien und die des Agenten am Zielpfad."""
    falsch = [name for name, summe in stand["hook"].items()
              if not (HIER / name).is_file() or _summe(HIER / name) != summe]
    for d in stand["dateien"].values():
        ort = wurzel / d["ziel"].lstrip("/")
        if d["agent"] == agent and (not ort.is_file() or _summe(ort) != d["sha256"]):
            falsch.append(d["ziel"])
    return falsch


def kennungen_im_gateway(adresse: str, schluessel: str) -> set[str]:
    """Paketkennungen aus model_info aller Modelle, die der Schlüssel sieht. Wirft bei jedem Netzfehler."""
    anfrage = urllib.request.Request(f"{adresse}/v1/model/info", headers={"Authorization": f"Bearer {schluessel}"})
    with urllib.request.urlopen(anfrage, timeout=FRIST) as antwort:
        daten = json.loads(antwort.read().decode())
    return {m["model_info"][KENNUNG_FELD] for m in daten.get("data", [])
            if isinstance(m.get("model_info"), dict) and isinstance(m["model_info"].get(KENNUNG_FELD), str)}


def pruefe(agent: str, wurzel: Path) -> dict:
    """{regelstand, grund, meldung, kennung}; meldung ist None, wenn alles aktuell ist."""
    stand = json.loads((HIER / "selbsttest.json").read_text(encoding="utf-8"))
    kennung = stand["kennung"]
    if falsch := abweichende_dateien(stand, agent, wurzel):
        return {"regelstand": VERALTET, "grund": "dateien", "kennung": kennung,
                "meldung": f"Leitplanken: Das Regelpaket auf diesem Rechner ist veraltet oder verändert "
                           f"({', '.join(falsch)} passt nicht zum Paket). {IT}"}
    gateway = stand.get("gateway")
    if not gateway:
        return {"regelstand": AKTUELL, "grund": "offline", "kennung": kennung, "meldung": None}
    try:
        schluessel = (Path.home() / SCHLUESSEL).read_text(encoding="utf-8").strip()
    except OSError:
        schluessel = ""
    if not schluessel:
        return {"regelstand": UNGEPRUEFT, "grund": "schluessel-fehlt", "kennung": kennung,
                "meldung": f"Leitplanken: Regelstand nicht geprüft, der Schlüssel für das Gateway (~/{SCHLUESSEL}) "
                           "fehlt."}
    try:
        fern = kennungen_im_gateway(gateway["adresse"], schluessel)
    except urllib.error.HTTPError as fehler:  # erreichbar, aber abgewiesen: 401 heißt meist Schlüssel ungültig
        return {"regelstand": UNGEPRUEFT, "grund": f"gateway-antwortet-{fehler.code}", "kennung": kennung,
                "meldung": f"Leitplanken: Regelstand nicht geprüft, das Gateway antwortet mit Fehler {fehler.code}"
                           f"{' (Schlüssel ungültig oder gesperrt)' if fehler.code in (401, 403) else ''}."}
    except (OSError, ValueError, urllib.error.URLError):  # auch Zeitüberschreitung
        return {"regelstand": UNGEPRUEFT, "grund": "gateway-nicht-erreichbar", "kennung": kennung,
                "meldung": LOKAL_AUS if gateway.get("lokal") else
                "Leitplanken: Regelstand nicht geprüft, das Gateway ist nicht erreichbar."}
    if kennung in fern:
        return {"regelstand": AKTUELL, "grund": "gateway", "kennung": kennung, "meldung": None}
    gateway_stand = ", ".join(sorted(fern)) or "keine Kennung"
    return {"regelstand": VERALTET, "grund": "gateway", "kennung": kennung,
            "meldung": f"Leitplanken: Die Regeln auf diesem Rechner sind veraltet oder weichen vom Gateway ab "
                       f"(Paket {kennung}, Gateway {gateway_stand}). {IT}"}


def protokolliere(agent: str, ergebnis: dict) -> None:
    """Eine Zeile in regelstand.jsonl neben dem Protokoll des Hooks. Ein Fehler hier ändert nichts."""
    try:
        regeln = json.loads((HIER / "regeln.json").read_text(encoding="utf-8"))
        ziel = Path(os.path.expanduser(regeln["protokoll"])).with_name("regelstand.jsonl")
        ziel.parent.mkdir(parents=True, exist_ok=True)
        zeit = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        with ziel.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"zeit": zeit, "wer": getpass.getuser(), "rechner": socket.gethostname(),
                                "agent": agent, "regelstand": ergebnis["regelstand"], "grund": ergebnis["grund"],
                                "kennung": ergebnis.get("kennung")}, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001 - das Protokoll darf die Meldung nicht kippen
        pass


def ausgabe(agent: str, ergebnis: dict) -> dict | None:
    kontext = KONTEXT if ergebnis["regelstand"] == VERALTET else None
    if agent == "opencode":
        return {"regelstand": ergebnis["regelstand"], "meldung": ergebnis["meldung"], "kontext": kontext}
    if not ergebnis["meldung"]:
        return None
    antwort = {"systemMessage": ergebnis["meldung"]}
    if kontext:
        antwort["hookSpecificOutput"] = {"hookEventName": "SessionStart", "additionalContext": kontext}
    return antwort


def main(argv: list[str] | None = None) -> int:
    agent, still = "unbekannt", False
    try:
        p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
        p.add_argument("--agent", choices=("claude-code", "codex", "opencode"), required=True)
        p.add_argument("--still", action="store_true", help="nichts protokollieren (zweiter Aufruf, OpenCode-Oberfläche)")
        p.add_argument("--wurzel", type=Path, default=Path("/"))
        args = p.parse_args(argv)
        agent, still = args.agent, args.still
        try:
            sys.stdin.read()  # die Eingabe des Agenten (source, Sitzung) entscheidet nichts
        except (OSError, ValueError):
            pass
        ergebnis = pruefe(agent, args.wurzel)
    except BaseException as fehler:  # noqa: BLE001 - melden, nie sperren
        if isinstance(fehler, KeyboardInterrupt):
            return 0
        ergebnis = {"regelstand": UNGEPRUEFT, "grund": "fehler", "kennung": None,
                    "meldung": f"Leitplanken: Regelstand nicht prüfbar ({type(fehler).__name__}). {IT}"}
    try:
        if not still:
            protokolliere(agent, ergebnis)
        if (antwort := ausgabe(agent, ergebnis)) is not None:
            print(json.dumps(antwort, ensure_ascii=False), flush=True)
    except BaseException:  # noqa: BLE001 - etwa stdout geschlossen: melden geht nicht, sperren nie
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
