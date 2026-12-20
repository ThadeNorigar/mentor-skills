# 0016 Outlook per COM über ein eigenes kleines Skript

**Status:** angenommen, 20.12.2026 (Adrian), Epic mentor-skills-qnb. Ausnahme von ADR 0006
(einbinden statt nachbauen).

## Kontext

`/mail` soll in Version 1 auch das klassische Outlook unter Windows bedienen, ohne Umweg über
Microsoft Graph. Die Recherche vom 20.12.2026 (`docs/research/2026-12-20-mail-werkzeuge.md`,
Abschnitt Outlook per COM) fand keinen fertigen Baustein, der alles trägt, was `/mail` braucht:
Senden auf dem Server abschaltbar, Entwurf mit Anhang per Pfad, Thread lesen, Message-ID für das
Erkennen des Versands, keine Löschwerkzeuge.

- Der verbreitetste MIT-Server (`anasahmed07/Outlook-Classic-MCP`, 48 Sterne) kann das Senden nur
  im Client sperren und verliert dabei die Entwürfe, weil beides ein Werkzeug ist.
- Die Server mit Sendesperre (`dosev-ai/mcp-office`, 9 Sterne; `AlonSoko/ms-outlook-mcp`, 1 Stern)
  hängen an je einer Person.
- `Aanerud/outlook-desktop-mcp` steht unter AGPL-3.0 und kann keine Entwürfe.
- Keiner liest die Message-ID aus.

## Entscheidung

Das Skillset bringt ein eigenes Skript für Outlook per COM mit (Python, pywin32, über `uv run`).
Es kann genau das, was `/mail` braucht, und nicht mehr:

- lesen nach Absender, Thread (`GetConversation`) und Zeitraum, mit Message-ID über den
  `PropertyAccessor`;
- Ordner auflisten, verschieben, Kategorien setzen, Ordner anlegen;
- Entwurf mit An, CC, BCC und Anhang per Dateipfad;
- eine Mail einzeln senden; abschaltbar über die Einstellung zum Senden in `setup/tools.md`;
- Mail als `.msg` oder Markdown ablegen.

Löschen, in den Papierkorb verschieben und Weiterleiten ohne Entwurf fehlen im Quelltext; ein
Test hält das fest. Muster aus `anasahmed07/Outlook-Classic-MCP` (MIT) werden mit Herkunft
übernommen.

## Erwogene Optionen

- **`mcp-office` empfehlen:** kein Eigenbau, Sendesperre auf dem Server, aber eine Person, keine
  Message-ID. Verworfen.
- **COM erst in Version 2:** weniger Arbeit, aber Firmen mit klassischem Outlook ohne M365-Zugang
  bräuchten Thunderbird oder den `.eml`-Weg. Verworfen.

## Folgen

- Wir pflegen das Skript selbst, mit Tests über eine COM-Attrappe; ein echter Lauf braucht Windows
  mit klassischem Outlook.
- Das neue Outlook und Outlook für Mac kennen kein COM; dort gelten Softeria, Thunderbird oder `.eml`.
- Der Skill-Katalog führt das Skript als Weg für klassisches Outlook.
