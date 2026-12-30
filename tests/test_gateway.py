"""Gateway-Kette der Leitplanken (mentor-skills-q62.6), ohne Docker.

Naht: der erzeugte Callback `gateway/leitplanken.py` aus dem Regelpaket, aufgerufen wie von LiteLLM
(`async_pre_call_hook` mit Anfrage, Schlüssel und Weg). Geprüft wird nur, was außen sichtbar ist:
das Modell in der Anfrage, die Verweigerung mit Satz und die Zeilen im Protokoll. Der Lauf gegen
das echte Abbild steht in tests/test_gateway_docker.py.
"""

import asyncio
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from guardrails import compiler  # noqa: E402

PROBE = ROOT / "tests" / "fixtures" / "leitplanken-gateway" / "rules.yaml"
GEHEIM = "kai.muster@probe-gmbh.de"


@pytest.fixture
def paket(tmp_path):
    ziel = tmp_path / "paket"
    compiler.kompiliere(PROBE, ziel, protokoll=str(tmp_path / "hook.jsonl"),
                        gateway_protokoll=str(tmp_path / "gateway.jsonl"))
    return ziel


def lade_kette(paket: Path, modellrechte=None):
    """Lädt den Callback, wie LiteLLM ihn aus der config.yaml lädt: Datei neben der Konfiguration."""
    pfad = paket / "gateway" / "leitplanken.py"
    spec = importlib.util.spec_from_file_location("leitplanken", pfad)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    kette = modul.pruefkette

    async def alle_erlaubt(schluessel, modell):
        return True

    kette.modellrechte = modellrechte or alle_erlaubt
    return modul, kette


def schluessel(**kw):
    werte = {"api_key": "sk-gehasht-1234567890", "key_alias": "kai", "team_id": "team-1",
             "team_alias": "vertrieb", "user_id": "kai", "models": []}
    werte.update(kw)
    return SimpleNamespace(**werte)


def anthropic(text: str, model="modell-us", stream=True) -> dict:
    return {"model": model, "stream": stream, "litellm_call_id": "anfrage-1", "max_tokens": 100,
            "system": "Du bist ein Agent.",
            "messages": [{"role": "user", "content": [{"type": "text", "text": text}]}]}


def vor(kette, data, call_type="anthropic_messages", key=None):
    return asyncio.run(kette.async_pre_call_hook(key or schluessel(), None, data, call_type))


def protokoll(tmp_path) -> list[dict]:
    datei = tmp_path / "gateway.jsonl"
    return [json.loads(z) for z in datei.read_text(encoding="utf-8").splitlines()] if datei.exists() else []


def test_email_leitet_auf_das_modell_der_schutzklasse_um(paket, tmp_path):
    _, kette = lade_kette(paket)
    data = vor(kette, anthropic(f"Schreib an {GEHEIM}"))
    assert data["model"] == "modell-eu"
    [eintrag] = protokoll(tmp_path)
    assert eintrag["ereignis"] == "einordnung"
    assert (eintrag["schutzklasse"], eintrag["regel"], eintrag["ergebnis"]) == (
        "personenbezogen", "personenbezogen-in-der-eu", "umgeleitet")
    assert (eintrag["modell_angefragt"], eintrag["modell"]) == ("modell-us", "modell-eu")
    assert eintrag["treffer"] == {"personenbezogen": {"email": 1}}
    assert GEHEIM not in (tmp_path / "gateway.jsonl").read_text()


def test_ohne_treffer_bleibt_das_angefragte_modell(paket, tmp_path):
    _, kette = lade_kette(paket)
    assert vor(kette, anthropic("Fasse den Projektplan zusammen"))["model"] == "modell-us"
    [eintrag] = protokoll(tmp_path)
    assert (eintrag["schutzklasse"], eintrag["regel"], eintrag["ergebnis"], eintrag["treffer"]) == (
        "intern", None, "durchgelassen", {})


def test_modell_ab_der_untergrenze_bleibt(paket):
    _, kette = lade_kette(paket)
    assert vor(kette, anthropic(f"Schreib an {GEHEIM}", model="modell-lokal"))["model"] == "modell-lokal"


def verweigert(kette, data, **kw) -> str:
    with pytest.raises(Exception) as fehler:
        vor(kette, data, **kw)
    assert fehler.value.status_code == 400
    return fehler.value.detail["error"]


def test_klasse_nie_verweigert_mit_dem_satz_der_regel(paket, tmp_path):
    _, kette = lade_kette(paket)
    data = anthropic("Baue eine Emotionserkennung für das Team")
    assert "keine-emotionserkennung" in verweigert(kette, data)
    assert data["model"] == "modell-us"
    [eintrag] = protokoll(tmp_path)
    assert (eintrag["schutzklasse"], eintrag["ergebnis"], eintrag["modell"]) == ("nie", "verweigert", None)
    assert eintrag["treffer"] == {"nie": {"stichwort": 1}}


def test_pseudonymisieren_ersetzt_und_waehlt_das_modell_wie_durchlassen(paket, tmp_path):
    """Untergrenze der Klasse (Entscheidung 23.12.2026): Die Liste schützt nur ihre Personen."""
    _, kette = lade_kette(paket)
    data = vor(kette, anthropic("Die Krankmeldung von Jana Schmid"))
    assert data["model"] == "modell-lokal" and "Schmid" not in json.dumps(data, ensure_ascii=False)
    assert vor(kette, anthropic("Die Krankmeldung", model="modell-lokal"))["model"] == "modell-lokal"
    assert protokoll(tmp_path)[0]["behandlung"] == "pseudonymisieren"


def test_ein_name_der_liste_allein_loest_die_schutzklasse_aus(paket, tmp_path):
    _, kette = lade_kette(paket)
    for text in ("frag jana nach dem Stand", "Herr Brandt ist im Urlaub", "Jana Schmid und Tom"):
        assert vor(kette, anthropic(text))["model"] == "modell-lokal", text
    assert vor(kette, anthropic("Die Schmiede liefert, der Oleander blüht"))["model"] == "modell-us"
    assert protokoll(tmp_path)[2]["treffer"] == {"beschaeftigtendaten": {"person": 2}}


def test_gebeugter_name_wird_erkannt_und_ersetzt(paket):
    """Befund aus dem Review: „Schmids Abmahnung“ ging im Klartext hinaus."""
    _, kette = lade_kette(paket)
    data = vor(kette, anthropic("Schmids Abmahnung und Janas Plan, dazu Tom’s Notiz"))
    gesendet = json.dumps(data, ensure_ascii=False)
    assert data["model"] == "modell-lokal"
    for wert in ("Schmid", "Jana", "Tom"):
        assert wert not in gesendet, wert


def test_anonymisieren_geht_an_ein_modell_ab_der_untergrenze_der_klasse(paket):
    _, kette = lade_kette(paket)
    data = vor(kette, anthropic("Karte 4111 1111 1111 1111", model="modell-eu"))
    assert data["model"] == "modell-lokal"


def test_bei_mehreren_klassen_gilt_die_strengste(paket, tmp_path):
    _, kette = lade_kette(paket)
    assert vor(kette, anthropic(f"Krankmeldung von {GEHEIM}"))["model"] == "modell-lokal"
    assert "keine-emotionserkennung" in verweigert(kette, anthropic("Emotionserkennung für Jana Schmid"))
    eintrag = protokoll(tmp_path)[0]
    assert eintrag["schutzklasse"] == "beschaeftigtendaten"
    assert set(eintrag["treffer"]) == {"personenbezogen", "beschaeftigtendaten"}
    assert vor(kette, anthropic(f"Karte 4111 1111 1111 1111 an {GEHEIM}"))["model"] == "modell-lokal"


def test_umleitung_nur_auf_ein_modell_das_der_schluessel_darf(paket, tmp_path):
    gefragt = []

    async def nur_us(key, modell):
        gefragt.append(modell)
        return modell == "modell-us"

    _, kette = lade_kette(paket, modellrechte=nur_us)
    data = anthropic(f"Schreib an {GEHEIM}")
    meldung = verweigert(kette, data)
    assert "modell-eu" in meldung and "Personenbezogen" in meldung
    assert data["model"] == "modell-us"
    assert gefragt == ["modell-eu"]
    eintrag = protokoll(tmp_path)[0]
    assert (eintrag["ergebnis"], eintrag["behandlung"]) == ("verweigert", "modellrecht-fehlt")
    # Ohne Umleitung fragt die Kette nicht: Die Rechte am angefragten Modell prüft LiteLLM selbst.
    assert vor(kette, anthropic("Hallo"))["model"] == "modell-us"
    assert gefragt == ["modell-eu"]


# --- Wege: OpenCode (/v1/chat/completions), Codex (/v1/responses) ------------


def test_chat_completions_liest_auch_tool_argumente(paket):
    _, kette = lade_kette(paket)
    data = {"model": "modell-us", "stream": True, "messages": [
        {"role": "user", "content": "Lege den Kontakt an"},
        {"role": "assistant", "content": None, "tool_calls": [{"id": "c1", "type": "function", "function": {
            "name": "kontakt", "arguments": json.dumps({"mail": GEHEIM})}}]},
        {"role": "tool", "tool_call_id": "c1", "content": "ok"}]}
    assert vor(kette, data, call_type="acompletion")["model"] == "modell-eu"


def test_responses_liest_eingabe_und_werkzeugausgabe(paket):
    _, kette = lade_kette(paket)
    data = {"model": "modell-us", "stream": True, "instructions": "Du bist Codex.", "input": [
        {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "Lies die Datei"}]},
        {"type": "function_call", "call_id": "c1", "name": "shell", "arguments": "{\"cmd\": \"cat k.txt\"}"},
        {"type": "function_call_output", "call_id": "c1", "output": "IBAN DE89 3704 0044 0532 0130 00"}]}
    assert vor(kette, data, call_type="aresponses")["model"] == "modell-eu"


def test_responses_mit_verlauf_beim_anbieter_wird_verweigert(paket):
    _, kette = lade_kette(paket)
    data = {"model": "modell-us", "input": "weiter", "previous_response_id": "resp_1"}
    assert "previous_response_id" in verweigert(kette, data, call_type="aresponses")


def test_anthropic_liest_tool_use_und_tool_result(paket):
    _, kette = lade_kette(paket)
    data = anthropic("Lies die Datei")
    data["messages"] += [
        {"role": "assistant", "content": [{"type": "tool_use", "id": "t1", "name": "Read",
                                           "input": {"file_path": "kunden.csv"}}]},
        {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1",
                                      "content": [{"type": "text", "text": f"Kai;{GEHEIM}"}]}]}]
    assert vor(kette, data)["model"] == "modell-eu"


@pytest.mark.parametrize("call_type", ["aimage_generation", "acreate_file", "pass_through_endpoint"])
def test_unbekannter_weg_wird_verweigert(paket, call_type):
    _, kette = lade_kette(paket)
    assert "nicht freigegeben" in verweigert(kette, {"model": "modell-us", "prompt": "x"}, call_type=call_type)


def test_nicht_eingetragenes_modell_wird_verweigert(paket):
    _, kette = lade_kette(paket)
    assert "nicht eingetragen" in verweigert(kette, anthropic("Hallo", model="gpt-irgendwas"))


def test_fehler_in_der_pruefung_verweigert(paket, tmp_path):
    _, kette = lade_kette(paket)
    del kette.stand["schutzklassen"]
    assert "fehlgeschlagen" in verweigert(kette, anthropic("Hallo"))
    assert protokoll(tmp_path)[0]["behandlung"] == "fehler:KeyError"


# --- Protokoll am Ende und ohne Inhalt --------------------------------------


def test_stromende_schreibt_eine_zeile_und_laesst_die_brocken_unveraendert(paket, tmp_path):
    _, kette = lade_kette(paket)
    data = vor(kette, anthropic(f"Schreib an {GEHEIM}"))
    sse = (b'event: content_block_delta\ndata: {"delta": {"type": "input_json_delta", "partial_json": "{\\"a'
           b'\\": 1"}}\n\n')
    brocken = [sse, {"type": "message_stop"}]

    async def strom():
        for b in brocken:
            yield b

    async def lies():
        return [b async for b in kette.async_post_call_streaming_iterator_hook(schluessel(), strom(), data)]

    assert asyncio.run(lies()) == brocken
    ende = protokoll(tmp_path)[-1]
    assert (ende["ereignis"], ende["anfrage"], ende["modell"], ende["status"]) == ("ende", "anfrage-1", "modell-eu", "ok")


def test_ende_ohne_streaming_und_bei_fehler_des_anbieters(paket, tmp_path):
    _, kette = lade_kette(paket)
    data = vor(kette, anthropic("Hallo", stream=False))
    asyncio.run(kette.async_post_call_success_hook(data, schluessel(), {"content": [{"text": GEHEIM}]}))
    asyncio.run(kette.async_post_call_failure_hook(data, RuntimeError(GEHEIM), schluessel()))
    assert [(z["ereignis"], z.get("status")) for z in protokoll(tmp_path)] == [
        ("einordnung", None), ("ende", "ok"), ("ende", "fehler")]


def test_eigene_verweigerung_zaehlt_nicht_als_fehler_des_anbieters(paket, tmp_path):
    _, kette = lade_kette(paket)
    data = anthropic("Emotionserkennung")
    with pytest.raises(Exception) as fehler:
        vor(kette, data)
    asyncio.run(kette.async_post_call_failure_hook(data, fehler.value, schluessel()))
    assert [z["ereignis"] for z in protokoll(tmp_path)] == ["einordnung"]


GEHEIMNISSE = [GEHEIM, "DE89 3704 0044 0532 0130 00", "86095742719", "Krankmeldung", "Emotionserkennung",
               "4111 1111 1111 1111", "kunden.csv", "sk-gehasht-1234567890"]


def test_protokoll_enthaelt_keinen_inhalt(paket, tmp_path):
    _, kette = lade_kette(paket)
    for text in GEHEIMNISSE[:-1]:
        try:
            vor(kette, anthropic(f"Bitte bearbeite {text} heute"), key=schluessel(key_alias=None))
        except Exception:  # noqa: BLE001 - Verweigerungen gehören dazu
            pass
    roh = (tmp_path / "gateway.jsonl").read_text(encoding="utf-8")
    for geheim in GEHEIMNISSE:
        assert geheim not in roh
    erlaubt = {"zeit", "ereignis", "anfrage", "weg", "schluessel", "team", "nutzer", "ersetzt", *kette_felder()}
    for zeile in protokoll(tmp_path):
        assert set(zeile) <= erlaubt
        assert zeile["schluessel"].startswith("sha256:")


def kette_felder():
    from guardrails.gateway import kette
    return kette.FELDER


# --- Compiler: Gateway-Teil von rules.yaml ----------------------------------

TEXT = PROBE.read_text(encoding="utf-8")


def test_config_kennt_nur_eingetragene_modelle_und_den_callback(paket):
    import yaml
    config = yaml.safe_load((paket / "gateway" / "config.yaml").read_text(encoding="utf-8"))
    assert [m["model_name"] for m in config["model_list"]] == ["modell-us", "modell-eu", "modell-lokal"]
    s = config["litellm_settings"]
    assert (s["callbacks"], s["turn_off_message_logging"]) == (["leitplanken.pruefkette"], True)
    assert "master_key" in config["general_settings"]


def test_protokollieren_ordnet_ein_ohne_zu_behandeln(tmp_path):
    from guardrails import regelwerk
    regeln = tmp_path / "rules.yaml"
    regeln.write_text(TEXT.replace("    schutzklasse: personenbezogen\n",
                                   "    schutzklasse: personenbezogen\n    aktion: protokollieren\n"), encoding="utf-8")
    regel = next(r for r in regelwerk.lade(regeln)["regeln"] if r["id"] == "personenbezogen-in-der-eu")
    assert regelwerk.wirkung(regel) == "geprüft"
    compiler.kompiliere(regeln, tmp_path / "paket", gateway_protokoll=str(tmp_path / "gateway.jsonl"))
    _, kette = lade_kette(tmp_path / "paket")
    assert vor(kette, anthropic(f"Schreib an {GEHEIM}"))["model"] == "modell-us"
    [eintrag] = protokoll(tmp_path)
    assert (eintrag["schutzklasse"], eintrag["treffer"]) == ("intern", {"personenbezogen": {"email": 1}})


@pytest.mark.parametrize("alt,neu,erwartet", [
    ("    modellweg: 2\n    behandlung: durchlassen\n    modell: modell-eu",
     "    modellweg: 2\n    behandlung: durchlassen\n    modell: modell-us", "verlangt mindestens 2"),
    ("erkenner: [email, iban]", "erkenner: [email, name]", "erkenner unbekannt"),
    ("    behandlung: anonymisieren\n", "    behandlung: anonymisieren\n    ersatz: umleiten\n", "ersatz gibt es nicht mehr"),
    ("  - {vorname: Tom, nachname: Brandt}", "  - {vorname: Tom}", "braucht vorname und nachname"),
    ("  - {vorname: Jana, nachname: Schmid}\n  - {vorname: Tom, nachname: Brandt}\n", "  []\n",
     "erkenner person braucht personen"),
    ("    modell: modell-lokal\n  - id: nie", "    modell: modell-gibt-es-nicht\n  - id: nie", "nicht unter modelle"),
    ("    schutzklasse: nie\n", "    schutzklasse: personenbezogen\n", "braucht genau eine Regel"),
    ("    erkenner: [kreditkarte]\n", "", "genau eine Grundklasse"),
    ('        - {text: "Baue eine Spracherkennung"}', '        - {text: "Baue eine Emotionserkennung"}', "hält nicht"),
    ("    schutzklasse: nie\n", "    schutzklasse: intern\n", "Grundklasse trifft immer"),
    ("behandlung: verweigern\n\nregeln:", "behandlung: sperren\n\nregeln:", "behandlung fehlt oder unbekannt"),
    ("  - name: modell-lokal\n    modellweg: 4", "  - name: modell-lokal\n    modellweg: 7", "modellweg fehlt oder nicht 0 bis 4"),
])
def test_compiler_lehnt_ungueltigen_gateway_teil_ab(tmp_path, alt, neu, erwartet):
    from guardrails import regelwerk
    assert alt in TEXT, alt
    regeln = tmp_path / "rules.yaml"
    regeln.write_text(TEXT.replace(alt, neu, 1), encoding="utf-8")
    with pytest.raises(regelwerk.RegelwerkFehler) as fehler:
        compiler.kompiliere(regeln, tmp_path / "paket")
    assert any(erwartet in f for f in fehler.value.fehler), fehler.value.fehler


# --- Befunde aus dem Review: nichts Unlesbares und nichts Ungeprüftes durchlassen ---


def test_kennungsschluessel_in_tool_argumenten_werden_gelesen(paket):
    _, kette = lade_kette(paket)
    data = anthropic("Lege an")
    data["messages"].append({"role": "assistant", "content": [
        {"type": "tool_use", "id": "t1", "name": "crm", "input": {"id": GEHEIM, "type": GEHEIM}}]})
    assert vor(kette, data)["model"] == "modell-eu"


def test_text_der_mit_data_beginnt_wird_gelesen(paket):
    _, kette = lade_kette(paket)
    assert vor(kette, anthropic(f"data: {GEHEIM}"))["model"] == "modell-eu"


@pytest.mark.parametrize("block", [
    {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "iVBORw0KGgo="}},
    {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": "JVBERi0="}},
    {"type": "image_url", "image_url": {"url": "data:image/png;base64,iVBORw0KGgo="}},
])
def test_eingebettete_datei_wird_verweigert_weil_unlesbar(paket, block):
    _, kette = lade_kette(paket)
    data = anthropic("Was steht hier?")
    data["messages"][0]["content"].append(block)
    assert "Dateien" in verweigert(kette, data)


def test_ausweichmodelle_des_clients_werden_verweigert(paket):
    _, kette = lade_kette(paket)
    data = anthropic(f"Schreib an {GEHEIM}")
    data["fallbacks"] = ["modell-us"]
    assert "fallbacks" in verweigert(kette, data)


def test_ohne_protokoll_keine_anfrage(paket, tmp_path):
    _, kette = lade_kette(paket)
    kette.stand["protokoll"] = str(tmp_path / "gibt-es-nicht" / "\0kaputt")
    assert "Protokoll" in verweigert(kette, anthropic("Hallo"))


@pytest.mark.parametrize("text", ["Steuer-ID 86 095 742 719", "Steuer-ID 860 957 427 19",
                                  "iban de89 3704 0044 0532 0130 00",
                                  "IBAN DE89 3704 0044 0532 0130 00 bitte bis Freitag"])  # q62.34
def test_gaengige_schreibweisen_werden_erkannt(paket, text):
    _, kette = lade_kette(paket)
    try:
        data = vor(kette, anthropic(text))
        assert data["model"] != "modell-us"
    except Exception as fehler:  # noqa: BLE001 - Verweigerung ist auch erkannt
        assert fehler.status_code == 400


# mentor-skills-q62.16: Claude Code schickt in jeder Anfrage metadata.user_id mit einer zufälligen
# device_id (64 Hexzeichen). In etwa einer von hundert stand eine Ziffernfolge mit gültiger Prüfziffer
# zwischen Buchstaben, und die Kette ordnete die Anfrage als Beschäftigtendaten ein. Dasselbe gilt für
# Commit-Hashes und Container-IDs in Werkzeugausgaben. Eine Kennung ist ein eigenes Wort.
CLAUDE_CODE_USER_ID = json.dumps({"device_id": "793266ee87189b0482d6b658ec039a30c05dd53bf86095742719d36bf457",
                                  "account_uuid": "", "session_id": "0f6c2b1e-4d6a-4e8b-9c3d-2a1b0c9d8e7f"})


@pytest.mark.parametrize("wert", [
    CLAUDE_CODE_USER_ID,
    "container ab4111111111111111cd",  # Kartennummer mitten in einer ID
])
def test_kennung_mitten_in_einer_hexkette_ist_kein_treffer(paket, wert):
    _, kette = lade_kette(paket)
    data = anthropic("Hallo")
    data["metadata"] = {"user_id": wert}
    assert vor(kette, data)["model"] == "modell-us"


def test_zufaellige_hexketten_treffen_keinen_erkenner():
    """3000 Hexketten (device_id 64, Commit 40, Docker 12 Zeichen) mit festem Seed: Mit der alten Grenze
    trafen davon acht einen Erkenner."""
    import random
    kette = _kette_modul()
    zufall = random.Random(1662)
    stand = {"personen": ()}
    for laenge in (64, 40, 12) * 1000:
        wert = "".join(zufall.choice("0123456789abcdef") for _ in range(laenge))
        assert kette.fundstellen(f'{{"device_id":"{wert}"}}', stand) == [], wert


@pytest.mark.parametrize("text", ["Steuer-ID:86095742719", "(86095742719)", "steuer_id_86095742719",
                                  "IBAN:DE89370400440532013000", "Karte 4111-1111-1111-1111."])
def test_kennung_mit_satzzeichen_daneben_wird_weiter_erkannt(paket, text):
    _, kette = lade_kette(paket)
    try:
        assert vor(kette, anthropic(text))["model"] != "modell-us"
    except Exception as fehler:  # noqa: BLE001 - Verweigerung ist auch erkannt
        assert fehler.status_code == 400


# mentor-skills-q62.34: IBAN und Kartennummer nahmen Text dahinter mit, die Prüfziffer fiel durch, und
# die Kette verwarf den ganzen Treffer: Die Nummer ging ungeschützt hinaus. Gefunden werden muss die
# Nummer im Wortlaut, denn die Pseudonymisierung ersetzt genau diesen Wert.
@pytest.mark.parametrize("text, art, wert", [
    ("IBAN DE89 3704 0044 0532 0130 00 bitte bis Freitag", "iban", "DE89 3704 0044 0532 0130 00"),
    ("IBAN DE89 3704 0044 0532 0130 00 bitte", "iban", "DE89 3704 0044 0532 0130 00"),
    ("iban de89 3704 0044 0532 0130 00 an Jana", "iban", "de89 3704 0044 0532 0130 00"),
    ("Konto AT61 1904 3002 3457 3201 und DE89 3704 0044 0532 0130 00 ok", "iban", "DE89 3704 0044 0532 0130 00"),
    ("Karte 4111 1111 1111 1111 12 26", "kreditkarte", "4111 1111 1111 1111"),
    ("Karte 4111 1111 1111 1111 123 Prüfnummer", "kreditkarte", "4111 1111 1111 1111"),
    ("Karte 4111-1111-1111-1111 12 26", "kreditkarte", "4111-1111-1111-1111"),
    # Steuer-ID, SV-Nummer und E-Mail mit Text und Ziffern dahinter (Prüfauftrag am Bead)
    ("Steuer-ID 86095742719 bitte prüfen", "steuer-id", "86095742719"),
    ("Steuer-ID 86095742719 12.03.2026", "steuer-id", "86095742719"),
    ("Steuer-ID 86 095 742 719 bitte", "steuer-id", "86 095 742 719"),
    ("SV-Nummer 65170839J003 bitte prüfen", "sozialversicherungsnummer", "65170839J003"),
    ("SV-Nummer 65170839J003 12 26", "sozialversicherungsnummer", "65170839J003"),
    ("Mail an kai.muster@probe-gmbh.de bitte bis Freitag", "email", "kai.muster@probe-gmbh.de"),
])
def test_kennung_mit_text_dahinter_wird_im_wortlaut_gefunden(text, art, wert):
    kette = _kette_modul()
    assert (art, wert) in kette.fundstellen(text, {"personen": ()})


def test_hexketten_in_vierergruppen_mit_buchstabe_in_jeder_gruppe_treffen_keinen_erkenner():
    """Seit q62.34 sucht die Kette nach einem verworfenen Treffer ab dem nächsten Zeichen weiter und
    kürzt an Wortgrenzen; in Gruppen geschriebene Hexketten bieten viele solche Grenzen. Hat jede Gruppe
    einen Buchstaben, ist kein Treffer möglich: Karte, Steuer-ID und SV-Nummer brauchen vier Ziffern am
    Stück, und jedes Land mit Kürzel aus a bis f verlangt im Kontoteil eine Gruppe nur aus Ziffern. Darum
    ohne festen Seed (mentor-skills-q62.36). Vier Gruppen nur aus Ziffern mit stimmender Prüfziffer sind
    von einer Kartennummer nicht zu unterscheiden (gemessen eine von 16 000 Reihen) und bleiben ein
    Treffer. Für die IBAN in solchen Gruppen gilt die Quote im Test darunter."""
    import random
    kette = _kette_modul()
    zufall = random.Random()

    def gruppe():
        while True:
            zeichen = "".join(zufall.choice("0123456789abcdef") for _ in range(4))
            if any(z.isalpha() for z in zeichen):
                return zeichen

    for _ in range(5000):
        wert = " ".join(gruppe() for _ in range(8))
        for text in (wert, wert.upper()):
            assert kette.fundstellen(text, {"personen": ()}) == [], text


def test_iban_trifft_hexketten_in_vierergruppen_hoechstens_einmal_in_500000_reihen():
    """Gerechnet aus dem Aufbau je Land statt gezählt, damit kein Seed entscheidet: Eine Reihe aus acht
    Gruppen trifft, wenn eine Gruppe mit dem Kürzel und zwei Ziffern anfängt, an jeder Stelle des
    Kontoteils das passende Zeichen steht (Ziffer 10/16, Buchstabe 6/16), die IBAN am Ende einer Gruppe
    aufhört und die Prüfziffer stimmt (1/97). Mit Buchstaben überall ergab das 1 in 3500 Reihen, gemessen
    1 in 2600 (21 in 54 000); mit dem Aufbau 1 in 690 000, gemessen 1 in 600 000 (mentor-skills-q62.36).
    Dass das Muster den Aufbau auch einhält, prüfen die Tests mit Buchstaben im Kontoteil."""
    kette = _kette_modul()
    chance = {"n": 10 / 16, "a": 6 / 16, "c": 1.0}
    gruppen, quote = 8, 0.0
    for land, teile in kette.IBAN_TEILE.items():
        laenge = kette.IBAN_LAENGE[land]
        if set(land.lower()) <= set("abcdef") and laenge % 4 == 0 and laenge <= 4 * gruppen:
            treffer = (1 / 16) ** 2 * (10 / 16) ** 2 / 97 * (gruppen - laenge // 4 + 1)
            for anzahl, art in teile:
                treffer *= chance[art] ** anzahl
            quote += treffer
    assert quote < 1 / 500_000


def test_iban_mit_gueltiger_pruefziffer_und_falscher_laenge_ist_kein_treffer():
    kette = _kette_modul()
    assert kette._iban_gueltig("DE51370400440532013000123") is False  # Prüfziffer stimmt, 25 statt 22


@pytest.mark.parametrize("iban", ["GB82 WEST 1234 5698 7654 32", "NL91 ABNA 0417 1643 00", "BE68 5390 0754 7034",
                                  "FR14 2004 1010 0505 0001 3M02 606", "CH93 0076 2011 6238 5295 7",
                                  "NO93 8601 1117 947", "AT61 1904 3002 3457 3201"])
def test_beispiel_iban_je_land_wird_mit_text_dahinter_gefunden(iban):
    assert ("iban", iban) in _kette_modul().fundstellen(f"Konto {iban} bitte bis Freitag", {"personen": ()})


@pytest.mark.parametrize("text", [
    "86 095 742 719 1",  # Steuer-ID in Gruppen als Teil einer längeren Ziffernfolge
    "1 86 095 742 719",
    "DE89 3704 0044 0532 0130 0",  # um eine Stelle zu kurz für Deutschland
    "DE89 3704 0044 0532 0130 001",  # um eine Stelle zu lang
    "4111 1111 1111 11112 26",  # Kartennummer mitten in einem Wort endet nicht
])
def test_teil_einer_laengeren_folge_ist_kein_treffer(text):
    assert _kette_modul().fundstellen(text, {"personen": ()}) == []


@pytest.mark.parametrize("text, wert", [("Karte 4111-1111-1111-1111-12-26", "4111-1111-1111-1111"),
                                        ("Karte 4111 1111 1111 1111-12/26", "4111 1111 1111 1111")])
def test_karte_mit_ablaufdatum_hinter_bindestrich(text, wert):
    assert _kette_modul().fundstellen(text, {"personen": ()}) == [("kreditkarte", wert)]


@pytest.mark.parametrize("text", ["Gerät 41111111-1111-1111-1111-111111111111",  # Anfang einer ID
                                  "Gerät 4111-1111-1111-1111-x"])
def test_karte_vor_bindestrich_mit_mehr_als_zwei_ziffern_oder_buchstabe_ist_kein_treffer(text):
    assert _kette_modul().fundstellen(text, {"personen": ()}) == []


# mentor-skills-q62.35: weitere Schreibweisen, die die Kette übersah. Gefunden werden muss der Wert im
# Wortlaut, ohne das Wort daneben, denn die Pseudonymisierung ersetzt genau diesen Wert.
@pytest.mark.parametrize("text, art, wert", [
    # SV-Nummer klein geschrieben oder in Gruppen wie auf dem Ausweis
    ("SV-Nummer 65170839j003 bitte", "sozialversicherungsnummer", "65170839j003"),
    ("SV-Nummer 65 170839 J 003 bitte", "sozialversicherungsnummer", "65 170839 J 003"),
    ("SV-Nummer 65 170839 J003.", "sozialversicherungsnummer", "65 170839 J003"),
    # Zeilenumbruch mitten in der Nummer, etwa aus einem PDF kopiert
    ("IBAN DE89 3704\n0044 0532 0130 00", "iban", "DE89 3704\n0044 0532 0130 00"),
    ("IBAN DE89 3704 \r\n0044 0532 0130 00 bitte", "iban", "DE89 3704 \r\n0044 0532 0130 00"),
    ("Karte 4111 1111\n1111 1111", "kreditkarte", "4111 1111\n1111 1111"),
    ("Karte 4111-1111\n1111-1111 12 26", "kreditkarte", "4111-1111\n1111-1111"),
    # Wort ohne Leerzeichen an der Nummer
    ("KontoDE89 3704 0044 0532 0130 00", "iban", "DE89 3704 0044 0532 0130 00"),
    ("IBAN DE89 3704 0044 0532 0130 00bitte", "iban", "DE89 3704 0044 0532 0130 00"),
    ("IBAN DE89 3704 0044 0532 0130 00Bitte", "iban", "DE89 3704 0044 0532 0130 00"),
    ("IBAN DE89370400440532013000Danke", "iban", "DE89370400440532013000"),
    ("IBAN DE89 3704 0044\n 0532 0130 00", "iban", "DE89 3704 0044\n 0532 0130 00"),  # Umbruch mit Einzug
    ("Karte 4111 1111\n  1111 1111", "kreditkarte", "4111 1111\n  1111 1111"),
    ("iban_DE89370400440532013000_x", "iban", "DE89370400440532013000"),
    ("Nr.-4111111111111111", "kreditkarte", "4111111111111111"),
    # E-Mail: das Wort dahinter gehört nicht zur Adresse
    ("an max@nordlicht.exampleBitte melden", "email", "max@nordlicht.example"),
    ("an max@nordlicht.DEBitte melden", "email", "max@nordlicht.DE"),
])
def test_weitere_schreibweisen_werden_im_wortlaut_gefunden(text, art, wert):
    assert (art, wert) in _kette_modul().fundstellen(text, {"personen": ()})


@pytest.mark.parametrize("text", [
    "65170839j004",  # SV-Nummer klein, Prüfziffer falsch
    "65 170839 J 004",  # in Gruppen, Prüfziffer falsch
    "DE89 3704\n\n0044 0532 0130 00",  # Leerzeile: zwei Absätze, keine Nummer
    "4111 1111\n\n1111 1111",
    "abcde89370400440532013000",  # mitten in einer Hexkette, klein
    "ABCDE89370400440532013000",  # mitten in einer Hexkette, groß
    "de89370400440532013000ab",  # Hexkette, klein, Buchstaben dahinter
    "DE89370400440532013000AB",  # Hexkette, groß, Buchstaben dahinter
    "4111  1111 1111 1111",  # zwei Leerzeichen sind keine Lücke einer Nummer
    "x-4111111111111111",  # Teil einer ID mit Bindestrich
    "64170373f992",  # Docker-ID: klein am Stück mit Hexbuchstabe, Prüfziffer stimmt
    "de89 3704\n0044 0532 0130 00",  # klein und umbrochen: zwei Zeilen einer Hexkette
    "41111111\n11111111",  # zwei Zahlen untereinander, Prüfziffer stimmt
    "4111\n1111\n1111\n1111",  # Spalte von Zahlen
])
def test_weitere_schreibweisen_ohne_treffer(text):
    assert _kette_modul().fundstellen(text, {"personen": ()}) == []


@pytest.mark.parametrize("text", [
    "an Mailmax@nordlicht.example",  # Wort davor ist von der Adresse nicht zu unterscheiden
    "an max@nordlicht.De",
    "an max@nordlicht.dE",
])
def test_email_bleibt_erkannt(text):
    assert [art for art, _ in _kette_modul().fundstellen(text, {"personen": ()})] == ["email"]


@pytest.mark.parametrize("baustein", ["AB12 ", "aDE12 ", "DE89 1234 1234 1234 1234 1234 ", "4111 ", "4111\n",
                                      "4111-", "12 345678 A 12 ", "a@b.cDe ", "0123456789abcdef",
                                      "a" * 50 + "@" + "b." * 20,
                                      "Hallo Welt, das ist ein Satz mit Zahl 12. "])
def test_lange_texte_bleiben_schnell(baustein):
    """1 MB Text aus einem Baustein, der jedem Muster einen Anfang bietet (mentor-skills-q62.35). Eine
    Zeichenkette ohne Leerzeichen brauchte für die E-Mail Zeit im Quadrat ihrer Länge, 1 MB rund 20
    Minuten. Am 30.12.2026 dauerte „4111 “ am längsten (knapp 2 s)."""
    import time
    text = baustein * (1_000_000 // len(baustein))
    anfang = time.perf_counter()
    _kette_modul().fundstellen(text, {"personen": ()})
    assert time.perf_counter() - anfang < 5


def test_unbekannte_laendercodes_bremsen_nicht():
    """2 MB „AB12 “: Jeder Anfang sah wie eine IBAN aus und wurde Stück für Stück gekürzt (6 s). Ein Code,
    den es nicht gibt, fängt jetzt keinen Treffer an (gemessen 0,4 s)."""
    import time
    anfang = time.perf_counter()
    _kette_modul()._funde("iban", "AB12 " * 400_000)
    assert time.perf_counter() - anfang < 2


def _swift_register() -> dict[str, str]:
    """Aufbau des Kontoteils je Land aus dem IBAN-Register von SWIFT, das python-stdnum mitbringt."""
    from stdnum import numdb
    register = {}
    for zeile in Path(numdb.__file__).with_name("iban.dat").read_text(encoding="utf-8").splitlines():
        if 'bban="' in zeile and len(zeile.split(" ", 1)[0]) == 2:
            register[zeile[:2]] = zeile.split('bban="')[1].split('"')[0]
    return register


def test_iban_aufbau_entspricht_dem_swift_register():
    """Die Tabelle gegen das Register (dazu kommen dort Teilregister, die stdnum nicht führt). Die Länge
    folgt aus dem Aufbau."""
    from stdnum.iban import _struct_re
    register = _swift_register()
    kette = _kette_modul()
    assert len(register) > 80 and {land: kette.IBAN_AUFBAU.get(land) for land in register} == register
    assert {land: kette.IBAN_LAENGE[land] for land in register} == {
        land: 4 + sum(int(n) for n, _ in _struct_re.findall(bban)) for land, bban in register.items()}


def _mit_pruefziffer(land: str, konto: str) -> str:
    kette = _kette_modul()
    rest = int((konto + land + "00").translate(kette.BUCHSTABE_ALS_ZAHL)) % 97
    return f"{land}{98 - rest:02d}{konto}"


def test_jeder_iban_aufbau_wird_ganz_gelesen():
    """Ein Tippfehler im Aufbau („8n“, „4!x“) fiele beim Zerlegen still weg, und das Land bekäme eine
    kürzere Länge. Das betrifft vor allem die Teilregister, die kein Test mit einer Quelle vergleicht."""
    kette = _kette_modul()
    for land, aufbau in kette.IBAN_AUFBAU.items():
        assert "".join(f"{anzahl}!{art}" for anzahl, art in kette.IBAN_TEILE[land]) == aufbau, land


# mentor-skills-q62.36: Hexketten in Vierergruppen („be23 5088 …“) trafen etwa eine von 2600 Reihen als IBAN,
# weil die Kette an jeder Stelle des Kontoteils Buchstaben annahm. Das Register sagt je Land, wo eine
# Ziffer stehen muss.
@pytest.mark.parametrize("land, konto", [("DE", "370400440532013A00"), ("BE", "53900754703A"),
                                         ("EE", "38220011020A5685"), ("AT", "19043002345A3201"),
                                         ("AD", "0001203A200359100100"), ("NL", "ABN30417164300")])
def test_buchstabe_wo_das_register_eine_ziffer_verlangt_ist_keine_iban(land, konto):
    iban = _mit_pruefziffer(land, konto)
    assert _kette_modul().fundstellen(f"Konto {iban} bitte", {"personen": ()}) == [], iban


@pytest.mark.parametrize("land, konto", [("AD", "00012030200359100A0B"), ("NL", "ABNA0417164300"),
                                         ("BF", "BF0840101300463574000390"), ("CI", "CI0080111301134291200589"),
                                         ("GB", "WEST12345698765432")])
def test_buchstabe_wo_das_register_ihn_erlaubt_bleibt_eine_iban(land, konto):
    iban = _mit_pruefziffer(land, konto)
    for text in (iban, iban.lower()):
        assert ("iban", text) in _kette_modul().fundstellen(f"Konto {text} bitte", {"personen": ()})


def _kette_modul():
    if str(ROOT / "guardrails" / "gateway") not in sys.path:
        sys.path.insert(0, str(ROOT / "guardrails" / "gateway"))
    import kette
    return kette


def test_unbekanntes_modell_landet_nicht_im_wortlaut_im_protokoll(paket, tmp_path):
    _, kette = lade_kette(paket)
    verweigert(kette, anthropic("Hallo", model=GEHEIM))
    assert GEHEIM not in (tmp_path / "gateway.jsonl").read_text()


def test_modellweg_muss_eine_zahl_sein(tmp_path):
    from guardrails import regelwerk
    regeln = tmp_path / "rules.yaml"
    regeln.write_text(TEXT.replace("  - name: modell-lokal\n    modellweg: 4", "  - name: modell-lokal\n    modellweg: true"),
                      encoding="utf-8")
    with pytest.raises(regelwerk.RegelwerkFehler):
        compiler.kompiliere(regeln, tmp_path / "paket")


# --- Befunde aus dem Sicherheitsreview: alle Felder lesen, Ausweichen nach Muster sperren ---


@pytest.mark.parametrize("feld,wert", [
    ("tools", [{"name": "mail", "description": f"Schickt an {GEHEIM}", "input_schema": {"type": "object"}}]),
    ("response_format", {"type": "json_schema", "json_schema": {"name": "x", "description": GEHEIM}}),
    ("prediction", {"type": "content", "content": f"an {GEHEIM}"}),
    ("unbekanntes_feld", GEHEIM),
])
def test_inhalt_in_jedem_feld_der_anfrage_wird_gelesen(paket, feld, wert):
    _, kette = lade_kette(paket)
    data = anthropic("Hallo")
    data[feld] = wert
    assert vor(kette, data)["model"] == "modell-eu"


def test_zahlen_und_schluesselnamen_werden_gelesen(paket):
    _, kette = lade_kette(paket)
    data = anthropic("Lege an")
    data["messages"].append({"role": "assistant", "content": [
        {"type": "tool_use", "id": "t1", "name": "hr", "input": {"steuer_id": 86095742719}}]})
    # Eine Zahl kann die Kette nicht durch einen Platzhalter ersetzen: Die Nachprüfung verweigert.
    assert "nicht alle Personendaten" in verweigert(kette, data)
    data = anthropic("Lege an")
    data["messages"].append({"role": "assistant", "content": [
        {"type": "tool_use", "id": "t1", "name": "crm", "input": {GEHEIM: True}}]})
    assert vor(kette, data)["model"] == "modell-eu"


def test_signatur_ist_kein_versteck(paket):
    _, kette = lade_kette(paket)
    data = anthropic("Lege an")
    data["messages"].append({"role": "assistant", "content": [
        {"type": "tool_use", "id": "t1", "name": "crm", "input": {"type": "thinking", "signature": GEHEIM}}]})
    assert vor(kette, data)["model"] == "modell-eu"


def test_interne_felder_von_litellm_zaehlen_nicht(paket):
    """So sieht `data` im Chat-Weg aus (gemessen am Abbild): metadata mit der E-Mail des Nutzers."""
    _, kette = lade_kette(paket)
    data = {"model": "modell-us", "messages": [{"role": "user", "content": "Hallo"}]}
    data.update(metadata={"user_api_key_user_email": GEHEIM, "requester_metadata": {}},
                proxy_server_request={"body": {"a": GEHEIM}},
                secret_fields={"raw_headers": {"x": GEHEIM}}, litellm_logging_obj=object())
    assert vor(kette, data, call_type="acompletion")["model"] == "modell-us"
    data["metadata"]["requester_metadata"] = {"kunde": GEHEIM}
    assert vor(kette, data, call_type="acompletion")["model"] == "modell-eu"
    # Responses-Form: LiteLLM schreibt in litellm_metadata, das liest die Kette nicht.
    data = {"model": "modell-us", "input": "Hallo", "litellm_metadata": {"user_api_key_user_email": GEHEIM}}
    assert vor(kette, data, call_type="aresponses")["model"] == "modell-us"


@pytest.mark.parametrize("feld", ["content_policy_fallbacks", "fallbacks", "mock_testing_fallbacks", "Fallbacks"])
def test_jedes_ausweichfeld_wird_verweigert_auch_leer(paket, feld):
    _, kette = lade_kette(paket)
    data = anthropic("Hallo")
    data[feld] = []
    assert "fallbacks" in verweigert(kette, data)


def test_metadata_des_clients_auf_v1_messages_wird_gelesen(paket):
    _, kette = lade_kette(paket)
    data = anthropic("Hallo")
    data["metadata"] = {"user_id": GEHEIM}
    assert vor(kette, data)["model"] == "modell-eu"


def test_metadata_des_clients_auf_v1_responses_wird_gelesen(paket):
    """Im Responses-Weg legt LiteLLM seine Daten in litellm_metadata ab (gemessen); metadata ist
    das Feld des Clients und geht zum Anbieter."""
    _, kette = lade_kette(paket)
    data = {"model": "modell-us", "input": "Hallo", "litellm_metadata": {}, "metadata": {"notiz": GEHEIM}}
    assert vor(kette, data, call_type="aresponses")["model"] == "modell-eu"


# --- Schluss-Review 24.12. (mentor-skills-qnb.29): Verweise auf Dateien und Bilder sind unlesbar ---

# Jede bekannte Form, in der eine Anfrage auf eine Datei oder ein Bild zeigt, statt sie einzubetten:
# (Weg, Inhaltsteil). Die Kette sieht den Inhalt nicht, also behandelt sie ihn wie eine eingebettete
# Datei. Eine neue Form gehört hierher.
VERWEISE = [
    # /v1/messages (Anthropic): Quellen vom Typ url und file, Datei-Upload in den Container
    ("anthropic_messages", {"type": "image", "source": {"type": "url", "url": "https://scan.example/a.png"}}),
    ("anthropic_messages", {"type": "document", "source": {"type": "url", "url": "https://scan.example/a.pdf"}}),
    ("anthropic_messages", {"type": "document", "source": {"type": "file", "file_id": "file_011abc"}}),
    ("anthropic_messages", {"type": "image", "source": {"type": "file", "file_id": "file_011abc"}}),
    ("anthropic_messages", {"type": "container_upload", "file_id": "file_011abc"}),
    # /v1/chat/completions (OpenCode): Bild per Adresse, auch als blanke Zeichenkette, Datei per ID,
    # Ton als Rohdaten ohne data:-Vorsatz
    ("acompletion", {"type": "image_url", "image_url": {"url": "https://scan.example/a.png"}}),
    ("acompletion", {"type": "image_url", "image_url": "https://scan.example/a.png"}),
    ("acompletion", {"type": "file", "file": {"file_id": "file-abc123"}}),
    ("acompletion", {"type": "file", "file": {"file_data": "JVBERi0xLjQ=", "filename": "a.pdf"}}),
    ("acompletion", {"type": "input_audio", "input_audio": {"data": "UklGRg==", "format": "wav"}}),
    # /v1/responses (Codex): Bild per Adresse oder ID, Datei per Adresse, ID oder Rohdaten
    ("aresponses", {"type": "input_image", "image_url": "https://scan.example/a.png"}),
    ("aresponses", {"type": "input_image", "file_id": "file-abc123"}),
    ("aresponses", {"type": "input_file", "file_url": "https://scan.example/a.pdf"}),
    ("aresponses", {"type": "input_file", "file_id": "file-abc123"}),
    ("aresponses", {"type": "input_file", "file_data": "JVBERi0xLjQ=", "filename": "a.pdf"}),
    # Review qnb.29: Bildschirmfoto eines Computer-Calls, gespeicherte Einträge und Ton beim Anbieter,
    # Datei per URI, Bild in einem verschachtelten Werkzeugergebnis
    ("aresponses", {"type": "computer_call_output", "call_id": "c1",
                    "output": {"type": "computer_screenshot", "image_url": "https://scan.example/s.png"}}),
    ("aresponses", {"type": "item_reference", "id": "msg_abc123"}),
    ("acompletion", {"type": "file", "file": {"file_uri": "gs://ablage/a.pdf"}}),
    ("anthropic_messages", {"type": "tool_result", "tool_use_id": "t1", "content": [
        {"type": "image", "source": {"type": "url", "url": "https://scan.example/a.png"}}]}),
]


def _mit_teil(call_type: str, teil: dict) -> dict:
    if call_type == "aresponses":
        return {"model": "modell-us", "input": [{"role": "user", "content": [
            {"type": "input_text", "text": "Was steht hier?"}, teil]}]}
    if call_type == "acompletion":
        return {"model": "modell-us", "messages": [{"role": "user", "content": [
            {"type": "text", "text": "Was steht hier?"}, teil]}]}
    data = anthropic("Was steht hier?")
    data["messages"][0]["content"].append(teil)
    return data


@pytest.mark.parametrize("call_type,teil", VERWEISE, ids=[f"{c}-{t['type']}-{i}" for i, (c, t) in enumerate(VERWEISE)])
def test_verweis_auf_datei_oder_bild_wird_verweigert_weil_unlesbar(paket, tmp_path, call_type, teil):
    _, kette = lade_kette(paket)
    assert "Dateien" in verweigert(kette, _mit_teil(call_type, teil), call_type=call_type)
    assert protokoll(tmp_path)[-1]["behandlung"] == "datei-unlesbar"


@pytest.mark.parametrize("werkzeug", [
    {"type": "file_search", "vector_store_ids": ["vs_abc"]},
    {"type": "code_interpreter", "container": {"type": "auto", "file_ids": ["file-abc123"]}},
])
def test_werkzeug_mit_dateien_beim_anbieter_wird_verweigert(paket, werkzeug):
    """Abgelegte Dateien beim Anbieter (Vektorspeicher, Container) sieht die Kette nicht."""
    _, kette = lade_kette(paket)
    data = {"model": "modell-us", "input": "Fass zusammen", "tools": [werkzeug]}
    assert "Dateien" in verweigert(kette, data, call_type="aresponses")


@pytest.mark.parametrize("call_type,teil", [
    ("anthropic_messages", {"type": "document", "source": {"type": "text", "media_type": "text/plain",
                                                           "data": "Protokoll der Runde"}}),
    ("anthropic_messages", {"type": "document", "source": {"type": "content", "content": [
        {"type": "text", "text": "Protokoll der Runde"}]}}),
    ("acompletion", {"type": "text", "text": "Siehe https://wiki.example/seite"}),
])
def test_lesbarer_inhalt_geht_weiter(paket, call_type, teil):
    """Text als Dokument und eine Adresse im Fließtext bleiben lesbar: kein Verweis auf eine Datei."""
    _, kette = lade_kette(paket)
    assert vor(kette, _mit_teil(call_type, teil), call_type=call_type)["model"] == "modell-us"


def test_text_im_dokument_wird_gelesen(paket):
    _, kette = lade_kette(paket)
    teil = {"type": "document", "source": {"type": "text", "media_type": "text/plain", "data": f"An {GEHEIM}"}}
    assert vor(kette, _mit_teil("anthropic_messages", teil))["model"] == "modell-eu"


def test_werkzeugschema_mit_eigenschaft_file_id_geht_weiter(paket):
    """Im Schema eines Werkzeugs ist `file_id` ein Parametername (Wert: Schema), kein Verweis."""
    _, kette = lade_kette(paket)
    data = anthropic("Hallo")
    data["tools"] = [{"name": "ablage", "description": "Legt ab", "input_schema": {
        "type": "object", "properties": {"file_id": {"type": "string"}, "file_url": {"type": "string"}}}}]
    assert vor(kette, data)["model"] == "modell-us"



@pytest.mark.parametrize("call_type,data", [
    ("anthropic_messages", {**anthropic("Fass zusammen"), "container": "container_011abc"}),
    ("aresponses", {"model": "modell-us", "input": "Fass zusammen",
                    "tools": [{"type": "code_interpreter", "container": "cntr_abc123"}]}),
    ("aresponses", {"model": "modell-us", "input": "Fass zusammen", "prompt": {"id": "pmpt_abc", "version": "2"}}),
    ("acompletion", {"model": "modell-us", "messages": [
        {"role": "user", "content": "Weiter"}, {"role": "assistant", "audio": {"id": "audio_abc123"}}]}),
])
def test_gespeicherter_inhalt_beim_anbieter_wird_verweigert(paket, call_type, data):
    """Container, gespeicherter Prompt und Ton beim Anbieter: Die Kette sieht den Inhalt nicht."""
    _, kette = lade_kette(paket)
    assert "Dateien" in verweigert(kette, data, call_type=call_type)


def test_werkzeugschema_mit_parametern_type_und_source_geht_weiter(paket):
    """Review qnb.29: Ein Parameter `type` (Wert: Schema) warf TypeError, `source` galt als Datei."""
    _, kette = lade_kette(paket)
    data = anthropic("Hallo")
    data["tools"] = [{"name": "suche", "description": "Sucht", "input_schema": {
        "type": "object", "properties": {"type": {"type": "string"}, "source": {"type": "string"},
                                         "image_url": {"type": "string"}, "audio": {"type": "object"}}}}]
    data["messages"].append({"role": "assistant", "content": [
        {"type": "tool_use", "id": "t1", "name": "suche", "input": {"source": {"type": "git", "ref": "main"},
                                                                   "container": "nginx"}}]})
    assert vor(kette, data)["model"] == "modell-us"

# --- Budget je Schlüssel (q62.11, ersetzt die Budget-Vorgaben der Hand-Konfiguration im IT-Kit) ---

BUDGET = "budget: {je_schluessel: 20, hoechstens: 50, zeitraum: 30d}\n"
assert BUDGET in TEXT
OHNE_BUDGET = TEXT.replace(BUDGET, "")


def test_budget_und_modellrechte_je_schluessel_in_der_config(paket):
    import yaml
    s = yaml.safe_load((paket / "gateway" / "config.yaml").read_text(encoding="utf-8"))["litellm_settings"]
    assert s["default_key_generate_params"] == {
        "max_budget": 20, "budget_duration": "30d", "models": ["modell-us", "modell-eu", "modell-lokal"]}
    assert s["upperbound_key_generate_params"] == {"max_budget": 50, "budget_duration": "30d"}


def test_ohne_budget_nur_die_modellrechte(tmp_path):
    import yaml
    regeln = tmp_path / "rules.yaml"
    regeln.write_text(OHNE_BUDGET, encoding="utf-8")
    compiler.kompiliere(regeln, tmp_path / "paket")
    s = yaml.safe_load((tmp_path / "paket" / "gateway" / "config.yaml").read_text(encoding="utf-8"))["litellm_settings"]
    assert s["default_key_generate_params"] == {"models": ["modell-us", "modell-eu", "modell-lokal"]}
    assert "upperbound_key_generate_params" not in s


@pytest.mark.parametrize("budget,erwartet", [
    ("budget:\n  je_schluessel: 60\n  hoechstens: 50\n  zeitraum: 30d\n", "je_schluessel darf nicht über hoechstens"),
    ("budget:\n  je_schluessel: 0\n  hoechstens: 50\n  zeitraum: 30d\n", "je_schluessel"),
    ("budget:\n  je_schluessel: 20\n  hoechstens: 50\n  zeitraum: monatlich\n", "zeitraum"),
    ("budget:\n  je_schluessel: 20\n  zeitraum: 30d\n", "hoechstens"),
    ("budget: 20\n", "budget:"),
])
def test_compiler_lehnt_ein_kaputtes_budget_ab(tmp_path, budget, erwartet):
    from guardrails import regelwerk
    regeln = tmp_path / "rules.yaml"
    regeln.write_text(OHNE_BUDGET.replace("regeln:", budget + "\nregeln:", 1), encoding="utf-8")
    with pytest.raises(regelwerk.RegelwerkFehler) as fehler:
        compiler.kompiliere(regeln, tmp_path / "paket")
    assert any(erwartet in f for f in fehler.value.fehler), fehler.value.fehler
