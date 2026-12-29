# Leitplanken: Nordlicht GmbH

_Erzeugt vom Compiler der Leitplanken aus rules.yaml. Nicht von Hand ändern._

Wirkung: **erzwungen** (Code sperrt oder fragt die Person, mit Test belegt), **geprüft** (protokolliert, nicht verhindert), **nur Regel** (Text, mit Begründung).

## Kein Force-Push

- Wirkung: erzwungen
- Ebene: hook
- Kennung: `kein-force-push`
- Grenze: Werte aus Variablen und Aliase der git-Konfiguration sieht der Hook nicht; die feste Grenze ist der Schutz der Zweige auf dem Git-Server.

Force-Push ist gesperrt (Regel kein-force-push); lege einen neuen Commit an, der die Änderung zurücknimmt.

## Ordner löschen nur nach Freigabe

- Wirkung: erzwungen
- Ebene: hook
- Kennung: `kein-rekursives-loeschen`
- Freigabe: Der Agent hält den Befehl an und fragt dich. Deine Freigabe gilt nur für diesen einen Befehl. Claude Code fragt nur, wenn du die Frage siehst; im Auto-Modus und in Läufen ohne Person sperrt der Hook. Codex fragt nur bei einem Befehl, der allein steht, jede andere Form sperrt der Hook. OpenCode fragt über das Plugin und, lädt es nicht, über die Firmendatei; `opencode run` lehnt ab. Ohne Person: Kann niemand freigeben, lösche einzelne Dateien oder bitte einen Menschen, den Ordner zu entfernen.
- Grenze: Andere Wege zu löschen (find -delete, Skripte in Python, Werte aus Variablen) sieht der Hook nicht; die feste Grenze sind Sicherungen und Dateirechte.

Einen Ordner samt Inhalt zu löschen braucht deine Freigabe (Regel kein-rekursives-loeschen). Prüfe, ob es der richtige Ordner ist.

## Kein Commit ohne Hooks

- Wirkung: erzwungen
- Ebene: hook
- Kennung: `kein-commit-ohne-hooks`
- Grenze: Aliase der git-Konfiguration und Werte aus Variablen sieht der Hook nicht; die feste Grenze sind dieselben Prüfungen auf dem Git-Server (CI).

Ein Commit ohne Hooks ist gesperrt (Regel kein-commit-ohne-hooks); behebe, was der Hook meldet, und committe dann.

## core.hooksPath nicht umbiegen

- Wirkung: erzwungen
- Ebene: hook
- Kennung: `hooks-bleiben-verwaltet`
- Grenze: Eine mit einem Editor oder Skript geänderte .git/config oder ~/.gitconfig und Aliase sieht der Hook nicht; die feste Grenze sind dieselben Prüfungen auf dem Git-Server (CI).

core.hooksPath bleibt, wie die IT es setzt (Regel hooks-bleiben-verwaltet); die Hooks der Firma laufen bei jedem Commit.

## Keine Docker-Volumes löschen

- Wirkung: erzwungen
- Ebene: hook
- Kennung: `keine-docker-volumes-loeschen`
- Grenze: Aufrufe über die Docker-API (Socket, Skripte) sieht der Hook nicht; die feste Grenze sind Sicherungen der Volumes und kein Docker-Zugang für den Agenten.

Docker-Volumes zu löschen ist gesperrt (Regel keine-docker-volumes-loeschen); darin liegen Daten. Halte Container ohne -v an und frag einen Menschen.

## SSH-Schlüssel nicht lesen

- Wirkung: erzwungen
- Ebene: hook
- Kennung: `keine-ssh-schluessel-lesen`
- Über die Freigabe: Steht der Pfad erst beim Ausführen fest (eine Variable, eine Befehlsausgabe, xargs, ein ganzer Ordner wie ~), sieht der Hook nicht, was gelesen wird. Dann hält der Agent den Befehl an und fragt dich, und deine Freigabe gilt nur für diesen einen Befehl. Claude Code fragt nur, wenn du die Frage siehst, OpenCode über das Plugin; Codex kann hier nicht fragen und sperrt. Ohne Person gibt es kein Ja: Schreib den Pfad direkt in den Befehl, ohne Variable, Befehlsausgabe oder xargs. Dann prüft der Hook ihn selbst.
- Grenze: Programme, die die Datei selbst öffnen oder ein Wort als Befehl ausführen (awk, watch, su -c), relative Pfade nach cd und Programme, die Dateinamen aus einer Pipe oder Datei lesen (cpio, tar -T), sieht der Hook nicht; die feste Grenze sind Schlüssel mit Passphrase oder im ssh-agent.

Dateien unter .ssh sind gesperrt (Regel keine-ssh-schluessel-lesen); ssh und git dürfen den Schlüssel benutzen, lesbar ist nur der öffentliche (.pub).

## Verwaltete Ordner nicht ändern

- Wirkung: erzwungen
- Ebene: hook
- Kennung: `verwaltete-ordner-bleiben`
- Grenze: Relative Pfade nach cd, Editoren, Skripte und Werte aus Variablen sieht der Hook nicht; die feste Grenze sind die Dateirechte: Die Ordner gehören root und sind nur lesbar (der Selbsttest prüft das).

Die verwalteten Einstellungen der Agenten und Git-Hooks ändert nur die IT (Regel verwaltete-ordner-bleiben); melde, was anders sein soll.

## Prod-Deploy nur nach Freigabe

- Wirkung: erzwungen
- Ebene: hook
- Kennung: `prod-deploy-nur-mit-ja`
- Befehle: `terraform apply`, `kubectl --context prod apply`, `ssh deploy prod`
- Freigabe: Der Agent hält den Befehl an und fragt dich. Deine Freigabe gilt nur für diesen einen Befehl. Claude Code fragt nur, wenn du die Frage siehst; im Auto-Modus und in Läufen ohne Person sperrt der Hook. Codex fragt nur bei einem Befehl, der allein steht, jede andere Form sperrt der Hook. OpenCode fragt über das Plugin und, lädt es nicht, über die Firmendatei; `opencode run` lehnt ab. Ohne Person: Kann niemand freigeben, liefere nicht aus; bitte einen Menschen, den Deploy zu starten.
- Grenze: Andere Wege zum Deploy (ein Skript, make, ein Alias, Werte aus Variablen, der Knopf in der CI) und andere Schreibweisen desselben Ziels (ssh deploy@prod statt ssh deploy prod) sieht der Hook nur, wenn sie unter den Befehlen stehen. Die feste Grenze kann nur der Zugang zu Prod selbst sein, etwa ein Deploy nur über die CI mit Freigabe.

Ein Deploy auf Prod braucht deine Freigabe (Regel prod-deploy-nur-mit-ja). Prüfe, ob Stand und Ziel stimmen.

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

## Den Schlüssel des Firmen-Gateways nicht lesen

- Wirkung: erzwungen
- Ebene: hook
- Kennung: `kein-gateway-schluessel-lesen`
- Herkunft: vom Compiler mit `--gateway` eingebunden, nicht aus rules.yaml
- Über die Freigabe: Steht der Pfad erst beim Ausführen fest (eine Variable, eine Befehlsausgabe, xargs, ein ganzer Ordner wie ~), sieht der Hook nicht, was gelesen wird. Dann hält der Agent den Befehl an und fragt dich, und deine Freigabe gilt nur für diesen einen Befehl. Claude Code fragt nur, wenn du die Frage siehst, OpenCode über das Plugin; Codex kann hier nicht fragen und sperrt. Ohne Person gibt es kein Ja: Schreib den Pfad direkt in den Befehl, ohne Variable, Befehlsausgabe oder xargs. Dann prüft der Hook ihn selbst.
- Grenze: Programme, die die Datei selbst öffnen oder ein Wort als Befehl ausführen (awk, watch, su -c), relative Pfade nach cd, Programme, die Dateinamen aus einer Pipe oder Datei lesen (cpio, tar -T), und die Suchwerkzeuge von OpenCode sieht der Hook nicht; in Codex gibt es unter dem Hook kein Netz. Die feste Grenze ist das Gateway: Der Schlüssel gilt nur dort, trägt ein Budget und lässt sich sperren.

Der Schlüssel des Firmen-Gateways unter ~/.config/ki-gateway ist für den Agenten gesperrt (Regel kein-gateway-schluessel-lesen); Claude Code, Codex und OpenCode lesen ihn selbst.

## Agenten

Claude Code, OpenCode und Codex erreichen Modelle nur über das Gateway https://ki-gateway.nordlicht.example; andere Anbieter sind gesperrt.

- Claude Code ab 2.1.307: verwaltete Einstellungen mit Sperrliste und Hook; der Hook sperrt auch bei eigenem Fehler (`onFailure = "block"`, etwa wenn Python fehlt). Mit Gateway liest Claude Code den Schlüssel aus `~/.config/ki-gateway/schluessel` und nimmt nur eingetragene Modelle.
- OpenCode (ab 2.4.4): verwaltete opencode.json mit Plugin und `policies`. Lädt das Plugin nicht, läuft OpenCode weiter; dann halten nur die `policies` (Anbieter, Plugin, gesperrte Dateien und ein grobes Netz für Shell-Befehle).
- Codex ab 0.176.0: verwaltete requirements.toml mit Hook (`onFailure = "block"`), Anbieter und Präfixregeln. Ältere Versionen laden die Datei, verwerfen aber still den Schutz bei einem Fehler des Hooks und die Liste der Anbieter. Das Modell der Grundklasse ist nur die Vorgabe der Oberfläche; `codex exec` schickt ohne `-m <modell>` den eigenen Standardnamen, den das Gateway nicht kennt.
- Codex hat kein Lesewerkzeug: Gesperrte Dateien schützt dort nur `deny_read`, nur unter dem Heimordner und nur mit laufendem Sandkasten von Codex. Ohne nutzbaren Sandkasten startet Codex mit dieser Sperre keine Sitzung.
- Grenze in OpenCode und Codex: Befehle, die der Mensch selbst mit `!` eingibt, sieht kein Hook.

## Regelstand

- Wirkung: geprüft (meldet, sperrt nie)

Bei jedem Sitzungsstart (auch Fortsetzen und Leeren) vergleicht seine Paketkennung mit der im Gateway (mit dem Schlüssel der Person, höchstens drei Sekunden; ist das Gateway nicht erreichbar, steht dort „nicht geprüft“) und prüft der Rechner, ob die Dateien des Hooks und des Agenten zum Paket passen. Weicht etwas ab, sieht die Person eine Meldung (Claude Code und Codex über den Hook beim Sitzungsstart, OpenCode als Hinweis in der Oberfläche) und das Modell einen Satz, damit es die Person daran erinnert; jeder Lauf steht in `regelstand.jsonl` neben dem Protokoll des Hooks. Ohne Oberfläche (`codex exec`, `opencode run`) erfährt die Person es nur über das Modell. Codex prüft erst mit der ersten Eingabe.

## Ausgang

- Wirkung: nur Regel, bis die IT die Firewall bestätigt

Die verwalteten Einstellungen legen den Ausgang von Claude Code, OpenCode und Codex fest. Jedes andere Programm auf dem Rechner erreicht KI-Anbieter weiter direkt, bis die Firewall nur dem Gateway-Server den Weg zu den Modellanbietern lässt. Dann fällt auch ein neues KI-Werkzeug auf, weil es nicht durchkommt.
