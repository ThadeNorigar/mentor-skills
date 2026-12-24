#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6"]
# ///
"""Check a rules.yaml for the guardrails skills (team-rules, model-register) and report what the code
computes. Output is JSON. model-register links this file instead of copying it.

Run from the working folder: `uv run '<skill folder>/scripts/check_rules.py' 'guardrails/rules.yaml'`.
The script loads the file with the guardrails rule set (`guardrails/` next to this script), runs the
examples of every enforced rule, builds the rule package in a temporary folder and removes it again.
It changes no file.

Success, exit 0: `{"ok": true, "rules": [{id, title, layer, effect, waits_for_gateway}],
"classes": [{id, title, base, route, treatment, model}], "models": [{name, route, plan, dpa,
training_off}], "gateway": {"built", "classes_without_model"}, "persons": n, "hook_checks": [...],
"detectors": [...]}`. `effect` is `enforced`, `checked` or `rule only`, computed from the fields,
never written by hand; `waits_for_gateway` marks a gateway rule of a draft, whose effect holds only
once the gateway is built. Failure, exit 1: `{"ok": false, "errors": [...]}`; the errors are in
German, as the rule set writes them.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from guardrails import compiler, regelwerk  # noqa: E402
from guardrails.gateway import kette  # noqa: E402
from guardrails.hook import kern  # noqa: E402

EFFECT = {regelwerk.ERZWUNGEN: "enforced", regelwerk.GEPRUEFT: "checked", regelwerk.NUR_REGEL: "rule only"}


def report(path: Path) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        daten = compiler.kompiliere(path, Path(tmp) / "package")
    base = regelwerk.grundklasse(daten)
    missing = regelwerk.ohne_modell(daten)
    return {
        "ok": True,
        "rules": [{"id": r["id"], "title": r["titel"], "layer": r["durchsetzung"],
                   "effect": EFFECT[regelwerk.wirkung(r)],
                   "waits_for_gateway": regelwerk.wartet_auf_gateway(r, daten)} for r in daten["regeln"]],
        "classes": [{"id": k["id"], "title": k["titel"], "base": k["id"] == base, "route": k.get("modellweg"),
                     "treatment": k["behandlung"], "model": k.get("modell")}
                    for k in daten.get("schutzklassen") or []],
        "models": [{"name": m["name"], "route": m["modellweg"], "plan": m["pruefung"]["paket"],
                    "dpa": m["pruefung"]["av_vertrag"], "training_off": m["pruefung"]["training_aus"]}
                   for m in daten.get("modelle") or []],
        "gateway": {"built": regelwerk.mit_gateway(daten), "classes_without_model": missing},
        "persons": len(daten.get("personen") or []),
        "hook_checks": sorted(kern.PRUEFUNGEN),
        "detectors": list(kette.ERKENNER_NAMEN),
    }


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(json.dumps({"ok": False, "errors": ["usage: check_rules.py <rules.yaml>"]}))
        return 2
    path = Path(argv[0])
    if not path.is_file():
        print(json.dumps({"ok": False, "errors": [f"{path}: file not found"]}))
        return 1
    try:
        result = report(path)
    except regelwerk.RegelwerkFehler as fehler:
        print(json.dumps({"ok": False, "errors": fehler.fehler}, ensure_ascii=False, indent=1))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
