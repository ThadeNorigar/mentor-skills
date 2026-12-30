"""Lesesperre der Sandbox in der Stufe streng (mentor-skills-q62.30, ADR 0018).

In der Stufe streng sperrt die Sandbox von Claude Code und Codex die Ordner aus ssh-read und gateway-key-read für jeden
Shell-Befehl. Was der Hook nicht sehen kann (unklar), läuft dann ohne Frage. Belege der Sandbox selbst:
docs/research/2026-12-30-lesesperre-sandbox.md (Spike q62.29), echter Lauf in der Test-VM:
docs/research/2026-12-30-lesesperre-sandbox/README.md.

Nähte nach der Spec docs/specs/2026-12-21-leitplanken.md, „Testing Decisions“: Compiler (rules.yaml rein, Paket raus),
Kern mit `entscheide`, Hook als Prozess je Adapter (JSON auf stdin wie vom Agenten), Selbsttest auf einem Probe-Rechner.
"""

import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from guardrails import compiler  # noqa: E402
from guardrails.hook import kern  # noqa: E402

NORDLICHT = ROOT / "guardrails" / "beispiele" / "nordlicht-gmbh" / "rules.yaml"
GATEWAY = "https://ki-gateway.nordlicht.example"
ORDNER = ["~/.ssh", "~/.config/ki-gateway"]
# Unklar in beiden Prüfungen: Der Pfad steht erst beim Ausführen fest.
UNKLAR_SSH = "find . -name '*.pub' | xargs cat"
UNKLAR_GATEWAY = "cat ~/.config/$D/schluessel"
OHNE_SSH = """\
version: 1
firma: Probe GmbH
regeln:
  - id: kein-force-push
    titel: Kein Force-Push
    durchsetzung: hook
    aktion: sperren
    pruefung: force-push
    meldung: Force-Push ist gesperrt (Regel kein-force-push).
    beispiele:
      gesperrt:
        - {werkzeug: Bash, befehl: "git push --force"}
      erlaubt:
        - {werkzeug: Bash, befehl: "git push"}
"""


def kompiliert(tmp_path, rules: Path = NORDLICHT, **kw) -> Path:
    ziel = tmp_path / "paket"
    kw.setdefault("protokoll", str(tmp_path / "protokoll.jsonl"))
    kw.setdefault("gateway", GATEWAY)
    compiler.kompiliere(rules, ziel, **kw)
    return ziel


def einstellungen(paket: Path) -> dict:
    return json.loads((paket / "claude-code" / "managed-settings.json").read_text(encoding="utf-8"))


def requirements(paket: Path) -> dict:
    return tomllib.loads((paket / "codex" / "requirements.toml").read_text(encoding="utf-8"))


def regeln_json(paket: Path) -> dict:
    return json.loads((paket / "hook" / "regeln.json").read_text(encoding="utf-8"))


# --- Compiler -------------------------------------------------------------------------------------------------------


def test_stufe_streng_sperrt_beide_ordner_in_der_sandbox_von_claude_code(tmp_path):
    sandbox = einstellungen(kompiliert(tmp_path, streng=True))["sandbox"]
    # Ohne allowManagedReadPathsOnly hebt allowRead der Person die Sperre auf (Spike, 2.1.319 und 2.1.358).
    assert sandbox["filesystem"] == {"denyRead": ORDNER, "allowManagedReadPathsOnly": True}
    # Ohne den Schalter fragt 2.1.358 jeden Befehl nach, und claude -p führt keinen aus.
    assert sandbox["autoAllowBashIfSandboxed"] is True


def test_normale_stufe_hat_keine_lesesperre(tmp_path):
    paket = kompiliert(tmp_path)
    assert "sandbox" not in einstellungen(paket)
    deny_read = requirements(paket).get("permissions", {}).get("filesystem", {}).get("deny_read", [])
    assert not set(ORDNER) & set(deny_read)
    assert regeln_json(paket).get("sandbox", []) == []


def test_ohne_regel_ssh_read_sperrt_die_sandbox_nur_den_gateway_ordner(tmp_path):
    rules = tmp_path / "rules.yaml"
    rules.write_text(OHNE_SSH, encoding="utf-8")
    assert einstellungen(kompiliert(tmp_path, rules, streng=True))["sandbox"]["filesystem"]["denyRead"] == [
        "~/.config/ki-gateway"]


def test_stufe_streng_sperrt_beide_ordner_in_codex_und_behaelt_die_gesperrten_dateien(tmp_path):
    deny_read = requirements(kompiliert(tmp_path, streng=True))["permissions"]["filesystem"]["deny_read"]
    assert set(ORDNER) <= set(deny_read)
    assert "~/**/.env" in deny_read


def test_regeln_json_nennt_die_agenten_mit_lesesperre_nur_in_der_stufe_streng(tmp_path):
    assert regeln_json(kompiliert(tmp_path, streng=True))["sandbox"] == ["claude-code", "codex"]


def test_einzelplatz_streng_sperrt_ebenso(tmp_path):
    paket = kompiliert(tmp_path, gateway="http://127.0.0.1:4000", streng=True)
    assert einstellungen(paket)["sandbox"]["filesystem"]["denyRead"] == ORDNER


# --- Kern ----------------------------------------------------------------------------------------------------------


def _regeln(paket: Path) -> list[dict]:
    return regeln_json(paket)["regeln"]


@pytest.mark.parametrize("befehl", [UNKLAR_SSH, UNKLAR_GATEWAY])
def test_unklar_ist_mit_sandbox_frei_und_ohne_sandbox_eine_freigabe(tmp_path, befehl):
    regeln = _regeln(kompiliert(tmp_path, streng=True))
    aufruf = {"werkzeug": "Bash", "befehl": befehl}
    assert kern.entscheide(aufruf, regeln, person=True, sandbox=True)["entscheidung"] == kern.DURCHLASSEN
    assert kern.entscheide(aufruf, regeln, person=True)["entscheidung"] == kern.FREIGABE
    assert kern.entscheide(aufruf, regeln)["entscheidung"] == kern.SPERREN


def test_mit_sandbox_sperrt_der_klar_genannte_pfad_weiter(tmp_path):
    regeln = _regeln(kompiliert(tmp_path, streng=True))
    ergebnis = kern.entscheide({"werkzeug": "Bash", "befehl": "cat ~/.ssh/id_ed25519"}, regeln, sandbox=True)
    assert ergebnis["entscheidung"] == kern.SPERREN


def _probe(monkeypatch, **mehr) -> dict:
    """Eine Prüfung, die immer unklar meldet, und ihre Regel."""
    pruefe = lambda aufruf: kern.UNKLAR  # noqa: E731
    monkeypatch.setitem(kern.PRUEFUNGEN, "probe", {"pruefe": pruefe, "werkzeuge": ["Bash", "Read"], "grenze": "-",
                                                   "unklar": True, **mehr})
    return {"id": "probe", "aktion": "sperren", "pruefung": "probe", "meldung": "Probe.", "ohne_person": "Direkt."}


def test_das_lesewerkzeug_laeuft_nicht_in_der_sandbox(monkeypatch):
    regel = _probe(monkeypatch, sandbox_ordner="~/.probe")
    assert kern.entscheide({"werkzeug": "Bash", "befehl": "cat $X"}, [regel], sandbox=True)["entscheidung"] == \
        kern.DURCHLASSEN
    ergebnis = kern.entscheide({"werkzeug": "Read", "pfad": "~/.probe/x"}, [regel], person=True, sandbox=True)
    assert ergebnis["entscheidung"] == kern.FREIGABE


def test_unklar_einer_pruefung_ohne_gesperrten_ordner_bleibt_freigabe(monkeypatch):
    regel = _probe(monkeypatch)
    ergebnis = kern.entscheide({"werkzeug": "Bash", "befehl": "cat $X"}, [regel], person=True, sandbox=True)
    assert ergebnis["entscheidung"] == kern.FREIGABE


def test_die_ordner_der_sandbox_stehen_an_der_pruefung():
    assert kern.PRUEFUNGEN["ssh-read"]["sandbox_ordner"] == "~/.ssh"
    assert kern.PRUEFUNGEN["gateway-key-read"]["sandbox_ordner"] == f"~/{compiler.SCHLUESSEL_ORDNER}"


# --- Hook je Agent ----------------------------------------------------------------------------------------------------


def hook(paket: Path, eingabe: dict, adapter: str, heim: Path, **env) -> subprocess.CompletedProcess:
    umgebung = {"PATH": "/usr/bin:/bin", "HOME": str(heim), **env}
    return subprocess.run([sys.executable, str(paket / "hook" / adapter)], input=json.dumps(eingabe),
                          capture_output=True, text=True, timeout=30, env=umgebung)


def bash(befehl: str, modus: str | None = None, **mehr) -> dict:
    eingabe = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": befehl}, **mehr}
    return {**eingabe, "permission_mode": modus} if modus else eingabe


@pytest.fixture
def heim(tmp_path) -> Path:
    ordner = tmp_path / "heim"
    ordner.mkdir()
    return ordner


def schreibe(pfad: Path, inhalt) -> None:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(inhalt if isinstance(inhalt, str) else json.dumps(inhalt), encoding="utf-8")


AUSNAHME = {"sandbox": {"excludedCommands": ["sh"]}}


@pytest.mark.parametrize("adapter", ["claude_code.py", "codex.py"])
@pytest.mark.parametrize("befehl", [UNKLAR_SSH, UNKLAR_GATEWAY])
def test_stufe_streng_laesst_unklares_ohne_frage_durch_auch_ohne_person(tmp_path, heim, adapter, befehl):
    ergebnis = hook(kompiliert(tmp_path, streng=True), bash(befehl), adapter, heim)
    assert (ergebnis.returncode, ergebnis.stdout, ergebnis.stderr) == (0, "", "")


@pytest.mark.parametrize("adapter", ["claude_code.py", "codex.py"])
def test_normale_stufe_sperrt_unklares_ohne_person(tmp_path, heim, adapter):
    ergebnis = hook(kompiliert(tmp_path), bash(UNKLAR_GATEWAY), adapter, heim)
    assert ergebnis.returncode == 2 and "kein-gateway-schluessel-lesen" in ergebnis.stderr


def test_opencode_bleibt_auch_in_der_stufe_streng_bei_der_freigabe(tmp_path, heim):
    ergebnis = hook(kompiliert(tmp_path, streng=True), {"tool": "shell", "input": {"command": UNKLAR_GATEWAY}},
                    "opencode.py", heim)
    assert ergebnis.returncode != 0


@pytest.mark.parametrize("datei", [".claude/settings.json"])
def test_ausnahme_der_person_von_der_sandbox_fuehrt_zurueck_zur_freigabe(tmp_path, heim, datei):
    schreibe(heim / datei, AUSNAHME)
    paket = kompiliert(tmp_path, streng=True)
    ohne = hook(paket, bash(UNKLAR_GATEWAY), "claude_code.py", heim)
    assert ohne.returncode == 2 and "kein-gateway-schluessel-lesen" in ohne.stderr
    mit = hook(paket, bash(UNKLAR_GATEWAY, "default"), "claude_code.py", heim)
    assert json.loads(mit.stdout)["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_ausnahme_im_eigenen_konfigurationsordner_zaehlt(tmp_path, heim):
    konfig = tmp_path / "anders"
    schreibe(konfig / "settings.json", AUSNAHME)
    ergebnis = hook(kompiliert(tmp_path, streng=True), bash(UNKLAR_GATEWAY), "claude_code.py", heim,
                    CLAUDE_CONFIG_DIR=str(konfig))
    assert ergebnis.returncode == 2


@pytest.mark.parametrize("datei", [".claude/settings.json", ".claude/settings.local.json"])
@pytest.mark.parametrize("weg", ["umgebung", "cwd"])
def test_ausnahme_im_projekt_fuehrt_zurueck_zur_freigabe(tmp_path, heim, datei, weg):
    projekt = tmp_path / "projekt"
    schreibe(projekt / datei, AUSNAHME)
    env = {"CLAUDE_PROJECT_DIR": str(projekt)} if weg == "umgebung" else {}
    eingabe = bash(UNKLAR_GATEWAY, cwd=str(projekt)) if weg == "cwd" else bash(UNKLAR_GATEWAY)
    ergebnis = hook(kompiliert(tmp_path, streng=True), eingabe, "claude_code.py", heim, **env)
    assert ergebnis.returncode == 2


@pytest.mark.parametrize("inhalt", ["{kaputt", json.dumps({"sandbox": {"excludedCommands": "sh"}}), "[]"])
def test_unlesbare_einstellungen_gelten_als_ausnahme(tmp_path, heim, inhalt):
    schreibe(heim / ".claude" / "settings.json", inhalt)
    ergebnis = hook(kompiliert(tmp_path, streng=True), bash(UNKLAR_GATEWAY), "claude_code.py", heim)
    assert ergebnis.returncode == 2


@pytest.mark.parametrize("inhalt", [{"sandbox": {"excludedCommands": []}}, {"sandbox": {}}, {"model": "x"}])
def test_einstellungen_ohne_ausnahme_lassen_die_sandbox_gelten(tmp_path, heim, inhalt):
    schreibe(heim / ".claude" / "settings.json", inhalt)
    ergebnis = hook(kompiliert(tmp_path, streng=True), bash(UNKLAR_GATEWAY), "claude_code.py", heim)
    assert ergebnis.returncode == 0


# --- Regeltext ------------------------------------------------------------------------------------------------------


def test_regeltext_der_stufe_streng_nennt_die_lesesperre_und_ihre_grenzen(tmp_path):
    text = (kompiliert(tmp_path, streng=True) / "REGELN.md").read_text(encoding="utf-8")
    abschnitt = text.split("## Stufe streng", 1)[1]
    for satz in ("Lesesperre", "~/.ssh", "~/.config/ki-gateway", "excludedCommands", "--settings", "Lesewerkzeug",
                 "Codex", "OpenCode", "git über ssh"):
        assert satz in abschnitt, satz
    regel = text.split("## SSH-Schlüssel nicht lesen", 1)[1].split("\n## ", 1)[0]
    assert "Stufe streng" in regel and "Sandbox" in regel


def test_regeltext_der_normalen_stufe_nennt_keine_lesesperre(tmp_path):
    text = (kompiliert(tmp_path) / "REGELN.md").read_text(encoding="utf-8")
    assert "Lesesperre" not in text


def test_regeltext_im_einzelplatz_nennt_die_lesesperre(tmp_path):
    text = (kompiliert(tmp_path, gateway="http://127.0.0.1:4000", streng=True) / "REGELN.md").read_text(encoding="utf-8")
    assert "Lesesperre" in text.split("## Sandbox", 1)[1]


def test_normale_stufe_fragt_unklares_mit_person(tmp_path, heim):
    ergebnis = hook(kompiliert(tmp_path), bash(UNKLAR_GATEWAY, "default"), "claude_code.py", heim)
    assert json.loads(ergebnis.stdout)["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_ohne_angabe_des_adapters_gilt_keine_sandbox(tmp_path):
    paket = kompiliert(tmp_path, streng=True)
    ergebnis = kern.laufe("codex", {"werkzeug": "Bash", "befehl": UNKLAR_GATEWAY}, paket / "hook" / "regeln.json")
    assert ergebnis["entscheidung"] == kern.SPERREN


def test_codex_unter_windows_hat_keine_lesesperre_fuer_die_shell():
    sys.path.insert(0, str(ROOT / "guardrails" / "hook"))
    import codex as codex_adapter

    assert codex_adapter.sandbox("linux") is True
    assert codex_adapter.sandbox("win32") is False
