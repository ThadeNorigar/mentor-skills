"""Tests für den Schritt „Projekt anlegen“ des Backoffice (backoffice/zeiterfassung.py, mentor-skills-83b.12).

Nach der Zusage legt das Backoffice das Projekt in der Zeiterfassung an: ohne Anschluss als Checkliste im
Vorgang, mit Harvest über die REST-API v2. Harvest wird nie echt angesprochen: Die Tests laufen gegen die
Attrappe `tests/harvest_attrappe.py`. Recherche: docs/research/2026-12-25-zeiterfassung.md.
Firma, Kunden und Personen sind erfunden.
"""

import importlib.util
import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path

import pytest

import vorgang_neu

ROOT = Path(__file__).resolve().parent.parent
TAG = "2026-12-26"


def _laden(name, pfad):
    spec = importlib.util.spec_from_file_location(name, pfad)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


zf = _laden("zeiterfassung", ROOT / "backoffice/zeiterfassung.py")
vg = _laden("vorgang_fuer_zeiterfassung", ROOT / "backoffice/vorgang.py")
er = _laden("einrichtung_fuer_zeiterfassung", ROOT / "backoffice/einrichtung.py")

EINGABE = {
    "projekt": "Kranich GmbH – Vertriebsworkshop",
    "budget": {"art": "stunden", "wert": 16, "monatlich": False},
    "beginn": "2027-03-01",
    "ende": "2027-03-31",
    "stundensatz": 165,
    "mitarbeitende": ["mara@feldahorn-beratung.example", "Tom.Esche@feldahorn-beratung.example"],
    "aufgaben": ["Vorbereitung", "Workshop"],
}


def run(work, *args):
    out = io.StringIO()
    with redirect_stdout(out):
        code = zf.main(["--root", str(work), *args])
    text = out.getvalue()
    return code, json.loads(text), text


def still(mod, work, *args):
    out = io.StringIO()
    with redirect_stdout(out):
        assert mod.main(["--root", str(work), *args]) == 0, out.getvalue()
    return json.loads(out.getvalue())


def anschluss(work, name):
    datei = work / er.ORDNER / er.DATEI
    text = datei.read_text(encoding="utf-8").replace("zeiterfassung: keiner", f"zeiterfassung: {name}")
    datei.write_text(text, encoding="utf-8")


def beauftragter_vorgang(work, kunde="Kranich GmbH", kurz="Vertriebsworkshop"):
    name = vorgang_neu.anlegen(vg, work, "2026-12-01", kunde=kunde, kontakt="j.kranich@kranich-gmbh.example",
                               leistungsart="Team-Workshop", kurz=kurz)["vorgang"]
    for neu in ("angebot-entwurf", "angebot-versendet", "beauftragt"):
        still(vg, work, "status", name, neu, "--datum", "2026-12-04")
    return name


def eingabe(work, name, daten=EINGABE):
    (work / vg.ORDNER / name / zf.EINGABE).write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")


@pytest.fixture
def work(tmp_path):
    still(er, tmp_path, "beispiel")
    return tmp_path


@pytest.fixture
def fall(work):
    name = beauftragter_vorgang(work)
    eingabe(work, name)
    return name


# --- ohne Anschluss: Checkliste ---------------------------------------------------------------------------

def test_ohne_anschluss_schreibt_plan_die_checkliste_in_den_vorgang(work, fall):
    code, data, _ = run(work, "plan", fall, "--datum", TAG)
    assert code == 0, data
    assert data["anschluss"] == "keiner"
    assert data["aufrufe"] == []
    datei = work / data["checkliste"]
    assert datei == work / vg.ORDNER / fall / "zeiterfassung-checkliste.md"
    text = datei.read_text(encoding="utf-8")
    for teil in ("Kranich GmbH", "Kranich GmbH – Vertriebsworkshop", "16 Stunden", "01.03.2027", "31.03.2027",
                 "165,00 €", "mara@feldahorn-beratung.example", "tom.esche@feldahorn-beratung.example",
                 "Vorbereitung", "Workshop", "26.12.2026"):
        assert teil in text, teil
    assert text.count("- [ ] ") == len(data["zeilen"])
    assert all(z in text for z in data["zeilen"])


def test_ohne_anschluss_braucht_die_checkliste_keinen_zugang(work, fall):
    _, data, _ = run(work, "zugang")
    assert data == {"ok": True, "anschluss": "keiner", "noetig": False}
    assert not zf.konfig_ordner().exists()


def test_ein_anschluss_ohne_adapter_gibt_die_checkliste_mit_hinweis(work, fall):
    anschluss(work, "kimai")
    code, data, _ = run(work, "plan", fall, "--datum", TAG)
    assert code == 0, data
    assert data["aufrufe"] == [] and data["checkliste"].endswith("zeiterfassung-checkliste.md")
    assert any("kimai" in h for h in data["hinweise"])


def test_plan_nur_nach_dem_auftrag(work):
    name = vorgang_neu.anlegen(vg, work, "2026-12-01", kunde="Lerche AG", kontakt="l@lerche.example",
                               leistungsart="Coaching", kurz="Teamleiterin")["vorgang"]
    eingabe(work, name)
    code, data, _ = run(work, "plan", name)
    assert code == 1 and "beauftragt" in data["error"]
    assert not (work / vg.ORDNER / name / zf.CHECKLISTE).exists()


def test_projektnummer_ist_die_nummer_des_neuesten_angebots(work, fall):
    ordner = work / vg.ORDNER / fall
    (ordner / "angebot-2026-12-02.json").write_text(json.dumps({"nummer": "2026-03", "datum": "2026-12-02"}))
    (ordner / "angebot-2026-12-04.json").write_text(json.dumps({"nummer": "2026-07", "datum": "2026-12-04"}))
    _, data, _ = run(work, "plan", fall)
    assert "Projekt anlegen: Kranich GmbH – Vertriebsworkshop, Projektnummer 2026-07" in data["zeilen"]


def test_geldbudget_je_monat_in_der_checkliste(work, fall):
    eingabe(work, fall, {"projekt": "Begleitung", "budget": {"art": "geld", "wert": "4.800", "monatlich": True}})
    _, data, _ = run(work, "plan", fall)
    assert "Budget: 4.800,00 € je Monat" in data["zeilen"]


@pytest.mark.parametrize("kaputt, fehler", [
    ({}, "projekt"),
    ({"projekt": "X", "budget": {"art": "tage", "wert": 3}}, "budget.art"),
    ({"projekt": "X", "budget": {"art": "stunden", "wert": -2}}, "budget.wert"),
    ({"projekt": "X", "beginn": "2027-03-31", "ende": "2027-03-01"}, "ende"),
    ({"projekt": "X", "mitarbeitende": ["mara"]}, "mitarbeitende"),
    ({"projekt": "X", "kosten": 3}, "unknown"),
])
def test_falsche_eingabe_wird_mit_grund_abgelehnt(work, fall, kaputt, fehler):
    eingabe(work, fall, kaputt)
    code, data, _ = run(work, "plan", fall)
    assert code == 1 and fehler in data["error"]


# --- Harvest gegen die Attrappe ---------------------------------------------------------------------------

from harvest_attrappe import KONTO, TOKEN, Attrappe


@pytest.fixture
def harvest(work, monkeypatch):
    with Attrappe() as a:
        monkeypatch.setattr(zf.Harvest, "API", a.url)
        monkeypatch.setattr(zf.time, "sleep", lambda s: None)
        anschluss(work, "harvest")
        yield a


def zugang_eintragen(work, token=TOKEN, konto=KONTO):
    datei = zf.zugang_datei("harvest")
    text = datei.read_text(encoding="utf-8")
    datei.write_text(text.replace("HARVEST_TOKEN=", f"HARVEST_TOKEN={token}")
                     .replace("HARVEST_ACCOUNT_ID=", f"HARVEST_ACCOUNT_ID={konto}"), encoding="utf-8")


@pytest.fixture
def verbunden(work, harvest, fall):
    run(work, "zugang")
    zugang_eintragen(work)
    return fall


def test_zugang_legt_die_datei_leer_an_und_nennt_nur_gesetzt_oder_fehlt(work, harvest, eigener_konfigurationsordner):
    code, data, _ = run(work, "zugang")
    assert code == 0 and data["angelegt"] is True
    assert data["datei"] == str(eigener_konfigurationsordner / "mentor-skills/harvest.env")
    assert data["werte"] == {"HARVEST_TOKEN": "fehlt", "HARVEST_ACCOUNT_ID": "fehlt"}
    if os.name == "posix":
        datei = zf.zugang_datei("harvest")
        assert datei.stat().st_mode & 0o777 == 0o600 and datei.parent.stat().st_mode & 0o777 == 0o700
    zugang_eintragen(work)
    _, data, text = run(work, "zugang")
    assert data["angelegt"] is False and data["vollstaendig"] is True
    assert data["werte"] == {"HARVEST_TOKEN": "gesetzt", "HARVEST_ACCOUNT_ID": "gesetzt"}
    assert TOKEN not in text and KONTO not in text


def test_plan_ohne_zugang_fragt_harvest_nicht(work, harvest, fall):
    code, data, _ = run(work, "plan", fall)
    assert code == 1 and "HARVEST_TOKEN, HARVEST_ACCOUNT_ID fehlt" in data["error"]
    assert harvest.anfragen == []


def test_plan_ist_ein_trockenlauf_mit_jedem_schreibaufruf(work, harvest, verbunden):
    code, data, text = run(work, "plan", verbunden)
    assert code == 0, data
    assert harvest.schreibende() == [], "der Plan schreibt nichts"
    assert [a["aufruf"] for a in data["aufrufe"]] == [
        "POST /v2/clients", "POST /v2/projects",
        "POST /v2/projects/projekt/user_assignments", "POST /v2/projects/projekt/user_assignments",
        "POST /v2/tasks", "POST /v2/projects/projekt/task_assignments",
        "POST /v2/tasks", "POST /v2/projects/projekt/task_assignments"]
    assert data["aufrufe"][1]["daten"] == {
        "name": "Kranich GmbH – Vertriebsworkshop", "client_id": "kunde", "is_billable": True, "bill_by": "Project",
        "hourly_rate": 165.0, "budget_by": "project", "budget": 16.0, "budget_is_monthly": False,
        "starts_on": "2027-03-01", "ends_on": "2027-03-31"}
    assert data["offen"] == [] and data["rechte_fehlen"] == []
    assert data["datenort"] == "USA" and len(data["plan"]) == 12
    kopf = harvest.anfragen[0]["kopf"]
    assert kopf["Authorization"] == f"Bearer {TOKEN}" and kopf["Harvest-Account-Id"] == KONTO
    assert "angebote@feldahorn-beratung.example" in kopf["User-Agent"]
    assert TOKEN not in text


def test_anlegen_nach_dem_plan_legt_alles_an_und_ein_zweiter_lauf_aendert_nichts(work, harvest, verbunden):
    _, plan, _ = run(work, "plan", verbunden)
    code, data, _ = run(work, "anlegen", verbunden, "--plan", plan["plan"], "--datum", TAG)
    assert code == 0, data
    assert len(data["erledigt"]) == 8 and data["offen"] == [] and data["checkliste"] is None
    projekt = harvest.daten["projects"][0]
    assert projekt["client"]["name"] == "Kranich GmbH" and projekt["budget"] == 16.0
    assert {u["user"]["id"] for u in harvest.user_assignments[projekt["id"]]} == {501, 502}
    assert sorted(t["name"] for t in harvest.daten["tasks"]) == ["Vorbereitung", "Workshop"]
    assert len(harvest.task_assignments[projekt["id"]]) == 2
    gespeichert = json.loads((work / data["ergebnis"]).read_text(encoding="utf-8"))
    assert gespeichert["projekt_id"] == projekt["id"] and gespeichert["datum"] == TAG

    vorher = len(harvest.schreibende())
    _, zweiter, _ = run(work, "plan", verbunden)
    assert zweiter["aufrufe"] == []
    code, _, _ = run(work, "anlegen", verbunden, "--plan", zweiter["plan"])
    assert code == 0 and len(harvest.schreibende()) == vorher


def test_anlegen_mit_veraltetem_plan_schreibt_nichts(work, harvest, verbunden):
    _, plan, _ = run(work, "plan", verbunden)
    harvest.kunde("Kranich GmbH")
    code, data, _ = run(work, "anlegen", verbunden, "--plan", plan["plan"])
    assert code == 1 and "plan changed" in data["error"]
    assert harvest.schreibende() == []
    assert not (work / vg.ORDNER / verbunden / zf.ERGEBNIS).exists()


def test_vorhandene_kunden_und_aufgaben_werden_genommen_ueber_mehrere_seiten(work, harvest, verbunden):
    for name in ("Amsel AG", "Birke GmbH", "Dohle KG"):
        harvest.kunde(name)
    kunde = harvest.kunde("kranich  gmbh")
    harvest.aufgabe("Reisezeit")
    harvest.aufgabe("workshop")
    _, data, _ = run(work, "plan", verbunden)
    aufrufe = [a["aufruf"] for a in data["aufrufe"]]
    assert "POST /v2/clients" not in aufrufe
    assert data["aufrufe"][0]["daten"]["client_id"] == kunde["id"]
    assert [a["daten"]["name"] for a in data["aufrufe"] if a["aufruf"] == "POST /v2/tasks"] == ["Vorbereitung"]
    assert any(r["query"].get("page") == "2" for r in harvest.anfragen), "links.next gefolgt"


def test_unbekannte_oder_inaktive_person_kommt_auf_die_checkliste(work, harvest, verbunden):
    eingabe(work, verbunden, {"projekt": "Workshop", "mitarbeitende": [
        "mara@feldahorn-beratung.example", "alt@feldahorn-beratung.example", "neu@feldahorn-beratung.example"]})
    _, plan, _ = run(work, "plan", verbunden)
    assert plan["offen"] == [
        "Person in Harvest wieder aktivieren und dem Projekt zuweisen: alt@feldahorn-beratung.example",
        "Person in Harvest einladen und dem Projekt zuweisen: neu@feldahorn-beratung.example"]
    _, data, _ = run(work, "anlegen", verbunden, "--plan", plan["plan"], "--datum", TAG)
    text = (work / data["checkliste"]).read_text(encoding="utf-8")
    assert text.count("- [ ] ") == 2 and "neu@feldahorn-beratung.example" in text


def test_manager_ohne_einzelrechte_wird_vor_dem_ersten_schreiben_gestoppt(work, harvest, verbunden):
    harvest.rollen = ["manager", "project_creator"]
    _, plan, _ = run(work, "plan", verbunden)
    assert plan["rechte_fehlen"] == ["the token holder lacks the Harvest right 'billable_rates_manager'",
                                     "the token holder lacks the Harvest right 'client_and_task_manager'"]
    code, data, _ = run(work, "anlegen", verbunden, "--plan", plan["plan"])
    assert code == 1 and "nothing was written" in data["error"]
    assert harvest.schreibende() == []


def test_mitglied_ohne_managerrolle_darf_nichts_anlegen(work, harvest, verbunden):
    harvest.rollen = ["member"]
    _, plan, _ = run(work, "plan", verbunden)
    assert plan["rechte_fehlen"] == ["the token holder is neither administrator nor manager in Harvest"]


def test_geldbudget_geht_als_cost_budget(work, harvest, verbunden):
    eingabe(work, verbunden, {"projekt": "Begleitung", "budget": {"art": "geld", "wert": 4800, "monatlich": True}})
    _, plan, _ = run(work, "plan", verbunden)
    daten = plan["aufrufe"][1]["daten"]
    assert daten["budget_by"] == "project_cost" and daten["cost_budget"] == 4800.0
    assert daten["budget_is_monthly"] is True and "budget" not in daten and daten["bill_by"] == "none"


def test_falscher_zugang_meldet_401_ohne_den_token(work, harvest, fall):
    run(work, "zugang")
    zugang_eintragen(work, konto="999")
    code, data, text = run(work, "plan", fall)
    assert code == 1 and "401" in data["error"] and "account ID" in data["error"]
    assert TOKEN not in text


def test_abgelehnter_schritt_nennt_was_schon_angelegt_ist_und_der_naechste_lauf_ergaenzt(work, harvest, verbunden):
    _, plan, _ = run(work, "plan", verbunden)
    harvest.fehler[("POST", "/v2/projects")] = (422, {"message": f"Code has already been taken {TOKEN}"})
    code, data, text = run(work, "anlegen", verbunden, "--plan", plan["plan"])
    assert code == 1 and "422" in data["error"] and "Kunde anlegen: Kranich GmbH" in data["error"]
    assert TOKEN not in text
    _, neu, _ = run(work, "plan", verbunden)
    assert neu["aufrufe"][0]["aufruf"] == "POST /v2/projects"
    code, data, _ = run(work, "anlegen", verbunden, "--plan", neu["plan"])
    assert code == 0, data
    assert len(harvest.daten["clients"]) == 1


def test_zu_viele_anfragen_wartet_einmal_und_versucht_es_erneut(work, harvest, verbunden):
    harvest.fehler[("GET", "/v2/users/me")] = (429, {"message": "Too many requests"})
    code, data, _ = run(work, "plan", verbunden)
    assert code == 0, data
    assert [a["pfad"] for a in harvest.anfragen[:2]] == ["/v2/users/me", "/v2/users/me"]


def test_naechste_seite_auf_fremder_adresse_bekommt_den_token_nicht(monkeypatch):
    h = zf.Harvest(TOKEN, KONTO, "a@b.example")
    seiten = iter([{"clients": [], "links": {"next": "https://boese.example/v2/clients?page=2"}}])
    gerufen = []
    monkeypatch.setattr(zf.urllib.request, "urlopen", lambda *a, **k: gerufen.append(a) or None)
    monkeypatch.setattr(h, "rufe", lambda m, p, d=None: next(seiten) if p.startswith("/v2/") else
                        zf.Harvest.rufe(h, m, p, d))
    with pytest.raises(zf.Fail, match="another address"):
        h.alle("/v2/clients", "clients")
    assert gerufen == []


def test_umleitung_bekommt_den_token_nicht(work, harvest, verbunden):
    with Attrappe() as fremd:
        harvest.fehler[("GET", "/v2/users/me")] = (302, {"location": f"{fremd.url}/v2/users/me"})
        code, data, text = run(work, "plan", verbunden)
        assert code == 1 and "redirect" in data["error"]
        assert fremd.anfragen == [], "die fremde Adresse sah keine Anfrage"
    assert TOKEN not in text


def test_projekt_mit_gleicher_nummer_bei_anderem_kunden_wird_gefunden(work, harvest, verbunden):
    eingabe(work, verbunden, dict(EINGABE, code="2026-07", mitarbeitende=[], aufgaben=[]))
    kunde = harvest.kunde("Kranich Holding")
    harvest.daten["projects"].append({"id": 900, "name": "Alter Name", "code": "2026-07", "budget": 16.0,
                                      "budget_is_monthly": False, "hourly_rate": 165.0, "starts_on": "2027-03-01",
                                      "ends_on": "2027-03-31", "client": {"id": kunde["id"], "name": kunde["name"]}})
    _, plan, _ = run(work, "plan", verbunden)
    assert plan["aufrufe"] == [] and plan["offen"] == []


def test_abweichendes_bestehendes_projekt_kommt_auf_die_checkliste_statt_still(work, harvest, verbunden):
    eingabe(work, verbunden, dict(EINGABE, mitarbeitende=[], aufgaben=[]))
    kunde = harvest.kunde("Kranich GmbH")
    harvest.daten["projects"].append({"id": 901, "name": "Kranich GmbH – Vertriebsworkshop", "code": None,
                                      "budget": 10.0, "hourly_rate": 165.0, "budget_is_monthly": False,
                                      "starts_on": "2027-03-01", "ends_on": "2027-04-30",
                                      "client": {"id": kunde["id"], "name": kunde["name"]}})
    _, plan, _ = run(work, "plan", verbunden)
    assert plan["aufrufe"] == []
    assert plan["offen"] == ["Im Projekt in Harvest prüfen: budget ist 10.0, laut Vorgang 16.0",
                             "Im Projekt in Harvest prüfen: ends_on ist 2027-04-30, laut Vorgang 2027-03-31"]


def test_archivierte_aufgabe_wird_nicht_neu_angelegt(work, harvest, verbunden):
    eingabe(work, verbunden, {"projekt": "Workshop", "aufgaben": ["Workshop"]})
    harvest.aufgabe("Workshop")["is_active"] = False
    _, plan, _ = run(work, "plan", verbunden)
    assert "POST /v2/tasks" not in [a["aufruf"] for a in plan["aufrufe"]]
    assert plan["offen"] == ["Aufgabe in Harvest wieder aktivieren und dem Projekt zuweisen: Workshop"]


def test_antwort_ohne_id_nennt_trotzdem_was_schon_angelegt_ist(work, harvest, verbunden):
    _, plan, _ = run(work, "plan", verbunden)
    harvest.fehler[("POST", "/v2/projects")] = (201, {"name": "ohne id"})
    code, data, _ = run(work, "anlegen", verbunden, "--plan", plan["plan"])
    assert code == 1 and "unreadable (KeyError)" in data["error"]
    assert "Kunde anlegen: Kranich GmbH" in data["error"]


def test_anlegen_ohne_anschluss_gibt_es_nicht(work, fall):
    code, data, _ = run(work, "anlegen", fall, "--plan", "abc")
    assert code == 1 and "checklist" in data["error"]


def test_projektnummer_ist_die_des_gesendeten_angebots_auch_bei_zwei_fassungen_am_tag(work):
    """Review 83b.17: letzte_angebotsnummer sortierte nach Namen und nahm so die erste Fassung des Tages."""
    name = beauftragter_vorgang(work)
    ordner = work / "backoffice/vorgaenge" / name
    for stamm, nr in (("angebot-2026-12-03", "2026-01"), ("angebot-2026-12-03-2", "2026-02")):
        (ordner / f"{stamm}.json").write_text(json.dumps({"nummer": nr, "datum": "2026-12-03"}), encoding="utf-8")
    kopf, _ = zf.vorgang.lesen(ordner)
    assert zf.letzte_angebotsnummer(ordner, kopf) == "2026-02"
