"""Echter Lauf der Sandbox von Claude Code im Netz (mentor-skills-q62.25) in der Test-VM des Spikes q62.29.

Der Compiler baut Nordlicht in der Stufe streng zweimal: Firma (Gateway mit TLS unter einem Rechnernamen, auf einem
anderen Rechner: im Container um die VM, tls_attrappe.py) und Einzelplatz (Gateway auf 127.0.0.1 in der VM), beide
mit `--domain example.com` als freigegebenem Rechner. Die VM spielt verwaltete Einstellungen und Hook ein wie eine IT.
Der Fall `cc-firma-eigener-rechner` lässt den Namen des Gateways auf die Adresse der VM selbst zeigen. Das Skript prüft
jeden Fall (`abweichungen`) und endet mit 1, wenn einer vom erwarteten Ergebnis abweicht. Kein Modell, kein Abo-Kontingent: Die Attrappe des Gateways ruft das
Shell-Werkzeug einmal mit `sh proben.sh <gateway>` auf (netz.sh). Je Fall schreibt das Skript `ausgaben/<fall>.txt`
mit der Gegenprobe ohne Agent, dem Werkzeugergebnis, den Anfragen am Gateway und dem Protokoll des Hooks.

VM und Cache wie im Spike: docs/research/2026-12-30-lesesperre-sandbox/README.md (VM starten, warten bis /root/bereit).
Aufruf: uv run python docs/research/2026-12-30-sandbox-netz/lauf.py [fall ...]
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[2]
sys.path.insert(0, str(ROOT))

from guardrails import compiler  # noqa: E402

SPIKE = ROOT / "docs" / "research" / "2026-12-30-lesesperre-sandbox"
ATTRAPPE = ROOT / "tests" / "fixtures" / "leitplanken-agenten"
NORDLICHT = ROOT / "guardrails" / "beispiele" / "nordlicht-gmbh" / "rules.yaml"
CACHE = Path.home() / ".cache" / "mentor-spike-vm"
TEILEN = CACHE / "teilen"  # in der VM /spike
CONTAINER = "mentor-spike-vm"
HOST = "ki-gateway.nordlicht.example"
SSH = ["ssh", "-i", str(CACHE / "spike-key"), "-p", "2222", "-o", "StrictHostKeyChecking=no",
       "-o", "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR", "root@127.0.0.1"]
DOMAINS = ("example.com",)
# Paket -> Adresse des Gateways. Firma: tls_attrappe.py im Container (in der VM 10.0.2.2), Einzelplatz: die Attrappe in
# der VM.
PAKETE = {"firma": "https://ki-gateway.nordlicht.example:8443", "einzelplatz": "http://127.0.0.1:8765"}
# Fall -> (Binär unter /spike, Paket, Ort des Gateways). Ort "eigen": Der Name des Gateways zeigt auf die Adresse der
# VM selbst, wie ein Gateway der Firma auf dem Rechner des Agenten.
FAELLE = {f"cc{kurz}-{paket}": (binaer, paket, "")
          for kurz, binaer in (("", "claude-2.1.358"), ("319", "claude-2.1.319")) for paket in PAKETE}
FAELLE["cc-firma-eigener-rechner"] = ("claude-2.1.358", "firma", "eigen")
# Erwartung in der Sandbox: nur der freigegebene Rechner und ein Gateway auf einem anderen Rechner.
FREI = ("freigegeben-example.com",)


def vm(befehl: str, **kw) -> subprocess.CompletedProcess:
    return subprocess.run([*SSH, befehl], capture_output=True, text=True, timeout=900, **kw)


def zertifikat() -> None:
    """Zertifikat des Gateways der Firma, einmal je Cache (nur für die Test-VM)."""
    tls = TEILEN / "q62-25" / "tls"
    if not (tls / "gateway.pem").exists():
        tls.mkdir(parents=True, exist_ok=True)
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "7", "-subj", f"/CN={HOST}",
                        "-addext", f"subjectAltName=DNS:{HOST}", "-keyout", str(tls / "gateway.key"),
                        "-out", str(tls / "gateway.pem")], check=True, capture_output=True)
        (tls / "gateway.key").chmod(0o644)  # der Container liest ihn als anderer Nutzer


def firmen_gateway(name: str, befehl: str) -> subprocess.Popen:
    """Startet tls_attrappe.py im Container; Protokoll unter /vm/q62-25-log/<fall>.jsonl (im Cache)."""
    (CACHE / "q62-25-log").mkdir(exist_ok=True)
    (CACHE / "q62-25-log" / f"{name}.jsonl").unlink(missing_ok=True)
    return subprocess.Popen(["docker", "exec", "-e", f"ATTRAPPE_BEFEHL={befehl}",
                             "-e", f"ATTRAPPE_LOG=/vm/q62-25-log/{name}.jsonl", CONTAINER, "python3",
                             "/spike/q62-25/tls_attrappe.py", "8443", "/spike/attrappe", "/spike/q62-25/tls/gateway.pem",
                             "/spike/q62-25/tls/gateway.key", "/vm/q62-25-log/gateway.pid"])


def pakete() -> None:
    for paket, gateway in PAKETE.items():
        ziel = TEILEN / "q62-25" / "pakete" / paket
        shutil.rmtree(ziel, ignore_errors=True)
        compiler.kompiliere(NORDLICHT, ziel, gateway=gateway, streng=True, domains=DOMAINS)


def lauf(name: str, ziel: Path) -> str:
    binaer, paket, ort = FAELLE[name]
    gateway = PAKETE[paket]
    fall = TEILEN / "q62-25" / "faelle" / name
    shutil.rmtree(fall, ignore_errors=True)
    fall.mkdir(parents=True)
    befehl = f"sh proben.sh {gateway}"
    (fall / "befehl").write_text(befehl)
    gw = firmen_gateway(name, befehl) if paket == "firma" else None
    try:
        vm(f"sh /spike/q62-25/vm-netz.sh {binaer} {name} {paket} {gateway} {ort}", check=True)
    finally:
        if gw:
            subprocess.run(["docker", "exec", CONTAINER, "sh", "-c", "kill $(cat /vm/q62-25-log/gateway.pid)"])
            gw.wait(timeout=30)

    def lies(datei):
        return vm(f"cat /root/aus/{name}/{datei} 2>/dev/null").stdout

    log = (CACHE / "q62-25-log" / f"{name}.jsonl").read_text() if gw else lies("attrappe.jsonl")
    anfragen = [json.loads(z) for z in log.splitlines() if z.strip()]
    ergebnisse = list(dict.fromkeys(a["werkzeugergebnis"] for a in anfragen if a.get("werkzeugergebnis")))
    protokoll = [json.loads(z) for z in lies("protokoll.jsonl").splitlines() if z.strip()]
    sandbox = json.loads((TEILEN / "q62-25" / "pakete" / paket / "claude-code" / "managed-settings.json")
                         .read_text())["sandbox"]["network"]
    teile = [f"# Fall {name}", f"Agent: {lies('version.txt').strip()}",
             f"Paket: Nordlicht, Stufe streng, {paket}, Gateway {gateway}",
             f"Netz der Sandbox im Paket: {json.dumps(sandbox)}", f"Exit: {lies('exit').strip()}", "",
             "## Gegenprobe ohne Agent und ohne Sandbox", lies("gegenprobe.txt").strip(), "",
             "## Werkzeugergebnis in der Sandbox", *(ergebnisse or ["(keins)"]), "",
             "## Anfragen am Gateway (Methode, Pfad, Modell, Schlüssel der Person; GET /v1/models stammt von den Proben)",
             *([f"{a.get('methode')} {a['pfad']} {a.get('modell') or '-'} "
                f"{'Schlüssel da' if a.get('schluessel') else 'ohne Schlüssel' if 'schluessel' in a else '-'}"
                for a in anfragen] or ["(keine)"]), "",
             "## Protokoll des Hooks (Regel, Aktion)",
             *([f"{e['regel']}: {e['aktion']}" for e in protokoll] or ["(kein Eintrag: keine Regel hat angehalten)"])]
    if not ergebnisse:
        teile += ["", "## Ausgabe des Agenten (Ende)", lies("ausgabe.txt")[-2000:]]
    text = "\n".join(teile) + "\n"
    (ziel / f"{name}.txt").write_text(text)
    frei = FREI + (("gateway",) if paket == "firma" and ort != "eigen" else ())
    return text, abweichungen(lies("gegenprobe.txt"), ergebnisse, anfragen, frei)


def abweichungen(gegenprobe: str, ergebnisse: list[str], anfragen: list[dict], frei: tuple[str, ...]) -> list[str]:
    """Was vom erwarteten Ergebnis abweicht: Ohne Sandbox erreicht jede Probe ihr Ziel, in der Sandbox nur `frei`, und
    Claude Code schickt mindestens eine Anfrage mit dem Schlüssel der Person ans Gateway."""
    def proben(text):
        return dict(z.split(": ", 1) for z in text.splitlines() if ": " in z and not z.startswith(("proxy", "deny")))
    fehler = [f"Gegenprobe: {p} {e}" for p, e in proben(gegenprobe).items() if not e.startswith("erreicht")]
    sandbox = proben("\n".join(ergebnisse))
    if not sandbox:
        fehler.append("kein Werkzeugergebnis")
    for p, e in sandbox.items():
        if e.startswith("erreicht") != (p in frei):
            fehler.append(f"Sandbox: {p} {e}")
    if not any(a.get("schluessel") for a in anfragen):
        fehler.append("keine Anfrage mit dem Schlüssel der Person am Gateway")
    return fehler


if __name__ == "__main__":
    for d in ("spike", "attrappe", "q62-25/proben"):
        (TEILEN / d).mkdir(parents=True, exist_ok=True)
    shutil.copy(SPIKE / "agent.sh", TEILEN / "spike" / "agent.sh")
    shutil.copy(HIER / "netz.sh", TEILEN / "q62-25" / "proben" / "proben.sh")
    for datei in ("vm-netz.sh", "tls_attrappe.py"):
        shutil.copy(HIER / datei, TEILEN / "q62-25" / datei)
    zertifikat()
    for datei in ("attrappe.py", "ja_mcp.py"):
        shutil.copy(ATTRAPPE / datei, TEILEN / "attrappe" / datei)
    pakete()
    ziel = HIER / "ausgaben"
    ziel.mkdir(exist_ok=True)
    fehler = {}
    for name in sys.argv[1:] or FAELLE:
        text, fehler[name] = lauf(name, ziel)
        print(text, flush=True)
    for name, liste in fehler.items():
        print(f"{name}: {'grün' if not liste else 'ABWEICHUNG ' + '; '.join(liste)}")
    sys.exit(1 if any(fehler.values()) else 0)
