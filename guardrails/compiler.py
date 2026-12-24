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
- `opencode/opencode.json` und `opencode/leitplanken/index.js`: verwaltete Konfiguration für OpenCode
  (nach `/etc/opencode/`): Plugin, das vor Werkzeugaufrufen den Hook-Kern fragt, dazu `policies`
  (Anbieter erst alle gesperrt, dann nur das Gateway; nur das eigene Plugin; gesperrte Dateien und ein
  grobes Netz für Shell-Befehle, falls das Plugin nicht lädt).
- `codex/requirements.toml`: verwaltete Vorgaben für Codex (nach `/etc/codex/`): nur verwaltete Hooks,
  Hook sperrt auch bei eigenem Fehler, Anbieter und Adresse fest, Präfixregeln, Lesesperre.
- `REGELN.md`: der Regeltext mit der Wirkung jeder Regel und den Grenzen je Agent, zuletzt erzeugt.

`--gateway <adresse>` legt in allen drei Agenten das Gateway als einzigen Anbieter fest; ohne die
Option bleibt der Anbieter frei. Belege der Formate: docs/research/2026-12-24-adapter-opencode-codex.md,
echter Lauf: tests/test_adapter_docker.py.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from urllib.parse import urlparse

import yaml

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from guardrails import regelwerk  # noqa: E402
from guardrails.gateway import kette  # noqa: E402
from guardrails.hook import kern  # noqa: E402

HOOK_QUELLE = Path(__file__).resolve().parent / "hook"
HOOK_DATEIEN = ("kern.py", "claude_code.py", "codex.py", "opencode.py")
GATEWAY_QUELLE = Path(__file__).resolve().parent / "gateway"
GATEWAY_DATEIEN = ("leitplanken.py", "kette.py", "pseudonym.py")
INSTALLPFAD = "/etc/claude-code/mentor-skills-guardrails"
PROTOKOLL = "~/.local/state/mentor-skills-guardrails/protokoll.jsonl"
GATEWAY_PROTOKOLL = "/var/log/mentor-skills-guardrails/gateway.jsonl"
KOPF = "Erzeugt vom Compiler der Leitplanken aus rules.yaml. Nicht von Hand ändern."
# Anbieter-ID des Gateways in OpenCode und Codex; der Schlüssel der Person liegt wie im IT-Kit in
# einer Datei mit Rechten 600 unter ihrem Heimordner.
ANBIETER, ANBIETER_NAME = "firmengateway", "Firmen-Gateway"
SCHLUESSEL = ".config/ki-gateway/schluessel"
# Neutrales Werkzeug -> Name im Matcher von Codex. Codex hat kein Lesewerkzeug, es liest über die Shell.
CODEX_WERKZEUGE = {"Bash": "Bash", "Edit": "apply_patch", "Write": "apply_patch"}
# Netz unter dem Hook je Prüfung: greift, wenn der Hook nicht läuft (OpenCode lädt ein kaputtes Plugin
# nicht und läuft weiter; Codex vor 0.173.0 wertet einen Absturz nicht als Sperre). Grob und nur am
# Anfang des Befehls: Die genaue Prüfung bleibt beim Kern. Kein Muster darf ein erlaubtes Beispiel
# treffen (tests/test_adapter.py). OpenCode: `*` steht für beliebige Zeichen, geprüft wird jeder
# Teilbefehl als Rohtext. Codex: Wortfolge am Anfang.
NETZ = {
    "force-push": {
        "opencode": ["git push --force*", "git push * --force*", "git push -f*", "git push * -f*",
                     "git push --mirror*", "git push * --mirror*", "git push * +*"],
        "codex": [[{"token": "git"}, {"token": "push"},
                   {"any_of": ["--force", "--force-with-lease", "--force-if-includes", "--mirror", "-f"]}]],
    },
}
CODEX_MINDESTENS = "0.176.0"  # docs/research/2026-12-24-adapter-opencode-codex.md, „Unterschiede“
# Ordner des Plugins (OpenCode nimmt in `plugins` nur Ordner) außerhalb von /etc/opencode/plugins/,
# sonst lädt OpenCode es zweimal und wertet das zweite als Fehler.
OPENCODE_PLUGIN = "/etc/opencode/leitplanken"
# Neutrales Werkzeug -> Aktion in tool.use; edit gilt in OpenCode auch für write und patch.
OPENCODE_AKTION = {"Read": "read", "Edit": "edit", "Write": "edit"}
# Neutrales Werkzeug -> Name des Werkzeugs in OpenCode 2.x, auf das das Plugin lauscht.
OPENCODE_WERKZEUGE = {"Bash": "shell", "Read": "read", "Edit": "edit", "Write": "write"}
OPENCODE_FRIST_MS = 10000  # OpenCode setzt selbst keine Frist für den Hook


def _json(daten) -> str:
    return json.dumps(daten, ensure_ascii=False, indent=2) + "\n"


def hook_regeln(daten: dict) -> list[dict]:
    return [{k: r[k] for k in ("id", "aktion", "pruefung", "meldung")}
            for r in daten["regeln"] if r["durchsetzung"] == "hook"]


def _hook_werkzeuge(daten: dict) -> list[str]:
    """Die agentenneutralen Werkzeuge, auf die der Hook lauschen muss."""
    return sorted({w for r in hook_regeln(daten) for w in kern.PRUEFUNGEN[r["pruefung"]]["werkzeuge"]})


def _netz(daten: dict, agent: str) -> list[tuple[dict, object]]:
    """(Regel, Muster) für jede sperrende Hook-Regel, deren Prüfung ein Netz hat."""
    return [(r, m) for r in hook_regeln(daten) if r["aktion"] == "sperren"
            for m in NETZ.get(r["pruefung"], {}).get(agent, [])]


def _gesperrte_dateien(daten: dict) -> list[tuple[str, str]]:
    """(neutrales Werkzeug, Dateiname) aus den Sperren der Form `**/<name>`."""
    return [(r["sperre"]["werkzeug"], m[3:])
            for r in daten["regeln"] if r["durchsetzung"] == "sperre" for m in r["sperre"]["muster"]]


def _grundmodell(daten: dict) -> str | None:
    """Das Modell der Grundklasse: Vorgabe in OpenCode und Codex, das Gateway leitet je Klasse um."""
    if not regelwerk.mit_gateway(daten):
        return None
    return next(k["modell"] for k in daten["schutzklassen"] if k["id"] == regelwerk.grundklasse(daten))


def gateway_adresse(adresse: str | None) -> str | None:
    """Die Adresse des Firmen-Gateways ohne / am Ende; wirft RegelwerkFehler, wenn sie keine ist."""
    if adresse is None:
        return None
    teile = urlparse(adresse)
    if teile.scheme not in ("https", "http") or not teile.hostname or " " in adresse or teile.query:
        raise regelwerk.RegelwerkFehler([f"--gateway: {adresse!r} ist keine Gateway-Adresse (https://<host>)"])
    return adresse.rstrip("/")


def claude_code(daten: dict, installpfad: str, python: str, gateway: str | None = None) -> dict:
    deny = [f"{r['sperre']['werkzeug']}({m})"
            for r in daten["regeln"] if r["durchsetzung"] == "sperre" for m in r["sperre"]["muster"]]
    werkzeuge = _hook_werkzeuge(daten)
    einstellungen = {}
    if gateway:  # fester Ausgang wie im IT-Kit: nur genau diese Adresse (allowedProviders ab 2.1.285)
        einstellungen.update(env={"ANTHROPIC_BASE_URL": gateway}, allowedProviders=["customEndpoint"])
    einstellungen |= {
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


def _toml(wert) -> str:
    """Ein Wert in TOML: Zeichenkette (JSON-Schreibweise ist gültiges TOML), Wahrheitswert, Zahl,
    Liste oder Inline-Tabelle."""
    if isinstance(wert, bool):
        return "true" if wert else "false"
    if isinstance(wert, int):
        return str(wert)
    if isinstance(wert, str):
        return json.dumps(wert, ensure_ascii=False)
    if isinstance(wert, list):
        return "[" + ", ".join(_toml(w) for w in wert) + "]"
    return "{ " + ", ".join(f"{k} = {_toml(v)}" for k, v in wert.items()) + " }"


def _abschnitt(kopf: str, werte: dict) -> list[str]:
    return ["", kopf, *(f"{k} = {_toml(v)}" for k, v in werte.items())]


def codex(daten: dict, installpfad: str, python: str, gateway: str | None) -> str:
    """requirements.toml für Codex (Mindestversion CODEX_MINDESTENS): nur verwaltete Hooks, der Hook
    sperrt auch bei eigenem Fehler, und mit Gateway-Adresse genau ein Anbieter mit fester Adresse."""
    zeilen = [f"# {KOPF}", f"# Gehört nach /etc/codex/requirements.toml. Mindestversion Codex {CODEX_MINDESTENS}: "
              "ältere Versionen verwerfen onFailure und allowed_model_providers still.",
              "allow_managed_hooks_only = true",
              f"allowed_sandbox_modes = {_toml(['read-only', 'workspace-write'])}"]
    if gateway:
        zeilen += [f"model_provider = {_toml(ANBIETER)}", f"allowed_model_providers = {_toml([ANBIETER])}"]
        zeilen += _abschnitt(f"[model_providers.{ANBIETER}]", {
            "name": ANBIETER_NAME, "base_url": f"{gateway}/v1", "wire_api": "responses"})
        zeilen += _abschnitt(f"[model_providers.{ANBIETER}.auth]", {
            "command": "/bin/sh", "args": ["-c", f'cat "$HOME/{SCHLUESSEL}"'], "timeout_ms": 5000})
        if modell := _grundmodell(daten):
            zeilen += _abschnitt("[models.new_thread]", {"model": modell})
    zeilen += _abschnitt("[features]", {"hooks": True})
    matcher = sorted({CODEX_WERKZEUGE[w] for w in _hook_werkzeuge(daten) if w in CODEX_WERKZEUGE})
    if matcher:
        zeilen += _abschnitt("[[hooks.PreToolUse]]", {"matcher": "|".join(matcher)})
        zeilen += _abschnitt("[[hooks.PreToolUse.hooks]]", {
            "type": "command", "command": f'{python} "{installpfad.rstrip("/")}/codex.py"', "timeout": 30,
            "statusMessage": "Leitplanken prüfen", "onFailure": "block"})
    netz = [{"pattern": m, "decision": "forbidden", "justification": r["meldung"].strip()}
            for r, m in _netz(daten, "codex")]
    if netz:
        zeilen += ["", "[rules]", "prefix_rules = [", *(f"  {_toml(n)}," for n in netz), "]"]
    # Wirkt nur mit laufendem Sandkasten; ohne ihn startet Codex mit deny_read keine Sitzung. Muster ab
    # der Wurzel (`/**/`) lehnt Codex ab, darum nur unter dem Heimordner.
    lesen = [f"~/**/{name}" for werkzeug, name in _gesperrte_dateien(daten) if werkzeug == "Read"]
    if lesen:
        zeilen += _abschnitt("[permissions.filesystem]", {"deny_read": lesen})
    return "\n".join(zeilen) + "\n"


def _policy(aktion: str, ressource: str, wirkung: str) -> dict:
    return {"action": aktion, "resource": ressource, "effect": wirkung}


def opencode(daten: dict, gateway: str | None) -> dict:
    """Verwaltete opencode.json (/etc/opencode/opencode.json): schlägt Nutzer- und Projektdateien,
    eine verwaltete Sperre kann niemand aufheben. Das Plugin trägt den Kern; lädt es nicht, läuft
    OpenCode weiter, darum hängen Anbieter, Plugin und die gröbsten Sperren auch in `policies`."""
    konfig = {"$schema": "https://opencode.ai/config.json"}
    regeln = []
    if gateway:
        if modell := _grundmodell(daten):
            konfig["model"] = f"{ANBIETER}/{modell}"
        konfig["providers"] = {ANBIETER: {
            "name": ANBIETER_NAME, "package": "@opencode/ai/providers/openai-compatible",
            "settings": {"baseURL": f"{gateway}/v1", "apiKey": f"{{file:~/{SCHLUESSEL}}}"},
            "models": {m["name"]: {"name": m["name"]} for m in daten.get("modelle") or []},
        }}
        regeln += [_policy("provider.use", "*", "deny"), _policy("provider.use", ANBIETER, "allow")]
    konfig["plugins"] = [OPENCODE_PLUGIN]
    regeln += [_policy("plugin.use", "*", "deny"), _policy("plugin.use", OPENCODE_PLUGIN, "allow")]
    for werkzeug, name in _gesperrte_dateien(daten):
        # Pfade im Projekt kommen relativ (`.env`, `app/.env`), außerhalb absolut.
        regeln += [_policy("tool.use", f"{OPENCODE_AKTION[werkzeug]}:{m}", "deny") for m in (name, f"*/{name}")]
    regeln += [_policy("tool.use", f"shell:{m}", "deny") for _, m in _netz(daten, "opencode")]
    konfig["policies"] = regeln
    return konfig


def opencode_plugin(daten: dict, installpfad: str, python: str) -> str:
    """index.js des Plugins: die Vorlage mit Python, Adapter, Werkzeugen der Hook-Regeln und Frist."""
    stand = {"python": python, "adapter": f"{installpfad.rstrip('/')}/opencode.py",
             "werkzeuge": sorted({OPENCODE_WERKZEUGE[w] for w in _hook_werkzeuge(daten)}),
             "frist_ms": OPENCODE_FRIST_MS}
    vorlage = (HOOK_QUELLE / "opencode_plugin.js").read_text(encoding="utf-8")
    return f"// {KOPF}\n" + vorlage.replace("__STAND__", json.dumps(stand, ensure_ascii=False), 1)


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


def regeltext(daten: dict, gateway: str | None = None) -> str:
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
    return "\n".join(zeilen + _agenten_text(daten, gateway))


def _agenten_text(daten: dict, gateway: str | None) -> list[str]:
    """Wie das Paket in den drei Agenten wirkt, mit den Grenzen, die kein Beispiel zeigt."""
    if gateway:
        ausgang = (f"Claude Code, OpenCode und Codex erreichen Modelle nur über das Gateway {gateway}; "
                   "andere Anbieter sind gesperrt.")
    else:
        ausgang = ("Ohne Gateway-Adresse im Aufruf des Compilers ist kein Anbieter festgelegt: Die Agenten "
                   "dürfen jedes Modell nutzen.")
    zeilen = ["## Agenten", "", ausgang, "",
              "- Claude Code: verwaltete Einstellungen mit Sperrliste und Hook.",
              "- OpenCode (ab 2.4.4): verwaltete opencode.json mit Plugin und `policies`. Lädt das Plugin nicht, "
              "läuft OpenCode weiter; dann halten nur die `policies` (Anbieter, Plugin, gesperrte Dateien und ein "
              "grobes Netz für Shell-Befehle).",
              f"- Codex ab {CODEX_MINDESTENS}: verwaltete requirements.toml mit Hook (`onFailure = \"block\"`), "
              "Anbieter und Präfixregeln. Ältere Versionen laden die Datei, verwerfen aber still den Schutz bei "
              "einem Fehler des Hooks und die Liste der Anbieter. Das Modell der Grundklasse ist nur die "
              "Vorgabe der Oberfläche; `codex exec` schickt ohne `-m <modell>` den eigenen Standardnamen, den "
              "das Gateway nicht kennt."]
    if any(w == "Read" for w, _ in _gesperrte_dateien(daten)):
        zeilen.append("- Codex hat kein Lesewerkzeug: Gesperrte Dateien schützt dort nur `deny_read`, nur unter "
                      "dem Heimordner und nur mit laufendem Sandkasten von Codex. Ohne nutzbaren Sandkasten "
                      "startet Codex mit dieser Sperre keine Sitzung.")
    zeilen += ["- Grenze in OpenCode und Codex: Befehle, die der Mensch selbst mit `!` eingibt, sieht kein Hook.",
               ""]
    return zeilen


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
               gateway_protokoll: str = GATEWAY_PROTOKOLL, gateway: str | None = None) -> dict:
    """Prüft rules.yaml und schreibt das Regelpaket nach `ziel`; gibt das geprüfte Regelwerk zurück.
    `gateway` ist die Adresse des Firmen-Gateways (ohne /v1); ohne sie legt das Paket keinen Anbieter
    fest. Wirft RegelwerkFehler."""
    daten = regelwerk.pruefe_datei(Path(rules))
    gateway = gateway_adresse(gateway)
    ziel = Path(ziel)
    (ziel / "claude-code").mkdir(parents=True, exist_ok=True)
    (ziel / "hook").mkdir(exist_ok=True)
    (ziel / "claude-code" / "managed-settings.json").write_text(
        _json(claude_code(daten, installpfad, python, gateway)), encoding="utf-8")
    for name in HOOK_DATEIEN:
        shutil.copyfile(HOOK_QUELLE / name, ziel / "hook" / name)
    (ziel / "hook" / "regeln.json").write_text(
        _json({"hinweis": KOPF, "protokoll": protokoll, "regeln": hook_regeln(daten)}), encoding="utf-8")
    (ziel / "opencode" / "leitplanken").mkdir(parents=True, exist_ok=True)
    (ziel / "opencode" / "opencode.json").write_text(_json(opencode(daten, gateway)), encoding="utf-8")
    (ziel / "opencode" / "leitplanken" / "index.js").write_text(
        opencode_plugin(daten, installpfad, python), encoding="utf-8")
    (ziel / "codex").mkdir(exist_ok=True)
    (ziel / "codex" / "requirements.toml").write_text(codex(daten, installpfad, python, gateway), encoding="utf-8")
    if regelwerk.mit_gateway(daten):
        (ziel / "gateway").mkdir(exist_ok=True)
        (ziel / "gateway" / "config.yaml").write_text(litellm_config(daten), encoding="utf-8")
        (ziel / "gateway" / "kette.json").write_text(_json(kette_stand(daten, gateway_protokoll)), encoding="utf-8")
        for name in GATEWAY_DATEIEN:
            shutil.copyfile(GATEWAY_QUELLE / name, ziel / "gateway" / name)
    (ziel / "REGELN.md").write_text(regeltext(daten, gateway), encoding="utf-8")
    return daten


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="guardrails.compiler", description=__doc__.splitlines()[0])
    p.add_argument("rules", type=Path)
    p.add_argument("ziel", type=Path)
    p.add_argument("--installpfad", default=INSTALLPFAD)
    p.add_argument("--python", default="python3")
    p.add_argument("--gateway-protokoll", default=GATEWAY_PROTOKOLL)
    p.add_argument("--gateway", help="Adresse des Firmen-Gateways (https://<host>); legt in Claude Code, "
                   "OpenCode und Codex den einzigen Anbieter fest")
    args = p.parse_args(argv)
    try:
        daten = kompiliere(args.rules, args.ziel, installpfad=args.installpfad, python=args.python,
                           gateway_protokoll=args.gateway_protokoll, gateway=args.gateway)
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
    if not args.gateway:
        print("Ohne --gateway: Claude Code, OpenCode und Codex dürfen jeden Anbieter nutzen; "
              "die Adresse des Gateways gehört in den Aufruf")
    return 0


if __name__ == "__main__":
    sys.exit(main())
