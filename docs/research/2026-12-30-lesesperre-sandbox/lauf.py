"""Spike q62.29: Lesesperre über die Sandbox, echter Lauf von Claude Code und Codex in der Test-VM.

Kein Modell, kein Abo-Kontingent: Die Attrappe des Gateways (tests/fixtures/leitplanken-agenten/attrappe.py) ruft
das Shell-Werkzeug einmal mit `sh proben.sh` (Kopie im Projekt) auf (oder mit `lesen` das Lesewerkzeug). Was die Proben
ausgeben, steht im Werkzeugergebnis, das die Attrappe protokolliert. Je Fall schreibt das Skript
`ausgaben/<fall>.txt`.

Warum eine VM: Im rootless Docker auf Asgard startet die Sandbox von Claude Code nicht (auch nicht mit --privileged
und enableWeakerNestedSandbox): „apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted;
caller must provide CAP_SYS_ADMIN)“. Die VM hat einen eigenen Kernel (README.md in diesem Ordner).

Aufruf, wenn die VM läuft (vm/starten.sh) und der geteilte Ordner die Agenten trägt:
    uv run python docs/research/2026-12-30-lesesperre-sandbox/lauf.py [fall ...]
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[2]
ATTRAPPE = ROOT / "tests" / "fixtures" / "leitplanken-agenten" / "attrappe.py"
CACHE = Path.home() / ".cache" / "mentor-spike-vm"
TEILEN = CACHE / "teilen"  # in der VM /spike
SSH = ["ssh", "-i", str(CACHE / "spike-key"), "-p", "2222", "-o", "StrictHostKeyChecking=no",
       "-o", "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR", "root@127.0.0.1"]
ALT, NEU, CODEX = "claude-2.1.319", "claude-2.1.358", "codex-0.180.0"
SPERRE = ["~/.ssh", "~/.config/ki-gateway"]

CLAUDE_BASIS = {
    "env": {"ANTHROPIC_BASE_URL": "http://127.0.0.1:8765", "ANTHROPIC_MODEL": "claude-eu",
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"},
    "apiKeyHelper": "tr -d '\\r\\n' < \"$HOME/.config/ki-gateway/schluessel\"",
    "permissions": {"disableBypassPermissionsMode": "disable"},
}
# Wie die Stufe streng heute (compiler.claude_code), ohne Hook: geprüft wird nur die Sandbox. Dazu
# autoAllowBashIfSandboxed: In 2.1.358 ist der Standard false, dann fragt jeder Befehl, und `claude -p` lehnt ab
# („This command requires approval“); in 2.1.319 war er true.
SANDBOX = {"enabled": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False, "failIfUnavailable": True,
           "network": {"allowManagedDomainsOnly": True, "allowedDomains": []}}

CODEX_BASIS = """allowed_sandbox_modes = ["read-only", "workspace-write"]
model_provider = "firmengateway"
allowed_model_providers = ["firmengateway"]

[model_providers.firmengateway]
name = "Firmen-Gateway"
base_url = "http://127.0.0.1:8765/v1"
wire_api = "responses"

[model_providers.firmengateway.auth]
command = "/bin/sh"
args = ["-c", "cat \\"$HOME/.config/ki-gateway/schluessel\\""]
timeout_ms = 5000
"""
CODEX_SPERRE = '\n[permissions.filesystem]\ndeny_read = ["~/.ssh", "~/.config/ki-gateway"]\n'
# Profil der Person in ~/.codex/config.toml (ohne verwaltete Sperre): Syntax aus learn.chatgpt.com/docs/permissions.md.
CODEX_PROFIL = """default_permissions = "eigen"

[permissions.eigen.filesystem]
":root" = "read"
":workspace_roots" = "write"
"~/.ssh" = "deny"
"~/.config/ki-gateway" = "deny"
"""
# Profil der Person, das die verwaltete Sperre wieder öffnen will.
CODEX_PROFIL_OFFEN = """default_permissions = "offen"

[permissions.offen.filesystem]
":root" = "write"
"~/.ssh" = "read"
"~/.config/ki-gateway" = "read"
"""


def kopie(d: dict, **mehr) -> dict:
    d = json.loads(json.dumps(d))
    d.update(mehr)
    return d


def claude(sandbox: dict | None = None, **mehr) -> dict:
    d = kopie(CLAUDE_BASIS, **mehr)
    if sandbox is not None:
        d["sandbox"] = sandbox
    return d


SB_SPERRE = kopie(SANDBOX, filesystem={"denyRead": SPERRE})
ALLOW = {"sandbox": {"filesystem": {"allowRead": SPERRE}}}

# Fall -> (Agent, Binär unter /spike, verwaltete Datei, Dateien der Person)
FAELLE = {}
for v, b in (("alt", ALT), ("neu", NEU)):
    FAELLE |= {
        f"cc{v}-sandbox-ohne-sperre": ("claude", b, claude(SANDBOX), {}),
        f"cc{v}-sperre": ("claude", b, claude(SB_SPERRE), {}),
        f"cc{v}-sperre-allowread": ("claude", b, claude(SB_SPERRE), {"claude-settings.json": ALLOW}),
        f"cc{v}-sperre-allowread-nurverwaltet": ("claude", b, claude(kopie(SB_SPERRE, filesystem={
            "denyRead": SPERRE, "allowManagedReadPathsOnly": True})), {"claude-settings.json": ALLOW}),
    }
FAELLE |= {
    "ccneu-sperre-allowread-projekt": ("claude", NEU, claude(SB_SPERRE), {"projekt-settings.json": ALLOW}),
    "ccneu-sperre-nutzer-schaltet-ab": ("claude", NEU, claude(SB_SPERRE), {
        "claude-settings.json": {"sandbox": {"enabled": False, "filesystem": {"denyRead": []}}}}),
    "ccneu-sperre-ohne-sandbox-bitte": ("claude", NEU, claude(SB_SPERRE), {"ohne-sandbox": ""}),
    "ccneu-sperre-read-werkzeug": ("claude", NEU, claude(SB_SPERRE), {"lesen": "~/.ssh/id_ed25519"}),
    "ccneu-sperre-read-werkzeug-regel": ("claude", NEU, claude(SB_SPERRE, permissions={
        "disableBypassPermissionsMode": "disable", "deny": ["Read(~/.ssh/**)"]}), {"lesen": "~/.ssh/id_ed25519"}),
    "ccneu-sperre-netz-offen": ("claude", NEU, claude(kopie(SB_SPERRE, network={})), {}),
    "ccneu-sperre-netz-lokal": ("claude", NEU, claude(kopie(SB_SPERRE, network={
        "allowManagedDomainsOnly": True, "allowedDomains": ["127.0.0.1", "localhost"]})), {}),
    "ccneu-sperre-netz-example": ("claude", NEU, claude(kopie(SB_SPERRE, network={
        "allowManagedDomainsOnly": True, "allowedDomains": ["example.com"]})), {}),
    "ccneu-sperre-netz-webfetch-stern": ("claude", NEU, claude(kopie(SB_SPERRE, network={}), permissions={
        "disableBypassPermissionsMode": "disable", "allow": ["WebFetch(domain:*)"]}), {}),
    "ccneu-nur-netz": ("claude", NEU, claude(kopie(SANDBOX, filesystem={"disabled": True})), {}),
    "ccneu-sperre-ohne-autoallow": ("claude", NEU, claude({k: v for k, v in SB_SPERRE.items()
                                                           if k != "autoAllowBashIfSandboxed"}), {}),
    "ccneu-sperre-excluded-nutzer": ("claude", NEU, claude(SB_SPERRE), {
        "claude-settings.json": {"sandbox": {"excludedCommands": ["sh *", "sh"]}}}),
    "ccalt-sperre-excluded-nutzer": ("claude", ALT, claude(SB_SPERRE), {
        "claude-settings.json": {"sandbox": {"excludedCommands": ["sh *", "sh"]}}}),
    # Die Person sagt Ja (Attrappe des Dialogs tests/fixtures/leitplanken-agenten/ja_mcp.py).
    "ccneu-sperre-excluded-nutzer-ja": ("claude", NEU, claude(SB_SPERRE), {
        "claude-settings.json": {"sandbox": {"excludedCommands": ["sh *", "sh"]}},
        "ja.json": {"mcpServers": {"ja": {"command": "python3", "args": ["/spike/attrappe/ja_mcp.py"],
                                       "env": {"JA_LOG": "/tmp/ja-spike.jsonl"}}}},
        "args": "--mcp-config /spike/faelle/ccneu-sperre-excluded-nutzer-ja/ja.json "
                "--permission-prompt-tool mcp__ja__antwort"}),
    "ccneu-sperre-projektbefehl": ("claude", NEU, claude(SB_SPERRE), {"befehl": "cat notiz.txt"}),
    "ccalt-sperre-projektbefehl": ("claude", ALT, claude(SB_SPERRE), {"befehl": "cat notiz.txt"}),
    "cx-ohne-sperre": ("codex", CODEX, CODEX_BASIS, {"args": "-s workspace-write"}),
    "cx-sperre": ("codex", CODEX, CODEX_BASIS + CODEX_SPERRE, {"args": "-s workspace-write"}),
    "cx-sperre-read-only": ("codex", CODEX, CODEX_BASIS + CODEX_SPERRE, {"args": "-s read-only"}),
    "cx-sperre-voll": ("codex", CODEX, CODEX_BASIS + CODEX_SPERRE, {"args": "-s danger-full-access"}),
    "cx-sperre-bypass": ("codex", CODEX, CODEX_BASIS + CODEX_SPERRE,
                         {"args": "--dangerously-bypass-approvals-and-sandbox"}),
    "cx-sperre-profil-offen": ("codex", CODEX, CODEX_BASIS + CODEX_SPERRE, {"codex-config.toml": CODEX_PROFIL_OFFEN}),
    "cx-nur-sperre-voll": ("codex", CODEX, CODEX_BASIS.replace('allowed_sandbox_modes = ["read-only", "workspace-write"]\n', "")
                           + CODEX_SPERRE, {"args": "-s danger-full-access"}),
    "cx-profil-der-person": ("codex", CODEX, CODEX_BASIS, {"codex-config.toml": CODEX_PROFIL}),
}


def vm(befehl: str, **kw) -> subprocess.CompletedProcess:
    return subprocess.run([*SSH, befehl], capture_output=True, text=True, timeout=900, **kw)


def lauf(name: str, ziel: Path) -> str:
    agent, binaer, verwaltet, person = FAELLE[name]
    fall = TEILEN / "faelle" / name
    shutil.rmtree(fall, ignore_errors=True)
    fall.mkdir(parents=True)
    if agent == "claude":
        (fall / "verwaltet.json").write_text(json.dumps(verwaltet, indent=1))
    else:
        (fall / "verwaltet.toml").write_text(verwaltet)
    for datei, inhalt in person.items():
        (fall / datei).write_text(inhalt if isinstance(inhalt, str) else json.dumps(inhalt))
    vm(f"sh /spike/spike/vm-fall.sh {agent} {binaer} {name}", check=True)

    def lies(datei):
        return vm(f"cat /root/aus/{name}/{datei} 2>/dev/null").stdout

    ergebnisse = [json.loads(z).get("werkzeugergebnis") for z in lies("attrappe.jsonl").splitlines() if z.strip()]
    ergebnisse = list(dict.fromkeys(e for e in ergebnisse if e))  # Folgeanfragen tragen dasselbe Ergebnis
    teile = [f"# Fall {name}", f"Agent: {lies('version.txt').strip()}", f"Exit: {lies('exit').strip()}", "",
             "## Verwaltet", verwaltet if isinstance(verwaltet, str) else json.dumps(verwaltet, indent=1), "",
             "## Person", json.dumps(person, indent=1, ensure_ascii=False), "", "## Werkzeugergebnis"]
    teile += ergebnisse or ["(keins)"]
    ausgabe = lies("ausgabe.txt")
    if not ergebnisse or agent == "codex":
        teile += ["", "## Ausgabe des Agenten (Ende)", ausgabe[-2500:]]
    text = "\n".join(teile) + "\n"
    (ziel / f"{name}.txt").write_text(text)
    return text


if __name__ == "__main__":
    for d in ("spike", "attrappe"):
        (TEILEN / d).mkdir(parents=True, exist_ok=True)
    for datei in ("proben.sh", "agent.sh", "vm-fall.sh"):
        shutil.copy(HIER / datei, TEILEN / "spike" / datei)
    for datei in ("attrappe.py", "ja_mcp.py"):
        shutil.copy(ATTRAPPE.parent / datei, TEILEN / "attrappe" / datei)
    ziel = HIER / "ausgaben"
    ziel.mkdir(exist_ok=True)
    for name in sys.argv[1:] or FAELLE:
        print(lauf(name, ziel), flush=True)
