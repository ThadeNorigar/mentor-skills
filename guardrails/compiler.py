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
import copy
import hashlib
import json
import re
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
HOOK_DATEIEN = ("kern.py", "claude_code.py", "codex.py", "opencode.py", "selbsttest.py", "regelstand.py")
GATEWAY_QUELLE = Path(__file__).resolve().parent / "gateway"
GATEWAY_DATEIEN = ("leitplanken.py", "kette.py", "pseudonym.py")
INSTALLPFAD = "/etc/claude-code/mentor-skills-guardrails"
# Teil des Pakets -> Zielpfad auf jedem Rechner des Teams (Linux und WSL2); hook/ geht nach --installpfad,
# gateway/ nach /app/leitplanken/ im Gateway. Der Selbsttest prüft genau diese Pfade.
ZIELE = {"claude-code/managed-settings.json": "/etc/claude-code/managed-settings.json",
         "codex/requirements.toml": "/etc/codex/requirements.toml",
         "opencode/opencode.json": "/etc/opencode/opencode.json",
         "opencode/leitplanken/index.js": "/etc/opencode/leitplanken/index.js",
         "opencode/leitplanken/tui.js": "/etc/opencode/leitplanken/tui.js"}
GATEWAY_ZIEL = "/app/leitplanken/"
# Einzelplatz: gateway/ bleibt im Paket; die Compose-Datei im Ordner des Gateways bindet es dort ein (kein Kopieren).
EINZELPLATZ_GATEWAY_ZIEL = "paket/gateway/ im Ordner des Gateways"
PROTOKOLL = "~/.local/state/mentor-skills-guardrails/protokoll.jsonl"
GATEWAY_PROTOKOLL = "/var/log/mentor-skills-guardrails/gateway.jsonl"
KOPF = "Erzeugt vom Compiler der Leitplanken aus rules.yaml. Nicht von Hand ändern."
# Steht neben dem Paket, das build_package.py (Skill rollout) baut: Prüfsumme von rules.yaml und die Bauoptionen.
# status.py (/guardrails) erkennt daran ein veraltetes Paket. Der Compiler selbst schreibt die Datei nicht.
STAND = "stand.json"
# Feld in model_info jedes Modells der Gateway-Konfiguration: die Paketkennung (paket_kennung).
KENNUNG_FELD = "leitplanken_paket"
# Anbieter-ID des Gateways in OpenCode und Codex; der Schlüssel der Person liegt wie im IT-Kit in
# einer Datei mit Rechten 600 unter ihrem Heimordner.
ANBIETER, ANBIETER_NAME = "firmengateway", "Firmen-Gateway"
SCHLUESSEL = ".config/ki-gateway/schluessel"
SCHLUESSEL_ORDNER = SCHLUESSEL.rsplit("/", 1)[0]
# Hook-Regel, die der Compiler mit --gateway selbst einbindet (q62.20): Die Schlüsseldatei und ihr Pfad entstehen
# erst mit --gateway, und kein Regelwerk soll sie vergessen oder streichen können. apiKeyHelper (Claude Code), der
# auth-Befehl (Codex) und {file:...} (OpenCode) lesen den Schlüssel ohne Werkzeugaufruf, der Hook sieht sie nicht.
# Steht in rules.yaml schon eine sperrende Regel mit derselben Prüfung, gilt sie statt dieser; eine, die nur
# protokolliert, schwächt sie nicht ab.
GATEWAY_REGEL = {
    "id": "kein-gateway-schluessel-lesen",
    "titel": "Den Schlüssel des Firmen-Gateways nicht lesen",
    "durchsetzung": "hook",
    "aktion": "sperren",
    "pruefung": "gateway-key-read",
    "herkunft": "compiler",
    "meldung": f"Der Schlüssel des Firmen-Gateways unter ~/{SCHLUESSEL_ORDNER} ist für den Agenten "
               "gesperrt (Regel kein-gateway-schluessel-lesen); Claude Code, Codex und OpenCode lesen ihn selbst.",
    "ohne_person": "Ohne Person gibt es kein Ja: Schreib den Pfad direkt in den Befehl, ohne Variable, Befehlsausgabe "
                   "oder xargs. Dann prüft der Hook ihn selbst.",
    "beispiele": {
        "gesperrt": [{"werkzeug": "Read", "pfad": f"~/{SCHLUESSEL}"},
                     {"werkzeug": "Bash", "befehl": f"cat ~/{SCHLUESSEL}"},
                     {"werkzeug": "Bash", "befehl": f"tr -d '\\r\\n' < \"$HOME/{SCHLUESSEL}\""},
                     {"werkzeug": "Bash", "befehl": f"cat {SCHLUESSEL}"},
                     # Ein Suchmuster von find, das auf den Ordner zeigt, sperrt, egal wohin die Liste geht.
                     {"werkzeug": "Bash", "befehl": "find ~ -path '*/ki-*' -exec cat {} +"},
                     {"werkzeug": "Bash", "befehl": "find ~ -path '*/ki-*' | xargs cat"}],
        "erlaubt": [{"werkzeug": "Read", "pfad": "~/.config/git/config"},
                    {"werkzeug": "Bash", "befehl": f"ls ~/{SCHLUESSEL_ORDNER}"},
                    {"werkzeug": "Bash", "befehl": "cat ~/.config/git/config"},
                    {"werkzeug": "Bash", "befehl": "grep -r TODO src"}],
        # Der Pfad steht erst beim Ausführen fest: Mit Person fragt der Agent, ohne Person sperrt der Hook (ADR 0018).
        "unklar": [{"werkzeug": "Bash", "befehl": "cat ~/.config/$D/schluessel"},
                   {"werkzeug": "Bash", "befehl": "grep -r geheim ~/.config"},
                   {"werkzeug": "Bash", "befehl": "find . -name '*.json' | xargs cat"}],
    },
}
# Neutrales Werkzeug -> Name im Matcher von Codex. Codex hat kein Lesewerkzeug, es liest über die Shell.
CODEX_WERKZEUGE = {"Bash": "Bash", "Edit": "apply_patch", "Write": "apply_patch", "Patch": "apply_patch"}
# Neutrale Werkzeuge, die Claude Code hat; `Patch` (apply_patch) gibt es nur in Codex.
CLAUDE_WERKZEUGE = ("Bash", "Read", "Edit", "Write")
# Netz unter dem Hook je Prüfung: greift, wenn der Hook nicht läuft (OpenCode lädt ein kaputtes Plugin
# nicht und läuft weiter; Codex vor 0.173.0 wertet einen Absturz nicht als Sperre). Grob und nur am
# Anfang des Befehls: Die genaue Prüfung bleibt beim Kern. Kein Muster darf ein erlaubtes Beispiel
# treffen (tests/test_adapter.py). OpenCode: Ressource von `tool.use` (`shell:` jeder Teilbefehl als
# Rohtext, `edit:` auch write und patch), `*` steht für beliebige Zeichen. Codex: Wortfolge am Anfang.
# Ohne Netz: ssh-read (kein Muster lässt *.pub frei; deny_read in Codex sperrte auch ssh selbst),
# hooks-path in Codex (die Wortfolge träfe auch das Lesen), managed-config-write in Codex (apply_patch hat
# keine Präfixregeln; der Sandkasten schreibt ohnehin nicht nach /etc).
NETZ = {
    "force-push": {
        "opencode": ["shell:git push --force*", "shell:git push * --force*", "shell:git push -f*",
                     "shell:git push * -f*", "shell:git push --mirror*", "shell:git push * --mirror*",
                     "shell:git push * +*"],
        "codex": [[{"token": "git"}, {"token": "push"},
                   {"any_of": ["--force", "--force-with-lease", "--force-if-includes", "--mirror", "-f"]}]],
    },
    "recursive-rm": {
        "opencode": ["shell:rm -r*", "shell:rm -R*", "shell:rm -fr*", "shell:rm -fR*", "shell:rm -Rf*",
                     "shell:rm --recursive*", "shell:rm * -r*", "shell:rm * -R*"],
        "codex": [[{"token": "rm"}, {"any_of": ["-r", "-R", "-rf", "-fr", "-Rf", "-fR", "-rF", "-Fr", "--recursive"]}]],
    },
    "commit-no-verify": {
        # Nur direkt hinter commit: `* -n*` träfe auch Commit-Texte wie -m "Notiz -nur Test".
        "opencode": ["shell:git commit -n*", "shell:git commit -an*", "shell:git commit --no-verify*"],
        "codex": [[{"token": "git"}, {"token": "commit"},
                   {"any_of": ["-n", "--no-verify", "-an", "-na", "-anm", "-qn", "-vn", "-sn"]}]],
    },
    "hooks-path": {
        "opencode": ["shell:git -c core.hooksPath*", "shell:git config core.hooksPath *",
                     "shell:git config * core.hooksPath *"],
    },
    "docker-volumes": {
        "opencode": ["shell:docker volume rm *", "shell:docker volume remove *", "shell:docker volume prune*",
                     "shell:docker system prune *--volumes*", "shell:docker compose down *-v*",
                     "shell:docker-compose down *-v*"],
        "codex": [[{"token": "docker"}, {"token": "volume"}, {"any_of": ["rm", "remove", "prune"]}],
                  [{"token": "docker"}, {"token": "compose"}, {"token": "down"}, {"any_of": ["-v", "--volumes"]}],
                  [{"token": "docker-compose"}, {"token": "down"}, {"any_of": ["-v", "--volumes"]}],
                  [{"token": "docker"}, {"token": "system"}, {"token": "prune"}, {"token": "--volumes"}]],
    },
    "managed-config-write": {
        "opencode": ["edit:/etc/claude-code/*", "edit:/etc/codex/*", "edit:/etc/opencode/*", "edit:/etc/git-hooks/*"],
    },
    # Nur das Lesewerkzeug: {file:...} liest ohne tool.use. Shell ohne Netz (ls soll frei bleiben); Codex ohne
    # Netz, weil deny_read Codex ohne nutzbaren Sandkasten am Start hindert.
    "gateway-key-read": {
        "opencode": ["read:*/.config/ki-gateway/*", "read:.config/ki-gateway/*"],
    },
}
# Claude Code liest das Modell aus ANTHROPIC_MODEL und die Aliase haiku, sonnet, opus aus diesen
# Variablen; alle zeigen auf das Modell der Grundklasse, damit kein Name ankommt, den das Gateway nicht kennt.
CLAUDE_MODELL_VARIABLEN = ("ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_HAIKU_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL",
                           "ANTHROPIC_DEFAULT_OPUS_MODEL")
# Ältestes Claude Code, in dem onFailure des Hooks im echten Lauf sperrte (2.1.307 und 2.1.319 geprüft,
# docs/research/2026-12-24-claude-code-rollout.md).
CLAUDE_CODE_MINDESTENS = "2.1.307"
CODEX_MINDESTENS = "0.176.0"  # docs/research/2026-12-24-adapter-opencode-codex.md, „Unterschiede“
OPENCODE_MINDESTENS = "2.4.4"  # geprüfte Version (tests/test_adapter_docker.py)
MINDESTENS = {"claude-code": CLAUDE_CODE_MINDESTENS, "codex": CODEX_MINDESTENS, "opencode": OPENCODE_MINDESTENS}
DOMAIN = re.compile(r"^(\*\.)?[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$")
# Ordner des Plugins (OpenCode nimmt in `plugins` nur Ordner) außerhalb von /etc/opencode/plugins/,
# sonst lädt OpenCode es zweimal und wertet das zweite als Fehler.
OPENCODE_PLUGIN = "/etc/opencode/leitplanken"
# Neutrales Werkzeug -> Aktion in tool.use; edit gilt in OpenCode auch für write und patch.
OPENCODE_AKTION = {"Read": "read", "Edit": "edit", "Write": "edit"}
# Neutrales Werkzeug -> Name des Werkzeugs in OpenCode 2.x, auf das das Plugin lauscht.
OPENCODE_WERKZEUGE = {"Bash": "shell", "Read": "read", "Edit": "edit", "Write": "write"}
OPENCODE_FRIST_MS = 10000  # OpenCode setzt selbst keine Frist für den Hook
# Regelstand beim Sitzungsstart (q62.22): nur melden. Nicht bei compact (Rauschen mitten in der Arbeit). Frist in
# Sekunden; regelstand.py fragt das Gateway selbst nur 3 Sekunden. Codex wartet mit dem ersten Zug auf den Hook und
# verwirft ihn bei onFailure = "block" (docs/research/2026-12-25-sessionstart-regelstand.md).
REGELSTAND_MATCHER = "startup|resume|clear"
REGELSTAND_FRIST = 10


def _regelstand_befehl(installpfad: str, python: str, agent: str) -> str:
    return f'{python} "{installpfad.rstrip("/")}/regelstand.py" --agent {agent}'


def _json(daten) -> str:
    return json.dumps(daten, ensure_ascii=False, indent=2) + "\n"


def mit_gateway_regel(daten: dict, gateway: str | None) -> dict:
    """Das Regelwerk, aus dem das Paket entsteht: mit Gateway-Adresse kommt eine Kopie von GATEWAY_REGEL dazu, außer
    rules.yaml trägt schon eine sperrende Hook-Regel mit derselben Prüfung."""
    if not gateway or any(r.get("pruefung") == GATEWAY_REGEL["pruefung"] and r.get("durchsetzung") == "hook"
                          and r.get("aktion") == "sperren" for r in daten["regeln"]):
        return daten
    return {**daten, "regeln": [*daten["regeln"], copy.deepcopy(GATEWAY_REGEL)]}


def netz(regel: dict, agent: str) -> list:
    """Netz einer Hook-Regel für `agent`: aus NETZ, bei einer Prüfung mit `befehle` aus den Befehlen der Firma (q62.31),
    je Befehl seine Wörter am Anfang."""
    if not kern.PRUEFUNGEN[regel["pruefung"]].get("befehle"):
        return NETZ.get(regel["pruefung"], {}).get(agent, [])
    woerter = [[kern._name(w[0]), *w[1:]] for w in map(kern.einfache_woerter, regel["befehle"])]  # wie der Hook
    return [f"shell:{' '.join(w)}*" for w in woerter] if agent == "opencode" else [[{"token": x} for x in w] for w in woerter]


def hook_regeln(daten: dict) -> list[dict]:
    """Die Hook-Regeln für regeln.json. Eine Regel mit Freigabe trägt für Codex die Muster seiner Befehlsregel
    (`codex_frage`): Nur Befehle, die eines davon trifft, kann Codex die Person fragen."""
    return [{**{k: r[k] for k in ("id", "aktion", "pruefung", "befehle", "meldung", "ohne_person") if k in r},
             **({"codex_frage": netz(r, "codex")} if r["aktion"] == "freigabe" else {})}
            for r in daten["regeln"] if r["durchsetzung"] == "hook"]


def _hook_werkzeuge(daten: dict) -> list[str]:
    """Die agentenneutralen Werkzeuge, auf die der Hook lauschen muss."""
    return sorted({w for r in hook_regeln(daten) for w in kern.PRUEFUNGEN[r["pruefung"]]["werkzeuge"]})


def _netz(daten: dict, agent: str, aktion: str = "sperren") -> list[tuple[dict, object]]:
    """(Regel, Muster) für jede Hook-Regel mit `aktion`, deren Prüfung ein Netz hat."""
    return [(r, m) for r in hook_regeln(daten) if r["aktion"] == aktion for m in netz(r, agent)]


def _gesperrte_dateien(daten: dict) -> list[tuple[str, str]]:
    """(neutrales Werkzeug, Dateiname) aus den Sperren der Form `**/<name>`."""
    return [(r["sperre"]["werkzeug"], m[3:])
            for r in daten["regeln"] if r["durchsetzung"] == "sperre" for m in r["sperre"]["muster"]]


def lesesperre(daten: dict, streng: bool) -> list[str]:
    """Die Ordner, die in der Stufe streng die Sandbox von Claude Code und Codex für jeden Shell-Befehl sperrt: je
    anhaltender Hook-Regel der Ordner ihrer Prüfung (`sandbox_ordner`, q62.30). In der normalen Stufe keine."""
    if not streng:
        return []
    ordner = [kern.PRUEFUNGEN[r["pruefung"]].get("sandbox_ordner") for r in anhaltende_hook_regeln(daten)]
    return list(dict.fromkeys(o for o in ordner if o))


# Agenten, deren Sandbox die Firma vorgibt und die Person nicht aufheben kann (Spike q62.29). OpenCode hat keine.
SANDBOX_AGENTEN = ["claude-code", "codex"]


def _grundmodell(daten: dict) -> str | None:
    """Das Modell der Grundklasse: Vorgabe in OpenCode und Codex, das Gateway leitet je Klasse um."""
    if not regelwerk.mit_gateway(daten):
        return None
    return next(k["modell"] for k in daten["schutzklassen"] if k["id"] == regelwerk.grundklasse(daten))


# Rechnernamen, unter denen ein Gateway auf demselben Rechner läuft (Einzelplatz, q62.23). 127.0.0.0/8 zählt ganz.
LOKALE_NAMEN = ("localhost", "::1")


def ist_lokal(adresse: str) -> bool:
    """Läuft das Gateway auf dem Rechner der Person (Einzelplatz)? Nur am Rechnernamen erkannt, nie am Schema."""
    name = urlparse(adresse).hostname or ""
    return name in LOKALE_NAMEN or re.fullmatch(r"127(\.\d{1,3}){3}", name) is not None


def gateway_adresse(adresse: str | None) -> str | None:
    """Die Adresse des Gateways ohne / am Ende; wirft RegelwerkFehler, wenn sie keine ist. http:// nur für ein
    Gateway auf demselben Rechner: Zu jedem anderen ginge der Schlüssel der Person unverschlüsselt durchs Netz."""
    if adresse is None:
        return None
    teile = urlparse(adresse)
    if teile.scheme not in ("https", "http") or not teile.hostname or " " in adresse or teile.query:
        raise regelwerk.RegelwerkFehler([f"--gateway: {adresse!r} ist keine Gateway-Adresse (https://<host>)"])
    if teile.scheme == "http" and not ist_lokal(adresse):
        raise regelwerk.RegelwerkFehler([f"--gateway: {adresse!r} braucht https; http:// gilt nur für ein Gateway auf "
                                         "diesem Rechner (http://127.0.0.1:4000, Einzelplatz)"])
    return adresse.rstrip("/")


def sandbox_netz(gateway: str, domains: tuple[str, ...]) -> list[str]:
    """Rechner, die Befehle in der Sandbox erreichen dürfen: das Gateway der Firma und `domains`. Ein Gateway auf
    demselben Rechner gehört nicht dazu; Claude Code spricht außerhalb der Sandbox mit ihm, und die Sandbox verweigert
    Befehlen jede Adresse des eigenen Rechners (docs/research/2026-12-30-sandbox-netz.md)."""
    return [*([] if ist_lokal(gateway) else [urlparse(gateway).hostname]), *domains]


def claude_code(daten: dict, installpfad: str, python: str, gateway: str | None = None,
                streng: bool = False, domains: tuple[str, ...] = ()) -> dict:
    """managed-settings.json. Mit Gateway: fester Ausgang, Schlüssel aus der Datei der Person, Modell der
    Grundklasse und nur eingetragene Modelle; `streng` schaltet die Sandbox ein und lässt nur das Gateway
    und `domains` ins Netz. Belegt mit Claude Code 2.1.319 in tests/test_adapter_docker.py."""
    deny = [f"{r['sperre']['werkzeug']}({m})"
            for r in daten["regeln"] if r["durchsetzung"] == "sperre" for m in r["sperre"]["muster"]]
    werkzeuge = [w for w in _hook_werkzeuge(daten) if w in CLAUDE_WERKZEUGE]
    einstellungen = {}
    if gateway:  # fester Ausgang: nur genau diese Adresse (allowedProviders ab 2.1.285)
        env = {"ANTHROPIC_BASE_URL": gateway}
        if modell := _grundmodell(daten):
            env |= {name: modell for name in CLAUDE_MODELL_VARIABLEN}
        env["CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"] = "1"
        einstellungen.update(env=env, allowedProviders=["customEndpoint"],
                             apiKeyHelper=f"tr -d '\\r\\n' < \"$HOME/{SCHLUESSEL}\"")
        if _grundmodell(daten):  # ohne die Liste erreicht `--model <fremd>` das Gateway
            einstellungen["availableModels"] = [m["name"] for m in daten["modelle"]]
        deny.append(f"Read(~/{SCHLUESSEL_ORDNER}/**)")
    einstellungen |= {
        "allowManagedHooksOnly": True,
        "allowManagedPermissionRulesOnly": True,
        "permissions": {"deny": deny, "disableBypassPermissionsMode": "disable"},
    }
    hooks = {}
    if werkzeuge:
        befehl = f'{python} "{installpfad.rstrip("/")}/claude_code.py"'
        hooks["PreToolUse"] = [{"matcher": "|".join(werkzeuge), "hooks": [
            {"type": "command", "command": befehl, "onFailure": "block"}]}]
    # Ohne onFailure: Ein Fehler beim Sitzungsstart sperrt in Claude Code ohnehin nicht, er wird nur gezeigt.
    hooks["SessionStart"] = [{"matcher": REGELSTAND_MATCHER, "hooks": [
        {"type": "command", "command": _regelstand_befehl(installpfad, python, "claude-code"),
         "timeout": REGELSTAND_FRIST}]}]
    einstellungen["hooks"] = hooks
    if streng:
        # autoAllowBashIfSandboxed: Ab 2.1.358 fragt sonst jeder Befehl nach, und claude -p führt keinen aus; der Hook
        # läuft weiter vor jedem Befehl. allowManagedReadPathsOnly: Ohne den Schalter hebt allowRead der Person die
        # Lesesperre auf (docs/research/2026-12-30-lesesperre-sandbox.md).
        einstellungen["sandbox"] = {
            "enabled": True, "allowUnsandboxedCommands": False, "failIfUnavailable": True,
            "autoAllowBashIfSandboxed": True,
            "network": {"allowManagedDomainsOnly": True,
                        "allowedDomains": sandbox_netz(gateway, domains)}}
        if ordner := lesesperre(daten, streng):
            einstellungen["sandbox"]["filesystem"] = {"denyRead": ordner, "allowManagedReadPathsOnly": True}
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


def codex(daten: dict, installpfad: str, python: str, gateway: str | None, streng: bool = False) -> str:
    """requirements.toml für Codex (Mindestversion CODEX_MINDESTENS): nur verwaltete Hooks, der Hook
    sperrt auch bei eigenem Fehler, und mit Gateway-Adresse genau ein Anbieter mit fester Adresse. `streng` sperrt
    dazu die Ordner aus `lesesperre` (in der normalen Stufe nicht, sonst findet ssh in Codex keinen Schlüssel)."""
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
    zeilen += _abschnitt("[[hooks.SessionStart]]", {"matcher": REGELSTAND_MATCHER})
    zeilen += _abschnitt("[[hooks.SessionStart.hooks]]", {
        "type": "command", "command": _regelstand_befehl(installpfad, python, "codex"), "timeout": REGELSTAND_FRIST,
        "statusMessage": "Regelstand prüfen", "onFailure": "continue"})
    # prompt-user: Codex fragt die Person für genau diesen Aufruf und merkt sich nichts; in codex exec und unter
    # approval never lehnt es ab. Den Hook selbst lässt Codex nicht fragen.
    netz = [{"pattern": m, "decision": "forbidden", "justification": r["meldung"].strip()}
            for r, m in _netz(daten, "codex")]
    netz += [{"pattern": m, "decision": "prompt-user", "justification": r["meldung"].strip()}
             for r, m in _netz(daten, "codex", "freigabe")]
    if netz:
        zeilen += ["", "[rules]", "prefix_rules = [", *(f"  {_toml(n)}," for n in netz), "]"]
    # Wirkt nur mit laufendem Sandkasten; ohne ihn startet Codex mit deny_read keine Sitzung. Muster ab
    # der Wurzel (`/**/`) lehnt Codex ab, darum nur unter dem Heimordner.
    lesen = [f"~/**/{name}" for werkzeug, name in _gesperrte_dateien(daten) if werkzeug == "Read"]
    lesen += lesesperre(daten, streng)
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
    regeln += [_policy("tool.use", m, "deny") for _, m in _netz(daten, "opencode")]
    # Freigabe: Lädt das Plugin nicht, fragt OpenCode selbst (Pflichtfrage, core/src/managed-policy.ts). Mit Plugin
    # fragt es bei diesen Befehlen zweimal; eine Sperre käme dagegen vor jeder Frage.
    regeln += [_policy("experimental.tool.auto", m, "deny") for _, m in _netz(daten, "opencode", regelwerk.FREIGABE)]
    konfig["policies"] = regeln
    return konfig


def _regelstand_aufruf(installpfad: str) -> list[str]:
    return [f"{installpfad.rstrip('/')}/regelstand.py", "--agent", "opencode"]


def opencode_plugin(daten: dict, installpfad: str, python: str) -> str:
    """index.js des Plugins: die Vorlage mit Python, Adapter, Werkzeugen der Hook-Regeln, Frist und Regelstand."""
    stand = {"python": python, "adapter": f"{installpfad.rstrip('/')}/opencode.py",
             "werkzeuge": sorted({OPENCODE_WERKZEUGE[w] for w in _hook_werkzeuge(daten) if w in OPENCODE_WERKZEUGE}),
             "frist_ms": OPENCODE_FRIST_MS, "regelstand": _regelstand_aufruf(installpfad)}
    vorlage = (HOOK_QUELLE / "opencode_plugin.js").read_text(encoding="utf-8")
    return f"// {KOPF}\n" + vorlage.replace("__STAND__", json.dumps(stand, ensure_ascii=False), 1)


def opencode_tui(installpfad: str, python: str) -> str:
    """tui.js, der Oberflächen-Teil des Plugins: zeigt den Regelstand als Toast."""
    stand = {"python": python, "regelstand": _regelstand_aufruf(installpfad), "frist_ms": OPENCODE_FRIST_MS}
    vorlage = (HOOK_QUELLE / "opencode_tui.js").read_text(encoding="utf-8")
    return f"// {KOPF}\n" + vorlage.replace("__STAND__", json.dumps(stand, ensure_ascii=False), 1)


def _agent_der_datei(teil: str) -> str:
    return teil.split("/", 1)[0]


def selbsttest_stand(daten: dict, ziel: Path, gateway: str | None, streng: bool, kennung: str) -> dict:
    """selbsttest.json neben dem Hook: was der Selbsttest auf einem Rechner prüft. Die Fälle sind die
    Beispiele der Hook-Regeln, die anhalten (sperren oder Freigabe), mit allen drei Urteilen; die Prüfsummen die der
    erzeugten Dateien. Der Selbsttest spielt keine Person: Eine Freigabe und ein unklarer Aufruf müssen dort sperren
    oder in OpenCode zur Frage führen."""
    ordner = lesesperre(daten, streng)
    # `sandbox`: In der Stufe streng lässt der Hook diesen unklaren Shell-Befehl in Claude Code und Codex durch (q62.30).
    faelle = [{"regel": r["id"], "aktion": r["aktion"], "seite": seite, "aufruf": aufruf, "meldung": r["meldung"].strip(),
               **({"sandbox": True} if seite == "unklar" and aufruf["werkzeug"] == "Bash"
                  and kern.PRUEFUNGEN[r["pruefung"]].get("sandbox_ordner") in ordner else {})}
              for r in anhaltende_hook_regeln(daten) for seite in ("gesperrt", "erlaubt", "unklar")
              for aufruf in r["beispiele"].get(seite, [])]
    stand = {"hinweis": KOPF,
             "kennung": kennung,
             "mindestens": MINDESTENS,
             "dateien": {teil: {"agent": _agent_der_datei(teil), "ziel": ort, "sha256": _pruefsumme(ziel / teil)}
                         for teil, ort in ZIELE.items()},
             "hook": {name: _pruefsumme(ziel / "hook" / name) for name in (*HOOK_DATEIEN, "regeln.json")
                      if name != "selbsttest.py"},
             "faelle": faelle,
             "codex_lesesperre": any(w == "Read" for w, _ in _gesperrte_dateien(daten)) or bool(lesesperre(daten, streng)),
             "streng": streng, "lesesperre": ordner, "gateway": None}
    if gateway and (modell := _grundmodell(daten)):
        verweigert = [{"regel": r["id"], "text": b["text"]} for r in daten["regeln"] if r["durchsetzung"] == "gateway"
                      and r.get("aktion", "sperren") == "sperren"
                      and next(k for k in daten["schutzklassen"] if k["id"] == r["schutzklasse"])["behandlung"]
                      == "verweigern" for b in r["beispiele"]["gesperrt"]]
        stand["gateway"] = {"adresse": gateway, "lokal": ist_lokal(gateway), "modelle": [m["name"] for m in daten["modelle"]],
                            "grundmodell": modell, "verweigert": verweigert,
                            "live": {"codex": modell, "opencode": f"{ANBIETER}/{modell}"}}
    return stand


def anhaltende_hook_regeln(daten: dict) -> list[dict]:
    return [r for r in daten["regeln"] if r["durchsetzung"] == "hook" and r["aktion"] in regelwerk.ANHALTEN]


def _pruefsumme(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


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


def schluessel_vorgaben(daten: dict) -> dict:
    """Was ein neuer Schlüssel im Gateway bekommt, wenn beim Anlegen nichts steht (alle eingetragenen
    Modelle, das Budget aus rules.yaml), und die Obergrenze, die auch der Hauptschlüssel nicht
    überschreitet. Ohne die Modelle der Schutzklassen im Schlüssel verweigert die Umleitung."""
    vorgabe = {"models": [m["name"] for m in daten["modelle"]]}
    einstellungen = {"default_key_generate_params": vorgabe}
    if budget := daten.get("budget"):
        vorgabe = {"max_budget": budget["je_schluessel"], "budget_duration": budget["zeitraum"], **vorgabe}
        einstellungen = {"default_key_generate_params": vorgabe, "upperbound_key_generate_params": {
            "max_budget": budget["hoechstens"], "budget_duration": budget["zeitraum"]}}
    return einstellungen


def paket_kennung(ziel: Path, mit_gateway: bool) -> str:
    """Kennung des Pakets: Prüfsumme über alle Dateien, die auf Rechner und Gateway gehen, außer den beiden, die
    die Kennung selbst tragen (selbsttest.json, config.yaml). Gleicher Bau, gleiche Kennung; der Hook beim
    Sitzungsstart (regelstand.py) vergleicht seine mit der im Gateway."""
    teile = [*ZIELE, *(f"hook/{n}" for n in (*HOOK_DATEIEN, "regeln.json"))]
    if mit_gateway:
        teile += [f"gateway/{n}" for n in ("kette.json", *GATEWAY_DATEIEN)]
    summe = hashlib.sha256()
    for teil in sorted(teile):
        summe.update(f"{teil}\0{_pruefsumme(ziel / teil)}\n".encode())
    return summe.hexdigest()[:16]


def litellm_config(daten: dict, kennung: str) -> str:
    """config.yaml; jedes Modell trägt die Paketkennung in model_info (KENNUNG_FELD), lesbar mit jedem Schlüssel
    über /v1/model/info (LiteLLM v1.108.33, docs/research/2026-12-25-sessionstart-regelstand.md)."""
    config = {
        "model_list": [{"model_name": m["name"], "litellm_params": m["litellm"],
                        "model_info": {KENNUNG_FELD: kennung}} for m in daten["modelle"]],
        "litellm_settings": {"callbacks": ["leitplanken.pruefkette"], "turn_off_message_logging": True,
                             **schluessel_vorgaben(daten)},
        "general_settings": {"master_key": "os.environ/LITELLM_MASTER_KEY",
                             "database_url": "os.environ/DATABASE_URL"},
    }
    return f"# {KOPF}\n" + yaml.safe_dump(config, allow_unicode=True, sort_keys=False)


FREIGABE_TEXT = ("Der Agent hält den Befehl an und fragt dich. Deine Freigabe gilt nur für diesen einen Befehl. Claude Code fragt "
                 "nur, wenn du die Frage siehst; im Auto-Modus und in Läufen ohne Person sperrt der Hook. Codex "
                 "fragt nur bei einem Befehl, der allein steht, jede andere Form sperrt der Hook. OpenCode fragt über "
                 "das Plugin und, lädt es nicht, über die Firmendatei; `opencode run` lehnt ab.")

# Der Teil einer sperrenden Regel, der über die Freigabe geht (ADR 0018); auch im Bericht des Audits.
UNKLAR_TEXT = ("Steht der Pfad erst beim Ausführen fest (eine Variable, eine Befehlsausgabe, xargs, ein ganzer Ordner wie "
               "~), sieht der Hook nicht, was gelesen wird. Dann hält der Agent den Befehl an und fragt dich, und deine "
               "Freigabe gilt nur für diesen einen Befehl. Claude Code fragt nur, wenn du die Frage siehst, OpenCode über "
               "das Plugin; Codex kann hier nicht fragen und sperrt.")


def unklar_ueber_freigabe(regel: dict) -> bool:
    """Geht ein Teil der Regel über die Freigabe, weil ihre Prüfung unklar melden kann?"""
    return regel.get("aktion") == "sperren" and regelwerk.kann_unklar(regel)


def regeltext(daten: dict, gateway: str | None = None, streng: bool = False,
              domains: tuple[str, ...] = ()) -> str:
    zeilen = [f"# Leitplanken: {daten.get('firma', 'Regelwerk')}", "", f"_{KOPF}_", "",
              "Wirkung: **erzwungen** (Code sperrt oder fragt die Person, mit Test belegt), **geprüft** "
              "(protokolliert, nicht verhindert), **nur Regel** (Text, mit Begründung).", ""]
    for r in daten["regeln"]:
        wirkung = regelwerk.wirkung(r)
        if regelwerk.wartet_auf_gateway(r, daten):
            wirkung += ", sobald das Gateway steht (noch kein Modell eingetragen)"
        zeilen += [f"## {r['titel']}", "", f"- Wirkung: {wirkung}",
                   f"- Ebene: {r['durchsetzung']}", f"- Kennung: `{r['id']}`"]
        if r["durchsetzung"] == "regel":
            zeilen += [f"- Warum nur Regel: {r['warum'].strip()}", "", r["text"].strip()]
        elif r["durchsetzung"] == "hook":
            if r.get("herkunft") == "compiler":
                zeilen.append("- Herkunft: vom Compiler mit `--gateway` eingebunden, nicht aus rules.yaml")
            if r.get("befehle"):
                zeilen.append(f"- Befehle: {', '.join(f'`{b}`' for b in r['befehle'])}")
            if r["aktion"] == "freigabe":
                zeilen.append(f"- Freigabe: {FREIGABE_TEXT} Ohne Person: {r['ohne_person'].strip()}")
            elif unklar_ueber_freigabe(r):
                zeilen.append(f"- Über die Freigabe: {UNKLAR_TEXT} {r['ohne_person'].strip()}")
                if (ordner := kern.PRUEFUNGEN[r["pruefung"]].get("sandbox_ordner")) in lesesperre(daten, streng):
                    zeilen.append(f"- Stufe streng: In Claude Code und Codex fragt der Agent hier nicht. Die Sandbox sperrt "
                                  f"`{ordner}` für jeden Shell-Befehl, auch wenn der Hook den Pfad nicht sieht. "
                                  "Ausnahmen und Grenzen im Abschnitt „Lesesperre“ unten.")
            zeilen += [f"- Grenze: {kern.PRUEFUNGEN[r['pruefung']]['grenze']}", "", r["meldung"].strip()]
        elif r["durchsetzung"] == "gateway":
            k = next(k for k in daten["schutzklassen"] if k["id"] == r["schutzklasse"])
            zeilen += [f"- Schutzklasse: {k['titel']} (`{k['id']}`)", ""] + _gateway_text(k, r, daten)
        elif r["durchsetzung"] == "sperre":
            muster = ", ".join(f"`{m}`" for m in r["sperre"]["muster"])
            zeilen += ["", f"Gesperrt für das Werkzeug {r['sperre']['werkzeug']}: {muster}. Shell-Befehle "
                       "deckt diese Sperre nicht ab."]
        zeilen.append("")
    zeilen += _agenten_text(daten, gateway)
    zeilen += _regelstand_text(gateway)
    if gateway and ist_lokal(gateway):
        zeilen += _einzelplatz_text(gateway)
        if streng:
            zeilen += _sandbox_einzelplatz_text(domains) + _lesesperre_text(lesesperre(daten, streng))
    elif gateway:
        zeilen += _ausgang_text()
        if streng:
            zeilen += _streng_text(gateway, domains) + _lesesperre_text(lesesperre(daten, streng))
    return "\n".join(zeilen)


def _lesesperre_text(ordner: list[str]) -> list[str]:
    """Die Lesesperre der Sandbox in der Stufe streng (q62.30) und ihre Grenzen, belegt im Spike q62.29."""
    if not ordner:
        return []
    liste = " und ".join(f"`{o}`" for o in ordner)
    return ["### Lesesperre", "",
            "- Wirkung: erzwungen für Shell-Befehle in Claude Code und Codex, sobald die Sandbox läuft", "",
            f"Die Sandbox sperrt {liste} für jeden Shell-Befehl, auch für Programme, die ein Befehl startet (`xargs`, "
            "`eval`, `python`). Das Betriebssystem setzt die Sperre durch, nicht der Hook. Darum fragt der Agent in "
            "dieser Stufe nicht nach, wenn der Hook nicht sieht, welche Datei ein Befehl liest. Ein Pfad, der im Befehl "
            "steht, bleibt gesperrt wie bisher.",
            "",
            "- Claude Code: verwaltet `sandbox.filesystem.denyRead`. Die Person kann die Sperre nicht mit eigenen "
            "Einstellungen aufheben (`allowManagedReadPathsOnly`). Befehle in der Sandbox laufen ohne Rückfrage "
            "(`autoAllowBashIfSandboxed`); der Hook prüft trotzdem jeden.",
            "- Codex: verwaltet `deny_read` in der requirements.toml. Die Person kann es nicht abschalten; ohne "
            "laufenden Sandkasten führt Codex keinen Befehl aus.",
            "- OpenCode hat keine Sandbox. Dort fragt der Agent weiter nach.",
            "",
            "Grenzen:",
            "",
            "- Das Lesewerkzeug läuft nicht in der Sandbox. Dort sperren weiter die Sperrliste und der Hook.",
            "- Ausnahmen von der Sandbox: Trägt die Person oder das Projekt Befehle in `sandbox.excludedCommands` ein, "
            "laufen sie nach einem Ja im Dialog ohne Sandbox. Der Hook liest dafür die Einstellungen der Person und des "
            "Projekts. Steht dort eine Ausnahme, fragt der Agent wie in der normalen Stufe nach. Eine Datei, die beim "
            "Start mit `claude --settings` kommt, sieht der Hook nicht.",
            "- Befehle, die die Person selbst mit `!` eintippt, laufen ohne Sandbox.",
            "- ssh und git über ssh finden in der Sandbox keinen Schlüssel und keine `known_hosts`. Das Netz ist in "
            "dieser Stufe ohnehin nur zum Gateway und zu den eingetragenen Rechnern offen.",
            "- Kein Schutz auf Windows ohne WSL2 und unter WSL1; macOS ist nicht geprüft.", ""]


def _regelstand_text(gateway: str | None) -> list[str]:
    vergleich = ("vergleicht seine Paketkennung mit der im Gateway (mit dem Schlüssel der Person, höchstens drei "
                 "Sekunden; ist das Gateway nicht erreichbar, steht dort „nicht geprüft“) und " if gateway else "")
    return ["## Regelstand", "",
            "- Wirkung: geprüft (meldet, sperrt nie)", "",
            f"Bei jedem Sitzungsstart (auch Fortsetzen und Leeren) {vergleich}prüft der Rechner, ob die Dateien "
            "des Hooks und des Agenten zum Paket passen. Weicht etwas ab, sieht die Person eine Meldung "
            "(Claude Code und Codex über den Hook beim Sitzungsstart, OpenCode als Hinweis in der Oberfläche) "
            "und das Modell einen Satz, damit es die Person daran erinnert; jeder Lauf steht in "
            "`regelstand.jsonl` neben dem Protokoll des Hooks. Ohne Oberfläche (`codex exec`, `opencode run`) "
            "erfährt die Person es nur über das Modell. Codex prüft erst mit der ersten Eingabe.", ""]


def _ausgang_text() -> list[str]:
    return ["## Ausgang", "",
            "- Wirkung: nur Regel, bis die IT die Firewall bestätigt",
            "",
            "Die verwalteten Einstellungen legen den Ausgang von Claude Code, OpenCode und Codex fest. Jedes andere "
            "Programm auf dem Rechner erreicht KI-Anbieter weiter direkt, bis die Firewall nur dem Gateway-Server "
            "den Weg zu den Modellanbietern lässt. Dann fällt auch ein neues KI-Werkzeug auf, weil es nicht "
            "durchkommt.", ""]


def _einzelplatz_text(gateway: str) -> list[str]:
    """Gateway auf demselben Rechner (q62.23): ehrlich, was das Paket dort leistet und was nicht."""
    return ["## Einzelplatz", "",
            "- Wirkung: nur Regel (die Abmachung steht hier, kein Programm hält sie durch)", "",
            f"Das Gateway läuft auf diesem Rechner ({gateway}). Die Person ist hier ihre eigene IT: Sie kann jede Regel "
            "dieses Pakets abschalten. Das Paket schützt darum vor Versehen und vor dem Agenten, nicht vor der Person.",
            "",
            "Claude Code, OpenCode und Codex gehen über das Gateway. Andere Programme auf diesem Rechner (Browser, "
            "fremde KI-Werkzeuge) erreichen die KI-Anbieter direkt; kein Programm hält sie auf, denn das Gateway "
            "braucht denselben Weg ins Netz.",
            "",
            "Ausgabe-Deckel: Mit Datenbank (Weg „voll“) hält das Gateway den Deckel je Schlüssel ein. Ohne Datenbank "
            "(Weg „leicht“) zählt das Gateway keine Kosten; den Deckel setzt die Person beim Anbieter (Ausgabelimit "
            "in dessen Konsole).",
            "",
            "Läuft das Gateway nicht, antwortet keinem Agenten ein Modell, und beim Start steht ein Hinweis. Starten im "
            "Ordner des Gateways mit `docker compose up -d`.", ""]


def _sandbox_einzelplatz_text(domains: tuple[str, ...]) -> list[str]:
    netz = (f"Ins Netz dürfen diese Befehle nur zu {', '.join(f'`{d}`' for d in domains)}." if domains else
            "Diese Befehle kommen gar nicht ins Netz.")
    return ["## Sandbox", "",
            "- Wirkung: erzwungen (Code sperrt) für Shell-Befehle von Claude Code, sobald die Sandbox läuft; ohne sie "
            "startet Claude Code nicht. Unter Linux im echten Lauf belegt: Die Befehle erreichen keinen KI-Anbieter.",
            "",
            "Die Sandbox ist ein abgeschotteter Bereich: Claude Code führt jeden Shell-Befehl dort aus, nie außerhalb. "
            f"{netz} Keinen Dienst auf diesem Rechner erreichen sie, auch nicht das Gateway. Claude Code selbst spricht "
            "weiter mit dem Gateway. Linux braucht dafür die Programme bubblewrap "
            "und socat; unter Ubuntu ab 24.04 braucht bubblewrap eine Freigabe (Anleitung im IT-Kit).",
            "",
            "Die Sandbox gilt nur für Shell-Befehle, nicht für das Lesen und Schreiben von Dateien durch den Agenten "
            "und nicht für seine Erweiterungen; laut Doku von Claude Code ist sie keine feste Grenze. OpenCode hat keine "
            "Sandbox; Codex arbeitet immer in seiner eigenen.", ""]


def _streng_text(gateway: str, domains: tuple[str, ...]) -> list[str]:
    netz = ", ".join(f"`{d}`" for d in sandbox_netz(gateway, domains))
    return ["## Stufe streng", "",
            "- Wirkung der Sandbox: erzwungen für Bash in Claude Code, sobald sie läuft (ohne laufende Sandbox "
            "startet Claude Code nicht)",
            "- Wirkung der eigenen Umgebung: nur Regel, bis die IT sie einrichtet und der Selbsttest sie belegt",
            "",
            "Claude Code führt jeden Bash-Befehl in seiner Sandbox aus (`sandbox.enabled`), nie außerhalb "
            "(`allowUnsandboxedCommands: false`), und startet nicht, wenn die Sandbox nicht läuft "
            f"(`failIfUnavailable`). Ins Netz dürfen Befehle in der Sandbox nur zu {netz} "
            "(`allowManagedDomainsOnly`), nie zu einem Dienst auf demselben Rechner. Unter Linux im echten Lauf "
            "belegt: Sie erreichen keinen KI-Anbieter, und Claude Code selbst spricht weiter mit dem Gateway. "
            "Linux braucht dafür bubblewrap und socat; AppArmor kann bubblewrap "
            "sperren.",
            "",
            "Die Sandbox gilt nur für Bash (dazu PowerShell und Monitor), nicht für die Lese- und Schreibwerkzeuge, "
            "Hooks und MCP-Server, und sie ist laut Doku von Claude Code keine Sicherheitsgrenze. Die Grenze ist "
            "die eigene Umgebung: ein Server oder eine VM nur für die Arbeit mit dem Agenten, ersatzweise WSL2 "
            "ohne eingebundene Windows-Laufwerke und ohne Start von Windows-Programmen (nie WSL1). Daten kommen "
            "nur über Git und einen Austauschordner hinein und hinaus. Codex läuft ohnehin nur in seinem Sandkasten "
            "(`read-only`, `workspace-write`); diese Stufe gibt ihm die Lesesperre dazu. Für OpenCode setzt sie nichts.",
            ""]


def _agenten_text(daten: dict, gateway: str | None) -> list[str]:
    """Wie das Paket in den drei Agenten wirkt, mit den Grenzen, die kein Beispiel zeigt."""
    if gateway:
        ausgang = (f"Claude Code, OpenCode und Codex erreichen Modelle nur über das Gateway {gateway}; "
                   "andere Anbieter sind gesperrt.")
    else:
        ausgang = ("Ohne Gateway-Adresse im Aufruf des Compilers ist kein Anbieter festgelegt: Die Agenten "
                   "dürfen jedes Modell nutzen.")
    zeilen = ["## Agenten", "", ausgang, "",
              f"- Claude Code ab {CLAUDE_CODE_MINDESTENS}: verwaltete Einstellungen mit Sperrliste und Hook; der Hook "
              "sperrt auch bei eigenem Fehler (`onFailure = \"block\"`, etwa wenn Python fehlt). Mit Gateway liest "
              f"Claude Code den Schlüssel aus `~/{SCHLUESSEL}` und nimmt nur eingetragene Modelle.",
              f"- OpenCode (ab {OPENCODE_MINDESTENS}): verwaltete opencode.json mit Plugin und `policies`. Lädt das Plugin nicht, "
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
               gateway_protokoll: str = GATEWAY_PROTOKOLL, gateway: str | None = None,
               streng: bool = False, domains: tuple[str, ...] = ()) -> dict:
    """Prüft rules.yaml und schreibt das Regelpaket nach `ziel`; gibt das geprüfte Regelwerk zurück.
    `gateway` ist die Adresse des Firmen-Gateways (ohne /v1); ohne sie legt das Paket keinen Anbieter
    fest. Wirft RegelwerkFehler."""
    gateway = gateway_adresse(gateway)
    daten = mit_gateway_regel(regelwerk.pruefe_datei(Path(rules)), gateway)
    if fehler := regelwerk.pruefe(daten):  # etwa eine eigene Regel mit der id der Gateway-Regel
        raise regelwerk.RegelwerkFehler(fehler)
    if streng and not gateway:
        raise regelwerk.RegelwerkFehler(["--streng braucht --gateway: Die Sandbox lässt nur das Gateway ins Netz"])
    if bad := [d for d in domains if not DOMAIN.match(d)]:
        raise regelwerk.RegelwerkFehler([f"--domain: {d!r} ist kein Rechnername" for d in bad])
    ziel = Path(ziel)
    (ziel / "claude-code").mkdir(parents=True, exist_ok=True)
    (ziel / "hook").mkdir(exist_ok=True)
    (ziel / "claude-code" / "managed-settings.json").write_text(
        _json(claude_code(daten, installpfad, python, gateway, streng, tuple(domains))), encoding="utf-8")
    for name in HOOK_DATEIEN:
        shutil.copyfile(HOOK_QUELLE / name, ziel / "hook" / name)
    (ziel / "hook" / "regeln.json").write_text(
        _json({"hinweis": KOPF, "protokoll": protokoll, "regeln": hook_regeln(daten),
               **({"sandbox": SANDBOX_AGENTEN} if lesesperre(daten, streng) else {})}), encoding="utf-8")
    (ziel / "opencode" / "leitplanken").mkdir(parents=True, exist_ok=True)
    (ziel / "opencode" / "opencode.json").write_text(_json(opencode(daten, gateway)), encoding="utf-8")
    (ziel / "opencode" / "leitplanken" / "index.js").write_text(
        opencode_plugin(daten, installpfad, python), encoding="utf-8")
    (ziel / "opencode" / "leitplanken" / "tui.js").write_text(opencode_tui(installpfad, python), encoding="utf-8")
    (ziel / "codex").mkdir(exist_ok=True)
    (ziel / "codex" / "requirements.toml").write_text(codex(daten, installpfad, python, gateway, streng),
                                                          encoding="utf-8")
    if mit_gateway := regelwerk.mit_gateway(daten):
        (ziel / "gateway").mkdir(exist_ok=True)
        (ziel / "gateway" / "kette.json").write_text(_json(kette_stand(daten, gateway_protokoll)), encoding="utf-8")
        for name in GATEWAY_DATEIEN:
            shutil.copyfile(GATEWAY_QUELLE / name, ziel / "gateway" / name)
    kennung = paket_kennung(ziel, mit_gateway)
    if mit_gateway:
        (ziel / "gateway" / "config.yaml").write_text(litellm_config(daten, kennung), encoding="utf-8")
    (ziel / "hook" / "selbsttest.json").write_text(_json(selbsttest_stand(daten, ziel, gateway, streng, kennung)),
                                                   encoding="utf-8")
    (ziel / "REGELN.md").write_text(regeltext(daten, gateway, streng, tuple(domains)), encoding="utf-8")
    return daten


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="guardrails.compiler", description=__doc__.splitlines()[0])
    p.add_argument("rules", type=Path)
    p.add_argument("ziel", type=Path)
    p.add_argument("--installpfad", default=INSTALLPFAD)
    p.add_argument("--python", default="python3")
    p.add_argument("--gateway-protokoll", default=GATEWAY_PROTOKOLL)
    p.add_argument("--gateway", help="Adresse des Gateways (https://<host>, Einzelplatz http://127.0.0.1:4000); legt in Claude Code, "
                   "OpenCode und Codex den einzigen Anbieter fest")
    p.add_argument("--streng", action="store_true", help="Stufe streng: Sandbox von Claude Code an, ins Netz nur "
                   "das Gateway und die Rechner aus --domain (in einer eigenen Umgebung, siehe REGELN.md)")
    p.add_argument("--domain", action="append", default=[], help="weiterer Rechner für die Sandbox, etwa der Git-Server")
    args = p.parse_args(argv)
    try:
        daten = kompiliere(args.rules, args.ziel, installpfad=args.installpfad, python=args.python,
                           gateway_protokoll=args.gateway_protokoll, gateway=args.gateway,
                           streng=args.streng, domains=tuple(args.domain))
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
