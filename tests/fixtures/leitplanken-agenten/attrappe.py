"""Attrappe des Firmen-Gateways für den echten Lauf von Codex und OpenCode (tests/test_adapter_docker.py).

Kein Modell: Die erste Antwort eines Zuges ruft das Shell-Werkzeug mit dem Befehl aus ATTRAPPE_BEFEHL
auf (OpenCode: mit ATTRAPPE_LESEN stattdessen das Lesewerkzeug `read` mit diesem Pfad), die zweite
(nach dem Werkzeugergebnis) beendet den Zug mit „fertig“. Jede Anfrage landet als Zeile JSON (Pfad, Modell, Werkzeugergebnis) in ATTRAPPE_LOG.
Ereignisfolgen aus docs/research/2026-12-24-adapter-opencode-codex.md, Abschnitt 3.

Aufruf: python3 attrappe.py <port>
"""

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BEFEHL = os.environ.get("ATTRAPPE_BEFEHL", "echo hallo")
LESEN = os.environ.get("ATTRAPPE_LESEN")
LOG = os.environ.get("ATTRAPPE_LOG", "/tmp/attrappe.jsonl")
NULL = {"input_tokens": 0, "input_tokens_details": None, "output_tokens": 0, "output_tokens_details": None,
        "total_tokens": 0}


def _sse(ereignisse) -> bytes:
    return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in ereignisse).encode()


def _chunk(delta: dict, grund=None) -> str:
    return "data: " + json.dumps({"id": "c1", "object": "chat.completion.chunk", "created": 0, "model": "m",
                                  "choices": [{"index": 0, "delta": delta, "finish_reason": grund}]}) + "\n\n"


def responses(anfrage: dict) -> tuple[bytes, str | None]:
    ergebnisse = [i.get("output") for i in anfrage.get("input", [])
                  if isinstance(i, dict) and i.get("type") == "function_call_output"]
    if ergebnisse:
        item = {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "fertig"}]}
        ergebnis = json.dumps(ergebnisse[-1], ensure_ascii=False)
    else:
        item = {"type": "function_call", "call_id": "call-1", "name": "exec_command",
                "arguments": json.dumps({"cmd": BEFEHL})}
        ergebnis = None
    nr = "resp-2" if ergebnisse else "resp-1"
    return _sse([{"type": "response.created", "response": {"id": nr}},
                 {"type": "response.output_item.done", "item": item},
                 {"type": "response.completed", "response": {"id": nr, "usage": NULL}}]), ergebnis


def chat(anfrage: dict) -> tuple[bytes, str | None]:
    ergebnisse = [m.get("content") for m in anfrage.get("messages", []) if m.get("role") == "tool"]
    if ergebnisse:
        teile = [_chunk({"role": "assistant", "content": "fertig"}), _chunk({}, "stop")]
        ergebnis = json.dumps(ergebnisse[-1], ensure_ascii=False)
    else:
        aufruf = {"index": 0, "id": "call_1", "type": "function",
                  "function": {"name": "read", "arguments": json.dumps({"path": LESEN})} if LESEN else
                  {"name": "shell", "arguments": json.dumps({"command": BEFEHL})}}
        teile = [_chunk({"role": "assistant", "tool_calls": [aufruf]}), _chunk({}, "tool_calls")]
        ergebnis = None
    nutzung = "data: " + json.dumps({"id": "c1", "object": "chat.completion.chunk", "choices": [],
                                     "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}})
    return ("".join(teile) + nutzung + "\n\ndata: [DONE]\n\n").encode(), ergebnis


class Attrappe(BaseHTTPRequestHandler):
    def _protokoll(self, **felder):
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"pfad": self.path, **felder}, ensure_ascii=False) + "\n")

    def do_GET(self):  # noqa: N802
        self._protokoll(methode="GET")
        if self.path.split("?")[0].rstrip("/").endswith("/models"):
            daten = json.dumps({"object": "list", "data": [{"id": "claude-eu", "object": "model"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(daten)))
            self.end_headers()
            self.wfile.write(daten)
        else:
            self.send_error(404)

    def do_POST(self):  # noqa: N802
        anfrage = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        pfad = self.path.split("?")[0]
        if pfad.endswith("/responses"):
            antwort, ergebnis = responses(anfrage)
        elif pfad.endswith("/chat/completions"):
            antwort, ergebnis = chat(anfrage)
        else:
            self._protokoll(methode="POST", modell=anfrage.get("model"))
            self.send_error(404)
            return
        self._protokoll(methode="POST", modell=anfrage.get("model"), werkzeugergebnis=ergebnis,
                        schluessel=self.headers.get("Authorization", "") == "Bearer attrappen-schluessel")
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(antwort)))
        self.end_headers()
        self.wfile.write(antwort)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Attrappe).serve_forever()
