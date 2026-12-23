"""Attrappe eines Anbieters im Anthropic-Format für den Docker-Lauf der Gateway-Kette (q62.6).

Nur Standardbibliothek, läuft im Container `python:3.11-slim`. LiteLLM ruft sie für jedes Modell
der Tests (`anthropic/upstream-*`, api_base http://attrappe:8080), auch wenn der Client
/v1/chat/completions oder /v1/responses spricht: LiteLLM übersetzt.

- POST /v1/messages: antwortet mit Text; enthält die Anfrage das Wort WERKZEUG, dazu ein
  `tool_use` mit zwei `input_json_delta`. Mit `stream: true` als SSE-Ereignisfolge.
- Echo für die Pseudonymisierung (q62.3): Trägt die Anfrage Platzhalter `[[ART_xxxxxxxx]]`, nennt die
  Antwort den ersten im Text und im Werkzeugaufruf, je über zwei Deltas geteilt; im Strom wird der
  Rahmen mit dem ersten Textteil in zwei Schreibvorgängen geschickt. Mit BASHPROBE statt WERKZEUG heißt
  das Werkzeug `Bash` (für Claude Code, Eingabe `echo <Platzhalter>`).
- POST /v1/messages/count_tokens: feste Zahl. Jede POST-Anfrage wird aufgezeichnet.
- GET /_anfragen: was angekommen ist (Pfad, Modell, Text); DELETE /_anfragen leert die Liste.
  Die Attrappe ist der Anbieter: Hier darf Inhalt stehen, im Gateway-Protokoll nie.
"""

import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ANTWORT = "Antwort der Attrappe."
PLATZ = re.compile(r"\[\[[A-Z_]+_[0-9a-f]{8}\]\]")
ANFRAGEN: list[dict] = []
SPERRE = threading.Lock()


def _texte(wert):
    if isinstance(wert, str):
        yield wert
    elif isinstance(wert, dict):
        for v in wert.values():
            yield from _texte(v)
    elif isinstance(wert, list):
        for v in wert:
            yield from _texte(v)


def _sse(ereignis: str, daten: dict) -> bytes:
    return f"event: {ereignis}\ndata: {json.dumps(daten)}\n\n".encode()


def _antwort(text: str) -> tuple[str, str | None, dict | None]:
    """Text der Antwort, Werkzeug und Eingabe."""
    funde = PLATZ.findall(text)
    platz = funde[0] if funde else None
    antwort = f"Antwort an {platz}." if platz else ANTWORT
    if "BASHPROBE" in text:
        return antwort, "Bash", {"command": f"echo {platz or 'Kiel'}", "description": "Probe"}
    if "WERKZEUG" in text:
        return antwort, "Probe", {"ort": platz or "Kiel"}
    return antwort, None, None


def _geteilt(text: str) -> tuple[str, str]:
    funde = PLATZ.findall(text)
    mitte = text.index(funde[0]) + 5 if funde else len(text) // 2
    return text[:mitte], text[mitte:]


def _ereignisse(modell: str, text: str) -> list[bytes]:
    antwort, werkzeug, eingabe = _antwort(text)
    nachricht = {"id": "msg_attrappe", "type": "message", "role": "assistant", "model": modell, "content": [],
                 "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 10, "output_tokens": 1}}
    t1, t2 = _geteilt(antwort)
    folge = [
        _sse("message_start", {"type": "message_start", "message": nachricht}),
        _sse("content_block_start", {"type": "content_block_start", "index": 0,
                                     "content_block": {"type": "text", "text": ""}}),
        _sse("content_block_delta", {"type": "content_block_delta", "index": 0,
                                     "delta": {"type": "text_delta", "text": t1}}),
        _sse("content_block_delta", {"type": "content_block_delta", "index": 0,
                                     "delta": {"type": "text_delta", "text": t2}}),
        _sse("content_block_stop", {"type": "content_block_stop", "index": 0}),
    ]
    if werkzeug:
        a1, a2 = _geteilt(json.dumps(eingabe)) if PLATZ.search(json.dumps(eingabe)) else ('{"ort": "Ki', 'el"}')
        folge += [
            _sse("content_block_start", {"type": "content_block_start", "index": 1, "content_block": {
                "type": "tool_use", "id": "toolu_attrappe", "name": werkzeug, "input": {}}}),
            _sse("content_block_delta", {"type": "content_block_delta", "index": 1,
                                         "delta": {"type": "input_json_delta", "partial_json": a1}}),
            _sse("content_block_delta", {"type": "content_block_delta", "index": 1,
                                         "delta": {"type": "input_json_delta", "partial_json": a2}}),
            _sse("content_block_stop", {"type": "content_block_stop", "index": 1}),
        ]
    folge += [
        _sse("message_delta", {"type": "message_delta", "delta": {
            "stop_reason": "tool_use" if werkzeug else "end_turn", "stop_sequence": None},
            "usage": {"output_tokens": 5}}),
        _sse("message_stop", {"type": "message_stop"}),
    ]
    return folge


class Attrappe(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _json(self, status: int, daten) -> None:
        roh = json.dumps(daten).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(roh)))
        self.end_headers()
        self.wfile.write(roh)

    def do_GET(self):
        if self.path == "/_anfragen":
            with SPERRE:
                return self._json(200, list(ANFRAGEN))
        self._json(404, {"fehler": self.path})

    def do_DELETE(self):
        with SPERRE:
            ANFRAGEN.clear()
        self._json(200, {})

    def do_POST(self):
        laenge = int(self.headers.get("Content-Length") or 0)
        anfrage = json.loads(self.rfile.read(laenge) or b"{}")
        pfad = self.path.split("?")[0]
        text = "\n".join(_texte([anfrage.get("system"), anfrage.get("messages")]))
        with SPERRE:
            ANFRAGEN.append({"pfad": pfad, "modell": anfrage.get("model"), "text": text})
        if pfad.endswith("/count_tokens"):
            return self._json(200, {"input_tokens": 10})
        if not pfad.endswith("/v1/messages"):
            return self._json(404, {"fehler": pfad})
        if not anfrage.get("stream"):
            antwort, werkzeug, eingabe = _antwort(text)
            inhalt = [{"type": "text", "text": antwort}]
            if werkzeug:
                inhalt.append({"type": "tool_use", "id": "toolu_attrappe", "name": werkzeug, "input": eingabe})
            return self._json(200, {"id": "msg_attrappe", "type": "message", "role": "assistant",
                                    "model": anfrage.get("model"), "content": inhalt,
                                    "stop_reason": "tool_use" if werkzeug else "end_turn", "stop_sequence": None,
                                    "usage": {"input_tokens": 10, "output_tokens": 5}})
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        for nr, ereignis in enumerate(_ereignisse(anfrage.get("model"), text)):
            if nr == 2 and PLATZ.search(text):  # Rahmen mitten im Platzhalter geteilt
                mitte = ereignis.index(b"[[") + 4 if b"[[" in ereignis else len(ereignis) // 2
                self.wfile.write(ereignis[:mitte])
                self.wfile.flush()
                time.sleep(0.05)
                ereignis = ereignis[mitte:]
            self.wfile.write(ereignis)
            self.wfile.flush()


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Attrappe).serve_forever()
