"""Skill rollout (mentor-skills-q62.11): Regelpaket bauen, einspielen, Selbsttest.

Naht: das Skript des Skills `skills/guardrails/rollout/scripts/build_package.py` als Prozess, wie der Agent
es im Arbeitsordner aufruft. Es baut das Paket immer mit Gateway-Adresse, lehnt einen Entwurf (Schutzklassen
ohne Modell) und ein Regelwerk ohne Budget ab und nennt je Teil den Zielpfad. Spec:
docs/specs/2026-12-21-leitplanken.md, User Stories 15 bis 19. Den Selbsttest prüfen tests/test_selbsttest.py
und tests/test_adapter_docker.py.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import skripte_spiegeln as sp  # noqa: E402
sys.path.insert(0, str(ROOT))

from guardrails import compiler  # noqa: E402

SKILL = ROOT / "skills" / "guardrails" / "rollout"
SKRIPT = SKILL / "scripts" / "build_package.py"
NORDLICHT = ROOT / "guardrails" / "beispiele" / "nordlicht-gmbh" / "rules.yaml"
ENTWURF = ROOT / "tests" / "fixtures" / "add" / "leitplanken-entwurf" / "guardrails" / "rules.yaml"
MIT_MODELLEN = ROOT / "tests" / "fixtures" / "add" / "leitplanken-mit-modellen" / "guardrails" / "rules.yaml"
GATEWAY = "https://ki-gateway.nordlicht.example"


def baue(tmp_path, rules: Path = NORDLICHT, *args: str, gateway: str | None = GATEWAY) -> tuple[int, dict]:
    ziel = tmp_path / "paket"
    befehl = [sys.executable, str(SKRIPT), str(rules), str(ziel), *(["--gateway", gateway] if gateway else []), *args]
    lauf = subprocess.run(befehl, capture_output=True, text=True, timeout=60, cwd=tmp_path)
    return lauf.returncode, json.loads(lauf.stdout)


def test_baut_das_paket_mit_gateway_und_nennt_je_teil_den_zielpfad(tmp_path):
    code, ergebnis = baue(tmp_path)
    assert (code, ergebnis["ok"]) == (0, True)
    teile = {t["part"]: t for t in ergebnis["parts"]}
    for teil, ziel in compiler.ZIELE.items():
        assert teile[teil]["target"] == ziel and teile[teil]["where"] == "every machine"
    assert teile["hook/"]["target"] == compiler.INSTALLPFAD + "/"
    assert teile["gateway/"] == {"part": "gateway/", "target": compiler.GATEWAY_ZIEL, "where": "gateway server"}
    einstellungen = json.loads((tmp_path / "paket" / "claude-code" / "managed-settings.json").read_text())
    assert einstellungen["env"]["ANTHROPIC_BASE_URL"] == GATEWAY
    assert ergebnis["selftest"] == f"python3 {compiler.INSTALLPFAD}/selbsttest.py --gateway"
    assert ergebnis["minimum_versions"] == {"claude-code": compiler.CLAUDE_CODE_MINDESTENS,
                                            "codex": compiler.CODEX_MINDESTENS, "opencode": compiler.OPENCODE_MINDESTENS}
    assert ergebnis["budget"] == {"je_schluessel": 20, "hoechstens": 50, "zeitraum": "30d"}


def test_ohne_gateway_adresse_kein_paket(tmp_path):
    code, ergebnis = baue(tmp_path, gateway=None)
    assert (code, ergebnis["ok"]) == (1, False)
    assert any("--gateway" in f for f in ergebnis["errors"])
    assert not (tmp_path / "paket").exists()


def test_entwurf_ohne_modelle_wird_abgelehnt(tmp_path):
    code, ergebnis = baue(tmp_path, ENTWURF)
    assert code == 1 and any("model-register" in f for f in ergebnis["errors"])
    assert not (tmp_path / "paket").exists()


def test_ohne_budget_wird_abgelehnt(tmp_path):
    code, ergebnis = baue(tmp_path, MIT_MODELLEN)
    assert code == 1 and any("budget" in f for f in ergebnis["errors"])


def test_regelwerk_ohne_schutzklassen_wird_abgelehnt(tmp_path):
    rules = tmp_path / "rules.yaml"
    rules.write_text("version: 1\nregeln:\n  - {id: kein-chat, titel: Kein Chat, durchsetzung: regel, text: x, "
                     "warum: y}\n", encoding="utf-8")
    code, ergebnis = baue(tmp_path, rules)
    assert code == 1 and any("Schutzklassen" in f for f in ergebnis["errors"])


def test_stufe_streng_nennt_die_rechner_der_sandbox(tmp_path):
    code, ergebnis = baue(tmp_path, NORDLICHT, "--strict", "--domain", "git.nordlicht.example")
    assert code == 0 and ergebnis["strict"] == {"allowed_domains": ["ki-gateway.nordlicht.example",
                                                                    "git.nordlicht.example"]}


def test_altes_paket_wird_ersetzt_fremder_ordner_nicht(tmp_path):
    assert baue(tmp_path)[0] == 0
    (tmp_path / "paket" / "gateway" / "alt.txt").write_text("alt")
    assert baue(tmp_path)[0] == 0
    assert not (tmp_path / "paket" / "gateway" / "alt.txt").exists()
    shutil.rmtree(tmp_path / "paket")
    (tmp_path / "paket").mkdir()
    (tmp_path / "paket" / "notiz.md").write_text("meins")
    code, ergebnis = baue(tmp_path)
    assert code == 1 and (tmp_path / "paket" / "notiz.md").exists()


def test_skript_bringt_den_code_als_kopie_mit():
    kopie = SKILL / "scripts" / "guardrails"
    assert kopie.is_dir() and not kopie.is_symlink()
    assert sp.kopie_von(SKILL, "guardrails") == "guardrails"  # gleich: tests/test_skripte_spiegeln.py


# --- Anleitung, geprüft auf der Test-VM (Ubuntu 24.04, 25.12.2026) ---------

ANLEITUNGEN = (SKILL / "install.md", ROOT / "docs" / "it-kit" / "firmen-gateway" / "ANLEITUNG.md")


@pytest.mark.parametrize("anleitung", ANLEITUNGEN, ids=lambda p: p.name)
def test_anleitung_gibt_bubblewrap_namensraeume_mit_einem_profil_frei(anleitung):
    """Ubuntu ab 24.04 sperrt Namensräume: ohne Profil (userns) kein Sandkasten für Codex und keine Sandbox
    der Stufe streng. Belegt auf der Test-VM; die globale Sperre bleibt an."""
    text = anleitung.read_text("utf-8")
    assert "apparmor_restrict_unprivileged_userns" in text
    assert "/usr/bin/bwrap" in text and "codex-resources/bwrap" in text
    assert "userns," in text and "apparmor_parser -r" in text
