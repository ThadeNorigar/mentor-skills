"""Installation je Skillset (h9m.24, alle vier Sets seit mentor-skills-vwt): install/opencode.mjs
und install/goose.mjs nehmen jede Kombination aus coach, assistant, guardrails und backoffice, ohne
Argument Coach und Assistent; dazu die npx-Befehle im README.

Die Skript-Tests ersetzen `npx` durch ein Protokoll-Skript: geprüft wird, welche Skills das
Skript anfordert und was es in die Konfiguration schreibt, alles in einem Wegwerf-HOME.
Die npx-Tests am Ende installieren echt gegen den lokalen Stand (Netz für skills@1.10.1), auch die
Skripte von Backoffice und Leitplanken (Kopien, scripts/skripte_spiegeln.py).
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
SKILLS_CLI = "skills@1.10.1"
SETS = ("assistant", "coach", "guardrails", "backoffice")
DEFAULT = ("assistant", "coach")  # ohne Argument, so steht es in alten Anleitungen
# Auswahlen für die Skript-Tests: jedes Set allein, ohne Argument, gemischte Paare, alle vier.
CHOICES = [(s,) for s in SETS] + [(), ("coach", "backoffice"), ("guardrails", "assistant"),
                                  ("backoffice", "guardrails", "coach"), SETS]


def set_skills(name: str) -> set[str]:
    """Ein Set bringt seinen Bereich und das Basis-Plugin, das es voraussetzt (5zh)."""
    return {p.parent.name for plugin in (f"mentor-skills-{name}", "mentor-skills-base")
            for p in (ROOT / "plugins" / plugin / "skills").glob("*/SKILL.md")}


def skills_of(chosen: tuple[str, ...]) -> set[str]:
    return set().union(*(set_skills(s) for s in chosen or DEFAULT))


def entries_of(chosen: tuple[str, ...]) -> set[str]:
    """Einstiege (ADR 0011): setup immer, dazu der Einstieg jedes gewählten Sets."""
    return {"setup", *(chosen or DEFAULT)}


ALL_ENTRIES = entries_of(SETS)


def test_each_set_has_its_entry_and_setup():
    for name in SETS:
        assert {"setup", name} <= set_skills(name), name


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


@pytest.mark.parametrize("chosen", CHOICES, ids=lambda c: "+".join(c) or "default")
def test_opencode_installs_sets_and_denies_their_entries(tmp_path, chosen):
    result, calls = run_script("opencode", tmp_path, *chosen)
    assert result.returncode == 0, result.stderr
    assert len(calls) == 1
    assert requested(calls[0]) == skills_of(chosen)
    assert sorted(opencode_denied(tmp_path)) == sorted(entries_of(chosen))


def test_opencode_later_sets_keep_earlier_sets_rules(tmp_path):
    run_script("opencode", tmp_path, "assistant")
    run_script("opencode", tmp_path, "backoffice", "coach")
    result, _ = run_script("opencode", tmp_path, "guardrails")
    assert result.returncode == 0, result.stderr
    assert sorted(opencode_denied(tmp_path)) == sorted(ALL_ENTRIES)


def test_opencode_same_set_twice_counts_once(tmp_path):
    result, calls = run_script("opencode", tmp_path, "coach", "coach")
    assert result.returncode == 0, result.stderr
    assert requested(calls[0]) == set_skills("coach")
    assert sorted(opencode_denied(tmp_path)) == ["coach", "setup"]


# --- Goose ---

def goose_commands(home: Path) -> list[str]:
    text = (home / ".config/goose/config.yaml").read_text()
    line = next(l for l in text.splitlines() if l.startswith("slash_commands:"))
    return [c["command"] for c in json.loads(line.removeprefix("slash_commands:"))]


@pytest.mark.parametrize("chosen", CHOICES, ids=lambda c: "+".join(c) or "default")
def test_goose_installs_sets_and_wires_their_entries(tmp_path, chosen):
    result, calls = run_script("goose", tmp_path, *chosen)
    assert result.returncode == 0, result.stderr
    assert len(calls) == 1
    assert requested(calls[0]) == skills_of(chosen) - entries_of(chosen)
    assert sorted(goose_commands(tmp_path)) == sorted(entries_of(chosen))
    recipes = {p.stem for p in (tmp_path / ".local/share/mentor-skills/goose").glob("*.yaml")}
    assert recipes == entries_of(chosen)


def test_goose_later_sets_keep_earlier_sets_commands(tmp_path):
    run_script("goose", tmp_path, "assistant")
    run_script("goose", tmp_path, "backoffice", "coach")
    result, _ = run_script("goose", tmp_path, "guardrails")
    assert result.returncode == 0, result.stderr
    assert sorted(goose_commands(tmp_path)) == sorted(ALL_ENTRIES)


def skill_description(name: str) -> str:
    """Beschreibung aus dem Kopf der SKILL.md, gelesen von PyYAML (unabhängig vom Skript)."""
    path = next((ROOT / "skills").glob(f"*/{name}/SKILL.md"))
    return yaml.safe_load(path.read_text(encoding="utf-8").split("---")[1])["description"]


def test_goose_recipes_carry_the_one_line_description(tmp_path):
    """Seit 0iw steht die Beschreibung auf einer Zeile, bei den Einstiegen in Anführungszeichen
    und mit „: “ im Text (3u7.1). Das Rezept muss genau diesen Text tragen."""
    result, _ = run_script("goose", tmp_path, *SETS)
    assert result.returncode == 0, result.stderr
    assert ": " in skill_description("setup")
    for name in ALL_ENTRIES:
        recipe = yaml.safe_load((tmp_path / f".local/share/mentor-skills/goose/{name}.yaml").read_text())
        assert recipe["description"] == skill_description(name), name


def run_head_value(heads: list[str]) -> subprocess.CompletedProcess:
    """Ruft headValue aus install/sets.mjs für jeden Kopf auf, Ergebnis als JSON-Liste."""
    code = ("import { readFileSync } from 'node:fs'; import { headValue } from " + json.dumps((ROOT / "install/sets.mjs").as_uri()) + ";"
            "const heads = JSON.parse(readFileSync(0, 'utf8'));"
            "process.stdout.write(JSON.stringify(heads.map((h) => headValue(h, 'description'))));")
    return subprocess.run([node(), "--input-type=module", "-e", code], input=json.dumps(heads),
                          capture_output=True, text=True, timeout=30)


def head_with(line: str) -> str:
    return f"---\nname: x\n{line}\n---\n\nText\n"


@pytest.mark.parametrize(("line", "value"), [
    ("description: Use when the team plans", "Use when the team plans"),
    ("description: Use when a---b changes", "Use when a---b changes"),
    ('description: "Start here: see what \\"done\\" means \\/ now"', 'Start here: see what "done" means / now'),
    ("description: 'It''s the check: weekly'", "It's the check: weekly"),
])
def test_head_value_reads_one_line_forms(line, value):
    assert yaml.safe_load(line)["description"] == value  # die Erwartung ist gültiges YAML
    result = run_head_value([head_with(line)])
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == [value]


def test_head_value_reads_every_skill_like_yaml():
    """Jede SKILL.md unter skills/, auch die ohne Anführungszeichen, ergibt den Wert von PyYAML."""
    paths = sorted((ROOT / "skills").glob("*/*/SKILL.md"))
    lines = [l for p in paths for l in p.read_text(encoding="utf-8").splitlines() if l.startswith("description:")]
    assert any(not l.removeprefix("description:").strip().startswith('"') for l in lines)
    result = run_head_value([p.read_text(encoding="utf-8") for p in paths])
    assert result.returncode == 0, result.stderr
    assert dict(zip(paths, json.loads(result.stdout))) == {p: skill_description(p.parent.name) for p in paths}


@pytest.mark.parametrize("line", [
    "description: >-\n  Use when the team plans", "description: |", "name_only: x",
    # gültiges YAML, das headValue anders lesen würde: lieber laut abbrechen als falsch lesen
    "description: Use when x # Notiz", "description: !!str Use when x", "description: &a Use when x",
    'description: "Use when x" # Notiz', 'description: "Use \\x41 when"', "description: 'Use when' # Notiz",
])
def test_head_value_rejects_what_it_cannot_read_exactly(line):
    result = run_head_value([head_with(line)])
    assert result.returncode != 0
    assert "(0iw)" in result.stderr
    assert "TypeError" not in result.stderr and "SyntaxError" not in result.stderr


# --- Fehlerfall ---

@pytest.mark.parametrize("script", ["opencode", "goose"])
@pytest.mark.parametrize("args", [("coatch",), ("coach", "backofice"), ("setup",), ("all",)])
def test_unknown_set_fails_without_installing(tmp_path, script, args):
    result, calls = run_script(script, tmp_path, *args)
    assert result.returncode == 2
    named = re.search(r'unknown skillset "([^"]*)"', result.stderr)
    assert named and named.group(1).split() == [a for a in args if a not in SETS]
    assert all(s in result.stderr for s in SETS)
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
    """Set eines npx-Befehls; None für `-s '*'` (alle vier)."""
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
        assert sorted(map(str, map(classify, lines))) == sorted(["None", *SETS]), agent


def test_readme_installs_everything_only_on_the_all_sets_path():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert text.count("-s '*'") == len(NPX_AGENTS)


def test_readme_names_all_four_sets_for_claude_and_the_scripts():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    for name in SETS:
        assert f"/plugin install mentor-skills-{name}@mentor-skills" in text, name
    for script in ("opencode", "goose"):
        lines = re.findall(rf"^node mentor-skills/install/{script}\.mjs(.*)$", text, flags=re.M)
        chosen = [tuple(line.split()) for line in lines]
        assert () in chosen, script  # ohne Argument wie in alten Anleitungen
        assert set().union(*map(set, chosen)) == set(SETS), script


def test_readme_no_longer_says_the_sets_lack_their_scripts():
    """Die Skripte kommen als Kopien an und laufen (test_npx_brings_the_scripts,
    test_installed_scripts_run, mentor-skills-ydk)."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "without their scripts" not in text
    for way in ("Codex", "OpenCode, OpenWork"):  # belegt durch test_installed_scripts_run
        row = next(l for l in text.splitlines() if l.startswith(f"| {way} |"))
        assert row.rstrip(" |").endswith("install and scripts tested (skills@1.10.1), model run untested"), way


def npx_install(tmp_path: Path, words: list[str]) -> subprocess.CompletedProcess:
    npx = shutil.which("npx") or shutil.which(
        "npx", path=str(Path.home() / ".local/node-v22.23.5-linux-x64/bin"))
    if npx is None:
        pytest.skip("npx fehlt")
    args = [str(ROOT) if w == "ThadeNorigar/mentor-skills" else w.strip("'") for w in words[1:]]
    env = {**os.environ, "HOME": str(tmp_path), "NO_COLOR": "1", "DISABLE_TELEMETRY": "1",
           "PATH": f"{Path(npx).parent}{os.pathsep}{os.environ['PATH']}"}
    result = subprocess.run([npx, "-y", SKILLS_CLI, *args[1:]], capture_output=True,
                            text=True, env=env, cwd=tmp_path, timeout=300)
    assert result.returncode == 0, result.stdout + result.stderr
    return result


@pytest.mark.parametrize("agent", list(NPX_AGENTS))
@pytest.mark.parametrize("chosen", SETS)
def test_npx_set_command_installs_only_that_set(tmp_path, agent, chosen):
    words = next(w for w in readme_commands()[agent] if classify(w) == chosen)
    npx_install(tmp_path, words)
    landed = {p.name for p in (tmp_path / NPX_AGENTS[agent]).iterdir()}
    assert landed == set_skills(chosen)


def test_npx_star_installs_exactly_the_four_sets(tmp_path):
    words = next(w for w in readme_commands()["codex"] if classify(w) is None)
    npx_install(tmp_path, words)
    landed = {p.name for p in (tmp_path / NPX_AGENTS["codex"]).iterdir()}
    assert landed == skills_of(SETS)


@pytest.mark.parametrize("chosen,skill", [("backoffice", "backoffice-quote"), ("guardrails", "rollout")])
def test_npx_brings_the_scripts(tmp_path, chosen, skill):
    """skills@1.10.1 übernimmt keine Symlinks; darum liegen die Skripte als Kopien in den Skills
    (scripts/skripte_spiegeln.py, mentor-skills-ydk). Sie kommen über npx vollständig an."""
    words = next(w for w in readme_commands()["codex"] if classify(w) == chosen)
    npx_install(tmp_path, words)
    source = ROOT / "skills" / chosen / skill / "scripts"
    target = tmp_path / NPX_AGENTS["codex"] / skill / "scripts"
    wanted = {p.relative_to(source) for p in source.rglob("*")
              if p.is_file() and "__pycache__" not in p.parts}
    assert {p.relative_to(target) for p in target.rglob("*") if p.is_file()} >= wanted
    assert all((target / p).read_bytes() == (source / p).read_bytes() for p in wanted)


def installed_by(way: str, tmp_path: Path) -> Path:
    """Echte Installation von Backoffice und Leitplanken; gibt den Skill-Ordner zurück."""
    if way == "codex":
        for chosen in ("backoffice", "guardrails"):
            npx_install(tmp_path, next(w for w in readme_commands()["codex"] if classify(w) == chosen))
        return tmp_path / NPX_AGENTS["codex"]
    npx = shutil.which("npx") or shutil.which(
        "npx", path=str(Path.home() / ".local/node-v22.23.5-linux-x64/bin"))
    if npx is None:
        pytest.skip("npx fehlt")
    env = {**os.environ, "HOME": str(tmp_path), "XDG_CONFIG_HOME": str(tmp_path / ".config"),
           "NO_COLOR": "1", "DISABLE_TELEMETRY": "1", "PATH": f"{Path(npx).parent}{os.pathsep}{os.environ['PATH']}"}
    result = subprocess.run([node(), str(ROOT / "install/opencode.mjs"), "backoffice", "guardrails"],
                            capture_output=True, text=True, env=env, cwd=tmp_path, timeout=300)
    assert result.returncode == 0, result.stdout + result.stderr
    return tmp_path / ".agents/skills"


@pytest.mark.parametrize("way", ["codex", "opencode"])
def test_installed_scripts_run(tmp_path, way):
    """Je Set ein Skript-Schritt aus der installierten Kopie (Akzeptanz mentor-skills-ydk)."""
    skills = installed_by(way, tmp_path)
    work = tmp_path / "arbeit"
    work.mkdir()
    env = {**os.environ, "HOME": str(tmp_path)}
    run = lambda *args, cwd=work: subprocess.run([sys.executable, *args], capture_output=True, text=True,  # noqa: E731
                                                 cwd=cwd, env=env, timeout=60)
    cases = run(str(skills / "backoffice-quote/scripts/vorgang.py"), "list")
    assert cases.returncode == 0 and json.loads(cases.stdout)["ok"] is True, cases.stdout + cases.stderr
    rules = run(str(skills / "rollout/scripts/check_rules.py"),
                str(ROOT / "guardrails/beispiele/nordlicht-gmbh/rules.yaml"))
    assert rules.returncode == 0 and json.loads(rules.stdout)["ok"] is True, rules.stdout + rules.stderr
    compiler = run("-m", "guardrails.compiler", "--help", cwd=skills / "team-rules/scripts")
    assert compiler.returncode == 0 and "usage" in compiler.stdout, compiler.stderr
