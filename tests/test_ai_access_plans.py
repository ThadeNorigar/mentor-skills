"""Fakten der Paketliste aus der Mistral-Recherche (mentor-skills-8jf.4).

Quelle: docs/research/2026-12-13-mistral-wege.md, für Claude Team
docs/research/2026-12-13-mail-skillset-firma.md (DPF-Liste vom 13.12.2026).
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLANS = ROOT / "skills" / "base" / "ai-access" / "plans.md"
CASES = ROOT / "tests" / "cases"
SKILLS = ROOT / "skills"

MISTRAL_PLANS = ["Mistral Vibe Team", "OpenCode + Mistral API (EU)"]


def _plans() -> str:
    return PLANS.read_text(encoding="utf-8")


def _section(heading: str) -> str:
    m = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", _plans(), re.M | re.S)
    assert m, f"plans.md: Abschnitt '## {heading}' fehlt"
    return m.group(1)


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def _list_date() -> str:
    m = re.search(r"^List date: \*\*(\d{4}-\d{2}-\d{2})\*\*", _plans(), re.M)
    assert m, "plans.md: Listendatum fehlt"
    return m.group(1)


def test_listendatum_nicht_aelter_als_der_juengste_beleg():
    belege = re.findall(r"evidence (\d{4}-\d{2}-\d{2})", _plans())
    assert belege, "plans.md nennt keinen Beleg mit Datum"
    assert _list_date() >= max(belege)


def test_testfaelle_pruefen_gegen_das_aktuelle_listendatum():
    gefunden = []
    for case in sorted(CASES.glob("*.yaml")):
        for datum in re.findall(r"plan_list_version: \"?(\d{4}-\d{2}-\d{2})", case.read_text("utf-8")):
            gefunden.append((case.name, datum))
    assert gefunden, "kein Testfall prüft plan_list_version"
    assert all(datum == _list_date() for _, datum in gefunden), gefunden


def test_kiro_ohne_mistral_und_ohne_eigene_endpunkte():
    kiro = _flat(_section("Kiro Enterprise (Frankfurt)"))
    assert "no Mistral model" in kiro
    assert "own keys or endpoints" in kiro
    assert "evidence 2026-12-13" in kiro


def test_mistral_api_eu_nur_ueber_die_eu_adresse():
    for plan in MISTRAL_PLANS:
        text = _flat(_section(plan))
        region = re.search(r"- Expected (?:region|endpoint): (.*?)(?= - |$)", text)
        assert region and "`api.eu.mistral.ai`" in region.group(1), plan
        assert "`api.mistral.ai`" in text, f"{plan}: nennt die Adresse ohne EU-Zusage nicht"
        assert "evidence 2026-12-13" in text, plan


def test_aufpreis_der_eu_adresse_ohne_betrag():
    text = _flat(_section("OpenCode + Mistral API (EU)"))
    assert "surcharge" in text
    assert not re.search(r"\d+\s*(%|percent|€|\$|EUR|USD)", text), "Betrag gegen ADR 0013"


def test_kein_satz_legt_fuer_die_mistral_api_die_eu_ohne_eu_adresse_nahe():
    for datei in SKILLS.rglob("*.md"):
        for zeile in datei.read_text("utf-8").splitlines():
            if re.search(r"EU/EEA|EEA", zeile) and "mistral" in zeile.lower():
                assert "api.eu.mistral.ai" in zeile, f"{datei}: {zeile}"
    vibe = _flat(_section("Mistral Vibe Team"))
    assert not re.search(r"Expected region: EU/EEA\. Read", vibe)


def test_firmen_gateway_claude_code_nur_claude_und_feste_version():
    text = _flat(_section("Company gateway"))
    assert "only Claude models" in text
    assert "fixed version" in text
    assert "evidence 2026-12-13" in text


def test_claude_team_ohne_dpf_deshalb_scc():
    text = _flat(_section("Claude Team"))
    assert "Data Privacy Framework" in text
    assert "not certified" in text
    assert "evidence 2026-12-13" in text
