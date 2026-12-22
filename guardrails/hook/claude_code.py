"""Adapter für Claude Code (Hook `PreToolUse`), nur Standardbibliothek.

Liest den Tool-Aufruf als JSON von stdin, übersetzt ihn in einen agentenneutralen Aufruf und fragt
den Kern. Sperren heißt Exit 2 mit der Meldung auf stderr: Claude Code bricht den Aufruf ab und
zeigt dem Modell die Meldung. Durchlassen heißt Exit 0 ohne Ausgabe. Jeder Fehler (kaputte
Eingabe, fehlende oder kaputte regeln.json) sperrt ebenfalls (fail-closed).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
SPERRE = 2


def uebersetze(eingabe: dict) -> dict:
    werkzeug = eingabe["tool_name"]
    argumente = eingabe.get("tool_input") or {}
    aufruf = {"werkzeug": werkzeug}
    if "command" in argumente:
        aufruf["befehl"] = argumente["command"]
    if "file_path" in argumente:
        aufruf["pfad"] = argumente["file_path"]
    return aufruf


def main() -> int:
    try:
        sys.path.insert(0, str(HIER))
        import kern

        stand = json.loads((HIER / "regeln.json").read_text(encoding="utf-8"))
        aufruf = uebersetze(json.loads(sys.stdin.read()))
        ergebnis = kern.entscheide(aufruf, stand["regeln"])
        kern.protokolliere(stand["protokoll"], "claude-code", aufruf, ergebnis)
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
