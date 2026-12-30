"""Adapter der Leitplanken für OpenCode und Codex (mentor-skills-q62.8).

Nähte nach der Spec docs/specs/2026-12-21-leitplanken.md, „Testing Decisions“:
- Compiler: rules.yaml und Gateway-Adresse rein, opencode/ und codex/ raus.
- Codex-Adapter als Prozess, ein PreToolUse-Aufruf als JSON auf stdin wie von Codex.
- OpenCode-Plugin unter Node mit nachgebildetem `ctx.tool.hook`; es ruft den echten Python-Adapter.

Formate belegt in docs/research/2026-12-24-adapter-opencode-codex.md. Was hier nur eine Nachbildung
prüft (Platzhalter von OpenCode, Präfixregeln von Codex, das ctx des Plugins), belegt erst der
echte Lauf in Docker (scripts/leitplanken_lauf.py) und der Selbsttest in q62.11.
"""

import json
import re
import shlex
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from guardrails import compiler, regelwerk  # noqa: E402
from guardrails.hook import kern  # noqa: E402

NORDLICHT = ROOT / "guardrails" / "beispiele" / "nordlicht-gmbh" / "rules.yaml"
GATEWAY = "https://ki-gateway.nordlicht.example"


def kompiliert(tmp_path, rules=NORDLICHT, **kw) -> Path:
    ziel = tmp_path / "paket"
    kw.setdefault("protokoll", str(tmp_path / "protokoll.jsonl"))
    kw.setdefault("gateway", GATEWAY)
    compiler.kompiliere(rules, ziel, **kw)
    return ziel


def regeln_mit_gateway(rules: Path = NORDLICHT) -> list[dict]:
    """Die Regeln, die der Compiler mit --gateway erzeugt: rules.yaml und die Regel zum Gateway-Schlüssel."""
    return compiler.mit_gateway_regel(regelwerk.lade(rules), GATEWAY)["regeln"]


def requirements(paket: Path) -> dict:
    return tomllib.loads((paket / "codex" / "requirements.toml").read_text(encoding="utf-8"))


# --- Codex: requirements.toml ---------------------------------------------


def test_codex_nur_das_gateway_als_anbieter(tmp_path):
    req = requirements(kompiliert(tmp_path))
    assert req["model_provider"] == compiler.ANBIETER
    assert req["allowed_model_providers"] == [compiler.ANBIETER]
    anbieter = req["model_providers"][compiler.ANBIETER]
    assert anbieter["base_url"] == f"{GATEWAY}/v1"
    assert anbieter["wire_api"] == "responses"


def _beispiele(regel_id: str, seite: str) -> list[dict]:
    regel = next(r for r in regeln_mit_gateway() if r["id"] == regel_id)
    return regel["beispiele"][seite]


def praefix_trifft(regel: dict, befehl: str) -> bool:
    """Nachbildung der Präfixregeln von Codex (Wortfolge am Anfang, `token` oder `any_of`). Belegt nur,
    dass die erzeugten Regeln so gemeint sind; was Codex wirklich zerlegt, zeigt erst der echte Lauf."""
    try:
        woerter = shlex.split(befehl)
    except ValueError:
        return False
    muster = regel["pattern"]
    return len(woerter) >= len(muster) and all(
        w == m["token"] if "token" in m else w in m["any_of"] for w, m in zip(woerter, muster))


def _netz_regeln() -> list[str]:
    return [r["id"] for r in regeln_mit_gateway()
            if r["durchsetzung"] == "hook" and r["pruefung"] in compiler.NETZ]


@pytest.mark.parametrize("regel_id", _netz_regeln())
def test_codex_praefixregeln_sperren_ohne_hook_und_treffen_kein_erlaubtes_beispiel(tmp_path, regel_id):
    alle = requirements(kompiliert(tmp_path))["rules"]["prefix_rules"]
    eigene = [r for r in alle if f"(Regel {regel_id})" in r["justification"]]
    regel = next(r for r in regeln_mit_gateway() if r["id"] == regel_id)
    # Eine Regel mit Freigabe fragt die Person (prompt-user, q62.26), jede andere sperrt.
    assert {r["decision"] for r in eigene} <= {"prompt-user" if regel["aktion"] == "freigabe" else "forbidden"}
    assert len(eigene) == len(compiler.NETZ[regel["pruefung"]].get("codex", []))
    if eigene:
        befehle = [a["befehl"] for a in _beispiele(regel_id, "gesperrt") if a["werkzeug"] == "Bash"]
        assert any(praefix_trifft(r, befehle[0]) for r in eigene), befehle[0]
    for aufruf in _beispiele(regel_id, "erlaubt"):
        if aufruf["werkzeug"] == "Bash":
            assert not any(praefix_trifft(r, aufruf["befehl"]) for r in alle), aufruf


def test_codex_sperrt_force_push_auch_ohne_hook_ueber_praefixregeln(tmp_path):
    regeln = [r for r in requirements(kompiliert(tmp_path))["rules"]["prefix_rules"]
              if "kein-force-push" in r["justification"]]
    assert praefix_trifft(regeln[0], "git push --force origin main")
    assert praefix_trifft(regeln[0], "git push -f")


def test_codex_lesesperre_fuer_zugangsdateien(tmp_path):
    # Echter Lauf 24.12.2026 (Codex 0.180.0, Sandkasten an): Lesen von ~/projekt/<.env> verweigert,
    # env.md lesbar. Codex lehnt `/**/...` ab („cannot be safely expanded“), darum nur unter dem Heim.
    req = requirements(kompiliert(tmp_path))
    assert req["permissions"]["filesystem"]["deny_read"] == ["~/**/.env", "~/**/.env.*"]


def test_codex_ohne_vollzugriff(tmp_path):
    # Wie disableBypassPermissionsMode in Claude Code: kein Modus, der den Sandkasten abschaltet.
    req = requirements(kompiliert(tmp_path))
    assert req["allowed_sandbox_modes"] == ["read-only", "workspace-write"]


def test_codex_ohne_gateway_adresse_kein_anbieter(tmp_path):
    req = requirements(kompiliert(tmp_path, gateway=None))
    assert "model_provider" not in req and "model_providers" not in req
    assert req["hooks"]["PreToolUse"][0]["hooks"][0]["onFailure"] == "block"


# --- OpenCode: /etc/opencode/opencode.json --------------------------------


def opencode(paket: Path) -> dict:
    return json.loads((paket / "opencode" / "opencode.json").read_text(encoding="utf-8"))


def policies(konfig: dict, aktion: str) -> list[tuple[str, str]]:
    return [(p["resource"], p["effect"]) for p in konfig["policies"] if p["action"] == aktion]


def test_opencode_erst_alle_anbieter_sperren_dann_nur_das_gateway(tmp_path):
    konfig = opencode(kompiliert(tmp_path))
    assert policies(konfig, "provider.use") == [("*", "deny"), (compiler.ANBIETER, "allow")]
    anbieter = konfig["providers"][compiler.ANBIETER]
    assert anbieter["package"] == "@opencode/ai/providers/openai-compatible"
    assert anbieter["settings"] == {"baseURL": f"{GATEWAY}/v1",
                                    "apiKey": "{file:~/.config/ki-gateway/schluessel}"}
    assert set(anbieter["models"]) == {"claude-eu", "mistral-large", "ionos-llama"}
    assert konfig["model"] == f"{compiler.ANBIETER}/claude-eu"


def test_opencode_nur_das_verwaltete_plugin(tmp_path):
    konfig = opencode(kompiliert(tmp_path))
    assert konfig["plugins"] == [compiler.OPENCODE_PLUGIN]
    assert policies(konfig, "plugin.use") == [("*", "deny"), (compiler.OPENCODE_PLUGIN, "allow")]


def wildcard_trifft(muster: str, wert: str) -> bool:
    """Nachbildung von util/wildcard.ts in OpenCode (ganzer Wert, `*` beliebig auch über `/`, `?` ein
    Zeichen). Der echte Lauf und der Selbsttest (q62.11) belegen das Verhalten von OpenCode selbst."""
    return re.fullmatch("".join(".*" if z == "*" else "." if z == "?" else re.escape(z) for z in muster),
                        wert, re.DOTALL) is not None


def gesperrt_in_opencode(konfig: dict, aktion: str, wert: str, art: str = "tool.use") -> bool:
    """Trifft eine Sperre (`tool.use`) oder eine Pflichtfrage (`experimental.tool.auto`, q62.26) den Wert?"""
    return any(wildcard_trifft(r.split(":", 1)[1], wert) for r, e in policies(konfig, art)
               if e == "deny" and r.startswith(f"{aktion}:"))


def test_opencode_sperrt_zugangsdateien_wie_die_regel(tmp_path):
    konfig = opencode(kompiliert(tmp_path))
    for aufruf in _beispiele("keine-zugangsdateien", "gesperrt"):
        assert gesperrt_in_opencode(konfig, "read", aufruf["pfad"]), aufruf
        assert gesperrt_in_opencode(konfig, "read", f"/srv/projekt/{aufruf['pfad']}"), aufruf
    for aufruf in _beispiele("keine-zugangsdateien", "erlaubt"):
        assert not gesperrt_in_opencode(konfig, "read", aufruf["pfad"]), aufruf
    assert not gesperrt_in_opencode(konfig, "read", "beispiel.env")


def test_opencode_netz_fuer_force_push_trifft_kein_erlaubtes_beispiel(tmp_path):
    konfig = opencode(kompiliert(tmp_path))
    assert gesperrt_in_opencode(konfig, "shell", "git push --force origin main")
    assert gesperrt_in_opencode(konfig, "shell", "git push origin +main")


OPENCODE_AKTION = {"Bash": "shell", "Read": "read", "Edit": "edit", "Write": "edit"}


def _opencode_trifft(konfig: dict, aufruf: dict) -> bool:
    if aufruf["werkzeug"] == "Bash":
        return any(gesperrt_in_opencode(konfig, "shell", t) for t in teilbefehle(aufruf["befehl"]))
    if aufruf["werkzeug"] in OPENCODE_AKTION:
        return gesperrt_in_opencode(konfig, OPENCODE_AKTION[aufruf["werkzeug"]], aufruf["pfad"])
    return False  # Patch gibt es nur in Codex


@pytest.mark.parametrize("regel_id", _netz_regeln())
def test_opencode_netz_sperrt_ohne_plugin_und_trifft_kein_erlaubtes_beispiel(tmp_path, regel_id):
    konfig = opencode(kompiliert(tmp_path))
    regel = next(r for r in regeln_mit_gateway() if r["id"] == regel_id)
    # Eine Regel mit Freigabe hat in OpenCode als Netz eine Pflichtfrage statt einer Sperre: Eine Sperre käme vor der
    # Frage des Plugins (q62.26).
    if regel["aktion"] == "freigabe":
        assert not _opencode_trifft(konfig, regel["beispiele"]["gesperrt"][0])
        befehl = regel["beispiele"]["gesperrt"][0]["befehl"]
        assert gesperrt_in_opencode(konfig, "shell", befehl, "experimental.tool.auto"), befehl
    elif compiler.NETZ[regel["pruefung"]].get("opencode"):
        assert _opencode_trifft(konfig, regel["beispiele"]["gesperrt"][0]), regel["beispiele"]["gesperrt"][0]
    erlaubt = [a for r in regeln_mit_gateway() if r["durchsetzung"] in ("hook", "sperre")
               for a in r["beispiele"]["erlaubt"]]
    for aufruf in erlaubt:  # kein Netz und keine Sperre trifft ein erlaubtes Beispiel irgendeiner Regel
        assert not _opencode_trifft(konfig, aufruf), aufruf


def teilbefehle(text: str) -> list[str]:
    """Grobe Nachbildung des Shell-Scanners von OpenCode: trennt an ;, &&, || und |, nicht in Anführungszeichen."""
    lexer = shlex.shlex(text.replace("\\\n", " "), posix=True, punctuation_chars=";&|")
    lexer.whitespace_split = True
    teile, aktuell = [], []
    for wort in lexer:
        if set(wort) <= set(";&|"):
            teile.append(" ".join(aktuell))
            aktuell = []
        else:
            aktuell.append(wort)
    return [t for t in [*teile, " ".join(aktuell)] if t]


def test_opencode_ohne_gateway_adresse_kein_anbieter(tmp_path):
    konfig = opencode(kompiliert(tmp_path, gateway=None))
    assert "providers" not in konfig and "model" not in konfig
    assert not policies(konfig, "provider.use")
    assert konfig["plugins"] == [compiler.OPENCODE_PLUGIN]


# --- OpenCode: Plugin unter Node ------------------------------------------

# Nachbildung des Plugin-Wirts von OpenCode: nur ctx.tool.hook und der Aufruf von execute.before. Ob
# OpenCode das Plugin lädt und einen Wurf als Sperre wertet, belegt der echte Lauf.
WIRT = """
const [plugin, ereignis] = process.argv.slice(2)
const modul = await import(plugin)
const haken = {}
await modul.default.setup({ tool: { hook: async (name, rueckruf) => { haken[name] = rueckruf } } })
try {
  await haken["execute.before"](JSON.parse(ereignis))
  console.log(JSON.stringify({ id: modul.default.id, durch: true }))
} catch (fehler) {
  console.log(JSON.stringify({ id: modul.default.id, durch: false, meldung: fehler.message }))
}
"""


def node() -> str:
    gefunden = shutil.which("node") or shutil.which("node", path=str(Path.home() / ".local/node-v22.23.5-linux-x64/bin"))
    if gefunden is None:
        pytest.skip("node fehlt")
    return gefunden


def plugin_paket(tmp_path, **kw) -> Path:
    kw.setdefault("python", sys.executable)
    return kompiliert(tmp_path, installpfad=str(tmp_path / "paket" / "hook"), **kw)


def plugin_ruft(paket: Path, werkzeug: str, eingabe: dict) -> dict:
    wirt = paket.parent / "wirt.mjs"
    wirt.write_text(WIRT, encoding="utf-8")
    ereignis = {"tool": werkzeug, "input": eingabe, "sessionID": "s", "messageID": "m", "id": "c",
                "agent": "build", "codemode": False}
    ergebnis = subprocess.run([node(), str(wirt), str(paket / "opencode" / "leitplanken" / "index.js"),
                               json.dumps(ereignis)], capture_output=True, text=True, timeout=60)
    assert ergebnis.returncode == 0, ergebnis.stderr
    return json.loads(ergebnis.stdout)


def test_plugin_sperrt_force_push_mit_der_meldung_der_regel(tmp_path):
    antwort = plugin_ruft(plugin_paket(tmp_path), "shell", {"command": "git push --force origin main"})
    assert antwort["durch"] is False and "kein-force-push" in antwort["meldung"]
    assert antwort["id"] == "mentor-skills-guardrails"


def test_plugin_laesst_normalen_push_durch_und_protokolliert_als_opencode(tmp_path):
    paket = plugin_paket(tmp_path)
    assert plugin_ruft(paket, "shell", {"command": "git push origin main"})["durch"] is True
    plugin_ruft(paket, "shell", {"command": "git push -f"})
    eintrag = json.loads((tmp_path / "protokoll.jsonl").read_text().splitlines()[0])
    assert (eintrag["agent"], eintrag["werkzeug"]) == ("opencode", "Bash")


def test_plugin_fragt_den_kern_nur_fuer_die_werkzeuge_der_regeln(tmp_path):
    paket = plugin_paket(tmp_path, python="/gibt/es/nicht/python3")
    assert plugin_ruft(paket, "grep", {"pattern": "x"})["durch"] is True
    assert plugin_ruft(paket, "shell", {"command": "ls"})["durch"] is False


@pytest.mark.parametrize("schaden", ["ohne-python", "ohne-regeln", "kaputte-eingabe"])
def test_plugin_sperrt_bei_jedem_fehler(tmp_path, schaden):
    paket = plugin_paket(tmp_path, python="/gibt/es/nicht/python3" if schaden == "ohne-python" else sys.executable)
    if schaden == "ohne-regeln":
        (paket / "hook" / "regeln.json").unlink()
    eingabe = {"command": 42} if schaden == "kaputte-eingabe" else {"command": "ls"}
    antwort = plugin_ruft(paket, "shell", eingabe)
    assert antwort["durch"] is False and "Leitplanken" in antwort["meldung"]


def test_plugin_sperrt_wenn_der_kern_haengt(tmp_path):
    langsam = tmp_path / "langsam.sh"
    langsam.write_text("#!/bin/sh\nexec sleep 30\n", encoding="utf-8")
    langsam.chmod(0o755)
    paket = plugin_paket(tmp_path, python=str(langsam))
    text = (paket / "opencode" / "leitplanken" / "index.js").read_text(encoding="utf-8")
    (paket / "opencode" / "leitplanken" / "index.js").write_text(
        text.replace('"frist_ms": 10000', '"frist_ms": 500'), encoding="utf-8")
    antwort = plugin_ruft(paket, "shell", {"command": "ls"})
    assert antwort["durch"] is False and "Zeit" in antwort["meldung"]


# --- Jedes Beispiel jeder erzwungenen Hook-Regel, je Adapter ---------------

VORLAGEN = sorted((ROOT / "guardrails" / "beispiele").glob("*/rules.yaml"))


def _hook_faelle():
    for rules in VORLAGEN:
        for regel in regeln_mit_gateway(rules):
            if regel["durchsetzung"] != "hook" or regelwerk.wirkung(regel) != regelwerk.ERZWUNGEN:
                continue
            for seite in ("gesperrt", "erlaubt", "unklar"):  # unklar hält ohne Person an wie gesperrt
                for aufruf in regel["beispiele"].get(seite, []):
                    yield pytest.param(rules, regel["id"], seite, aufruf,
                                       id=f"{rules.parent.name}-{regel['id']}-{seite}-{aufruf}")


@pytest.fixture(scope="module")
def adapter_pakete(tmp_path_factory):
    pakete = {}
    for rules in VORLAGEN:
        ordner = tmp_path_factory.mktemp(rules.parent.name)
        compiler.kompiliere(rules, ordner / "paket", installpfad=str(ordner / "paket" / "hook"),
                            python=sys.executable, protokoll=str(ordner / "protokoll.jsonl"), gateway=GATEWAY)
        pakete[rules] = ordner / "paket"
    return pakete


@pytest.mark.parametrize("rules,regel_id,seite,aufruf", list(_hook_faelle()))
def test_beispiel_haelt_in_codex(adapter_pakete, rules, regel_id, seite, aufruf):
    if aufruf["werkzeug"] not in ("Bash", "Patch"):
        pytest.skip("Codex hat nur Shell und apply_patch; Lesen läuft über die Shell")
    gruppe = requirements(adapter_pakete[rules])["hooks"]["PreToolUse"][0]
    eingabe = codex_bash(aufruf["befehl"]) if aufruf["werkzeug"] == "Bash" else codex_patch(aufruf["patch"])
    ergebnis = codex_ruft(gruppe, eingabe)
    assert (ergebnis.returncode == 2 and regel_id in ergebnis.stderr) == (seite in ("gesperrt", "unklar"))


@pytest.mark.parametrize("rules,regel_id,seite,aufruf", list(_hook_faelle()))
def test_beispiel_haelt_im_opencode_plugin(adapter_pakete, rules, regel_id, seite, aufruf):
    if aufruf["werkzeug"] == "Patch":
        pytest.skip("apply_patch gibt es nur in Codex")
    werkzeug = {"Bash": "shell", "Read": "read", "Edit": "edit", "Write": "write"}[aufruf["werkzeug"]]
    eingabe = {"command": aufruf["befehl"]} if "befehl" in aufruf else {"path": aufruf["pfad"]}
    antwort = plugin_ruft(adapter_pakete[rules], werkzeug, eingabe)
    assert (not antwort["durch"] and regel_id in antwort["meldung"]) == (seite in ("gesperrt", "unklar"))


# --- Regeltext nennt die Lücken je Agent -----------------------------------


def test_regeltext_nennt_grenzen_je_agent(tmp_path):
    text = (kompiliert(tmp_path) / "REGELN.md").read_text(encoding="utf-8")
    abschnitt = text.split("## Agenten", 1)[1]
    assert f"Codex ab {compiler.CODEX_MINDESTENS}" in abschnitt
    assert "`!`" in abschnitt  # Befehle, die der Mensch selbst eingibt, sieht kein Hook
    assert "deny_read" in abschnitt and "Sandkasten" in abschnitt
    assert GATEWAY in abschnitt


def test_regeltext_ohne_gateway_adresse_sagt_es(tmp_path):
    text = (kompiliert(tmp_path, gateway=None) / "REGELN.md").read_text(encoding="utf-8")
    assert "kein Anbieter festgelegt" in text.split("## Agenten", 1)[1]


# --- Claude Code: fester Ausgang aus derselben Option ----------------------


def claude_einstellungen(tmp_path, **kw) -> dict:
    return json.loads((kompiliert(tmp_path, **kw) / "claude-code" / "managed-settings.json").read_text())


def test_claude_code_nur_ueber_das_gateway(tmp_path):
    einstellungen = claude_einstellungen(tmp_path)
    assert einstellungen["env"]["ANTHROPIC_BASE_URL"] == GATEWAY
    assert einstellungen["allowedProviders"] == ["customEndpoint"]


def test_claude_code_nimmt_das_modell_der_grundklasse_und_nur_eingetragene(tmp_path):
    """Echter Lauf (tests/test_adapter_docker.py): ohne availableModels kommt `--model <fremd>` am Gateway an."""
    einstellungen = claude_einstellungen(tmp_path)
    env = einstellungen["env"]
    for name in ("ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_HAIKU_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL",
                 "ANTHROPIC_DEFAULT_OPUS_MODEL"):
        assert env[name] == "claude-eu", name
    assert env["CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"] == "1"
    assert einstellungen["availableModels"] == ["claude-eu", "mistral-large", "ionos-llama"]


def test_claude_code_schluessel_aus_der_datei_der_person(tmp_path):
    helfer = claude_einstellungen(tmp_path)["apiKeyHelper"]
    heim = tmp_path / "heim"
    (heim / ".config" / "ki-gateway").mkdir(parents=True)
    (heim / ".config" / "ki-gateway" / "schluessel").write_text("sk-erfunden\r\n", encoding="utf-8")
    lauf = subprocess.run(["/bin/sh", "-c", helfer], env={"HOME": str(heim), "PATH": "/usr/bin:/bin"},
                          capture_output=True, text=True, timeout=10)
    assert (lauf.returncode, lauf.stdout) == (0, "sk-erfunden")
    fehlt = subprocess.run(["/bin/sh", "-c", helfer], env={"HOME": str(tmp_path / "leer"), "PATH": "/usr/bin:/bin"},
                           capture_output=True, text=True, timeout=10)
    assert fehlt.returncode != 0 and fehlt.stdout == ""


def test_claude_code_sperrt_die_schluesseldatei_fuer_den_agenten(tmp_path):
    assert "Read(~/.config/ki-gateway/**)" in claude_einstellungen(tmp_path)["permissions"]["deny"]


# --- Regel zum Gateway-Schlüssel: der Compiler bindet sie mit --gateway selbst ein (q62.20) ---------

NUR_REGEL = """version: 1
firma: Erfundene Beispiel GmbH
regeln:
  - id: nur-text
    titel: Nur Text
    durchsetzung: regel
    warum: Beispiel ohne Hook-Regel.
    text: Sei freundlich.
"""


def _hook_regel_ids(paket: Path) -> list[str]:
    return [r["id"] for r in json.loads((paket / "hook" / "regeln.json").read_text(encoding="utf-8"))["regeln"]]


def test_gateway_regel_nur_mit_gateway_adresse(tmp_path):
    regel_id = compiler.GATEWAY_REGEL["id"]
    assert regel_id in _hook_regel_ids(kompiliert(tmp_path / "mit"))
    assert regel_id not in _hook_regel_ids(kompiliert(tmp_path / "ohne", gateway=None))


def test_gateway_regel_ist_erzwungen_und_ihre_beispiele_halten():
    daten = compiler.mit_gateway_regel(regelwerk.lade(NORDLICHT), GATEWAY)
    assert regelwerk.pruefe(daten) == []
    assert regelwerk.wirkung(compiler.GATEWAY_REGEL) == regelwerk.ERZWUNGEN
    assert compiler.GATEWAY_REGEL["pruefung"] == "gateway-key-read"


def test_gateway_regel_aus_rules_yaml_wird_nicht_doppelt(tmp_path):
    eigene = {**compiler.GATEWAY_REGEL, "id": "eigene-schluesselregel"}
    daten = {**regelwerk.lade(NORDLICHT)}
    daten["regeln"] = [*daten["regeln"], eigene]
    rules = tmp_path / "rules.yaml"
    rules.write_text(yaml.safe_dump(daten, allow_unicode=True, sort_keys=False), encoding="utf-8")
    ids = _hook_regel_ids(kompiliert(tmp_path, rules))
    assert "eigene-schluesselregel" in ids and compiler.GATEWAY_REGEL["id"] not in ids


def test_gateway_regel_laesst_sich_nicht_auf_protokollieren_abschwaechen(tmp_path):
    eigene = {**compiler.GATEWAY_REGEL, "id": "nur-protokoll", "aktion": "protokollieren"}
    eigene.pop("herkunft", None)
    daten = {**regelwerk.lade(NORDLICHT)}
    daten["regeln"] = [*daten["regeln"], eigene]
    rules = tmp_path / "rules.yaml"
    rules.write_text(yaml.safe_dump(daten, allow_unicode=True, sort_keys=False), encoding="utf-8")
    regeln = json.loads((kompiliert(tmp_path, rules) / "hook" / "regeln.json").read_text(encoding="utf-8"))["regeln"]
    assert {(r["id"], r["aktion"]) for r in regeln if r["pruefung"] == "gateway-key-read"} == {
        ("nur-protokoll", "protokollieren"), (compiler.GATEWAY_REGEL["id"], "sperren")}


def test_gateway_regel_laesst_alle_drei_agenten_auf_lesen_und_shell_lauschen(tmp_path):
    rules = tmp_path / "rules.yaml"
    rules.write_text(NUR_REGEL, encoding="utf-8")
    paket = kompiliert(tmp_path, rules)
    claude = json.loads((paket / "claude-code" / "managed-settings.json").read_text(encoding="utf-8"))
    assert claude["hooks"]["PreToolUse"][0]["matcher"] == "Bash|Read"
    assert requirements(paket)["hooks"]["PreToolUse"][0]["matcher"] == "Bash"
    plugin = (paket / "opencode" / "leitplanken" / "index.js").read_text(encoding="utf-8")
    assert '"werkzeuge": ["read", "shell"]' in plugin
    regeltext = (paket / "REGELN.md").read_text(encoding="utf-8")
    assert compiler.GATEWAY_REGEL["titel"] in regeltext
    assert "vom Compiler mit `--gateway` eingebunden" in regeltext
    assert kern.PRUEFUNGEN["gateway-key-read"]["grenze"] in regeltext


def test_opencode_netz_sperrt_das_lesewerkzeug_auf_den_schluessel(tmp_path):
    konfig = opencode(kompiliert(tmp_path))
    assert gesperrt_in_opencode(konfig, "read", "/root/.config/ki-gateway/schluessel")
    assert gesperrt_in_opencode(konfig, "read", "/home/team/.config/ki-gateway/schluessel")
    assert not gesperrt_in_opencode(konfig, "read", "/home/team/.config/git/config")


def test_claude_code_hook_sperrt_bei_eigenem_fehler(tmp_path):
    """Echter Lauf: ohne onFailure führt Claude Code den Befehl bei fehlendem Python aus (Exit 127)."""
    [gruppe] = claude_einstellungen(tmp_path)["hooks"]["PreToolUse"]
    assert [h["onFailure"] for h in gruppe["hooks"]] == ["block"]


def test_entwurf_ohne_modell_setzt_kein_modell(tmp_path):
    entwurf = ROOT / "tests" / "fixtures" / "add" / "leitplanken-entwurf" / "guardrails" / "rules.yaml"
    einstellungen = claude_einstellungen(tmp_path, rules=entwurf)
    assert "ANTHROPIC_MODEL" not in einstellungen["env"] and "availableModels" not in einstellungen
    assert einstellungen["apiKeyHelper"]


def test_stufe_streng_schaltet_die_sandbox_ein_und_nur_das_gateway_ins_netz(tmp_path):
    sandbox = claude_einstellungen(tmp_path, streng=True, domains=["git.nordlicht.example"])["sandbox"]
    assert sandbox == {"enabled": True, "allowUnsandboxedCommands": False, "failIfUnavailable": True,
                       "autoAllowBashIfSandboxed": True,
                       "filesystem": {"denyRead": ["~/.ssh", "~/.config/ki-gateway"], "allowManagedReadPathsOnly": True},
                       "network": {"allowManagedDomainsOnly": True,
                                   "allowedDomains": ["ki-gateway.nordlicht.example", "git.nordlicht.example"]}}
    assert "sandbox" not in claude_einstellungen(tmp_path / "normal")


def test_stufe_streng_braucht_das_gateway(tmp_path):
    with pytest.raises(regelwerk.RegelwerkFehler, match="streng"):
        kompiliert(tmp_path, gateway=None, streng=True)


def test_claude_code_ohne_gateway_adresse_wie_bisher(tmp_path):
    einstellungen = claude_einstellungen(tmp_path, gateway=None)
    for feld in ("env", "allowedProviders", "apiKeyHelper", "availableModels"):
        assert feld not in einstellungen, feld


@pytest.mark.parametrize("adresse", ["ki-gateway.example", "ftp://ki-gateway.example", "https://", "https://a b"])
def test_compiler_lehnt_eine_kaputte_gateway_adresse_ab(tmp_path, adresse):
    with pytest.raises(ValueError, match="Gateway-Adresse"):
        kompiliert(tmp_path, gateway=adresse)
    assert not (tmp_path / "paket").exists()


def codex_hook(tmp_path, **kw) -> tuple[Path, dict]:
    """Paket mit dem Hook-Ordner als Installpfad: Der Befehl aus requirements.toml läuft so, wie Codex
    ihn startet (über die Shell)."""
    ziel = tmp_path / "paket"
    paket = kompiliert(tmp_path, installpfad=str(ziel / "hook"), python=sys.executable, **kw)
    gruppe = requirements(paket)["hooks"]["PreToolUse"][0]
    return paket, gruppe


def codex_ruft(gruppe: dict, eingabe) -> subprocess.CompletedProcess:
    text = eingabe if isinstance(eingabe, str) else json.dumps(eingabe)
    return subprocess.run(["sh", "-c", gruppe["hooks"][0]["command"]], input=text,
                          capture_output=True, text=True, timeout=30)


def codex_bash(befehl: str) -> dict:
    # Codex meldet exec_command dem Hook als Bash mit tool_input.command (Recherche 2026-12-24, Abschnitt 2).
    return {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": befehl},
            "session_id": "s", "turn_id": "t", "cwd": "/tmp", "model": "claude-eu"}


def codex_patch(text: str) -> dict:
    # apply_patch kommt mit dem Patchtext in tool_input.command (Recherche 2026-12-24, Abschnitt 2).
    return {"hook_event_name": "PreToolUse", "tool_name": "apply_patch", "tool_input": {"command": text},
            "session_id": "s", "turn_id": "t", "cwd": "/tmp", "model": "claude-eu"}


def test_codex_hook_ist_verwaltet_und_sperrt_bei_eigenem_fehler(tmp_path):
    req = requirements(kompiliert(tmp_path))
    assert req["allow_managed_hooks_only"] is True
    assert req["features"] == {"hooks": True}
    gruppe = req["hooks"]["PreToolUse"][0]
    assert gruppe["matcher"] == "Bash|apply_patch"
    handler = gruppe["hooks"][0]
    assert (handler["type"], handler["onFailure"]) == ("command", "block")
    assert handler["command"] == f'python3 "{compiler.INSTALLPFAD}/codex.py"'


def test_codex_hook_sperrt_force_push_und_laesst_push_durch(tmp_path):
    paket, gruppe = codex_hook(tmp_path)
    gesperrt = codex_ruft(gruppe, codex_bash("git push --force origin main"))
    assert gesperrt.returncode == 2 and "kein-force-push" in gesperrt.stderr
    frei = codex_ruft(gruppe, codex_bash("git push origin main"))
    assert (frei.returncode, frei.stdout, frei.stderr) == (0, "", "")


def test_codex_hook_protokolliert_als_codex(tmp_path):
    _, gruppe = codex_hook(tmp_path)
    codex_ruft(gruppe, codex_bash("git push -f"))
    eintrag = json.loads((tmp_path / "protokoll.jsonl").read_text().splitlines()[0])
    assert (eintrag["agent"], eintrag["regel"]) == ("codex", "kein-force-push")


@pytest.mark.parametrize("eingabe", ["kein json", "{}", json.dumps({"tool_name": "Bash"})])
def test_codex_hook_sperrt_bei_kaputter_eingabe(tmp_path, eingabe):
    _, gruppe = codex_hook(tmp_path)
    ergebnis = codex_ruft(gruppe, eingabe)
    assert ergebnis.returncode == 2 and "Prüfung fehlgeschlagen" in ergebnis.stderr


def test_codex_hook_sperrt_ohne_regeln_json(tmp_path):
    paket, gruppe = codex_hook(tmp_path)
    (paket / "hook" / "regeln.json").unlink()
    assert codex_ruft(gruppe, codex_bash("ls")).returncode == 2


def test_regeltext_nennt_mindestversion_und_schluessel_von_claude_code(tmp_path):
    abschnitt = (kompiliert(tmp_path) / "REGELN.md").read_text(encoding="utf-8").split("## Agenten", 1)[1]
    zeile = next(z for z in abschnitt.splitlines() if z.startswith("- Claude Code"))
    assert compiler.CLAUDE_CODE_MINDESTENS in zeile and "onFailure" in zeile and "~/.config/ki-gateway/schluessel" in zeile


def test_regeltext_der_stufe_streng_sagt_ehrlich_was_die_sandbox_nicht_kann(tmp_path):
    text = (kompiliert(tmp_path, streng=True) / "REGELN.md").read_text(encoding="utf-8")
    abschnitt = text.split("## Stufe streng", 1)[1]
    for satz in ("keine Sicherheitsgrenze", "nur für Bash", "eigene Umgebung", "WSL2", "bubblewrap",
                 "ki-gateway.nordlicht.example",
                 # Lauf q62.25 (docs/research/2026-12-30-sandbox-netz.md)
                 "echten Lauf belegt", "keinen KI-Anbieter", "auf demselben Rechner"):
        assert satz in abschnitt, satz
    assert "## Stufe streng" not in (kompiliert(tmp_path / "normal") / "REGELN.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("domain", ["https://git.example", "git example", "", "localhost"])
def test_compiler_lehnt_einen_kaputten_rechnernamen_ab(tmp_path, domain):
    with pytest.raises(regelwerk.RegelwerkFehler, match="--domain"):
        kompiliert(tmp_path, streng=True, domains=(domain,))


def test_regeltext_nennt_den_ausgang_als_nur_regel_bis_zur_firewall(tmp_path):
    abschnitt = (kompiliert(tmp_path) / "REGELN.md").read_text(encoding="utf-8").split("## Ausgang", 1)[1]
    assert "nur Regel" in abschnitt and "Firewall" in abschnitt
    assert "## Ausgang" not in (kompiliert(tmp_path / "ohne", gateway=None) / "REGELN.md").read_text(encoding="utf-8")
