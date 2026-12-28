"""Verteilung je Agent (h9m.10): `npx skills add <repo> --list` findet jeden Skill genau einmal.

Braucht `npx` und Netz (lädt skills@SKILLS_CLI). Fehlt npx, wird übersprungen.
"""

import json
import os
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKILLS_CLI = "skills@1.10.1"
ENTRIES = {"setup", "assistant", "coach"}


def expected_skills(root: Path) -> set[str]:
    return {p.parent.name for p in root.glob("skills/*/*/SKILL.md")}


def listed_skills(output: str) -> list[str]:
    # Jeder Skill steht als „│    <name>“ allein auf einer Zeile, die Beschreibung tiefer eingerückt.
    return re.findall(r"^│ {4}([a-z0-9-]+)\s*$", output, flags=re.M)


def run_list(root: Path, home: Path) -> str:
    npx = shutil.which("npx")
    if npx is None:
        pytest.skip("npx fehlt")
    env = {**os.environ, "HOME": str(home), "NO_COLOR": "1", "DISABLE_TELEMETRY": "1"}
    result = subprocess.run(
        [npx, "-y", SKILLS_CLI, "add", str(root), "--list"],
        capture_output=True, text=True, env=env, timeout=300,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_listed_skills_parser():
    out = "│    setup\n│\n│      Set up mentor-skills.\n│    check-in\n"
    assert listed_skills(out) == ["setup", "check-in"]


def test_npx_skills_lists_each_skill_once(tmp_path):
    names = listed_skills(run_list(ROOT, tmp_path))
    counts = Counter(names)
    assert {n: c for n, c in counts.items() if c != 1} == {}
    assert ENTRIES <= set(counts), f"Einstiege fehlen: {ENTRIES - set(counts)}"
    assert set(counts) == expected_skills(ROOT)


# 5zh: Claude Code sortiert doppelte Skills nur aus, wenn beide auf dieselbe Datei zeigen
# ("Skipping duplicate skill ... same file"). Von GitHub installiert, liegt jedes Plugin als
# eigene Kopie im Cache, die Symlinks sind aufgelöst. Der Test baut genau diese Form nach.

def claude_binary() -> str:
    found = shutil.which("claude")
    if found is None:
        pytest.skip("claude fehlt")
    return found


def copied_marketplace(root: Path, target: Path) -> Path:
    """Marketplace wie im Plugin-Cache nach einer Installation von GitHub: echte Kopien statt Symlinks."""
    shutil.copytree(root / ".claude-plugin", target / ".claude-plugin")
    shutil.copytree(root / "plugins", target / "plugins", symlinks=False)
    return target


def loaded_skills(claude: str, marketplace: Path, config: Path, only: list[str] | None = None) -> list[str]:
    """Installiert alle Plugins des Marketplace (oder nur `only`) und liest die Skill-Namen aus der Startmeldung.

    Ohne Anmeldung im eigenen CLAUDE_CONFIG_DIR: kein Modellaufruf, kein Kontingent.
    """
    config.mkdir()
    env = {**os.environ, "CLAUDE_CONFIG_DIR": str(config), "DISABLE_TELEMETRY": "1"}
    env.pop("ANTHROPIC_API_KEY", None)
    env.pop("CLAUDE_CODE_OAUTH_TOKEN", None)

    def run(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run([claude, *args], capture_output=True, text=True, env=env, cwd=config, timeout=120)

    added = run("plugin", "marketplace", "add", str(marketplace))
    assert added.returncode == 0, added.stdout + added.stderr
    names = only or [p["name"] for p in json.loads((marketplace / ".claude-plugin/marketplace.json").read_text())["plugins"]]
    for name in names:
        installed = run("plugin", "install", f"{name}@mentor-skills")
        assert installed.returncode == 0, installed.stdout + installed.stderr
    started = run("-p", "x", "--output-format", "stream-json", "--verbose", "--max-turns", "1")
    init = next(json.loads(l) for l in started.stdout.splitlines() if '"subtype":"init"' in l)
    return [s.split(":")[-1] for s in init["skills"] if s.startswith("mentor-skills-")]


def doubled(names: list[str]) -> dict[str, int]:
    return {n: c for n, c in Counter(names).items() if c != 1}


def base_skills(root: Path) -> set[str]:
    return {p.parent.name for p in root.glob("skills/base/*/SKILL.md")}


def test_claude_code_shows_each_skill_once_when_installed_from_github(tmp_path):
    names = loaded_skills(claude_binary(), copied_marketplace(ROOT, tmp_path / "markt"), tmp_path / "cfg")
    assert doubled(names) == {}
    assert set(names) == expected_skills(ROOT)


def test_one_set_brings_the_base_along(tmp_path):
    """Nur den Coach installiert: Claude Code holt mentor-skills-base als Abhängigkeit mit (5zh)."""
    names = loaded_skills(claude_binary(), copied_marketplace(ROOT, tmp_path / "markt"), tmp_path / "cfg",
                          only=["mentor-skills-coach"])
    assert doubled(names) == {}
    assert base_skills(ROOT) <= set(names), base_skills(ROOT) - set(names)
    assert "coach" in names


def windows_clone(root: Path, target: Path) -> Path:
    """Wie ein Klon unter Windows mit core.symlinks=false: jeder Symlink wird eine Textdatei mit seinem Ziel."""
    shutil.copytree(root / ".claude-plugin", target / ".claude-plugin")
    shutil.copytree(root / "plugins", target / "plugins", symlinks=True)
    for link in [p for p in (target / "plugins").rglob("*") if p.is_symlink()]:
        ziel = os.readlink(link)
        link.unlink()
        link.write_text(ziel, encoding="utf-8")
    return target


def test_claude_code_brings_every_skill_from_a_windows_clone(tmp_path):
    """1fu: Mit Symlinks kam aus so einem Klon kein einziger Skill an, die Installation meldete trotzdem Erfolg."""
    names = loaded_skills(claude_binary(), windows_clone(ROOT, tmp_path / "markt"), tmp_path / "cfg")
    assert doubled(names) == {}
    assert set(names) == expected_skills(ROOT)


def test_windows_clone_turns_links_into_text(tmp_path):
    """Fehlerfall: Der Nachbau macht aus einem Symlink wirklich eine Textdatei."""
    quelle = tmp_path / "quelle"
    (quelle / ".claude-plugin").mkdir(parents=True)
    (quelle / "plugins/p/skills").mkdir(parents=True)
    (quelle / "plugins/p/skills/a").symlink_to("../../../skills/x/a")
    klon = windows_clone(quelle, tmp_path / "klon")
    eintrag = klon / "plugins/p/skills/a"
    assert eintrag.is_file() and not eintrag.is_symlink()
    assert eintrag.read_text(encoding="utf-8") == "../../../skills/x/a"


def test_claude_code_check_catches_a_doubled_skill(tmp_path):
    markt = copied_marketplace(ROOT, tmp_path / "markt")
    coach = markt / "plugins/mentor-skills-coach/skills/coach"
    shutil.copytree(coach, markt / "plugins/mentor-skills-assistant/skills/coach")
    names = loaded_skills(claude_binary(), markt, tmp_path / "cfg")
    assert doubled(names).get("coach") == 2
