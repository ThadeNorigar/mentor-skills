"""IT-Kit für das Firmen-Gateway (mentor-skills-h9m.23).

Modellfrei: Die Tests lesen die Beispieldateien unter docs/it-kit/firmen-gateway/ und lassen
die Shell-Skripte mit Attrappen laufen. Kein Gateway läuft, kein Modell antwortet.
Quelle: docs/research/2026-12-22-it-kit-gateway.md.
"""

import fnmatch
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "docs" / "it-kit" / "firmen-gateway"
sys.path.insert(0, str(ROOT))

from guardrails import compiler  # noqa: E402
from guardrails.hook import kern  # noqa: E402

ANLEITUNG = KIT / "ANLEITUNG.md"
HOOK = KIT / "git" / "pre-commit"


def _beispiele() -> list[Path]:
    return sorted(p for p in KIT.rglob("*") if p.is_file() and p != ANLEITUNG)


def test_anleitung_nennt_jede_beispieldatei_und_keine_fehlende():
    text = ANLEITUNG.read_text("utf-8")
    dateien = {p.relative_to(KIT).as_posix() for p in _beispiele()}
    assert dateien, "Kit ohne Beispieldateien"
    for name in dateien:
        assert f"`{name}`" in text, f"Anleitung nennt {name} nicht"
    genannt = set(re.findall(r"`((?:[\w.-]+/)+[\w.-]+\.(?:ya?ml|json|toml|sh))`", text))
    assert genannt <= dateien, f"Anleitung nennt fehlende Dateien: {genannt - dateien}"


# --- Feste Versionen (Bead-Notiz 13.12.2026: kein latest- oder main-Tag) ---

WANDERNDE_TAGS = {"latest", "main", "main-latest", "main-stable", "stable", "lts", "nightly", "dev"}


def _fest_gepinnt(abbild: str) -> bool:
    """Fest ist ein Abbild mit Digest oder mit einem Tag, das eine Versionsnummer trägt
    und nicht wandert."""
    if "@sha256:" in abbild:
        return True
    name, _, tag = abbild.rpartition(":")
    if not name or "/" in tag:
        return False
    tag = tag.lower()
    if tag in WANDERNDE_TAGS or tag.startswith(("main-", "latest-", "nightly-")):
        return False
    return re.search(r"\d+\.\d+", tag) is not None


@pytest.mark.parametrize(
    "abbild",
    [
        "ghcr.io/berriai/litellm:main-latest",
        "ghcr.io/berriai/litellm:main-stable",
        "ghcr.io/berriai/litellm:lts",
        "ghcr.io/berriai/litellm",
        "postgres:latest",
        "postgres:16",
        "ghcr.io/berriai/litellm:main-v1.2.3",
    ],
)
def test_wandernde_oder_fehlende_tags_gelten_nicht_als_fest(abbild):
    assert not _fest_gepinnt(abbild)


def _compose() -> dict:
    return yaml.safe_load((KIT / "litellm" / "docker-compose.yml").read_text("utf-8"))


def test_jedes_abbild_im_compose_hat_ein_festes_tag():
    dienste = _compose()["services"]
    assert "ghcr.io/berriai/litellm" in {d["image"].rsplit(":", 1)[0] for d in dienste.values()}
    for name, dienst in dienste.items():
        assert _fest_gepinnt(dienst["image"]), f"{name}: {dienst['image']} ist nicht fest gepinnt"


def test_gitleaks_ist_im_pre_commit_fest_gepinnt():
    konfig = yaml.safe_load((KIT / "git" / ".pre-commit-config.yaml").read_text("utf-8"))
    (repo,) = [r for r in konfig["repos"] if r["repo"].endswith("gitleaks/gitleaks")]
    assert re.fullmatch(r"v\d+\.\d+\.\d+", repo["rev"]), repo["rev"]
    assert "gitleaks" in {h["id"] for h in repo["hooks"]}


# --- Budget und Protokoll ---


def _gateway() -> dict:
    return yaml.safe_load((KIT / "litellm" / "config.yaml").read_text("utf-8"))


def test_jeder_schluessel_hat_budget_und_obergrenze():
    s = _gateway()["litellm_settings"]
    vorgabe, grenze = s["default_key_generate_params"], s["upperbound_key_generate_params"]
    for teil in (vorgabe, grenze):
        assert teil["max_budget"] > 0 and teil["budget_duration"]
    assert vorgabe["max_budget"] <= grenze["max_budget"]
    modelle = {m["model_name"] for m in _gateway()["model_list"]}
    assert set(vorgabe["models"]) <= modelle


def test_protokoll_ohne_inhalt():
    assert _gateway()["litellm_settings"]["turn_off_message_logging"] is True


def _skript(name: str, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    umgebung = {"PATH": os.environ["PATH"], "HOME": os.environ.get("HOME", "/tmp")}
    umgebung.update(env or {})
    return subprocess.run(
        ["sh", str(KIT / name), *args], capture_output=True, text=True, env=umgebung, timeout=20
    )


def _attrappe(ordner: Path, name: str, inhalt: str) -> None:
    ordner.mkdir(parents=True, exist_ok=True)
    datei = ordner / name
    datei.write_text("#!/bin/sh\n" + inhalt, "utf-8")
    datei.chmod(0o755)


MEISTER = "meister-erfunden-nur-fuer-den-test"


def _gateway_attrappe(tmp_path: Path) -> dict:
    """curl als Attrappe: hält Befehlszeile, stdin und Auftrag fest und antwortet wie das Gateway."""
    attrappen = tmp_path / "bin"
    _attrappe(
        attrappen,
        "curl",
        'echo "$@" > "$PROTOKOLL.argv"; cat > "$PROTOKOLL.stdin"\n'
        'while [ $# -gt 0 ]; do case "$1" in -d) cp "${2#@}" "$PROTOKOLL.auftrag"; shift;; '
        '-o) ziel="$2"; shift;; esac; shift; done\n'
        'printf \'{"key": "sk-erfunden-nur-fuer-den-test"}\' > "$ziel"\n',
    )
    return {
        "PATH": f"{attrappen}:{os.environ['PATH']}",
        "LITELLM_MASTER_KEY": MEISTER,
        "PROTOKOLL": str(tmp_path / "curl"),
    }


def _auftrag(tmp_path: Path) -> dict:
    return json.loads((tmp_path / "curl.auftrag").read_text("utf-8"))


def test_schluessel_landet_nur_in_der_datei_und_der_hauptschluessel_nicht_in_der_befehlszeile(tmp_path):
    ausgabe = tmp_path / "schluessel"
    ausgabe.write_text("alt\n", "utf-8")
    ausgabe.chmod(0o644)
    lauf = _skript(
        "litellm/schluessel-anlegen.sh",
        "erika.muster",
        str(ausgabe),
        "15",
        "mistral-large",
        env=_gateway_attrappe(tmp_path),
    )
    assert lauf.returncode == 0, lauf.stderr
    assert ausgabe.read_text("utf-8").strip() == "sk-erfunden-nur-fuer-den-test"
    assert ausgabe.stat().st_mode & 0o077 == 0, "Schlüsseldatei für andere lesbar"
    assert "sk-erfunden" not in lauf.stdout + lauf.stderr
    assert MEISTER not in (tmp_path / "curl.argv").read_text("utf-8")
    assert MEISTER in (tmp_path / "curl.stdin").read_text("utf-8")
    assert _auftrag(tmp_path) == {
        "user_id": "erika.muster",
        "key_alias": "erika.muster",
        "max_budget": 15,
        "models": ["mistral-large"],
    }


def test_ohne_angaben_gelten_die_vorgaben_des_gateways(tmp_path):
    lauf = _skript(
        "litellm/schluessel-anlegen.sh", "erika.muster", str(tmp_path / "s"), env=_gateway_attrappe(tmp_path)
    )
    assert lauf.returncode == 0, lauf.stderr
    assert set(_auftrag(tmp_path)) == {"user_id", "key_alias"}


@pytest.mark.parametrize(
    "kennung,budget", [("erika muster", "15"), ('x", "max_budget": 9999, "y": "', "15"), ("erika", "1e9")]
)
def test_schluessel_skript_lehnt_unsaubere_eingaben_ab(tmp_path, kennung, budget):
    lauf = _skript(
        "litellm/schluessel-anlegen.sh",
        kennung,
        str(tmp_path / "schluessel"),
        budget,
        env=_gateway_attrappe(tmp_path),
    )
    assert lauf.returncode != 0
    assert not (tmp_path / "schluessel").exists()
    assert not (tmp_path / "curl.argv").exists(), "Auftrag ging trotz unsauberer Eingabe raus"


def test_schluessel_helfer_gibt_den_schluessel_und_meldet_eine_fehlende_datei(tmp_path):
    datei = tmp_path / "schluessel"
    datei.write_text("sk-erfunden\n", "utf-8")
    lauf = _skript("claude-code/ki-schluessel.sh", env={"KI_SCHLUESSEL_DATEI": str(datei)})
    assert (lauf.returncode, lauf.stdout) == (0, "sk-erfunden")
    fehlt = _skript("claude-code/ki-schluessel.sh", env={"KI_SCHLUESSEL_DATEI": str(tmp_path / "nein")})
    assert fehlt.returncode != 0 and fehlt.stdout == ""


# --- Keine Geheimnisse in den Beispieldateien ---


def _blaetter(wert, pfad=""):
    if isinstance(wert, dict):
        for k, v in wert.items():
            yield from _blaetter(v, f"{pfad}.{k}")
    elif isinstance(wert, list):
        for i, v in enumerate(wert):
            yield from _blaetter(v, f"{pfad}[{i}]")
    else:
        yield pfad, wert


GEHEIM = re.compile(r"(key|secret|password|token)", re.IGNORECASE)


def test_zugangsdaten_nur_als_verweis_auf_die_umgebung():
    for pfad, wert in _blaetter(_gateway()):
        if GEHEIM.search(pfad.rsplit(".", 1)[-1]) or "postgresql://" in str(wert):
            assert str(wert).startswith("os.environ/"), f"config.yaml {pfad}: kein Verweis"
    for pfad, wert in _blaetter(_compose()):
        if ".environment." in pfad and (GEHEIM.search(pfad) or "://" in str(wert)):
            assert "${" in str(wert) and ":?" in str(wert), f"docker-compose.yml {pfad}: fester Wert"


def test_kein_schluessel_im_kit():
    for p in [ANLEITUNG, *_beispiele()]:
        assert not re.search(r"\bsk-[A-Za-z0-9_-]{20,}", p.read_text("utf-8")), f"{p.name}: Schlüssel"


# --- Verwaltete Einstellungen mit Sperrliste ---


def _verwaltet() -> dict:
    return json.loads((KIT / "claude-code" / "managed-settings.json").read_text("utf-8"))


def test_fester_ausgang_ueber_das_gateway():
    v = _verwaltet()
    assert v["env"]["ANTHROPIC_BASE_URL"].startswith("https://")
    assert v["allowedProviders"] == ["customEndpoint"]
    assert v["apiKeyHelper"]


def test_claude_code_findet_sein_modell_im_gateway_und_im_schluessel():
    env = _verwaltet()["env"]
    modelle = {m["model_name"] for m in _gateway()["model_list"]}
    vorgabe = set(_gateway()["litellm_settings"]["default_key_generate_params"]["models"])
    for name in ("ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_HAIKU_MODEL"):
        assert env[name] in modelle and env[name] in vorgabe, name


def test_regeln_der_firma_nicht_abschaltbar():
    v = _verwaltet()
    assert v["permissions"]["disableBypassPermissionsMode"] == "disable"
    assert v["allowManagedHooksOnly"] is True
    assert v["allowManagedPermissionRulesOnly"] is True


# Bash-Sperren belegt test_sperrliste_trifft_gefaehrliche_varianten; hier die Pfade.
PFLICHT_SPERREN = [
    "Read(//**/.env)",
    "Read(~/.ssh/**)",
    "Read(~/.config/ki-gateway/**)",
    "Edit(//etc/claude-code/**)",
    "Edit(//Library/Application Support/ClaudeCode/**)",
    "Edit(//etc/git-hooks/**)",
]


def test_sperrliste_hat_die_pflichteintraege():
    deny = set(_verwaltet()["permissions"]["deny"])
    assert set(PFLICHT_SPERREN) <= deny, set(PFLICHT_SPERREN) - deny


def _gesperrt(befehl: str) -> bool:
    """Näherung an die Muster von Claude Code: `*` steht für beliebige Zeichen. Belegt nur, dass
    die Liste die Varianten abdeckt; wie Claude Code selbst vergleicht, prüft Abschnitt 6 der
    Anleitung am echten Rechner."""
    muster = [d[5:-1] for d in _verwaltet()["permissions"]["deny"] if d.startswith("Bash(")]
    return any(fnmatch.fnmatchcase(befehl, m) for m in muster)


GEFAEHRLICH = [
    "rm -rf build",
    "rm -fr build",
    "rm -r -f build",
    "rm -f -r build",
    "rm -Rf build",
    "rm build -rf",
    "git push --force origin main",
    "git push -f",
    "git push origin main --force-with-lease",
    "git push origin +main",
    "git commit -m test --no-verify",
    "git commit -n -m test",
    "git commit -an -m test",
    "git commit -anm test",
    "git commit -na -m test",
    "git commit -m test -an",
    "git commit -qn -m test",
    "git commit -vn -m test",
    "git commit -sn -m test",
    "git -c core.hooksPath=/dev/null commit -m test",
    "git config --local core.hooksPath .leer",
    "docker volume rm daten",
    "docker volume prune -f",
    "docker system prune --volumes",
    "docker compose down -v",
    "docker compose down --volumes",
    "docker compose down --remove-orphans -v",
    "/usr/local/bin/ki-schluessel",
    "KI_SCHLUESSEL_DATEI=/tmp/x ki-schluessel",
]
HARMLOS = ["rm alt.txt", "git push", "git push origin main", "git commit -m test", "docker compose down",
           "git commit -am 'Plan anpassen'", "git commit -a -m 'Scan neu'", "git commit -m 'Version 2' -s",
           "git commit --amend -m 'Notiz'"]


@pytest.mark.parametrize("befehl", GEFAEHRLICH)
def test_sperrliste_trifft_gefaehrliche_varianten(befehl):
    assert _gesperrt(befehl), befehl


# Kombinierte Kurzoptionen (Review qnb.29): `-n` hinter bis zu zwei Optionen ohne Wert, auch mit
# angehängtem `m`, vorn oder hinten im Befehl; dazu abgekürzte Langformen von `--no-verify`.
OHNE_WERT = "aqvse"
KOMBINIERT = [f"git commit -{''.join(v)}n -m test" for k in (1, 2) for v in itertools.product(OHNE_WERT, repeat=k)]
KOMBINIERT += ["git commit -avnm test", "git commit -m test -qan", "git commit --no-verif -m test",
               "git commit -m test --no-v"]


@pytest.mark.parametrize("befehl", KOMBINIERT)
def test_sperrliste_trifft_kombinierte_kurzoptionen(befehl):
    assert _gesperrt(befehl), befehl


@pytest.mark.parametrize("befehl", HARMLOS)
def test_sperrliste_laesst_alltaegliches_durch(befehl):
    assert not _gesperrt(befehl), befehl


def test_keine_erlaubnis_hebt_eine_sperre_auf():
    rechte = _verwaltet()["permissions"]
    assert not set(rechte.get("allow", [])) & set(rechte["deny"])


# --- Secret-Prüfung vor Commits ---


def test_gitleaks_erweitert_die_standardregeln():
    konfig = tomllib.loads((KIT / "git" / ".gitleaks.toml").read_text("utf-8"))
    assert konfig["extend"]["useDefault"] is True


def _git_repo(ordner: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(ordner)], check=True)
    return ordner


def _hook(repo: Path, pfad: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["sh", str(HOOK)], cwd=repo, capture_output=True, text=True, env={"PATH": pfad}, timeout=20
    )


def _pfad_ohne_gitleaks(tmp_path: Path) -> str:
    """Nur git und die Grundbefehle, damit ein echtes gitleaks auf dem Rechner nicht mitspielt."""
    bin_ = tmp_path / "nur-git"
    bin_.mkdir()
    for name in ["git", "sh"]:
        quelle = subprocess.run(["sh", "-c", f"command -v {name}"], capture_output=True, text=True)
        (bin_ / name).symlink_to(quelle.stdout.strip())
    return str(bin_)


def test_hook_sperrt_den_commit_ohne_gitleaks(tmp_path):
    lauf = _hook(_git_repo(tmp_path / "repo"), _pfad_ohne_gitleaks(tmp_path))
    assert lauf.returncode != 0 and "gitleaks fehlt" in lauf.stderr


def test_hook_sperrt_bei_treffer_und_laesst_sauberes_durch(tmp_path):
    repo = _git_repo(tmp_path / "repo")
    basis = _pfad_ohne_gitleaks(tmp_path)
    aufruf = tmp_path / "aufruf"
    treffer, sauber = tmp_path / "treffer", tmp_path / "sauber"
    _attrappe(treffer, "gitleaks", f'echo "$@" > {aufruf}\nexit 1\n')
    _attrappe(sauber, "gitleaks", "exit 0\n")
    gesperrt = _hook(repo, f"{treffer}:{basis}")
    assert gesperrt.returncode != 0
    assert "--staged" in aufruf.read_text("utf-8") and "--redact" in aufruf.read_text("utf-8")
    assert _hook(repo, f"{sauber}:{basis}").returncode == 0


def test_hook_laesst_den_eigenen_hook_des_repos_weiterlaufen(tmp_path):
    repo = _git_repo(tmp_path / "repo")
    basis = _pfad_ohne_gitleaks(tmp_path)
    _attrappe(tmp_path / "sauber", "gitleaks", "exit 0\n")
    _attrappe(repo / ".git" / "hooks", "pre-commit", "exit 3\n")
    assert _hook(repo, f"{tmp_path / 'sauber'}:{basis}").returncode == 3


def test_hook_findet_den_eigenen_hook_auch_aus_einem_worktree(tmp_path):
    repo = _git_repo(tmp_path / "repo")
    git = ["git", "-C", str(repo), "-c", "user.name=Test", "-c", "user.email=test@example.invalid"]
    subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "start"], check=True)
    subprocess.run([*git, "worktree", "add", "-q", str(tmp_path / "wt")], check=True)
    _attrappe(tmp_path / "sauber", "gitleaks", "exit 0\n")
    _attrappe(repo / ".git" / "hooks", "pre-commit", "exit 3\n")
    assert _hook(tmp_path / "wt", f"{tmp_path / 'sauber'}:{_pfad_ohne_gitleaks(tmp_path)}").returncode == 3


@pytest.mark.skipif(shutil.which("gitleaks") is None, reason="gitleaks nicht installiert")
def test_eigene_gitleaks_regel_findet_einen_bekannten_treffer(tmp_path):
    """Ein Scanner zählt erst, wenn er einen bekannten Treffer findet (CLAUDE.md, Secret Scanning)."""
    probe = tmp_path / "probe"
    probe.mkdir()
    (probe / "notiz.txt").write_text("schluessel = sk-" + "Q7x" * 10 + "\n", "utf-8")
    lauf = subprocess.run(
        ["gitleaks", "dir", str(probe), "-c", str(KIT / "git" / ".gitleaks.toml"), "--redact", "-v",
         "--no-banner"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert lauf.returncode != 0
    assert "firmen-gateway-schluessel" in lauf.stdout + lauf.stderr


def test_skripte_sind_ausfuehrbar():
    for name in ["litellm/schluessel-anlegen.sh", "claude-code/ki-schluessel.sh", "git/pre-commit"]:
        assert (KIT / name).stat().st_mode & 0o111, f"{name} nicht ausführbar"


# --- Keine Interna fremder Firmen: nur Beispieladressen ---


def test_nur_beispieladressen():
    # Dazu die öffentliche EU-Adresse eines Anbieters (plans.md), keine Adresse einer Firma.
    erlaubt = {"ki-gateway.firma.example", "127.0.0.1", "github.com", "api.eu.mistral.ai"}
    for p in [ANLEITUNG, *_beispiele()]:
        for host in re.findall(r"https?://([\w.-]+)", p.read_text("utf-8")):
            assert host in erlaubt, f"{p.name}: {host}"


# --- OpenCode und Codex kommen aus dem Compiler der Leitplanken (q62.8) ---


def test_opencode_und_codex_aus_dem_regelpaket_statt_von_hand():
    """Das Kit pflegt für OpenCode und Codex keine eigenen Dateien; die Anleitung verweist auf das
    Regelpaket. Abbau aus q62.8: der Satz „keine verwalteten Einstellungen“ ist weg."""
    text = ANLEITUNG.read_text("utf-8")
    assert "keine verwalteten Einstellungen" not in text
    assert "python -m guardrails.compiler" in text and "--gateway" in text
    for ziel in ("/etc/opencode/opencode.json", "/etc/opencode/leitplanken/", "/etc/codex/requirements.toml"):
        assert f"`{ziel}`" in text, ziel
    assert not [p for p in _beispiele() if p.parts[len(KIT.parts)] in ("opencode", "codex")]


# --- Eine Datei für Claude Code: Gateway und Hook der Leitplanken zusammen (mentor-skills-qnb.29) ---


def test_kit_datei_bindet_den_hook_der_leitplanken():
    """`allowManagedHooksOnly` ohne Hook schaltete jeden Hook ab, auch den der Leitplanken. Die
    Kit-Datei bindet ihn wie das Regelpaket (Befehl, Ort), für jedes Werkzeug, das der Kern prüft."""
    eintraege = _verwaltet()["hooks"]["PreToolUse"]
    befehl = f'python3 "{compiler.INSTALLPFAD}/claude_code.py"'
    gebunden = {w for e in eintraege if any(h["command"] == befehl for h in e["hooks"]) for w in e["matcher"].split("|")}
    assert {w for p in kern.PRUEFUNGEN.values() for w in p["werkzeuge"]} <= gebunden


def test_anleitung_nennt_eine_datei_fuer_claude_code():
    """Die Paketdatei trägt weder `apiKeyHelper` noch `ANTHROPIC_MODEL`; sie ersetzt die Kit-Datei
    nicht. Die Anleitung legt nur die Kit-Datei ab und übernimmt aus dem Paket den Hook-Ordner und
    die Sperren."""
    text = " ".join(ANLEITUNG.read_text("utf-8").split())
    assert "die gleichnamige Datei des Pakets nicht ablegen" in text
    assert "`permissions.deny`" in text and "in die Kit-Datei übernehmen" in text
    assert "`/etc/claude-code/mentor-skills-guardrails/`" in text
