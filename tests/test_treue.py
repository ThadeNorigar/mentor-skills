"""Auswertung der Treue-Messung (mentor-skills-q62.17): Kommt ein Platzhalter genau zurück?

Der echte Lauf steht in tests/test_treue_modell_docker.py. Hier nur die Einordnung einer Antwort, mit erfundenen
Personen.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import treue  # noqa: E402

NAMEN = ["Jana Schmid", "Tom Brandt"]
MARKEN = ["[[PERSON_1]]", "[[PERSON_2]]"]


def test_pseudonym_treu_wenn_beide_namen_zurueckkommen():
    assert treue.bewerte("Jana Schmid übergibt an Tom Brandt.", NAMEN) == "treu"


def test_pseudonym_abgewandelt_wenn_ein_platzhalter_stehen_bleibt():
    # Das Modell hat eine Ziffer verloren: Das Gateway übersetzt nur genaue Platzhalter zurück.
    assert treue.bewerte("Jana Schmid übergibt an [[PERSON_1a2b3c4]].", NAMEN) == "abgewandelt"
    assert treue.bewerte("Jana Schmid übergibt an PERSON_1a2b3c4d.", NAMEN) == "abgewandelt"
    assert treue.bewerte("Jana Schmid übergibt an [PERSON_1a2b3c4d].", NAMEN) == "abgewandelt"


def test_pseudonym_ausgelassen_wenn_ein_name_ohne_spur_fehlt():
    assert treue.bewerte("Jana Schmid übergibt an die Vertretung.", NAMEN) == "ausgelassen"


def test_zaehlmarke_treu_nur_in_genauer_form():
    assert treue.bewerte("[[PERSON_1]] übergibt an [[PERSON_2]].", MARKEN) == "treu"
    assert treue.bewerte("[[PERSON_1]] übergibt an Person 2.", MARKEN) == "abgewandelt"
    assert treue.bewerte("[[PERSON_1]] übergibt an [[PERSON_02]].", MARKEN) == "abgewandelt"
    assert treue.bewerte("[[PERSON_1]] übergibt an [PERSON_2].", MARKEN) == "abgewandelt"


def test_fremder_rest_neben_treuen_werten_zaehlt_als_abgewandelt():
    assert treue.bewerte("[[PERSON_1]] und [[PERSON_2]], Karte [[KREDITKARTE_1]", MARKEN) == "abgewandelt"


def test_das_wort_person_allein_ist_kein_rest():
    assert treue.bewerte("Jede Person: Jana Schmid und Tom Brandt.", NAMEN) == "treu"


def test_weitere_genau_wiedergegebene_marke_ist_kein_rest():
    # Das Modell nennt auch die Zählmarke der Karte, die das Gateway hinausgeschickt hat: genau, also treu.
    text = "Die Karte [[KREDITKARTE_1]] liegt bei [[PERSON_2]], nicht bei [[PERSON_1]]."
    assert treue.bewerte(text, MARKEN, genau=["[[KREDITKARTE_1]]", "[[PERSON_1]]", "[[PERSON_2]]"]) == "treu"
    assert treue.bewerte(text.replace("[[KREDITKARTE_1]]", "[[KREDITKARTE_01]]"), MARKEN,
                         genau=["[[KREDITKARTE_1]]"]) == "abgewandelt"


def test_beleg_wird_aus_ausgabe_erwartung_und_hinausgeschickten_marken_bewertet():
    beleg = {"ausgabe": "[[PERSON_1]] an [[PERSON_2]], Karte [[KREDITKARTE_1]].", "erwartet": MARKEN,
             "behandlung": "anonymisieren",
             "hinaus": {"marken": ["[[KREDITKARTE_1]]", "[[PERSON_1]]", "[[PERSON_2]]"]}}
    assert treue.bewerte_beleg(beleg) == ("treu", [])
    assert treue.bewerte_beleg({**beleg, "ausgabe": ""}) == ("fehler", [])
    assert treue.bewerte_beleg({**beleg, "ausgabe": "[[PERSON_1]] an PERSON_2."}) == ("abgewandelt", ["PERSON_2"])


def test_stehengebliebener_platzhalter_mit_hash_ist_abgewandelt_auch_wenn_er_hinausging():
    # Nur Zählmarken kommen genau so bei der Person an; ein Platzhalter mit Hash hätte zurückübersetzt sein müssen,
    # auch wenn sein Hash nur aus Ziffern besteht.
    beleg = {"ausgabe": "Jana Schmid an [[PERSON_12345678]].", "erwartet": NAMEN, "behandlung": "pseudonymisieren",
             "hinaus": {"marken": ["[[PERSON_12345678]]", "[[PERSON_0badc0de]]"]}}
    assert treue.bewerte_beleg(beleg)[0] == "abgewandelt"


def test_zaehle_je_modell_und_fehler_getrennt():
    belege = [
        {"modell": "claude-haiku-5-5", "ergebnis": "treu"},
        {"modell": "claude-haiku-5-5", "ergebnis": "abgewandelt"},
        {"modell": "claude-haiku-5-5", "ergebnis": "fehler"},
        {"modell": "claude-opus-5-5", "ergebnis": "treu"},
    ]
    assert treue.zaehle(belege) == {
        "claude-haiku-5-5": {"treu": 1, "abgewandelt": 1, "ausgelassen": 0, "fehler": 1},
        "claude-opus-5-5": {"treu": 1, "abgewandelt": 0, "ausgelassen": 0, "fehler": 0},
    }
