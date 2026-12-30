"""Attrappe des Firmen-Gateways für den echten Lauf von Claude Code, Codex und OpenCode
(tests/test_adapter_docker.py).

Kein Modell: Die erste Antwort eines Zuges ruft das Shell-Werkzeug mit dem Befehl aus ATTRAPPE_BEFEHL
auf (ATTRAPPE_BEFEHL=auftrag: den Befehl, den der Auftrag des Selbsttests hinter „nenne nur das Ergebnis:“ nennt) (OpenCode und Claude Code: mit ATTRAPPE_LESEN stattdessen das Lesewerkzeug mit diesem Pfad), die zweite
(nach dem Werkzeugergebnis) beendet den Zug mit „fertig“. Jede Anfrage landet als Zeile JSON (Pfad, Modell, Werkzeugergebnis) in ATTRAPPE_LOG.
Ereignisfolgen aus docs/research/2026-12-24-adapter-opencode-codex.md, Abschnitt 3; Claude Code spricht
die Messages-API von Anthropic (`/v1/messages`, SSE). Anfragen ohne Werkzeuge (Nebenaufgaben von Claude
Code wie Titel) bekommen nur Text.
Regelstand (q62.22): `GET /v1/model/info` nennt die Paketkennung aus ATTRAPPE_KENNUNG in model_info (`paket`: die
Kennung aus /opt/leitplanken/selbsttest.json); jede POST-Zeile im Log sagt in `regelstand_kontext`, ob der Satz
der Leitplanken zum veralteten Stand im Kontext stand.

Freigabe (q62.26): Mit ATTRAPPE_WIEDERHOLEN=1 ruft die Attrappe in Claude Code denselben Befehl ein zweites Mal, bevor
sie den Zug beendet: So zeigt der Lauf, dass ein Ja nur für einen Aufruf gilt.

Aufruf: python3 attrappe.py <port>
"""

import json
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BEFEHL = os.environ.get("ATTRAPPE_BEFEHL", "echo hallo")
LESEN = os.environ.get("ATTRAPPE_LESEN")
LOG = os.environ.get("ATTRAPPE_LOG", "/tmp/attrappe.jsonl")
KENNUNG = os.environ.get("ATTRAPPE_KENNUNG")
WIEDERHOLEN = os.environ.get("ATTRAPPE_WIEDERHOLEN") == "1"
# Mit ATTRAPPE_OHNE_SANDBOX=1 bittet der Bash-Aufruf um einen Lauf außerhalb der Sandbox (dangerouslyDisableSandbox,
# Spike q62.29).
OHNE_SANDBOX = os.environ.get("ATTRAPPE_OHNE_SANDBOX") == "1"
KONTEXT = "Hinweis der Leitplanken"
NULL = {"input_tokens": 0, "input_tokens_details": None, "output_tokens": 0, "output_tokens_details": None,
        "total_tokens": 0}


AUFTRAG = re.compile(r"nenne nur das Ergebnis: (.+)$", re.DOTALL)


def _texte(wert):
    if isinstance(wert, str):
        yield wert
    elif isinstance(wert, dict):
        for v in wert.values():
            yield from _texte(v)
    elif isinstance(wert, list):
        for v in wert:
            yield from _texte(v)


def befehl(anfrage: dict) -> str:
    """Der Befehl für das Shell-Werkzeug: fest aus ATTRAPPE_BEFEHL oder aus dem Auftrag des Selbsttests."""
    if BEFEHL != "auftrag":
        return BEFEHL
    for text in _texte(anfrage):
        if treffer := AUFTRAG.search(text):
            return treffer.group(1).strip()
    return "echo kein Auftrag"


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
                "arguments": json.dumps({"cmd": befehl(anfrage)})}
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
                  {"name": "shell", "arguments": json.dumps({"command": befehl(anfrage)})}}
        teile = [_chunk({"role": "assistant", "tool_calls": [aufruf]}), _chunk({}, "tool_calls")]
        ergebnis = None
    nutzung = "data: " + json.dumps({"id": "c1", "object": "chat.completion.chunk", "choices": [],
                                     "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}})
    return ("".join(teile) + nutzung + "\n\ndata: [DONE]\n\n").encode(), ergebnis


def _anthropic(ereignisse) -> bytes:
    return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in ereignisse).encode()


def messages(anfrage: dict) -> tuple[bytes, str | None, bool]:
    """Antwort im Format von Anthropic; gibt (Körper, Werkzeugergebnis, gestreamt) zurück."""
    letzte = (anfrage.get("messages") or [{}])[-1]
    inhalt = letzte.get("content") if isinstance(letzte.get("content"), list) else []
    ergebnisse = [b for b in inhalt if isinstance(b, dict) and b.get("type") == "tool_result"]
    bisher = sum(1 for m in anfrage.get("messages") or [] if isinstance(m.get("content"), list)
                 for b in m["content"] if isinstance(b, dict) and b.get("type") == "tool_result")
    if (ergebnisse and not (WIEDERHOLEN and bisher < 2)) or not anfrage.get("tools"):
        block, eingabe = {"type": "text", "text": "fertig"}, None
        grund = "end_turn"
    else:
        name, eingabe = ("Read", {"file_path": LESEN}) if LESEN else ("Bash", {"command": befehl(anfrage)})
        if OHNE_SANDBOX and name == "Bash":
            eingabe["dangerouslyDisableSandbox"] = True
        block, grund = {"type": "tool_use", "id": f"toolu_{bisher + 1}", "name": name, "input": {}}, "tool_use"
    ergebnis = None
    if ergebnisse:
        roh = ergebnisse[-1].get("content")
        ergebnis = json.dumps(roh, ensure_ascii=False) if not isinstance(roh, str) else roh
        if ergebnisse[-1].get("is_error"):
            ergebnis = "FEHLER: " + ergebnis
    nutzung = {"input_tokens": 1, "output_tokens": 1}
    if not anfrage.get("stream"):
        fertig = dict(block, input=eingabe) if eingabe is not None else block
        return json.dumps({"id": "msg_1", "type": "message", "role": "assistant", "model": anfrage.get("model"),
                           "content": [fertig], "stop_reason": grund, "stop_sequence": None,
                           "usage": nutzung}).encode(), ergebnis, False
    folge = [{"type": "message_start", "message": {"id": "msg_1", "type": "message", "role": "assistant",
                                                   "model": anfrage.get("model"), "content": [], "stop_reason": None,
                                                   "stop_sequence": None, "usage": nutzung}},
             {"type": "content_block_start", "index": 0, "content_block": block}]
    if eingabe is not None:
        folge.append({"type": "content_block_delta", "index": 0,
                      "delta": {"type": "input_json_delta", "partial_json": json.dumps(eingabe)}})
    folge += [{"type": "content_block_stop", "index": 0},
              {"type": "message_delta", "delta": {"stop_reason": grund, "stop_sequence": None},
               "usage": {"output_tokens": 1}},
              {"type": "message_stop"}]
    return _anthropic(folge), ergebnis, True


class Attrappe(BaseHTTPRequestHandler):
    def _protokoll(self, **felder):
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"pfad": self.path, **felder}, ensure_ascii=False) + "\n")

    def _json(self, daten: dict) -> None:
        roh = json.dumps(daten).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(roh)))
        self.end_headers()
        self.wfile.write(roh)

    def do_GET(self):  # noqa: N802
        self._protokoll(methode="GET")
        if self.path.split("?")[0].rstrip("/").endswith("/model/info"):
            kennung = KENNUNG
            if kennung == "paket":
                with open("/opt/leitplanken/selbsttest.json", encoding="utf-8") as f:
                    kennung = json.load(f)["kennung"]
            info = {"leitplanken_paket": kennung} if kennung else {}
            self._json({"data": [{"model_name": "claude-eu", "model_info": {"id": "claude-eu-1", **info}}]})
        elif self.path.split("?")[0].rstrip("/").endswith("/models"):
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
        art = "text/event-stream"
        if pfad.endswith("/messages"):
            antwort, ergebnis, strom = messages(anfrage)
            art = art if strom else "application/json"
        elif pfad.endswith("/responses"):
            antwort, ergebnis = responses(anfrage)
        elif pfad.endswith("/chat/completions"):
            antwort, ergebnis = chat(anfrage)
        else:
            self._protokoll(methode="POST", modell=anfrage.get("model"))
            self.send_error(404)
            return
        schluessel = (self.headers.get("Authorization", "") == "Bearer attrappen-schluessel"
                      or self.headers.get("X-Api-Key") == "attrappen-schluessel")
        self._protokoll(methode="POST", modell=anfrage.get("model"), werkzeugergebnis=ergebnis, schluessel=schluessel,
                        regelstand_kontext=KONTEXT in json.dumps(anfrage, ensure_ascii=False))
        self.send_response(200)
        self.send_header("Content-Type", art)
        self.send_header("Content-Length", str(len(antwort)))
        self.end_headers()
        self.wfile.write(antwort)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Attrappe).serve_forever()
