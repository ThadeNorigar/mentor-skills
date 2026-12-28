"""Skill model-register (mentor-skills-q62.10): Modelle je Schutzklasse eintragen.

Nähte nach der Spec docs/specs/2026-12-21-leitplanken.md, „Testing Decisions“, und den Entscheidungen
Adrians vom 24.12.2026 (Notiz am Bead):
- Regelwerk: Jedes Modell trägt den Prüfblock `pruefung` (Paket, Region, AV-Vertrag, Training aus,
  Datum); Zugangsdaten in `litellm` nur als Verweis `os.environ/<NAME>`; Region für Mistral und Bedrock
  aus den Feldern gelesen.
- Compiler: Ein Entwurf aus team-rules plus die Einträge von model-register ergibt das Gateway; in der
  Konfiguration stehen genau die eingetragenen Modelle, der Prüfblock bleibt draußen.
- Prüfskript des Skills als Prozess: meldet danach `gateway.built: true`.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from guardrails import compiler, regelwerk  # noqa: E402

VORLAGE = ROOT / "skills" / "guardrails" / "team-rules" / "template.yaml"
SKILL = ROOT / "skills" / "guardrails" / "model-register"
SKRIPT = SKILL / "scripts" / "check_rules.py"

# Was model-register in einen Entwurf der Vorlage einträgt: zwei Modelle, je Klasse eines. Erfundene
# Firma, Variablennamen statt Schlüsseln.
MODELLE = """\
modelle:
  - name: mistral-eu
    modellweg: 2
    litellm: {model: mistral/mistral-large-latest, api_base: "https://api.eu.mistral.ai/v1",
              api_key: os.environ/MISTRAL_API_KEY}
    pruefung: {paket: OpenCode + Mistral API (EU), region: "EU, api.eu.mistral.ai (gelesen)",
               av_vertrag: bestätigt, training_aus: bestätigt, datum: 2026-12-24}
  - name: claude-eu
    modellweg: 2
    litellm: {model: "bedrock/eu.anthropic.claude-sonnet-4-5-20250929-v1:0", aws_region_name: eu-central-1}
    pruefung: {paket: Claude Desktop or Claude Code + Amazon Bedrock (EU), region: "eu-central-1 (gelesen)",
               av_vertrag: bestätigt, training_aus: entfällt, datum: 2026-12-24}
"""
KLASSEN_MODELL = {"internal": "claude-eu", "personal": "claude-eu", "employee": "mistral-eu",
                  "anonymous-only": "mistral-eu"}


def eingetragen() -> dict:
    """Die Vorlage von team-rules, wie model-register sie ergänzt: modelle oben, modell je Klasse."""
    daten = yaml.safe_load(VORLAGE.read_text(encoding="utf-8"))
    daten["modelle"] = yaml.safe_load(MODELLE)["modelle"]
    for klasse in daten["schutzklassen"]:
        if klasse["id"] in KLASSEN_MODELL:
            klasse["modell"] = KLASSEN_MODELL[klasse["id"]]
    return daten


def datei(tmp_path, daten: dict) -> Path:
    pfad = tmp_path / "rules.yaml"
    pfad.write_text(yaml.safe_dump(daten, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return pfad


def modell(daten: dict, name: str) -> dict:
    return next(m for m in daten["modelle"] if m["name"] == name)


def fehler_von(daten: dict) -> list[str]:
    return regelwerk.pruefe(daten)


# --- Compiler: der Eintrag landet in der Gateway-Konfiguration ----------------


def test_eingetragener_entwurf_baut_das_gateway(tmp_path):
    daten = eingetragen()
    assert fehler_von(daten) == []
    assert regelwerk.mit_gateway(daten)
    paket = tmp_path / "paket"
    compiler.kompiliere(datei(tmp_path, daten), paket)
    config = yaml.safe_load((paket / "gateway" / "config.yaml").read_text(encoding="utf-8"))
    assert [m["model_name"] for m in config["model_list"]] == ["mistral-eu", "claude-eu"]
    assert config["model_list"][0]["litellm_params"] == modell(daten, "mistral-eu")["litellm"]
    assert "pruefung" not in (paket / "gateway" / "config.yaml").read_text(encoding="utf-8")
    kette = json.loads((paket / "gateway" / "kette.json").read_text(encoding="utf-8"))
    assert kette["modelle"] == {"mistral-eu": 2, "claude-eu": 2}
    assert {k["id"]: k.get("modell") for k in kette["schutzklassen"]} == {
        **KLASSEN_MODELL, "sensitive": None, "never": None}
    assert "noch kein Modell" not in (paket / "REGELN.md").read_text(encoding="utf-8")


def test_klasse_ohne_modell_haelt_das_gateway_zurueck(tmp_path):
    daten = eingetragen()
    del daten["schutzklassen"][1]["modell"]
    compiler.kompiliere(datei(tmp_path, daten), tmp_path / "paket")
    assert not (tmp_path / "paket" / "gateway").exists()


# --- Regelwerk: Prüfblock je Modell -----------------------------------------


def test_modell_ohne_pruefung_wird_abgelehnt():
    daten = eingetragen()
    del modell(daten, "mistral-eu")["pruefung"]
    assert any("Modell mistral-eu: pruefung fehlt" in f for f in fehler_von(daten)), fehler_von(daten)


@pytest.mark.parametrize("feld,wert,erwartet", [
    ("av_vertrag", "fehlt", "av_vertrag"),
    ("av_vertrag", "entfällt", "nur lokal"),
    ("training_aus", "fehlt", "training_aus"),
    ("training_aus", None, "training_aus"),
    ("region", "", "region"),
    ("paket", None, "paket"),
    ("datum", "gestern", "datum"),
    ("gesehen_von", "IT", "unbekanntes Feld gesehen_von"),
])
def test_unvollstaendige_pruefung_wird_abgelehnt(feld, wert, erwartet):
    daten = eingetragen()
    pruefung = modell(daten, "mistral-eu")["pruefung"]
    if wert is None:
        del pruefung[feld]
    else:
        pruefung[feld] = wert
    assert any(erwartet in f for f in fehler_von(daten)), fehler_von(daten)


def test_lokales_modell_braucht_keinen_av_vertrag():
    daten = eingetragen()
    daten["modelle"].append({"name": "lokal", "modellweg": 4,
                             "litellm": {"model": "ollama/mistral-small", "api_base": "http://ki.intern:11434"},
                             "pruefung": {"paket": "unbekannt", "region": "eigener Server (bestätigt)",
                                          "av_vertrag": "entfällt", "training_aus": "entfällt",
                                          "datum": "2026-12-24"}})
    assert fehler_von(daten) == []


def test_unbekanntes_feld_am_modell_wird_abgelehnt():
    daten = eingetragen()
    modell(daten, "claude-eu")["api_key"] = "os.environ/X"
    assert any("Modell claude-eu: unbekanntes Feld api_key" in f for f in fehler_von(daten)), fehler_von(daten)


def test_modellweg_null_kommt_nicht_ins_gateway():
    daten = eingetragen()
    modell(daten, "mistral-eu")["modellweg"] = 0
    assert any("Verbraucher-Abo" in f for f in fehler_von(daten)), fehler_von(daten)


# --- Regelwerk: Zugangsdaten nur als Verweis ---------------------------------


@pytest.mark.parametrize("feld", ["api_key", "aws_secret_access_key", "aws_session_token", "vertex_credentials",
                                  "client_secret", "azure_ad_token"])
def test_zugangsdaten_im_klartext_werden_abgelehnt(feld):
    daten = eingetragen()
    modell(daten, "mistral-eu")["litellm"][feld] = "sk-erfunden-0000"
    fehler = fehler_von(daten)
    assert any(f"litellm.{feld}" in f and "os.environ/" in f for f in fehler), fehler
    assert not any("sk-erfunden-0000" in f for f in fehler), "der Wert landet nie in einer Meldung"


def test_verweis_und_zahlen_gehen_durch():
    daten = eingetragen()
    modell(daten, "mistral-eu")["litellm"].update(aws_secret_access_key="os.environ/AWS_SECRET_ACCESS_KEY",
                                                  max_tokens=4096)
    assert fehler_von(daten) == []


def test_leerer_verweis_wird_abgelehnt():
    daten = eingetragen()
    modell(daten, "mistral-eu")["litellm"]["api_key"] = "os.environ/"
    assert any("litellm.api_key" in f for f in fehler_von(daten)), fehler_von(daten)


# --- Regelwerk: Region aus den Feldern gelesen --------------------------------


@pytest.mark.parametrize("name,feld,wert,erwartet", [
    ("mistral-eu", "api_base", None, "api.eu.mistral.ai"),
    ("mistral-eu", "api_base", "https://api.mistral.ai/v1", "api.eu.mistral.ai"),
    ("claude-eu", "aws_region_name", "us-east-1", "aws_region_name"),
    ("claude-eu", "aws_region_name", None, "aws_region_name"),
    ("claude-eu", "model", "bedrock/global.anthropic.claude-sonnet-4-5-20250929-v1:0", "eu."),
    ("claude-eu", "model", "bedrock/us.anthropic.claude-sonnet-4-5-20250929-v1:0", "eu."),
])
def test_eu_weg_mit_falscher_region_wird_abgelehnt(name, feld, wert, erwartet):
    daten = eingetragen()
    litellm = modell(daten, name)["litellm"]
    if wert is None:
        del litellm[feld]
    else:
        litellm[feld] = wert
    assert any(f"Modell {name}:" in f and erwartet in f for f in fehler_von(daten)), fehler_von(daten)


def test_us_weg_braucht_keine_eu_region():
    daten = eingetragen()
    daten["modelle"].append({"name": "mistral-us", "modellweg": 1,
                             "litellm": {"model": "mistral/mistral-large-latest", "api_key": "os.environ/MISTRAL_API_KEY"},
                             "pruefung": {"paket": "unbekannt", "region": "USA (bestätigt)", "av_vertrag": "bestätigt",
                                          "training_aus": "bestätigt", "datum": "2026-12-24"}})
    assert fehler_von(daten) == []


# --- Prüfskript des Skills ----------------------------------------------------


def pruefe(tmp_path, daten: dict, skript: Path = SKRIPT) -> tuple[int, dict]:
    (tmp_path / "guardrails").mkdir(exist_ok=True)
    datei(tmp_path / "guardrails", daten)
    ergebnis = subprocess.run(["uv", "run", "--quiet", str(skript), "guardrails/rules.yaml"], cwd=tmp_path,
                              capture_output=True, text=True, timeout=120)
    return ergebnis.returncode, json.loads(ergebnis.stdout)


def test_skript_meldet_das_gebaute_gateway(tmp_path):
    code, aus = pruefe(tmp_path, eingetragen())
    assert code == 0, aus
    assert aus["gateway"] == {"built": True, "classes_without_model": []}
    assert not any(r["waits_for_gateway"] for r in aus["rules"])
    assert aus["models"] == [
        {"name": "mistral-eu", "route": 2, "plan": "OpenCode + Mistral API (EU)", "dpa": "bestätigt",
         "training_off": "bestätigt"},
        {"name": "claude-eu", "route": 2, "plan": "Claude Desktop or Claude Code + Amazon Bedrock (EU)",
         "dpa": "bestätigt", "training_off": "entfällt"}]
    assert {k["id"]: k["model"] for k in aus["classes"]}["employee"] == "mistral-eu"


def test_skript_laeuft_auch_als_kopie_ohne_symlinks(tmp_path):
    """lauf.py und manche Installationen kopieren den Skill ohne Symlinks (copytree, symlinks=False)."""
    kopie = tmp_path / "skill"
    shutil.copytree(SKILL, kopie, symlinks=False)
    code, aus = pruefe(tmp_path, eingetragen(), kopie / "scripts" / "check_rules.py")
    assert code == 0, aus
    assert aus["gateway"]["built"] is True


def test_skill_ordner_und_plugin():
    assert (SKILL / "SKILL.md").is_file()
    link = ROOT / "plugins" / "mentor-skills-guardrails" / "skills" / "model-register"
    assert link.is_dir() and not link.is_symlink()  # Kopie, Gleichheit prüft sp.plugin_abweichungen (1fu)
    assert (link / "SKILL.md").read_bytes() == (SKILL / "SKILL.md").read_bytes()


# --- Befunde aus dem Review -------------------------------------------------------


@pytest.mark.parametrize("wert", [12345, {"typ": "dienstkonto", "schluessel": "geheim"}])
def test_zugangsdaten_jeder_art_werden_abgelehnt(wert):
    daten = eingetragen()
    modell(daten, "mistral-eu")["litellm"]["vertex_credentials"] = wert
    assert any("litellm.vertex_credentials" in f for f in fehler_von(daten)), fehler_von(daten)


def test_zugang_in_kopfzeilen_wird_abgelehnt():
    daten = eingetragen()
    modell(daten, "mistral-eu")["litellm"]["extra_headers"] = {"Authorization": "Bearer erfunden"}
    assert any("litellm.extra_headers.Authorization" in f for f in fehler_von(daten)), fehler_von(daten)


def test_anzahl_tokens_ist_kein_zugang():
    daten = eingetragen()
    modell(daten, "mistral-eu")["litellm"].update(max_tokens="1024", max_completion_tokens=512)
    assert fehler_von(daten) == []


@pytest.mark.parametrize("api_base", ["https://api.eu.mistral.ai.example.com/v1", "http://api.eu.mistral.ai/v1"])
def test_mistral_nur_mit_der_echten_eu_adresse(api_base):
    daten = eingetragen()
    modell(daten, "mistral-eu")["litellm"]["api_base"] = api_base
    assert any("api.eu.mistral.ai" in f for f in fehler_von(daten)), fehler_von(daten)


def test_mistral_zaehlt_hoechstens_als_modellweg_2():
    daten = eingetragen()
    modell(daten, "mistral-eu")["modellweg"] = 3
    assert any("Mistral" in f and "Modellweg 2" in f for f in fehler_von(daten)), fehler_von(daten)


def test_ungueltiges_datum_wird_abgelehnt():
    daten = eingetragen()
    modell(daten, "mistral-eu")["pruefung"]["datum"] = "2026-02-30"
    assert any("pruefung.datum" in f for f in fehler_von(daten)), fehler_von(daten)
