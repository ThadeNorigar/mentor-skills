"""Prüfung prod-deploy mit den Befehlen der Firma (mentor-skills-q62.31, Spec Story 7 und 24, ADR 0018).

Die Firma trägt an der Regel ein, mit welchen Befehlen sie auf Prod ausliefert (`befehle`). Eine Regel mit
`aktion: freigabe` hält jeden solchen Befehl an, bis die Person Ja sagt; ohne Person sperrt sie mit dem Weg ohne Frage.

Ein Befehl der Firma trifft, wenn sein erstes Wort das Programm ist und jedes weitere Wort irgendwo dahinter steht,
gleich in welcher Reihenfolge. Nähte: `kern.entscheide` mit einer Regel, `regelwerk.pruefe`, der Compiler mit Nordlicht
und der Adapter von Claude Code als Prozess.
"""

import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from guardrails import compiler, regelwerk  # noqa: E402
from guardrails.hook import kern  # noqa: E402

NORDLICHT = ROOT / "guardrails" / "beispiele" / "nordlicht-gmbh" / "rules.yaml"
VORLAGE = ROOT / "skills" / "guardrails" / "team-rules" / "template.yaml"
BEFEHLE = ["ssh deploy prod", "kubectl --context prod apply", "terraform apply"]
REGEL = {"id": "prod-nur-mit-ja", "aktion": "freigabe", "pruefung": "prod-deploy", "befehle": BEFEHLE,
         "meldung": "Ein Prod-Deploy braucht dein Ja.", "ohne_person": "Bitte einen Menschen, den Deploy zu starten."}


def entscheide(befehl: str, person: bool = True) -> dict:
    return kern.entscheide({"werkzeug": "Bash", "befehl": befehl}, [REGEL], person)


# --- Kern -------------------------------------------------------------------

DEPLOY = [
    "ssh deploy prod", "ssh deploy prod --tag v2", "sudo kubectl --context prod apply -f app.yaml",
    "kubectl apply -f app.yaml --context prod", "terraform apply -auto-approve", "terraform -chdir=infra apply",
    "cd infra && terraform apply", "bash -c 'terraform apply'", "/usr/local/bin/terraform apply",
    "timeout 600 ssh deploy prod", "echo los; ssh deploy prod",
    # Review q62.31: --opt=wert ist dieselbe Option wie --opt wert; Programme hinter xargs und find -exec zählen.
    "kubectl --context=prod apply -f app.yaml", "kubectl apply --context=prod", "ssh -p 22 deploy prod",
    "xargs -n 1 terraform apply < liste", "find . -name main.tf -execdir terraform apply \\;",
]
KEIN_DEPLOY = [
    "terraform plan", "kubectl --context dev apply -f app.yaml", "ssh deploy dev", "ssh deploy",
    "echo terraform apply", "git commit -m 'terraform apply'", "grep -r 'ssh deploy prod' docs", "ls prod",
    "cat terraform.apply",
    # Fehlalarme aus dem Review q62.31: nur das Programm des Befehls zählt, eine Option nur mit ihrem Wert, und Wörter
    # ohne Bindestrich in der eingetragenen Reihenfolge.
    "git log --grep terraform apply", "grep -rn terraform apply", "man terraform apply", "git clone ssh deploy prod",
    "cat notes | grep terraform apply", "kubectl --context dev apply -f x.yaml -n prod", "ssh prod deploy",
]


@pytest.mark.parametrize("befehl", DEPLOY)
def test_deploy_befehl_der_firma_fragt_die_person(befehl):
    assert entscheide(befehl)["entscheidung"] == kern.FREIGABE


@pytest.mark.parametrize("befehl", KEIN_DEPLOY)
def test_anderer_befehl_laeuft_ohne_frage(befehl):
    assert entscheide(befehl)["entscheidung"] == kern.DURCHLASSEN


def test_ohne_person_sperrt_mit_dem_weg_ohne_frage():
    ergebnis = entscheide("terraform apply", person=False)
    assert ergebnis["entscheidung"] == kern.SPERREN
    assert ergebnis["meldung"] == "Ein Prod-Deploy braucht dein Ja. Bitte einen Menschen, den Deploy zu starten."


def test_unzerlegbarer_text_mit_dem_programm_fragt():
    assert entscheide("terraform apply 'offen")["entscheidung"] == kern.FREIGABE


def test_unzerlegbarer_text_mit_dem_programmnamen_nur_im_pfad_laeuft():
    """`.ssh` in einem Pfad ist nicht das Programm ssh."""
    assert entscheide("cat ~/.ssh/id_rsa 'offen")["entscheidung"] == kern.DURCHLASSEN
    assert entscheide("cat terraform.tfvars 'offen")["entscheidung"] == kern.DURCHLASSEN


def test_unzerlegbarer_text_mit_dem_programm_hinter_pfad_fragt():
    assert entscheide("/usr/bin/terraform apply 'offen")["entscheidung"] == kern.FREIGABE


def test_ohne_befehle_wirft_die_pruefung():
    """Eine Regel ohne Befehle käme nie durch das Regelwerk; landet sie doch im Hook, sperrt der Adapter (fail-closed)."""
    with pytest.raises(ValueError):
        kern.entscheide({"werkzeug": "Bash", "befehl": "ls"}, [{**REGEL, "befehle": None}], True)


# --- Regelwerk --------------------------------------------------------------


def regelwerk_mit(**felder) -> dict:
    regel = {"id": "prod-nur-mit-ja", "titel": "Prod nur mit Ja", "durchsetzung": "hook", "aktion": "freigabe",
             "pruefung": "prod-deploy", "befehle": BEFEHLE, "meldung": "Ja nötig.", "ohne_person": "Mensch fragen.",
             "beispiele": {"gesperrt": [{"werkzeug": "Bash", "befehl": "terraform apply"}],
                           "erlaubt": [{"werkzeug": "Bash", "befehl": "terraform plan"}]}}
    regel.update(felder)
    return {"version": 1, "regeln": [{k: v for k, v in regel.items() if v is not None}]}


def test_regelwerk_nimmt_die_regel_mit_befehlen_an():
    daten = regelwerk_mit()
    assert regelwerk.pruefe(daten) == []
    assert regelwerk.wirkung(daten["regeln"][0]) == regelwerk.ERZWUNGEN


@pytest.mark.parametrize("felder,erwartet", [
    ({"befehle": None}, "befehle fehlt"),
    ({"befehle": []}, "befehle fehlt"),
    ({"befehle": ["terraform apply && echo ok"]}, "befehle"),
    ({"befehle": ["  "]}, "befehle"),
    ({"beispiele": {"gesperrt": [{"werkzeug": "Bash", "befehl": "terraform plan"}],
                    "erlaubt": [{"werkzeug": "Bash", "befehl": "terraform plan"}]}}, "hält nicht"),
])
def test_regelwerk_lehnt_fehlende_oder_falsche_befehle_ab(felder, erwartet):
    fehler = regelwerk.pruefe(regelwerk_mit(**felder))
    assert any(erwartet in f for f in fehler), fehler


def test_befehle_an_einer_anderen_pruefung_lehnt_das_regelwerk_ab():
    daten = regelwerk_mit(pruefung="recursive-rm", beispiele={
        "gesperrt": [{"werkzeug": "Bash", "befehl": "rm -rf x"}], "erlaubt": [{"werkzeug": "Bash", "befehl": "rm x"}]})
    assert any("befehle" in f for f in regelwerk.pruefe(daten))


# --- Nordlicht: Paket, Agenten, Regeltext --------------------------------------


@pytest.fixture(scope="module")
def paket(tmp_path_factory) -> Path:
    ziel = tmp_path_factory.mktemp("prod") / "paket"
    compiler.kompiliere(NORDLICHT, ziel, protokoll=str(ziel.parent / "p.jsonl"), python=sys.executable,
                        gateway="https://ki-gateway.nordlicht.example")
    return ziel


def nordlicht_regel() -> dict:
    return next(r for r in regelwerk.lade(NORDLICHT)["regeln"] if r.get("pruefung") == "prod-deploy")


def test_nordlicht_hat_die_regel_prod_deploy_mit_freigabe():
    regel = nordlicht_regel()
    assert regel["aktion"] == "freigabe" and regel["befehle"]
    assert regelwerk.wirkung(regel) == regelwerk.ERZWUNGEN


def test_regeln_json_traegt_die_befehle(paket):
    stand = json.loads((paket / "hook" / "regeln.json").read_text(encoding="utf-8"))
    regel = next(r for r in stand["regeln"] if r["pruefung"] == "prod-deploy")
    assert regel["befehle"] == nordlicht_regel()["befehle"]


def test_codex_fragt_bei_jedem_befehl_der_firma(paket):
    regeln = tomllib.loads((paket / "codex" / "requirements.toml").read_text())["rules"]["prefix_rules"]
    muster = [r["pattern"] for r in regeln if r["decision"] == "prompt-user" and "prod" in r["justification"]]
    assert muster == [[{"token": w} for w in b.split()] for b in nordlicht_regel()["befehle"]]


def test_opencode_fragt_ohne_plugin_selbst(paket):
    policies = json.loads((paket / "opencode" / "opencode.json").read_text())["policies"]
    fragen = {p["resource"] for p in policies if p["action"] == "experimental.tool.auto"}
    assert {f"shell:{b}*" for b in nordlicht_regel()["befehle"]} <= fragen


def test_regeltext_nennt_die_grenze(paket):
    text = (paket / "REGELN.md").read_text(encoding="utf-8")
    abschnitt = text.split(f"## {nordlicht_regel()['titel']}")[1].split("\n## ")[0]
    assert "Andere Wege zum Deploy" in abschnitt
    assert all(f"`{b}`" in abschnitt for b in nordlicht_regel()["befehle"])


def hook(paket: Path, befehl: str, modus: str) -> subprocess.CompletedProcess:
    eingabe = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": befehl},
               "permission_mode": modus}
    return subprocess.run([sys.executable, str(paket / "hook" / "claude_code.py")], input=json.dumps(eingabe),
                          capture_output=True, text=True, timeout=30)


def test_claude_code_fragt_beim_deploy(paket):
    befehl = nordlicht_regel()["beispiele"]["gesperrt"][0]["befehl"]
    antwort = json.loads(hook(paket, befehl, "default").stdout)["hookSpecificOutput"]
    assert antwort["permissionDecision"] == "ask" and nordlicht_regel()["id"] in antwort["permissionDecisionReason"]


def test_claude_code_sperrt_den_deploy_ohne_person(paket):
    befehl = nordlicht_regel()["beispiele"]["gesperrt"][0]["befehl"]
    ergebnis = hook(paket, befehl, "dontAsk")
    assert ergebnis.returncode == 2 and nordlicht_regel()["ohne_person"].split()[0] in ergebnis.stderr


# --- team-rules: fragt nach den Befehlen, die Vorlage trägt die Prüfung ----------------


def test_vorlage_traegt_den_prod_deploy_als_hook_regel():
    regel = next(r for r in yaml.safe_load(VORLAGE.read_text(encoding="utf-8"))["regeln"]
                 if r["id"] == "production-deploy-approval")
    assert (regel["durchsetzung"], regel["aktion"], regel["pruefung"]) == ("hook", "freigabe", "prod-deploy")
    assert regel["befehle"]


def test_team_rules_fragt_nach_den_deploy_befehlen():
    text = (ROOT / "skills" / "guardrails" / "team-rules" / "SKILL.md").read_text(encoding="utf-8")
    assert "befehle" in text and "deploy" in text.lower()
