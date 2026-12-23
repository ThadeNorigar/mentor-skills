"""Compiler der Leitplanken: rules.yaml rein, Regelpaket raus (ADR 0017). Ohne KI.

Aufruf: `uv run python -m guardrails.compiler <rules.yaml> <ausgabeordner> [--installpfad PFAD]`

Ausgabe:
- `claude-code/managed-settings.json`: verwaltete Einstellungen für Claude Code (Sperrliste, Hook,
  nur verwaltete Hooks und Regeln, Modus ohne Rückfragen aus). Gehört nach
  `/etc/claude-code/managed-settings.json` (Linux).
- `hook/`: Hook-Kern, Adapter und `regeln.json`; gehört auf jedem Rechner nach `--installpfad`.
- `gateway/`: nur mit `schutzklassen` in rules.yaml, und nur, wenn jede Schutzklasse ihr Modell hat
  (ein Entwurf aus team-rules hat noch keines). `config.yaml` für LiteLLM (nur eingetragene
  Modelle, Callback der Leitplanken, Protokoll ohne Inhalt), der Callback `leitplanken.py`, der
  Kern `kette.py` und `kette.json`; alles zusammen nach `/app/leitplanken/` im Gateway.
- `REGELN.md`: der Regeltext mit der Wirkung jeder Regel, zuletzt erzeugt.

OpenCode und Codex kommen mit q62.8.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import yaml

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from guardrails import regelwerk  # noqa: E402
from guardrails.gateway import kette  # noqa: E402
from guardrails.hook import kern  # noqa: E402

HOOK_QUELLE = Path(__file__).resolve().parent / "hook"
HOOK_DATEIEN = ("kern.py", "claude_code.py")
GATEWAY_QUELLE = Path(__file__).resolve().parent / "gateway"
GATEWAY_DATEIEN = ("leitplanken.py", "kette.py", "pseudonym.py")
INSTALLPFAD = "/etc/claude-code/mentor-skills-guardrails"
PROTOKOLL = "~/.local/state/mentor-skills-guardrails/protokoll.jsonl"
GATEWAY_PROTOKOLL = "/var/log/mentor-skills-guardrails/gateway.jsonl"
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


def kette_stand(daten: dict, protokoll: str) -> dict:
    """kette.json: was der Kern zur Laufzeit braucht, je Schutzklasse mit ihrer Regel."""
    regeln = {r["schutzklasse"]: r for r in daten["regeln"] if r["durchsetzung"] == "gateway"}
    klassen = []
    for k in daten["schutzklassen"]:
        klasse = {f: k[f] for f in ("id", "titel", "behandlung", "modellweg", "modell",
                                     "erkenner", "stichworte") if f in k}
        if k["id"] in regeln:
            r = regeln[k["id"]]
            klasse.update(regel=r["id"], aktion=r.get("aktion", "sperren"), meldung=r["meldung"].strip())
        klassen.append(klasse)
    return {"hinweis": KOPF, "protokoll": protokoll, "grundklasse": regelwerk.grundklasse(daten),
            "ausnahmen": daten.get("ausnahmen", []), "personen": regelwerk.namensformen(daten),
            "modelle": {m["name"]: m["modellweg"] for m in daten["modelle"]}, "schutzklassen": klassen}


def litellm_config(daten: dict) -> str:
    config = {
        "model_list": [{"model_name": m["name"], "litellm_params": m["litellm"]} for m in daten["modelle"]],
        "litellm_settings": {"callbacks": ["leitplanken.pruefkette"], "turn_off_message_logging": True},
        "general_settings": {"master_key": "os.environ/LITELLM_MASTER_KEY",
                             "database_url": "os.environ/DATABASE_URL"},
    }
    return f"# {KOPF}\n" + yaml.safe_dump(config, allow_unicode=True, sort_keys=False)


def regeltext(daten: dict) -> str:
    zeilen = [f"# Leitplanken: {daten.get('firma', 'Regelwerk')}", "", f"_{KOPF}_", "",
              "Wirkung: **erzwungen** (Code sperrt, mit Test belegt), **geprüft** (protokolliert, "
              "nicht verhindert), **nur Regel** (Text, mit Begründung).", ""]
    for r in daten["regeln"]:
        wirkung = regelwerk.wirkung(r)
        if regelwerk.wartet_auf_gateway(r, daten):
            wirkung += ", sobald das Gateway steht (noch kein Modell eingetragen)"
        zeilen += [f"## {r['titel']}", "", f"- Wirkung: {wirkung}",
                   f"- Ebene: {r['durchsetzung']}", f"- Kennung: `{r['id']}`"]
        if r["durchsetzung"] == "regel":
            zeilen += [f"- Warum nur Regel: {r['warum'].strip()}", "", r["text"].strip()]
        elif r["durchsetzung"] == "hook":
            zeilen += ["", r["meldung"].strip()]
        elif r["durchsetzung"] == "gateway":
            k = next(k for k in daten["schutzklassen"] if k["id"] == r["schutzklasse"])
            zeilen += [f"- Schutzklasse: {k['titel']} (`{k['id']}`)", ""] + _gateway_text(k, r, daten)
        elif r["durchsetzung"] == "sperre":
            muster = ", ".join(f"`{m}`" for m in r["sperre"]["muster"])
            zeilen += ["", f"Gesperrt für das Werkzeug {r['sperre']['werkzeug']}: {muster}. Shell-Befehle "
                       "deckt diese Sperre nicht ab."]
        zeilen.append("")
    return "\n".join(zeilen)


def _personen(daten: dict) -> str:
    anzahl = len(daten.get("personen") or [])
    return f"{anzahl} Person{'' if anzahl == 1 else 'en'} der Personenliste"


ERSETZEN_TEXT = {
    "pseudonymisieren": "Platzhalter und übersetzt die Antwort zurück. ",
    "anonymisieren": ("Zählmarken und übersetzt nichts zurück; ob das Ergebnis rechtlich anonym ist, hängt "
                      "vom übrigen Text ab. "),
}


def _gateway_text(k: dict, r: dict, daten: dict) -> list[str]:
    merkmale = [_personen(daten) if e == kette.PERSON else e for e in k.get("erkenner", [])]
    merkmale += [f"„{w}“" for w in k.get("stichworte", [])]
    satz = f"Das Gateway erkennt: {', '.join(merkmale)}. "
    behandlung = k["behandlung"]
    if behandlung in ERSETZEN_TEXT:
        if daten.get("personen"):
            satz += f"Das Gateway ersetzt jede erkannte Kennung und die Namen der {_personen(daten)} durch "
            satz += ERSETZEN_TEXT[behandlung]
            satz += ("Es schützt nur Namen, die auf der Liste stehen; andere Namen und der übrige Text gehen "
                     "unverändert hinaus. ")
        else:
            satz += "Das Gateway ersetzt jede erkannte Kennung durch " + ERSETZEN_TEXT[behandlung]
            satz += "Namen ersetzt es nicht (keine Personenliste); der übrige Text geht unverändert hinaus. "
    if behandlung == "verweigern":
        satz += "Die Anfrage wird verweigert."
    elif "modell" not in k:
        satz += (f"Die Anfrage soll an ein Modell ab Modellweg {k['modellweg']}; noch kein Modell eingetragen "
                 "(model-register), bis dahin gibt es kein Gateway.")
    elif behandlung == "umleiten":
        satz += f"Die Anfrage geht immer an {k['modell']}."
    else:
        satz += f"Die Anfrage geht an ein Modell ab Modellweg {k['modellweg']}, sonst an {k['modell']}."
    if r.get("aktion") == "protokollieren":
        satz = "Nur protokolliert, nicht behandelt. " + satz
    return [satz, "", r["meldung"].strip()]


def kompiliere(rules: Path, ziel: Path, *, installpfad: str = INSTALLPFAD,
               python: str = "python3", protokoll: str = PROTOKOLL,
               gateway_protokoll: str = GATEWAY_PROTOKOLL) -> dict:
    """Prüft rules.yaml und schreibt das Regelpaket nach `ziel`; gibt das geprüfte Regelwerk zurück.
    Wirft RegelwerkFehler."""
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
    if regelwerk.mit_gateway(daten):
        (ziel / "gateway").mkdir(exist_ok=True)
        (ziel / "gateway" / "config.yaml").write_text(litellm_config(daten), encoding="utf-8")
        (ziel / "gateway" / "kette.json").write_text(_json(kette_stand(daten, gateway_protokoll)), encoding="utf-8")
        for name in GATEWAY_DATEIEN:
            shutil.copyfile(GATEWAY_QUELLE / name, ziel / "gateway" / name)
    (ziel / "REGELN.md").write_text(regeltext(daten), encoding="utf-8")
    return daten


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="guardrails.compiler", description=__doc__.splitlines()[0])
    p.add_argument("rules", type=Path)
    p.add_argument("ziel", type=Path)
    p.add_argument("--installpfad", default=INSTALLPFAD)
    p.add_argument("--python", default="python3")
    p.add_argument("--gateway-protokoll", default=GATEWAY_PROTOKOLL)
    args = p.parse_args(argv)
    try:
        daten = kompiliere(args.rules, args.ziel, installpfad=args.installpfad, python=args.python,
                           gateway_protokoll=args.gateway_protokoll)
    except regelwerk.RegelwerkFehler as fehler:
        for f in fehler.fehler:
            print(f"{args.rules}: {f}", file=sys.stderr)
        return 1
    offen = regelwerk.ohne_modell(daten)
    if offen:
        print(f"Regelpaket in {args.ziel}, ohne Gateway: Schutzklassen ohne Modell ({', '.join(offen)}), "
              "die Modelle trägt model-register ein")
    else:
        print(f"Regelpaket in {args.ziel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
