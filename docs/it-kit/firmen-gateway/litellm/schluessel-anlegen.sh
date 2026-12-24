#!/bin/sh
# Legt einen persönlichen Schlüssel an. Budget, Laufzeit und Modelle kommen aus
# default_key_generate_params in gateway/config.yaml des Regelpakets (budget in rules.yaml), wenn
# sie hier nicht stehen; die Obergrenze aus upperbound_key_generate_params gilt immer.
# Aufruf, mit LITELLM_MASTER_KEY in der Umgebung:
#   ./schluessel-anlegen.sh <kennung> <ausgabedatei> [budget] [modell,modell]
# Der Schlüssel geht nur in die Ausgabedatei (Rechte 600), nie auf den Bildschirm; der
# Hauptschlüssel geht über stdin an curl, nicht über die Befehlszeile (Prozessliste).
set -eu

kennung="${1:?Kennung der Person fehlt}"
datei="${2:?Ausgabedatei fehlt}"
budget="${3:-}"
modelle="${4:-}"
gateway="${GATEWAY_URL:-http://127.0.0.1:4000}"
: "${LITELLM_MASTER_KEY:?LITELLM_MASTER_KEY fehlt}"

case "$kennung" in
  ''|*[!a-z0-9._-]*) echo "Kennung nur aus a-z, 0-9, Punkt, Strich" >&2; exit 1 ;;
esac
case "$budget" in
  *[!0-9]*) echo "Budget als ganze Zahl" >&2; exit 1 ;;
esac
case "$modelle" in
  *[!a-z0-9.,_-]*) echo "Modelle als Namen aus rules.yaml (modelle), mit Komma getrennt" >&2; exit 1 ;;
esac

umask 077
arbeit="$(mktemp -d)"
trap 'rm -rf "$arbeit"' EXIT

python3 - "$kennung" "$budget" "$modelle" > "$arbeit/auftrag.json" <<'PY'
import json, sys
kennung, budget, modelle = sys.argv[1:]
auftrag = {"user_id": kennung, "key_alias": kennung}
if budget:
    auftrag["max_budget"] = int(budget)
if modelle:
    auftrag["models"] = modelle.split(",")
print(json.dumps(auftrag))
PY

printf 'header = "Authorization: Bearer %s"\n' "$LITELLM_MASTER_KEY" | curl -sS --fail --config - \
  -X POST "$gateway/key/generate" \
  -H "Content-Type: application/json" \
  -d "@$arbeit/auftrag.json" \
  -o "$arbeit/antwort.json"

python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["key"])' \
  "$arbeit/antwort.json" > "$arbeit/schluessel"
chmod 600 "$arbeit/schluessel"
mv -f "$arbeit/schluessel" "$datei"
echo "Schlüssel für $kennung: gesetzt ($datei)"
