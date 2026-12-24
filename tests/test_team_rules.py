"""Skill team-rules (mentor-skills-q62.9): Entwurf ohne Modelle, Prüfskript, Vorlage.

Nähte nach der Spec docs/specs/2026-12-21-leitplanken.md, „Testing Decisions“:
- Compiler: Ein Entwurf aus team-rules nennt Schutzklassen, aber noch keine Modelle (die trägt
  model-register ein). Der Compiler nimmt ihn an und lässt das Gateway weg (Entscheidung Adrian,
  23.12.2026).
- Prüfskript des Skills als Prozess: rules.yaml rein, JSON mit der berechneten Wirkung raus.
- Vorlage: besteht das Regelwerk; kein Modellweg unter der Untergrenze der Matrix.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from guardrails import compiler, regelwerk  # noqa: E402

ENTWURF = """\
version: 1
firma: Birkenhain KG
schutzklassen:
  - id: intern
    titel: Intern
    modellweg: 1
    behandlung: durchlassen
  - id: personal
    titel: Personal
    erkenner: [steuer-id]
    modellweg: 2
    behandlung: pseudonymisieren
  - id: nie
    titel: Nie
    stichworte: [Emotionserkennung]
    behandlung: verweigern
regeln:
  - id: personal-pseudonym
    titel: Personal nur pseudonymisiert
    durchsetzung: gateway
    schutzklasse: personal
    meldung: Personaldaten gehen nur pseudonymisiert hinaus.
    beispiele:
      gesperrt: [{text: "Steuer-ID 86095742719"}]
      erlaubt: [{text: "Wie beantrage ich Urlaub?"}]
  - id: keine-emotionserkennung
    titel: Keine Emotionserkennung
    durchsetzung: gateway
    schutzklasse: nie
    meldung: Emotionserkennung am Arbeitsplatz ist verboten.
    beispiele:
      gesperrt: [{text: "Baue eine Emotionserkennung"}]
      erlaubt: [{text: "Baue eine Texterkennung"}]
"""


def datei(tmp_path, text: str) -> Path:
    pfad = tmp_path / "rules.yaml"
    pfad.write_text(text, encoding="utf-8")
    return pfad


# --- Entwurf ohne Modelle -------------------------------------------------


def test_entwurf_ohne_modelle_ergibt_paket_ohne_gateway(tmp_path):
    compiler.kompiliere(datei(tmp_path, ENTWURF), tmp_path / "paket")
    assert (tmp_path / "paket" / "claude-code" / "managed-settings.json").is_file()
    assert not (tmp_path / "paket" / "gateway").exists()
    regeln = (tmp_path / "paket" / "REGELN.md").read_text(encoding="utf-8")
    assert "noch kein Modell" in regeln
    assert "Wirkung: erzwungen, sobald das Gateway steht" in regeln
    assert "- Wirkung: erzwungen\n" not in regeln, "ohne Gateway erzwingt keine Gateway-Regel etwas"


def test_tippfehler_in_der_klasse_wird_kein_stiller_entwurf(tmp_path):
    text = ENTWURF.replace("    behandlung: pseudonymisieren\n", "    behandlung: pseudonymisieren\n    model: eu\n")
    with pytest.raises(regelwerk.RegelwerkFehler) as fehler:
        compiler.kompiliere(datei(tmp_path, text), tmp_path / "paket")
    assert any("unbekanntes Feld model" in f for f in fehler.value.fehler), fehler.value.fehler


def test_ohne_modell_nennt_klassen_ohne_modell():
    import yaml
    assert regelwerk.ohne_modell(yaml.safe_load(ENTWURF)) == ["intern", "personal"]


def test_halb_eingetragen_ergibt_auch_kein_gateway(tmp_path):
    text = ENTWURF.replace("schutzklassen:", "modelle:\n  - name: eu\n    modellweg: 2\n"
                           "    litellm: {model: mistral/mistral-large-latest, api_base: 'https://api.eu.mistral.ai/v1'}\n"
                           "    pruefung: {paket: OpenCode + Mistral API (EU), region: EU, av_vertrag: bestätigt,"
                           " training_aus: bestätigt, datum: 2026-12-24}\nschutzklassen:")
    text = text.replace("    behandlung: pseudonymisieren\n", "    behandlung: pseudonymisieren\n    modell: eu\n")
    compiler.kompiliere(datei(tmp_path, text), tmp_path / "paket")
    assert not (tmp_path / "paket" / "gateway").exists()


@pytest.mark.parametrize("alt,neu,erwartet", [
    ("    behandlung: pseudonymisieren\n", "    behandlung: pseudonymisieren\n    modell: gibt-es-nicht\n",
     "nicht unter modelle"),
    ("    modellweg: 2\n", "", "modellweg fehlt"),
    ("schutzklassen:", "modelle: []\nschutzklassen:", "keine Modelle"),
])
def test_entwurf_bleibt_streng(tmp_path, alt, neu, erwartet):
    assert alt in ENTWURF
    with pytest.raises(regelwerk.RegelwerkFehler) as fehler:
        compiler.kompiliere(datei(tmp_path, ENTWURF.replace(alt, neu, 1)), tmp_path / "paket")
    assert any(erwartet in f for f in fehler.value.fehler), fehler.value.fehler


def test_compiler_aufruf_nennt_fehlendes_gateway(tmp_path):
    ergebnis = subprocess.run([sys.executable, "-m", "guardrails.compiler", str(datei(tmp_path, ENTWURF)),
                               str(tmp_path / "out")], cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert ergebnis.returncode == 0, ergebnis.stderr
    assert "ohne Gateway" in ergebnis.stdout and "intern, personal" in ergebnis.stdout


# --- Prüfskript des Skills --------------------------------------------------

SKRIPT = ROOT / "skills" / "guardrails" / "team-rules" / "scripts" / "check_rules.py"


def pruefe(tmp_path, text: str) -> tuple[int, dict]:
    """Wie der Skill es aufruft: aus dem Arbeitsordner, mit dem Pfad zu guardrails/rules.yaml."""
    (tmp_path / "guardrails").mkdir(exist_ok=True)
    (tmp_path / "guardrails" / "rules.yaml").write_text(text, encoding="utf-8")
    ergebnis = subprocess.run(["uv", "run", "--quiet", str(SKRIPT), "guardrails/rules.yaml"], cwd=tmp_path,
                              capture_output=True, text=True, timeout=120)
    return ergebnis.returncode, json.loads(ergebnis.stdout)


def test_skript_nennt_die_berechnete_wirkung(tmp_path):
    text = ENTWURF + """\
  - id: kein-chat
    titel: Keine Kundendaten im Chat
    durchsetzung: regel
    text: Kundendaten nicht in Chat-Oberflächen.
    warum: Chat-Oberflächen laufen nicht über das Gateway.
"""
    code, aus = pruefe(tmp_path, text)
    assert code == 0, aus
    assert aus["ok"] is True
    assert {r["id"]: r["effect"] for r in aus["rules"]} == {
        "personal-pseudonym": "enforced", "keine-emotionserkennung": "enforced", "kein-chat": "rule only"}
    # Ohne Gateway erzwingt die Regel der Klasse personal noch nichts; nie verweigert ohne Modell.
    assert {r["id"] for r in aus["rules"] if r["waits_for_gateway"]} == {"personal-pseudonym",
                                                                          "keine-emotionserkennung"}
    assert aus["gateway"] == {"built": False, "classes_without_model": ["intern", "personal"]}
    assert [k["id"] for k in aus["classes"] if k["base"]] == ["intern"]
    assert "force-push" in aus["hook_checks"]
    assert not (tmp_path / "guardrails" / "paket").exists(), "das Skript baut nur zur Probe"


def test_skript_meldet_fehler_mit_exit_1(tmp_path):
    code, aus = pruefe(tmp_path, ENTWURF.replace("    meldung: Emotionserkennung am Arbeitsplatz ist verboten.\n", ""))
    assert code == 1
    assert aus["ok"] is False and any("meldung fehlt" in f for f in aus["errors"])


def test_skript_meldet_kaputtes_yaml(tmp_path):
    code, aus = pruefe(tmp_path, "version: 1\nregeln: [\n")
    assert code == 1 and any("YAML" in f for f in aus["errors"])


# --- Vorlage --------------------------------------------------------------

from test_matrix import _section, _table, data_kinds  # noqa: E402  (ein Tabellen-Helfer, nicht ein fünfter)

SKILL = ROOT / "skills" / "guardrails" / "team-rules"
VORLAGE = SKILL / "template.yaml"


def klassen_tabelle() -> dict[str, str]:
    """Tabelle „Template classes“ in SKILL.md: Schutzklasse der Vorlage -> Datenart der Matrix."""
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    return {r["Class"]: r["Data category"] for r in _table(_section(text, "Template classes"))}


def untergrenze(datenart: str) -> int | None:
    zeile = data_kinds()[datenart]
    passend = [int(w) for w in "01234" if zeile[w] == "fits"]
    return min(passend) if passend else None


def test_vorlage_besteht_das_regelwerk_als_entwurf(tmp_path):
    code, aus = pruefe(tmp_path, VORLAGE.read_text(encoding="utf-8"))
    assert code == 0, aus
    assert aus["gateway"]["built"] is False
    assert {r["effect"] for r in aus["rules"]} == {"enforced", "rule only"}


def test_jede_klasse_der_vorlage_zeigt_auf_eine_datenart_der_matrix():
    klassen = [k["id"] for k in regelwerk.lade(VORLAGE)["schutzklassen"]]
    tabelle = klassen_tabelle()
    assert sorted(tabelle) == sorted(klassen)
    assert set(tabelle.values()) <= set(data_kinds())


def test_kein_modellweg_der_vorlage_unter_der_untergrenze():
    tabelle = klassen_tabelle()
    for k in regelwerk.lade(VORLAGE)["schutzklassen"]:
        boden = untergrenze(tabelle[k["id"]])
        if boden is None:  # vor Ort oder nie: die Vorlage verweigert, bis entschieden ist
            assert k["behandlung"] == "verweigern", k["id"]
        else:
            assert k["modellweg"] >= boden, k["id"]
