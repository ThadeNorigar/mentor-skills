#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6"]
# ///
"""Write the audit report of the guardrails from the logs, without content. Output is JSON.

Run from the working folder:
`uv run '<skill folder>/scripts/report.py' 'guardrails/rules.yaml' 'guardrails/protokolle'`
with `--from YYYY-MM-DD` and `--to YYYY-MM-DD` for a period (both days included), `--this-machine` to add the
hook log, self-test log and rule-state log of this machine, `--out <file>` for another report path (default
`guardrails/berichte/<to or today>.md`).

Every `*.jsonl` below the log folder counts, in any subfolder. The kind of each file comes from its fields:
hook log (`regel`, `aktion`, `agent`), self-test log (`pruefung`, `rechner`), rule-state log of the session start
(`regelstand`, `rechner`), gateway log (`ereignis`). The same
file present twice with the same content counts once. Hook entries marked `selbsttest` are tests, not blocks.

The report names no person, no key alias and no machine: people only as a number, 1 to 4 as „weniger als 5“.
It is written in German, like rules.yaml. Rules with effect „nur Regel“ carry the line `- Vorschlag: offen`,
which the agent replaces.

Success, exit 0: `{"ok": true, "report", "period", "sources", "hook", "gateway", "models", "selftest", "rule_state", "rule_only",
"unreadable"}`. Exit 1 with `{"ok": false, "errors": [...]}` when rules.yaml is invalid or no log holds an entry.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from guardrails import regelwerk  # noqa: E402
from guardrails.compiler import GATEWAY_REGEL, UNKLAR_TEXT, unklar_ueber_freigabe  # noqa: E402
from guardrails.auswertung import (GATEWAY, HOOK, REGELSTAND, SELBSTTEST, WENIGE, dateien,  # noqa: E402
                                   gateway_teil, hook_teil, lies, regelstand_teil, selbsttest_teil)

def tabelle(kopf: list[str], zeilen: list[list]) -> list[str]:
    return ["| " + " | ".join(kopf) + " |", "|" + "|".join("---" for _ in kopf) + "|",
            *("| " + " | ".join(str(z) for z in zeile) + " |" for zeile in zeilen), ""]


def bericht(daten: dict, eintraege: dict, quellen: dict, unlesbar: int, zeitraum: tuple) -> tuple[str, dict]:
    # Die Regel zum Gateway-Schlüssel bindet der Compiler mit --gateway selbst ein; sie steht nie in rules.yaml.
    regeln = {GATEWAY_REGEL["id"]: GATEWAY_REGEL, **{r["id"]: r for r in daten["regeln"]}}
    titel = lambda rid: regeln[rid]["titel"] if rid in regeln else "nicht mehr in rules.yaml"  # noqa: E731
    zeilen = [f"# Leitplanken: Bericht {daten.get('firma', '')}".rstrip(), "",
              f"Zeitraum: {zeitraum[0]} bis {zeitraum[1]}. Dateien: Hook-Protokoll {quellen.get(HOOK, 0)}, "
              f"Selbsttest {quellen.get(SELBSTTEST, 0)}, Regelstand {quellen.get(REGELSTAND, 0)}, "
              f"Gateway {quellen.get(GATEWAY, 0)}.", "",
              "Der Bericht enthält keine Inhalte von Anfragen oder Befehlen und nennt keine Person, keinen "
              f"Schlüssel und keinen Rechner. Personen erscheinen nur als Zahl, 1 bis {WENIGE - 1} als "
              f"„weniger als {WENIGE}“.", ""]
    ergebnis = {}

    hook = hook_teil(eintraege.get(HOOK, []))
    # Wirkung aus rules.yaml; eine Regel, die es nicht mehr gibt, nach der Aktion im Protokoll.
    wirkung = {rid: regelwerk.wirkung(regeln[rid]) if rid in regeln else
               regelwerk.ERZWUNGEN if r["aktion"] in regelwerk.ANHALTEN else regelwerk.GEPRUEFT
               for rid, r in hook.items()}
    ergebnis[HOOK] = {rid: {"sperren" if wirkung[rid] == regelwerk.ERZWUNGEN else "treffer": r["treffer"] - r["gefragt"],
                            "gefragt": r["gefragt"], "personen": r["personen"], "selbsttest": r["selbsttest"]}
                      for rid, r in hook.items()}
    zeilen += ["## Sperren, Fragen und Treffer in den Agenten", "",
               "Gefragt heißt: Der Agent hat die Person um ihr Ja gebeten (Freigabe). Ob sie Ja gesagt hat, steht "
               "nicht im Protokoll. Ohne Person zählt eine Freigabe als Sperre.", ""]
    if hook:
        zeilen += tabelle(["Regel", "Wirkung", "Sperren oder Treffer", "Gefragt", "Personen", "Agenten",
                           "Selbsttest-Versuche"],
                          [[f"{titel(rid)} (`{rid}`)", wirkung[rid],
                            r["treffer"] - r["gefragt"], r["gefragt"], r["personen"], ", ".join(r["agenten"]) or "-",
                            r["selbsttest"]] for rid, r in hook.items()])
    else:
        zeilen += ["Kein Eintrag im Zeitraum.", ""]
    ueber_freigabe = [r for r in regeln.values() if unklar_ueber_freigabe(r)]
    if ueber_freigabe:
        zeilen += ["Diese Regeln sperren, und ein Teil geht über die Freigabe; er zählt unter „Gefragt“:", ""]
        zeilen += [f"- {r['titel']} (`{r['id']}`): {UNKLAR_TEXT}" for r in ueber_freigabe] + [""]
    gw = ergebnis[GATEWAY] = gateway_teil(eintraege.get(GATEWAY, []))
    klassen = {k["id"]: k for k in daten.get("schutzklassen") or []}
    zeilen += ["## Gateway", ""]
    if gw["anfragen"]:
        e = gw["ergebnis"]
        zeilen += [f"{gw['anfragen']} Anfragen: {e['durchgelassen']} durchgelassen, {e['umgeleitet']} auf ein "
                   f"strengeres Modell umgeleitet, {e['verweigert']} verweigert, davon {gw['vor_der_einordnung']} "
                   "vor der Einordnung (Modell nicht eingetragen, Weg unbekannt, Fehler).", ""]
        zeilen += tabelle(["Schutzklasse", "Behandlung", "Anfragen", "durchgelassen", "umgeleitet", "verweigert",
                           "Personen"],
                          [[f"{klassen.get(kid, {}).get('titel', 'nicht mehr in rules.yaml')} (`{kid}`)",
                            klassen.get(kid, {}).get("behandlung", "-"), k["anfragen"], k["durchgelassen"],
                            k["umgeleitet"], k["verweigert"], k["personen"]] for kid, k in gw["schutzklassen"].items()])
        zeilen += ["Genutzte Modelle: " + (", ".join(f"{m} ({n})" for m, n in gw["modelle"].items()) or "keines")
                   + ".", ""]
    else:
        zeilen += ["Kein Gateway-Protokoll im Zeitraum.", ""]
    fremd = gw["nicht_eingetragen"]
    zeilen += ["### Nicht eingetragene Modelle", "",
               f"Anfragen an Modelle, die nicht im Gateway eingetragen sind: {fremd['anfragen']} (Personen: "
               f"{fremd['personen']}). Das Gateway verweigert sie. Viele davon deuten auf ein neues KI-Werkzeug "
               "im Team, das seinen eigenen Modellnamen schickt.", ""]
    st = ergebnis["selftest"] = selbsttest_teil(eintraege.get(SELBSTTEST, []))
    ergebnis["models"] = modelle = {
        m["name"]: {"route": m["modellweg"], "checked": str(m["pruefung"]["datum"]),
                    "new": zeitraum[0] <= str(m["pruefung"]["datum"]) <= zeitraum[1]}
        for m in daten.get("modelle") or []}
    zeilen += ["## Eingetragene Modelle", "", "Nur diese Modelle erreicht das Gateway. Neu heißt: im Zeitraum "
               "eingetragen oder zuletzt geprüft (Prüfdatum aus model-register).", ""]
    zeilen += tabelle(["Modell", "Modellweg", "Geprüft am", "Neu im Zeitraum"],
                      [[name, m["route"], m["checked"], "ja" if m["new"] else "nein"] for name, m in modelle.items()]) \
        if modelle else ["Keines eingetragen.", ""]
    zeilen += ["## Selbsttest je Rechner", ""]
    if st["rechner"]:
        zeilen += [f"{st['rechner']} Rechner mit Selbsttest, je der letzte Lauf: {st['gruen']} grün, {st['rot']} rot, "
                   f"{st['offen']} offen (eine Prüfung ohne Ergebnis). Ältester letzter Lauf: {st['aeltester_lauf']}. "
                   "Ein Rechner ohne abgelegtes Protokoll fehlt in dieser Zahl.", ""]
        if st["rot_je_pruefung"]:
            zeilen += tabelle(["Rote Prüfung (Agent: Prüfung)", "Rechner"], [[k, n] for k, n in st["rot_je_pruefung"].items()])
    else:
        zeilen += ["Kein Selbsttest im Zeitraum: Ob die Sperren auf den Rechnern halten, ist nicht belegt.", ""]
    rs = ergebnis["rule_state"] = regelstand_teil(eintraege.get(REGELSTAND, []))
    zeilen += ["## Regelstand je Rechner", ""]
    if rs["rechner"]:
        zeilen += [f"{rs['rechner']} Rechner, je der letzte Sitzungsstart: {rs['aktuell']} aktuell, {rs['veraltet']} "
                   f"veraltet, {rs['ungeprueft']} ungeprüft (Gateway nicht erreichbar oder mit Fehler, Schlüssel fehlt, "
                   "Fehler). Ein Rechner ist veraltet, sobald einer seiner Agenten es beim letzten Start war. Veraltet heißt: anderes Paket als im Gateway (gateway) oder Dateien am Rechner verändert "
                   "(dateien).", ""]
        if rs["veraltet_je_grund"]:
            zeilen += tabelle(["Grund", "Rechner"], [[g, n] for g, n in rs["veraltet_je_grund"].items()])
    else:
        zeilen += ["Kein Regelstand im Zeitraum: Ob die Rechner das aktuelle Paket haben, ist nicht belegt.", ""]

    nur = [r for r in daten["regeln"] if regelwerk.wirkung(r) == regelwerk.NUR_REGEL]
    ergebnis["rule_only"] = [r["id"] for r in nur]
    zeilen += ["## Nur Regel", "", "Diese Regeln setzt kein Code durch; sie gelten als Text. Je Regel die Begründung "
               "aus rules.yaml und ein Vorschlag, wie sie durchsetzbar wird.", ""]
    for r in nur:
        zeilen += [f"### {r['titel']} (`{r['id']}`)", "", f"- Warum nur Regel: {r['warum'].strip()}",
                   "- Vorschlag: offen", ""]
    if not nur:
        zeilen += ["Keine.", ""]

    zeilen += ["## Nicht erfasst", "",
               "- Freigaben (etwa ein Prod-Deploy nach einem Ja): Das Regelpaket hat dafür noch keine Prüfung.",
               "- Befehle, die eine Person in OpenCode oder Codex selbst mit `!` eingibt: Sie erreichen keinen Hook.",
               "- Chat-Oberflächen außerhalb des Gateways und Rechner, deren Protokolle nicht abgelegt sind."]
    if unlesbar:
        zeilen.append(f"- {unlesbar} Zeilen in den Protokollen waren unlesbar oder unbekannter Art und zählen nicht.")
    zeilen.append("")
    return "\n".join(zeilen), ergebnis


def tag(wert: str | None) -> dt.date | None:
    return dt.date.fromisoformat(wert) if wert else None


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("rules", type=Path)
    p.add_argument("logs", type=Path)
    p.add_argument("--from", dest="von")
    p.add_argument("--to", dest="bis")
    p.add_argument("--this-machine", action="store_true")
    p.add_argument("--out", type=Path)
    args = p.parse_args(argv)
    try:
        von, bis = tag(args.von), tag(args.bis)
    except ValueError:
        return _fehler(["--from und --to als Tag JJJJ-MM-TT"])
    try:
        daten = regelwerk.pruefe_datei(args.rules)
    except (regelwerk.RegelwerkFehler, OSError) as fehler:
        return _fehler(getattr(fehler, "fehler", [str(fehler)]))
    eintraege, quellen, unlesbar = lies(dateien(args.logs, args.this_machine), von, bis)
    if not any(quellen.values()):
        return _fehler([f"kein Protokoll mit Einträgen unter {args.logs}: die IT legt die Dateien dort ab "
                        "(gateway.jsonl vom Gateway-Server, protokoll.jsonl und selbsttest.jsonl je Rechner)"])
    tage = sorted(e["zeit"][:10] for liste in eintraege.values() for e in liste)
    zeitraum = (args.von or (tage[0] if tage else "-"), args.bis or (tage[-1] if tage else "-"))
    text, ergebnis = bericht(daten, eintraege, quellen, unlesbar, zeitraum)
    ziel = args.out or Path("guardrails") / "berichte" / f"{bis or dt.date.today()}.md"
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(text, encoding="utf-8")
    print(json.dumps({"ok": True, "report": str(ziel), "period": {"from": zeitraum[0], "to": zeitraum[1]},
                      "sources": dict(quellen), **ergebnis, "unreadable": unlesbar}, ensure_ascii=False, indent=1))
    return 0


def _fehler(fehler: list[str]) -> int:
    print(json.dumps({"ok": False, "errors": fehler}, ensure_ascii=False, indent=1))
    return 1


if __name__ == "__main__":
    sys.exit(main())
