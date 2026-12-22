# Leitplanken: Nordlicht GmbH

_Erzeugt vom Compiler der Leitplanken aus rules.yaml. Nicht von Hand ändern._

Wirkung: **erzwungen** (Code sperrt, mit Test belegt), **geprüft** (protokolliert, nicht verhindert), **nur Regel** (Text, mit Begründung).

## Kein Force-Push

- Wirkung: erzwungen
- Ebene: hook
- Kennung: `kein-force-push`

Force-Push ist gesperrt (Regel kein-force-push); lege einen neuen Commit an, der die Änderung zurücknimmt.

## Zugangsdateien nicht mit dem Lesewerkzeug öffnen

- Wirkung: erzwungen
- Ebene: sperre
- Kennung: `keine-zugangsdateien`

Gesperrt für das Werkzeug Read: `**/.env`, `**/.env.*`. Shell-Befehle deckt diese Sperre nicht ab.

## Keine Kundendaten in Chat-Oberflächen

- Wirkung: nur Regel
- Ebene: regel
- Kennung: `keine-kundendaten-im-chat`
- Warum nur Regel: Chat-Oberflächen laufen nicht über das Gateway und haben keine verwalteten Einstellungen für Hooks; keine Ebene über dem Text erreicht sie.

Kundendaten gehören nicht in ChatGPT, claude.ai oder Copilot im Browser; nutze dafür den Agenten mit dem Firmen-Gateway.
