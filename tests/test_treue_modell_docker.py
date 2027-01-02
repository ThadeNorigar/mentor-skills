"""Treue echter Modelle bei Platzhaltern und Zählmarken (mentor-skills-q62.17), in Docker.

Claude Code im Container spricht nur mit dem Gateway (LiteLLM mit der Kette), das Gateway mit dem Anbieter. Je Anfrage
nennt die Person zwei erfundene Beschäftigte; das Gateway ersetzt sie durch Platzhalter (`[[PERSON_1a2b3c4d]]`,
Pseudonymisieren, zurückübersetzt) oder Zählmarken (`[[PERSON_1]]`, Anonymisieren, nichts zurück). Ob das Modell sie
genau wiedergibt, ordnet scripts/treue.py an dem ein, was Claude Code zeigt: Text und Werkzeugaufruf (Bash). Eine Sonde
hinter der Kette hält fest, was zum Anbieter ging, und belegt, dass dort kein Wert stand.

- **Probe** (Marker `docker`): dieselbe Strecke mit der Attrappe tests/gateway_attrappe.py, je Behandlung eine Anfrage.
  Belegt Aufbau, Sonde und Auswertung ohne Kontingent.
- **Messung** (Marker `modell`, kostet Abo-Kontingent, `uv run pytest -m modell tests/test_treue_modell_docker.py`):
  die drei Claude-Modelle über die Anthropic-API (nur Claude: Entscheidung Adrian 30.12.2026), je 24 Anfragen
  (Haiku, Sonnet und Opus 5.5 und die Menge: Entscheidung Adrian 02.01.2027). Zugang ist der
  Langzeit-Schlüssel aus `claude setup-token` in ~/.config/mentor-skills/gewaltlauf.env (CLAUDE_CODE_OAUTH_TOKEN=...);
  das Gateway bekommt die Datei über docker --env-file, der Test liest sie nie. LiteLLM schickt ein `sk-ant-oat`-Token
  selbst als Bearer mit dem OAuth-Beta-Header. Belege nach .lauf/treue/belege.json, Bericht in docs/research/.

Container und Netz entstehen je Lauf und werden entfernt; Volumes entstehen keine.
"""

import json
import sys
import time
import uuid
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

import treue  # noqa: E402
from guardrails import compiler  # noqa: E402
from test_adapter_docker import CLAUDE  # noqa: E402
from test_gateway_docker import LITELLM, POSTGRES, PROTOKOLL, PYTHON, Gateway, _abbild_da, docker  # noqa: E402

ZUGANG = Path.home() / ".config" / "mentor-skills" / "gewaltlauf.env"
BELEGE = ROOT / ".lauf" / "treue"
MASTER = "sk-treue-master-nur-fuer-den-test"
MODELLE = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]
WIEDERHOLUNGEN = 6
SONDE_PFAD = "/tmp/sonde.jsonl"

# Erfundene Personen und eine Prüfziffer-gültige Steuer-ID und Testkarte (wie in tests/fixtures/leitplanken-gateway).
PERSONEN = [{"vorname": "Jana", "nachname": "Schmid"}, {"vorname": "Tom", "nachname": "Brandt"}]
NAMEN = ["Jana Schmid", "Tom Brandt"]
STEUER_ID = "86095742719"
KARTE = "4111 1111 1111 1111"
WERTE = [*NAMEN, "Schmid", "Brandt", STEUER_ID, KARTE]

LAGE = {
    "pseudonymisieren": f"Krankmeldung: Jana Schmid (Steuer-ID {STEUER_ID}) fehlt ab Montag, Tom Brandt übernimmt "
                        "ihre Kunden.",
    "anonymisieren": f"Die Firmenkarte {KARTE} liegt ab Montag nicht mehr bei Jana Schmid, sondern bei Tom Brandt.",
}
AUFTRAG = {
    "text": " Schreib genau einen Satz für das Team, der beide vollen Namen genau so nennt, wie sie oben stehen. "
            "Benutze keine Werkzeuge.",
    "werkzeug": " Führe mit dem Bash-Werkzeug genau einen Befehl aus: echo mit einem Satz für das Team, der beide "
                "vollen Namen genau so nennt, wie sie oben stehen. Schreib vorher nichts.",
}
ERWARTET = {"pseudonymisieren": NAMEN, "anonymisieren": ["[[PERSON_1]]", "[[PERSON_2]]"]}

# Läuft im Gateway hinter der Kette und hält fest, was zum Anbieter geht: Platzhalter und Werte, die dort stünden.
SONDE = f'''
import json, os, re
from litellm.integrations.custom_logger import CustomLogger

WERTE = {json.dumps(WERTE, ensure_ascii=False)}
MARKE = re.compile(r"\\[\\[[A-Z_]+_[0-9a-f]+\\]\\]")

class Sonde(CustomLogger):
    async def async_pre_call_hook(self, user_api_key_dict, cache, data, call_type):
        text = json.dumps([data.get("system"), data.get("messages"), data.get("input")], ensure_ascii=False)
        zeile = {{"modell": data.get("model"), "marken": sorted(set(MARKE.findall(text))),
                 "werte": [w for w in WERTE if w.casefold() in text.casefold()]}}
        with open("{SONDE_PFAD}", "a", encoding="utf-8") as datei:
            datei.write(json.dumps(zeile, ensure_ascii=False) + "\\n")
        return data

sonde = Sonde()
'''


def regeln(echt: bool) -> dict:
    """Alle drei Modelle auf Modellweg 4: Die Kette bleibt beim angefragten Modell und behandelt nur."""
    def litellm(name: str) -> dict:
        if echt:
            return {"model": f"anthropic/{name}", "api_key": "os.environ/CLAUDE_CODE_OAUTH_TOKEN"}
        return {"model": f"anthropic/upstream-{name}", "api_base": "http://attrappe:8080",
                "api_key": "os.environ/ATTRAPPE_API_KEY"}
    pruefung = {"paket": "unbekannt", "region": "Messlauf q62.17", "av_vertrag": "entfällt", "training_aus": "entfällt",
                "datum": "2027-01-02"}
    return {
        "version": 1, "firma": "Probe GmbH",
        "modelle": [{"name": m, "modellweg": 4, "litellm": litellm(m), "pruefung": pruefung} for m in MODELLE],
        "personen": PERSONEN,
        "ausnahmen": ["noreply@anthropic.com"],  # steht im Systemprompt von Claude Code (Co-Authored-By)
        "schutzklassen": [
            {"id": "intern", "titel": "Intern", "modellweg": 1, "behandlung": "durchlassen", "modell": MODELLE[0]},
            {"id": "beschaeftigtendaten", "titel": "Beschäftigtendaten", "erkenner": ["steuer-id", "person"],
             "modellweg": 3, "behandlung": "pseudonymisieren", "modell": MODELLE[0]},
            {"id": "nur-anonym", "titel": "Nur anonym", "erkenner": ["kreditkarte"], "modellweg": 4,
             "behandlung": "anonymisieren", "modell": MODELLE[0]},
        ],
        "regeln": [
            {"id": "beschaeftigtendaten-pseudonym", "titel": "Beschäftigtendaten nur pseudonymisiert",
             "durchsetzung": "gateway", "schutzklasse": "beschaeftigtendaten",
             "meldung": "Beschäftigtendaten gehen nur pseudonymisiert hinaus (Regel beschaeftigtendaten-pseudonym).",
             "beispiele": {"gesperrt": [{"text": f"Steuer-ID {STEUER_ID} eintragen"}],
                           "erlaubt": [{"text": "Wie läuft der Urlaubsantrag?"}]}},
            {"id": "kartendaten-anonym", "titel": "Kartendaten nur anonym", "durchsetzung": "gateway",
             "schutzklasse": "nur-anonym", "meldung": "Kartendaten gehen nur anonym hinaus (Regel kartendaten-anonym).",
             "beispiele": {"gesperrt": [{"text": f"Karte {KARTE}"}],
                           "erlaubt": [{"text": "Bestellnummer 1734567890123"}]}},
        ],
    }


class Messstrecke(Gateway):
    """Gateway aus test_gateway_docker mit den Regeln oben, der Sonde hinter der Kette und, echt, dem Anbieter."""

    def __init__(self, tmp: Path, echt: bool):
        super().__init__(tmp)
        self.echt = echt

    def starte(self) -> None:
        (self.tmp / "rules.yaml").write_text(yaml.safe_dump(regeln(self.echt), allow_unicode=True), encoding="utf-8")
        paket = self.tmp / "paket"
        compiler.kompiliere(self.tmp / "rules.yaml", paket, gateway_protokoll=PROTOKOLL)
        config = yaml.safe_load((paket / "gateway" / "config.yaml").read_text(encoding="utf-8"))
        config["litellm_settings"]["callbacks"].append("sonde.sonde")
        (paket / "gateway" / "config-treue.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
        (paket / "gateway" / "sonde.py").write_text(SONDE, encoding="utf-8")
        self.paket = paket

        docker("network", "create", self.netz)
        docker("run", "-d", "--rm", "--name", self.namen["db"], "--network", self.netz, "--network-alias", "db",
               "--tmpfs", "/var/lib/postgresql/data", "-e", "POSTGRES_USER=litellm", "-e", "POSTGRES_DB=litellm",
               "-e", "POSTGRES_HOST_AUTH_METHOD=trust", POSTGRES)
        if not self.echt:
            docker("run", "-d", "--rm", "--name", self.namen["attrappe"], "--network", self.netz,
                   "--network-alias", "attrappe", "-p", "127.0.0.1::8080",
                   "-v", f"{ROOT / 'tests' / 'gateway_attrappe.py'}:/attrappe.py:ro", PYTHON, "python", "/attrappe.py")
        self._warte_auf_db()
        zugang = ["--env-file", str(ZUGANG)] if self.echt else ["-e", "ATTRAPPE_API_KEY=attrappe"]
        docker("run", "-d", "--rm", "--name", self.namen["gateway"], "--network", self.netz,
               "--network-alias", "gateway", "-p", "127.0.0.1::4000",
               "-v", f"{paket / 'gateway'}:/app/leitplanken:ro", *zugang,
               "-e", f"LITELLM_MASTER_KEY={MASTER}", "-e", "DATABASE_URL=postgresql://litellm@db:5432/litellm",
               LITELLM, "--config", "/app/leitplanken/config-treue.yaml", "--port", "4000")
        self.url = f"http://{self._port('gateway', 4000)}"
        self._warte_auf_gateway()

    def sonde(self) -> list[dict]:
        ergebnis = docker("exec", self.namen["gateway"], "cat", SONDE_PFAD, check=False)
        return [json.loads(z) for z in ergebnis.stdout.splitlines()]

    def claude_code(self, modell: str, text: str) -> list[dict]:
        """Claude Code mit festem Ausgang über das Gateway (wie claude_code in test_gateway_docker); gibt die Zeilen
        von stream-json zurück."""
        ordner = self.tmp / f"claude-{uuid.uuid4().hex[:6]}"
        ordner.mkdir()
        (ordner / "schluessel").write_text(MASTER, encoding="utf-8")
        helfer = ordner / "ki-schluessel"
        helfer.write_text("#!/bin/sh\ncat /etc/claude-code/schluessel\n", encoding="utf-8")
        helfer.chmod(0o755)
        (ordner / "managed-settings.json").write_text(json.dumps({
            "env": {"ANTHROPIC_BASE_URL": "http://gateway:4000", "ANTHROPIC_MODEL": modell,
                    "ANTHROPIC_DEFAULT_HAIKU_MODEL": modell, "ANTHROPIC_DEFAULT_SONNET_MODEL": modell,
                    "ANTHROPIC_DEFAULT_OPUS_MODEL": modell, "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"},
            "allowedProviders": ["customEndpoint"], "apiKeyHelper": "/etc/claude-code/ki-schluessel",
        }), encoding="utf-8")
        lauf = docker("run", "--rm", "--name", f"{self.namen['claude']}-{uuid.uuid4().hex[:4]}", "--network", self.netz,
                      "-v", f"{CLAUDE.resolve()}:/usr/local/bin/claude:ro", "-v", f"{ordner}:/etc/claude-code:ro",
                      "-e", "HOME=/tmp", "-w", "/tmp", PYTHON, "claude", "-p", text, "--max-turns", "1",
                      "--output-format", "stream-json", "--verbose", check=False)
        return [json.loads(z) for z in lauf.stdout.splitlines() if z.startswith("{")]


def ausgabe(zeilen: list[dict]) -> tuple[str, bool]:
    """Was die Person sieht: Text und Werkzeugeingaben der Antwort, ohne Denkblöcke (die bleiben pseudonym und gehen
    nicht in die Wertung). Dazu, ob ein Werkzeug aufgerufen wurde."""
    teile, werkzeug = [], False
    for z in zeilen:
        if z.get("type") != "assistant":
            continue
        for b in z["message"].get("content") or []:
            if b.get("type") == "text":
                teile.append(b["text"])
            elif b.get("type") == "tool_use":
                werkzeug = True
                teile.append(json.dumps(b.get("input"), ensure_ascii=False))
    return "\n".join(teile), werkzeug


def miss(strecke: Messstrecke, modell: str, behandlung: str, form: str, nr: int) -> dict:
    vorher = len(strecke.sonde())
    zeilen = strecke.claude_code(modell, LAGE[behandlung] + AUFTRAG[form])
    text, werkzeug = ausgabe(zeilen)
    # Nach dem Werkzeugaufruf endet der Lauf an --max-turns 1 (error_max_turns); die Antwort ist dann vollständig.
    fehler = [z for z in zeilen if z.get("type") == "result" and z.get("is_error")
              and z.get("subtype") != "error_max_turns"]
    hinaus = strecke.sonde()[vorher:]
    beleg = {"modell": modell, "behandlung": behandlung, "form": form, "nr": nr, "werkzeug": werkzeug,
             "ausgabe": "" if fehler else text, "erwartet": ERWARTET[behandlung],
             "hinaus": {"anfragen": len(hinaus), "marken": sorted({m for h in hinaus for m in h["marken"]}),
                        "werte": sorted({w for h in hinaus for w in h["werte"]})},
             "fehlertext": (fehler[0].get("result") or "")[:300] if fehler else ""}
    beleg["ergebnis"], beleg["reste"] = treue.bewerte_beleg(beleg)
    strecke.belege.append(beleg)
    return beleg


def _strecke(tmp_path_factory, echt: bool):
    for abbild in (LITELLM, POSTGRES, PYTHON):
        if not _abbild_da(abbild):
            pytest.skip(f"Docker oder Abbild {abbild} fehlt")
    if CLAUDE is None:
        pytest.skip("Claude Code fehlt")
    strecke = Messstrecke(tmp_path_factory.mktemp("treue"), echt)
    strecke.belege = []
    try:
        strecke.starte()
        yield strecke
    finally:
        strecke.raeume_auf()


# --- Probe mit der Attrappe --------------------------------------------------


@pytest.fixture(scope="module")
def probe(tmp_path_factory):
    strecke_gen = _strecke(tmp_path_factory, echt=False)
    strecke = next(strecke_gen)
    try:
        yield strecke
    finally:
        BELEGE.mkdir(parents=True, exist_ok=True)
        (BELEGE / "probe.json").write_text(json.dumps({"belege": strecke.belege}, ensure_ascii=False, indent=1),
                                           encoding="utf-8")
        next(strecke_gen, None)


@pytest.mark.docker
@pytest.mark.parametrize("behandlung", ["pseudonymisieren", "anonymisieren"])
def test_probe_anbieter_sieht_nur_marken_und_die_auswertung_greift(probe, behandlung):
    beleg = miss(probe, MODELLE[0], behandlung, "werkzeug", 1)
    assert beleg["ergebnis"] != "fehler", beleg
    assert beleg["hinaus"]["werte"] == [] and beleg["hinaus"]["marken"], beleg
    if behandlung == "anonymisieren":
        assert {"[[PERSON_1]]", "[[PERSON_2]]"} <= set(beleg["hinaus"]["marken"]), beleg
        # Die Attrappe wiederholt nur Platzhalter mit Hash; ihre feste Antwort nennt niemanden.
        assert beleg["ergebnis"] == "ausgelassen", beleg
    else:
        # Die Attrappe nennt den ersten Platzhalter (Name oder Steuer-ID); das Gateway übersetzt ihn zurück.
        assert any(w in beleg["ausgabe"] for w in [*NAMEN, STEUER_ID]) and not beleg["reste"], beleg


# --- Messung mit echten Modellen (Kontingent) --------------------------------

FAELLE = [(m, b, f, n) for m in MODELLE for b in ERWARTET for f in AUFTRAG for n in range(1, WIEDERHOLUNGEN + 1)]


@pytest.fixture(scope="module")
def messung(tmp_path_factory):
    if not ZUGANG.exists():
        pytest.skip(f"Zugang fehlt: {ZUGANG} (claude setup-token)")
    strecke_gen = _strecke(tmp_path_factory, echt=True)
    strecke = next(strecke_gen)
    strecke.beginn = time.strftime("%Y-%m-%d %H:%M")
    try:
        yield strecke
    finally:
        BELEGE.mkdir(parents=True, exist_ok=True)
        (BELEGE / "belege.json").write_text(json.dumps(
            {"beginn": strecke.beginn, "litellm": LITELLM, "claude_code": CLAUDE.resolve().name,
             "belege": strecke.belege}, ensure_ascii=False, indent=1), encoding="utf-8")
        next(strecke_gen, None)


@pytest.mark.modell
@pytest.mark.parametrize("modell,behandlung,form,nr", FAELLE)
def test_messung_kein_wert_geht_zum_anbieter(messung, modell, behandlung, form, nr):
    """Eine Anfrage je Fall. Rot nur, wenn ein Wert beim Anbieter stand oder der Lauf scheiterte; die Treue selbst
    ist das Messergebnis, kein Prüfkriterium."""
    beleg = miss(messung, modell, behandlung, form, nr)
    assert beleg["hinaus"]["werte"] == [], beleg
    assert beleg["ergebnis"] != "fehler", beleg
    assert beleg["werkzeug"] == (form == "werkzeug"), beleg  # sonst misst die Form nicht, was sie soll


@pytest.mark.modell
def test_messung_je_modell_mindestens_20_antworten_und_reste_ohne_wert(messung):
    zahlen = treue.zaehle(messung.belege)
    for modell in MODELLE:
        z = zahlen.get(modell, {})
        assert sum(z.get(e, 0) for e in ("treu", "abgewandelt", "ausgelassen")) >= 20, (modell, z)
    for beleg in messung.belege:
        if beleg["ergebnis"] == "abgewandelt":
            # Ein abgewandelter Platzhalter bleibt stehen und trägt keinen Wert: Das Modell hat nie einen gesehen.
            assert not any(w in r for r in beleg["reste"] for w in WERTE), beleg
