#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6"]
# ///
"""Show where the guardrails stand and name the next step. Output is JSON.

Run from the working folder:
`uv run '<skill folder>/scripts/status.py' 'guardrails/rules.yaml' 'guardrails/paket' 'guardrails/protokolle'`

Reads the rule set, the package (with `stand.json`, written by the rollout script) and every `*.jsonl` below the
log folder. The package is current when rules.yaml has the checksum it was built from and a fresh build with the
same options gives the same files; otherwise `reason` names the first difference. Names no person and no machine.

Always exit 0: `{"rules": {present, errors, without_model, effects, budget}, "models", "package": {present,
current, reason}, "selftest": {rechner, gruen, rot, offen, aeltester_lauf, rot_je_pruefung} or null, "blocks":
{rule: count of hook blocks in the last 30 days, self-tests left out}, "refusals": {rule: count of gateway
refusals in the last 30 days}, "next": {skill, step, why}}`. `skill` is
team-rules, model-register, rollout or audit; `step` is `self-test` when the package stands and the self-test
is missing or not green.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from guardrails import auswertung, compiler, regelwerk  # noqa: E402

TAGE = 30


def regeln(pfad: Path) -> tuple[dict, dict | None]:
    if not pfad.is_file():
        return {"present": False, "errors": []}, None
    try:
        daten = regelwerk.pruefe_datei(pfad)
    except regelwerk.RegelwerkFehler as fehler:
        return {"present": True, "errors": fehler.fehler}, None
    wirkungen = {w: 0 for w in (regelwerk.ERZWUNGEN, regelwerk.GEPRUEFT, regelwerk.NUR_REGEL)}
    for r in daten["regeln"]:
        wirkungen[regelwerk.wirkung(r)] += 1
    return {"present": True, "errors": [], "classes": len(daten.get("schutzklassen") or []),
            "without_model": regelwerk.ohne_modell(daten), "effects": wirkungen,
            "budget": bool(daten.get("budget"))}, daten


def paket(rules: Path, ordner: Path) -> dict:
    stand_datei = ordner / compiler.STAND
    if not ordner.is_dir() or not any(ordner.iterdir()):
        return {"present": False, "current": False, "reason": "kein Paket gebaut"}
    if not stand_datei.is_file():
        return {"present": True, "current": False, "reason": f"{compiler.STAND} fehlt: Paket ohne bekannten Stand, neu bauen"}
    try:
        stand = json.loads(stand_datei.read_text(encoding="utf-8"))
        return _vergleiche(rules, ordner, stand)
    except (ValueError, KeyError, TypeError, OSError, regelwerk.RegelwerkFehler):
        return {"present": True, "current": False, "reason": f"{compiler.STAND} unlesbar: Paket neu bauen"}


def _vergleiche(rules: Path, ordner: Path, stand: dict) -> dict:
    if hashlib.sha256(rules.read_bytes()).hexdigest() != stand.get("rules_sha256"):
        return {"present": True, "current": False, "reason": "rules.yaml hat sich seit dem Bau geändert"}
    with tempfile.TemporaryDirectory() as tmp:
        neu = Path(tmp) / "paket"
        compiler.kompiliere(rules, neu, installpfad=stand["installpath"], gateway=stand["gateway"],
                            streng=stand["strict"], domains=tuple(stand["domains"]))
        dateien = lambda wurzel: {p.relative_to(wurzel).as_posix() for p in wurzel.rglob("*")  # noqa: E731
                                  if p.is_file() and p.name != compiler.STAND}
        neue, alte = dateien(neu), dateien(ordner)
        for teil in sorted(neue | alte):
            if teil not in neue or teil not in alte or (ordner / teil).read_bytes() != (neu / teil).read_bytes():
                return {"present": True, "current": False,
                        "reason": f"{teil} weicht von einem neuen Bau ab: Paket aus einer anderen Version von "
                                  "mentor-skills oder von Hand geändert"}
    return {"present": True, "current": True, "reason": None}


def naechster(rules: dict, pkt: dict | None, st: dict | None) -> dict:
    if not rules["present"]:
        return {"skill": "team-rules", "step": None, "why": "Es gibt noch keine Regeln (guardrails/rules.yaml)."}
    if rules["errors"]:
        return {"skill": "team-rules", "step": None, "why": "rules.yaml ist ungültig; die Fehler stehen unter errors."}
    if not rules["classes"] or rules["without_model"]:
        return {"skill": "model-register", "step": None,
                "why": "Schutzklassen ohne Modell: Ohne Modelle entsteht kein Gateway."}
    if not pkt["current"]:
        return {"skill": "rollout", "step": None, "why": f"Paket nicht aktuell: {pkt['reason']}."}
    if not st or not st["rechner"]:
        return {"skill": "rollout", "step": "self-test", "why": "Kein Selbsttest abgelegt: Die Sperren sind auf "
                "keinem Rechner belegt."}
    if st["rot"] or st["offen"]:
        return {"skill": "rollout", "step": "self-test",
                "why": f"Selbsttest: {st['rot']} Rechner rot, {st['offen']} offen."}
    return {"skill": "audit", "step": None, "why": "Paket aktuell, Selbsttest grün: Zeit für den Bericht."}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("rules", type=Path)
    p.add_argument("package", type=Path)
    p.add_argument("logs", type=Path)
    args = p.parse_args(argv)
    rules, daten = regeln(args.rules)
    pkt = paket(args.rules, args.package) if daten else None
    seit = dt.date.today() - dt.timedelta(days=TAGE - 1)
    eintraege, quellen, _ = auswertung.lies(auswertung.dateien(args.logs), None, None)
    st = auswertung.selbsttest_teil(eintraege.get(auswertung.SELBSTTEST, [])) if quellen.get(auswertung.SELBSTTEST) else None
    neu = [e for e in eintraege.get(auswertung.HOOK, []) if e["zeit"][:10] >= seit.isoformat()]
    hook = auswertung.hook_teil(neu)
    anhalten = {rid: r for rid, r in hook.items() if r["aktion"] in ("sperren", "freigabe")}
    sperren = {rid: r["treffer"] - r["gefragt"] for rid, r in anhalten.items() if r["treffer"] > r["gefragt"]}
    gefragt = {rid: r["gefragt"] for rid, r in anhalten.items() if r["gefragt"]}
    verweigert = Counter(e.get("regel") or "vor der Einordnung" for e in eintraege.get(auswertung.GATEWAY, [])
                         if e.get("ereignis") == "einordnung" and e.get("ergebnis") == "verweigert"
                         and e["zeit"][:10] >= seit.isoformat())
    print(json.dumps({"rules": rules, "models": len(daten.get("modelle") or []) if daten else 0, "package": pkt,
                      "selftest": st, "blocks": sperren, "approvals": gefragt, "refusals": dict(sorted(verweigert.items())), "next": naechster(rules, pkt, st)},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
