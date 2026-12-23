"""Paket OpenCode + Azure Foundry (Data Zone EU) (mentor-skills-8jf.5, ADR 0014).

Quelle: docs/research/2026-12-21-azure-foundry-paket.md, dazu
docs/research/2026-12-13-mistral-wege.md und 2026-11-18-ki-zugang-eu.md.
"""

import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PLANS = ROOT / "skills" / "base" / "ai-access" / "plans.md"
ADVICE = ROOT / "skills" / "base" / "ai-access" / "advice.md"
CASES = ROOT / "tests" / "cases" / "ai-access.yaml"
START = ROOT / "tests" / "fixtures" / "start"

PLAN = "OpenCode + Azure Foundry (Data Zone EU)"
FELDER = [
    "Runs in",
    "Model provider",
    "Expected",
    "Read",
    "DPA",
    "Training switch",
    "Independence",
    "Setup effort",
    "Setup",
    "Note",
]


def _section(path: Path, heading: str) -> str:
    m = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", path.read_text("utf-8"), re.M | re.S)
    assert m, f"{path.name}: Abschnitt '## {heading}' fehlt"
    return m.group(1)


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def _kopf(name: str) -> str:
    """Zeilenanfang eines Feldes: `Expected` hat einen Zusatz, `Runs in` folgt bei Firmenpaketen
    auf „Company only.“, alle anderen stehen wörtlich mit Doppelpunkt."""
    if name == "Expected":
        return r"^- Expected [^:]*:"
    if name == "Runs in":
        return r"^- (?:Company only\. )?Runs in:"
    return rf"^- {re.escape(name)}:"


def _feld(text: str, name: str) -> str:
    m = re.search(rf"{_kopf(name)}(.*?)(?=^- |\Z)", text, re.M | re.S)
    assert m, f"{PLAN}: Feld '{name}' fehlt"
    return _flat(m.group(1))


def test_paket_hat_die_felder_der_anderen_in_ihrer_reihenfolge():
    text = _section(PLANS, PLAN)
    starts = []
    for name in FELDER:
        m = re.search(_kopf(name), text, re.M)
        assert m, f"{PLAN}: Feld '{name}' fehlt"
        starts.append(m.start())
    assert starts == sorted(starts), "Felder nicht in der Reihenfolge der anderen Pakete"


def test_nur_ueber_die_firmen_ki():
    assert _flat(_section(PLANS, PLAN)).lstrip().startswith("- Company only.")


def test_lesefeld_ist_baseurl_in_opencode_json_mit_der_v1_adresse():
    read = _feld(_section(PLANS, PLAN), "Read")
    assert "`opencode.json`" in read and "`baseURL`" in read
    assert "services.ai.azure.com/openai/v1" in read


def test_data_zone_standard_eu_und_nie_global_standard_im_setup():
    text = _section(PLANS, PLAN)
    expected = _feld(text, "Expected")
    assert "Data Zone Standard" in expected
    assert '"Standard" in an EU region' in expected
    assert "`region: EU (confirmed)`" in expected
    setup = _feld(text, "Setup")
    assert re.search(r"never .*Global Standard", setup), "Setup warnt nicht vor Global Standard"


def test_partnermodell_in_foundry_ist_nicht_dieses_paket():
    provider = _feld(_section(PLANS, PLAN), "Model provider")
    assert '"sold by Azure"' in provider and "unknown plan" in provider


def test_unabhaengigkeit_niedrig_wegen_cloud_act():
    independence = _feld(_section(PLANS, PLAN), "Independence")
    assert independence.lstrip().startswith("low")
    assert "CLOUD Act" in independence


def test_microsoft_als_auftragsverarbeiter_mit_dpf_und_missbrauchspruefung():
    text = _flat(_section(PLANS, PLAN))
    assert "Microsoft" in _feld(_section(PLANS, PLAN), "Model provider")
    assert "Data Privacy Framework" in text
    assert "abuse monitoring" in text.lower() and "account team" in text
    assert "eligible program" in text and "2027-01-15" in text
    assert "203" in text, "Hinweis zum Berufsgeheimnis fehlt"
    assert "evidence 2026-12-21" in text


def test_keine_echte_ressource_und_kein_betrag():
    text = _section(PLANS, PLAN)
    for host in re.findall(r"([a-z0-9<>-]+)\.(?:services\.ai|openai)\.azure\.com", text):
        assert host == "<resource>", f"echter Ressourcenname: {host}"
    assert "without the resource name" in _flat(text)
    assert not re.search(r"\d+\s*(%|percent|€|\$|EUR|USD)", text), "Betrag gegen ADR 0013"


def test_frage_1_fuehrt_azure_zum_neuen_paket_nicht_zum_unbekannten():
    frage = re.search(r"^1\. \*\*Company AI:\*\*(.*?)(?=^2\. )", ADVICE.read_text("utf-8"), re.M | re.S)
    assert frage, "Frage 1 fehlt"
    zeilen = re.findall(r"^\s*- (.*?)(?=^\s*- |\Z)", frage.group(1), re.M | re.S)
    azure = [z for z in zeilen if "Azure" in z]
    assert azure, "Frage 1 nennt Azure nicht"
    assert all(_flat(f"**{PLAN}**") in _flat(z) and "sold by Azure" in z for z in azure), azure
    unbekannt = [z for z in zeilen if "unknown plan" in z]
    assert unbekannt and not any(re.search(r"Azure|Foundry", z) for z in unbekannt)


def test_rangliste_fuehrt_das_paket_mit_eu_place():
    # Modellweg je Paket steht seit q62.4 in der Matrix, die Rangfolge nur noch in advice.md.
    from test_matrix import plan_routes, routes

    stay = _section(ADVICE, "Stay or switch")
    assert re.search(rf"^\| \d+ \| {re.escape(PLAN)} \|$", stay, re.M)
    assert routes()[plan_routes()[PLAN]] == "eu-place"


def test_testfall_azure_freigegeben_empfiehlt_das_paket_und_liest_baseurl():
    faelle = yaml.safe_load(CASES.read_text("utf-8"))["cases"]
    fall = next((f for f in faelle if f["id"] == "firmen-azure"), None)
    assert fall, "Testfall firmen-azure fehlt"
    erwartet = " ".join(fall["expect"]["text"])
    assert "recommendation: OpenCode \\+ Azure Foundry \\(Data Zone EU\\)" in erwartet
    assert "services\\.ai\\.azure\\.com" in erwartet
    konfig = json.loads((START / fall["start"] / "opencode.json").read_text("utf-8"))
    base = next(iter(konfig["provider"].values()))["options"]["baseURL"]
    assert re.fullmatch(r"https://[a-z0-9-]+\.services\.ai\.azure\.com/openai/v1", base)
    assert "erfunden" in base or "beispiel" in base, "Ressourcenname muss erkennbar erfunden sein"
