"""Installation je Skillset (h9m.24): install/opencode.mjs und install/goose.mjs mit
optionalem Argument assistant oder coach, dazu die npx-Befehle im README.

Die Skript-Tests ersetzen `npx` durch ein Protokoll-Skript: geprüft wird, welche Skills das
Skript anfordert und was es in die Konfiguration schreibt, alles in einem Wegwerf-HOME.
Die npx-Tests am Ende installieren echt gegen den lokalen Stand (Netz für skills@1.10.1).
"""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKILLS_CLI = "skills@1.10.1"
# Nur die Einstiege der Installations-Sets: install/sets.mjs kennt assistant und coach. Leitplanken
# und Backoffice haben dort keinen Weg; die volle Liste aus ADR 0011 hält tests/test_einstiege_doku.py.
ENTRIES = {"setup", "assistant", "coach"}
SETS = ("assistant", "coach")


def set_skills(name: str) -> set[str]:
    folder = ROOT / "plugins" / f"mentor-skills-{name}" / "skills"
    return {p.parent.name for p in folder.glob("*/SKILL.md")}


ALL = set_skills("assistant") | set_skills("coach")
SET_ENTRIES = {"assistant": {"setup", "assistant"}, "coach": {"setup", "coach"}, None: ENTRIES}


def node() -> str:
    found = shutil.which("node") or shutil.which(
        "node", path=str(Path.home() / ".local/node-v22.23.5-linux-x64/bin"))
    if found is None:
        pytest.skip("node fehlt")
    return found


def run_script(script: str, home: Path, *args: str) -> tuple[subprocess.CompletedProcess, list]:
    """Startet install/<script>.mjs mit einem npx, das nur seine Argumente protokolliert."""
    bin_dir = home / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    log = home / "npx.log"
    fake = bin_dir / "npx"
    fake.write_text(
        "#!/usr/bin/env python3\nimport json, os, sys\n"
        "open(os.environ['NPX_LOG'], 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n",
        encoding="utf-8",
    )
    fake.chmod(0o755)
    env = {
        "HOME": str(home), "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "NPX_LOG": str(log), "XDG_CONFIG_HOME": str(home / ".config"),
    }
    result = subprocess.run([node(), str(ROOT / "install" / f"{script}.mjs"), *args],
                            capture_output=True, text=True, env=env, timeout=60)
    calls = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    return result, calls


def requested(call: list) -> set[str]:
    """Skill-Namen hinter -s bis zum nächsten Schalter."""
    after = call[call.index("-s") + 1:]
    return set(after[: next(i for i, a in enumerate(after) if a.startswith("-"))])


# --- OpenCode ---

def opencode_denied(home: Path) -> list[str]:
    config = json.loads((home / ".config/opencode/opencode.json").read_text())
    return [r["resource"] for r in config["permissions"]
            if r["action"] == "skill" and r["effect"] == "deny"]


@pytest.mark.parametrize("chosen", [*SETS, None])
def test_opencode_installs_set_and_denies_its_entries(tmp_path, chosen):
    result, calls = run_script("opencode", tmp_path, *([chosen] if chosen else []))
    assert result.returncode == 0, result.stderr
    assert len(calls) == 1
    assert requested(calls[0]) == (set_skills(chosen) if chosen else ALL)
    assert sorted(opencode_denied(tmp_path)) == sorted(SET_ENTRIES[chosen])


def test_opencode_second_set_keeps_first_sets_rules(tmp_path):
    run_script("opencode", tmp_path, "assistant")
    result, _ = run_script("opencode", tmp_path, "coach")
    assert result.returncode == 0, result.stderr
    assert sorted(opencode_denied(tmp_path)) == sorted(ENTRIES)


# --- Goose ---

def goose_commands(home: Path) -> list[str]:
    text = (home / ".config/goose/config.yaml").read_text()
    line = next(l for l in text.splitlines() if l.startswith("slash_commands:"))
    return [c["command"] for c in json.loads(line.removeprefix("slash_commands:"))]


@pytest.mark.parametrize("chosen", [*SETS, None])
def test_goose_installs_set_and_wires_its_entries(tmp_path, chosen):
    result, calls = run_script("goose", tmp_path, *([chosen] if chosen else []))
    assert result.returncode == 0, result.stderr
    assert len(calls) == 1
    assert requested(calls[0]) == (set_skills(chosen) if chosen else ALL) - ENTRIES
    assert sorted(goose_commands(tmp_path)) == sorted(SET_ENTRIES[chosen])
    recipes = {p.stem for p in (tmp_path / ".local/share/mentor-skills/goose").glob("*.yaml")}
    assert recipes == SET_ENTRIES[chosen]


def test_goose_second_set_keeps_first_sets_commands(tmp_path):
    run_script("goose", tmp_path, "assistant")
    result, _ = run_script("goose", tmp_path, "coach")
    assert result.returncode == 0, result.stderr
    assert sorted(goose_commands(tmp_path)) == sorted(ENTRIES)


# --- Fehlerfall ---

@pytest.mark.parametrize("script", ["opencode", "goose"])
def test_unknown_set_fails_without_installing(tmp_path, script):
    result, calls = run_script(script, tmp_path, "coatch")
    assert result.returncode != 0
    assert "coatch" in result.stderr and "assistant" in result.stderr and "coach" in result.stderr
    assert calls == []
    assert not (tmp_path / ".config").exists()


# --- README: npx-Befehle je Set ---

NPX_AGENTS = {"codex": ".agents/skills", "mistral-vibe": ".vibe/skills", "kiro-cli": ".kiro/skills"}


def readme_commands() -> dict[str, list[list[str]]]:
    lines = re.findall(r"^npx skills add ThadeNorigar/mentor-skills .*$",
                       (ROOT / "README.md").read_text(encoding="utf-8"), flags=re.M)
    found: dict[str, list[list[str]]] = {}
    for line in lines:
        words = line.split()
        found.setdefault(words[words.index("-a") + 1], []).append(words)
    return found


def classify(words: list[str]) -> str | None:
    names = requested(words)
    if names == {"'*'"}:
        return None
    matches = [s for s in SETS if names == set_skills(s)]
    assert len(matches) == 1, f"-s passt zu keinem Set: {sorted(names)}"
    return matches[0]


def test_readme_has_npx_command_per_set_and_agent():
    commands = readme_commands()
    assert set(commands) == set(NPX_AGENTS)
    for agent, lines in commands.items():
        assert sorted(map(str, map(classify, lines))) == ["None", "assistant", "coach"], agent


def test_readme_installs_everything_only_on_the_both_sets_path():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert text.count("-s '*'") == len(NPX_AGENTS)


@pytest.mark.parametrize("agent", list(NPX_AGENTS))
@pytest.mark.parametrize("chosen", SETS)
def test_npx_set_command_installs_only_that_set(tmp_path, agent, chosen):
    npx = shutil.which("npx")
    if npx is None:
        pytest.skip("npx fehlt")
    words = next(w for w in readme_commands()[agent] if classify(w) == chosen)
    args = [str(ROOT) if w == "ThadeNorigar/mentor-skills" else w for w in words[1:]]
    env = {**os.environ, "HOME": str(tmp_path), "NO_COLOR": "1", "DISABLE_TELEMETRY": "1"}
    result = subprocess.run([npx, "-y", SKILLS_CLI, *args[1:]], capture_output=True,
                            text=True, env=env, cwd=tmp_path, timeout=300)
    assert result.returncode == 0, result.stdout + result.stderr
    landed = {p.name for p in (tmp_path / NPX_AGENTS[agent]).iterdir()}
    assert landed == set_skills(chosen)
