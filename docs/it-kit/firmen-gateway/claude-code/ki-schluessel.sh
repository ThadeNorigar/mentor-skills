#!/bin/sh
# apiKeyHelper für Claude Code: gibt den persönlichen Gateway-Schlüssel an Claude Code.
# Claude Code liest ihn von stdout; das ist der vorgesehene Weg für apiKeyHelper. Den Aufruf
# durch den Agenten selbst sperrt managed-settings.json.
# Installieren als /usr/local/bin/ki-schluessel (ausführbar). Die Schlüsseldatei legt die IT
# mit litellm/schluessel-anlegen.sh an und bringt sie der Person mit Rechten 600.
set -eu
datei="${KI_SCHLUESSEL_DATEI:-$HOME/.config/ki-gateway/schluessel}"
[ -r "$datei" ] || { echo "Gateway-Schlüssel fehlt: $datei" >&2; exit 1; }
tr -d '\r\n' < "$datei"
