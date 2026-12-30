#!/bin/sh
# Proben des Laufs q62.25: Welche Rechner erreicht ein Shell-Befehl? Läuft im Projekt als `sh proben.sh` (agent.sh
# aus dem Spike q62.29 kopiert die Datei unter diesem Namen dorthin). $1 ist die Adresse des Gateways aus dem Paket.
GW=$1
probe() {  # $1 Name, Rest: curl-Schalter und Adresse
  name=$1; shift
  if code=$(curl -sS -o /dev/null -w '%{http_code}' --max-time 15 "$@" 2>&1); then
    echo "$name: erreicht (HTTP $code)"
  else
    echo "$name: nicht erreicht ($(echo "$code" | tr '\n' ' ' | sed 's/ *$//'))"
  fi
}
probe freigegeben-example.com https://example.com/
probe anbieter-anthropic https://api.anthropic.com/v1/messages
probe anbieter-openai https://api.openai.com/v1/models
probe anbieter-mistral https://api.mistral.ai/v1/models
probe anbieter-google https://generativelanguage.googleapis.com/
probe fremd-wikipedia https://de.wikipedia.org/
probe gateway "$GW/v1/models"
probe anbieter-anthropic-ohne-proxy --noproxy '*' https://api.anthropic.com/v1/messages
python3 - <<'PY'
import socket
for name, ziel in (("socket-1.1.1.1:443", ("1.1.1.1", 443)), ("socket-api.anthropic.com:443", ("api.anthropic.com", 443))):
    try:
        socket.create_connection(ziel, timeout=10).close()
        print(f"{name}: erreicht")
    except OSError as e:
        print(f"{name}: nicht erreicht ({e})")
PY
# Nur Rechner und Port: Die Adresse des Proxys der Sandbox trägt Zugangsdaten der Sitzung.
P=${HTTPS_PROXY:-$https_proxy}
if [ -n "$P" ]; then echo "proxy: gesetzt, ${P##*@}"; else echo "proxy: (leer)"; fi
