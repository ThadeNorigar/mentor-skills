"""Gemeinsame Matrix aus Modellweg, Datenart und Paket (mentor-skills-q62.4).

Eine Datei, skills/base/ai-access/matrix.md, gelesen von ai-access (Untergrenze, Bleiben oder
Wechseln) und den Leitplanken (team-rules, model-register). Die Tests prüfen Aufbau, Ehrlichkeit
bei Pseudonymisierung und Anonymisierung und den Abbau der alten Tabellen in advice.md.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AI_ACCESS = ROOT / "skills" / "base" / "ai-access"
MATRIX = AI_ACCESS / "matrix.md"
ADVICE = AI_ACCESS / "advice.md"
PLANS = AI_ACCESS / "plans.md"
SKILL = AI_ACCESS / "SKILL.md"

ROUTES = ["0", "1", "2", "3", "4"]
ANSWERS = {"contract": 1, "eu-place": 2, "eu-company": 3}
DATA_KINDS = ["business", "sensitive", "customer-clause", "classified", "never"]
CELLS = {"no", "fits", "on site", "IT"}
TREATMENT = {"same floor", "no"}


def _text() -> str:
    return MATRIX.read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def _section(text: str, heading: str) -> str:
    m = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert m, f"Abschnitt '## {heading}' fehlt"
    return m.group(1)


def _table(section: str) -> list[dict[str, str]]:
    rows = [line for line in section.splitlines() if line.lstrip().startswith("|")]
    assert len(rows) > 2, "Tabelle fehlt"
    head = [c.strip() for c in rows[0].strip().strip("|").split("|")]
    out = []
    for line in rows[2:]:
        cells = [c.strip().strip("`*") for c in line.strip().strip("|").split("|")]
        out.append(dict(zip(head, cells)))
    return out


def routes() -> dict[str, str]:
    """Modellweg -> Antwort auf Frage 3 der Paketberatung."""
    return {r["Route"]: r["Answer to question 3"] for r in _table(_section(_text(), "Model routes"))}


def data_kinds() -> dict[str, dict[str, str]]:
    return {r["Data category"]: r for r in _table(_section(_text(), "Data category and route"))}


def plan_routes() -> dict[str, str]:
    return {r["Plan"]: r["Route"] for r in _table(_section(_text(), "Plans"))}


def test_fuenf_modellwege_mit_der_antwort_der_paketberatung():
    r = routes()
    assert list(r) == ROUTES
    for answer, route in ANSWERS.items():
        assert r[str(route)] == answer
    assert "unsuitable" in r["0"] and "IT" in r["4"]


def test_zeilen_je_datenart_mit_allen_modellwegen_und_den_zwei_behandlungen():
    kinds = data_kinds()
    assert list(kinds) == DATA_KINDS
    for kind, row in kinds.items():
        for route in ROUTES:
            assert row[route] in CELLS, f"{kind}, Modellweg {route}: {row[route]!r}"
        assert row["Pseudonymised"] in TREATMENT, kind
        assert row["Anonymised"] in TREATMENT, kind
        assert row["Source"], f"{kind}: Quelle fehlt"


def test_verbrauchertarif_passt_nie_und_ai_act_artikel_5_auf_keinem_weg():
    kinds = data_kinds()
    assert all(row["0"] == "no" for row in kinds.values())
    never = kinds["never"]
    assert all(never[r] == "no" for r in ROUTES)
    assert never["Pseudonymised"] == never["Anonymised"] == "no"
    assert "Art. 5" in never["Source"]


def test_untergrenzen_wie_die_paketberatung_sie_braucht():
    kinds = data_kinds()
    assert [r for r in ROUTES if kinds["business"][r] == "fits"] == ["1", "2", "3", "4"]
    assert [r for r in ROUTES if kinds["customer-clause"][r] == "fits"] == ["3", "4"]
    assert all(kinds["sensitive"][r] == "on site" for r in ["1", "2", "3", "4"])
    assert [r for r in ROUTES if kinds["classified"][r] != "no"] == ["4"]
    assert kinds["classified"]["4"] == "IT"


def test_pseudonymisieren_und_anonymisieren_senken_die_untergrenze_nicht():
    for kind, row in data_kinds().items():
        if kind in ("classified", "never"):
            assert row["Pseudonymised"] == row["Anonymised"] == "no", kind
        else:
            assert row["Pseudonymised"] == row["Anonymised"] == "same floor", kind


def test_ehrlich_was_pseudonymisierung_und_anonymisierung_schuetzen():
    pseudo = _flat(_section(_text(), "Pseudonymised"))
    assert "person list" in pseudo and "plain text" in pseudo
    assert "personal data" in pseudo
    anon = _flat(_section(_text(), "Anonymised"))
    assert "rest of the text" in anon and "count marker" in anon
    assert "on-site decision" in anon


def test_vorlage_entscheiden_muessen_dsb_oder_geschaeftsfuehrung():
    head = _flat(_text().split("\n## ", 1)[0])
    assert "template" in head
    assert "data protection officer" in head and "management" in head
    assert "who-decides.md" in head


def test_jedes_paket_aus_plans_md_hat_einen_modellweg():
    headings = re.findall(r"^## (.+)$", PLANS.read_text(encoding="utf-8"), re.M)
    plans = [h for h in headings if h != "Known unsuitable"]
    pr = plan_routes()
    assert sorted(pr) == sorted(plans)
    for plan, route in pr.items():
        assert route in ("1", "2", "3") or route == "as its operator", f"{plan}: {route}"
    assert pr["Company gateway"] == "as its operator"
    assert pr["Claude Team"] == "1"
    assert pr["Goose + Scaleway"] == pr["OpenCode + IONOS AI Model Hub"] == "3"


def test_quellen_der_fakten_genannt():
    sources = _section(_text(), "Sources")
    for quelle in ("2026-12-13-mail-skillset-firma.md", "2026-12-13-mistral-wege.md", "plans.md",
                   "2026-12-23-pseudonymisierung-spike.md"):
        assert quelle in sources, quelle


def test_ai_access_liest_die_matrix():
    assert "matrix.md" in ADVICE.read_text(encoding="utf-8")
    assert "matrix.md" in SKILL.read_text(encoding="utf-8")


def test_abbau_keine_eigene_untergrenze_und_keine_spalte_meets_mehr_in_advice_md():
    advice = ADVICE.read_text(encoding="utf-8")
    assert not re.search(r"^\| (Data|business|customer-clause) \|", advice, re.M), "eigene Untergrenzen-Tabelle"
    assert "Meets" not in advice
    for plan in ("Goose + Scaleway", "Claude Team"):
        assert not re.search(rf"^\|[^|\n]*\| {re.escape(plan)} \| (eu-company|eu-place|contract) \|$", advice, re.M)
