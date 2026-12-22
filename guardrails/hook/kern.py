"""Hook-Kern der Leitplanken: ein Tool-Aufruf rein, sperren oder durchlassen mit Meldung raus.

Nur Standardbibliothek: Die Datei läuft auf jedem Rechner des Teams ohne Installation. Der
Compiler legt sie neben `regeln.json` und den Adapter des Agenten. Fehler sperren (fail-closed);
das setzt der Adapter um, der jede Ausnahme in eine Sperre wandelt.

Ein Aufruf ist agentenneutral: {"werkzeug": "Bash", "befehl": "..."} oder
{"werkzeug": "Read", "pfad": "..."}. Die Adapter übersetzen das Format ihres Agenten.
"""

from __future__ import annotations

import datetime as dt
import getpass
import json
import os
import re
import shlex
from pathlib import Path

GIT_OPTIONEN_MIT_WERT = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
HUELLEN = {"sudo", "env", "nohup", "time", "command", "exec", "nice", "xargs"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
TRENNER = re.compile(r"&&|\|\||[;|&\n]")
ZUWEISUNG = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
EINGEBETTET = re.compile(r"\$\((.*?)\)|`(.*?)`", re.DOTALL)


def _woerter(stueck: str) -> list[str] | None:
    try:
        return shlex.split(stueck, comments=False, posix=True)
    except ValueError:
        return None


def _befehle(text: str, tiefe: int = 0):
    """Liefert die einfachen Befehle eines Shell-Texts als Wortlisten, auch aus `sh -c`, `eval`,
    `$( )` und Backticks. Ein Stück, das sich nicht zerlegen lässt, kommt als None."""
    if tiefe > 4:
        yield None
        return
    for innen in EINGEBETTET.finditer(text):
        yield from _befehle(innen.group(1) or innen.group(2) or "", tiefe + 1)
    for stueck in TRENNER.split(text):
        woerter = _woerter(stueck)
        if woerter is None:
            yield None
            continue
        while woerter and (ZUWEISUNG.match(woerter[0]) or woerter[0] in HUELLEN):
            woerter = woerter[1:]
        if not woerter:
            continue
        name = os.path.basename(woerter[0])
        if name in SHELLS and "-c" in woerter[1:]:
            rest = woerter[woerter.index("-c") + 1:]
            if rest:
                yield from _befehle(rest[0], tiefe + 1)
            continue
        if name == "eval":
            yield from _befehle(" ".join(woerter[1:]), tiefe + 1)
            continue
        yield woerter


def _ist_force_push(woerter: list[str]) -> bool:
    if os.path.basename(woerter[0]) != "git":
        return False
    rest = woerter[1:]
    while rest and rest[0].startswith("-"):
        rest = rest[2:] if rest[0] in GIT_OPTIONEN_MIT_WERT else rest[1:]
    if not rest or rest[0] != "push":
        return False
    for wort in rest[1:]:
        if wort in ("--force", "--mirror") or wort.startswith("--force-with-lease"):
            return True
        if re.fullmatch(r"-[A-Za-z]*f[A-Za-z]*", wort):
            return True
        if wort.startswith("+") and len(wort) > 1:
            return True
    return False


def force_push(aufruf: dict) -> bool:
    """Wahr bei einem git push, der die Historie der Gegenstelle überschreiben kann."""
    if aufruf.get("werkzeug") != "Bash":
        return False
    befehl = aufruf.get("befehl") or ""
    for woerter in _befehle(befehl):
        if woerter is None:
            # Nicht zerlegbar: sperren, sobald der Text nach git push mit Force aussieht.
            if re.search(r"\bgit\b.*\bpush\b.*(--force|--mirror|\s-[A-Za-z]*f|\s\+\S)", befehl, re.DOTALL):
                return True
            continue
        if _ist_force_push(woerter):
            return True
    return False


# Bibliothek der Prüfungen: Name in rules.yaml (Feld `pruefung`) -> Funktion und Werkzeuge,
# auf die der Hook des Agenten lauschen muss.
PRUEFUNGEN = {
    "force-push": {"pruefe": force_push, "werkzeuge": ["Bash"]},
}


def entscheide(aufruf: dict, regeln: list[dict]) -> dict:
    """Prüft einen Aufruf gegen die Hook-Regeln aus regeln.json.

    Ergebnis: {"sperren": bool, "meldung": str, "treffer": [{"regel", "aktion"}]}. Eine Regel mit
    aktion `sperren` sperrt; `protokollieren` lässt durch und meldet nur den Treffer.
    """
    treffer = []
    for regel in regeln:
        pruefung = PRUEFUNGEN.get(regel["pruefung"])
        if pruefung is None:
            raise ValueError(f"unbekannte Prüfung {regel['pruefung']!r}")
        if pruefung["pruefe"](aufruf):
            treffer.append({"regel": regel["id"], "aktion": regel["aktion"], "meldung": regel["meldung"]})
    sperren = [t for t in treffer if t["aktion"] == "sperren"]
    return {
        "sperren": bool(sperren),
        "meldung": " ".join(t["meldung"] for t in sperren),
        "treffer": [{"regel": t["regel"], "aktion": t["aktion"]} for t in treffer],
    }


def protokolliere(pfad: str, agent: str, aufruf: dict, ergebnis: dict) -> None:
    """Schreibt je Treffer eine Zeile JSON: wer, wann, welche Regel, welches Werkzeug. Nie den
    Inhalt des Aufrufs (Befehl, Pfad). Ein Fehler beim Schreiben ändert die Entscheidung nicht."""
    if not ergebnis["treffer"]:
        return
    try:
        ziel = Path(os.path.expanduser(pfad))
        ziel.parent.mkdir(parents=True, exist_ok=True)
        zeit = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        with ziel.open("a", encoding="utf-8") as f:
            for t in ergebnis["treffer"]:
                f.write(json.dumps({
                    "zeit": zeit, "wer": getpass.getuser(), "agent": agent,
                    "regel": t["regel"], "aktion": t["aktion"], "werkzeug": aufruf.get("werkzeug"),
                }, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001 - das Protokoll darf die Entscheidung nicht kippen
        pass
