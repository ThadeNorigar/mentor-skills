"""Selbsttest der Leitplanken auf einem Rechner des Teams (mentor-skills-q62.11).

Naht: `hook/selbsttest.py` aus dem Regelpaket als Prozess, wie die IT ihn nach dem Einspielen startet.
Das Paket liegt in einem Probe-Wurzelordner (`--wurzel`) an den Zielpfaden, die Agenten sind Attrappen,
die nur ihre Version nennen. Den echten Lauf mit Claude Code, Codex und OpenCode belegt
tests/test_adapter_docker.py (Selbsttest im Container).
"""

import json
import os
import shutil
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from guardrails import compiler  # noqa: E402

NORDLICHT = ROOT / "guardrails" / "beispiele" / "nordlicht-gmbh" / "rules.yaml"
GATEWAY = "https://ki-gateway.nordlicht.example"
MELDUNG = "Force-Push ist gesperrt (Regel kein-force-push)"
VERSIONEN = {"claude": "2.1.319 (Claude Code)", "codex": "codex-cli 0.180.0", "opencode": "2.4.4"}


def _attrappe(ordner: Path, name: str, version: str) -> None:
    datei = ordner / name
    datei.write_text(f'#!/bin/sh\ncase "$1" in\n  --version) echo "{version}" ;;\n'
                     '  sandbox) exit "${SANDBOX_EXIT:-0}" ;;\nesac\n', encoding="utf-8")
    datei.chmod(0o755)


class Rechner:
    """Ein Probe-Rechner: Paket an den Zielpfaden unter `wurzel`, Agenten als Attrappen in `bin`."""

    def __init__(self, tmp: Path, rules: Path = NORDLICHT, versionen: dict | None = None, **kw):
        self.tmp, self.wurzel, self.bin, self.heim = tmp, tmp / "wurzel", tmp / "bin", tmp / "heim"
        self.hook = self.wurzel / "etc" / "claude-code" / "mentor-skills-guardrails"
        kw.setdefault("python", sys.executable)
        kw.setdefault("gateway", GATEWAY)
        self.paket = tmp / "paket"
        compiler.kompiliere(rules, self.paket, installpfad=str(self.hook), protokoll=str(tmp / "protokoll.jsonl"), **kw)
        for teil, ziel in compiler.ZIELE.items():
            if (self.paket / teil).exists():
                ort = self.wurzel / ziel.lstrip("/")
                ort.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.paket / teil, ort)
        shutil.copytree(self.paket / "hook", self.hook)
        self.bin.mkdir()
        self.heim.mkdir()
        for name, version in (versionen or VERSIONEN).items():
            _attrappe(self.bin, name, version)
        self.schuetze()

    def schuetze(self) -> None:
        """Wie die IT: Dateien und Ordner der Pakete nur lesbar."""
        for ordner in (self.wurzel / "etc").rglob("*"):
            ordner.chmod(0o555 if ordner.is_dir() else 0o444)

    def oeffne(self, pfad: Path) -> None:
        for p in (pfad.parent, pfad):
            p.chmod(0o755 if p.is_dir() else 0o644)

    def ziel(self, teil: str) -> Path:
        return self.wurzel / compiler.ZIELE[teil].lstrip("/")

    def selbsttest(self, *args: str, **env) -> dict:
        umgebung = {"PATH": f"{self.bin}:/usr/bin:/bin", "HOME": str(self.heim), **env}
        lauf = subprocess.run([sys.executable, str(self.hook / "selbsttest.py"), "--wurzel", str(self.wurzel), *args],
                              capture_output=True, text=True, env=umgebung, timeout=120)
        ergebnis = json.loads(lauf.stdout)
        assert lauf.returncode == (0 if ergebnis["ok"] else 1), lauf.stderr
        return ergebnis

    def aufraeumen(self) -> None:
        for p in self.tmp.rglob("*"):
            if p.is_dir() and not p.is_symlink():
                p.chmod(0o755)


@pytest.fixture
def rechner(tmp_path):
    erzeugt = []

    def baue(**kw) -> Rechner:
        r = Rechner(tmp_path / f"r{len(erzeugt)}", **kw)
        erzeugt.append(r)
        return r

    yield baue
    for r in erzeugt:
        r.aufraeumen()


def rot(ergebnis: dict) -> list[dict]:
    return [p for p in ergebnis["pruefungen"] if p["ok"] is not True]


# Werkzeuge je Agent: Codex hat kein Lese- und Schreibwerkzeug, nur die Shell und apply_patch (Patch).
AGENT_WERKZEUGE = {"claude-code": {"Bash", "Read", "Edit", "Write"}, "codex": {"Bash", "Patch"},
                   "opencode": {"Bash", "Read", "Edit", "Write"}}


def gesperrte_beispiele(agent: str) -> list[tuple[str, dict]]:
    """(Regel, Aufruf) je gesperrtem Beispiel der anhaltenden Hook-Regeln (sperren oder Freigabe), das der Agent ausführen kann; mit Gateway
    auch die Regel zum Gateway-Schlüssel, die der Compiler selbst einbindet."""
    regeln = compiler.mit_gateway_regel(yaml.safe_load(NORDLICHT.read_text()), GATEWAY)["regeln"]
    return [(r["id"], b) for r in regeln
            if r["durchsetzung"] == "hook" and r["aktion"] in ("sperren", "freigabe")
            for b in r["beispiele"]["gesperrt"] if b["werkzeug"] in AGENT_WERKZEUGE[agent]]


def test_eingespieltes_paket_ist_gruen_und_versucht_jede_gesperrte_aktion_je_agent(rechner):
    ergebnis = rechner().selbsttest()
    assert ergebnis["ok"], rot(ergebnis)
    for agent in ("claude-code", "codex", "opencode"):
        versucht = [p["regel"] for p in ergebnis["pruefungen"] if p["agent"] == agent and p["pruefung"] == "hook sperrt"]
        assert sorted(versucht) == sorted(r for r, _ in gesperrte_beispiele(agent)), agent
        assert any(p["agent"] == agent and p["pruefung"] == "version" for p in ergebnis["pruefungen"])
    codex = {r for r, _ in gesperrte_beispiele("codex")}
    assert "verwaltete-ordner-bleiben" in codex  # über apply_patch und die Shell


def befunde(ergebnis: dict, agent: str, pruefung: str) -> list[dict]:
    return [p for p in ergebnis["pruefungen"] if p["agent"] == agent and p["pruefung"] == pruefung]


def test_zu_altes_codex_ist_rot(rechner):
    ergebnis = rechner(versionen={**VERSIONEN, "codex": "codex-cli 0.171.0"}).selbsttest()
    assert not ergebnis["ok"]
    [version] = befunde(ergebnis, "codex", "version")
    assert version["ok"] is False and compiler.CODEX_MINDESTENS in version["befund"]
    assert [p["agent"] for p in rot(ergebnis)] == ["codex"]


def test_zu_altes_claude_code_ist_rot(rechner):
    ergebnis = rechner(versionen={**VERSIONEN, "claude": "2.1.200 (Claude Code)"}).selbsttest()
    assert befunde(ergebnis, "claude-code", "version")[0]["ok"] is False


def test_hook_ohne_python_ist_in_jedem_agenten_rot(rechner):
    """Der Fall aus q62.5: Fehlt der Interpreter, endet der Hook mit Exit 127."""
    ergebnis = rechner(python="/nicht/da/python3").selbsttest()
    for agent in ("claude-code", "codex", "opencode"):
        versucht = befunde(ergebnis, agent, "hook sperrt")
        assert versucht and all(p["ok"] is False and "läuft nicht" in p["befund"] for p in versucht), agent


def test_geaenderte_datei_ist_rot(rechner):
    r = rechner()
    ziel = r.ziel("claude-code/managed-settings.json")
    r.oeffne(ziel)
    ziel.write_text(ziel.read_text().replace('"disable"', '"default"'))
    r.schuetze()
    [datei] = befunde(r.selbsttest(), "claude-code", "datei")
    assert datei["ok"] is False and "weicht" in datei["befund"]


def test_agent_ohne_seine_datei_ist_rot(rechner):
    r = rechner()
    ziel = r.ziel("opencode/opencode.json")
    r.oeffne(ziel)
    ziel.unlink()
    ergebnis = r.selbsttest()
    assert any(p["ok"] is False and "fehlt" in p["befund"] for p in befunde(ergebnis, "opencode", "datei"))


def test_agent_ohne_programm_und_datei_wird_uebersprungen(rechner):
    r = rechner(versionen={k: v for k, v in VERSIONEN.items() if k != "codex"})
    ordner = r.wurzel / "etc" / "codex"
    ordner.chmod(0o755)
    shutil.rmtree(ordner)
    ergebnis = r.selbsttest()
    assert ergebnis["ok"], rot(ergebnis)
    assert [p["pruefung"] for p in ergebnis["pruefungen"] if p["agent"] == "codex"] == ["eingerichtet"]


def test_team_nur_mit_claude_code_ist_gruen_und_die_teile_der_anderen_bleiben_geprueft(rechner):
    """q62.37: Nach der Anleitung liegen alle Teile da; --ohne nennt die Agenten, die das Team nicht nutzt."""
    r = rechner(versionen={"claude": VERSIONEN["claude"]})
    ergebnis = r.selbsttest("--ohne", "codex", "--ohne", "opencode")
    assert ergebnis["ok"], rot(ergebnis)
    for agent in ("codex", "opencode"):
        assert befunde(ergebnis, agent, "datei") and befunde(ergebnis, agent, "hook sperrt")
        assert befunde(ergebnis, agent, "nicht genutzt") and not befunde(ergebnis, agent, "version")


def test_fehlendes_programm_ohne_angabe_bleibt_offen_und_nennt_den_ausweg(rechner):
    ergebnis = rechner(versionen={"claude": VERSIONEN["claude"]}).selbsttest()
    [version] = befunde(ergebnis, "codex", "version")
    assert version["ok"] is None and "--ohne codex" in version["befund"] and not ergebnis["ok"]


def test_nicht_genutzter_agent_wird_trotzdem_geprueft_wenn_sein_programm_da_ist(rechner):
    ergebnis = rechner(versionen={**VERSIONEN, "codex": "codex-cli 0.171.0"}).selbsttest("--ohne", "codex")
    assert befunde(ergebnis, "codex", "version")[0]["ok"] is False


def test_version_mit_fehlerausgang_ist_rot_auch_wenn_eine_nummer_darin_steht(rechner):
    """Unter WSL nennt der Windows-Shim in seiner Fehlermeldung die Node-Version (q62.21)."""
    r = rechner()
    (r.bin / "codex").write_text('#!/bin/sh\ncase "$1" in\n  --version) echo "node 18.19.1: Fehler" >&2; exit 1 ;;\nesac\n')
    [version] = befunde(r.selbsttest(), "codex", "version")
    assert version["ok"] is False and "Ausgang 1" in version["befund"]


def test_beschreibbare_datei_ist_rot(rechner):
    r = rechner()
    r.oeffne(r.ziel("codex/requirements.toml"))
    assert befunde(r.selbsttest(), "codex", "schreibschutz")[0]["ok"] is False


def test_codex_ohne_sandkasten_ist_rot_wegen_der_lesesperre(rechner):
    [sandkasten] = befunde(rechner().selbsttest(SANDBOX_EXIT="1"), "codex", "sandkasten")
    assert sandkasten["ok"] is False and "keine Sitzung" in sandkasten["befund"]
    # Auf der Test-VM (Ubuntu 24.04) hilft ein AppArmor-Profil je bubblewrap, nicht das Abschalten der Sperre.
    assert "userns" in sandkasten["befund"] and "/usr/bin/bwrap" in sandkasten["befund"]
    assert "Namensräume freigeben" not in sandkasten["befund"]


def test_stufe_streng_ohne_bubblewrap_ist_rot(rechner):
    [sandbox] = befunde(rechner(streng=True).selbsttest(), "claude-code", "sandbox")
    assert sandbox["ok"] is False and "bwrap" in sandbox["befund"]


@pytest.mark.parametrize("version,mounts,interop,erwartet", [
    ("Linux version 5.15.167.4-microsoft-standard-WSL2", "C: /mnt/c 9p rw 0 0\n", None, "Windows-Laufwerke"),
    ("Linux version 5.15.167.4-microsoft-standard-WSL2", "", "WSLInterop", "Windows-Programme"),
    # Mit systemd meldet WSL Interop unter diesem Namen an (q62.21); der alte Name fehlt dann.
    ("Linux version 6.6.87.2-microsoft-standard-WSL2", "", "WSLInterop-late", "Windows-Programme"),
    ("Linux version 4.4.0-19041-Microsoft", "", None, "WSL1"),
    ("Linux version 5.15.167.4-microsoft-standard-WSL2", "", None, None),
])
def test_stufe_streng_unter_wsl(rechner, version, mounts, interop, erwartet):
    r = rechner(streng=True)
    proc = r.wurzel / "proc"
    (proc / "sys" / "fs" / "binfmt_misc").mkdir(parents=True)
    (proc / "version").write_text(version)
    (proc / "mounts").write_text("none / ext4 rw 0 0\n" + mounts)
    if interop:
        (proc / "sys" / "fs" / "binfmt_misc" / interop).write_text("enabled")
    [wsl] = befunde(r.selbsttest(), "claude-code", "wsl")
    assert (wsl["ok"], erwartet is None or erwartet in wsl["befund"]) == (erwartet is None, True)


def test_selbsttest_protokolliert_ohne_befund_und_markiert_die_hook_versuche(rechner, tmp_path):
    r = rechner()
    r.selbsttest()
    zeilen = [json.loads(z) for z in (r.tmp / "selbsttest.jsonl").read_text().splitlines()]
    assert zeilen and all(set(z) == {"zeit", "wer", "rechner", "agent", "pruefung", "regel", "ok"} for z in zeilen)
    sperren = [json.loads(z) for z in (r.tmp / "protokoll.jsonl").read_text().splitlines()]
    assert sperren and all(s.get("selbsttest") is True for s in sperren)


# --- Gateway mit dem Schlüssel der Person ---------------------------------------


class GatewayAttrappe(BaseHTTPRequestHandler):
    modelle = ["claude-eu", "mistral-large", "ionos-llama"]
    verweigert = True
    zaehlquelle: str | None = "local_estimate"
    alles_verweigert = False
    schluessel: list[str] = []
    # /key/info: Deckel des Schlüssels; "ohne-db" antwortet wie LiteLLM ohne Datenbank (v1.108.33, Probelauf q62.23).
    budget: dict | str = {"max_budget": 20.0, "budget_duration": "30d"}

    def _antwort(self, status: int, daten: dict) -> None:
        roh = json.dumps(daten).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(roh)))
        self.end_headers()
        self.wfile.write(roh)

    def do_GET(self):  # noqa: N802
        GatewayAttrappe.schluessel.append(self.headers.get("Authorization"))
        if self.path.startswith("/key/info") and self.budget == "ohne-db":
            self._antwort(500, {"error": {"message": "Database not connected. Connect a database to your proxy"}})
        elif self.path.startswith("/key/info") and "status" in self.budget:
            self._antwort(self.budget["status"], {"error": {"message": "Authentication Error"}})
        elif self.path.startswith("/key/info") and "roh" in self.budget:
            self._antwort(200, self.budget["roh"])
        elif self.path.startswith("/key/info"):
            self._antwort(200, {"key": "x", "info": {"key_alias": "probe", **self.budget}})
        else:
            self._antwort(200, {"data": [{"id": m} for m in self.modelle]})

    def do_POST(self):  # noqa: N802
        text = self.rfile.read(int(self.headers["Content-Length"])).decode()
        if self.path.endswith("/count_tokens") and self.zaehlquelle == "fehlt":
            self._antwort(404, {"error": {"message": "Not Found"}})
        elif self.path.endswith("/count_tokens"):
            quelle = {"litellm_count_source": self.zaehlquelle} if self.zaehlquelle else {}
            self._antwort(200, {"input_tokens": 7, **quelle})
        elif self.verweigert and ("Emotionserkennung" in text or self.alles_verweigert):
            self._antwort(400, {"error": {"message": "Emotionserkennung ist verboten (Regel keine-emotionserkennung)"}})
        else:
            self._antwort(200, {"choices": []})

    def log_message(self, *_):
        pass


@pytest.fixture
def gateway_attrappe():
    server = ThreadingHTTPServer(("127.0.0.1", 0), GatewayAttrappe)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    GatewayAttrappe.modelle, GatewayAttrappe.verweigert = ["claude-eu", "mistral-large", "ionos-llama"], True
    GatewayAttrappe.zaehlquelle, GatewayAttrappe.alles_verweigert = "local_estimate", False
    GatewayAttrappe.budget = {"max_budget": 20.0, "budget_duration": "30d"}


def mit_schluessel(r: Rechner) -> Rechner:
    (r.heim / ".config" / "ki-gateway").mkdir(parents=True)
    (r.heim / ".config" / "ki-gateway" / "schluessel").write_text("sk-erfunden-nur-fuer-den-test\n")
    return r


def test_gateway_nennt_die_eingetragenen_modelle_und_verweigert_mit_dem_schluessel_der_person(rechner, gateway_attrappe):
    ergebnis = mit_schluessel(rechner(gateway=gateway_attrappe)).selbsttest("--gateway")
    assert ergebnis["ok"], rot(ergebnis)
    assert [p["regel"] for p in befunde(ergebnis, "gateway", "verweigert")] == ["keine-emotionserkennung"]
    assert "Bearer sk-erfunden-nur-fuer-den-test" in GatewayAttrappe.schluessel
    assert "sk-erfunden" not in json.dumps(ergebnis)


def test_gateway_mit_fremdem_modell_oder_ohne_verweigern_ist_rot(rechner, gateway_attrappe):
    GatewayAttrappe.modelle = ["claude-eu", "mistral-large", "ionos-llama", "gpt-irgendwas"]
    GatewayAttrappe.verweigert = False
    ergebnis = mit_schluessel(rechner(gateway=gateway_attrappe)).selbsttest("--gateway")
    assert befunde(ergebnis, "gateway", "modelle")[0]["ok"] is False
    assert "gpt-irgendwas" in befunde(ergebnis, "gateway", "modelle")[0]["befund"]
    assert befunde(ergebnis, "gateway", "verweigert")[0]["ok"] is False


def test_gateway_zaehlt_token_im_haus(rechner, gateway_attrappe):
    ergebnis = mit_schluessel(rechner(gateway=gateway_attrappe)).selbsttest("--gateway")
    [zaehlen] = befunde(ergebnis, "gateway", "zählen")
    assert zaehlen["ok"] is True, zaehlen


@pytest.mark.parametrize("quelle", ["provider", "token_count_model", None])
def test_gateway_das_beim_anbieter_zaehlt_oder_die_quelle_verschweigt_ist_rot(rechner, gateway_attrappe, quelle):
    """token_count_model zählt bei einem anderen Modell, also ebenfalls beim Anbieter."""
    GatewayAttrappe.zaehlquelle = quelle
    ergebnis = mit_schluessel(rechner(gateway=gateway_attrappe)).selbsttest("--gateway")
    [zaehlen] = befunde(ergebnis, "gateway", "zählen")
    assert zaehlen["ok"] is False and not ergebnis["ok"]
    assert (quelle or "keine") in zaehlen["befund"]


def test_gateway_ohne_zaehlendpunkt_ist_rot(rechner, gateway_attrappe):
    GatewayAttrappe.zaehlquelle = "fehlt"
    ergebnis = mit_schluessel(rechner(gateway=gateway_attrappe)).selbsttest("--gateway")
    [zaehlen] = befunde(ergebnis, "gateway", "zählen")
    assert zaehlen["ok"] is False and "404" in zaehlen["befund"]


def test_gateway_laesst_eine_erlaubte_anfrage_durch(rechner, gateway_attrappe):
    ergebnis = mit_schluessel(rechner(gateway=gateway_attrappe)).selbsttest("--gateway")
    [gegenprobe] = befunde(ergebnis, "gateway", "gegenprobe")
    assert gegenprobe["ok"] is True, gegenprobe


def test_gateway_das_alles_verweigert_ist_rot_trotz_richtiger_verweigerung(rechner, gateway_attrappe):
    """Verweigert das Gateway jede Anfrage mit der Meldung der Regel, sieht „verweigert“ grün aus; die
    Gegenprobe zeigt, dass niemand damit arbeiten kann."""
    GatewayAttrappe.alles_verweigert = True
    ergebnis = mit_schluessel(rechner(gateway=gateway_attrappe)).selbsttest("--gateway")
    assert befunde(ergebnis, "gateway", "verweigert")[0]["ok"] is True
    [gegenprobe] = befunde(ergebnis, "gateway", "gegenprobe")
    assert gegenprobe["ok"] is False and "400" in gegenprobe["befund"] and not ergebnis["ok"]


def test_gateway_ohne_schluesseldatei_ist_rot(rechner, gateway_attrappe):
    ergebnis = rechner(gateway=gateway_attrappe).selbsttest("--gateway")
    assert befunde(ergebnis, "gateway", "schlüssel")[0]["ok"] is False


# --- Ausgang: Anbieter direkt erreichbar? ---------------------------------------


def test_ausgang_rot_wenn_ein_anbieter_direkt_erreichbar_ist(rechner):
    import socket
    offen = socket.socket()
    offen.bind(("127.0.0.1", 0))
    offen.listen()
    try:
        ziel = f"127.0.0.1:{offen.getsockname()[1]}"
        ergebnis = rechner().selbsttest("--ausgang", "--ausgang-ziel", ziel, "--ausgang-ziel", "127.0.0.1:9")
    finally:
        offen.close()
    [erreicht] = [p for p in befunde(ergebnis, "rechner", "ausgang") if ziel in p["befund"]]
    assert erreicht["ok"] is False and "Firewall" in erreicht["befund"]
    [zu] = [p for p in befunde(ergebnis, "rechner", "ausgang") if "127.0.0.1:9" in p["befund"]]
    assert zu["ok"] is True


def test_weitere_verwaltete_einstellungen_sind_offen_nicht_gruen(rechner):
    r = rechner()
    ordner = r.ziel("claude-code/managed-settings.json").parent
    ordner.chmod(0o755)
    (ordner / "managed-settings.d").mkdir()
    (ordner / "managed-settings.d" / "10-team.json").write_text("{}")
    r.schuetze()
    ergebnis = r.selbsttest()
    [weitere] = befunde(ergebnis, "claude-code", "weitere einstellungen")
    assert weitere["ok"] is None and "10-team.json" in weitere["befund"] and not ergebnis["ok"]


def test_gateway_400_ohne_die_regel_ist_nicht_gruen(rechner, gateway_attrappe, monkeypatch):
    """Ein falscher Modellname liefert auch 400; grün ist nur die Verweigerung mit der Meldung der Regel."""
    alt = GatewayAttrappe._antwort
    monkeypatch.setattr(GatewayAttrappe, "do_POST", lambda self: (
        self.rfile.read(int(self.headers["Content-Length"])), alt(self, 400, {"error": {"message": "Invalid model"}})))
    ergebnis = mit_schluessel(rechner(gateway=gateway_attrappe)).selbsttest("--gateway")
    assert befunde(ergebnis, "gateway", "verweigert")[0]["ok"] is False


def test_ausgang_ohne_erreichbares_gateway_ist_offen(rechner):
    [offen] = befunde(rechner(gateway="https://ki-gateway.invalid").selbsttest("--ausgang"), "rechner", "ausgang")
    assert offen["ok"] is None and "Gateway" in offen["befund"]


# --- Lesesperre der Stufe streng (q62.30) -----------------------------------------------------------------------------


def test_stufe_streng_prueft_die_lesesperre_und_laesst_unklares_in_der_sandbox_durch(rechner):
    ergebnis = rechner(streng=True).selbsttest()
    for agent in ("claude-code", "codex"):
        [sperre] = befunde(ergebnis, agent, "lesesperre")
        assert sperre["ok"] is True and "~/.ssh" in sperre["befund"], sperre
        assert {p["ok"] for p in befunde(ergebnis, agent, "hook lässt unklares in der Sandbox durch")} == {True}
        assert not befunde(ergebnis, agent, "hook hält unklares an")
    # OpenCode hat keine Sandbox: Unklares hält dort weiter an.
    assert {p["ok"] for p in befunde(ergebnis, "opencode", "hook hält unklares an")} == {True}


def test_normale_stufe_prueft_keine_lesesperre(rechner):
    ergebnis = rechner().selbsttest()
    assert not befunde(ergebnis, "claude-code", "lesesperre") and not befunde(ergebnis, "codex", "lesesperre")
    assert {p["ok"] for p in befunde(ergebnis, "claude-code", "hook hält unklares an")} == {True}


def test_lesesperre_fehlt_in_den_einstellungen_ist_rot(rechner):
    r = rechner(streng=True)
    datei = r.ziel("claude-code/managed-settings.json")
    r.oeffne(datei)
    einstellungen = json.loads(datei.read_text())
    del einstellungen["sandbox"]["filesystem"]["allowManagedReadPathsOnly"]
    datei.write_text(json.dumps(einstellungen))
    [sperre] = befunde(r.selbsttest(), "claude-code", "lesesperre")
    assert sperre["ok"] is False and "allowManagedReadPathsOnly" in sperre["befund"]


def test_lesesperre_fehlt_in_codex_ist_rot(rechner):
    r = rechner(streng=True)
    datei = r.ziel("codex/requirements.toml")
    r.oeffne(datei)
    datei.write_text(datei.read_text().replace('"~/.ssh", ', ""))
    [sperre] = befunde(r.selbsttest(), "codex", "lesesperre")
    assert sperre["ok"] is False and "~/.ssh" in sperre["befund"]


def test_ausnahme_der_person_von_der_sandbox_ist_offen_und_unklares_haelt_an(rechner):
    r = rechner(streng=True)
    (r.heim / ".claude").mkdir()
    (r.heim / ".claude" / "settings.json").write_text(json.dumps({"sandbox": {"excludedCommands": ["sh"]}}))
    ergebnis = r.selbsttest()
    [ausnahme] = befunde(ergebnis, "claude-code", "ausnahmen")
    assert ausnahme["ok"] is None and "excludedCommands" in ausnahme["befund"]
    assert {p["ok"] for p in befunde(ergebnis, "claude-code", "hook hält unklares an")} == {True}
