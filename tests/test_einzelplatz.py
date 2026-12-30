"""Einzelplatz: das Gateway auf dem Rechner der Person, ohne Server der Firma (mentor-skills-q62.23).

Entscheidungen aus dem Grilling mit Adrian (25.12.2026, Notiz am Bead): Einzelplatz erkennt der Compiler an der
Adresse (http:// nur für 127.0.0.1, localhost, ::1; sonst https Pflicht). Zwei Wege im Kit
docs/it-kit/einzelplatz/: leicht (nur LiteLLM, Hauptschlüssel aus der .env, kein Deckel im Gateway) und voll
(Compose der Firma mit Postgres). Die Sandbox von Claude Code (--strict) ist wählbar. REGELN.md sagt ehrlich,
dass die Person alles abschalten kann und andere Programme die Anbieter direkt erreichen. Läuft das lokale
Gateway nicht, sagen Selbsttest und Startmeldung, wie man es startet.

Nähte: Compiler (kompiliere), build_package.py als Prozess, selbsttest.py und der Startbefehl wie in den Tests
daneben (Probe-Rechner aus test_selbsttest), einrichten.sh als Prozess. Den echten Lauf mit lokalem Gateway in
Docker belegt tests/test_einzelplatz_docker.py.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from guardrails import compiler, regelwerk  # noqa: E402
from test_regelstand import freier_port, kontext, meldung, protokoll, starte  # noqa: E402
from test_selbsttest import (GatewayAttrappe, befunde, gateway_attrappe, mit_schluessel,  # noqa: E402,F401
                             rechner, rot)

NORDLICHT = ROOT / "guardrails" / "beispiele" / "nordlicht-gmbh" / "rules.yaml"
LOKAL = "http://127.0.0.1:4000"
FIRMA = "https://ki-gateway.nordlicht.example"
SKRIPT = ROOT / "skills" / "guardrails" / "rollout" / "scripts" / "build_package.py"
KIT = ROOT / "docs" / "it-kit" / "einzelplatz"
STARTEN = "docker compose up -d"


def paket(tmp_path: Path, gateway: str = LOKAL, **kw) -> Path:
    ziel = tmp_path / "paket"
    compiler.kompiliere(NORDLICHT, ziel, gateway=gateway, protokoll=str(tmp_path / "p.jsonl"), **kw)
    return ziel


def abschnitt(text: str, titel: str) -> str:
    return text.split(f"## {titel}", 1)[1].split("\n## ", 1)[0]


# --- Compiler: Adresse --------------------------------------------------------------


@pytest.mark.parametrize("adresse", ["http://127.0.0.1:4000", "http://localhost:4000", "http://[::1]:4000",
                                     "http://127.0.0.1:4000/"])
def test_http_gilt_fuer_den_eigenen_rechner(tmp_path, adresse):
    assert compiler.ist_lokal(adresse)
    einstellungen = json.loads((paket(tmp_path, adresse) / "claude-code" / "managed-settings.json").read_text())
    assert einstellungen["env"]["ANTHROPIC_BASE_URL"] == adresse.rstrip("/")


@pytest.mark.parametrize("adresse", ["http://ki-gateway.firma.example", "http://10.0.0.5:4000",
                                     "http://127.0.0.1.firma.example"])
def test_http_zu_einem_anderen_rechner_wird_abgelehnt(tmp_path, adresse):
    with pytest.raises(regelwerk.RegelwerkFehler, match="https"):
        paket(tmp_path, adresse)
    assert not (tmp_path / "paket").exists()


def test_https_bleibt_firma_auch_fuer_einen_namen_mit_localhost():
    assert not compiler.ist_lokal(FIRMA)
    assert not compiler.ist_lokal("https://localhost.firma.example")
    assert compiler.ist_lokal("https://127.0.0.1:4443")  # verschlüsselt, aber trotzdem dieser Rechner


def test_selbsttest_und_regelstand_erfahren_vom_einzelplatz(tmp_path):
    lokal = json.loads((paket(tmp_path / "a") / "hook" / "selbsttest.json").read_text())["gateway"]
    firma = json.loads((paket(tmp_path / "b", FIRMA) / "hook" / "selbsttest.json").read_text())["gateway"]
    assert (lokal["lokal"], firma["lokal"]) == (True, False)


# --- Compiler: REGELN.md ------------------------------------------------------------


def test_regeltext_einzelplatz_sagt_ehrlich_was_gilt(tmp_path):
    text = (paket(tmp_path) / "REGELN.md").read_text()
    teil = abschnitt(text, "Einzelplatz")
    assert "Wirkung: nur Regel" in teil
    assert "abschalten" in teil  # die Person ist ihre eigene IT
    assert "andere programm" in teil.lower() and "direkt" in teil  # Browser, fremde Werkzeuge gehen am Gateway vorbei
    assert "Datenbank" in teil and "Anbieter" in teil  # Deckel im Gateway nur mit Datenbank
    assert STARTEN in teil
    assert "kein Programm" in teil  # „nur Regel“ wird erklärt
    assert "## Ausgang" not in text and "Firewall" not in teil


def test_regeltext_der_firma_bleibt_ohne_einzelplatz(tmp_path):
    text = (paket(tmp_path, FIRMA) / "REGELN.md").read_text()
    assert "## Einzelplatz" not in text and "## Ausgang" in text


def test_sandbox_auf_dem_einzelplatz_ohne_eigene_umgebung_und_ohne_den_eigenen_rechner_im_netz(tmp_path):
    pk = paket(tmp_path, streng=True, domains=("git.nordlicht.example",))
    sandbox = json.loads((pk / "claude-code" / "managed-settings.json").read_text())["sandbox"]
    assert sandbox["enabled"] and sandbox["network"]["allowedDomains"] == ["git.nordlicht.example"]
    teil = abschnitt((pk / "REGELN.md").read_text(), "Sandbox")
    assert "eigene Umgebung" not in teil and "VM" not in teil
    # Belegt in docs/research/2026-12-30-sandbox-netz.md (q62.25); dort zeigte sich auch: Die Sandbox lässt Befehle nie
    # zu einer Adresse dieses Rechners, auch nicht zum Gateway.
    assert "nicht im echten Lauf" not in teil and "echten Lauf belegt" in teil
    assert "keinen KI-Anbieter" in teil and "auf diesem Rechner" in teil
    assert "Shell-Befehle" in teil and "git.nordlicht.example" in teil
    assert "kein Programm" in teil or "Code sperrt" in teil  # „erzwungen“ wird erklärt
    for fachwort in ("sandbox.enabled", "allowUnsandboxedCommands", "allowManagedDomainsOnly"):
        assert fachwort not in teil


def test_sandbox_ohne_freigegebene_rechner_sagt_es_in_einem_klaren_satz(tmp_path):
    teil = abschnitt((paket(tmp_path, streng=True) / "REGELN.md").read_text(), "Sandbox")
    assert "keinem Rechner" not in teil and "gar nicht ins Netz" in teil


# --- build_package.py ---------------------------------------------------------------


def baue(tmp_path, gateway: str, *args: str) -> tuple[int, dict]:
    lauf = subprocess.run([sys.executable, str(SKRIPT), str(NORDLICHT), str(tmp_path / "paket"), "--gateway", gateway,
                           *args], capture_output=True, text=True, timeout=60, cwd=tmp_path)
    return lauf.returncode, json.loads(lauf.stdout)


def test_bau_einzelplatz_legt_alles_auf_diesen_rechner(tmp_path):
    code, ergebnis = baue(tmp_path, LOKAL)
    assert (code, ergebnis["ok"], ergebnis["single_machine"]) == (0, True, True)
    assert {t["where"] for t in ergebnis["parts"]} == {"this machine"}
    # Der Teil gateway/ wird nicht kopiert: Die Compose-Datei bindet paket/gateway im Ordner des Gateways ein.
    [gateway] = [t for t in ergebnis["parts"] if t["part"] == "gateway/"]
    assert gateway["target"] == compiler.EINZELPLATZ_GATEWAY_ZIEL and not gateway["target"].startswith("/")
    assert json.loads((tmp_path / "paket" / compiler.STAND).read_text())["single_machine"] is True


def test_bau_firma_bleibt_wie_bisher(tmp_path):
    code, ergebnis = baue(tmp_path, FIRMA)
    assert (code, ergebnis["single_machine"]) == (0, False)
    assert {t["where"] for t in ergebnis["parts"]} == {"every machine", "gateway server"}


def test_bau_lehnt_http_zu_einem_anderen_rechner_ab(tmp_path):
    code, ergebnis = baue(tmp_path, "http://ki-gateway.firma.example")
    assert code == 1 and any("https" in f for f in ergebnis["errors"])
    assert not (tmp_path / "paket").exists()


def test_bau_einzelplatz_mit_sandbox_nennt_nur_die_freigegebenen_rechner(tmp_path):
    code, ergebnis = baue(tmp_path, LOKAL, "--strict", "--domain", "git.nordlicht.example")
    assert code == 0 and ergebnis["strict"] == {"allowed_domains": ["git.nordlicht.example"]}


# --- Selbsttest ---------------------------------------------------------------------


def test_selbsttest_lokales_gateway_nicht_gestartet_sagt_wie_man_es_startet(rechner):
    ergebnis = mit_schluessel(rechner(gateway=freier_port())).selbsttest("--gateway")
    [laeuft] = befunde(ergebnis, "gateway", "erreichbar")
    assert laeuft["ok"] is False and "läuft nicht" in laeuft["befund"] and STARTEN in laeuft["befund"]
    # Eine rote Zeile statt fünf: Modelle, Zählen, Verweigern und Gegenprobe fragt er gar nicht erst.
    assert {p["pruefung"] for p in ergebnis["pruefungen"] if p["agent"] == "gateway"} == {"schlüssel", "erreichbar"}


def test_selbsttest_firmen_gateway_nicht_erreichbar_ohne_docker_hinweis(rechner):
    ergebnis = mit_schluessel(rechner(gateway="https://ki-gateway.invalid")).selbsttest("--gateway")
    [laeuft] = befunde(ergebnis, "gateway", "erreichbar")
    assert laeuft["ok"] is False and "nicht erreichbar" in laeuft["befund"] and "docker" not in laeuft["befund"]


def test_selbsttest_lokales_gateway_laeuft_und_ist_gruen(rechner, gateway_attrappe):
    ergebnis = mit_schluessel(rechner(gateway=gateway_attrappe)).selbsttest("--gateway")
    assert ergebnis["ok"], rot(ergebnis)
    [laeuft] = befunde(ergebnis, "gateway", "erreichbar")
    assert laeuft["ok"] is True


def test_selbsttest_nennt_den_deckel_des_schluessels(rechner, gateway_attrappe):
    [deckel] = befunde(mit_schluessel(rechner(gateway=gateway_attrappe)).selbsttest("--gateway"), "gateway", "budget")
    assert deckel["ok"] is True and "20" in deckel["befund"] and "30d" in deckel["befund"]


def test_selbsttest_ohne_datenbank_kein_deckel_im_gateway_offen_nicht_rot(rechner, gateway_attrappe):
    GatewayAttrappe.budget = "ohne-db"
    [deckel] = befunde(mit_schluessel(rechner(gateway=gateway_attrappe)).selbsttest("--gateway"), "gateway", "budget")
    assert deckel["ok"] is None and "Anbieter" in deckel["befund"]


def test_selbsttest_schluessel_ohne_deckel_ist_rot(rechner, gateway_attrappe):
    GatewayAttrappe.budget = {"max_budget": None, "budget_duration": None}
    [deckel] = befunde(mit_schluessel(rechner(gateway=gateway_attrappe)).selbsttest("--gateway"), "gateway", "budget")
    assert deckel["ok"] is False


@pytest.mark.parametrize("antwort", [{"info": "kaputt"}, ["liste"]])
def test_selbsttest_seltsame_antwort_zum_deckel_ist_rot_statt_absturz(rechner, gateway_attrappe, antwort):
    GatewayAttrappe.budget = {"roh": antwort}
    [deckel] = befunde(mit_schluessel(rechner(gateway=gateway_attrappe)).selbsttest("--gateway"), "gateway", "budget")
    assert deckel["ok"] is False


def test_selbsttest_abgewiesener_schluessel_heisst_nicht_ohne_deckel(rechner, gateway_attrappe):
    GatewayAttrappe.budget = {"status": 401}
    [deckel] = befunde(mit_schluessel(rechner(gateway=gateway_attrappe)).selbsttest("--gateway"), "gateway", "budget")
    assert deckel["ok"] is False and "ungültig" in deckel["befund"] and "ohne" not in deckel["befund"]


def test_selbsttest_ausgang_auf_dem_einzelplatz_ist_offen_mit_grund(rechner, gateway_attrappe):
    ergebnis = rechner(gateway=gateway_attrappe).selbsttest("--ausgang")
    [ausgang] = befunde(ergebnis, "rechner", "ausgang")
    assert ausgang["ok"] is None and "Einzelplatz" in ausgang["befund"]


# --- Startmeldung (Regelstand) ------------------------------------------------------


@pytest.mark.parametrize("agent", ["claude-code", "codex"])
def test_startmeldung_lokales_gateway_nicht_gestartet(rechner, agent):
    r = mit_schluessel(rechner(gateway=freier_port()))
    ergebnis = starte(r, agent)
    assert "nicht geprüft" in meldung(ergebnis) and "läuft nicht" in meldung(ergebnis)
    assert STARTEN in meldung(ergebnis) and kontext(ergebnis) is None
    assert protokoll(r)[0]["grund"] == "gateway-nicht-erreichbar"


def test_startmeldung_firmen_gateway_nicht_erreichbar_ohne_docker_hinweis(rechner):
    ergebnis = starte(mit_schluessel(rechner(gateway="https://ki-gateway.invalid")), "claude-code")
    assert "nicht erreichbar" in meldung(ergebnis) and "docker" not in meldung(ergebnis)


# --- Kit docs/it-kit/einzelplatz/ ---------------------------------------------------


def _compose() -> dict:
    return yaml.safe_load((KIT / "docker-compose.yml").read_text("utf-8"))


def test_kit_leicht_ist_das_gateway_der_firma_ohne_datenbank():
    firma = yaml.safe_load((ROOT / "docs/it-kit/firmen-gateway/litellm/docker-compose.yml").read_text("utf-8"))
    dienste = _compose()["services"]
    assert list(dienste) == ["gateway"]
    gateway, vorbild = dienste["gateway"], firma["services"]["gateway"]
    assert (gateway["image"], gateway["command"], gateway["volumes"]) == (
        vorbild["image"], vorbild["command"], vorbild["volumes"])
    assert "DATABASE_URL" not in gateway.get("environment", {}) and "depends_on" not in gateway
    assert all(p.startswith("127.0.0.1:") for p in gateway["ports"])  # nur dieser Rechner
    assert "volumes" not in _compose()  # keine Datenbank, keine Daten in Docker
    assert "${LITELLM_MASTER_KEY:?" in gateway["environment"]["LITELLM_MASTER_KEY"]


def test_kit_anleitung_nennt_jede_datei_und_beide_wege():
    text = (KIT / "ANLEITUNG.md").read_text("utf-8")
    for p in KIT.iterdir():
        if p.name != "ANLEITUNG.md":
            assert f"`{p.name}`" in text, p.name
    assert "Hauptschlüssel" in text and "verwalten" in text  # leicht: der Schlüssel der Person verwaltet das Gateway
    for wort in ("leicht", "voll", LOKAL, "--strict", "selbsttest.py --gateway", STARTEN, "schluessel-anlegen.sh",
                 "Ausgabelimit"):
        assert wort in text, wort
    assert not re.search(r"\bsk-[A-Za-z0-9_-]{20,}", text)
    assert (KIT / "einrichten.sh").stat().st_mode & 0o111


def einrichten(tmp_path, weg: str, *, heim: Path | None = None) -> subprocess.CompletedProcess:
    ordner = tmp_path / "gateway"
    ordner.mkdir(exist_ok=True)
    skript = ordner / "einrichten.sh"
    skript.write_bytes((KIT / "einrichten.sh").read_bytes())
    heim = heim or tmp_path / "heim"
    heim.mkdir(exist_ok=True)
    return subprocess.run(["sh", str(skript), weg], capture_output=True, text=True, timeout=20, cwd=tmp_path,
                          env={"PATH": "/usr/bin:/bin", "HOME": str(heim)})


def _env(tmp_path) -> dict:
    zeilen = (tmp_path / "gateway" / ".env").read_text().splitlines()
    return dict(z.split("=", 1) for z in zeilen if "=" in z and not z.startswith("#"))


def test_einrichten_leicht_legt_hauptschluessel_und_schluesseldatei_an_ohne_anzeige(tmp_path):
    lauf = einrichten(tmp_path, "leicht")
    assert lauf.returncode == 0, lauf.stderr
    werte = _env(tmp_path)
    datei = tmp_path / "heim" / ".config" / "ki-gateway" / "schluessel"
    assert re.fullmatch(r"sk-[0-9a-f]{48}", werte["LITELLM_MASTER_KEY"])
    assert datei.read_text().strip() == werte["LITELLM_MASTER_KEY"]
    assert "POSTGRES_PASSWORD" not in werte
    for pfad, rechte in ((tmp_path / "gateway" / ".env", 0o600), (datei, 0o600), (datei.parent, 0o700)):
        assert pfad.stat().st_mode & 0o777 == rechte, pfad
    assert werte["LITELLM_MASTER_KEY"] not in lauf.stdout + lauf.stderr
    assert "gesetzt" in lauf.stdout
    assert (tmp_path / "gateway" / "protokoll").is_dir()


def test_einrichten_zweimal_behaelt_den_schluessel_und_eigene_zeilen(tmp_path):
    assert einrichten(tmp_path, "leicht").returncode == 0
    env = tmp_path / "gateway" / ".env"
    env.write_text(env.read_text() + "EIGENE_ZEILE=bleibt\n")
    vorher = _env(tmp_path)["LITELLM_MASTER_KEY"]
    assert einrichten(tmp_path, "leicht").returncode == 0
    assert _env(tmp_path) == {"LITELLM_MASTER_KEY": vorher, "EIGENE_ZEILE": "bleibt"}


def test_einrichten_voll_setzt_datenbank_passwort_und_keine_schluesseldatei(tmp_path):
    lauf = einrichten(tmp_path, "voll")
    assert lauf.returncode == 0, lauf.stderr
    werte = _env(tmp_path)
    assert re.fullmatch(r"sk-[0-9a-f]{48}", werte["LITELLM_MASTER_KEY"]) and len(werte["POSTGRES_PASSWORD"]) >= 32
    assert not (tmp_path / "heim" / ".config" / "ki-gateway" / "schluessel").exists()
    assert "schluessel-anlegen.sh" in lauf.stdout  # der nächste Schritt
    assert werte["POSTGRES_PASSWORD"] not in lauf.stdout + lauf.stderr


@pytest.mark.parametrize("weg", ["", "mittel"])
def test_einrichten_ohne_gueltigen_weg_aendert_nichts(tmp_path, weg):
    lauf = einrichten(tmp_path, weg)
    assert lauf.returncode != 0 and "leicht" in lauf.stderr
    assert not (tmp_path / "gateway" / ".env").exists()


def test_einrichten_ueberschreibt_keinen_fremden_schluessel_der_person(tmp_path):
    heim = tmp_path / "heim"
    (heim / ".config" / "ki-gateway").mkdir(parents=True)
    (heim / ".config" / "ki-gateway" / "schluessel").write_text("sk-schluessel-der-firma\n")
    lauf = einrichten(tmp_path, "leicht", heim=heim)
    assert lauf.returncode != 0 and "schluessel" in lauf.stderr
    assert (heim / ".config" / "ki-gateway" / "schluessel").read_text() == "sk-schluessel-der-firma\n"


def test_kit_firma_verweist_auf_den_einzelplatz():
    assert "einzelplatz/" in (ROOT / "docs/it-kit/firmen-gateway/ANLEITUNG.md").read_text("utf-8")


def test_rollout_fragt_firma_oder_einzelplatz():
    skill = (ROOT / "skills/guardrails/rollout/SKILL.md").read_text("utf-8")
    install = (ROOT / "skills/guardrails/rollout/install.md").read_text("utf-8")
    assert "single machine" in skill.lower() and LOKAL in skill and "--strict" in skill
    assert "## Single machine" in install and "einzelplatz" in install
