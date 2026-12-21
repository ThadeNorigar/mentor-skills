"""Nachmessen von Einzelausreißern in scripts/lauf.py (mentor-skills-h9m.27), ohne Modell.

Ein Fall unter seiner Quote wird bis 9 Läufe insgesamt nachgemessen. Rot ist er erst, wenn er
über alle Läufe mehr als einen Ausreißer neben seiner anteiligen Quote hat. Die Einzelläufe
liefert hier eine Attrappe statt Claude Code.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import lauf  # noqa: E402


def fall(id_, runs=3, quota=None):
    return {"id": id_, "runs": runs, "quota": runs if quota is None else quota, "script": ["Hallo"], "note": ""}


def attrappe(rote):
    """Einzellauf ohne Modell: rot genau die Läufe in rote[id]."""
    aufrufe = []

    def ausfuehren(s, c, n, skills):
        aufrufe.append((c["id"], n))
        return {"suite": s["name"], "id": c["id"], "run": n, "ok": n not in rote.get(c["id"], ()),
                "checks": [], "first": "-", "sec": 0, "reads": [], "denied": 0, "dir": "(entfernt)"}

    return ausfuehren, aufrufe


def durchlauf(faelle, rote, nachmessen=True):
    suite = {"name": "probe", "cases": faelle}
    jobs = [(suite, c, n, []) for c in faelle for n in range(1, c["runs"] + 1)]
    ausfuehren, aufrufe = attrappe(rote)
    records, nach = lauf.durchlauf(jobs, ausfuehren, parallel=2, nachmessen=nachmessen, melden=lambda _: None)
    urteile = {c["id"]: lauf.urteil(c, [r["ok"] for r in records if r["id"] == c["id"]],
                                    nach.get(("probe", c["id"])))
               for c in faelle}
    return records, nach, urteile, aufrufe


def test_einzelausreisser_wird_nachgemessen_und_endet_gruen():
    records, nach, urteile, aufrufe = durchlauf([fall("ausreisser")], {"ausreisser": {2}})
    assert sorted(n for i, n in aufrufe if i == "ausreisser") == list(range(1, 10))
    assert nach == {("probe", "ausreisser"): (2, 3)}
    assert urteile["ausreisser"] == "bestanden"
    assert sum(r["ok"] for r in records) == 8


def test_auch_ueber_neun_laeufe_unter_quote_endet_rot():
    _, nach, urteile, aufrufe = durchlauf([fall("wackelt")], {"wackelt": {1, 5, 8}})
    assert len(aufrufe) == 9
    assert nach == {("probe", "wackelt"): (2, 3)}
    assert urteile["wackelt"] == "nicht bestanden"


def test_aussichtslose_erste_runde_wird_nicht_nachgemessen():
    # Quote 3 von 3: 8 von 9 nötig, zwei Rote in der ersten Runde machen das unerreichbar
    _, nach, urteile, aufrufe = durchlauf([fall("kaputt")], {"kaputt": {1, 3}})
    assert len(aufrufe) == 3
    assert nach == {}
    assert urteile["kaputt"] == "nicht bestanden"


def test_nachgemessene_laeufe_tragen_die_erste_runde():
    records, *_ = durchlauf([fall("ausreisser"), fall("gruen")], {"ausreisser": {2}})
    assert {tuple(r["erste_runde"]) for r in records if r["id"] == "ausreisser"} == {(2, 3)}
    assert all("erste_runde" not in r for r in records if r["id"] == "gruen")


def test_gruener_fall_wird_nicht_nachgemessen():
    _, nach, urteile, aufrufe = durchlauf([fall("gruen"), fall("teil", runs=6, quota=4)], {"teil": {1, 6}})
    assert len(aufrufe) == 9
    assert nach == {}
    assert urteile == {"gruen": "bestanden", "teil": "bestanden"}


def test_anteilige_quote_mit_einem_ausreisser():
    # 6 Läufe, Quote 4: anteilig 6 von 9, ein Ausreißer frei, also 5 nötig
    assert lauf.noetig_gesamt(fall("x", runs=6, quota=4), 9) == 5
    assert lauf.noetig_gesamt(fall("x"), 9) == 8
    assert lauf.noetig_gesamt(fall("x", runs=3, quota=1), 9) == 2
    assert lauf.noetig_gesamt(fall("x", runs=6, quota=3), 9) == 4  # 4,5 aufgerundet, nicht gebankrundet


def test_ohne_nachmessen_bleibt_die_erste_runde_das_urteil():
    _, nach, urteile, aufrufe = durchlauf([fall("ausreisser")], {"ausreisser": {2}}, nachmessen=False)
    assert len(aufrufe) == 3
    assert nach == {}
    assert urteile["ausreisser"] == "nicht bestanden"


def test_ab_neun_laeufen_gibt_es_nichts_nachzumessen():
    _, nach, urteile, aufrufe = durchlauf([fall("lang", runs=9)], {"lang": {3}})
    assert len(aufrufe) == 9
    assert nach == {}
    assert urteile["lang"] == "nicht bestanden"


def test_schalter_und_ausgabe_nennen_die_nachgemessenen(capsys):
    assert "--ohne-nachmessen" in lauf.parser().format_help()
    suite = {"name": "probe", "cases": [fall("ausreisser")]}
    records = [{"suite": "probe", "id": "ausreisser", "run": n, "ok": n != 2, "checks": [], "first": "-",
                "sec": 0, "reads": [], "denied": 0, "dir": "/tmp/x" if n == 2 else "(entfernt)"}
               for n in range(1, 10)]
    nach = {("probe", "ausreisser"): (2, 3)}
    lauf.nachgemessene_melden([suite], records, nach)
    out = capsys.readouterr().out
    assert "Nachgemessen" in out and "probe/ausreisser" in out and "2 von 3" in out and "8 von 9" in out
    bericht = lauf.render_report([suite], records, True, "attrappe", nach)
    assert "nachgemessen" in bericht and "erste Runde 2 von 3" in bericht


def test_runs_von_hand_aendert_die_toleranz_nicht():
    """qnb.26, Befund 3: Mit --runs 1 wurde aus Quote 4 von 6 die Quote 1 von 1, nachgemessen also 8 von 9
    statt 5 von 9. Die Toleranz rechnet mit der Quote aus der Falldatei."""
    c = fall("x", runs=6, quota=4)
    lauf.runs_setzen(c, 1)
    assert (c["runs"], c["quota"]) == (1, 1)
    assert lauf.noetig_gesamt(c, 9) == 5
    c = fall("y")
    lauf.runs_setzen(c, 1)
    assert lauf.noetig_gesamt(c, 9) == 8
