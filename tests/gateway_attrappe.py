"""Attrappe eines Anbieters im Anthropic-Format für den Docker-Lauf der Gateway-Kette (q62.6).

Nur Standardbibliothek, läuft im Container `python:3.11-slim`. LiteLLM ruft sie für jedes Modell
der Tests (`anthropic/upstream-*`, api_base http://attrappe:8080), auch wenn der Client
/v1/chat/completions oder /v1/responses spricht: LiteLLM übersetzt.

- POST /v1/messages: antwortet mit Text; enthält die Anfrage das Wort WERKZEUG, dazu ein
  `tool_use` mit zwei `input_json_delta`. Mit `stream: true` als SSE-Ereignisfolge.
- POST /v1/messages/count_tokens: feste Zahl. Jede POST-Anfrage wird aufgezeichnet.
- GET /_anfragen: was angekommen ist (Pfad, Modell, Text); DELETE /_anfragen leert die Liste.
  Die Attrappe ist der Anbieter: Hier darf Inhalt stehen, im Gateway-Protokoll nie.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ANTWORT = "Antwort der Attrappe."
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


def _ereignisse(modell: str, werkzeug: bool) -> list[bytes]:
    nachricht = {"id": "msg_attrappe", "type": "message", "role": "assistant", "model": modell, "content": [],
                 "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 10, "output_tokens": 1}}
    folge = [
        _sse("message_start", {"type": "message_start", "message": nachricht}),
        _sse("content_block_start", {"type": "content_block_start", "index": 0,
                                     "content_block": {"type": "text", "text": ""}}),
        _sse("content_block_delta", {"type": "content_block_delta", "index": 0,
                                     "delta": {"type": "text_delta", "text": ANTWORT}}),
        _sse("content_block_stop", {"type": "content_block_stop", "index": 0}),
    ]
    if werkzeug:
        folge += [
            _sse("content_block_start", {"type": "content_block_start", "index": 1, "content_block": {
                "type": "tool_use", "id": "toolu_attrappe", "name": "Probe", "input": {}}}),
            _sse("content_block_delta", {"type": "content_block_delta", "index": 1,
                                         "delta": {"type": "input_json_delta", "partial_json": '{"ort": "Ki'}}),
            _sse("content_block_delta", {"type": "content_block_delta", "index": 1,
                                         "delta": {"type": "input_json_delta", "partial_json": 'el"}'}}),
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
        werkzeug = "WERKZEUG" in text
        if not anfrage.get("stream"):
            inhalt = [{"type": "text", "text": ANTWORT}]
            if werkzeug:
                inhalt.append({"type": "tool_use", "id": "toolu_attrappe", "name": "Probe", "input": {"ort": "Kiel"}})
            return self._json(200, {"id": "msg_attrappe", "type": "message", "role": "assistant",
                                    "model": anfrage.get("model"), "content": inhalt,
                                    "stop_reason": "tool_use" if werkzeug else "end_turn", "stop_sequence": None,
                                    "usage": {"input_tokens": 10, "output_tokens": 5}})
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        for ereignis in _ereignisse(anfrage.get("model"), werkzeug):
            self.wfile.write(ereignis)
            self.wfile.flush()


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Attrappe).serve_forever()
