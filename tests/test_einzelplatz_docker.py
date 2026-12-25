"""Echter Lauf Einzelplatz (mentor-skills-q62.23): Gateway leicht aus dem Kit auf demselben Rechner, in Docker.

Aufruf: `uv run pytest -m docker tests/test_einzelplatz_docker.py`; der normale Lauf überspringt die Datei (Marker
`docker`). Braucht Docker mit compose, die Abbilder von LiteLLM (tests/test_gateway_docker.py) und python:3.11-slim im
lokalen Cache, für den Fall mit Claude Code dessen Binär (tests/test_adapter_docker.py).

Aufbau wie bei der Person: Ordner mit docker-compose.yml und einrichten.sh aus docs/it-kit/einzelplatz/, das Paket mit
`--gateway http://127.0.0.1:<port>`, `./einrichten.sh leicht`, `docker compose up -d`. Statt eines Anbieters läuft die
Attrappe tests/gateway_attrappe.py als zweiter Dienst (Datei docker-compose.override.yml, die compose von selbst
dazunimmt). Claude Code läuft im Container mit dem Netz des Rechners (`--network host`), also wie auf dem Rechner
selbst, mit den verwalteten Einstellungen und dem Hook aus dem Paket (Docker hier rootless: root im Container ist
die Person auf dem Rechner und liest ihre Schlüsseldatei mit Rechten 600). Keine Datenbank, keine Volumes; der Lauf
entfernt seine Container mit `docker compose down`.

Belegt: einrichten.sh und das Kit starten das Gateway ohne Datenbank; der Selbsttest ist mit dem Schlüssel aus
einrichten.sh grün, der Deckel offen (LiteLLM ohne Datenbank); der Regelstand beim Start ist aktuell; Claude Code geht
über 127.0.0.1 und das Gateway zur Attrappe. Gateway gestoppt: Selbsttest und Startmeldung sagen, wie man es startet.
"""

import json
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from guardrails import compiler  # noqa: E402
from test_adapter_docker import CLAUDE  # noqa: E402
from test_gateway_docker import LITELLM, PROBE, PYTHON, _abbild_da  # noqa: E402

pytestmark = pytest.mark.docker

KIT = ROOT / "docs" / "it-kit" / "einzelplatz"
STARTEN = "docker compose up -d"
INSTALL = "/opt/leitplanken"
ANBIETER_ZUGANG = "ATTRAPPE_API_KEY"  # Name aus PROBE (os.environ/...), Wert egal
ERWARTET = {"schlüssel", "erreichbar", "modelle", "budget", "zählen", "verweigert", "gegenprobe"}


def _freier_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Einzelplatz:
    def __init__(self, tmp: Path):
        self.tmp, self.ordner, self.heim = tmp, tmp / "ki-gateway", tmp / "heim"
        self.projekt = f"mentor-lauf-einzel-{uuid.uuid4().hex[:8]}"
        self.port = _freier_port()
        self.adresse = f"http://127.0.0.1:{self.port}"
        self.protokoll = tmp / "hook" / "protokoll.jsonl"

    def compose(self, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        return subprocess.run(["docker", "compose", "-p", self.projekt, *args], cwd=self.ordner, capture_output=True,
                              text=True, timeout=300, check=check)

    def richte_ein(self) -> None:
        self.ordner.mkdir()
        self.heim.mkdir()
        self.protokoll.parent.mkdir()
        for name in ("docker-compose.yml", "einrichten.sh"):
            shutil.copy(KIT / name, self.ordner / name)
        compiler.kompiliere(PROBE, self.ordner / "paket", gateway=self.adresse, installpfad=INSTALL,
                            protokoll=str(self.protokoll))
        (self.ordner / "docker-compose.override.yml").write_text(json.dumps({"services": {"attrappe": {
            "image": PYTHON, "command": ["python", "/attrappe.py"], "ports": ["127.0.0.1::8080"],
            "volumes": [f"{ROOT / 'tests' / 'gateway_attrappe.py'}:/attrappe.py:ro"]}}}), encoding="utf-8")
        # Probe-Wurzel für die Skripte auf dem Rechner: die Datei von Claude Code an ihrem Zielpfad.
        ziel = self.tmp / "wurzel" / compiler.ZIELE["claude-code/managed-settings.json"].lstrip("/")
        ziel.parent.mkdir(parents=True)
        shutil.copy(self.ordner / "paket" / "claude-code" / "managed-settings.json", ziel)
        lauf = subprocess.run(["sh", "./einrichten.sh", "leicht"], cwd=self.ordner, capture_output=True, text=True,
                              timeout=30, env={"PATH": "/usr/bin:/bin", "HOME": str(self.heim)}, check=True)
        assert "gesetzt" in lauf.stdout
        with (self.ordner / ".env").open("a", encoding="utf-8") as env:
            env.write(f"GATEWAY_PORT={self.port}\n{ANBIETER_ZUGANG}=attrappe\n")

    def starte(self) -> None:
        self.compose("up", "-d")
        for _ in range(240):
            try:
                with urllib.request.urlopen(f"{self.adresse}/health/readiness", timeout=2) as antwort:
                    if antwort.status == 200:
                        return
            except (urllib.error.URLError, ConnectionError, OSError):
                pass
            time.sleep(1)
        raise RuntimeError("Gateway startet nicht:\n" + self.compose("logs", "gateway", check=False).stdout[-4000:])

    def attrappe(self) -> list[dict]:
        port = self.compose("port", "attrappe", "8080").stdout.strip()
        with urllib.request.urlopen(f"http://{port}/_anfragen", timeout=5) as antwort:
            return json.loads(antwort.read())

    def hook(self, skript: str, *args: str, eingabe: str = "") -> subprocess.CompletedProcess:
        """Ein Skript des Pakets auf dem Rechner, als die Person (HOME mit der Schlüsseldatei aus einrichten.sh)."""
        return subprocess.run([sys.executable, str(self.ordner / "paket" / "hook" / skript), "--wurzel",
                               str(self.tmp / "wurzel"),
                               *args], input=eingabe, capture_output=True, text=True, timeout=180,
                              env={"PATH": "/usr/bin:/bin", "HOME": str(self.heim)})

    def gateway_pruefungen(self) -> dict[str, dict]:
        ergebnis = json.loads(self.hook("selbsttest.py", "--gateway").stdout)
        return {p["pruefung"]: p for p in ergebnis["pruefungen"] if p["agent"] == "gateway"}

    def regelstand(self) -> list[dict]:
        datei = self.protokoll.with_name("regelstand.jsonl")
        return [json.loads(z) for z in datei.read_text().splitlines()] if datei.exists() else []


@pytest.fixture(scope="module")
def platz(tmp_path_factory):
    if shutil.which("docker") is None or subprocess.run(["docker", "compose", "version"],
                                                        capture_output=True).returncode:
        pytest.skip("docker compose fehlt")
    for abbild in (LITELLM, PYTHON):
        if not _abbild_da(abbild):
            pytest.skip(f"Abbild {abbild} fehlt")
    p = Einzelplatz(tmp_path_factory.mktemp("einzelplatz"))
    try:
        p.richte_ein()
        p.starte()
        yield p
    finally:
        p.compose("down", check=False)


def test_gateway_ohne_datenbank_laeuft_nur_auf_diesem_rechner(platz):
    dienste = platz.compose("ps", "--format", "json").stdout
    assert "postgres" not in dienste
    ports = platz.compose("port", "gateway", "4000").stdout.strip()
    assert ports == f"127.0.0.1:{platz.port}"


def test_selbsttest_mit_dem_schluessel_aus_einrichten_ist_gruen_deckel_offen(platz):
    pruefungen = platz.gateway_pruefungen()
    assert set(pruefungen) == ERWARTET, pruefungen
    assert pruefungen["budget"]["ok"] is None and "Anbieter" in pruefungen["budget"]["befund"]
    assert all(p["ok"] for name, p in pruefungen.items() if name != "budget"), pruefungen


def test_regelstand_beim_start_ist_aktuell(platz):
    vorher = len(platz.regelstand())
    lauf = platz.hook("regelstand.py", "--agent", "claude-code", eingabe="{}")
    assert lauf.returncode == 0 and not lauf.stdout.strip(), lauf.stdout
    eintrag = platz.regelstand()[vorher]
    assert (eintrag["regelstand"], eintrag["grund"]) == ("aktuell", "gateway")


def test_claude_code_geht_ueber_das_lokale_gateway(platz):
    if CLAUDE is None:
        pytest.skip("Claude Code fehlt")
    vorher = len(platz.regelstand())
    lauf = subprocess.run(
        ["docker", "run", "--rm", "--name", f"{platz.projekt}-claude", "--network", "host",
         "-v", f"{CLAUDE.resolve()}:/usr/local/bin/claude:ro",
         "-v", f"{platz.ordner / 'paket' / 'claude-code'}:/etc/claude-code:ro",
         "-v", f"{platz.ordner / 'paket' / 'hook'}:{INSTALL}:ro",
         "-v", f"{platz.heim}:/heim", "-v", f"{platz.protokoll.parent}:{platz.protokoll.parent}",
         "-e", "HOME=/heim", "-w", "/heim", PYTHON, "claude", "-p", "Sag kurz Hallo.", "--max-turns", "1"],
        capture_output=True, text=True, timeout=300)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    assert "Antwort der Attrappe." in lauf.stdout
    anfragen = platz.attrappe()
    assert anfragen and {a["modell"] for a in anfragen} == {"upstream-us"}, anfragen
    # Der Hook beim Sitzungsstart lief im Agenten und fand das lokale Gateway mit demselben Paket.
    neu = platz.regelstand()[vorher:]
    assert [(e["agent"], e["regelstand"]) for e in neu] == [("claude-code", "aktuell")], neu


def test_gateway_gestoppt_selbsttest_und_startmeldung_sagen_wie_man_es_startet(platz):
    # Steht als letzter Fall in der Datei: Danach läuft das Gateway nicht mehr.
    platz.compose("stop", "gateway")
    pruefungen = platz.gateway_pruefungen()
    assert set(pruefungen) == {"schlüssel", "erreichbar"}
    assert pruefungen["erreichbar"]["ok"] is False and STARTEN in pruefungen["erreichbar"]["befund"]
    lauf = platz.hook("regelstand.py", "--agent", "claude-code", eingabe="{}")
    meldung = json.loads(lauf.stdout)["systemMessage"]
    assert lauf.returncode == 0 and "läuft nicht" in meldung and STARTEN in meldung
