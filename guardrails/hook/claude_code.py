"""Adapter für Claude Code (Hook `PreToolUse`), nur Standardbibliothek.

Liest den Tool-Aufruf als JSON von stdin, übersetzt ihn in einen agentenneutralen Aufruf und fragt
den Kern. Sperren heißt Exit 2 mit der Meldung auf stderr: Claude Code bricht den Aufruf ab und
zeigt dem Modell die Meldung. Durchlassen heißt Exit 0 ohne Ausgabe. Jeder Fehler (kaputte
Eingabe, fehlende oder kaputte regeln.json) sperrt ebenfalls (fail-closed).

Freigabe (ADR 0018) heißt Exit 0 mit `permissionDecision: "ask"`: Claude Code zeigt der Person den Grund und fragt,
je Aufruf neu. Das gilt nur in den Modi, in denen ein Dialog die Person sicher erreicht (DIALOG). Im Auto-Modus
liefen Befehle trotz „ask“ still durch (K2SO-3sl7); dort, in dontAsk, bypassPermissions und ohne Modus sperrt der
Hook mit dem Weg ohne Frage. In `claude -p` lehnt Claude Code die Frage selbst ab, und das Modell liest den Grund;
er nennt deshalb auch den Weg ohne Frage.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
SPERRE = 2
DIALOG = {"default", "acceptEdits", "plan"}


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

        eingabe = json.loads(sys.stdin.read())
        ergebnis = kern.laufe("claude-code", uebersetze(eingabe), HIER / "regeln.json",
                              person=eingabe.get("permission_mode") in DIALOG)
    except BaseException as fehler:  # noqa: BLE001 - fail-closed
        print(f"Leitplanken: Prüfung fehlgeschlagen, Aufruf gesperrt ({type(fehler).__name__}). "
              "Melde das der IT.", file=sys.stderr)
        return SPERRE
    if ergebnis["entscheidung"] == kern.SPERREN:
        print(ergebnis["meldung"], file=sys.stderr)
        return SPERRE
    if ergebnis["entscheidung"] == kern.FREIGABE:
        grund = f"{ergebnis['meldung']} {ergebnis['ohne_person']}".strip()
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                                 "permissionDecisionReason": grund}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
