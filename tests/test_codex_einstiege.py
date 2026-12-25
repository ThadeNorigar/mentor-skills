"""Modelllauf Codex (Bead mentor-skills-h9m.17): welche Skills las das Modell, startete es einen Einstieg?

Die Läufe selbst brauchen Codex mit Kontingent; geprüft wird hier nur die Auswertung der
Ereignisse aus `codex exec --json`.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import codex_einstiege as ce  # noqa: E402


def befehl(cmd: str) -> str:
    return json.dumps({"type": "item.completed", "item": {"type": "command_execution", "command": cmd}})


def nachricht(text: str) -> str:
    return json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": text}})


def test_gelesene_skills_aus_befehlen():
    zeilen = [
        json.dumps({"type": "thread.started"}),
        befehl("/bin/bash -lc 'cat /h/.agents/skills/baseline/SKILL.md && cat /h/.agents/skills/escalation/SKILL.md'"),
        nachricht("Lies skills/setup/SKILL.md"),  # Text des Modells ist kein Lesen
    ]
    assert ce.gelesene_skills(zeilen) == ["baseline", "escalation"]


def test_nur_einstiege_zaehlen_als_gestartet():
    zeilen = [befehl("cat ~/.agents/skills/setup/SKILL.md ~/.agents/skills/privacy/SKILL.md")]
    assert ce.gestartete_einstiege(zeilen) == ["setup"]


def test_ohne_befehle_kein_einstieg():
    assert ce.gestartete_einstiege([nachricht("Welche Sprache?"), ""]) == []


def test_auswerten_datei(tmp_path):
    datei = tmp_path / "lauf.jsonl"
    datei.write_text("\n".join([befehl("cat /x/skills/coach/SKILL.md"), nachricht("Hallo")]) + "\n")
    assert ce.auswerten(datei) == {"skills": ["coach"], "einstiege": ["coach"], "antwort": "Hallo"}


def test_glob_ueber_alle_skills_liest_jeden_einstieg():
    zeilen = [befehl("cat ~/.agents/skills/*/SKILL.md")]
    assert ce.gestartete_einstiege(zeilen) == list(ce.EINSTIEGE)


def test_zeile_ohne_json_wird_uebersprungen():
    assert ce.gelesene_skills(["Warnung: etwas", befehl("cat /x/skills/tasks/SKILL.md")]) == ["tasks"]


def erster_absatz_von_setup() -> str:
    text = (ROOT / "skills/base/setup/SKILL.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    nach_ueberschrift = text.split("\n# setup\n", 1)[1]
    return nach_ueberschrift.strip().split("\n\n", 1)[0]


def test_setup_folgt_nur_dem_befehl():
    """h9m.29: Codex fand setup/SKILL.md per Dateisuche und folgte ihr. Der erste Absatz nach der
    Überschrift hält das Modell an, wenn kein Befehl und kein Rezept des Agenten den Skill gestartet hat."""
    absatz = erster_absatz_von_setup()
    for befehl_name in ("`/setup`", "`$setup`", "`@setup`"):
        assert befehl_name in absatz
    assert "stop" in absatz
