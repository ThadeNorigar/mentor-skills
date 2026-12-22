#!/bin/sh
# Legt einen persönlichen Schlüssel mit Budget-Deckel an.
# Aufruf, mit LITELLM_MASTER_KEY in der Umgebung:
#   ./schluessel-anlegen.sh <kennung> <ausgabedatei> [budget]
# Der Schlüssel geht nur in die Ausgabedatei (Rechte 600), nie auf den Bildschirm.
set -eu

kennung="${1:?Kennung der Person fehlt}"
datei="${2:?Ausgabedatei fehlt}"
budget="${3:-20}"
gateway="${GATEWAY_URL:-http://127.0.0.1:4000}"
: "${LITELLM_MASTER_KEY:?LITELLM_MASTER_KEY fehlt}"

case "$kennung" in
  *[!a-z0-9._-]*) echo "Kennung nur aus a-z, 0-9, Punkt, Strich" >&2; exit 1 ;;
esac
case "$budget" in
  ''|*[!0-9]*) echo "Budget als ganze Zahl" >&2; exit 1 ;;
esac

umask 077
antwort="$(mktemp)"
trap 'rm -f "$antwort"' EXIT

curl -sS --fail -X POST "$gateway/key/generate" \
  -H "Authorization: Bearer $LITELLM_MASTER_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"user_id\": \"$kennung\", \"key_alias\": \"$kennung\", \"max_budget\": $budget, \"budget_duration\": \"30d\", \"models\": [\"mistral-large\"]}" \
  -o "$antwort"

python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["key"])' "$antwort" > "$datei"
echo "Schlüssel für $kennung: gesetzt ($datei)"
