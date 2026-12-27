"""Skill audit (mentor-skills-q62.12): Bericht aus den Protokollen ohne Inhalt für DSB oder Geschäftsführung.

Naht: das Skript des Skills `skills/guardrails/audit/scripts/report.py` als Prozess, wie der Agent es im
Arbeitsordner aufruft. Es liest rules.yaml und jede *.jsonl unter guardrails/protokolle/ (Hook-Protokoll,
Selbsttest, Gateway; Art an den Feldern erkannt), schreibt guardrails/berichte/<datum>.md und gibt JSON aus.
Personen nur als Zahl, 1 bis 4 als „weniger als 5“; kein Login, kein Schlüssel-Alias, kein Rechnername
(Entscheidungen Adrian, 25.12.2026, Notiz am Bead). Spec: docs/specs/2026-12-21-leitplanken.md, Stories 26, 27.
Alle Namen sind erfunden.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKRIPT = ROOT / "skills" / "guardrails" / "audit" / "scripts" / "report.py"
NORDLICHT = ROOT / "guardrails" / "beispiele" / "nordlicht-gmbh" / "rules.yaml"
NAMEN = ("jonas.feld", "mara.ost", "ida.klee", "paul.wiese", "lea.brunn", "tom.hain", "nb-jonas", "key-mara")


def hook(wer, regel, tag="2026-12-10", aktion="sperren", agent="claude-code", **mehr):
    return {"zeit": f"{tag}T09:00:00+00:00", "wer": wer, "agent": agent, "regel": regel, "aktion": aktion,
            "werkzeug": "Bash", **mehr}


def gateway(nutzer, ergebnis, klasse="intern", regel=None, tag="2026-12-11", angefragt="mistral-eu",
            modell="mistral-eu", behandlung="durchlassen", **mehr):
    return {"zeit": f"{tag}T10:00:00+00:00", "ereignis": "einordnung", "anfrage": "a1", "weg": "acompletion",
            "schluessel": f"key-{nutzer}", "team": "vertrieb", "nutzer": nutzer, "schutzklasse": klasse,
            "regel": regel, "behandlung": behandlung, "ergebnis": ergebnis, "modell_angefragt": angefragt,
            "modell": modell, "treffer": {}, **mehr}


def selbsttest(rechner, ok, tag="2026-12-12", agent="claude-code", pruefung="hook sperrt", regel=None):
    return {"zeit": f"{tag}T08:00:00+00:00", "wer": "jonas.feld", "rechner": rechner, "agent": agent,
            "pruefung": pruefung, "regel": regel, "ok": ok}


def regelstand(rechner, stand, tag="2026-12-12", grund="gateway", agent="claude-code"):
    return {"zeit": f"{tag}T07:00:00+00:00", "wer": "jonas.feld", "rechner": rechner, "agent": agent,
            "regelstand": stand, "grund": grund, "kennung": "0123456789abcdef"}


def lege_ab(arbeit: Path, name: str, zeilen: list) -> None:
    ordner = arbeit / "guardrails" / "protokolle"
    (ordner / name).parent.mkdir(parents=True, exist_ok=True)
    (ordner / name).write_text("".join((z if isinstance(z, str) else json.dumps(z)) + "\n" for z in zeilen),
                               encoding="utf-8")


def arbeitsordner(tmp_path: Path) -> Path:
    arbeit = tmp_path / "arbeit"
    (arbeit / "guardrails").mkdir(parents=True)
    shutil.copyfile(NORDLICHT, arbeit / "guardrails" / "rules.yaml")
    return arbeit


def berichte(arbeit: Path, *args: str) -> tuple[int, dict, str]:
    lauf = subprocess.run([sys.executable, str(SKRIPT), "guardrails/rules.yaml", "guardrails/protokolle", *args],
                          capture_output=True, text=True, timeout=60, cwd=arbeit)
    ergebnis = json.loads(lauf.stdout)
    text = (arbeit / ergebnis["report"]).read_text(encoding="utf-8") if ergebnis.get("report") else ""
    return lauf.returncode, ergebnis, text


def test_sperren_je_regel_ohne_namen_und_ohne_selbsttest(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    lege_ab(arbeit, "nb-jonas.jsonl", [hook("jonas.feld", "kein-force-push"), hook("jonas.feld", "kein-force-push"),
                                       hook("mara.ost", "kein-force-push", agent="codex"),
                                       hook("jonas.feld", "kein-force-push", selbsttest=True)])
    code, ergebnis, text = berichte(arbeit)
    assert (code, ergebnis["ok"]) == (0, True)
    zeile = next(z for z in text.splitlines() if "`kein-force-push`" in z)
    assert "| 3 |" in zeile and "weniger als 5" in zeile
    assert ergebnis["hook"]["kein-force-push"] == {"sperren": 3, "gefragt": 0, "personen": "weniger als 5",
                                                   "selbsttest": 1}
    for name in NAMEN:
        assert name not in text and name not in json.dumps(ergebnis)


def test_freigaben_zaehlen_fragen_und_sperren_ohne_person_getrennt(tmp_path):
    """q62.26: Eine Freigabe ist gefragt (die Antwort kennt das Protokoll nicht) oder ohne Person gesperrt."""
    arbeit = arbeitsordner(tmp_path)
    lege_ab(arbeit, "nb.jsonl", [hook("jonas.feld", "kein-rekursives-loeschen", aktion="freigabe", gefragt=True),
                                 hook("mara.ost", "kein-rekursives-loeschen", aktion="freigabe", gefragt=True),
                                 hook("jonas.feld", "kein-rekursives-loeschen", aktion="freigabe", gefragt=False)])
    code, ergebnis, text = berichte(arbeit)
    assert ergebnis["hook"]["kein-rekursives-loeschen"] == {"sperren": 1, "gefragt": 2, "personen": "weniger als 5",
                                                           "selbsttest": 0}
    zeile = next(z for z in text.splitlines() if "`kein-rekursives-loeschen`" in z)
    assert "| 1 | 2 |" in zeile and "erzwungen" in zeile, zeile


def test_regel_des_gateway_schluessels_traegt_ihren_titel_obwohl_sie_nicht_in_rules_yaml_steht(tmp_path):
    """Gefunden im Gesamtlauf q62.14: Der Compiler bindet die Regel mit --gateway selbst ein (compiler.GATEWAY_REGEL);
    der Bericht nannte ihre Sperren „nicht mehr in rules.yaml“."""
    arbeit = arbeitsordner(tmp_path)
    lege_ab(arbeit, "nb.jsonl", [hook("jonas.feld", "kein-gateway-schluessel-lesen")])
    code, _, text = berichte(arbeit)
    zeile = next(z for z in text.splitlines() if "`kein-gateway-schluessel-lesen`" in z)
    assert code == 0 and "nicht mehr in rules.yaml" not in zeile and "erzwungen" in zeile, zeile


def test_gateway_je_schutzklasse_mit_fremden_modellen(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    leute = ["jonas.feld", "mara.ost", "ida.klee", "paul.wiese", "lea.brunn", "tom.hain"]
    zeilen = [gateway(n, "durchgelassen") for n in leute]
    zeilen += [gateway("mara.ost", "verweigert", klasse="nie", regel="keine-emotionserkennung",
                       behandlung="verweigern", modell=None)]
    zeilen += [gateway("ida.klee", "umgeleitet", klasse="personenbezogen", regel="personenbezogen-in-der-eu",
                       behandlung="umleiten", angefragt="claude-us", modell="mistral-eu")]
    zeilen += [gateway("tom.hain", "verweigert", klasse=None, angefragt="nicht-eingetragen", modell=None,
                       behandlung=None)]
    zeilen += [{"zeit": "2026-12-11T10:00:05+00:00", "ereignis": "ende", "anfrage": "a1", "weg": None,
                "schluessel": "key-jonas", "team": None, "nutzer": "jonas.feld", "modell": "mistral-eu", "status": "ok"}]
    lege_ab(arbeit, "gateway.jsonl", zeilen)
    code, ergebnis, text = berichte(arbeit)
    assert code == 0
    assert ergebnis["gateway"]["anfragen"] == 9
    assert ergebnis["gateway"]["ergebnis"] == {"durchgelassen": 6, "umgeleitet": 1, "verweigert": 2}
    assert ergebnis["gateway"]["schutzklassen"]["intern"]["personen"] == "6"
    assert ergebnis["gateway"]["schutzklassen"]["nie"] == {"anfragen": 1, "durchgelassen": 0, "umgeleitet": 0,
                                                           "verweigert": 1, "personen": "weniger als 5"}
    assert ergebnis["gateway"]["vor_der_einordnung"] == 1
    assert ergebnis["gateway"]["nicht_eingetragen"] == {"anfragen": 1, "personen": "weniger als 5"}
    assert ergebnis["gateway"]["modelle"] == {"mistral-eu": 7}
    assert "Nicht eingetragene Modelle" in text
    for name in NAMEN:
        assert name not in text and name not in json.dumps(ergebnis)


def test_selbsttest_zaehlt_den_letzten_lauf_je_rechner_ohne_rechnernamen(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    lege_ab(arbeit, "selbsttest-a.jsonl", [selbsttest("nb-jonas", False, tag="2026-12-01", agent="codex",
                                                       pruefung="version"),
                                           selbsttest("nb-jonas", True, tag="2026-12-12")])
    lege_ab(arbeit, "selbsttest-b.jsonl", [selbsttest("nb-mara", True, tag="2026-12-05"),
                                           selbsttest("nb-mara", False, tag="2026-12-05", agent="codex",
                                                      pruefung="version")])
    lege_ab(arbeit, "selbsttest-c.jsonl", [selbsttest("nb-ida", True, tag="2026-12-09"),
                                           selbsttest("nb-ida", None, tag="2026-12-09", pruefung="live")])
    code, ergebnis, text = berichte(arbeit)
    assert code == 0
    assert ergebnis["selftest"] == {"rechner": 3, "gruen": 1, "rot": 1, "offen": 1, "aeltester_lauf": "2026-12-05",
                                    "rot_je_pruefung": {"codex: version": 1}}
    assert "codex: version" in text
    for name in NAMEN:
        assert name not in text and name not in json.dumps(ergebnis)


def test_nur_regeln_mit_begruendung_und_offenem_vorschlag(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    lege_ab(arbeit, "nb-jonas.jsonl", [hook("jonas.feld", "kein-force-push")])
    code, ergebnis, text = berichte(arbeit)
    assert ergebnis["rule_only"] == ["keine-kundendaten-im-chat"]
    abschnitt = text.split("## Nur Regel", 1)[1]
    assert "`keine-kundendaten-im-chat`" in abschnitt and "- Vorschlag: offen" in abschnitt
    assert "Freigaben" in text.split("## Nicht erfasst", 1)[1]


def test_zeitraum_grenzt_ein(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    lege_ab(arbeit, "nb-jonas.jsonl", [hook("jonas.feld", "kein-force-push", tag="2026-11-30"),
                                       hook("jonas.feld", "kein-force-push", tag="2026-12-01"),
                                       hook("jonas.feld", "kein-force-push", tag="2026-12-31")])
    code, ergebnis, _ = berichte(arbeit, "--from", "2026-12-01", "--to", "2026-12-30")
    assert ergebnis["hook"]["kein-force-push"]["sperren"] == 1
    assert ergebnis["report"] == "guardrails/berichte/2026-12-30.md"


def test_dieselbe_datei_zweimal_zaehlt_einmal_und_kaputte_zeilen_werden_gemeldet(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    zeilen = [hook("jonas.feld", "kein-force-push"), "{kaputt", json.dumps({"zeit": "2026-12-10", "x": 1})]
    lege_ab(arbeit, "nb-jonas.jsonl", zeilen)
    lege_ab(arbeit, "kopie/nb-jonas.jsonl", zeilen)
    code, ergebnis, text = berichte(arbeit)
    assert ergebnis["hook"]["kein-force-push"]["sperren"] == 1
    assert ergebnis["unreadable"] == 2 and "2 Zeilen" in text


def test_ohne_protokolle_kein_bericht(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    code, ergebnis, _ = berichte(arbeit)
    assert (code, ergebnis["ok"]) == (1, False)
    assert any("guardrails/protokolle" in f for f in ergebnis["errors"])
    assert not (arbeit / "guardrails" / "berichte").exists()


def test_ungueltiges_regelwerk_kein_bericht(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    (arbeit / "guardrails" / "rules.yaml").write_text("version: 1\nregeln: []\n", encoding="utf-8")
    lege_ab(arbeit, "nb-jonas.jsonl", [hook("jonas.feld", "kein-force-push")])
    code, ergebnis, _ = berichte(arbeit)
    assert (code, ergebnis["ok"]) == (1, False) and ergebnis["errors"]


def test_zeilen_ohne_person_zaehlen_keine_person(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    leute = ["jonas.feld", "mara.ost", "ida.klee", "paul.wiese", "lea.brunn"]
    lege_ab(arbeit, "nb.jsonl", [hook(n, "kein-force-push") for n in leute] + [hook(None, "kein-force-push")])
    lege_ab(arbeit, "gateway.jsonl", [gateway(None, "durchgelassen", schluessel=None)])
    code, ergebnis, _ = berichte(arbeit)
    assert ergebnis["hook"]["kein-force-push"]["personen"] == "5"
    assert ergebnis["gateway"]["schutzklassen"]["intern"]["personen"] == "0"


def test_spaetere_kopie_derselben_datei_zaehlt_die_gemeinsamen_zeilen_einmal(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    frueh = [hook("jonas.feld", "kein-force-push"), hook("jonas.feld", "kein-force-push")]
    lege_ab(arbeit, "november/nb-jonas.jsonl", frueh)
    lege_ab(arbeit, "dezember/nb-jonas.jsonl", frueh + [hook("jonas.feld", "kein-force-push", tag="2026-12-20")])
    code, ergebnis, _ = berichte(arbeit)
    assert ergebnis["hook"]["kein-force-push"]["sperren"] == 3


def test_zeit_ohne_text_ist_unlesbar_und_kein_absturz(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    kaputt = {**hook("jonas.feld", "kein-force-push"), "zeit": 20261201}
    lege_ab(arbeit, "nb.jsonl", [hook("jonas.feld", "kein-force-push"), kaputt,
                                 {**selbsttest("nb-jonas", True), "zeit": 20261212}])
    (arbeit / "guardrails" / "protokolle" / "ordner.jsonl").mkdir()
    code, ergebnis, _ = berichte(arbeit)
    assert (code, ergebnis["unreadable"]) == (0, 2)


def test_neu_eingetragene_modelle_im_zeitraum(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    lege_ab(arbeit, "nb.jsonl", [hook("jonas.feld", "kein-force-push", tag="2026-12-28")])
    code, ergebnis, text = berichte(arbeit, "--from", "2026-12-25", "--to", "2026-12-31")
    assert set(ergebnis["models"]) == {"claude-eu", "mistral-large", "ionos-llama"}
    assert all(m["new"] is False for m in ergebnis["models"].values())
    code, ergebnis, text = berichte(arbeit, "--from", "2026-12-01", "--to", "2026-12-31")
    assert all(m["new"] is True for m in ergebnis["models"].values())
    assert "## Eingetragene Modelle" in text


def test_regelstand_zaehlt_den_letzten_start_je_rechner_ohne_rechnernamen(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    lege_ab(arbeit, "regelstand-a.jsonl", [regelstand("nb-jonas", "veraltet", tag="2026-12-01"),
                                           regelstand("nb-jonas", "aktuell", tag="2026-12-12")])
    lege_ab(arbeit, "regelstand-b.jsonl", [regelstand("nb-mara", "aktuell", tag="2026-12-02"),
                                           regelstand("nb-mara", "veraltet", tag="2026-12-10", grund="dateien",
                                                      agent="codex")])
    lege_ab(arbeit, "regelstand-c.jsonl", [regelstand("nb-ida", "ungeprueft", grund="gateway-nicht-erreichbar")])
    code, ergebnis, text = berichte(arbeit)
    assert code == 0
    assert ergebnis["rule_state"] == {"rechner": 3, "aktuell": 1, "veraltet": 1, "ungeprueft": 1,
                                      "veraltet_je_grund": {"dateien": 1}}
    assert "## Regelstand je Rechner" in text and "Regelstand 3" in text
    for name in NAMEN:
        assert name not in text and name not in json.dumps(ergebnis)


def test_regelstand_ein_veralteter_agent_macht_den_rechner_veraltet(tmp_path):
    arbeit = arbeitsordner(tmp_path)
    lege_ab(arbeit, "regelstand.jsonl", [regelstand("nb-jonas", "veraltet", tag="2026-12-10", grund="dateien",
                                                    agent="codex"),
                                         regelstand("nb-jonas", "aktuell", tag="2026-12-12"),
                                         regelstand("nb-mara", "ungeprueft", tag="2026-12-10", agent="codex",
                                                    grund="gateway-nicht-erreichbar"),
                                         regelstand("nb-mara", "aktuell", tag="2026-12-12")])
    code, ergebnis, _ = berichte(arbeit)
    assert code == 0
    assert ergebnis["rule_state"] == {"rechner": 2, "aktuell": 0, "veraltet": 1, "ungeprueft": 1,
                                      "veraltet_je_grund": {"dateien": 1}}
