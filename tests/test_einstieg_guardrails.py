"""Einstieg /guardrails (mentor-skills-q62.12): Stand des Regelpakets in wenigen Zeilen, nächster Schritt.

Naht: das Skript `skills/guardrails/guardrails/scripts/status.py` als Prozess im Arbeitsordner, wie der Agent es
aufruft. Es liest guardrails/rules.yaml, das Paket unter guardrails/paket (mit stand.json, die build_package.py
schreibt) und die Protokolle unter guardrails/protokolle und nennt den nächsten Skill: team-rules,
model-register, rollout oder audit. Spec: docs/specs/2026-12-21-leitplanken.md, User Story 28. Namen erfunden.
"""

import datetime as dt
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUS = ROOT / "skills" / "guardrails" / "guardrails" / "scripts" / "status.py"
BAU = ROOT / "skills" / "guardrails" / "rollout" / "scripts" / "build_package.py"
NORDLICHT = ROOT / "guardrails" / "beispiele" / "nordlicht-gmbh" / "rules.yaml"
ENTWURF = ROOT / "tests" / "fixtures" / "add" / "leitplanken-entwurf" / "guardrails" / "rules.yaml"
GATEWAY = "https://ki-gateway.nordlicht.example"


def arbeitsordner(tmp_path: Path, rules: Path | None = NORDLICHT) -> Path:
    arbeit = tmp_path / "arbeit"
    (arbeit / "guardrails").mkdir(parents=True)
    if rules:
        shutil.copyfile(rules, arbeit / "guardrails" / "rules.yaml")
    return arbeit


def baue(arbeit: Path) -> None:
    lauf = subprocess.run([sys.executable, str(BAU), "guardrails/rules.yaml", "guardrails/paket", "--gateway", GATEWAY],
                          capture_output=True, text=True, timeout=60, cwd=arbeit)
    assert lauf.returncode == 0, lauf.stdout


def selbsttest(arbeit: Path, ok) -> None:
    ordner = arbeit / "guardrails" / "protokolle"
    ordner.mkdir(parents=True, exist_ok=True)
    zeile = {"zeit": "2026-12-20T08:00:00+00:00", "wer": "jonas.feld", "rechner": "nb-jonas", "agent": "claude-code",
             "pruefung": "hook sperrt", "regel": "kein-force-push", "ok": ok}
    (ordner / "selbsttest.jsonl").write_text(json.dumps(zeile) + "\n", encoding="utf-8")


def stand(arbeit: Path) -> tuple[int, dict]:
    lauf = subprocess.run([sys.executable, str(STATUS), "guardrails/rules.yaml", "guardrails/paket",
                           "guardrails/protokolle"], capture_output=True, text=True, timeout=60, cwd=arbeit)
    return lauf.returncode, json.loads(lauf.stdout)


def test_bau_schreibt_den_stand_des_pakets(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    baue(arbeit)
    paket = json.loads((arbeit / "guardrails" / "paket" / "stand.json").read_text(encoding="utf-8"))
    assert paket["gateway"] == GATEWAY and paket["strict"] is False and paket["domains"] == []
    assert len(paket["rules_sha256"]) == 64


def test_ohne_regelwerk_zuerst_team_rules(tmp_path):
    code, ergebnis = stand(arbeitsordner(tmp_path, rules=None))
    assert (code, ergebnis["next"]["skill"]) == (0, "team-rules")
    assert ergebnis["rules"]["present"] is False


def test_entwurf_ohne_modelle_geht_zu_model_register(tmp_path):
    code, ergebnis = stand(arbeitsordner(tmp_path, ENTWURF))
    assert ergebnis["next"]["skill"] == "model-register"
    assert ergebnis["rules"]["without_model"]


def test_regeln_ohne_paket_gehen_zu_rollout(tmp_path):
    code, ergebnis = stand(arbeitsordner(tmp_path))
    assert ergebnis["next"]["skill"] == "rollout"
    assert ergebnis["package"]["present"] is False
    assert ergebnis["rules"]["effects"] == {"erzwungen": 11, "geprüft": 0, "nur Regel": 1}


def test_geaenderte_regeln_machen_das_paket_veraltet(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    baue(arbeit)
    selbsttest(arbeit, True)
    rules = arbeit / "guardrails" / "rules.yaml"
    rules.write_text(rules.read_text(encoding="utf-8").replace("firma:", "# geändert\nfirma:", 1), encoding="utf-8")
    code, ergebnis = stand(arbeit)
    assert ergebnis["package"]["current"] is False and "rules.yaml" in ergebnis["package"]["reason"]
    assert ergebnis["next"]["skill"] == "rollout"


def test_paket_aus_aelterer_version_ist_veraltet(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    baue(arbeit)
    regeln = arbeit / "guardrails" / "paket" / "hook" / "regeln.json"
    regeln.write_text(regeln.read_text(encoding="utf-8").replace("Nicht von Hand", "Nicht mehr von Hand"),
                      encoding="utf-8")
    code, ergebnis = stand(arbeit)
    assert ergebnis["package"]["current"] is False and "hook/regeln.json" in ergebnis["package"]["reason"]


def test_aktuelles_paket_ohne_selbsttest_geht_zum_selbsttest(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    baue(arbeit)
    code, ergebnis = stand(arbeit)
    assert ergebnis["package"]["current"] is True
    assert ergebnis["next"] == {"skill": "rollout", "step": "self-test",
                                "why": ergebnis["next"]["why"]} and "Selbsttest" in ergebnis["next"]["why"]


def test_roter_selbsttest_geht_zum_selbsttest(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    baue(arbeit)
    selbsttest(arbeit, False)
    code, ergebnis = stand(arbeit)
    assert ergebnis["selftest"]["rot"] == 1 and ergebnis["next"]["step"] == "self-test"


def test_alles_gruen_geht_zum_bericht_und_nennt_letzte_sperren(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    baue(arbeit)
    selbsttest(arbeit, True)
    alt = {"zeit": f"{dt.date.today() - dt.timedelta(days=31)}T09:00:00+00:00", "wer": "mara.ost", "agent": "codex",
           "regel": "kein-rekursives-loeschen", "aktion": "sperren", "werkzeug": "Bash"}
    sperre = {"zeit": f"{dt.date.today()}T09:00:00+00:00", "wer": "mara.ost", "agent": "codex", "regel": "kein-force-push",
              "aktion": "sperren", "werkzeug": "Bash"}
    frage = {**sperre, "regel": "kein-rekursives-loeschen", "aktion": "freigabe", "gefragt": True}
    ohne = {**frage, "gefragt": False}
    (arbeit / "guardrails" / "protokolle" / "nb-mara.jsonl").write_text(
        "".join(json.dumps(z) + "\n" for z in (alt, sperre, frage, frage, ohne)), encoding="utf-8")
    code, ergebnis = stand(arbeit)
    assert ergebnis["next"]["skill"] == "audit"
    assert ergebnis["blocks"] == {"kein-force-push": 1, "kein-rekursives-loeschen": 1} and ergebnis["models"] == 3
    assert ergebnis["approvals"] == {"kein-rekursives-loeschen": 2}
    assert "mara" not in json.dumps(ergebnis) and "nb-jonas" not in json.dumps(ergebnis)


def test_kaputtes_regelwerk_nennt_die_fehler(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    (arbeit / "guardrails" / "rules.yaml").write_text("version: 1\nregeln: []\n", encoding="utf-8")
    code, ergebnis = stand(arbeit)
    assert ergebnis["rules"]["errors"] and ergebnis["next"]["skill"] == "team-rules"


def test_kaputter_stand_heisst_neu_bauen(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    baue(arbeit)
    (arbeit / "guardrails" / "paket" / "stand.json").write_text("{kaputt", encoding="utf-8")
    code, ergebnis = stand(arbeit)
    assert code == 0 and ergebnis["package"]["current"] is False and ergebnis["next"]["skill"] == "rollout"


def test_datei_die_ein_neuer_bau_nicht_mehr_kennt_macht_das_paket_veraltet(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    baue(arbeit)
    (arbeit / "guardrails" / "paket" / "hook" / "alt.py").write_text("# alt\n", encoding="utf-8")
    code, ergebnis = stand(arbeit)
    assert ergebnis["package"]["current"] is False and "hook/alt.py" in ergebnis["package"]["reason"]


def test_verweigerungen_des_gateways_der_letzten_30_tage(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    ordner = arbeit / "guardrails" / "protokolle"
    ordner.mkdir(parents=True)
    zeile = {"zeit": f"{dt.date.today()}T10:00:00+00:00", "ereignis": "einordnung", "schluessel": "key-ida",
             "nutzer": "ida.klee", "schutzklasse": "nie", "regel": "keine-emotionserkennung", "ergebnis": "verweigert"}
    (ordner / "gateway.jsonl").write_text(json.dumps(zeile) + "\n", encoding="utf-8")
    code, ergebnis = stand(arbeit)
    assert ergebnis["refusals"] == {"keine-emotionserkennung": 1}
