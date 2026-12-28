"""Pseudonymisierung mit Rückübersetzung und Anonymisierung für die Gateway-Kette (q62.3, q62.7).

Nur Standardbibliothek, wie kette.py. Der Callback leitplanken.py ersetzt in `async_pre_call_hook`
jeden Fund (kette.fundstellen) durch einen Platzhalter und übersetzt Antwort und Strom zurück.

- Platzhalter `[[ART_xxxxxxxx]]`: ASCII ohne Zeichen, die JSON maskiert, darum auch in Tool-Argumenten
  (JSON als Zeichenkette) unverändert. Der Hash ist ein HMAC über den Wert mit einem Salz des
  laufenden Gateways: Derselbe Wert trägt in jeder Anfrage denselben Platzhalter. Das braucht der
  Verlauf: Claude Code schickt Denkblöcke mit Signatur zurück, und die bleiben unverändert.
- Zurückübersetzt wird nur, was diese Anfrage ersetzt hat (#48029: kein Platzhalter aus der Anfrage
  wird zu einem fremden Wert). Die Antwort wird danach nicht neu geprüft (#52045).
- Strom: Ein Platzhalter kann über Deltas und über `bytes`-Brocken geteilt ankommen. Ein Puffer je
  Textstrom hält nur das Ende zurück, das noch Anfang eines Platzhalters sein kann, und gibt es am
  Blockende frei. Denkblöcke (`thinking`, Signaturen) bleiben unberührt.
- In Feldern mit JSON als Zeichenkette (`partial_json`, `arguments`) wird der Wert JSON-maskiert
  eingesetzt.

Anonymisieren (`Zaehlung`): Zählmarken `[[ART_1]]` je Art in der Reihenfolge der Funde, nichts wird
zurückübersetzt, der Callback behält die Zählung nicht.

Die Zuordnung Platzhalter zu Wert lebt nur im Speicher dieser Anfrage, nie im Protokoll.
"""

from __future__ import annotations

import copy
import hashlib
import hmac
import json
import re

JSON_FELDER = {"partial_json", "arguments"}
DENKEN = {"thinking", "redacted_thinking", "thinking_delta", "signature_delta"}


def _marke(art: str, kennung) -> str:
    return f"[[{art.upper().replace('-', '_')}_{kennung}]]"


def ersetze(data: dict, funde: list[tuple[str, str]], platzhalter, ausgenommen=()) -> dict[str, int]:
    """Ersetzt jeden Fund (Art, Wert) in allen Feldern außer `ausgenommen` durch `platzhalter(art, wert)`.
    Namen nur als ganzes Wort („Tom“, nicht in „Tomate“), Kennungen überall. Gibt die Zahl der Werte
    je Art zurück (für das Protokoll, ohne Wert)."""
    ziel = {wert: platzhalter(art, wert) for art, wert in funde}
    if ziel:
        teile = [re.escape(w) if a != "person" else r"(?<!\w)" + re.escape(w) + r"(?!\w)"
                 for a, w in sorted(funde, key=lambda f: -len(f[1]))]
        muster = re.compile("|".join(teile))
        for schluessel in list(data):
            if schluessel not in ausgenommen:
                data[schluessel] = _ersetze_in(data[schluessel], muster, ziel)
    je_art: dict[str, int] = {}
    for art, _ in funde:
        je_art[art] = je_art.get(art, 0) + 1
    return je_art


class Zaehlung:
    """Anonymisieren: Zählmarken `[[ART_1]]` statt Platzhaltern mit Hash. Derselbe Wert (ohne Rücksicht
    auf Groß- und Kleinschreibung) trägt in der Anfrage dieselbe Nummer. Nichts wird zurückübersetzt."""

    def __init__(self):
        self.nummern: dict[tuple[str, str], str] = {}

    def platzhalter(self, art: str, wert: str) -> str:
        schluessel = (art, wert.casefold())
        if schluessel not in self.nummern:
            self.nummern[schluessel] = _marke(art, sum(1 for a, _ in self.nummern if a == art) + 1)
        return self.nummern[schluessel]


class Zuordnung:
    """Platzhalter einer Anfrage: ersetzen in der Anfrage, zurück in Antwort und Strom."""

    def __init__(self, salz: bytes):
        self.salz = salz
        self.werte: dict[str, str] = {}  # Platzhalter -> Wert

    def platzhalter(self, art: str, wert: str) -> str:
        platz = _marke(art, hmac.new(self.salz, wert.casefold().encode(), hashlib.sha256).hexdigest()[:8])
        self.werte.setdefault(platz, wert)
        return platz

    # --- Antwort -----------------------------------------------------------

    def zurueck(self, text: str, maskiert: bool = False) -> str:
        if "[[" not in text:
            return text
        for platz, wert in self.werte.items():
            if platz in text:
                text = text.replace(platz, json.dumps(wert, ensure_ascii=False)[1:-1] if maskiert else wert)
        return text

    def ganz(self, wert, feld: str | None = None, _gesehen=None):
        """Übersetzt alle Zeichenketten eines fertigen Werts zurück: dict, Liste, Objekte von LiteLLM
        (Felder werden gesetzt). Denkblöcke bleiben, wie sie sind."""
        if isinstance(wert, str):
            return self.zurueck(wert, feld in JSON_FELDER)
        gesehen = _gesehen if _gesehen is not None else set()
        if id(wert) in gesehen or isinstance(wert, int | float | bool | bytes) or wert is None:
            return wert
        gesehen.add(id(wert))
        if isinstance(wert, dict):
            if wert.get("type") in DENKEN:
                return wert
            for k in list(wert):
                wert[k] = self.ganz(wert[k], k, gesehen)
        elif isinstance(wert, list):
            for i, v in enumerate(wert):
                wert[i] = self.ganz(v, feld, gesehen)
        elif hasattr(wert, "__dict__"):
            if getattr(wert, "type", None) in DENKEN:
                return wert
            extra = getattr(wert, "__pydantic_extra__", None)
            if isinstance(extra, dict):  # LiteLLM legt viele Felder als Extras ab (Tool-Aufrufe, Responses)
                self.ganz(extra, feld, gesehen)
            for k, v in list(vars(wert).items()):
                if not k.startswith("_") and (isinstance(v, str | dict | list) or hasattr(v, "__dict__")):
                    neu = self.ganz(v, k, gesehen)
                    if neu is not v:
                        try:
                            setattr(wert, k, neu)
                        except (AttributeError, TypeError, ValueError):
                            pass
        return wert

    def puffer(self, maskiert: bool = False) -> Puffer:
        return Puffer(self, maskiert)

    def strom(self) -> Strom:
        return Strom(self)


def _ersetze_in(wert, muster, ziel):
    if isinstance(wert, str):
        return muster.sub(lambda m: ziel[m.group(0)], wert)
    if isinstance(wert, dict):
        return {_ersetze_in(k, muster, ziel) if isinstance(k, str) else k: _ersetze_in(v, muster, ziel)
                for k, v in wert.items()}
    if isinstance(wert, list | tuple):
        return [_ersetze_in(v, muster, ziel) for v in wert]
    return wert


class Puffer:
    """Ein Textstrom (Textblock, Tool-Argumente): gibt frei, was kein angefangener Platzhalter sein kann."""

    def __init__(self, zuordnung: Zuordnung, maskiert: bool):
        self.zuordnung, self.maskiert, self.rest_text = zuordnung, maskiert, ""

    def weiter(self, stueck: str) -> str:
        text = self.rest_text + stueck
        halt = 0
        for platz in self.zuordnung.werte:
            for n in range(min(len(platz) - 1, len(text)), halt, -1):
                if text.endswith(platz[:n]):
                    halt = n
                    break
        frei, self.rest_text = text[:len(text) - halt], text[len(text) - halt:]
        return self.zuordnung.zurueck(frei, self.maskiert)

    def rest(self) -> str:
        frei, self.rest_text = self.rest_text, ""
        return self.zuordnung.zurueck(frei, self.maskiert)


class Strom:
    """Rückübersetzung eines Stroms, Brocken für Brocken. `brocken()` gibt eine Liste zurück (ein
    Brocken kann zurückgehalten werden oder einen freigegebenen Rest vor sich bekommen), `ende()` was
    am Stromende noch aussteht."""

    def __init__(self, zuordnung: Zuordnung):
        self.zuordnung = zuordnung
        self.sse = b""
        self.puffer: dict = {}
        self.art: dict = {}      # Anthropic: Index -> Delta-Typ
        self.letzter: dict = {}  # Chat und Responses: Schlüssel -> letztes Delta-Objekt

    def _puffer(self, schluessel, maskiert: bool) -> Puffer:
        if schluessel not in self.puffer:
            self.puffer[schluessel] = self.zuordnung.puffer(maskiert)
        return self.puffer[schluessel]

    def _rest(self, schluessel) -> str:
        p = self.puffer.pop(schluessel, None)
        return p.rest() if p else ""

    # --- Verteiler ---------------------------------------------------------

    def brocken(self, b) -> list:
        if isinstance(b, bytes | bytearray):
            return [r for r in [self._bytes(bytes(b))] if r]
        if isinstance(b, dict):
            return self._anthropic(b)
        if hasattr(b, "choices"):
            return self._chat(b)
        if isinstance(getattr(b, "type", None), str) and b.type.startswith("response."):
            return self._responses(b)
        return [self.zuordnung.ganz(b)]

    def ende(self) -> list:
        """Am Stromende: ein angefangener SSE-Rahmen geht unverändert hinaus, ein Rest im Puffer als
        eigenes Ereignis (nur Anthropic; bei Chat und Responses geben Ende-Marken die Puffer frei)."""
        aus = []
        for index in [k for k in self.puffer if isinstance(k, int)]:
            aus += [_sse(e) for e in self._anthropic_rest(index)]
        if self.sse:
            aus.append(self.sse)
            self.sse = b""
        return [b"".join(aus)] if aus else []

    # --- /v1/messages ------------------------------------------------------

    def _bytes(self, b: bytes) -> bytes:
        daten = self.sse + b
        rahmen = daten.split(b"\n\n")
        self.sse = rahmen.pop()  # angefangener Rahmen wartet auf den nächsten Brocken
        aus = []
        for roh in rahmen:
            ereignis = _lies_sse(roh)
            if ereignis is None:
                aus.append(roh + b"\n\n")
                continue
            neu = self._anthropic(copy.deepcopy(ereignis))
            aus += [roh + b"\n\n"] if neu == [ereignis] else [_sse(e) for e in neu]
        return b"".join(aus)

    def _anthropic(self, e: dict) -> list[dict]:
        typ = e.get("type")
        if typ == "content_block_delta":
            delta, index = e.get("delta") or {}, e.get("index")
            feld = {"text_delta": "text", "input_json_delta": "partial_json"}.get(delta.get("type"))
            if not feld:
                return [e]
            self.art[index] = delta["type"]
            frei = self._puffer(index, feld == "partial_json").weiter(delta.get(feld, ""))
            if not frei:
                return []
            delta[feld] = frei
            return [e]
        if typ == "content_block_stop":
            return [*self._anthropic_rest(e.get("index")), e]
        if typ == "message_stop":
            reste = [r for i in [k for k in self.puffer if isinstance(k, int)] for r in self._anthropic_rest(i)]
            return [*reste, e]
        return [self.zuordnung.ganz(e)]

    def _anthropic_rest(self, index) -> list[dict]:
        rest = self._rest(index)
        if not rest:
            return []
        feld = "partial_json" if self.art.get(index) == "input_json_delta" else "text"
        return [{"type": "content_block_delta", "index": index,
                 "delta": {"type": self.art.get(index, "text_delta"), feld: rest}}]

    # --- /v1/chat/completions ---------------------------------------------

    def _chat(self, b) -> list:
        for wahl in b.choices or []:
            delta = getattr(wahl, "delta", None)
            if delta is None:
                continue
            nr = getattr(wahl, "index", 0)
            if getattr(delta, "content", None):
                delta.content = self._puffer(("text", nr), False).weiter(delta.content)
            for aufruf in getattr(delta, "tool_calls", None) or []:
                funktion = getattr(aufruf, "function", None)
                schluessel = ("werkzeug", nr, getattr(aufruf, "index", 0))
                self.letzter[schluessel] = aufruf
                if funktion is not None and getattr(funktion, "arguments", None):
                    funktion.arguments = self._puffer(schluessel, True).weiter(funktion.arguments)
            if getattr(wahl, "finish_reason", None):
                rest = self._rest(("text", nr))
                if rest:
                    delta.content = (getattr(delta, "content", None) or "") + rest
                for schluessel in [k for k in self.puffer if k[:2] == ("werkzeug", nr)]:
                    rest = self._rest(schluessel)
                    if rest:
                        aufruf = copy.deepcopy(self.letzter[schluessel])
                        for feld in ("id", "type"):
                            if hasattr(aufruf, feld):
                                setattr(aufruf, feld, None)
                        aufruf.function.name = None
                        aufruf.function.arguments = rest
                        delta.tool_calls = [*(getattr(delta, "tool_calls", None) or []), aufruf]
        return [b]

    # --- /v1/responses -----------------------------------------------------

    def _responses(self, b) -> list:
        typ = b.type
        if typ == "response.output_text.delta":
            schluessel = ("text", b.item_id, getattr(b, "content_index", 0))
        elif typ == "response.function_call_arguments.delta":
            schluessel = ("argumente", b.item_id)
        else:
            schluessel = None
        if schluessel:
            self.letzter[schluessel] = b
            frei = self._puffer(schluessel, schluessel[0] == "argumente").weiter(b.delta)
            if not frei:
                return []
            b.delta = frei
            return [b]
        aus = []
        if typ in ("response.output_text.done", "response.function_call_arguments.done"):
            offen = ("text", b.item_id, getattr(b, "content_index", 0)) if typ.endswith("text.done") else (
                "argumente", b.item_id)
            rest = self._rest(offen)
            if rest:
                vorher = copy.deepcopy(self.letzter[offen])
                vorher.delta = rest
                aus.append(vorher)
        return [*aus, self.zuordnung.ganz(b)]


def _lies_sse(roh: bytes) -> dict | None:
    try:
        zeilen = roh.decode("utf-8").splitlines()
    except UnicodeDecodeError:
        return None
    daten = [z[5:].lstrip() for z in zeilen if z.startswith("data:")]
    if len(daten) != 1:
        return None
    try:
        ereignis = json.loads(daten[0])
    except ValueError:
        return None
    return ereignis if isinstance(ereignis, dict) else None


def _sse(e: dict) -> bytes:
    return f"event: {e.get('type')}\ndata: {json.dumps(e, ensure_ascii=False)}\n\n".encode()
