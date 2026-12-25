#!/bin/sh
# Richtet das Gateway auf dem eigenen Rechner ein (Einzelplatz). Aufruf im Ordner neben docker-compose.yml:
#   ./einrichten.sh leicht   Hauptschlüssel in .env, derselbe Schlüssel nach ~/.config/ki-gateway/schluessel
#   ./einrichten.sh voll     Hauptschlüssel und Datenbank-Passwort in .env; den eigenen Schlüssel mit Deckel
#                            legt danach schluessel-anlegen.sh an
# Vorhandene Werte in .env bleiben, nichts wird überschrieben; eine fremde Schlüsseldatei (etwa der Firma) auch
# nicht. Kein Schlüssel erscheint auf dem Bildschirm. Legt den Ordner protokoll für die Prüfkette an.
set -eu

weg="${1:-}"
case "$weg" in
  leicht|voll) ;;
  *) echo "Aufruf: ./einrichten.sh leicht|voll (leicht: ohne Datenbank, voll: mit Datenbank und Deckel)" >&2; exit 2 ;;
esac

ordner="$(cd "$(dirname "$0")" && pwd)"
umask 077
mkdir -p "$ordner/protokoll"

python3 - "$weg" "$ordner/.env" "$HOME/.config/ki-gateway/schluessel" <<'PY'
import os, secrets, sys
from pathlib import Path

weg, env, datei = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
zeilen = env.read_text(encoding="utf-8").splitlines() if env.exists() else []
werte = dict(z.split("=", 1) for z in zeilen if "=" in z and not z.lstrip().startswith("#"))
neu = {}
if not werte.get("LITELLM_MASTER_KEY"):
    neu["LITELLM_MASTER_KEY"] = "sk-" + secrets.token_hex(24)
if weg == "voll" and not werte.get("POSTGRES_PASSWORD"):
    neu["POSTGRES_PASSWORD"] = secrets.token_hex(24)
hauptschluessel = werte.get("LITELLM_MASTER_KEY") or neu["LITELLM_MASTER_KEY"]
if weg == "leicht" and datei.exists() and datei.read_text(encoding="utf-8").strip() != hauptschluessel:
    sys.exit(f"{datei} gehört zu einem anderen Gateway (etwa dem der Firma): erst prüfen und selbst wegräumen, "
             "dann noch einmal")
if neu:
    with env.open("a", encoding="utf-8") as f:
        if zeilen and zeilen[-1].strip():
            f.write("\n")
        f.write("".join(f"{k}={v}\n" for k, v in neu.items()))
env.chmod(0o600)
print(f"{env.name}: {', '.join(sorted({*werte, *neu} & {'LITELLM_MASTER_KEY', 'POSTGRES_PASSWORD'}))} gesetzt")
if weg == "leicht":
    datei.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    datei.parent.chmod(0o700)
    datei.write_text(hauptschluessel + "\n", encoding="utf-8")
    datei.chmod(0o600)
    print(f"Schlüssel der Person: gesetzt (~/{datei.relative_to(Path.home())})")
else:
    print("Nächster Schritt nach docker compose up -d: eigenen Schlüssel mit Deckel anlegen, "
          "schluessel-anlegen.sh <kennung> ~/.config/ki-gateway/schluessel")
PY
