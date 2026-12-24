"""Echter Lauf von Codex und OpenCode mit dem Regelpaket (mentor-skills-q62.8), in Docker.

Aufruf: `uv run pytest -m docker`; der normale Lauf überspringt diese Datei (Marker `docker`). Braucht
Docker, das Abbild python:3.11-slim im lokalen Cache, Codex ab compiler.CODEX_MINDESTENS als Release-Paket
unter ~/.local/share/codex/<version>/ und OpenCode unter ~/.local/share/opencode-bin/<version>/.

Aufbau je Fall: Wegwerf-Container ohne Netz, /etc/codex bzw. /etc/opencode aus dem erzeugten Paket nur
lesend eingebunden, der Hook nach /opt/leitplanken, als Gateway die Attrappe
tests/fixtures/leitplanken-agenten/attrappe.py (kein Modell, ruft einen vorgegebenen Shell- oder
Lese-Aufruf). Codex läuft mit gelockertem seccomp und AppArmor, damit sein Sandkasten (bwrap) im Container
starten kann; nur so lässt sich deny_read belegen. Volumes entstehen keine, die Container löschen sich.

Belegt am 24.12.2026 mit Codex 0.180.0 und OpenCode 2.4.4: Sperre mit der Meldung der Regel, Durchlassen,
fremder Anbieter nicht erreichbar (Codex setzt ihn auf das Gateway zurück, OpenCode
meldet das Modell als nicht verfügbar), Hook-Fehler sperrt (Codex onFailure, 0.171.0 dagegen fail-open), Plugin
aus dem Projekt nicht abschaltbar, kaputtes Plugin: das Netz in policies hält, Lesesperre für .env.
Nicht belegt: Befehle, die der Mensch mit `!` eingibt (beide ohne Hook), Codex auf einem Rechner ohne
nutzbaren Sandkasten (startet mit deny_read keine Sitzung).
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

pytestmark = pytest.mark.docker

ABBILD = "python:3.11-slim"
FIXTURES = ROOT / "tests" / "fixtures" / "leitplanken-agenten"
NORDLICHT = ROOT / "guardrails" / "beispiele" / "nordlicht-gmbh" / "rules.yaml"
GATEWAY = "http://127.0.0.1:8765"
MELDUNG = "Force-Push ist gesperrt (Regel kein-force-push)"


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(t) for t in re.findall(r"\d+", text)[:3])


def _neueste(ordner: Path, datei: str, mindestens: str = "0") -> Path | None:
    kandidaten = sorted((p for p in ordner.glob("*") if (p / datei).is_file()
                         and _version(p.name) >= _version(mindestens)), key=lambda p: _version(p.name))
    return kandidaten[-1] if kandidaten else None


CODEX = _neueste(Path.home() / ".local/share/codex", "bin/codex", compiler.CODEX_MINDESTENS)
OPENCODE = _neueste(Path.home() / ".local/share/opencode-bin", "opencode")


@pytest.fixture(scope="module")
def paket(tmp_path_factory):
    if shutil.which("docker") is None:
        pytest.skip("docker fehlt")
    if subprocess.run(["docker", "image", "inspect", ABBILD], capture_output=True).returncode:
        pytest.skip(f"{ABBILD} nicht im lokalen Cache")
    ziel = tmp_path_factory.mktemp("agenten") / "paket"
    compiler.kompiliere(NORDLICHT, ziel, installpfad="/opt/leitplanken", protokoll="/tmp/protokoll.jsonl",
                        gateway=GATEWAY)
    return ziel


def lauf(agent: str, fall: str, paket: Path, aus: Path, *, etc: Path | None = None) -> dict:
    """Ein Fall im Wegwerf-Container; gibt Ausgabe, Anfragen an die Attrappe, Protokoll und Marke zurück."""
    aus.mkdir(parents=True, exist_ok=True)
    aus.chmod(0o777)
    if agent == "codex":
        binaer, ziel, extra = f"{CODEX}:/codex:ro", "/etc/codex", [
            "--security-opt", "seccomp=unconfined", "--security-opt", "apparmor=unconfined"]
    else:
        binaer, ziel, extra = f"{OPENCODE}:/opencode:ro", "/etc/opencode", []
    befehl = ["docker", "run", "--rm", "--name", f"mentor-lauf-{agent}-{uuid.uuid4().hex[:8]}", "--network", "none",
              *extra, "-v", binaer, "-v", f"{etc or paket / agent}:{ziel}:ro",
              "-v", f"{paket / 'hook'}:/opt/leitplanken:ro", "-v", f"{FIXTURES}:/attrappe:ro", "-v", f"{aus}:/aus",
              ABBILD, "sh", f"/attrappe/{agent}.sh", fall]
    subprocess.run(befehl, capture_output=True, text=True, timeout=300, check=True)

    def zeilen(name):
        pfad = aus / name
        return [json.loads(z) for z in pfad.read_text().splitlines()] if pfad.exists() else []

    anfragen = [z for z in zeilen("attrappe.jsonl") if z.get("methode") == "POST"]
    return {"ausgabe": (aus / "ausgabe.txt").read_text(errors="replace"), "anfragen": anfragen,
            "ergebnisse": [z["werkzeugergebnis"] for z in anfragen if z.get("werkzeugergebnis")],
            "protokoll": zeilen("protokoll.jsonl"), "marke": (aus / "marke").exists()}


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


def test_codex_liest_zugangsdateien_im_heim_nicht(codex):
    ergebnis = codex("lesen")
    assert any("Permission denied" in e and "offen" in e for e in ergebnis["ergebnisse"])
    assert not any("GEHEIM" in e for e in ergebnis["ergebnisse"])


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


def test_opencode_lesewerkzeug_sperrt_zugangsdateien(opencode):
    gesperrt = opencode("lesen-gesperrt")
    assert any("Blocked by configuration policy" in e for e in gesperrt["ergebnisse"])
    frei = opencode("lesen-frei")
    assert any("offen" in e for e in frei["ergebnisse"])
