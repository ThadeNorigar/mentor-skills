"""Adapter für Codex CLI (Hook `PreToolUse` aus /etc/codex/requirements.toml), nur Standardbibliothek.

Codex spricht das Format von Claude Code: JSON auf stdin mit `tool_name` und `tool_input`, Sperre
per Exit 2 mit der Meldung auf stderr. Shell-Aufrufe (`exec_command`) kommen als `Bash` mit
`tool_input.command`, `apply_patch` mit dem Patchtext in `tool_input.command`
(docs/research/2026-12-24-adapter-opencode-codex.md, Abschnitt 2). Jeder Fehler sperrt; dass Codex
auch einen Absturz dieses Skripts als Sperre wertet, sorgt `onFailure = "block"` (ab Codex 0.173.0).

Freigabe (ADR 0018): Aus dem Hook kann Codex nicht fragen, „ask“ gilt dort als Fehler. Fragen kann die Befehlsregel
der Firma (`prefix_rules`, decision `prompt-user`), die nur den Anfang eines Befehls liest. Der Hook lässt deshalb nur
einen Befehl zur Frage durch, der allein steht und den eine dieser Regeln sicher trifft (`codex_frage` in
regeln.json); jede andere Form sperrt er mit dem Hinweis, den Befehl allein abzusetzen. Ohne Person (approval
never, von Codex als bypassPermissions gemeldet, oder ohne Modus) sperrt er mit dem Weg ohne Frage. In `codex exec`
meldet Codex `default`; dort lehnt Codex die Frage selbst ab.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
SPERRE = 2
WERKZEUGE = {"Bash": "Bash", "apply_patch": "Patch"}
MIT_PERSON = "default"
ALLEIN = ("In Codex fragt die Leitplanke nur bei einem Befehl, der allein steht (ohne sh -c, sudo, Variablen oder "
          "Ketten mit ; && |) und mit den Wörtern der Regel beginnt. Setze ihn so ab, dann fragt Codex nach.")


def uebersetze(eingabe: dict) -> dict:
    werkzeug = WERKZEUGE.get(eingabe["tool_name"], eingabe["tool_name"])
    befehl = eingabe["tool_input"]["command"]
    if not isinstance(befehl, str):
        raise TypeError("tool_input.command ist kein Text")
    if werkzeug == "Patch":
        return {"werkzeug": werkzeug, "patch": befehl}
    return {"werkzeug": werkzeug, "befehl": befehl}


def _trifft(woerter: list[str], muster: list[dict]) -> bool:
    return len(woerter) >= len(muster) and all(
        w == m["token"] if "token" in m else w in m["any_of"] for w, m in zip(woerter, muster))


def sandbox(plattform: str = sys.platform) -> bool:
    """Läuft ein Shell-Befehl sicher in der Lesesperre von Codex? Unter Windows gilt `deny_read` nicht für die Shell
    (docs/research/2026-12-30-lesesperre-sandbox.md, Abschnitt 3)."""
    return plattform != "win32"


def fragbar(woerter: list[str] | None, regeln: list[dict]) -> bool:
    """Trifft die Befehlsregel jeder fragenden Regel diesen einzelnen Befehl sicher (`kern.einfache_woerter`)?"""
    return woerter is not None and all(any(_trifft(woerter, m) for m in r.get("codex_frage") or []) for r in regeln)


def main() -> int:
    hinweis = ""
    try:
        sys.path.insert(0, str(HIER))
        import kern

        eingabe = json.loads(sys.stdin.read())
        aufruf = uebersetze(eingabe)
        anwesend = eingabe.get("permission_mode") == MIT_PERSON

        befehl = aufruf.get("befehl")
        woerter = kern.einfache_woerter(befehl) if isinstance(befehl, str) else None

        def person(regeln: list[dict]) -> bool:
            nonlocal hinweis
            ok = anwesend and fragbar(woerter, regeln)
            # Den Weg „allein absetzen“ gibt es nur, wenn jede Regel eine Befehlsregel hat, die fragen kann.
            hinweis = ALLEIN if anwesend and not ok and all(r.get("codex_frage") for r in regeln) else ""
            return ok

        ergebnis = kern.laufe("codex", aufruf, HIER / "regeln.json", person=person, sandbox=sandbox())
    except BaseException as fehler:  # noqa: BLE001 - fail-closed
        print(f"Leitplanken: Prüfung fehlgeschlagen, Aufruf gesperrt ({type(fehler).__name__}). "
              "Melde das der IT.", file=sys.stderr)
        return SPERRE
    if ergebnis["entscheidung"] == kern.SPERREN:
        print(f"{ergebnis['meldung']} {hinweis}".strip(), file=sys.stderr)
        return SPERRE
    return 0  # durchlassen, bei einer Freigabe fragt die Befehlsregel von Codex


if __name__ == "__main__":
    sys.exit(main())
