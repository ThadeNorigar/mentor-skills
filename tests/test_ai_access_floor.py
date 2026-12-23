"""Datenart als Untergrenze in der Paketberatung (mentor-skills-8jf.3, ADR 0014).

Die Tabellen in skills/base/ai-access/advice.md dürfen keine Untergrenze unterlaufen: kein Paket in
der Zuordnungstabelle und keine Bleibe-Option in der Rangfolge unter der Stufe, die die Datenart
oder die Antwort zum Betreiber verlangt. Untergrenzen und Modellweg je Paket stehen seit
mentor-skills-q62.4 in skills/base/ai-access/matrix.md (gelesen über tests/test_matrix.py).
"""

import re
from pathlib import Path

from test_matrix import data_kinds, plan_routes, routes

ROOT = Path(__file__).resolve().parents[1]
ADVICE = ROOT / "skills" / "base" / "ai-access" / "advice.md"
PLANS = ROOT / "skills" / "base" / "ai-access" / "plans.md"

LEVELS = ["contract", "eu-place", "eu-company"]  # von schwach nach streng
DATA_KINDS = {"business", "sensitive", "customer-clause", "classified"}


def _section(text: str, heading: str) -> str:
    m = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert m, f"advice.md: Abschnitt '## {heading}' fehlt"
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


def _advice() -> str:
    return ADVICE.read_text(encoding="utf-8")


def _floors() -> dict[str, str]:
    """Untergrenze je Datenart der Paketberatung, abgeleitet aus der Matrix."""
    answer = routes()
    out = {}
    for kind, row in data_kinds().items():
        if kind == "never":
            continue  # nur Leitplanken; die Paketberatung fragt nicht danach
        fits = [r for r in "1234" if row[r] == "fits"]
        if row["1"] == "on site":
            out[kind] = "on site"
        elif not fits or fits[0] == "4":
            out[kind] = "no plan"
        elif fits[0] == "1":
            out[kind] = "none"
        else:
            out[kind] = answer[fits[0]]
    return out


def _meets() -> dict[str, str]:
    answer = routes()
    return {plan: answer.get(route, route) for plan, route in plan_routes().items()}


def _ranking() -> list[str]:
    return [r["Plan"] for r in _table(_section(_advice(), "Stay or switch"))]


def test_vier_datenarten_mit_ihrer_untergrenze():
    floors = _floors()
    assert set(floors) == DATA_KINDS
    assert floors["business"] == "none"
    assert floors["customer-clause"] == "eu-company"
    assert floors["sensitive"] == "on site"  # der Skill setzt selbst keine Stufe
    assert floors["classified"] == "no plan"


def test_jedes_paket_der_rangfolge_hat_eine_gueltige_stufe_und_steht_in_plans_md():
    headings = set(re.findall(r"^## (.+)$", PLANS.read_text(encoding="utf-8"), re.M))
    meets_all = _meets()
    assert sorted(_ranking()) == sorted(meets_all), "Rangfolge und Matrix nennen verschiedene Pakete"
    for plan, meets in meets_all.items():
        assert plan in headings, f"{plan} fehlt in plans.md"
        assert meets in LEVELS or meets == "as its operator", f"{plan}: Stufe {meets}"


def test_zuordnungstabelle_unterlaeuft_keine_untergrenze():
    meets = _meets()
    for row in _table(_section(_advice(), "Which plan")):
        plan, operator = row["Plan"], row["Operator"]
        assert operator in LEVELS, row
        assert LEVELS.index(meets[plan]) >= LEVELS.index(operator), (
            f"{plan} erfüllt nur {meets[plan]}, die Zeile verlangt {operator}"
        )


def test_kundenklausel_laesst_nur_eu_company_zu():
    meets = _meets()
    rows = [r for r in _table(_section(_advice(), "Which plan")) if r["Operator"] == "eu-company"]
    assert rows, "keine Zeile für eu-company"
    assert all(meets[r["Plan"]] == "eu-company" for r in rows)


def test_bleibe_option_achtet_die_untergrenze():
    stay = _section(_advice(), "Stay or switch")
    assert re.search(r"first plan in\s+the ranking that runs in the current agent and \*\*meets the floor\*\*", stay), (
        "Bleibe-Option ohne Untergrenze"
    )
    assert "there is\nno stay option" in stay or "there is no stay option" in stay


def test_verschlusssachen_enden_ohne_paket_mit_verweis_an_die_it():
    question = re.search(r"^2\. \*\*Data:\*\*(.*?)(?=^3\. )", _advice(), re.M | re.S)
    assert question, "Frage 2 nach der Datenart fehlt"
    bullet = re.search(r"^\s*- `classified`:(.*?)(?=^\s*- |\Z)", question.group(1), re.M | re.S)
    assert bullet, "Fall classified fehlt"
    assert re.search(r"\bIT\b", bullet.group(1)) and "No plan" in bullet.group(1)


def test_datenart_kommt_vor_der_betreiber_frage():
    text = _advice()
    assert text.index("**Data:**") < text.index("**Operator:**")


def test_rangfolge_faellt_nach_modellweg_nie_wieder_an():
    pr = plan_routes()
    wege = [int(pr[p]) for p in _ranking() if pr[p].isdigit()]
    assert wege == sorted(wege, reverse=True), "Rangfolge widerspricht dem Modellweg der Matrix"
