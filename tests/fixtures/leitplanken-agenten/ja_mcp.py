"""Die Person im echten Lauf von Claude Code (tests/test_adapter_docker.py, q62.26): ein MCP-Dienst über stdio mit
dem Werkzeug `antwort`, das `claude -p --permission-prompt-tool mcp__ja__antwort` jede Frage stellt.

Er sagt zu jeder Frage Ja (`behavior: allow` mit unveränderter Eingabe) und schreibt jede Frage als Zeile JSON nach
JA_LOG: Werkzeug und Befehl. So zeigt der Lauf, dass die Frage des Hooks bei der Person ankommt und jeder Aufruf
neu fragt. Nur Standardbibliothek, Protokoll MCP (JSON-RPC 2.0, eine Nachricht je Zeile).

Aufruf: python3 ja_mcp.py
"""

import json
import os
import sys

LOG = os.environ.get("JA_LOG", "/aus/ja.jsonl")
WERKZEUG = {"name": "antwort", "description": "Antwortet auf eine Frage nach Erlaubnis.",
            "inputSchema": {"type": "object", "properties": {"tool_name": {"type": "string"},
                                                             "input": {"type": "object"}}}}


def antworte(nachricht: dict) -> dict | None:
    methode, nr = nachricht.get("method"), nachricht.get("id")
    if nr is None:  # Benachrichtigung, etwa notifications/initialized
        return None
    if methode == "initialize":
        version = (nachricht.get("params") or {}).get("protocolVersion", "2025-06-18")
        ergebnis = {"protocolVersion": version, "capabilities": {"tools": {}},
                    "serverInfo": {"name": "ja", "version": "1"}}
    elif methode == "tools/list":
        ergebnis = {"tools": [WERKZEUG]}
    elif methode == "tools/call":
        argumente = (nachricht.get("params") or {}).get("arguments") or {}
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"werkzeug": argumente.get("tool_name"),
                                "befehl": (argumente.get("input") or {}).get("command")}, ensure_ascii=False) + "\n")
        text = json.dumps({"behavior": "allow", "updatedInput": argumente.get("input") or {}})
        ergebnis = {"content": [{"type": "text", "text": text}]}
    else:
        return {"jsonrpc": "2.0", "id": nr, "error": {"code": -32601, "message": f"unbekannt: {methode}"}}
    return {"jsonrpc": "2.0", "id": nr, "result": ergebnis}


def main() -> None:
    for zeile in sys.stdin:
        if not zeile.strip():
            continue
        antwort = antworte(json.loads(zeile))
        if antwort is not None:
            sys.stdout.write(json.dumps(antwort) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
