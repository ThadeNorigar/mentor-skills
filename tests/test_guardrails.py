"""Leitplanken (mentor-skills-q62.5): rules.yaml, Compiler und Hook mit Claude-Code-Adapter.

Nähte nach der Spec docs/specs/2026-12-21-leitplanken.md, „Testing Decisions“:
- Compiler: rules.yaml rein, erzeugte Dateien raus, Vergleich mit guardrails/beispiele/*/erwartet/.
- Hook: der erzeugte Adapter als Prozess, ein Tool-Aufruf als JSON auf stdin wie von Claude Code.
- Jedes Beispiel einer erzwungenen Regel (gesperrt und erlaubt) läuft hier durch.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from guardrails import compiler, regelwerk  # noqa: E402

VORLAGEN = sorted((ROOT / "guardrails" / "beispiele").glob("*/rules.yaml"))
# Dazu das Regelwerk der Gateway-Tests: Auch seine Beispiele müssen halten.
BEISPIELE = [*VORLAGEN, ROOT / "tests" / "fixtures" / "leitplanken-gateway" / "rules.yaml"]
NORDLICHT = ROOT / "guardrails" / "beispiele" / "nordlicht-gmbh" / "rules.yaml"


def kompiliert(tmp_path, rules=NORDLICHT, **kw) -> Path:
    ziel = tmp_path / "paket"
    kw.setdefault("protokoll", str(tmp_path / "protokoll.jsonl"))
    compiler.kompiliere(rules, ziel, **kw)
    return ziel


def hook(paket: Path, eingabe, adapter: str = "claude_code.py") -> subprocess.CompletedProcess:
    text = eingabe if isinstance(eingabe, str) else json.dumps(eingabe)
    return subprocess.run([sys.executable, str(paket / "hook" / adapter)],
                          input=text, capture_output=True, text=True, timeout=30)


def bash(befehl: str) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": befehl}}


# --- Hook als Prozess ------------------------------------------------------


def test_hook_sperrt_force_push_mit_meldung(tmp_path):
    paket = kompiliert(tmp_path)
    ergebnis = hook(paket, bash("git push --force origin main"))
    assert ergebnis.returncode == 2
    assert "kein-force-push" in ergebnis.stderr
    assert "neuen Commit" in ergebnis.stderr


def test_hook_laesst_normalen_push_still_durch(tmp_path):
    ergebnis = hook(kompiliert(tmp_path), bash("git push origin main"))
    assert (ergebnis.returncode, ergebnis.stdout, ergebnis.stderr) == (0, "", "")


@pytest.mark.parametrize("eingabe", ["kein json", "{}", json.dumps({"tool_name": "Bash"})[:-1]])
def test_hook_sperrt_bei_kaputter_eingabe(tmp_path, eingabe):
    ergebnis = hook(kompiliert(tmp_path), eingabe)
    assert ergebnis.returncode == 2
    assert "Prüfung fehlgeschlagen" in ergebnis.stderr


def test_hook_sperrt_ohne_regeln_json(tmp_path):
    paket = kompiliert(tmp_path)
    (paket / "hook" / "regeln.json").unlink()
    assert hook(paket, bash("ls")).returncode == 2


def test_hook_sperrt_bei_unbekannter_pruefung(tmp_path):
    paket = kompiliert(tmp_path)
    stand = json.loads((paket / "hook" / "regeln.json").read_text())
    stand["regeln"][0]["pruefung"] = "gibt-es-nicht"
    (paket / "hook" / "regeln.json").write_text(json.dumps(stand))
    assert hook(paket, bash("ls")).returncode == 2


# --- Beispiele jeder erzwungenen Regel ------------------------------------


def _faelle():
    for rules in BEISPIELE:
        for regel in regelwerk.lade(rules)["regeln"]:
            if regelwerk.wirkung(regel) != regelwerk.ERZWUNGEN:
                continue
            for seite in ("gesperrt", "erlaubt", "unklar"):  # unklar hält ohne Person an wie gesperrt
                for aufruf in regel["beispiele"].get(seite, []):
                    yield pytest.param(rules, regel, seite, aufruf,
                                       id=f"{rules.parent.name}-{regel['id']}-{seite}-{aufruf}")


def _claude_eingabe(aufruf: dict) -> dict:
    argumente = {"command": aufruf["befehl"]} if "befehl" in aufruf else {"file_path": aufruf["pfad"]}
    return {"hook_event_name": "PreToolUse", "tool_name": aufruf["werkzeug"], "tool_input": argumente}


@pytest.fixture(scope="module")
def pakete(tmp_path_factory):
    return {r: kompiliert(tmp_path_factory.mktemp(r.parent.name), r) for r in BEISPIELE}


@pytest.mark.parametrize("rules,regel,seite,aufruf", list(_faelle()))
def test_beispiel_der_erzwungenen_regel_haelt(pakete, rules, regel, seite, aufruf):
    if regel["durchsetzung"] == "hook" and aufruf["werkzeug"] == "Patch":  # apply_patch gibt es nur in Codex
        eingabe = {"hook_event_name": "PreToolUse", "tool_name": "apply_patch", "tool_input": {"command": aufruf["patch"]}}
        ergebnis = hook(pakete[rules], eingabe, "codex.py")
        gesperrt = ergebnis.returncode == 2 and regel["id"] in ergebnis.stderr
    elif regel["durchsetzung"] == "hook":
        ergebnis = hook(pakete[rules], _claude_eingabe(aufruf))
        gesperrt = ergebnis.returncode == 2 and regel["id"] in ergebnis.stderr
    elif regel["durchsetzung"] == "gateway":
        gesperrt = regel["schutzklasse"] in gateway_treffer(pakete[rules], aufruf["text"])
    else:
        gesperrt = regelwerk.sperre_trifft(regel, aufruf)
    assert gesperrt == (seite in ("gesperrt", "unklar"))


def gateway_treffer(paket: Path, text: str) -> dict:
    """Schickt den Text durch den erzeugten Callback und liest die Treffer aus dessen Protokoll."""
    from test_gateway import anthropic, lade_kette, vor
    _, kette = lade_kette(paket)
    kette.stand["protokoll"] = str(paket / "probe.jsonl")
    try:
        vor(kette, anthropic(text, model=next(iter(kette.stand["modelle"]))))
    except Exception as fehler:  # noqa: BLE001 - eine Verweigerung ist auch ein Treffer
        assert getattr(fehler, "status_code", None) == 400
    zeile = (paket / "probe.jsonl").read_text(encoding="utf-8").splitlines()[-1]
    return json.loads(zeile)["treffer"]


def test_jede_regel_der_beispiele_hat_faelle():
    assert VORLAGEN, "kein Beispielregelwerk unter guardrails/beispiele/"
    for rules in BEISPIELE:
        assert [f for f in _faelle() if f.values[0] == rules], f"{rules}: keine erzwungene Regel mit Beispielen"


def test_kern_begruendet_auch_das_durchlassen():
    from guardrails.hook import kern
    regeln = [{"id": "kein-force-push", "aktion": "sperren", "pruefung": "force-push", "meldung": "Gesperrt."}]
    assert kern.entscheide({"werkzeug": "Bash", "befehl": "ls"}, regeln) == {
        "entscheidung": "durchlassen", "meldung": "Keine Leitplanke greift.", "treffer": []}


# --- Wirkung geprüft und Protokoll ----------------------------------------

GEPRUEFT = """\
version: 1
firma: Probe GmbH
regeln:
  - id: force-push-beobachten
    titel: Force-Push beobachten
    durchsetzung: hook
    aktion: protokollieren
    pruefung: force-push
    meldung: Force-Push wird protokolliert.
"""


def regeln_datei(tmp_path, text: str) -> Path:
    pfad = tmp_path / "rules.yaml"
    pfad.write_text(text, encoding="utf-8")
    return pfad


def test_protokollieren_laesst_durch_und_schreibt_keinen_inhalt(tmp_path):
    befehl = "git push --force origin geheimer-zweig"
    paket = kompiliert(tmp_path, regeln_datei(tmp_path, GEPRUEFT))
    assert hook(paket, bash(befehl)).returncode == 0
    zeilen = (tmp_path / "protokoll.jsonl").read_text().splitlines()
    assert len(zeilen) == 1
    eintrag = json.loads(zeilen[0])
    assert (eintrag["regel"], eintrag["aktion"], eintrag["werkzeug"]) == (
        "force-push-beobachten", "protokollieren", "Bash")
    assert "geheimer-zweig" not in zeilen[0]


def test_selbsttest_traegt_im_protokoll_eine_marke(tmp_path):
    """Aufrufe des Selbsttests (q62.11) zählen im Bericht nicht als Sperren im Alltag."""
    import os
    paket = kompiliert(tmp_path, regeln_datei(tmp_path, GEPRUEFT))
    eingabe = json.dumps(bash("git push -f"))
    for marke in ("1", None):
        umgebung = {k: v for k, v in os.environ.items() if k != "LEITPLANKEN_SELBSTTEST"}
        if marke:
            umgebung["LEITPLANKEN_SELBSTTEST"] = marke
        subprocess.run([sys.executable, str(paket / "hook" / "claude_code.py")], input=eingabe, env=umgebung,
                       capture_output=True, text=True, timeout=30)
    erste, zweite = (json.loads(z) for z in (tmp_path / "protokoll.jsonl").read_text().splitlines())
    assert erste["selbsttest"] is True and "selbsttest" not in zweite


def test_ohne_treffer_kein_protokoll(tmp_path):
    paket = kompiliert(tmp_path, regeln_datei(tmp_path, GEPRUEFT))
    assert hook(paket, bash("git status")).returncode == 0
    assert not (tmp_path / "protokoll.jsonl").exists()


def test_wirkung_folgt_aus_den_feldern():
    regeln = {r["id"]: regelwerk.wirkung(r) for r in regelwerk.lade(NORDLICHT)["regeln"]}
    assert regeln == {"kein-force-push": "erzwungen", "keine-zugangsdateien": "erzwungen",
                      "kein-rekursives-loeschen": "erzwungen", "kein-commit-ohne-hooks": "erzwungen",
                      "prod-deploy-nur-mit-ja": "erzwungen",
                      "hooks-bleiben-verwaltet": "erzwungen", "keine-docker-volumes-loeschen": "erzwungen",
                      "keine-ssh-schluessel-lesen": "erzwungen", "verwaltete-ordner-bleiben": "erzwungen",
                      "keine-kundendaten-im-chat": "nur Regel", "personenbezogen-in-der-eu": "erzwungen",
                      "beschaeftigtendaten-pseudonym": "erzwungen", "keine-emotionserkennung": "erzwungen"}
    import yaml
    assert regelwerk.wirkung(yaml.safe_load(GEPRUEFT)["regeln"][0]) == "geprüft"


# --- Ablehnungen ----------------------------------------------------------

NUR_REGEL_OHNE_WARUM = """\
version: 1
regeln:
  - id: kein-chat
    titel: Kein Chat
    durchsetzung: regel
    text: Keine Kundendaten im Chat.
"""

ERZWUNGEN_OHNE_ERLAUBT = GEPRUEFT.replace("aktion: protokollieren", "aktion: sperren") + """\
    beispiele:
      gesperrt:
        - {werkzeug: Bash, befehl: "git push -f"}
"""


@pytest.mark.parametrize("text,erwartet", [
    (NUR_REGEL_OHNE_WARUM, "ohne warum"),
    (ERZWUNGEN_OHNE_ERLAUBT, "beispiele.erlaubt"),
    (GEPRUEFT.replace("    durchsetzung: hook\n", ""), "durchsetzung fehlt"),
    (GEPRUEFT.replace("pruefung: force-push", "pruefung: alles"), "pruefung"),
    (GEPRUEFT.replace("durchsetzung: hook", "durchsetzung: gateway"), "schutzklasse"),
    (GEPRUEFT.replace("aktion: protokollieren", "aktion: warnen"), "aktion"),
    (ERZWUNGEN_OHNE_ERLAUBT + "      erlaubt:\n        - {werkzeug: Bash, befehl: \"git push --force\"}\n",
     "hält nicht"),
    (GEPRUEFT.replace("id: force-push-beobachten", "id: [x]"), "id"),
    (NUR_REGEL_OHNE_WARUM.replace("durchsetzung: regel", "durchsetzung: sperre\n    sperre: Read"), "sperre"),
    ("regeln: nein\n", "version"),
    ("- nur eine Liste\n", "version"),
])
def test_compiler_lehnt_ab(tmp_path, text, erwartet):
    with pytest.raises(regelwerk.RegelwerkFehler) as fehler:
        kompiliert(tmp_path, regeln_datei(tmp_path, text))
    assert any(erwartet in f for f in fehler.value.fehler), fehler.value.fehler
    assert not (tmp_path / "paket").exists()


def test_compiler_aufruf_meldet_ablehnung(tmp_path):
    pfad = regeln_datei(tmp_path, NUR_REGEL_OHNE_WARUM)
    ergebnis = subprocess.run([sys.executable, "-m", "guardrails.compiler", str(pfad), str(tmp_path / "out")],
                              cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert ergebnis.returncode == 1
    assert "ohne warum" in ergebnis.stderr


# --- Vergleichsdateien ----------------------------------------------------

ERZEUGT = ("claude-code/managed-settings.json", "hook/regeln.json", "hook/selbsttest.json", "gateway/config.yaml",
           "gateway/kette.json", "opencode/opencode.json", "opencode/leitplanken/index.js", "opencode/leitplanken/tui.js",
           "codex/requirements.toml", "REGELN.md")
# Die Vergleichsdateien entstehen mit dieser Gateway-Adresse (Option --gateway des Compilers).
GATEWAY = "https://ki-gateway.nordlicht.example"


@pytest.mark.parametrize("rules", VORLAGEN, ids=lambda p: p.parent.name)
def test_compiler_trifft_vergleichsdateien(tmp_path, rules):
    paket = kompiliert(tmp_path, rules, protokoll=compiler.PROTOKOLL, gateway=GATEWAY)
    erwartet = rules.parent / "erwartet"
    for name in ERZEUGT:
        assert (paket / name).read_text(encoding="utf-8") == (erwartet / name).read_text(encoding="utf-8"), name
    for name in compiler.HOOK_DATEIEN:
        assert (paket / "hook" / name).read_bytes() == (ROOT / "guardrails" / "hook" / name).read_bytes()
    for name in compiler.GATEWAY_DATEIEN:
        assert (paket / "gateway" / name).read_bytes() == (ROOT / "guardrails" / "gateway" / name).read_bytes()
    gesamt = sorted(p.relative_to(paket).as_posix() for p in paket.rglob("*") if p.is_file())
    assert gesamt == sorted([*ERZEUGT, *(f"hook/{n}" for n in compiler.HOOK_DATEIEN),
                             *(f"gateway/{n}" for n in compiler.GATEWAY_DATEIEN)])


def test_installpfad_landet_im_hook_befehl(tmp_path):
    paket = kompiliert(tmp_path, installpfad="/opt/leitplanken/", python="/usr/bin/python3")
    einstellungen = json.loads((paket / "claude-code" / "managed-settings.json").read_text())
    befehl = einstellungen["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
    assert befehl == '/usr/bin/python3 "/opt/leitplanken/claude_code.py"'
