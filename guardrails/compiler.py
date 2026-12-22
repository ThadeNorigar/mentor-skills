"""Compiler der Leitplanken: rules.yaml rein, Regelpaket raus (ADR 0017). Ohne KI.

Aufruf: `uv run python -m guardrails.compiler <rules.yaml> <ausgabeordner> [--installpfad PFAD]`

Ausgabe:
- `claude-code/managed-settings.json`: verwaltete Einstellungen für Claude Code (Sperrliste, Hook,
  nur verwaltete Hooks und Regeln, Modus ohne Rückfragen aus). Gehört nach
  `/etc/claude-code/managed-settings.json` (Linux).
- `hook/`: Hook-Kern, Adapter und `regeln.json`; gehört auf jedem Rechner nach `--installpfad`.
- `REGELN.md`: der Regeltext mit der Wirkung jeder Regel, zuletzt erzeugt.

Gateway, OpenCode und Codex kommen mit q62.6 und q62.8.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from guardrails import regelwerk  # noqa: E402
from guardrails.hook import kern  # noqa: E402

HOOK_QUELLE = Path(__file__).resolve().parent / "hook"
HOOK_DATEIEN = ("kern.py", "claude_code.py")
INSTALLPFAD = "/etc/claude-code/mentor-skills-guardrails"
PROTOKOLL = "~/.local/state/mentor-skills-guardrails/protokoll.jsonl"
KOPF = "Erzeugt vom Compiler der Leitplanken aus rules.yaml. Nicht von Hand ändern."


def _json(daten) -> str:
    return json.dumps(daten, ensure_ascii=False, indent=2) + "\n"


def hook_regeln(daten: dict) -> list[dict]:
    return [{k: r[k] for k in ("id", "aktion", "pruefung", "meldung")}
            for r in daten["regeln"] if r["durchsetzung"] == "hook"]


def claude_code(daten: dict, installpfad: str, python: str) -> dict:
    deny = [f"{r['sperre']['werkzeug']}({m})"
            for r in daten["regeln"] if r["durchsetzung"] == "sperre" for m in r["sperre"]["muster"]]
    werkzeuge = sorted({w for r in hook_regeln(daten) for w in kern.PRUEFUNGEN[r["pruefung"]]["werkzeuge"]})
    einstellungen = {
        "allowManagedHooksOnly": True,
        "allowManagedPermissionRulesOnly": True,
        "permissions": {"deny": deny, "disableBypassPermissionsMode": "disable"},
    }
    if werkzeuge:
        befehl = f'{python} "{installpfad.rstrip("/")}/claude_code.py"'
        einstellungen["hooks"] = {"PreToolUse": [
            {"matcher": "|".join(werkzeuge), "hooks": [{"type": "command", "command": befehl}]}
        ]}
    return einstellungen


def regeltext(daten: dict) -> str:
    zeilen = [f"# Leitplanken: {daten.get('firma', 'Regelwerk')}", "", f"_{KOPF}_", "",
              "Wirkung: **erzwungen** (Code sperrt, mit Test belegt), **geprüft** (protokolliert, "
              "nicht verhindert), **nur Regel** (Text, mit Begründung).", ""]
    for r in daten["regeln"]:
        zeilen += [f"## {r['titel']}", "", f"- Wirkung: {regelwerk.wirkung(r)}",
                   f"- Ebene: {r['durchsetzung']}", f"- Kennung: `{r['id']}`"]
        if r["durchsetzung"] == "regel":
            zeilen += [f"- Warum nur Regel: {r['warum'].strip()}", "", r["text"].strip()]
        elif r["durchsetzung"] == "hook":
            zeilen += ["", r["meldung"].strip()]
        elif r["durchsetzung"] == "sperre":
            muster = ", ".join(f"`{m}`" for m in r["sperre"]["muster"])
            zeilen += ["", f"Gesperrt für das Werkzeug {r['sperre']['werkzeug']}: {muster}. Shell-Befehle "
                       "deckt diese Sperre nicht ab."]
        zeilen.append("")
    return "\n".join(zeilen)


def kompiliere(rules: Path, ziel: Path, *, installpfad: str = INSTALLPFAD,
               python: str = "python3", protokoll: str = PROTOKOLL) -> None:
    """Prüft rules.yaml und schreibt das Regelpaket nach `ziel`. Wirft RegelwerkFehler."""
    daten = regelwerk.pruefe_datei(Path(rules))
    ziel = Path(ziel)
    (ziel / "claude-code").mkdir(parents=True, exist_ok=True)
    (ziel / "hook").mkdir(exist_ok=True)
    (ziel / "claude-code" / "managed-settings.json").write_text(
        _json(claude_code(daten, installpfad, python)), encoding="utf-8")
    for name in HOOK_DATEIEN:
        shutil.copyfile(HOOK_QUELLE / name, ziel / "hook" / name)
    (ziel / "hook" / "regeln.json").write_text(
        _json({"hinweis": KOPF, "protokoll": protokoll, "regeln": hook_regeln(daten)}), encoding="utf-8")
    (ziel / "REGELN.md").write_text(regeltext(daten), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="guardrails.compiler", description=__doc__.splitlines()[0])
    p.add_argument("rules", type=Path)
    p.add_argument("ziel", type=Path)
    p.add_argument("--installpfad", default=INSTALLPFAD)
    p.add_argument("--python", default="python3")
    args = p.parse_args(argv)
    try:
        kompiliere(args.rules, args.ziel, installpfad=args.installpfad, python=args.python)
    except regelwerk.RegelwerkFehler as fehler:
        for f in fehler.fehler:
            print(f"{args.rules}: {f}", file=sys.stderr)
        return 1
    print(f"Regelpaket in {args.ziel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
