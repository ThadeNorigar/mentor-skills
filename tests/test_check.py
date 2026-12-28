"""Tests für die Prüfung ohne Modell (scripts/check.py).

Jeder Test baut ein kleines Repo in einem Temp-Ordner: erst ein gültiges Gerüst,
dann genau einen Verstoß. Die Skills hier sind Probe-Skills, keine echten.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check  # noqa: E402

PLUGINS = {"mentor-skills-assistant": "assistant", "mentor-skills-coach": "coach",
           "mentor-skills-guardrails": "guardrails", "mentor-skills-backoffice": "backoffice",
           "mentor-skills-base": "base"}
BASE_PLUGIN = "mentor-skills-base"


def plugins_for(area):
    """Plugins, in die ein Skill des Bereichs gehört: die Basis nur ins Basis-Plugin (5zh)."""
    return [plugin for plugin, own in PLUGINS.items() if own == area]


def write_skill(root, area, name, *, locked=False, body="Probe skill body.\n", extra_head=""):
    folder = root / "skills" / area / name
    folder.mkdir(parents=True)
    head = f"name: {name}\ndescription: Probe skill {name}. Use when testing.\n"
    if locked:
        head += "disable-model-invocation: true\n"
    head += extra_head
    (folder / "SKILL.md").write_text(f"---\n{head}---\n\n{body}", encoding="utf-8")
    if locked:
        (folder / "agents").mkdir()
        (folder / "agents" / "openai.yaml").write_text(
            "policy:\n  allow_implicit_invocation: false\n", encoding="utf-8"
        )
    return folder


def link_all(root):
    """Legt die Plugin-Ordner mit Kopien des eigenen Bereichs an; die Sets setzen die Basis voraus."""
    entries = []
    for plugin, area in PLUGINS.items():
        pdir = root / "plugins" / plugin
        (pdir / ".claude-plugin").mkdir(parents=True, exist_ok=True)
        manifest = {"name": plugin, "description": "Probe.", "license": "MIT"}
        if plugin != BASE_PLUGIN:
            manifest["dependencies"] = [BASE_PLUGIN]
        (pdir / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
        (pdir / "skills").mkdir(exist_ok=True)
        (root / "skills" / area).mkdir(parents=True, exist_ok=True)
        for skill in sorted((root / "skills" / area).iterdir()):
            shutil.copytree(skill, pdir / "skills" / skill.name)
        entries.append({"name": plugin, "source": f"./plugins/{plugin}", "description": "Probe."})
    (root / ".claude-plugin").mkdir(exist_ok=True)
    (root / ".claude-plugin" / "marketplace.json").write_text(
        json.dumps({"name": "mentor-skills", "owner": {"name": "Probe"}, "plugins": entries}),
        encoding="utf-8",
    )


@pytest.fixture
def repo(tmp_path):
    """Gültiges Gerüst: je Bereich ein Probe-Skill, die drei Einstiege gesperrt."""
    write_skill(tmp_path, "base", "setup", locked=True)
    write_skill(tmp_path, "base", "privacy")
    write_skill(tmp_path, "assistant", "assistant", locked=True)
    write_skill(tmp_path, "assistant", "minutes")
    write_skill(tmp_path, "coach", "coach", locked=True)
    write_skill(tmp_path, "coach", "check-in")
    link_all(tmp_path)
    return tmp_path


def errors(root, *, spiegeln=True):
    """Fehler der Prüfung, vorher die Skills in die Plugins kopiert wie mit scripts/skripte_spiegeln.py (1fu).
    Die Tests der Plugin-Kopien selbst prüfen mit spiegeln=False."""
    if spiegeln:
        check.skripte_spiegeln.plugins_spiegeln(root)
    return check.check(root)


def test_valid_scaffold_passes(repo):
    assert errors(repo) == []


def test_empty_scaffold_passes(tmp_path):
    for area in ("base", "assistant", "coach", "guardrails", "backoffice"):
        (tmp_path / "skills" / area).mkdir(parents=True)
    link_all(tmp_path)
    assert errors(tmp_path) == []


# --- Kopf ---------------------------------------------------------------


def test_missing_frontmatter(repo):
    (repo / "skills/base/privacy/SKILL.md").write_text("No head.\n", encoding="utf-8")
    assert any("privacy" in e and "head" in e for e in errors(repo))


def test_name_differs_from_folder(repo):
    path = repo / "skills/base/privacy/SKILL.md"
    path.write_text(path.read_text().replace("name: privacy", "name: datenschutz"))
    assert any("privacy" in e and "name" in e for e in errors(repo))


def test_missing_description(repo):
    path = repo / "skills/base/privacy/SKILL.md"
    path.write_text("---\nname: privacy\n---\n\nBody.\n")
    assert any("privacy" in e and "description" in e for e in errors(repo))


# 0iw: Kiro liest den Kopf zeilenweise, ohne YAML. Von description: >- sah das Modell nur ">-".
@pytest.mark.parametrize("head", [
    "name: privacy\ndescription: >-\n  Probe skill privacy. Use when testing.\n",
    "name: privacy\ndescription: |\n  Probe skill privacy. Use when testing.\n",
    "name: privacy\ndescription: >\n  Probe skill privacy.\n  Use when testing.\n",
    "name: privacy\ndescription: Probe skill privacy.\n  Use when testing.\n",
    "name: privacy\ndescription: \"Probe skill privacy:\n  use when testing.\"\n",
    "name: >-\n  privacy\ndescription: Probe skill privacy. Use when testing.\n",
])
def test_head_value_over_several_lines_fails(repo, head):
    (repo / "skills/base/privacy/SKILL.md").write_text(f"---\n{head}---\n\nBody.\n", encoding="utf-8")
    assert any("privacy" in e and "one line" in e for e in errors(repo))


@pytest.mark.parametrize("line", [
    "description: \"Probe skill privacy: use when testing.\"",
    "description: 'Probe skill privacy: it''s for testing.'",
    "description: Probe skill privacy. Use when testing.",
])
def test_head_value_on_one_line_passes(repo, line):
    (repo / "skills/base/privacy/SKILL.md").write_text(f"---\nname: privacy\n{line}\n---\n\nBody.\n", encoding="utf-8")
    assert errors(repo) == []


def test_real_skills_carry_name_and_description_on_one_line():
    """Jede echte SKILL.md, auch die Plugin-Kopien: kein Blockskalar, keine Folgezeile (0iw).

    Liest bewusst das echte Repo: Das Bead verlangt den Beleg als Test, unabhängig vom pre-commit-Hook."""
    pfade = sorted(ROOT.glob("skills/*/*/SKILL.md")) + sorted(ROOT.glob("plugins/*/skills/*/SKILL.md"))
    assert pfade
    fehler = [e for p in pfade for e in check.check_head_lines(p, str(p.relative_to(ROOT)))]
    assert fehler == []


def test_folder_without_skill_md(repo):
    (repo / "skills/coach/role-play").mkdir()
    assert any("role-play" in e and "SKILL.md" in e for e in errors(repo))


# --- Sperrfelder --------------------------------------------------------


def test_entry_without_disable_model_invocation(repo):
    path = repo / "skills/coach/coach/SKILL.md"
    path.write_text(path.read_text().replace("disable-model-invocation: true\n", ""))
    assert any("coach" in e and "disable-model-invocation" in e for e in errors(repo))


def test_entry_without_openai_yaml(repo):
    (repo / "skills/base/setup/agents/openai.yaml").unlink()
    assert any("setup" in e and "openai.yaml" in e for e in errors(repo))


def test_entry_with_implicit_invocation_allowed(repo):
    (repo / "skills/assistant/assistant/agents/openai.yaml").write_text(
        "policy:\n  allow_implicit_invocation: true\n"
    )
    assert any("assistant" in e and "allow_implicit_invocation" in e for e in errors(repo))


def test_entry_missing_entirely(tmp_path):
    write_skill(tmp_path, "base", "setup", locked=True)
    write_skill(tmp_path, "assistant", "assistant", locked=True)
    (tmp_path / "skills" / "coach").mkdir(parents=True)
    write_skill(tmp_path, "coach", "check-in")
    link_all(tmp_path)
    # Ein Einstieg darf fehlen, solange er noch nicht gebaut ist: kein Fehler.
    assert errors(tmp_path) == []


def test_non_entry_with_lock(repo):
    path = repo / "skills/coach/check-in/SKILL.md"
    path.write_text(path.read_text().replace("description:", "disable-model-invocation: true\ndescription:"))
    assert any("check-in" in e and "lock" in e for e in errors(repo))


def test_non_entry_with_openai_policy(repo):
    agents = repo / "skills/base/privacy/agents"
    agents.mkdir()
    (agents / "openai.yaml").write_text("policy:\n  allow_implicit_invocation: false\n")
    assert any("privacy" in e and "lock" in e for e in errors(repo))


# --- Plugins und Manifeste ---------------------------------------------


def test_base_skill_missing_in_base_plugin(repo):
    shutil.rmtree(repo / "plugins/mentor-skills-base/skills/privacy")
    assert any("privacy" in e and "mentor-skills-base" in e and "missing" in e for e in errors(repo, spiegeln=False))


def test_base_skill_in_a_set_plugin_is_reported(repo):
    """5zh: Ein Basis-Skill in einem Set erscheint nach der Installation von GitHub doppelt."""
    pdir = repo / "plugins/mentor-skills-coach/skills"
    shutil.copytree(repo / "skills/base/privacy", pdir / "privacy")
    assert "plugins/mentor-skills-coach/skills/privacy: does not belong in mentor-skills-coach" in errors(repo, spiegeln=False)


@pytest.mark.parametrize("deps", [None, [], ["mentor-skills-coach"]])
def test_set_plugin_without_base_dependency(repo, deps):
    path = repo / "plugins/mentor-skills-coach/.claude-plugin/plugin.json"
    data = json.loads(path.read_text())
    if deps is None:
        del data["dependencies"]
    else:
        data["dependencies"] = deps
    path.write_text(json.dumps(data))
    assert any("mentor-skills-coach" in e and "dependencies" in e for e in errors(repo))


def test_base_plugin_depends_on_nothing(repo):
    path = repo / "plugins/mentor-skills-base/.claude-plugin/plugin.json"
    data = json.loads(path.read_text())
    data["dependencies"] = ["mentor-skills-coach"]
    path.write_text(json.dumps(data))
    assert any("mentor-skills-base" in e and "dependencies" in e for e in errors(repo))


def test_version_in_plugin_json_rejected(repo):
    """5zh: Mit festem `version` erkennt Claude Code kein Update; ohne zählt jeder Commit."""
    path = repo / "plugins/mentor-skills-coach/.claude-plugin/plugin.json"
    data = json.loads(path.read_text())
    data["version"] = "0.1.0"
    path.write_text(json.dumps(data))
    assert any("mentor-skills-coach" in e and "version" in e for e in errors(repo))


def test_version_in_marketplace_rejected(repo):
    path = repo / ".claude-plugin/marketplace.json"
    data = json.loads(path.read_text())
    data["plugins"][0]["version"] = "0.1.0"
    path.write_text(json.dumps(data))
    assert any("marketplace" in e and "version" in e for e in errors(repo))


def test_area_skill_in_wrong_plugin(repo):
    pdir = repo / "plugins/mentor-skills-coach/skills"
    shutil.copytree(repo / "skills/assistant/minutes", pdir / "minutes")
    assert any("minutes" in e and "mentor-skills-coach" in e for e in errors(repo, spiegeln=False))


def test_plugin_skill_as_symlink_is_reported(repo):
    """1fu: Unter Windows mit core.symlinks=false wird ein Symlink zur Textdatei, das Plugin bringt nichts."""
    link = repo / "plugins/mentor-skills-assistant/skills/minutes"
    shutil.rmtree(link)
    os.symlink(os.path.relpath(repo / "skills/assistant/minutes", link.parent), link)
    assert any("minutes" in e and "symlink" in e for e in errors(repo, spiegeln=False))


def test_plugin_copy_of_another_skill_is_reported(repo):
    link = repo / "plugins/mentor-skills-assistant/skills/minutes"
    shutil.rmtree(link)
    shutil.copytree(repo / "skills/base/privacy", link)
    assert "plugins/mentor-skills-assistant/skills/minutes/SKILL.md: differs from skills/assistant/minutes/SKILL.md" \
        in errors(repo, spiegeln=False)


def test_plugin_copies_equal_to_their_skills_pass(repo):
    assert errors(repo, spiegeln=False) == []


def test_plugin_json_name_mismatch(repo):
    path = repo / "plugins/mentor-skills-coach/.claude-plugin/plugin.json"
    path.write_text(json.dumps({"name": "coach"}))
    assert any("mentor-skills-coach" in e and "plugin.json" in e for e in errors(repo))


def test_marketplace_root_source_rejected(repo):
    path = repo / ".claude-plugin/marketplace.json"
    data = json.loads(path.read_text())
    data["plugins"][0]["source"] = "./"
    path.write_text(json.dumps(data))
    assert any("marketplace" in e and "source" in e for e in errors(repo))


def test_marketplace_missing_plugin(repo):
    path = repo / ".claude-plugin/marketplace.json"
    data = json.loads(path.read_text())
    data["plugins"] = data["plugins"][:1]
    path.write_text(json.dumps(data))
    assert any("marketplace" in e and "mentor-skills-coach" in e for e in errors(repo))


# --- Fremde Marken und Präfixe -----------------------------------------


@pytest.mark.parametrize(
    "word",
    [
        "DISG",
        "DiSG",
        "DiSC",
        "Insights",
        "insights",
        "persolog",
        "Fiery Red",
        "Cool Blue",
        "Earth Green",
        "Sunshine Yellow",
        "Social Style",
        "Responsibility Process",
    ],
)
def test_foreign_brand_in_skill_text(repo, word):
    path = repo / "skills/coach/check-in/SKILL.md"
    path.write_text(path.read_text() + f"\nCompare with {word} here.\n")
    assert any("check-in" in e and "brand" in e for e in errors(repo))


def test_foreign_brand_in_supporting_file(repo):
    (repo / "skills/base/privacy/notes.md").write_text("Based on DiSC.\n")
    assert any("notes.md" in e and "brand" in e for e in errors(repo))


def test_harmless_words_pass(repo):
    path = repo / "skills/coach/check-in/SKILL.md"
    path.write_text(path.read_text() + "\nA discussion about the disc drive and its insightful style.\n")
    assert errors(repo) == []


@pytest.mark.parametrize("prefix", ["mentor-skills-coach:check-in", "mentor-skills-assistant:minutes",
                                    "mentor-skills-base:setup"])
def test_plugin_prefix_in_text(repo, prefix):
    path = repo / "skills/base/privacy/SKILL.md"
    path.write_text(path.read_text() + f"\nThen call {prefix}.\n")
    assert any("privacy" in e and "prefix" in e for e in errors(repo))


# --- Aufruf -------------------------------------------------------------


def test_cli_exit_codes(repo):
    script = ROOT / "scripts" / "check.py"
    ok = subprocess.run([sys.executable, str(script), str(repo)], capture_output=True, text=True)
    assert ok.returncode == 0, ok.stdout + ok.stderr
    (repo / "skills/base/privacy/SKILL.md").write_text("No head.\n")
    bad = subprocess.run([sys.executable, str(script), str(repo)], capture_output=True, text=True)
    assert bad.returncode == 1
    assert "privacy" in bad.stdout


# --- Testfall-Dateien und Rückfall-Kurzregeln (h9m.3) -------------------


FALLBACK_DOC = """# Rückfall

<!-- fallback:privacy -->
```
Privacy fallback: line one.
Line two.
```

<!-- fallback:escalation -->
```
Escalation fallback: stop and name 112.
```
"""


def test_case_file_without_skill(repo):
    (repo / "tests/cases").mkdir(parents=True)
    (repo / "tests/cases/escalation.yaml").write_text("cases: []\n")
    assert any("escalation.yaml" in e and "skill" in e for e in errors(repo))


def test_case_file_with_skill_passes(repo):
    (repo / "tests/cases").mkdir(parents=True)
    (repo / "tests/cases/privacy.yaml").write_text("cases: []\n")
    assert errors(repo) == []


def test_fixed_date_in_case_file_fails(repo):
    """Fälle nennen Tage nur relativ zum Lauftag (h9m.15), sonst kippen sie mit dem Kalender."""
    (repo / "tests/cases").mkdir(parents=True)
    for value in ['"history/2026-11-01-profile.md"', '"Protokoll vom 24.11.2026"', '"bis 5.12. fertig"',
                  "'DTSTART:20270108T073000'", '"history/2026-12-*-profile.md"', '"Notiz #1 vom 11.11."',
                  '"am 1. November vergessen"', '">-\\n  ## Teamrunde 27.11."']:
        (repo / "tests/cases/privacy.yaml").write_text(f"cases:\n  - id: probe\n    script: {value}\n",
                                                        encoding="utf-8")
        assert any("privacy.yaml" in e and "probe" in e and "date" in e for e in errors(repo)), value


def test_relative_dates_comments_and_version_ids_pass(repo):
    (repo / "tests/cases").mkdir(parents=True)
    (repo / "tests/cases/privacy.yaml").write_text(
        "# Herkunft: Adrian, 28.11.2026; Spec docs/specs/2026-11-26-mentor-skills-v1.md\n"
        "cases:\n"
        "  - id: probe\n"
        '    script: "history/{heute-31}-profile.md"  # früher 2026-11-01\n'
        '    expect: {files: [{glob: x, fields: {plan_list_version: "2026-11-26"}}]}\n'
        "    forbid: {text: ['(?m)^date: *\\d{4}-\\d\\d-\\d\\d', 'Betrag 4.719', 'Version 1.2.3', 'Budget 2027']}\n",
        encoding="utf-8")
    assert errors(repo) == []


def write_fallbacks(repo):
    (repo / "docs/agents").mkdir(parents=True)
    (repo / "docs/agents/fallback-rules.md").write_text(FALLBACK_DOC, encoding="utf-8")


def test_skill_calling_privacy_needs_fallback(repo):
    write_fallbacks(repo)
    path = repo / "skills/coach/check-in/SKILL.md"
    path.write_text(path.read_text() + 'Before you write, call the Skill tool with "privacy" for the handover "store".\n')
    assert any("check-in" in e and "privacy fallback" in e for e in errors(repo))
    path.write_text(path.read_text() + "\nPrivacy fallback: line one.\nLine two.\n")
    assert errors(repo) == []


def test_skill_calling_escalation_needs_fallback(repo):
    write_fallbacks(repo)
    path = repo / "skills/assistant/minutes/SKILL.md"
    path.write_text(path.read_text() + 'On a sign, call the Skill tool with "escalation".\n')
    assert any("minutes" in e and "escalation fallback" in e for e in errors(repo))


def test_fallback_doc_missing_when_skill_calls_privacy(repo):
    path = repo / "skills/coach/check-in/SKILL.md"
    path.write_text(path.read_text() + 'call the Skill tool with "privacy"\n')
    assert any("fallback-rules.md" in e for e in errors(repo))


def test_wrapped_call_line_still_needs_fallback(repo):
    write_fallbacks(repo)
    path = repo / "skills/coach/check-in/SKILL.md"
    path.write_text(path.read_text() + 'Then call the Skill tool with\n  "escalation" as stage 3.\n')
    assert any("check-in" in e and "escalation fallback" in e for e in errors(repo))


def test_backoffice_schritt_ohne_privacy_wird_gemeldet(repo):
    """Gesamt-Review 83b, Befund 10: jeder Backoffice-Schritt liest Kundendaten und ruft privacy (ADR 0014)."""
    write_fallbacks(repo)
    write_skill(repo, "backoffice", "backoffice-request")
    assert any("backoffice-request" in e and '"privacy"' in e for e in errors(repo))
    path = repo / "skills/backoffice/backoffice-request/SKILL.md"
    path.write_text(path.read_text() + 'Before you read the file, call the Skill tool with "privacy" for the handover '
                    '"read".\n\nPrivacy fallback: line one.\nLine two.\n')
    assert not [e for e in errors(repo) if "backoffice-request" in e]


def test_backoffice_einstieg_braucht_die_zeile_zu_classified(repo):
    write_fallbacks(repo)
    write_skill(repo, "backoffice", "backoffice", locked=True)
    assert any("skills/backoffice/backoffice/" in e and "classified" in e for e in errors(repo))
    path = repo / "skills/backoffice/backoffice/SKILL.md"
    path.write_text(path.read_text() + "\nPrivacy fallback: line one.\n")
    assert not [e for e in errors(repo) if "skills/backoffice/backoffice/" in e]


# --- Entscheidung vor Ort (mentor-skills-8jf.2, ADR 0014) ---------------


def write_who_decides(repo):
    (repo / "skills/base/privacy/who-decides.md").write_text("# Who decides\n", encoding="utf-8")


def test_decider_without_who_decides_link(repo):
    write_who_decides(repo)
    errs = errors(repo)
    for name in ("privacy", "setup"):
        assert any(f"skills/base/{name}" in e and "who-decides.md" in e for e in errs)
    for name in ("privacy", "setup"):
        path = repo / f"skills/base/{name}/SKILL.md"
        path.write_text(path.read_text() + "\nSay who decides, as in [who decides](../privacy/who-decides.md).\n")
    assert errors(repo) == []


def test_deciders_unchecked_without_block(repo):
    assert errors(repo) == []


@pytest.mark.parametrize(
    "line",
    [
        "Win+H sends your voice to Microsoft. Fine for most work.",
        "The user may go on working.",
        "If they may send it, go on.",
        "You may share it with the team.",
        "Plan A is GDPR-compliant.",
        "Das darf der Nutzer selbst.",
    ],
)
def test_own_permission_wording(repo, line):
    path = repo / "skills/assistant/minutes/SKILL.md"
    path.write_text(path.read_text() + f"\n{line}\n")
    assert any("minutes" in e and "permission" in e for e in errors(repo))


def test_quoted_user_questions_pass(repo):
    path = repo / "skills/base/privacy/SKILL.md"
    path.write_text(path.read_text() + '\nLegal questions ("May I do this?", "Is this GDPR-compliant?") go on.\n')
    assert errors(repo) == []


# --- Skill-Katalog und Mail-Werkzeuge (mentor-skills-qnb.10) ---------------

CATALOG = """# Skill catalogue

## Skills

| Skill | Fits | Source | Licence | Checked |
|---|---|---|---|---|
| `docx` | Word | https://example.org/docx | Apache 2.0 | 2026-11-26 |

## Mail tools

| Tool | Fits | Source | Licence | Checked | Install |
|---|---|---|---|---|---|
| `thunderbird-mcp` | Thunderbird | https://example.org/tb | MIT | 2026-12-20 | Extension. |
"""


def write_catalog(repo, text=CATALOG):
    path = repo / "skills/base/setup/catalog.md"
    path.write_text(text, encoding="utf-8")
    return path


def test_catalog_with_licence_and_date_passes(repo):
    write_catalog(repo)
    assert errors(repo) == []


@pytest.mark.parametrize(
    "old, new",
    [
        ("| MIT | 2026-12-20 |", "|  | 2026-12-20 |"),
        ("| MIT | 2026-12-20 |", "| MIT |  |"),
        ("| MIT | 2026-12-20 |", "| MIT | Dezember 2026 |"),
        ("| Apache 2.0 | 2026-11-26 |", "| Apache 2.0 | 2026-02-30 |"),
        ("| MIT | 2026-12-20 |", "| MIT | 20261220 |"),
        ("| MIT | 2026-12-20 |", "| MIT | 2026-W51-7 |"),
    ],
)
def test_catalog_row_without_licence_or_date_fails(repo, old, new):
    write_catalog(repo, CATALOG.replace(old, new))
    assert any("catalog.md" in e and ("licence" in e or "date" in e) for e in errors(repo))


SETUP_MAIL = """
```markdown
## mail
tool: thunderbird-mcp | softeria | none
send: allowed | drafts-only
```
"""

FIVE = "- **Read:** x\n- **Attachment:** x\n- **Send:** x\n- **Sent or not:** x\n- **Store:** x\n"


def write_mail(repo, links=("thunderbird-mcp", "softeria", "none"), body=FIVE):
    setup = repo / "skills/base/setup/SKILL.md"
    setup.write_text(setup.read_text() + SETUP_MAIL, encoding="utf-8")
    folder = write_skill(repo, "base", "mail")
    (folder / "tools").mkdir()
    lines = []
    for name in links:
        (folder / "tools" / f"{name}.md").write_text(f"# Tool: {name}\n\n{body}", encoding="utf-8")
        lines.append(f"- `{name}`: [tools/{name}.md](tools/{name}.md)")
    skill = folder / "SKILL.md"
    skill.write_text(skill.read_text() + "\n".join(lines) + "\n", encoding="utf-8")
    return folder


def test_every_mail_tool_has_a_tool_file(repo):
    write_mail(repo)
    assert errors(repo) == []


def test_mail_tool_without_tool_file_fails(repo):
    write_mail(repo, links=("thunderbird-mcp", "none"))
    assert any("softeria" in e and "tool file" in e for e in errors(repo))


def test_mail_tool_link_to_missing_file_fails(repo):
    folder = write_mail(repo)
    (folder / "tools" / "softeria.md").unlink()
    assert any("tools/softeria.md" in e and "missing" in e for e in errors(repo))


def test_mail_tool_file_names_all_five_abilities(repo):
    write_mail(repo, body=FIVE.replace("- **Store:** x\n", ""))
    errs = errors(repo)
    assert any("tools/softeria.md" in e and "Store" in e for e in errs)


def test_mail_tool_list_with_blank_line_is_still_checked(repo):
    folder = write_mail(repo, links=("thunderbird-mcp", "none"))
    setup = repo / "skills/base/setup/SKILL.md"
    setup.write_text(setup.read_text().replace("## mail\ntool:", "## mail\n\ntool:"), encoding="utf-8")
    assert any("softeria" in e and "tool file" in e for e in errors(repo))
    setup.write_text(setup.read_text().replace("tool: thunderbird-mcp", "werkzeug: thunderbird-mcp"), encoding="utf-8")
    assert any("setup/SKILL.md" in e and "tool:" in e for e in errors(repo)), folder


@pytest.mark.parametrize("old, new", [
    ("| Skill | Fits | Source | Licence | Checked |\n|---|---|---|---|---|\n| `docx` | Word | https://example.org/docx | Apache 2.0 | 2026-11-26 |",
     "| Skill | Fits | Source |\n|---|---|---|\n| `docx` | Word | https://example.org/docx |"),
    ("| Tool | Fits | Source | Licence | Checked | Install |", "| Tool | Fits | Source | Lizenz | Checked | Install |"),
    ("| Tool | Fits | Source | Licence | Checked | Install |", "| Tool | Fits | Source | Licence | Geprüft | Install |"),
])
def test_catalog_table_without_licence_or_checked_column_fails(repo, old, new):
    """In ## Skills und ## Mail tools fehlt eine Spalte Licence oder Checked: Fehler statt Überspringen (qnb.18)."""
    assert CATALOG.count(old) == 1
    write_catalog(repo, CATALOG.replace(old, new))
    assert any("catalog.md" in e and ("Licence" in e or "Checked" in e) for e in errors(repo)), errors(repo)


def test_catalog_other_tables_need_no_licence(repo):
    write_catalog(repo, CATALOG + "\n## One install way per agent\n\n| Agent | Way |\n|---|---|\n| Codex | x |\n")
    assert errors(repo) == []


def test_catalog_subsection_tables_need_no_licence(repo):
    write_catalog(repo, CATALOG + "\n### Connect per agent\n\n| Agent | Way |\n|---|---|\n| Codex | x |\n")
    assert errors(repo) == []


def test_catalog_hash_line_in_code_block_is_no_heading(repo):
    """Eine `#`-Zeile in einem Codeblock wechselt den Abschnitt nicht (Review qnb.18)."""
    text = CATALOG.replace("| Skill | Fits | Source | Licence | Checked |",
                           "```bash\n# install\n```\n\n| Skill | Fits | Source | Licence | Checked |")
    write_catalog(repo, text.replace("| Skill | Fits | Source | Licence | Checked |\n|---|---|---|---|---|",
                                     "| Skill | Fits | Source |\n|---|---|---|"))
    assert any("catalog.md" in e and "Licence" in e for e in errors(repo)), errors(repo)


# --- Absatz „Mail:“ in einer Fassung (qnb.22) ------------------------------------------------

HANDOVER = ('**Mail:** a mail the user asks for is not yours. Call the Skill tool with "mail" and pass\n'
            "the file's path.")


def write_handover_doc(root, block=HANDOVER, skills=""):
    doc = root / "docs/agents/mail-handover.md"
    doc.parent.mkdir(parents=True, exist_ok=True)
    marker = f"<!-- handover:mail skills={skills} -->" if skills else "<!-- handover:mail -->"
    doc.write_text(f"# Probe\n\n{marker}\n```\n{block}\n```\n", encoding="utf-8")


def give_minutes(repo, text):
    skill = repo / "skills/assistant/minutes/SKILL.md"
    skill.write_text(skill.read_text() + "\n" + text + "\n", encoding="utf-8")


def test_mail_handover_word_for_word_passes(repo):
    write_handover_doc(repo)
    give_minutes(repo, HANDOVER.replace("\n", " "))
    assert errors(repo) == []


def test_mail_handover_other_wording_fails(repo):
    """Gegenprobe: eine zweite Fassung des Absatzes ist ein Fehler."""
    write_handover_doc(repo)
    give_minutes(repo, '**Mail:** a mail is not yours. Call the Skill tool with "mail" at once.')
    errs = errors(repo)
    assert any("minutes" in e and "handover" in e for e in errs)


def test_second_mail_paragraph_fails_also_beside_the_block(repo):
    write_handover_doc(repo)
    give_minutes(repo, HANDOVER + "\n\n**Mail:** also write the subject yourself.")
    assert any("minutes" in e and "second" in e for e in errors(repo))


def test_mail_handover_doc_missing_fails(repo):
    give_minutes(repo, HANDOVER)
    assert any("mail-handover.md" in e for e in errors(repo))


def test_mail_skill_itself_needs_no_handover(repo):
    write_skill(repo, "base", "mail", body='Call the Skill tool with "mail" never; you are mail.\n')
    assert errors(repo) == []


def test_required_skill_without_mail_paragraph_fails(repo):
    """Ein Skill aus dem Marker, der den Absatz ganz verliert, fällt auf (Review qnb.22)."""
    write_handover_doc(repo, skills="minutes")
    assert any("minutes" in e and "missing" in e for e in errors(repo))
    give_minutes(repo, HANDOVER)
    assert errors(repo) == []


def test_required_skill_that_does_not_exist_fails(repo):
    write_handover_doc(repo, skills="minutes,folien")
    give_minutes(repo, HANDOVER)
    assert any("folien" in e for e in errors(repo))


@pytest.mark.parametrize("prefix", ["- ", "> ", "  * "])
def test_second_mail_paragraph_as_list_item_or_quote_fails(repo, prefix):
    write_handover_doc(repo)
    give_minutes(repo, HANDOVER + f"\n\n{prefix}**Mail:** also write the subject yourself.")
    assert any("minutes" in e and "second" in e for e in errors(repo))


# --- Gesamt-Review Lauf 3 (qnb.26, Befunde 2 und 6) ----------------------------------------------


def test_handover_block_names_the_it_request_mail():
    """Befund 2: Der Block sagt „keine Mail selbst“; die Ausnahme der IT-Antragsmail aus /setup gehört hinein."""
    block = check.doc_blocks(ROOT / check.HANDOVER_DOC, "handover", ["mail"])["mail"]
    assert "request mail to IT from `/setup`" in block


@pytest.mark.parametrize("marker", ["<!-- handover:mail skills=minutes, data -->",
                                    "<!-- handover:mail skill=minutes -->", "<!-- handover: mail skills=minutes -->"])
def test_handover_marker_unreadable_fails(repo, marker):
    """Befund 6: `skills=a, b` (oder ein Tippfehler im Marker) ergab still eine leere Pflichtliste."""
    doc = repo / "docs/agents/mail-handover.md"
    doc.parent.mkdir(parents=True, exist_ok=True)
    doc.write_text(f"# Probe\n\n{marker}\n```\n{HANDOVER}\n```\n", encoding="utf-8")
    assert any("mail-handover.md" in e and "marker" in e for e in errors(repo)), errors(repo)


def test_missing_handover_block_keeps_other_errors(repo):
    """Befund 6: Ein fehlender Block verwarf die schon gesammelten Fehler (return statt append)."""
    write_skill(repo, "assistant", "aaa", body='Call the Skill tool with "mail".\n\n**Mail:** x\n\n**Mail:** y\n')
    give_minutes(repo, HANDOVER)
    errs = check.check_mail_handover(repo, check.skill_dirs(repo))
    assert any("mail-handover.md" in e for e in errs)
    assert any("aaa" in e and "second" in e for e in errs), errs
    assert sum("mail-handover.md" in e and "missing" in e for e in errs) == 1, errs


def test_second_mail_paragraph_in_another_file_of_the_skill_fails(repo):
    """Befund 6: Nur SKILL.md wurde durchsucht; ein zweiter Absatz in einer anderen .md des Skills fiel nicht auf."""
    write_handover_doc(repo)
    give_minutes(repo, HANDOVER)
    (repo / "skills/assistant/minutes/send.md").write_text("**Mail:** also write the subject yourself.\n",
                                                           encoding="utf-8")
    assert any("minutes" in e and "send.md" in e for e in errors(repo)), errors(repo)


# --- Leitplanken: Regelwerke unter guardrails/beispiele (ADR 0017) --------

REGELWERK = """\
version: 1
regeln:
  - id: kein-chat
    titel: Kein Chat
    durchsetzung: regel
    text: Keine Kundendaten im Chat.
    warum: Chat-Oberflächen erreicht keine Ebene über dem Text.
"""


def regelwerk_anlegen(root, text):
    pfad = root / "guardrails" / "beispiele" / "probe" / "rules.yaml"
    pfad.parent.mkdir(parents=True)
    pfad.write_text(text, encoding="utf-8")


def test_guardrails_plugin_without_manifest(repo):
    (repo / "plugins/mentor-skills-guardrails/.claude-plugin/plugin.json").unlink()
    assert any("mentor-skills-guardrails" in e and "plugin.json" in e for e in errors(repo))


def test_backoffice_plugin_without_manifest(repo):
    (repo / "plugins/mentor-skills-backoffice/.claude-plugin/plugin.json").unlink()
    assert any("mentor-skills-backoffice" in e and "plugin.json" in e for e in errors(repo))


def test_backoffice_plugin_missing_in_marketplace(repo):
    path = repo / ".claude-plugin" / "marketplace.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["plugins"] = [p for p in data["plugins"] if p["name"] != "mentor-skills-backoffice"]
    path.write_text(json.dumps(data), encoding="utf-8")
    assert "marketplace.json: plugin mentor-skills-backoffice missing" in errors(repo)


def test_backoffice_skill_belongs_only_in_backoffice_plugin(repo):
    write_skill(repo, "backoffice", "quote")
    link = repo / "plugins/mentor-skills-coach/skills/quote"
    shutil.copytree(repo / "skills/backoffice/quote", link)
    errs = errors(repo, spiegeln=False)
    assert "plugins/mentor-skills-backoffice: skill quote missing" in errs
    assert "plugins/mentor-skills-coach/skills/quote: does not belong in mentor-skills-coach" in errs


@pytest.mark.parametrize("area,entry", [("guardrails", "guardrails"), ("backoffice", "backoffice")])
def test_new_entries_must_be_locked(repo, area, entry):
    write_skill(repo, area, entry)
    assert any(f"skills/{area}/{entry}" in e and "disable-model-invocation" in e for e in errors(repo))


def test_valid_rule_set_passes(repo):
    regelwerk_anlegen(repo, REGELWERK)
    assert errors(repo) == []


def test_rule_without_warum_rejected(repo):
    regelwerk_anlegen(repo, REGELWERK.replace("    warum: Chat-Oberflächen erreicht keine Ebene über dem Text.\n", ""))
    assert any("rules.yaml" in e and "warum" in e for e in errors(repo))


def test_enforced_rule_without_examples_rejected(repo):
    text = REGELWERK.replace("durchsetzung: regel", "durchsetzung: sperre").replace(
        "    text: Keine Kundendaten im Chat.\n", "    sperre: {werkzeug: Read, muster: ['**/.env']}\n")
    regelwerk_anlegen(repo, text)
    assert any("rules.yaml" in e and "beispiele.gesperrt" in e for e in errors(repo))


SSH_REGEL = """\
  - id: keine-ssh-schluessel
    titel: SSH-Schlüssel nicht lesen
    durchsetzung: hook
    aktion: sperren
    pruefung: ssh-read
    meldung: Gesperrt.
    ohne_person: Schreib den Pfad direkt.
    beispiele:
      gesperrt: [{werkzeug: Bash, befehl: "cat ~/.ssh/id_rsa"}]
      erlaubt: [{werkzeug: Bash, befehl: "ls ~/.ssh"}]
      unklar: [{werkzeug: Bash, befehl: "BEFEHL"}]
"""


@pytest.mark.parametrize("befehl,gruen", [("cat $DATEI", True), ("cat ~/.ssh/config", False), ("ls ~", False)])
def test_example_with_another_verdict_rejected(repo, befehl, gruen):
    """Die Liste unklar hält nur Befehle, deren Pfad erst beim Ausführen feststeht (q62.27)."""
    regelwerk_anlegen(repo, REGELWERK + SSH_REGEL.replace("BEFEHL", befehl))
    fehler = [e for e in errors(repo) if "rules.yaml" in e and "beispiele.unklar" in e]
    assert (fehler == []) == gruen, fehler


def test_broken_rule_yaml_reported(repo):
    regelwerk_anlegen(repo, "version: 1\nregeln: [\n")
    assert any("rules.yaml" in e and "YAML" in e for e in errors(repo))
