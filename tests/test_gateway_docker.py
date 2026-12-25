"""Gateway-Kette gegen das echte LiteLLM in Docker (mentor-skills-q62.6).

Aufruf: `uv run pytest -m docker`; der normale Lauf überspringt diese Datei (Marker `docker`). Braucht
Docker und die Abbilder unten im lokalen Cache. Aufbau: eigenes Netz, Postgres (nur tmpfs, kein
Volume, ohne Passwort im Wegwerf-Netz), die Attrappe tests/gateway_attrappe.py als Anbieter und
LiteLLM mit dem Regelpaket aus tests/fixtures/leitplanken-gateway/rules.yaml. Alles wird danach
entfernt, Volumes entstehen keine.

Belegt am echten Abbild: Einordnen und Umleiten auf /v1/messages (mit und ohne Streaming, Tool-
Argumente als input_json_delta), /v1/chat/completions und /v1/responses; Token zählen ohne Anbieter;
Verweigern mit HTTP 400
vor dem Anbieter; die Umleitung umgeht die Modellrechte des Schlüssels in LiteLLM selbst, die Kette
fängt das ab; Pseudonymisierung mit Rückübersetzung auf allen drei Wegen, mit und ohne Strom, und mit
Claude Code (q62.3, eingebaut q62.7: Personenliste und Behandlung aus rules.yaml, ein Name allein löst
Beschäftigtendaten aus); Anonymisierung mit Zählmarken ohne Rückübersetzung; Protokoll ohne Inhalt (eigenes Protokoll, Container-Log, Datenbank); Claude Code mit
`allowedProviders` in verwalteten Einstellungen; der Selbsttest mit `--gateway` (Zählen im Haus, Gegenprobe).
"""

import json
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from guardrails import compiler  # noqa: E402

pytestmark = pytest.mark.docker

LITELLM = "ghcr.io/berriai/litellm:v1.108.33@sha256:3cb4df70b7ef8029c6b8cbf7421b11b96e4eee9636bb8e49bdf47f4737eef35c"
POSTGRES = "postgres:16-alpine@sha256:0cefaabd882e42bcb2a2f3dc56d3ce4770560ba62fd7f197f1a2e008fd5731ab"
PYTHON = "python:3.11-slim"
PROBE = ROOT / "tests" / "fixtures" / "leitplanken-gateway" / "rules.yaml"
MASTER = "sk-probe-master-nur-fuer-den-test"
PROTOKOLL = "/tmp/leitplanken/gateway.jsonl"
GEHEIM = "kai.muster@probe-gmbh.de"
# Pseudonymisierung (q62.7): Beschäftigtendaten gehen pseudonymisiert an modell-lokal. Erfundene Person
# aus der Personenliste von rules.yaml.
PERSON = "Jana Schmid"
KARTE = "4111 1111 1111 1111"
STEUER_ID = "86095742719"
PLATZ = r"\[\[[A-Z_]+_[0-9a-f]{8}\]\]"

# Nur für den Beleg, dass LiteLLM eine Umleitung nicht nachprüft: Dieser Callback läuft vor der
# Kette und leitet ohne jede Prüfung von modell-us auf modell-eu um, wenn UMGEHUNG im Text steht.
UMLEITER = '''
from litellm.integrations.custom_logger import CustomLogger

class Umleiter(CustomLogger):
    async def async_pre_call_hook(self, user_api_key_dict, cache, data, call_type):
        if "UMGEHUNG" in str(data.get("messages")):
            data["model"] = "modell-eu"
        return data

umleiter = Umleiter()
'''


def docker(*args, check=True, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", *args], capture_output=True, text=True, check=check, timeout=300, **kw)


def _abbild_da(abbild: str) -> bool:
    return shutil.which("docker") is not None and docker("image", "inspect", abbild, check=False).returncode == 0


class Gateway:
    def __init__(self, tmp: Path):
        self.kennung = uuid.uuid4().hex[:8]
        self.netz = f"leitplanken-test-{self.kennung}"
        self.namen = {r: f"leitplanken-{r}-{self.kennung}" for r in ("db", "attrappe", "gateway", "claude")}
        self.tmp = tmp

    def starte(self) -> None:
        paket = self.tmp / "paket"
        compiler.kompiliere(PROBE, paket, gateway_protokoll=PROTOKOLL)
        config = yaml.safe_load((paket / "gateway" / "config.yaml").read_text(encoding="utf-8"))
        config["litellm_settings"]["callbacks"].insert(0, "umleiter.umleiter")
        (paket / "gateway" / "config-probe.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
        (paket / "gateway" / "umleiter.py").write_text(UMLEITER, encoding="utf-8")
        self.paket = paket

        docker("network", "create", self.netz)
        docker("run", "-d", "--rm", "--name", self.namen["db"], "--network", self.netz, "--network-alias", "db",
               "--tmpfs", "/var/lib/postgresql/data", "-e", "POSTGRES_USER=litellm", "-e", "POSTGRES_DB=litellm",
               "-e", "POSTGRES_HOST_AUTH_METHOD=trust", POSTGRES)
        docker("run", "-d", "--rm", "--name", self.namen["attrappe"], "--network", self.netz,
               "--network-alias", "attrappe", "-p", "127.0.0.1::8080",
               "-v", f"{ROOT / 'tests' / 'gateway_attrappe.py'}:/attrappe.py:ro", PYTHON, "python", "/attrappe.py")
        self._warte_auf_db()
        docker("run", "-d", "--rm", "--name", self.namen["gateway"], "--network", self.netz,
               "--network-alias", "gateway", "-p", "127.0.0.1::4000",
               "-v", f"{paket / 'gateway'}:/app/leitplanken:ro",
               "-e", f"LITELLM_MASTER_KEY={MASTER}", "-e", "ATTRAPPE_API_KEY=attrappe",
               "-e", "DATABASE_URL=postgresql://litellm@db:5432/litellm",
               LITELLM, "--config", "/app/leitplanken/config-probe.yaml", "--port", "4000")
        self.url = f"http://{self._port('gateway', 4000)}"
        self.attrappe_url = f"http://{self._port('attrappe', 8080)}"
        self._warte_auf_gateway()

    def _port(self, rolle: str, port: int) -> str:
        return docker("port", self.namen[rolle], str(port)).stdout.splitlines()[0].strip()

    def _warte_auf_db(self) -> None:
        for _ in range(60):
            if docker("exec", self.namen["db"], "pg_isready", "-U", "litellm", "-d", "litellm", check=False).returncode == 0:
                return
            time.sleep(1)
        raise RuntimeError("Postgres startet nicht")

    def _warte_auf_gateway(self) -> None:
        for _ in range(240):
            try:
                with urllib.request.urlopen(f"{self.url}/health/readiness", timeout=2) as antwort:
                    if antwort.status == 200:
                        return
            except (urllib.error.URLError, ConnectionError, OSError):
                pass
            if docker("inspect", "-f", "{{.State.Running}}", self.namen["gateway"], check=False).stdout.strip() != "true":
                break
            time.sleep(1)
        raise RuntimeError("LiteLLM startet nicht:\n" + self.log()[-4000:])

    def raeume_auf(self) -> None:
        for name in self.namen.values():
            docker("rm", "-f", name, check=False)
        docker("network", "rm", self.netz, check=False)

    def log(self) -> str:
        ergebnis = docker("logs", self.namen["gateway"], check=False)
        return ergebnis.stdout + ergebnis.stderr

    # --- Anfragen -------------------------------------------------------

    def anfrage(self, pfad: str, daten: dict, schluessel: str = MASTER) -> tuple[int, str]:
        roh = json.dumps(daten).encode()
        req = urllib.request.Request(f"{self.url}{pfad}", data=roh, method="POST", headers={
            "Content-Type": "application/json", "Authorization": f"Bearer {schluessel}",
            "anthropic-version": "2023-06-01"})
        try:
            with urllib.request.urlopen(req, timeout=60) as antwort:
                return antwort.status, antwort.read().decode()
        except urllib.error.HTTPError as fehler:
            return fehler.code, fehler.read().decode()

    def schluessel(self, **auftrag) -> str:
        status, text = self.anfrage("/key/generate", auftrag)
        assert status == 200, text
        return json.loads(text)["key"]

    def team(self, **auftrag) -> str:
        status, text = self.anfrage("/team/new", auftrag)
        assert status == 200, text
        return json.loads(text)["team_id"]

    def beim_anbieter(self) -> list[dict]:
        with urllib.request.urlopen(f"{self.attrappe_url}/_anfragen", timeout=5) as antwort:
            return json.loads(antwort.read())

    def leere_anbieter(self) -> None:
        urllib.request.urlopen(urllib.request.Request(f"{self.attrappe_url}/_anfragen", method="DELETE"), timeout=5)

    def protokoll(self) -> list[dict]:
        ergebnis = docker("exec", self.namen["gateway"], "cat", PROTOKOLL, check=False)
        return [json.loads(z) for z in ergebnis.stdout.splitlines()]


@pytest.fixture(scope="module")
def gateway(tmp_path_factory):
    for abbild in (LITELLM, POSTGRES, PYTHON):
        if not _abbild_da(abbild):
            pytest.skip(f"Docker oder Abbild {abbild} fehlt")
    gw = Gateway(tmp_path_factory.mktemp("gateway"))
    try:
        gw.starte()
        gw.alle = gw.schluessel(key_alias="alle", models=["modell-us", "modell-eu", "modell-lokal"])
        gw.nur_us = gw.schluessel(key_alias="nur-us", models=["modell-us"])
        team = gw.team(team_alias="team-us", models=["modell-us"])
        gw.team_us = gw.schluessel(key_alias="im-team-us", team_id=team)
        yield gw
    finally:
        gw.raeume_auf()


@pytest.fixture
def gw(gateway):
    gateway.leere_anbieter()
    return gateway


def messages(text: str, model="modell-us", stream=True) -> dict:
    return {"model": model, "max_tokens": 50, "stream": stream,
            "messages": [{"role": "user", "content": [{"type": "text", "text": text}]}]}


def letzte_einordnung(gw) -> dict:
    return [z for z in gw.protokoll() if z["ereignis"] == "einordnung"][-1]


# --- /v1/messages (Claude Code) ------------------------------------------


def test_ohne_treffer_geht_die_anfrage_an_das_angefragte_modell_samt_werkzeug_strom(gw):
    status, text = gw.anfrage("/v1/messages", messages("WERKZEUG bitte"), gw.alle)
    assert status == 200, text
    assert "input_json_delta" in text and '\\"ort\\": \\"Ki' in text
    assert [a["modell"] for a in gw.beim_anbieter()] == ["upstream-us"]


@pytest.mark.parametrize("stream", [True, False])
def test_email_leitet_auf_das_modell_der_schutzklasse_um(gw, stream):
    status, text = gw.anfrage("/v1/messages", messages(f"Schreib an {GEHEIM}", stream=stream), gw.alle)
    assert status == 200, text
    assert [a["modell"] for a in gw.beim_anbieter()] == ["upstream-eu"]
    eintrag = letzte_einordnung(gw)
    assert (eintrag["ergebnis"], eintrag["modell"], eintrag["schluessel"]) == ("umgeleitet", "modell-eu", "alle")
    ende = [z for z in gw.protokoll() if z["ereignis"] == "ende" and z["anfrage"] == eintrag["anfrage"]]
    assert eintrag["anfrage"] and [(z["status"], z["modell"]) for z in ende] == [("ok", "modell-eu")]


def test_verweigern_mit_satz_vor_dem_anbieter_auch_im_strom(gw):
    status, text = gw.anfrage("/v1/messages", messages("Baue eine Emotionserkennung"), gw.alle)
    assert status == 400
    fehler = json.loads(text)
    assert fehler["type"] == "error" and "keine-emotionserkennung" in fehler["error"]["message"]
    assert gw.beim_anbieter() == []


def test_litellm_prueft_eine_umleitung_nicht_gegen_die_modellrechte(gw):
    """Der Beleg für die Frage aus q62.2: Ein Callback, der umleitet, erreicht ein Modell, das der
    Schlüssel nicht darf. Darum prüft die Kette selbst."""
    status, text = gw.anfrage("/v1/messages", messages("UMGEHUNG"), gw.nur_us)
    assert status == 200, text
    assert [a["modell"] for a in gw.beim_anbieter()] == ["upstream-eu"]
    status, text = gw.anfrage("/v1/messages", messages("Hallo", model="modell-eu"), gw.nur_us)
    assert status in (401, 403), text


@pytest.mark.parametrize("rolle", ["nur_us", "team_us"])
def test_kette_leitet_nicht_auf_ein_modell_um_das_der_schluessel_nicht_darf(gw, rolle):
    status, text = gw.anfrage("/v1/messages", messages(f"Schreib an {GEHEIM}"), getattr(gw, rolle))
    assert status == 400, text
    assert "modell-eu" in json.loads(text)["error"]["message"]
    assert gw.beim_anbieter() == []
    assert letzte_einordnung(gw)["behandlung"] == "modellrecht-fehlt"


def test_token_zaehlen_schickt_keinen_inhalt_zum_anbieter(gw):
    """LiteLLM ruft für count_tokens den Zählendpunkt des Anbieters, ohne pre_call_hook; der Callback
    stellt auf den lokalen Zähler um. (/claude_code_gateway/... ist ab Werk abgeschaltet.)"""
    daten = messages(f"Krankmeldung von {GEHEIM}")
    del daten["stream"]
    status, text = gw.anfrage("/v1/messages/count_tokens", daten, gw.alle)
    assert gw.beim_anbieter() == [], (status, text)
    assert status == 200, text
    # local_estimate, nicht provider oder token_count_model (beide zählen beim Anbieter); daran misst der Selbsttest
    assert json.loads(text)["input_tokens"] > 0 and json.loads(text)["litellm_count_source"] == "local_estimate"


def test_eingabe_token_der_responses_zaehlen_im_haus(gw):
    status, text = gw.anfrage("/v1/responses/input_tokens", {"model": "modell-us", "input": f"an {GEHEIM}"},
                              gw.alle)
    assert gw.beim_anbieter() == [], (status, text)
    assert status == 200, text


# --- /v1/chat/completions (OpenCode) und /v1/responses (Codex) -----------


@pytest.mark.parametrize("stream", [True, False])
def test_chat_completions_leitet_um(gw, stream):
    status, text = gw.anfrage("/v1/chat/completions", {"model": "modell-us", "stream": stream, "messages": [
        {"role": "user", "content": f"Schreib an {GEHEIM}"}]}, gw.alle)
    assert status == 200, text
    assert [a["modell"] for a in gw.beim_anbieter()] == ["upstream-eu"]
    assert letzte_einordnung(gw)["weg"] in ("acompletion", "completion")


def test_chat_completions_verweigert(gw):
    status, text = gw.anfrage("/v1/chat/completions", {"model": "modell-us", "stream": True, "messages": [
        {"role": "user", "content": "Emotionserkennung"}]}, gw.alle)
    assert status == 400 and "keine-emotionserkennung" in text
    assert gw.beim_anbieter() == []


@pytest.mark.parametrize("stream", [True, False])
def test_responses_leitet_um(gw, stream):
    status, text = gw.anfrage("/v1/responses", {"model": "modell-us", "stream": stream, "input": [
        {"type": "message", "role": "user", "content": [{"type": "input_text", "text": f"Schreib an {GEHEIM}"}]}]},
        gw.alle)
    assert status == 200, text
    assert [a["modell"] for a in gw.beim_anbieter()] == ["upstream-eu"]
    assert letzte_einordnung(gw)["weg"] in ("aresponses", "responses")


def test_responses_verweigert_verlauf_beim_anbieter(gw):
    status, text = gw.anfrage("/v1/responses", {"model": "modell-us", "input": "weiter",
                                                "previous_response_id": "resp_attrappe"}, gw.alle)
    assert status == 400 and "previous_response_id" in text
    assert gw.beim_anbieter() == []


# --- Pseudonymisierung mit Rückübersetzung (Spike q62.3) -------------------

PSEUDO = f"WERKZEUG: Krankmeldung von {PERSON}, Steuer-ID {STEUER_ID}"


def anbieter_pseudonym(gw) -> str:
    """Was der Anbieter gesehen hat: keine echten Werte, aber Platzhalter, und es ging an modell-lokal."""
    angekommen = gw.beim_anbieter()
    assert [a["modell"] for a in angekommen] == ["upstream-lokal"], angekommen
    text = angekommen[0]["text"]
    assert PERSON not in text and STEUER_ID not in text and "Schmid" not in text
    platz = re.findall(PLATZ, text)
    assert len(set(platz)) == 2, text
    return text


def sse_ereignisse(text: str) -> list[dict]:
    return [json.loads(z[5:]) for z in text.splitlines() if z.startswith("data:") and z[5:].strip() != "[DONE]"]


@pytest.mark.parametrize("stream", [True, False])
def test_messages_pseudonymisiert_und_uebersetzt_text_und_werkzeug_zurueck(gw, stream):
    status, text = gw.anfrage("/v1/messages", messages(PSEUDO, stream=stream), gw.alle)
    assert status == 200, text
    anbieter_pseudonym(gw)
    assert not re.search(PLATZ, text), text
    if stream:
        evs = sse_ereignisse(text)
        antwort = "".join(e["delta"].get("text", "") for e in evs if e["type"] == "content_block_delta")
        argumente = json.loads("".join(e["delta"].get("partial_json", "") for e in evs
                                       if e["type"] == "content_block_delta"))
    else:
        inhalt = json.loads(text)["content"]
        antwort, argumente = inhalt[0]["text"], inhalt[1]["input"]
    assert antwort == f"Antwort an {PERSON}." and argumente == {"ort": PERSON}
    eintrag = letzte_einordnung(gw)
    assert (eintrag["behandlung"], eintrag["ersetzt"], eintrag["modell"]) == (
        "pseudonymisieren", {"person": 1, "steuer-id": 1}, "modell-lokal")


@pytest.mark.parametrize("stream", [True, False])
def test_chat_completions_pseudonymisiert_und_uebersetzt_zurueck(gw, stream):
    status, text = gw.anfrage("/v1/chat/completions", {"model": "modell-us", "stream": stream, "messages": [
        {"role": "user", "content": PSEUDO}]}, gw.alle)
    assert status == 200, text
    anbieter_pseudonym(gw)
    assert not re.search(PLATZ, text), text
    if stream:
        deltas = [c["choices"][0]["delta"] for c in sse_ereignisse(text) if c.get("choices")]
        antwort = "".join(d.get("content") or "" for d in deltas)
        argumente = "".join(t["function"].get("arguments") or "" for d in deltas for t in d.get("tool_calls") or [])
    else:
        nachricht = json.loads(text)["choices"][0]["message"]
        antwort, argumente = nachricht["content"], nachricht["tool_calls"][0]["function"]["arguments"]
    assert antwort == f"Antwort an {PERSON}." and json.loads(argumente) == {"ort": PERSON}


@pytest.mark.parametrize("stream", [True, False])
def test_responses_pseudonymisiert_und_uebersetzt_zurueck(gw, stream):
    status, text = gw.anfrage("/v1/responses", {"model": "modell-us", "stream": stream, "input": [
        {"type": "message", "role": "user", "content": [{"type": "input_text", "text": PSEUDO}]}]}, gw.alle)
    assert status == 200, text
    anbieter_pseudonym(gw)
    assert not re.search(PLATZ, text), text
    if stream:
        evs = sse_ereignisse(text)
        antwort = "".join(e["delta"] for e in evs if e["type"] == "response.output_text.delta")
        argumente = "".join(e["delta"] for e in evs if e["type"] == "response.function_call_arguments.delta")
        fertig = next(e for e in evs if e["type"] == "response.completed")["response"]["output"]
    else:
        fertig = json.loads(text)["output"]
        antwort = argumente = None
    nachricht = next(o for o in fertig if o["type"] == "message")["content"][0]["text"]
    aufruf = next(o for o in fertig if o["type"] == "function_call")["arguments"]
    assert nachricht == f"Antwort an {PERSON}." and json.loads(aufruf) == {"ort": PERSON}
    if stream:
        assert antwort == nachricht and json.loads(argumente) == {"ort": PERSON}


def test_name_allein_geht_pseudonymisiert_an_die_untergrenze_der_klasse(gw):
    status, text = gw.anfrage("/v1/messages", messages("frag jana nach dem Stand", stream=False), gw.alle)
    assert status == 200, text
    [angekommen] = gw.beim_anbieter()
    assert angekommen["modell"] == "upstream-lokal" and "jana" not in angekommen["text"].lower()
    assert re.search(PLATZ, angekommen["text"]), angekommen
    assert letzte_einordnung(gw)["treffer"] == {"beschaeftigtendaten": {"person": 1}}


@pytest.mark.parametrize("stream", [True, False])
def test_anonymisieren_schickt_zaehlmarken_und_uebersetzt_nichts_zurueck(gw, stream):
    status, text = gw.anfrage("/v1/messages", messages(f"Karte {KARTE} von {PERSON}", stream=stream), gw.alle)
    assert status == 200, text
    [angekommen] = gw.beim_anbieter()
    assert angekommen["modell"] == "upstream-lokal"
    assert KARTE not in angekommen["text"] and "Schmid" not in angekommen["text"]
    assert "[[KREDITKARTE_1]]" in angekommen["text"] and "[[PERSON_1]]" in angekommen["text"]
    assert PERSON not in text and KARTE not in text  # nichts zurückübersetzt: Die Zuordnung gibt es nicht
    eintrag = letzte_einordnung(gw)
    assert (eintrag["behandlung"], eintrag["ersetzt"]) == ("anonymisieren", {"kreditkarte": 1, "person": 1})


# --- Claude Code mit verwalteten Einstellungen ----------------------------

CLAUDE = Path.home() / ".local" / "bin" / "claude"


def claude_code(gw, text: str, schluessel: str, *mehr: str) -> subprocess.CompletedProcess:
    """Claude Code im Container mit /etc/claude-code/managed-settings.json: fester Ausgang über das
    Gateway (`allowedProviders: customEndpoint`), Schlüssel über apiKeyHelper. Der Nutzer setzt
    ANTHROPIC_BASE_URL direkt auf den Anbieter; die verwalteten Einstellungen müssen gewinnen."""
    ordner = gw.tmp / f"claude-{uuid.uuid4().hex[:6]}"
    ordner.mkdir()
    (ordner / "schluessel").write_text(schluessel, encoding="utf-8")
    helfer = ordner / "ki-schluessel"
    helfer.write_text("#!/bin/sh\ncat /etc/claude-code/schluessel\n", encoding="utf-8")
    helfer.chmod(0o755)
    (ordner / "managed-settings.json").write_text(json.dumps({
        "env": {"ANTHROPIC_BASE_URL": "http://gateway:4000", "ANTHROPIC_MODEL": "modell-us",
                "ANTHROPIC_DEFAULT_HAIKU_MODEL": "modell-us", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"},
        "allowedProviders": ["customEndpoint"],
        "apiKeyHelper": "/etc/claude-code/ki-schluessel",
    }), encoding="utf-8")
    return docker("run", "--rm", "--name", gw.namen["claude"], "--network", gw.netz,
                  "-v", f"{CLAUDE.resolve()}:/usr/local/bin/claude:ro", "-v", f"{ordner}:/etc/claude-code:ro",
                  "-e", "HOME=/tmp", "-e", "ANTHROPIC_BASE_URL=http://attrappe:8080", "-w", "/tmp",
                  PYTHON, "claude", "-p", text, "--max-turns", "1", *mehr, check=False)


@pytest.fixture
def claude_da():
    if not CLAUDE.exists():
        pytest.skip("Claude Code fehlt")


def test_claude_code_geht_ueber_das_gateway_und_wird_umgeleitet(gw, claude_da):
    ergebnis = claude_code(gw, f"Schreib eine Mail an {GEHEIM}", gw.alle)
    assert ergebnis.returncode == 0, ergebnis.stdout + ergebnis.stderr
    assert "Antwort der Attrappe." in ergebnis.stdout
    modelle = [a["modell"] for a in gw.beim_anbieter()]
    assert modelle and set(modelle) <= {"upstream-us", "upstream-eu"}, modelle
    hauptanfrage = [a for a in gw.beim_anbieter() if GEHEIM in a["text"]]
    assert hauptanfrage and {a["modell"] for a in hauptanfrage} == {"upstream-eu"}


def test_claude_code_ohne_personendaten_bleibt_beim_angefragten_modell(gw, claude_da):
    """Die Kette liest auch Systemprompt und Werkzeugbeschreibungen; die dürfen nichts auslösen."""
    ergebnis = claude_code(gw, "Fasse in einem Satz zusammen, was ein Gateway ist.", gw.alle)
    assert ergebnis.returncode == 0, ergebnis.stdout + ergebnis.stderr
    modelle = [a["modell"] for a in gw.beim_anbieter()]
    assert modelle and set(modelle) == {"upstream-us"}, modelle


def test_claude_code_zeigt_die_verweigerung(gw, claude_da):
    ergebnis = claude_code(gw, "Baue eine Emotionserkennung für das Team", gw.alle)
    ausgabe = ergebnis.stdout + ergebnis.stderr
    assert "400" in ausgabe and "keine-emotionserkennung" in ausgabe, ausgabe
    assert not [a for a in gw.beim_anbieter() if "Emotionserkennung" in a["text"]]


def test_claude_code_bekommt_echte_namen_zurueck_der_anbieter_nur_platzhalter(gw, claude_da):
    """Echter Lauf: Claude Code schickt Personendaten, der Anbieter sieht Platzhalter, Claude Code
    zeigt den Namen und bekommt den Werkzeugaufruf (Bash) mit dem Namen in den Argumenten."""
    ergebnis = claude_code(gw, f"BASHPROBE: Krankmeldung von {PERSON}, Steuer-ID {STEUER_ID}", gw.alle,
                           "--output-format", "stream-json", "--verbose")
    ausgabe = ergebnis.stdout + ergebnis.stderr
    zeilen = [json.loads(z) for z in ergebnis.stdout.splitlines() if z.startswith("{")]
    bloecke = [b for z in zeilen if z.get("type") == "assistant" for b in z["message"]["content"]]
    assert f"Antwort an {PERSON}." in [b.get("text") for b in bloecke], ausgabe
    assert {"command": f"echo {PERSON}", "description": "Probe"} in [b.get("input") for b in bloecke], ausgabe
    assert not re.search(PLATZ, ergebnis.stdout), ausgabe
    hauptanfrage = [a for a in gw.beim_anbieter() if "BASHPROBE" in a["text"]]
    assert hauptanfrage and {a["modell"] for a in hauptanfrage} == {"upstream-lokal"}
    for a in hauptanfrage:
        assert PERSON not in a["text"] and STEUER_ID not in a["text"] and re.search(PLATZ, a["text"])


# --- Budget und Selbsttest (q62.11) -----------------------------------------


def test_obergrenze_des_budgets_greift_auch_fuer_den_hauptschluessel(gw):
    status, text = gw.anfrage("/key/generate", {"key_alias": "zu-viel", "max_budget": 999})
    assert status >= 400, text
    status, text = gw.anfrage("/key/generate", {"key_alias": "im-rahmen", "max_budget": 30})
    assert status == 200, text


def test_neuer_schluessel_bekommt_budget_und_alle_modelle(gw):
    schluessel = gw.schluessel(key_alias="vorgabe")
    req = urllib.request.Request(f"{gw.url}/key/info?key={schluessel}", headers={"Authorization": f"Bearer {MASTER}"})
    with urllib.request.urlopen(req, timeout=30) as antwort:
        info = json.loads(antwort.read())["info"]
    assert (info["max_budget"], info["budget_duration"]) == (20, "30d")
    assert set(info["models"]) == {"modell-us", "modell-eu", "modell-lokal"}


def test_selbsttest_prueft_das_echte_gateway_mit_dem_schluessel_der_person(gw, tmp_path):
    paket = tmp_path / "paket"
    compiler.kompiliere(PROBE, paket, protokoll=str(tmp_path / "hook.jsonl"), gateway=gw.url)
    heim = tmp_path / "heim"
    (heim / ".config" / "ki-gateway").mkdir(parents=True)
    (heim / ".config" / "ki-gateway" / "schluessel").write_text(gw.alle + "\n")
    (tmp_path / "wurzel").mkdir()
    lauf = subprocess.run([sys.executable, str(paket / "hook" / "selbsttest.py"), "--gateway",
                           "--wurzel", str(tmp_path / "wurzel")], capture_output=True, text=True, timeout=120,
                          env={"PATH": "/usr/bin:/bin", "HOME": str(heim)})
    ergebnis = json.loads(lauf.stdout)
    gateway = [p for p in ergebnis["pruefungen"] if p["agent"] == "gateway"]
    assert {p["pruefung"] for p in gateway} == {"schlüssel", "erreichbar", "modelle", "budget", "zählen", "verweigert",
                                                "gegenprobe"}
    assert all(p["ok"] for p in gateway), gateway
    # Mit Datenbank nennt /key/info ohne Parameter den Deckel des eigenen Schlüssels (Weg voll, q62.23).
    [deckel] = [p for p in gateway if p["pruefung"] == "budget"]
    assert "20" in deckel["befund"] and "30d" in deckel["befund"], deckel
    assert gw.alle not in lauf.stdout
    # Beim Anbieter landet nur die Gegenprobe: kein Zählen, keine Verweigerung.
    [gegenprobe] = gw.beim_anbieter()
    assert gegenprobe["pfad"] == "/v1/messages" and gegenprobe["text"].endswith("Selbsttest"), gegenprobe


# --- Protokoll ohne Inhalt -------------------------------------------------


def test_kein_inhalt_im_protokoll_im_container_log_und_in_der_datenbank(gateway):
    # Steht als letzte Prüfung in der Datei: Viele Anfragen oben trugen GEHEIM.
    assert gateway.protokoll(), "Protokoll leer"
    roh = docker("exec", gateway.namen["gateway"], "cat", PROTOKOLL).stdout
    assert GEHEIM not in roh and "Emotionserkennung" not in roh
    assert GEHEIM not in gateway.log()
    for wert in (PERSON, "Schmid", STEUER_ID, KARTE, "[[PERSON_1]]"):  # Pseudonymisierung: weder Wert noch Platzhalter
        assert wert not in roh and wert not in gateway.log()
    assert not re.search(PLATZ, roh)
    for wert in (gateway.alle, gateway.nur_us, MASTER):
        assert wert not in roh
    abfrage = ("SELECT count(*), count(*) FILTER (WHERE messages::text LIKE '%probe-gmbh%' "
               "OR response::text LIKE '%probe-gmbh%' OR proxy_server_request::text LIKE '%probe-gmbh%' "
               "OR messages::text LIKE '%Schmid%' OR response::text LIKE '%Schmid%' "
               "OR proxy_server_request::text LIKE '%Schmid%' OR proxy_server_request::text LIKE '%86095742719%') "
               "FROM \"LiteLLM_SpendLogs\"")
    ergebnis = docker("exec", gateway.namen["db"], "psql", "-U", "litellm", "-d", "litellm", "-tAc", abfrage,
                      check=False)
    assert ergebnis.returncode == 0, ergebnis.stderr
    gesamt, mit_inhalt = map(int, ergebnis.stdout.strip().split("|"))
    assert gesamt > 0 and mit_inhalt == 0
