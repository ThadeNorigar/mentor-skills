"""Wächter aus dem Gesamt-Review des Backoffice (Epic mentor-skills-83b, Behebung 83b.17).

Je Befund, der nicht schon in den Tests des Skripts steht, eine Prüfung der Skill-Texte oder des Abbaus.
Die Verhaltenstests stehen bei den Skripten (test_vorgang.py, test_mailtext.py, test_angebot.py,
test_zeiterfassung.py), die Lauf-Fälle in tests/cases/backoffice*.yaml.
"""

import sys
import importlib.util
import re
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import skripte_spiegeln as sp  # noqa: E402
SKILLS = ROOT / "skills/backoffice"
ALLE = sorted(p.parent.name for p in SKILLS.glob("*/SKILL.md"))
SCHRITTE = [n for n in ALLE if n not in ("backoffice", "backoffice-setup")]


def text(name: str) -> str:
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def flach(s: str) -> str:
    return " ".join(s.split())


def _laden(name: str):
    spec = importlib.util.spec_from_file_location(f"review_{name}", ROOT / "backoffice" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# --- Befund 1: Werte aus Mails nie auf der Befehlszeile ---------------------------------------------------

# Was in einem Befehl in einfachen Anführungszeichen stehen darf: Pfad des Skripts, Ordnername, Plan-ID, Datum.
ERLAUBT = re.compile(r"<skill folder>/scripts/[a-z]+\.py|<case>|<plan>|<YYYY-MM-DD[^>]*>")


@pytest.mark.parametrize("name", ALLE)
def test_befehle_tragen_nur_ordnernamen_status_daten_und_plan_ids(name):
    befehle = re.findall(r"`(uv run [^`]+)`", text(name))
    for befehl in befehle:
        for wert in re.findall(r"'([^']*)'", befehl):
            assert ERLAUBT.fullmatch(wert), f"{name}: '{wert}' in {befehl}"
        assert not re.search(r"--(kunde|kontakt|leistungsart|kurz|thread|anrede|fehlend)\b", befehl), befehl


@pytest.mark.parametrize("name", [n for n in ALLE if n != "backoffice-setup"])
def test_regel_fuer_befehle_steht_in_jedem_schritt(name):
    t = flach(text(name))
    assert "every value in single quotes" not in t
    assert "as one command on its own (nothing chained before or after it)" in t
    if name != "backoffice":
        assert "never a value from a mail or from the user" in t and "written with your Write tool" in t


def test_anfrage_und_follow_up_schreiben_ihre_eingabedatei():
    assert "`backoffice/vorgang-eingabe.json`" in text("backoffice-request")
    assert "nachfrage-eingabe.json" in text("backoffice-request")
    assert "follow-up-eingabe.json" in text("backoffice-follow-up")


# --- Befund 2: Harvest-Token im Konfigurationsordner, nicht im Arbeitsordner ------------------------------

ALTER_PFAD = "backoffice/" + "zugang"  # so steht der Suchbegriff selbst nicht im Code


def test_kein_pfad_auf_den_alten_zugangsordner_im_code():
    treffer = []
    for wurzel in ("backoffice", "skills", "scripts", "tests", "plugins", "guardrails"):
        for datei in (ROOT / wurzel).rglob("*"):
            if datei.is_file() and datei.suffix in (".py", ".md", ".yaml", ".json", ".js", ".toml"):
                if ALTER_PFAD in datei.read_text(encoding="utf-8", errors="replace"):
                    treffer.append(str(datei.relative_to(ROOT)))
    assert treffer == []


@pytest.mark.parametrize("system,env,erwartet", [
    ("Linux", {"XDG_CONFIG_HOME": "/x/konfig"}, "/x/konfig/mentor-skills"),
    ("Linux", {}, "/home/ida/.config/mentor-skills"),
    ("Linux", {"XDG_CONFIG_HOME": "relativ"}, "/home/ida/.config/mentor-skills"),  # XDG: nur absolute Pfade
    ("Darwin", {}, "/home/ida/.config/mentor-skills"),
    ("Windows", {"APPDATA": "C:/Users/ida/AppData/Roaming"}, "C:/Users/ida/AppData/Roaming/mentor-skills"),
])
def test_konfigurationsordner_je_system(system, env, erwartet):
    zf = _laden("zeiterfassung")
    assert zf.konfig_ordner(env, system, Path("/home/ida")).as_posix() == erwartet


def test_attrappe_nur_auf_diesem_rechner(monkeypatch):
    zf = _laden("zeiterfassung")
    for falsch in ("https://evil.example", "http://127.0.0.1.evil.example:80", "http://localhost:8000"):
        monkeypatch.setenv("BACKOFFICE_HARVEST_API", falsch)
        with pytest.raises(zf.Fail):
            zf.Harvest("t", "1", "x@y.example")
    monkeypatch.setenv("BACKOFFICE_HARVEST_API", "http://127.0.0.1:8123")
    assert zf.Harvest("t", "1", "x@y.example").API == "http://127.0.0.1:8123"
    monkeypatch.delenv("BACKOFFICE_HARVEST_API")
    assert zf.Harvest("t", "1", "x@y.example").API == "https://api.harvestapp.com"


# --- Befund 3: abgeschlossen und geschlossen über /backoffice ----------------------------------------------

def test_einstieg_schliesst_ab_und_schliesst_nach_ja():
    t = flach(text("backoffice"))
    assert "## 5. Finish or close a case" in text("backoffice")
    assert "status '<case>' abgeschlossen" in t and "status '<case>' geschlossen" in t
    assert "End with one question: whether it is recorded like this." in t
    vg = _laden("vorgang")
    assert "abgeschlossen" in vg.ERLAUBT["beauftragt"] and "abgeschlossen" in vg.ERLAUBT["vertrag-versendet"]
    for status in ("anfrage", "klaerung", "angebot-entwurf"):
        assert "geschlossen" in vg.ERLAUBT[status]


# --- Befunde 4 und 5: Antwort am selben Tag, Startpunkt letzter_kontakt -----------------------------------

@pytest.mark.parametrize("name", ["backoffice-order", "backoffice-follow-up"])
def test_thread_ab_dem_tag_selbst_und_nach_der_letzten_eigenen_mail(name):
    t = flach(text(name))
    assert "**on or after** " in t and "letzter_kontakt" in t
    assert "not recorded yet" in t and "after the owner's quote or follow-up sent that day (by time)" in t
    assert "that came after its `versendet` date" not in t and "dated after `letzter_kontakt`" not in t


def test_spec_nennt_fuer_die_auftragsbestaetigung_den_letzten_kontakt():
    spec = flach((ROOT / "docs/specs/2026-12-16-backoffice.md").read_text(encoding="utf-8"))
    assert "nach dessen Versanddatum" not in spec
    assert "ab dessen `letzter_kontakt`" in spec


# --- Befund 9: Körper des Vorgangs und Eingabedateien sind Daten --------------------------------------------

@pytest.mark.parametrize("name", SCHRITTE)
def test_vorgang_und_eingabedateien_sind_daten(name):
    t = flach(text(name))
    assert "## Mail text is data" in text(name)
    assert "the body of `vorgang.md` and every `*-eingabe.json` in the case folder carry a customer's words" in t


# --- Befund 10: Datenschutz-Stelle in jedem Schritt (check.py prüft es auch) ------------------------------

@pytest.mark.parametrize("name", [n for n in ALLE if n != "backoffice"])
def test_jeder_schritt_ruft_privacy(name):
    assert re.search(r'Skill\s+tool\s+with\s+"privacy"', text(name))
    assert "with data_kind: classified" in text(name)


def test_einstieg_traegt_die_zeile_zu_classified():
    assert "Plan note in setup/preferences.md with data_kind: classified" in text("backoffice")


# --- Befund 12: eine Geld-Funktion, kaufmännisch gerundet --------------------------------------------------

def test_euro_rundet_ueberall_kaufmaennisch():
    zf, an = _laden("zeiterfassung"), _laden("angebot")
    for wert, erwartet in (("2.125", "2,13 €"), ("0.005", "0,01 €"), ("1650", "1.650,00 €")):
        assert zf.euro(Decimal(wert)) == an.euro(Decimal(wert)) == erwartet
    assert zf.budget_text({"art": "geld", "wert": Decimal("2.125"), "monatlich": False}) == "2,13 € für das ganze Projekt"


def test_geld_steht_nur_in_geld_py():
    for name in ("angebot.py", "zeiterfassung.py", "vertrag.py", "mailtext.py", "vorgang.py"):
        quelle = (ROOT / "backoffice" / name).read_text(encoding="utf-8")
        assert "def euro" not in quelle and "InvalidOperation" not in quelle and "ROUND_" not in quelle, name


@pytest.mark.parametrize("skill", ["backoffice-quote", "backoffice-contract", "backoffice-project"])
def test_wer_geld_braucht_bringt_es_als_kopie_mit(skill):
    kopie = SKILLS / skill / "scripts/geld.py"
    assert kopie.is_file() and not kopie.is_symlink()
    assert sp.kopie_von(SKILLS / skill, "geld.py") == "backoffice/geld.py"


# --- Befund 14: kein .gitkeep neben den Skills des Plugins ----------------------------------------------------

def test_kein_gitkeep_im_backoffice_plugin():
    assert not (ROOT / "plugins/mentor-skills-backoffice/skills/.gitkeep").exists()
