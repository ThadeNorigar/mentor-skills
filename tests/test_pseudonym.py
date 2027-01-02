"""Pseudonymisierung mit Rückübersetzung und Anonymisierung in der Gateway-Kette (q62.3, q62.7), ohne Docker.

Naht: der Callback `gateway/leitplanken.py` aus dem Regelpaket, aufgerufen wie von LiteLLM. Geprüft wird,
was außen sichtbar ist: die Anfrage, die zum Anbieter geht (nach `async_pre_call_hook`), die Antwort
und die Brocken des Stroms, die beim Client ankommen, und das Protokoll. Die Formen der Brocken sind
am Abbild v1.108.33 gemessen (Sonde vom 23.12.2026): `/v1/messages` liefert `bytes` mit SSE-Rahmen,
ohne Strom ein `dict`; `/v1/chat/completions` und `/v1/responses` liefern Objekte von LiteLLM, hier
als einfache Objekte mit denselben Feldern nachgebaut. Der Lauf am echten Abbild steht in
tests/test_gateway_docker.py.
"""

import asyncio
import json
import re
from types import SimpleNamespace

import pytest

from test_gateway import lade_kette, paket, protokoll, schluessel  # noqa: F401 - Fixture paket

STEUER_ID = "86095742719"
PERSON = "Jana Schmid"  # erfunden, steht in der Personenliste von tests/fixtures/leitplanken-gateway/rules.yaml
PLATZ = re.compile(r"\[\[[A-Z_]+_[0-9a-f]{8}\]\]")


@pytest.fixture
def kette(paket):  # noqa: F811
    """Kette, wie der Compiler sie aus rules.yaml baut: Personenliste und Behandlungen von dort."""
    _, k = lade_kette(paket)
    return k


def anfrage(text: str, stream=True, call_id="anfrage-1") -> dict:
    return {"model": "modell-us", "stream": stream, "litellm_call_id": call_id, "max_tokens": 100,
            "system": "Du bist ein Agent.",
            "messages": [{"role": "user", "content": [{"type": "text", "text": text}]}]}


def vor(kette, data, call_type="anthropic_messages"):
    return asyncio.run(kette.async_pre_call_hook(schluessel(), None, data, call_type))


def platzhalter(data) -> list[str]:
    return list(dict.fromkeys(PLATZ.findall(json.dumps(data, ensure_ascii=False))))


def strom(kette, brocken, data) -> list:
    async def quelle():
        for b in brocken:
            yield b

    async def lies():
        return [b async for b in kette.async_post_call_streaming_iterator_hook(schluessel(), quelle(), data)]

    return asyncio.run(lies())


def sse(daten: dict) -> bytes:
    return f"event: {daten['type']}\ndata: {json.dumps(daten)}\n\n".encode()


def ereignisse(brocken: list[bytes]) -> list[dict]:
    roh = b"".join(brocken).decode()
    return [json.loads(z[6:]) for z in roh.splitlines() if z.startswith("data: ")]


def text_und_argumente(evs: list[dict]) -> tuple[str, str]:
    text = "".join(e["delta"].get("text", "") for e in evs if e["type"] == "content_block_delta")
    argumente = "".join(e["delta"].get("partial_json", "") for e in evs if e["type"] == "content_block_delta")
    return text, argumente


# --- Anfrage ------------------------------------------------------------------


def test_anbieter_sieht_platzhalter_statt_kennung_und_name(kette):
    data = vor(kette, anfrage(f"Krankmeldung von {PERSON}, Steuer-ID {STEUER_ID}"))
    gesendet = json.dumps(data, ensure_ascii=False)
    assert STEUER_ID not in gesendet and PERSON not in gesendet
    assert len(platzhalter(data)) == 2
    assert data["model"] == "modell-lokal"


def test_gleicher_wert_gleicher_platzhalter_auch_in_der_naechsten_anfrage(kette):
    """Claude Code schickt den Verlauf jedes Mal neu; Denkblöcke tragen die Platzhalter der letzten Runde
    mit Signatur. Darum ist der Platzhalter je Wert fest, solange das Gateway läuft."""
    erste = vor(kette, anfrage(f"Krankmeldung von {PERSON}", call_id="a"))
    zweite = vor(kette, anfrage(f"Krankmeldung: {PERSON} und Tom Brandt", call_id="b"))
    assert platzhalter(erste)[0] in platzhalter(zweite) and len(platzhalter(zweite)) == 2


def test_in_der_grundklasse_bleibt_die_anfrage_wie_sie_ist(kette):
    data = vor(kette, anfrage("Fasse den Projektplan zusammen, Kai Muster hat ihn geschrieben."))
    assert "Kai Muster" in json.dumps(data, ensure_ascii=False) and platzhalter(data) == []


def test_name_allein_wird_ersetzt_auch_klein_und_als_teil(kette):
    data = vor(kette, anfrage(f"schreib an jana, cc {PERSON} und Herrn Brandt"))
    gesendet = json.dumps(data, ensure_ascii=False)
    for wert in ("jana", "Schmid", "Brandt"):
        assert wert not in gesendet
    assert len(platzhalter(data)) == 3 and data["model"] == "modell-lokal"


def test_protokoll_ohne_wert_und_ohne_platzhalter(kette, tmp_path):
    data = vor(kette, anfrage(f"Krankmeldung von {PERSON}, Steuer-ID {STEUER_ID}"))
    roh = (tmp_path / "gateway.jsonl").read_text(encoding="utf-8")
    assert PERSON not in roh and STEUER_ID not in roh and "Schmid" not in roh
    for p in platzhalter(data):
        assert p not in roh and p[2:-2].split("_")[-1] not in roh
    eintrag = protokoll(tmp_path)[-1]
    assert (eintrag["behandlung"], eintrag["ersetzt"]) == ("pseudonymisieren", {"person": 1, "steuer-id": 1})


# --- Antwort ohne Strom ---------------------------------------------------------


def test_antwort_ohne_strom_wird_zurueckuebersetzt_auch_im_werkzeugaufruf(kette):
    data = vor(kette, anfrage(f"Krankmeldung von {PERSON}", stream=False))
    [p] = platzhalter(data)
    antwort = {"type": "message", "content": [
        {"type": "text", "text": f"Ich schreibe {p}."},
        {"type": "tool_use", "id": "t1", "name": "Mail", "input": {"an": p, "liste": [p]}}]}
    zurueck = asyncio.run(kette.async_post_call_success_hook(data, schluessel(), antwort))
    assert zurueck["content"][0]["text"] == f"Ich schreibe {PERSON}."
    assert zurueck["content"][1]["input"] == {"an": PERSON, "liste": [PERSON]}


def test_fremder_platzhalter_aus_der_anfrage_bleibt_wie_er_ist(kette):
    """#48029: Ein Platzhalter, den die Kette nicht gesetzt hat, wird nie zu einem Wert."""
    fremd = "[[PERSON_00000000]]"
    data = vor(kette, anfrage(f"Krankmeldung von {PERSON}, siehe {fremd}", stream=False))
    [p] = [x for x in platzhalter(data) if x != fremd]
    antwort = {"content": [{"type": "text", "text": f"{p} und {fremd}"}]}
    zurueck = asyncio.run(kette.async_post_call_success_hook(data, schluessel(), antwort))
    assert zurueck["content"][0]["text"] == f"{PERSON} und {fremd}"


# --- Strom /v1/messages (Claude Code) ---------------------------------------


def anthropic_strom(p: str, teile_bei: int) -> list[dict]:
    """Text und Tool-Argumente, der Platzhalter je über zwei Deltas geteilt."""
    text, argumente = f"Mail an {p} ist raus.", json.dumps({"an": p, "betreff": "Krankmeldung"})
    t, a = text.index(p) + teile_bei, argumente.index(p) + teile_bei
    return [
        {"type": "message_start", "message": {"type": "message", "content": [], "model": "upstream"}},
        {"type": "content_block_start", "index": 0, "content_block": {"type": "thinking", "thinking": ""}},
        {"type": "content_block_delta", "index": 0, "delta": {"type": "thinking_delta", "thinking": f"an {p}"}},
        {"type": "content_block_delta", "index": 0, "delta": {"type": "signature_delta", "signature": "sig"}},
        {"type": "content_block_stop", "index": 0},
        {"type": "content_block_start", "index": 1, "content_block": {"type": "text", "text": ""}},
        {"type": "content_block_delta", "index": 1, "delta": {"type": "text_delta", "text": text[:t]}},
        {"type": "content_block_delta", "index": 1, "delta": {"type": "text_delta", "text": text[t:]}},
        {"type": "content_block_stop", "index": 1},
        {"type": "content_block_start", "index": 2,
         "content_block": {"type": "tool_use", "id": "t1", "name": "Mail", "input": {}}},
        {"type": "content_block_delta", "index": 2, "delta": {"type": "input_json_delta", "partial_json": argumente[:a]}},
        {"type": "content_block_delta", "index": 2, "delta": {"type": "input_json_delta", "partial_json": argumente[a:]}},
        {"type": "content_block_stop", "index": 2},
        {"type": "message_delta", "delta": {"stop_reason": "tool_use"}},
        {"type": "message_stop"},
    ]


def nur_block(evs: list[dict], index: int, feld: str) -> str:
    return "".join(e["delta"].get(feld, "") for e in evs if e["type"] == "content_block_delta" and e["index"] == index)


@pytest.mark.parametrize("teile_bei", [1, 2, 9, 16])
def test_strom_messages_uebersetzt_text_und_tool_argumente_ueber_deltas_geteilt(kette, teile_bei):
    data = vor(kette, anfrage(f"Krankmeldung von {PERSON}"))
    [p] = platzhalter(data)
    roh = b"".join(sse(e) for e in anthropic_strom(p, teile_bei))
    # Brocken wie im Probelauf: mehrere Rahmen je Brocken, dazu ein Rahmen mitten im Platzhalter geteilt.
    schnitt = roh.index(p.encode()) + 3
    brocken = [roh[:40], roh[40:schnitt], roh[schnitt:]]
    evs = ereignisse(strom(kette, brocken, data))
    assert nur_block(evs, 1, "text") == f"Mail an {PERSON} ist raus."
    assert json.loads(nur_block(evs, 2, "partial_json")) == {"an": PERSON, "betreff": "Krankmeldung"}
    assert nur_block(evs, 0, "thinking") == f"an {p}"  # Denkblock bleibt pseudonym, die Signatur gilt weiter
    assert [e["type"] for e in evs][-2:] == ["message_delta", "message_stop"]
    assert all(e["type"] != "content_block_delta" or e["delta"].get("text", "x") for e in evs)


def test_strom_ohne_pseudonymisierung_bleibt_byte_fuer_byte_gleich(kette):
    data = vor(kette, anfrage("Hallo"))
    brocken = [b"event: ping\ndata: {\"type\": \"ping\"}\n\nevent: content_blo", b"ck_stop\ndata: {}\n\n"]
    assert strom(kette, brocken, data) == brocken


def test_strom_mit_dict_brocken(kette):
    data = vor(kette, anfrage(f"Krankmeldung von {PERSON}"))
    [p] = platzhalter(data)
    evs = anthropic_strom(p, 4)
    aus = strom(kette, evs, data)
    assert nur_block(aus, 1, "text") == f"Mail an {PERSON} ist raus."


def test_angefangener_platzhalter_am_stromende_geht_nicht_verloren(kette):
    data = vor(kette, anfrage(f"Krankmeldung von {PERSON}"))
    [p] = platzhalter(data)
    brocken = [sse({"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "an " + p[:6]}})]
    assert nur_block(ereignisse(strom(kette, brocken, data)), 0, "text") == "an " + p[:6]


def abwandlungen(p: str) -> list[str]:
    """Wie ein Modell einen Platzhalter verändern könnte (q62.17): Hash gekürzt oder verschoben, Klammern,
    Schreibweise, Leerzeichen."""
    innen = p[2:-2]
    letzte = "0" if p[-3] != "0" else "1"
    return [p[:-3] + "]]", p[:-3] + letzte + "]]", f"[{innen}]", innen, p.lower(), f"[[ {innen} ]]", p[:-2]]


def test_abgewandelter_platzhalter_bleibt_stehen_und_gibt_keinen_wert_preis(kette):
    """q62.17: Nur der genaue Platzhalter wird zurückübersetzt, in Antwort, Werkzeugaufruf und Strom."""
    data = vor(kette, anfrage(f"Krankmeldung von {PERSON}, Steuer-ID {STEUER_ID}", stream=False))
    platz = platzhalter(data)
    assert len(platz) == 2
    for p in platz:
        for form in abwandlungen(p):
            antwort = {"content": [{"type": "text", "text": f"an {form}."},
                                   {"type": "tool_use", "id": "t1", "name": "Mail", "input": {"an": form}}]}
            zurueck = asyncio.run(kette.async_post_call_success_hook(data, schluessel(), antwort))
            assert zurueck["content"][0]["text"] == f"an {form}." and zurueck["content"][1]["input"] == {"an": form}
            evs = [{"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": f"an {form}"}},
                   {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "."}},
                   {"type": "content_block_stop", "index": 0}]
            aus = ereignisse(strom(kette, [b"".join(sse(e) for e in evs)], {**data, "stream": True}))
            text = nur_block(aus, 0, "text")
            assert text == f"an {form}.", (form, text)
            assert PERSON not in text and "Schmid" not in text and STEUER_ID not in text


def test_zurueckuebersetzter_wert_wird_nicht_neu_maskiert(kette):
    """#52045: Die Antwort geht mit den echten Werten hinaus, auch wenn sie selbst Kennungen trägt."""
    data = vor(kette, anfrage(f"Krankmeldung von {PERSON}", stream=False))
    [p] = platzhalter(data)
    antwort = {"content": [{"type": "text", "text": f"{p}, Steuer-ID {STEUER_ID}"}]}
    zurueck = asyncio.run(kette.async_post_call_success_hook(data, schluessel(), antwort))
    assert zurueck["content"][0]["text"] == f"{PERSON}, Steuer-ID {STEUER_ID}"


# --- Strom /v1/chat/completions (OpenCode) ------------------------------------


def ns(**kw):
    return SimpleNamespace(**kw)


def chat_brocken(p: str) -> list:
    argumente = json.dumps({"an": p})
    a = argumente.index(p) + 5

    def stueck(content=None, tool=None, finish=None):
        return ns(id="c1", choices=[ns(index=0, finish_reason=finish, delta=ns(content=content, role=None, tool_calls=tool))])

    return [
        stueck(content="Mail an " + p[:4]),
        stueck(content=p[4:] + "."),
        stueck(tool=[ns(index=0, id="t1", type="function", function=ns(name="Mail", arguments=""))]),
        stueck(tool=[ns(index=0, id=None, type="function", function=ns(name=None, arguments=argumente[:a]))]),
        stueck(tool=[ns(index=0, id=None, type="function", function=ns(name=None, arguments=argumente[a:-3]))]),
        stueck(content="", finish="tool_calls"),
    ], argumente


def test_strom_chat_uebersetzt_text_und_tool_argumente(kette):
    data = vor(kette, anfrage(f"Krankmeldung von {PERSON}"), "acompletion")
    [p] = platzhalter(data)
    brocken, argumente = chat_brocken(p)
    aus = strom(kette, brocken, data)
    deltas = [b.choices[0].delta for b in aus]
    assert "".join(d.content or "" for d in deltas) == f"Mail an {PERSON}."
    # Die letzten Zeichen der Argumente kamen nie an: Was im Puffer lag, gibt die Endmarke frei.
    teile = "".join(t.function.arguments or "" for d in deltas for t in (d.tool_calls or []))
    assert teile == argumente[:-3].replace(p, PERSON)


def test_antwort_chat_ohne_strom(kette):
    data = vor(kette, anfrage(f"Krankmeldung von {PERSON}", stream=False), "acompletion")
    [p] = platzhalter(data)
    antwort = ns(choices=[ns(message=ns(content=f"an {p}", tool_calls=[
        ns(function=ns(name="Mail", arguments=json.dumps({"an": p})))]))])
    zurueck = asyncio.run(kette.async_post_call_success_hook(data, schluessel(), antwort))
    assert zurueck.choices[0].message.content == f"an {PERSON}"
    assert json.loads(zurueck.choices[0].message.tool_calls[0].function.arguments) == {"an": PERSON}


# --- Strom /v1/responses (Codex) ----------------------------------------------


def test_strom_responses_uebersetzt_deltas_und_fertige_ereignisse(kette):
    data = vor(kette, anfrage(f"Krankmeldung von {PERSON}"), "aresponses")
    [p] = platzhalter(data)
    argumente = json.dumps({"an": p})
    a = argumente.index(p) + 7
    brocken = [
        ns(type="response.output_text.delta", item_id="m1", content_index=0, delta="an " + p[:3]),
        ns(type="response.output_text.delta", item_id="m1", content_index=0, delta=p[3:-1]),
        ns(type="response.output_text.done", item_id="m1", content_index=0, text=f"an {p[:-1]}"),
        ns(type="response.function_call_arguments.delta", item_id="f1", delta=argumente[:a]),
        ns(type="response.function_call_arguments.delta", item_id="f1", delta=argumente[a:]),
        ns(type="response.function_call_arguments.done", item_id="f1", arguments=argumente),
        ns(type="response.completed", response=ns(output=[
            ns(type="message", content=[ns(type="output_text", text=f"an {p}")]),
            ns(type="function_call", arguments=argumente)])),
    ]
    aus = strom(kette, brocken, data)
    text = "".join(b.delta for b in aus if b.type == "response.output_text.delta")
    assert text == "an " + p[:-1]  # unvollständig angekommen, unverändert freigegeben
    assert "".join(b.delta for b in aus if b.type == "response.function_call_arguments.delta") == json.dumps(
        {"an": PERSON})
    fertig = aus[-1].response.output
    assert fertig[0].content[0].text == f"an {PERSON}" and json.loads(fertig[1].arguments) == {"an": PERSON}


def test_ohne_protokoll_keine_anfrage_und_keine_zuordnung_im_speicher(kette):
    kette.stand["protokoll"] = "/proc/kein-protokoll/gateway.jsonl"
    with pytest.raises(Exception):
        vor(kette, anfrage(f"Krankmeldung von {PERSON}"))
    assert kette.zuordnungen == {}


def test_zuordnung_endet_mit_der_antwort(kette):
    data = vor(kette, anfrage(f"Krankmeldung von {PERSON}"))
    strom(kette, [sse({"type": "message_stop"})], data)
    assert kette.zuordnungen == {}


class Extras:
    """Wie LiteLLMs Tool-Aufrufe und Responses-Objekte (am Abbild gemessen): Felder nicht in __dict__,
    sondern in __pydantic_extra__."""

    def __init__(self, **felder):
        self.__pydantic_extra__ = felder

    def __getattr__(self, name):
        try:
            return self.__dict__["__pydantic_extra__"][name]
        except KeyError:
            raise AttributeError(name) from None


def test_felder_in_pydantic_extras_werden_zurueckuebersetzt(kette):
    data = vor(kette, anfrage(f"Krankmeldung von {PERSON}", stream=False), "acompletion")
    [p] = platzhalter(data)
    aufruf = Extras(id="t1", type="function", function=Extras(name="Mail", arguments=json.dumps({"an": p})))
    antwort = ns(choices=[ns(message=ns(content=p, tool_calls=[aufruf]))])
    asyncio.run(kette.async_post_call_success_hook(data, schluessel(), antwort))
    assert json.loads(aufruf.function.arguments) == {"an": PERSON}
    ereignis = Extras(type="response.output_item.done", item=Extras(type="message", content=[
        {"type": "output_text", "text": p}]))
    data = vor(kette, anfrage(f"Krankmeldung von {PERSON}"), "aresponses")
    assert strom(kette, [ereignis], data)[0].item.content[0]["text"] == PERSON


def test_ohne_kennung_der_anfrage_wird_nicht_pseudonymisiert_sondern_verweigert(kette, tmp_path):
    data = anfrage(f"Krankmeldung von {PERSON}")
    del data["litellm_call_id"]
    with pytest.raises(Exception):
        vor(kette, data)
    assert PERSON in json.dumps(data, ensure_ascii=False) or not platzhalter(data)
    assert protokoll(tmp_path)[-1]["behandlung"] == "fehler:KeyError" and kette.zuordnungen == {}


# --- Fallback: verweigern statt ungeschützt hinaus ------------------------------


def test_fehler_beim_ersetzen_verweigert(kette, tmp_path, monkeypatch):
    modul = __import__("pseudonym")

    def kaputt(*args, **kwargs):
        raise RuntimeError(PERSON)

    monkeypatch.setattr(modul, "ersetze", kaputt)
    with pytest.raises(Exception) as fehler:
        vor(kette, anfrage(f"Krankmeldung von {PERSON}"))
    assert fehler.value.status_code == 400 and kette.zuordnungen == {}
    assert protokoll(tmp_path)[-1]["behandlung"] == "fehler:RuntimeError"
    assert PERSON not in (tmp_path / "gateway.jsonl").read_text(encoding="utf-8")


def test_bleibt_nach_dem_ersetzen_ein_wert_stehen_wird_verweigert(kette, tmp_path):
    """Eine Kennung als Zahl (nicht als Text) kann kein Platzhalter ersetzen; die Nachprüfung findet sie."""
    data = anfrage("Trag das ein")
    data["messages"].append({"role": "assistant", "content": [
        {"type": "tool_use", "id": "t1", "name": "hr", "input": {"steuer_id": int(STEUER_ID), "name": PERSON}}]})
    with pytest.raises(Exception) as fehler:
        vor(kette, data)
    assert "nicht alle Personendaten" in fehler.value.detail["error"] and kette.zuordnungen == {}
    assert protokoll(tmp_path)[-1]["behandlung"] == "ersetzen-unvollstaendig"


def test_teil_eines_anderen_worts_bleibt_stehen(kette):
    data = vor(kette, anfrage("Tom gießt das Tomatenbeet, Krankmeldung", stream=False))
    gesendet = json.dumps(data, ensure_ascii=False)
    assert "Tomatenbeet" in gesendet and len(platzhalter(data)) == 1


def test_nachpruefung_protokolliert_klasse_und_treffer(kette, tmp_path):
    data = anfrage("Trag das ein")
    data["messages"].append({"role": "assistant", "content": [
        {"type": "tool_use", "id": "t1", "name": "hr", "input": {"steuer_id": int(STEUER_ID)}}]})
    with pytest.raises(Exception):
        vor(kette, data)
    eintrag = protokoll(tmp_path)[-1]
    assert (eintrag["schutzklasse"], eintrag["regel"], eintrag["behandlung"]) == (
        "beschaeftigtendaten", "beschaeftigtendaten-pseudonym", "ersetzen-unvollstaendig")
    assert eintrag["treffer"] == {"beschaeftigtendaten": {"steuer-id": 1}}


# --- Anonymisieren: Zählmarken, nichts zurück -------------------------------------

KARTE = "4111 1111 1111 1111"
ZAEHLMARKE = re.compile(r"\[\[[A-Z_]+_\d+\]\]")


def test_anonymisieren_ersetzt_durch_zaehlmarken(kette, tmp_path):
    data = vor(kette, anfrage(f"Karte {KARTE} von {PERSON}, Kopie an jana und Tom Brandt"))
    gesendet = json.dumps(data, ensure_ascii=False)
    assert KARTE not in gesendet and "Schmid" not in gesendet and "jana" not in gesendet
    assert ZAEHLMARKE.findall(gesendet) == ["[[KREDITKARTE_1]]", "[[PERSON_1]]", "[[PERSON_2]]", "[[PERSON_3]]"]
    assert data["model"] == "modell-lokal" and kette.zuordnungen == {}
    eintrag = protokoll(tmp_path)[-1]
    assert (eintrag["behandlung"], eintrag["ersetzt"]) == ("anonymisieren", {"kreditkarte": 1, "person": 3})


def test_gleicher_wert_gleiche_zaehlmarke(kette):
    data = vor(kette, anfrage(f"Karte {KARTE}: {PERSON} hat sie, {PERSON.lower()} auch"))
    assert ZAEHLMARKE.findall(json.dumps(data))[1:] == ["[[PERSON_1]]", "[[PERSON_1]]"]


def test_anonymisieren_uebersetzt_nichts_zurueck(kette):
    data = vor(kette, anfrage(f"Karte {KARTE} von {PERSON}", stream=False))
    antwort = {"content": [{"type": "text", "text": "[[PERSON_1]] zahlt mit [[KREDITKARTE_1]]."}]}
    zurueck = asyncio.run(kette.async_post_call_success_hook(data, schluessel(), antwort))
    assert zurueck["content"][0]["text"] == "[[PERSON_1]] zahlt mit [[KREDITKARTE_1]]."
    data = vor(kette, anfrage(f"Karte {KARTE} von {PERSON}"))
    brocken = [sse({"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "[[PERSON_1]]"}})]
    assert strom(kette, brocken, data) == brocken
