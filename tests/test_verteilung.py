"""Verteilung je Agent (h9m.10): `npx skills add <repo> --list` findet jeden Skill genau einmal.

Braucht `npx` und Netz (lädt skills@SKILLS_CLI). Fehlt npx, wird übersprungen.
"""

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


def setup_body_start(root: Path) -> str:
    text = (root / "skills/base/setup/SKILL.md").read_text(encoding="utf-8")
    body = text.split("---", 2)[2]
    return body.strip().split("\n\n")[1]  # erster Absatz nach der Überschrift


def test_setup_folgt_nur_dem_befehl():
    """h9m.29: Codex fand setup/SKILL.md per Dateisuche und folgte ihr. Der erste Absatz hält das Modell an,
    wenn kein Befehl (`/setup`, `$setup`, `@setup`) und kein Rezept des Agenten den Skill gestartet hat."""
    absatz = setup_body_start(ROOT)
    for befehl in ("`/setup`", "`$setup`", "`@setup`"):
        assert befehl in absatz
    assert re.search(r"\bstop\b", absatz), absatz
    assert "search" in absatz
