"""Adapter für OpenCode, nur Standardbibliothek. Aufgerufen vom Plugin unter /etc/opencode/leitplanken/.

Das Plugin reicht das Ereignis `execute.before` als {"tool": ..., "input": ...} auf stdin weiter. Namen
und Felder von OpenCode 2.x: `shell` {command}, `read`, `edit`, `write` {path}
(docs/research/2026-12-24-adapter-opencode-codex.md, Abschnitt 1). Sperren heißt Exit 2 mit der
Meldung auf stderr; jeder Fehler sperrt ebenfalls. Das Plugin wertet jeden Ausgang außer 0 als Sperre.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
SPERRE = 2
# Werkzeug in OpenCode -> (neutrales Werkzeug, Feld in input, Feld im neutralen Aufruf)
WERKZEUGE = {"shell": ("Bash", "command", "befehl"), "read": ("Read", "path", "pfad"),
             "edit": ("Edit", "path", "pfad"), "write": ("Write", "path", "pfad")}


def uebersetze(eingabe: dict) -> dict:
    werkzeug = eingabe["tool"]
    if werkzeug not in WERKZEUGE:
        return {"werkzeug": werkzeug}
    neutral, feld, ziel = WERKZEUGE[werkzeug]
    wert = eingabe["input"][feld]
    if not isinstance(wert, str):
        raise TypeError(f"input.{feld} ist kein Text")
    return {"werkzeug": neutral, ziel: wert}


def main() -> int:
    try:
        sys.path.insert(0, str(HIER))
        import kern

        ergebnis = kern.laufe("opencode", uebersetze(json.loads(sys.stdin.read())), HIER / "regeln.json")
    except BaseException as fehler:  # noqa: BLE001 - fail-closed
        print(f"Leitplanken: Prüfung fehlgeschlagen, Aufruf gesperrt ({type(fehler).__name__}). "
              "Melde das der IT.", file=sys.stderr)
        return SPERRE
    if ergebnis["sperren"]:
        print(ergebnis["meldung"], file=sys.stderr)
        return SPERRE
    return 0


if __name__ == "__main__":
    sys.exit(main())
