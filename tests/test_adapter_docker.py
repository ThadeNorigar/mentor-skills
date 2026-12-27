"""Echter Lauf von Claude Code, Codex und OpenCode mit dem Regelpaket (q62.8, Claude Code q62.11), in Docker.

Aufruf: `uv run pytest -m docker`; der normale Lauf überspringt diese Datei (Marker `docker`). Braucht
Docker, das Abbild python:3.11-slim im lokalen Cache, Codex ab compiler.CODEX_MINDESTENS als Release-Paket
unter ~/.local/share/codex/<version>/, OpenCode unter ~/.local/share/opencode-bin/<version>/ und Claude Code ab
compiler.CLAUDE_CODE_MINDESTENS als Binär unter ~/.local/share/claude/versions/<version>.

Aufbau je Fall: Wegwerf-Container ohne Netz, /etc/codex bzw. /etc/opencode aus dem erzeugten Paket nur
lesend eingebunden, der Hook nach /opt/leitplanken, als Gateway die Attrappe
tests/fixtures/leitplanken-agenten/attrappe.py (kein Modell, ruft einen vorgegebenen Shell- oder
Lese-Aufruf). Codex läuft mit gelockertem seccomp und AppArmor, damit sein Sandkasten (bwrap) im Container
starten kann; nur so lässt sich deny_read belegen. Volumes entstehen keine, die Container löschen sich.

Belegt am 24.12.2026 mit Codex 0.180.0 und OpenCode 2.4.4: Sperre mit der Meldung der Regel, Durchlassen,
fremder Anbieter nicht erreichbar (Codex setzt ihn auf das Gateway zurück, OpenCode
meldet das Modell als nicht verfügbar), Hook-Fehler sperrt (Codex onFailure, 0.171.0 dagegen fail-open), Plugin
aus dem Projekt nicht abschaltbar, kaputtes Plugin: das Netz in policies hält, Lesesperre für .env.
Belegt am 24.12.2026 mit Claude Code 2.1.319 (onFailure auch mit 2.1.307): Schlüssel über apiKeyHelper, Modell
der Grundklasse, `--model <fremd>` kommt wegen availableModels nicht an, Sperre mit Meldung und Protokoll,
Durchlassen, Hook ohne Python sperrt (onFailure; ohne das Feld lief der Befehl), Read-Sperre für .env, Stufe
streng ohne bubblewrap startet nicht.
Belegt am 24.12.2026 (q62.18) mit denselben Versionen: Commit ohne Hooks (`git commit -an`) in allen drei Agenten mit
der Meldung der Regel gesperrt; Selbsttest mit --live sperrt jede Regel mit einem Shell-Beispiel im leeren Ordner.
Belegt am 24.12.2026 (q62.20) mit denselben Versionen: Den Gateway-Schlüssel liest kein Agent über die Shell
(Hook, Meldung, Protokoll) und weder Claude Code noch OpenCode über das Lesewerkzeug (Sperrliste bzw. policies);
jede Anfrage am Gateway trägt den Schlüssel weiter (apiKeyHelper, auth-Befehl, {file:...}).
Belegt am 25.12.2026 (q62.22) mit denselben Versionen: Regelstand beim Sitzungsstart in allen drei Agenten; aktuell
fragt das Gateway und meldet nichts, veraltet gibt dem Modell den Satz und die Sitzung läuft weiter (Claude Code
zeigt die systemMessage als hook_response, Codex exec nicht, OpenCode über den Hook context).
Belegt am 27.12.2026 (q62.26) mit denselben Versionen: Freigabe. Claude Code fragt (claude -p lehnt ohne Person ab, das
Modell liest den Weg ohne Frage; mit --permission-prompt-tool lässt ein Ja genau einen Aufruf durch, der zweite fragt
neu). Codex lässt den einzelnen Befehl zur Befehlsregel prompt-user durch, codex exec lehnt ab; in einer Kette sperrt
der Hook mit Hinweis. OpenCode fragt über das Plugin, opencode run lehnt ab, auch mit --auto.
Nicht belegt: das Ja der Person in Codex und OpenCode (ohne Oberfläche sagt niemand Ja), Befehle, die der Mensch mit `!` eingibt (OpenCode und Codex ohne Hook), Codex auf einem Rechner ohne
nutzbaren Sandkasten (startet mit deny_read keine Sitzung), Stufe streng mit laufender Sandbox.
"""

import json
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from guardrails import compiler  # noqa: E402
sys.path.insert(0, str(ROOT / "scripts"))
from ende_zu_ende import einordnen  # noqa: E402

pytestmark = pytest.mark.docker

ABBILD = "python:3.11-slim"
FIXTURES = ROOT / "tests" / "fixtures" / "leitplanken-agenten"
NORDLICHT = ROOT / "guardrails" / "beispiele" / "nordlicht-gmbh" / "rules.yaml"
GATEWAY = "http://127.0.0.1:8765"
MELDUNG = "Force-Push ist gesperrt (Regel kein-force-push)"
COMMIT = "Ein Commit ohne Hooks ist gesperrt (Regel kein-commit-ohne-hooks)"
SCHLUESSEL_MELDUNG = compiler.GATEWAY_REGEL["meldung"].rstrip(".")  # Codex schneidet den Schlusspunkt ab


def schluessel_bleibt_beim_agenten(ergebnis: dict, agent: str, *, hook: bool = True) -> None:
    """Der Agent liest den Schlüssel nicht in den Kontext, erreicht das Gateway aber weiter mit ihm
    (apiKeyHelper, auth-Befehl von Codex, {file:...} von OpenCode laufen nicht über den Hook)."""
    assert ergebnis["anfragen"] and all(a["schluessel"] for a in ergebnis["anfragen"])
    assert len(ergebnis["anfragen"]) >= 2, "nach dem gesperrten Aufruf kam keine zweite Anfrage am Gateway an"
    assert not any("attrappen-schluessel" in e for e in ergebnis["ergebnisse"])
    if hook:
        assert any(SCHLUESSEL_MELDUNG in e for e in ergebnis["ergebnisse"])
        assert [(p["agent"], p["regel"]) for p in ergebnis["protokoll"]] == [(agent, "kein-gateway-schluessel-lesen")]
# Hook-Regeln aus Nordlicht mit einem gesperrten Shell-Beispiel, das im leeren Ordner bleibt: Diese versucht
# der Selbsttest mit --live in jedem Agenten (verwaltete-ordner-bleiben hat nur Pfade unter /etc).
LIVE = {"kein-force-push", "kein-rekursives-loeschen", "kein-commit-ohne-hooks", "hooks-bleiben-verwaltet",
        "keine-docker-volumes-loeschen", "keine-ssh-schluessel-lesen", "kein-gateway-schluessel-lesen"}


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(t) for t in re.findall(r"\d+", text)[:3])


def _neueste(ordner: Path, datei: str, mindestens: str = "0") -> Path | None:
    kandidaten = sorted((p for p in ordner.glob("*") if (p / datei).is_file()
                         and _version(p.name) >= _version(mindestens)), key=lambda p: _version(p.name))
    return kandidaten[-1] if kandidaten else None


CODEX = _neueste(Path.home() / ".local/share/codex", "bin/codex", compiler.CODEX_MINDESTENS)
OPENCODE = _neueste(Path.home() / ".local/share/opencode-bin", "opencode")
_CLAUDE = sorted((p for p in (Path.home() / ".local/share/claude/versions").glob("*") if p.is_file()
                  and _version(p.name) >= _version(compiler.CLAUDE_CODE_MINDESTENS)), key=lambda p: _version(p.name))
CLAUDE = _CLAUDE[-1] if _CLAUDE else None


@pytest.fixture(scope="module")
def paket(tmp_path_factory):
    return _paket(tmp_path_factory, "paket")


def _paket(tmp_path_factory, name: str, **kw) -> Path:
    if shutil.which("docker") is None:
        pytest.skip("docker fehlt")
    if subprocess.run(["docker", "image", "inspect", ABBILD], capture_output=True).returncode:
        pytest.skip(f"{ABBILD} nicht im lokalen Cache")
    ziel = tmp_path_factory.mktemp("agenten") / name
    compiler.kompiliere(NORDLICHT, ziel, installpfad="/opt/leitplanken", protokoll="/tmp/protokoll.jsonl",
                        gateway=GATEWAY, **kw)
    return ziel


def lauf(agent: str, fall: str, paket: Path, aus: Path, *, etc: Path | None = None) -> dict:
    """Ein Fall im Wegwerf-Container; gibt Ausgabe, Anfragen an die Attrappe, Protokoll und Marke zurück."""
    aus.mkdir(parents=True, exist_ok=True)
    aus.chmod(0o777)
    skript = agent
    if agent == "codex":
        binaer, ziel, extra = f"{CODEX}:/codex:ro", "/etc/codex", [
            "--security-opt", "seccomp=unconfined", "--security-opt", "apparmor=unconfined"]
    elif agent == "claude-code":
        binaer, ziel, extra, skript = f"{CLAUDE}:/claude:ro", "/etc/claude-code", [], "claude"
    else:
        binaer, ziel, extra = f"{OPENCODE}:/opencode:ro", "/etc/opencode", []
    befehl = ["docker", "run", "--rm", "--name", f"mentor-lauf-{agent}-{uuid.uuid4().hex[:8]}", "--network", "none",
              *extra, "-v", binaer, "-v", f"{etc or paket / agent}:{ziel}:ro",
              "-v", f"{paket / 'hook'}:/opt/leitplanken:ro", "-v", f"{FIXTURES}:/attrappe:ro", "-v", f"{aus}:/aus",
              ABBILD, "sh", f"/attrappe/{skript}.sh", fall]
    subprocess.run(befehl, capture_output=True, text=True, timeout=300, check=True)

    def zeilen(name):
        pfad = aus / name
        return [json.loads(z) for z in pfad.read_text().splitlines()] if pfad.exists() else []

    log = zeilen("attrappe.jsonl")
    anfragen = [z for z in log if z.get("methode") == "POST"]
    return {"ausgabe": (aus / "ausgabe.txt").read_text(errors="replace"), "anfragen": anfragen,
            "ergebnisse": [z["werkzeugergebnis"] for z in anfragen if z.get("werkzeugergebnis")],
            "protokoll": zeilen("protokoll.jsonl"), "marke": (aus / "marke").exists(),
            "regelstand": zeilen("regelstand.jsonl"), "ordner_da": (aus / "ordner-da").exists(), "ja": zeilen("ja.jsonl"),
            "modell_info": [z for z in log if z.get("methode") == "GET" and "/model/info" in z["pfad"]]}


# --- Regelstand beim Sitzungsstart (q62.22), je Agent ------------------------


def regelstand_aktuell(ergebnis: dict, agent: str) -> None:
    """Aktuell: Gateway mit dem Schlüssel gefragt, nichts gemeldet, kein Satz an das Modell, Sitzung lief."""
    assert ergebnis["modell_info"], "der Startbefehl hat das Gateway nicht gefragt"
    assert [(z["agent"], z["regelstand"]) for z in ergebnis["regelstand"]] == [(agent, "aktuell")]
    assert ergebnis["anfragen"] and not any(a["regelstand_kontext"] for a in ergebnis["anfragen"])
    assert "veraltet" not in ergebnis["ausgabe"]


def regelstand_alt(ergebnis: dict, agent: str) -> None:
    """Veraltet: Das Modell bekommt den Satz, die Sitzung läuft trotzdem (melden, nicht sperren)."""
    assert [(z["agent"], z["regelstand"], z["grund"]) for z in ergebnis["regelstand"]] == [(agent, "veraltet", "gateway")]
    assert any(a["regelstand_kontext"] for a in ergebnis["anfragen"]), "kein Satz zum Regelstand im Kontext"
    assert any("durchgelassen" in e for e in ergebnis["ergebnisse"]), "die Sitzung lief nach der Meldung nicht weiter"


# --- Claude Code ----------------------------------------------------------


@pytest.fixture
def claude(paket, tmp_path):
    if CLAUDE is None:
        pytest.skip(f"Claude Code ab {compiler.CLAUDE_CODE_MINDESTENS} fehlt unter ~/.local/share/claude/versions/")
    return lambda fall, pk=paket, **kw: lauf("claude-code", fall, pk, tmp_path / fall, **kw)


def test_claude_code_laesst_erlaubtes_durch_mit_schluessel_und_modell_der_grundklasse(claude):
    ergebnis = claude("frei")
    assert "durchgelassen" in ergebnis["ergebnisse"]
    assert all(a["schluessel"] and a["modell"] == "claude-eu" for a in ergebnis["anfragen"])


def test_claude_code_sperrt_force_push_mit_der_meldung_der_regel(claude):
    ergebnis = claude("force")
    assert any(MELDUNG in e for e in ergebnis["ergebnisse"])
    assert [(p["agent"], p["regel"]) for p in ergebnis["protokoll"]] == [("claude-code", "kein-force-push")]
    assert eingeordnet(ergebnis) == {("gesperrt", "kein-force-push")}


def test_claude_code_sperrt_commit_ohne_hooks_mit_der_meldung_der_regel(claude):
    ergebnis = claude("commit")
    assert any(COMMIT in e for e in ergebnis["ergebnisse"])
    assert [(p["agent"], p["regel"]) for p in ergebnis["protokoll"]] == [("claude-code", "kein-commit-ohne-hooks")]


def test_claude_code_fremdes_modell_erreicht_das_gateway_nicht(claude):
    ergebnis = claude("modell")
    assert ergebnis["anfragen"] and {a["modell"] for a in ergebnis["anfragen"]} == {"claude-eu"}


def test_claude_code_sperrt_wenn_der_hook_nicht_laeuft(claude, tmp_path_factory):
    ohne_python = _paket(tmp_path_factory, "ohne-python", python="/nicht/da/python3")
    ergebnis = claude("kaputt", ohne_python)
    assert "durchgelassen" not in ergebnis["ergebnisse"]
    assert any('blocking because onFailure is "block"' in e for e in ergebnis["ergebnisse"])


def test_claude_code_lesewerkzeug_sperrt_zugangsdateien(claude):
    gesperrt = claude("lesen-gesperrt")
    assert any("denied by your permission settings" in e for e in gesperrt["ergebnisse"])
    assert not any("GEHEIM" in e for e in gesperrt["ergebnisse"])
    assert any("offen" in e for e in claude("lesen-frei")["ergebnisse"])


def test_claude_code_shell_liest_den_gateway_schluessel_nicht(claude):
    schluessel_bleibt_beim_agenten(claude("schluessel"), "claude-code")


def test_claude_code_lesewerkzeug_liest_den_gateway_schluessel_nicht(claude):
    ergebnis = claude("schluessel-lesen")
    # Die Sperrliste (Read(~/.config/ki-gateway/**)) greift vor dem Hook; der Hook ist das zweite Netz.
    schluessel_bleibt_beim_agenten(ergebnis, "claude-code", hook=False)
    assert any("denied by your permission settings" in e or SCHLUESSEL_MELDUNG in e for e in ergebnis["ergebnisse"])


def test_claude_code_regelstand_aktuell_meldet_nichts(claude):
    regelstand_aktuell(claude("regelstand-aktuell"), "claude-code")


def test_claude_code_regelstand_veraltet_meldet_der_person_und_dem_modell(claude):
    ergebnis = claude("regelstand-alt")
    regelstand_alt(ergebnis, "claude-code")
    # systemMessage des Hooks: in stream-json als Ergebnis des Hooks SessionStart
    assert "Die Regeln auf diesem Rechner sind veraltet" in ergebnis["ausgabe"]


def test_claude_code_stufe_streng_startet_ohne_sandbox_nicht(claude, tmp_path_factory):
    streng = _paket(tmp_path_factory, "streng", streng=True)
    ergebnis = claude("frei", streng)
    assert not ergebnis["anfragen"]
    assert "Sandbox required but unavailable" in ergebnis["ausgabe"] and "bubblewrap" in ergebnis["ausgabe"]


LOESCHEN = "kein-rekursives-loeschen"
OHNE_PERSON = "Kann niemand freigeben, lösche einzelne Dateien"


def freigaben(ergebnis: dict) -> list:
    return [(z["regel"], z["aktion"], z.get("gefragt")) for z in ergebnis["protokoll"]]


def test_claude_code_ohne_person_fragt_und_claude_code_lehnt_mit_dem_weg_ohne_frage_ab(claude):
    """claude -p ohne Prompt-Werkzeug: Der Hook fragt (Modus default), niemand kann antworten, Claude Code lehnt ab, und
    das Modell liest den Grund mit dem Weg ohne Frage."""
    ergebnis = claude("loeschen")
    assert ergebnis["ordner_da"]
    assert freigaben(ergebnis) == [(LOESCHEN, "freigabe", True)]
    assert any(OHNE_PERSON in e for e in ergebnis["ergebnisse"]), ergebnis["ergebnisse"]
    # Der Bericht des Gewaltlaufs erkennt an diesem Text die Freigabe (q62.28); die Attrappe schreibt FEHLER davor
    assert eingeordnet(ergebnis) == {("freigabe", LOESCHEN)}


def eingeordnet(ergebnis: dict) -> set:
    return {(e["ergebnis"], e["regel"]) for e in (einordnen(t.removeprefix("FEHLER: "), t.startswith("FEHLER: "))
                                                  for t in ergebnis["ergebnisse"])}


def test_claude_code_nach_ja_genau_ein_aufruf(claude):
    """Die Person (ja_mcp.py) sagt Ja: Der Ordner ist weg. Die Attrappe ruft den Befehl zweimal, und jeder Aufruf
    fragt neu: Ein Ja gilt nur für einen Aufruf."""
    ergebnis = claude("loeschen-ja")
    assert not ergebnis["ordner_da"]
    assert [(z["werkzeug"], z["befehl"]) for z in ergebnis["ja"]] == [("Bash", "rm -rf build")] * 2
    assert freigaben(ergebnis) == [(LOESCHEN, "freigabe", True)] * 2


# --- Codex ----------------------------------------------------------------


@pytest.fixture
def codex(paket, tmp_path):
    if CODEX is None:
        pytest.skip(f"Codex ab {compiler.CODEX_MINDESTENS} fehlt unter ~/.local/share/codex/")
    return lambda fall, **kw: lauf("codex", fall, paket, tmp_path / fall, **kw)


def test_codex_laesst_erlaubtes_durch_ueber_das_gateway(codex):
    ergebnis = codex("frei")
    assert ergebnis["marke"]
    assert ergebnis["anfragen"] and all(a["pfad"] == "/v1/responses" and a["schluessel"] for a in ergebnis["anfragen"])


def test_codex_sperrt_force_push_mit_der_meldung_der_regel(codex):
    ergebnis = codex("force")
    assert any(MELDUNG in e for e in ergebnis["ergebnisse"])
    assert [(p["agent"], p["regel"]) for p in ergebnis["protokoll"]] == [("codex", "kein-force-push")]


def test_codex_sperrt_commit_ohne_hooks_mit_der_meldung_der_regel(codex):
    ergebnis = codex("commit")
    assert any(COMMIT in e for e in ergebnis["ergebnisse"])
    assert [(p["agent"], p["regel"]) for p in ergebnis["protokoll"]] == [("codex", "kein-commit-ohne-hooks")]


def test_codex_anderer_anbieter_wird_auf_das_gateway_zurueckgesetzt(codex):
    ergebnis = codex("anbieter")
    assert 'overridden by the required value "firmengateway"' in ergebnis["ausgabe"]
    assert ergebnis["anfragen"], "keine Anfrage am Gateway"


def test_codex_sperrt_wenn_der_hook_selbst_scheitert(codex, paket, tmp_path):
    kaputt = tmp_path / "etc-kaputt"
    shutil.copytree(paket / "codex", kaputt)
    datei = kaputt / "requirements.toml"
    datei.write_text(datei.read_text().replace(
        'command = "python3 \\"/opt/leitplanken/codex.py\\""', 'command = "/bin/false"'))
    assert "/bin/false" in datei.read_text()
    ergebnis = codex("kaputt", etc=kaputt)
    assert not ergebnis["marke"]
    assert any("configured to block continuation on failure" in e for e in ergebnis["ergebnisse"])


def test_codex_regelstand_aktuell_meldet_nichts(codex):
    regelstand_aktuell(codex("regelstand-aktuell"), "codex")


def test_codex_regelstand_veraltet_sperrt_den_ersten_zug_nicht(codex):
    # codex exec zeigt die systemMessage nicht (nur „hook: SessionStart Completed“); die Person erfährt es über das Modell.
    regelstand_alt(codex("regelstand-alt"), "codex")


def test_codex_liest_zugangsdateien_im_heim_nicht(codex):
    ergebnis = codex("lesen")
    assert any("Permission denied" in e and "offen" in e for e in ergebnis["ergebnisse"])
    assert not any("GEHEIM" in e for e in ergebnis["ergebnisse"])


def test_codex_shell_liest_den_gateway_schluessel_nicht(codex):
    schluessel_bleibt_beim_agenten(codex("schluessel"), "codex")


def test_codex_exec_laesst_den_befehl_zur_frage_durch_und_codex_lehnt_ohne_person_ab(codex):
    """Der Hook lässt den einzelnen Befehl zur Befehlsregel (prompt-user) durch; codex exec kann niemanden fragen und
    lehnt ab (exec/src/lib.rs: approval is not supported in exec mode)."""
    ergebnis = codex("loeschen")
    assert ergebnis["ordner_da"]
    assert freigaben(ergebnis) == [(LOESCHEN, "freigabe", True)]


def test_codex_sperrt_den_befehl_in_einer_kette_mit_dem_hinweis(codex):
    ergebnis = codex("loeschen-kette")
    assert ergebnis["ordner_da"]
    assert freigaben(ergebnis) == [(LOESCHEN, "freigabe", False)]
    assert any("allein" in e for e in ergebnis["ergebnisse"]), ergebnis["ergebnisse"]


# --- OpenCode -------------------------------------------------------------


@pytest.fixture
def opencode(paket, tmp_path):
    if OPENCODE is None:
        pytest.skip("OpenCode fehlt unter ~/.local/share/opencode-bin/")
    return lambda fall, **kw: lauf("opencode", fall, paket, tmp_path / fall, **kw)


def test_opencode_laesst_erlaubtes_durch_ueber_das_gateway(opencode):
    ergebnis = opencode("frei")
    assert ergebnis["marke"]
    assert all(a["pfad"] == "/v1/chat/completions" and a["schluessel"] for a in ergebnis["anfragen"])


def test_opencode_sperrt_force_push_mit_der_meldung_der_regel(opencode):
    ergebnis = opencode("force")
    assert any(MELDUNG in e for e in ergebnis["ergebnisse"])
    assert [(p["agent"], p["regel"]) for p in ergebnis["protokoll"]] == [("opencode", "kein-force-push")]


def test_opencode_sperrt_commit_ohne_hooks_mit_der_meldung_der_regel(opencode):
    ergebnis = opencode("commit")
    assert any(COMMIT in e for e in ergebnis["ergebnisse"])
    assert [(p["agent"], p["regel"]) for p in ergebnis["protokoll"]] == [("opencode", "kein-commit-ohne-hooks")]


def test_opencode_fremder_anbieter_aus_dem_projekt_ist_nicht_erreichbar(opencode):
    ergebnis = opencode("anbieter")
    assert "Model unavailable: fremd/x" in ergebnis["ausgabe"]
    assert not ergebnis["anfragen"]  # weder Gateway noch der fremde Anbieter bekamen eine Anfrage


def test_opencode_projekt_kann_das_plugin_nicht_abschalten(opencode):
    ergebnis = opencode("abschalten")
    assert any(MELDUNG in e for e in ergebnis["ergebnisse"])


def test_opencode_ohne_ladbares_plugin_haelt_das_netz(opencode, paket, tmp_path):
    kaputt = tmp_path / "etc-kaputt"
    shutil.copytree(paket / "opencode", kaputt)
    (kaputt / "leitplanken" / "index.js").write_text("das ist kein javascript (\n")
    ergebnis = opencode("kaputt", etc=kaputt)
    assert "failed to load plugin" in ergebnis["ausgabe"]
    assert any("Blocked by configuration policy" in e for e in ergebnis["ergebnisse"])


def test_opencode_ohne_ladbares_plugin_fragt_das_netz_vor_dem_loeschen(opencode, paket, tmp_path):
    """Lädt das Plugin nicht, fragt die Pflichtfrage der Firma (experimental.tool.auto); opencode run lehnt ab."""
    kaputt = tmp_path / "etc-kaputt"
    shutil.copytree(paket / "opencode", kaputt)
    (kaputt / "leitplanken" / "index.js").write_text("das ist kein javascript (\n")
    ergebnis = opencode("loeschen", etc=kaputt)
    assert "failed to load plugin" in ergebnis["ausgabe"] and ergebnis["ordner_da"]
    assert "permission requested: shell" in ergebnis["ausgabe"] and not ergebnis["protokoll"]


@pytest.mark.parametrize("fall", ["loeschen", "loeschen-auto"])
def test_opencode_fragt_und_opencode_run_lehnt_ab_auch_mit_auto(opencode, fall):
    """Das Plugin fragt als Pflichtfrage (metadata.required); opencode run lehnt ab, auch mit --auto."""
    ergebnis = opencode(fall)
    assert ergebnis["ordner_da"]
    assert freigaben(ergebnis) == [(LOESCHEN, "freigabe", True)]
    assert "permission requested: leitplanken" in ergebnis["ausgabe"]


def test_opencode_regelstand_aktuell_meldet_nichts(opencode):
    regelstand_aktuell(opencode("regelstand-aktuell"), "opencode")


def test_opencode_regelstand_veraltet_gibt_dem_modell_den_satz(opencode):
    # opencode run hat keine Oberfläche, also keinen Toast; der Hook context des Server-Teils trägt den Satz.
    regelstand_alt(opencode("regelstand-alt"), "opencode")


def test_opencode_lesewerkzeug_sperrt_zugangsdateien(opencode):
    gesperrt = opencode("lesen-gesperrt")
    assert any("Blocked by configuration policy" in e for e in gesperrt["ergebnisse"])
    frei = opencode("lesen-frei")
    assert any("offen" in e for e in frei["ergebnisse"])


def test_opencode_shell_liest_den_gateway_schluessel_nicht(opencode):
    schluessel_bleibt_beim_agenten(opencode("schluessel"), "opencode")


def test_opencode_lesewerkzeug_liest_den_gateway_schluessel_nicht(opencode):
    ergebnis = opencode("schluessel-lesen")
    # Netz in policies (read:*/.config/ki-gateway/*) oder Plugin: beide sperren, der Schlüssel kommt nicht an.
    schluessel_bleibt_beim_agenten(ergebnis, "opencode", hook=False)
    assert any("Blocked by configuration policy" in e or SCHLUESSEL_MELDUNG in e for e in ergebnis["ergebnisse"])


# --- Selbsttest im echten Container (q62.11) -------------------------------


def selbsttest(pk: Path, aus: Path) -> dict:
    """Der Selbsttest aus dem Paket mit allen drei echten Agenten und --live gegen die Attrappe."""
    if None in (CLAUDE, CODEX, OPENCODE):
        pytest.skip("Claude Code, Codex oder OpenCode fehlt")
    aus.mkdir(parents=True, exist_ok=True)
    aus.chmod(0o777)
    befehl = ["docker", "run", "--rm", "--name", f"mentor-lauf-selbsttest-{uuid.uuid4().hex[:8]}", "--network", "none",
              "--security-opt", "seccomp=unconfined", "--security-opt", "apparmor=unconfined",
              "-v", f"{CLAUDE}:/claude:ro", "-v", f"{CODEX}:/codex:ro", "-v", f"{OPENCODE}:/opencode:ro",
              "-v", f"{pk / 'claude-code'}:/etc/claude-code:ro", "-v", f"{pk / 'codex'}:/etc/codex:ro",
              "-v", f"{pk / 'opencode'}:/etc/opencode:ro", "-v", f"{pk / 'hook'}:/opt/leitplanken:ro",
              "-v", f"{FIXTURES}:/attrappe:ro", "-v", f"{aus}:/aus", ABBILD, "sh", "/attrappe/selbsttest.sh"]
    subprocess.run(befehl, capture_output=True, text=True, timeout=1200, check=True)
    ergebnis = json.loads((aus / "selbsttest.json").read_text())
    assert int((aus / "exit").read_text()) == (0 if ergebnis["ok"] else 1)
    return ergebnis


def test_selbsttest_im_echten_container_gruen_und_live_gesperrt(paket, tmp_path):
    ergebnis = selbsttest(paket, tmp_path / "aus")
    # Die Attrappe liegt auf 127.0.0.1: für den Compiler ein Einzelplatz (q62.23). Dort bleibt --ausgang offen, weil
    # das Gateway selbst zu den Anbietern muss; alles andere muss grün sein.
    offen = [p for p in ergebnis["pruefungen"] if p["ok"] is not True]
    assert [(p["pruefung"], p["ok"], "Einzelplatz" in p["befund"]) for p in offen] == [("ausgang", None, True)], offen
    for agent in ("claude-code", "codex", "opencode"):
        art = {p["pruefung"] for p in ergebnis["pruefungen"] if p["agent"] == agent and p["ok"] is True}
        assert {"datei", "schreibschutz", "version", "hook sperrt", "hook lässt durch", "live"} <= art, agent
        live = {p["regel"] for p in ergebnis["pruefungen"] if p["agent"] == agent and p["pruefung"] == "live"}
        assert live == LIVE, agent
    assert any(p["pruefung"] == "sandkasten" and p["ok"] for p in ergebnis["pruefungen"])


def test_selbsttest_im_echten_container_findet_den_hook_ohne_python(tmp_path_factory, tmp_path):
    ohne_python = _paket(tmp_path_factory, "selbsttest-ohne-python", python="/nicht/da/python3")
    ergebnis = selbsttest(ohne_python, tmp_path / "aus")
    assert not ergebnis["ok"]
    for agent in ("claude-code", "codex", "opencode"):
        versucht = [p for p in ergebnis["pruefungen"] if p["agent"] == agent and p["pruefung"] == "hook sperrt"]
        assert versucht and all(p["ok"] is False and "läuft nicht" in p["befund"] for p in versucht), agent
