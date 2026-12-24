"""Adapter für Codex CLI (Hook `PreToolUse` aus /etc/codex/requirements.toml), nur Standardbibliothek.

Codex spricht das Format von Claude Code: JSON auf stdin mit `tool_name` und `tool_input`, Sperre
per Exit 2 mit der Meldung auf stderr. Shell-Aufrufe (`exec_command`) kommen als `Bash` mit
`tool_input.command`, `apply_patch` mit dem Patchtext in `tool_input.command`
(docs/research/2026-12-24-adapter-opencode-codex.md, Abschnitt 2). Jeder Fehler sperrt; dass Codex
auch einen Absturz dieses Skripts als Sperre wertet, sorgt `onFailure = "block"` (ab Codex 0.173.0).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
SPERRE = 2
WERKZEUGE = {"Bash": "Bash", "apply_patch": "Patch"}


def uebersetze(eingabe: dict) -> dict:
    werkzeug = WERKZEUGE.get(eingabe["tool_name"], eingabe["tool_name"])
    befehl = eingabe["tool_input"]["command"]
    if not isinstance(befehl, str):
        raise TypeError("tool_input.command ist kein Text")
    if werkzeug == "Patch":
        return {"werkzeug": werkzeug, "patch": befehl}
    return {"werkzeug": werkzeug, "befehl": befehl}


def main() -> int:
    try:
        sys.path.insert(0, str(HIER))
        import kern

        ergebnis = kern.laufe("codex", uebersetze(json.loads(sys.stdin.read())), HIER / "regeln.json")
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
