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

Stufe streng (q62.30): Die Sandbox sperrt ~/.ssh und den Ordner des Gateway-Schlüssels für jeden Shell-Befehl, darum ist
ein unklarer Befehl dort frei. Das gilt nicht, wenn die Person oder das Projekt Befehle von der Sandbox ausnimmt
(`sandbox.excludedCommands`): Mit einem Ja im Dialog liefen sie ohne Lesesperre. Eine Datei, die der Hook nicht lesen
kann, zählt wie eine Ausnahme. Eine Datei aus `claude --settings` sieht der Hook nicht.
"""

from __future__ import annotations

import json
import os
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


def einstellungsdateien(eingabe: dict, umgebung=os.environ) -> list[Path]:
    """Die Einstellungen der Person und des Projekts, die eine Ausnahme von der Sandbox tragen können."""
    person = Path(umgebung.get("CLAUDE_CONFIG_DIR") or Path(umgebung.get("HOME") or Path.home()) / ".claude")
    projekte = dict.fromkeys(Path(p) for p in (umgebung.get("CLAUDE_PROJECT_DIR"), eingabe.get("cwd"))
                             if isinstance(p, str) and p)
    return [person / "settings.json", person / "settings.local.json",
            *(p / ".claude" / name for p in projekte for name in ("settings.json", "settings.local.json"))]


def ausnahmen(eingabe: dict, umgebung=os.environ) -> list[Path]:
    """Dateien mit einer Ausnahme von der Sandbox (`sandbox.excludedCommands` nicht leer) oder die sich nicht lesen
    lassen. Leer heißt: Jeder Shell-Befehl läuft in der Sandbox."""
    gefunden = []
    for datei in einstellungsdateien(eingabe, umgebung):
        try:
            if not datei.exists():
                continue
            daten = json.loads(datei.read_text(encoding="utf-8"))
            sandbox = daten.get("sandbox", {})
            if sandbox.get("excludedCommands") in (None, []):
                continue
        except (OSError, ValueError, AttributeError):
            pass
        gefunden.append(datei)
    return gefunden


def main() -> int:
    try:
        sys.path.insert(0, str(HIER))
        import kern

        eingabe = json.loads(sys.stdin.read())
        ergebnis = kern.laufe("claude-code", uebersetze(eingabe), HIER / "regeln.json",
                              person=eingabe.get("permission_mode") in DIALOG,
                              sandbox=lambda: not ausnahmen(eingabe))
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
