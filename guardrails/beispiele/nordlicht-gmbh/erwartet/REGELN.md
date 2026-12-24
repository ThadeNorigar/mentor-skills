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

## Personenbezogene Daten nur an Modelle in der EU

- Wirkung: erzwungen
- Ebene: gateway
- Kennung: `personenbezogen-in-der-eu`
- Schutzklasse: Personenbezogen (`personenbezogen`)

Das Gateway erkennt: email, iban. Die Anfrage geht an ein Modell ab Modellweg 2, sonst an claude-eu.

Personenbezogene Daten gehen nur an Modelle in der EU (Regel personenbezogen-in-der-eu); nimm ein Modell aus dem Gateway.

## Beschäftigtendaten nur pseudonymisiert

- Wirkung: erzwungen
- Ebene: gateway
- Kennung: `beschaeftigtendaten-pseudonym`
- Schutzklasse: Beschäftigtendaten (`beschaeftigtendaten`)

Das Gateway erkennt: steuer-id, sozialversicherungsnummer, 2 Personen der Personenliste, „Krankmeldung“, „Abmahnung“, „Gehaltsabrechnung“. Das Gateway ersetzt jede erkannte Kennung und die Namen der 2 Personen der Personenliste durch Platzhalter und übersetzt die Antwort zurück. Es schützt nur Namen, die auf der Liste stehen; andere Namen und der übrige Text gehen unverändert hinaus. Die Anfrage geht an ein Modell ab Modellweg 3, sonst an ionos-llama.

Beschäftigtendaten gehen nur pseudonymisiert an Modelle ab Modellweg 3 (Regel beschaeftigtendaten-pseudonym).

## Keine Emotionserkennung am Arbeitsplatz

- Wirkung: erzwungen
- Ebene: gateway
- Kennung: `keine-emotionserkennung`
- Schutzklasse: Nie (`nie`)

Das Gateway erkennt: „Emotionserkennung“. Die Anfrage wird verweigert.

Emotionserkennung am Arbeitsplatz ist verboten (AI Act Art. 5, Regel keine-emotionserkennung).

## Agenten

Claude Code, OpenCode und Codex erreichen Modelle nur über das Gateway https://ki-gateway.nordlicht.example; andere Anbieter sind gesperrt.

- Claude Code ab 2.1.307: verwaltete Einstellungen mit Sperrliste und Hook; der Hook sperrt auch bei eigenem Fehler (`onFailure = "block"`, etwa wenn Python fehlt). Mit Gateway liest Claude Code den Schlüssel aus `~/.config/ki-gateway/schluessel` und nimmt nur eingetragene Modelle.
- OpenCode (ab 2.4.4): verwaltete opencode.json mit Plugin und `policies`. Lädt das Plugin nicht, läuft OpenCode weiter; dann halten nur die `policies` (Anbieter, Plugin, gesperrte Dateien und ein grobes Netz für Shell-Befehle).
- Codex ab 0.176.0: verwaltete requirements.toml mit Hook (`onFailure = "block"`), Anbieter und Präfixregeln. Ältere Versionen laden die Datei, verwerfen aber still den Schutz bei einem Fehler des Hooks und die Liste der Anbieter. Das Modell der Grundklasse ist nur die Vorgabe der Oberfläche; `codex exec` schickt ohne `-m <modell>` den eigenen Standardnamen, den das Gateway nicht kennt.
- Codex hat kein Lesewerkzeug: Gesperrte Dateien schützt dort nur `deny_read`, nur unter dem Heimordner und nur mit laufendem Sandkasten von Codex. Ohne nutzbaren Sandkasten startet Codex mit dieser Sperre keine Sitzung.
- Grenze in OpenCode und Codex: Befehle, die der Mensch selbst mit `!` eingibt, sieht kein Hook.

## Ausgang

- Wirkung: nur Regel, bis die IT die Firewall bestätigt

Die verwalteten Einstellungen legen den Ausgang von Claude Code, OpenCode und Codex fest. Jedes andere Programm auf dem Rechner erreicht KI-Anbieter weiter direkt, bis die Firewall nur dem Gateway-Server den Weg zu den Modellanbietern lässt. Dann fällt auch ein neues KI-Werkzeug auf, weil es nicht durchkommt.
