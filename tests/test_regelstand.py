"""Regelstand beim Sitzungsstart (mentor-skills-q62.22, Spec Leitplanken Story 20).

Nähte: der Startbefehl, wie die verwalteten Einstellungen von Claude Code und Codex ihn nennen (mit einer
Attrappe des Gateways), das OpenCode-Plugin unter Node mit nachgebildetem Wirt, der Ausgang des Compilers
(Paketkennung im Hook und im Gateway) und die Auswertung für audit. Den echten Lauf der drei Agenten belegt
tests/test_adapter_docker.py. Formate: docs/research/2026-12-25-sessionstart-regelstand.md.
"""

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from guardrails import compiler  # noqa: E402

NORDLICHT = ROOT / "guardrails" / "beispiele" / "nordlicht-gmbh" / "rules.yaml"
GATEWAY = "https://ki-gateway.nordlicht.example"


def paket(tmp_path: Path, rules: Path = NORDLICHT, name: str = "paket", **kw) -> Path:
    kw.setdefault("gateway", GATEWAY)
    ziel = tmp_path / name
    compiler.kompiliere(rules, ziel, **kw)
    return ziel


def kennung(pk: Path) -> str:
    return json.loads((pk / "hook" / "selbsttest.json").read_text())["kennung"]


# --- Compiler: Paketkennung -------------------------------------------------------


def test_gateway_und_rechner_tragen_dieselbe_paketkennung(tmp_path):
    pk = paket(tmp_path)
    config = yaml.safe_load((pk / "gateway" / "config.yaml").read_text())
    im_gateway = {m["model_info"]["leitplanken_paket"] for m in config["model_list"]}
    assert len(kennung(pk)) == 16
    assert im_gateway == {kennung(pk)}


def test_paketkennung_bleibt_beim_gleichen_bau_und_aendert_sich_mit_den_regeln(tmp_path):
    erst, noch = paket(tmp_path, name="a"), paket(tmp_path, name="b")
    assert kennung(erst) == kennung(noch)
    regeln = yaml.safe_load(NORDLICHT.read_text())
    regeln["regeln"][0]["meldung"] += " Neu."
    geaendert = tmp_path / "rules.yaml"
    geaendert.write_text(yaml.safe_dump(regeln, allow_unicode=True))
    assert kennung(paket(tmp_path, geaendert, name="c")) != kennung(erst)
    assert kennung(paket(tmp_path, name="d", installpfad="/opt/anders")) != kennung(erst)



def test_regeltext_nennt_den_regelstand_beim_start_und_seine_grenzen(tmp_path):
    text = (paket(tmp_path) / "REGELN.md").read_text()
    abschnitt = text.split("## Regelstand", 1)[1].split("\n## ", 1)[0]
    assert "Sitzungsstart" in abschnitt and "sperrt nie" in abschnitt
    assert "codex exec" in abschnitt and "opencode run" in abschnitt  # dort nur über das Modell
    ohne = (paket(tmp_path, name="ohne", gateway=None) / "REGELN.md").read_text().split("## Regelstand", 1)[1]
    assert "Gateway" not in ohne.split("\n## ", 1)[0]

# --- Startbefehl, wie Claude Code und Codex ihn aufrufen ------------------------------

import socket  # noqa: E402
import subprocess  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import tomllib  # noqa: E402
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer  # noqa: E402

import pytest  # noqa: E402

from test_selbsttest import mit_schluessel, rechner  # noqa: E402,F401 - Probe-Rechner mit Paket an den Zielpfaden

ALT = "0123456789abcdef"
AGENTEN = ("claude-code", "codex")


class ModellInfo(BaseHTTPRequestHandler):
    """Gateway-Attrappe: /v1/model/info mit der Paketkennung in model_info, wie LiteLLM sie zeigt."""
    kennung: str | None = None
    warte = 0.0
    pfade: list[str] = []

    status = 200

    def do_GET(self):  # noqa: N802
        ModellInfo.pfade.append((self.path, self.headers.get("Authorization")))
        time.sleep(self.warte)
        if self.status != 200:
            self.send_error(self.status)
            return
        info = {compiler.KENNUNG_FELD: self.kennung} if self.kennung else {}
        roh = json.dumps({"data": [{"model_name": "claude-eu", "model_info": {"id": "x", **info}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(roh)))
        self.end_headers()
        self.wfile.write(roh)

    def log_message(self, *_):
        pass


@pytest.fixture
def gateway():
    server = ThreadingHTTPServer(("127.0.0.1", 0), ModellInfo)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    ModellInfo.kennung, ModellInfo.warte, ModellInfo.pfade, ModellInfo.status = None, 0.0, [], 200


def freier_port() -> str:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return f"http://127.0.0.1:{s.getsockname()[1]}"


def startbefehl(r, agent: str) -> tuple[str, dict]:
    """(Befehl, Eintrag) des SessionStart-Hooks aus der verwalteten Datei des Agenten."""
    if agent == "claude-code":
        konfig = json.loads(r.ziel("claude-code/managed-settings.json").read_text())
    else:
        konfig = tomllib.loads(r.ziel("codex/requirements.toml").read_text())
    (gruppe,) = konfig["hooks"]["SessionStart"]
    (eintrag,) = gruppe["hooks"]
    return eintrag["command"], {**gruppe, **eintrag}


def starte(r, agent: str, **env) -> dict:
    befehl, _ = startbefehl(r, agent)
    eingabe = {"session_id": "s1", "transcript_path": "/tmp/t.jsonl", "cwd": str(r.tmp),
               "hook_event_name": "SessionStart", "source": "startup", "model": "claude-eu"}
    beginn = time.monotonic()
    lauf = subprocess.run(["/bin/sh", "-c", f"{befehl} --wurzel '{r.wurzel}'"], input=json.dumps(eingabe),
                          capture_output=True, text=True, timeout=60,
                          env={"PATH": "/usr/bin:/bin", "HOME": str(r.heim), **env})
    assert lauf.returncode == 0, lauf.stderr  # melden, nie sperren
    ausgabe = json.loads(lauf.stdout) if lauf.stdout.strip() else None
    return {"ausgabe": ausgabe, "dauer": time.monotonic() - beginn, "stderr": lauf.stderr}


def protokoll(r) -> list[dict]:
    datei = r.tmp / "regelstand.jsonl"
    return [json.loads(z) for z in datei.read_text().splitlines()] if datei.exists() else []


def meldung(ergebnis: dict) -> str:
    return ergebnis["ausgabe"]["systemMessage"]


def kontext(ergebnis: dict) -> str | None:
    return (ergebnis["ausgabe"].get("hookSpecificOutput") or {}).get("additionalContext")


def test_startbefehl_meldet_nur_und_laeuft_bei_start_fortsetzung_und_clear(rechner, gateway):
    r = rechner(gateway=gateway)
    _, claude = startbefehl(r, "claude-code")
    assert claude["matcher"] == "startup|resume|clear" and "onFailure" not in claude and claude["timeout"] <= 15
    _, codex = startbefehl(r, "codex")
    # Codex verwirft mit onFailure = "block" den ersten Zug: hier ausdrücklich weiter.
    assert codex["matcher"] == "startup|resume|clear" and codex["onFailure"] == "continue" and codex["timeout"] <= 15


@pytest.mark.parametrize("agent", AGENTEN)
def test_aktueller_stand_meldet_nichts_und_protokolliert_aktuell(rechner, gateway, agent):
    r = mit_schluessel(rechner(gateway=gateway))
    ModellInfo.kennung = kennung(r.paket)
    ergebnis = starte(r, agent)
    assert ergebnis["ausgabe"] is None
    assert ModellInfo.pfade == [("/v1/model/info", "Bearer sk-erfunden-nur-fuer-den-test")]
    (eintrag,) = protokoll(r)
    assert (eintrag["agent"], eintrag["regelstand"], eintrag["kennung"]) == (agent, "aktuell", kennung(r.paket))
    assert "sk-erfunden" not in json.dumps(eintrag)


@pytest.mark.parametrize("agent", AGENTEN)
def test_veralteter_stand_meldet_der_person_und_dem_modell(rechner, gateway, agent):
    r = mit_schluessel(rechner(gateway=gateway))
    ModellInfo.kennung = ALT
    ergebnis = starte(r, agent)
    assert "veraltet" in meldung(ergebnis) and "IT" in meldung(ergebnis)
    assert "Gateway" in meldung(ergebnis)  # spielt die IT die Rechner zuerst ein, ist das Gateway der alte Teil
    assert ergebnis["ausgabe"]["hookSpecificOutput"]["hookEventName"] == "SessionStart"
    assert "veraltet" in kontext(ergebnis)
    assert "continue" not in ergebnis["ausgabe"]  # continue:false würde die Sitzung anhalten
    (eintrag,) = protokoll(r)
    assert (eintrag["regelstand"], eintrag["grund"]) == ("veraltet", "gateway")
    assert "sk-erfunden" not in json.dumps(ergebnis) + json.dumps(eintrag)


@pytest.mark.parametrize("agent", AGENTEN)
def test_veraenderte_datei_am_rechner_meldet_auch_bei_gleichem_gateway(rechner, gateway, agent):
    r = mit_schluessel(rechner(gateway=gateway))
    ModellInfo.kennung = kennung(r.paket)
    hook = r.hook / "regeln.json"
    r.oeffne(hook)
    hook.write_text(hook.read_text().replace("Force-Push", "Force-Pusch"))
    ergebnis = starte(r, agent)
    assert "regeln.json" in meldung(ergebnis) and "IT" in meldung(ergebnis)
    assert kontext(ergebnis)
    assert protokoll(r)[0]["grund"] == "dateien"


def test_fehlende_datei_des_eigenen_agenten_meldet_nur_dort(rechner, gateway):
    r = mit_schluessel(rechner(gateway=gateway))
    ModellInfo.kennung = kennung(r.paket)
    ziel = r.ziel("opencode/opencode.json")
    r.oeffne(ziel)
    ziel.unlink()
    assert starte(r, "claude-code")["ausgabe"] is None
    assert starte(r, "codex")["ausgabe"] is None


@pytest.mark.parametrize("agent", AGENTEN)
def test_gateway_nicht_erreichbar_gibt_einen_kurzen_hinweis_ohne_kontext(rechner, agent):
    r = mit_schluessel(rechner(gateway=freier_port()))
    ergebnis = starte(r, agent)
    assert "nicht geprüft" in meldung(ergebnis) and "Gateway" in meldung(ergebnis)
    assert kontext(ergebnis) is None
    assert (protokoll(r)[0]["regelstand"], protokoll(r)[0]["grund"]) == ("ungeprueft", "gateway-nicht-erreichbar")


@pytest.mark.parametrize("status", [401, 500])
def test_gateway_mit_fehler_ist_nicht_unerreichbar_sondern_nennt_den_fehler(rechner, gateway, status):
    r = mit_schluessel(rechner(gateway=gateway))
    ModellInfo.status = status
    ergebnis = starte(r, "claude-code")
    assert "nicht geprüft" in meldung(ergebnis) and str(status) in meldung(ergebnis)
    assert "nicht erreichbar" not in meldung(ergebnis) and kontext(ergebnis) is None
    assert protokoll(r)[0]["grund"] == f"gateway-antwortet-{status}"


def test_haengendes_gateway_haelt_den_start_hoechstens_kurz_auf(rechner, gateway):
    r = mit_schluessel(rechner(gateway=gateway))
    ModellInfo.kennung, ModellInfo.warte = kennung(r.paket), 10
    ergebnis = starte(r, "codex")
    assert ergebnis["dauer"] < 7
    assert "nicht geprüft" in meldung(ergebnis)


def test_ohne_schluessel_hinweis_nicht_geprueft(rechner, gateway):
    ergebnis = starte(rechner(gateway=gateway), "claude-code")
    assert "nicht geprüft" in meldung(ergebnis) and "Schlüssel" in meldung(ergebnis)
    assert not ModellInfo.pfade


def test_gateway_ohne_kennung_gilt_als_veraltet(rechner, gateway):
    r = mit_schluessel(rechner(gateway=gateway))
    ergebnis = starte(r, "claude-code")
    assert "veraltet" in meldung(ergebnis)


@pytest.mark.parametrize("agent", AGENTEN)
def test_paket_ohne_gateway_prueft_nur_offline_und_schweigt_wenn_aktuell(rechner, agent):
    r = rechner(gateway=None)
    assert starte(r, agent)["ausgabe"] is None
    assert (protokoll(r)[0]["regelstand"], protokoll(r)[0]["grund"]) == ("aktuell", "offline")
    ziel = r.ziel("claude-code/managed-settings.json" if agent == "claude-code" else "codex/requirements.toml")
    r.oeffne(ziel)
    ziel.write_text(ziel.read_text() + "\n")
    ergebnis = starte(r, agent)
    assert "Gateway" not in meldung(ergebnis) and "IT" in meldung(ergebnis)


def test_kaputtes_paket_meldet_und_sperrt_nicht(rechner, gateway):
    r = rechner(gateway=gateway)
    stand = r.hook / "selbsttest.json"
    r.oeffne(stand)
    stand.write_text("{kaputt")
    ergebnis = starte(r, "claude-code")
    assert "nicht prüfbar" in meldung(ergebnis) and "IT" in meldung(ergebnis)
    assert (protokoll(r)[0]["regelstand"], protokoll(r)[0]["grund"]) == ("ungeprueft", "fehler")


# --- OpenCode: Plugin unter Node ------------------------------------------------------

from test_adapter import node  # noqa: E402

# Nachbildung des Wirts von OpenCode 2.4.4: Server-Teil mit ctx.tool.hook und ctx.session.hook("context"),
# Oberflächen-Teil mit context.ui.toast.show. Ob OpenCode beides lädt, belegt der echte Lauf (Server-Teil) und
# docs/research/2026-12-25-sessionstart-regelstand.md (Oberfläche, nur aus dem Quellcode).
WIRT = """
const [server, tui] = process.argv.slice(2)
const haken = {}
const s = await import(server)
await s.default.setup({ tool: { hook: async (name, f) => { haken[name] = f } },
                        session: { hook: async (name, f) => { haken["session." + name] = f } } })
const ereignis = { system: [] }
await haken["session.context"](ereignis)
const zweite = { system: [] }
await haken["session.context"](zweite)
const toasts = []
const t = await import(tui)
await t.default.setup({ ui: { toast: { show: (x) => { toasts.push(x) } } } })
const ende = Date.now() + 8000
while (!toasts.length && Date.now() < ende) await new Promise((ok) => setTimeout(ok, 50))
console.log(JSON.stringify({ server_id: s.default.id, tui_id: t.default.id, werkzeug: "execute.before" in haken,
                             system: ereignis.system, zweite: zweite.system, toasts }))
"""


def opencode_lauf(r) -> dict:
    """Server- und Oberflächen-Teil aus /etc/opencode/leitplanken/ unter Node, mit --wurzel des Probe-Rechners."""
    ordner = r.tmp / "plugin"
    ordner.mkdir(exist_ok=True)
    for name in ("index.js", "tui.js"):
        text = r.ziel(f"opencode/leitplanken/{name}").read_text()
        (ordner / name).write_text(text.replace('"--agent", "opencode"',
                                                f'"--agent", "opencode", "--wurzel", "{r.wurzel}"'))
    (ordner / "wirt.mjs").write_text(WIRT)
    lauf = subprocess.run([node(), str(ordner / "wirt.mjs"), str(ordner / "index.js"), str(ordner / "tui.js")],
                          capture_output=True, text=True, timeout=60, env={"PATH": "/usr/bin:/bin", "HOME": str(r.heim)})
    assert lauf.returncode == 0, lauf.stderr
    return json.loads(lauf.stdout)


def test_opencode_aktueller_stand_kein_toast_kein_kontext(rechner, gateway):
    r = mit_schluessel(rechner(gateway=gateway))
    ModellInfo.kennung = kennung(r.paket)
    ergebnis = opencode_lauf(r)
    assert ergebnis["werkzeug"] and ergebnis["system"] == [] and ergebnis["toasts"] == []
    assert ergebnis["tui_id"] != ergebnis["server_id"]  # eigene id je Teil
    assert [(e["agent"], e["regelstand"]) for e in protokoll(r)] == [("opencode", "aktuell")]  # nur der Server-Teil


def test_opencode_veralteter_stand_toast_fuer_die_person_und_satz_fuer_das_modell(rechner, gateway):
    r = mit_schluessel(rechner(gateway=gateway))
    ModellInfo.kennung = ALT
    ergebnis = opencode_lauf(r)
    (toast,) = ergebnis["toasts"]
    assert toast["variant"] == "warning" and "veraltet" in toast["message"] and "IT" in toast["message"]
    assert [s["type"] for s in ergebnis["system"]] == ["text"] and "veraltet" in ergebnis["system"][0]["text"]
    assert ergebnis["zweite"] == []  # nur die erste Modellanfrage: sonst wiederholt das Modell die Warnung
    assert [e["regelstand"] for e in protokoll(r)] == ["veraltet"]


def test_opencode_gateway_nicht_erreichbar_toast_ohne_kontext(rechner):
    r = mit_schluessel(rechner(gateway=freier_port()))
    ergebnis = opencode_lauf(r)
    assert "nicht geprüft" in ergebnis["toasts"][0]["message"] and ergebnis["system"] == []


def test_opencode_ohne_python_laedt_das_plugin_und_sperrt_weiter(rechner, gateway):
    r = rechner(gateway=gateway, python="/gibt/es/nicht/python3")
    ergebnis = opencode_lauf(r)
    assert ergebnis["werkzeug"] and ergebnis["system"] == []
    assert "nicht prüfbar" in ergebnis["toasts"][0]["message"]
