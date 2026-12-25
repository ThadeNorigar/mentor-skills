#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6"]
# ///
"""Build the rule package for the rollout skill from guardrails/rules.yaml. Output is JSON.

Run from the working folder:
`uv run '<skill folder>/scripts/build_package.py' 'guardrails/rules.yaml' 'guardrails/paket' --gateway https://<host>`
with `--strict` and `--domain <host>` (repeatable) for the strict level, `--installpath <dir>` for another
hook folder. The compiler comes from `guardrails/` next to this script.

The script refuses, exit 1 with `{"ok": false, "errors": [...]}`, when the gateway address is missing, when
rules.yaml has no protection classes or a class without a model (a draft: the gateway would not be built and
the classes would hold nothing), when the budget per key is missing, or when the target folder holds files
that are not an earlier package. An earlier package in the target folder is replaced as a whole.
`stand.json` in the package records the checksum of rules.yaml and the build options, so /guardrails can tell a
stale package.

A gateway on the person's own machine (`http://127.0.0.1:4000`, single machine) is told by its address; `http://`
to any other host is refused, since the personal key would cross the network unencrypted.

Success, exit 0: `{"ok": true, "package", "gateway", "single_machine", "parts": [{part, target, where}],
"minimum_versions", "selftest", "budget", "models", "strict"}`. `where` is `every machine` or `gateway server`, on a
single machine `this machine`; `selftest` is the command each person runs on their machine after the install. Compiler errors are in German, as the rule set
writes them.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from guardrails import compiler, regelwerk  # noqa: E402


def _earlier_package(folder: Path) -> bool:
    regeln = folder / "REGELN.md"
    return regeln.is_file() and compiler.KOPF in regeln.read_text(encoding="utf-8")


def check(rules: Path) -> tuple[dict | None, list[str]]:
    try:
        daten = regelwerk.pruefe_datei(rules)
    except regelwerk.RegelwerkFehler as fehler:
        return None, fehler.fehler
    errors = []
    if not daten.get("schutzklassen"):
        errors.append("rules.yaml hat keine Schutzklassen: ohne sie baut der Compiler kein Gateway; "
                      "zuerst team-rules, dann model-register")
    elif missing := regelwerk.ohne_modell(daten):
        errors.append(f"Entwurf: Schutzklassen ohne Modell ({', '.join(missing)}); ein Paket ohne Gateway ließe "
                      "diese Klassen ungeschützt, zuerst model-register")
    if not daten.get("budget"):
        errors.append("budget fehlt in rules.yaml: Jeder Schlüssel braucht einen Deckel "
                      "(budget: {je_schluessel, hoechstens, zeitraum})")
    return daten, errors


def build(args) -> tuple[int, dict]:
    if not args.gateway:
        return 1, {"ok": False, "errors": ["--gateway fehlt: Ohne Gateway-Adresse dürfen die Agenten jeden "
                                           "Anbieter nutzen"]}
    try:
        gateway = compiler.gateway_adresse(args.gateway)
    except regelwerk.RegelwerkFehler as fehler:
        return 1, {"ok": False, "errors": fehler.fehler}
    single = compiler.ist_lokal(gateway)
    daten, errors = check(args.rules)
    target = args.target
    if target.exists() and any(target.iterdir()) and not _earlier_package(target):
        errors.append(f"{target} enthält Dateien, die kein Regelpaket sind: anderen Ordner wählen")
    if errors:
        return 1, {"ok": False, "errors": errors}
    staging = target.with_name(target.name + ".neu")
    shutil.rmtree(staging, ignore_errors=True)
    try:
        compiler.kompiliere(args.rules, staging, installpfad=args.installpath, gateway=args.gateway,
                            streng=args.strict, domains=tuple(args.domain))
    except regelwerk.RegelwerkFehler as fehler:
        shutil.rmtree(staging, ignore_errors=True)
        return 1, {"ok": False, "errors": fehler.fehler}
    (staging / compiler.STAND).write_text(json.dumps({
        "hinweis": compiler.KOPF, "rules_sha256": hashlib.sha256(args.rules.read_bytes()).hexdigest(),
        "gateway": gateway, "single_machine": single, "strict": args.strict, "domains": args.domain,
        "installpath": args.installpath}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    shutil.rmtree(target, ignore_errors=True)
    staging.rename(target)
    hook = args.installpath.rstrip("/")
    rechner, server = ("this machine", "this machine") if single else ("every machine", "gateway server")
    parts = [{"part": teil, "target": ziel, "where": rechner} for teil, ziel in compiler.ZIELE.items()]
    parts += [{"part": "hook/", "target": hook + "/", "where": rechner},
              {"part": "gateway/", "target": compiler.EINZELPLATZ_GATEWAY_ZIEL if single else compiler.GATEWAY_ZIEL,
               "where": server}]
    strict = None
    if args.strict:
        strict = {"allowed_domains": compiler.sandbox_netz(gateway, tuple(args.domain))}
    return 0, {"ok": True, "package": str(target), "gateway": gateway, "single_machine": single,
               "parts": parts, "rules_text": str(target / "REGELN.md"),
               "minimum_versions": compiler.MINDESTENS,
               "selftest": f"python3 {hook}/selbsttest.py --gateway", "budget": daten["budget"],
               "models": [m["name"] for m in daten["modelle"]], "strict": strict}


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("rules", type=Path)
    p.add_argument("target", type=Path)
    p.add_argument("--gateway")
    p.add_argument("--strict", action="store_true")
    p.add_argument("--domain", action="append", default=[])
    p.add_argument("--installpath", default=compiler.INSTALLPFAD)
    args = p.parse_args(argv)
    if not args.rules.is_file():
        code, result = 1, {"ok": False, "errors": [f"{args.rules}: file not found"]}
    else:
        code, result = build(args)
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
