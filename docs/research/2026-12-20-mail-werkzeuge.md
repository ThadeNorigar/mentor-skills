# Recherche: Mail-Werkzeuge für `/mail`

Stand 20.12.2026. Epic `mentor-skills-qnb`, Spec-Sitzung für `/mail`. Zwei Hilfsagenten, nur
Primärquellen (Anbieter-Doku, Quelltext der Repos, flach geklont und gelesen). Nichts installiert,
keine Mail gelesen. Ergänzt `2026-12-13-mail-skillset-firma.md`.

## Kurzantwort

- Alle vier Backoffice-Anforderungen (lesen nach Absender oder Thread, Entwurf mit PDF-Anhang und
  CC, senden, Versand erkennen) erfüllen **Softeria/ms-365-mcp-server**, **TKasperczyk/thunderbird-mcp**
  und **Googles Gmail-MCP**.
- Der **Claude-M365-Konnektor** kann keine Anhänge: „Claude can't attach files to the drafts it
  creates … or send a draft that has attachments“
  ([Doku](https://claude.com/docs/connectors/microsoft/365)).
- **Anhang per Dateipfad** nimmt nur thunderbird-mcp (bis 18 MiB). Softeria und Google wollen
  Base64 im Werkzeugaufruf; das Modell müsste die Datei abschreiben (teuer, kann sie beschädigen,
  85 %). Softeria hat im HTTP-Modus eine Upload-URL.
- **Versand erkennen:** Ob die Kennung eines Entwurfs beim Senden bleibt, dokumentiert keiner
  (Exchange `internetMessageId` wohl ja, 70 %; Gmail `threadId` ja, Nachrichten-ID nein, 75 %;
  Thunderbird 50 %). Robust ist die Suche im Gesendet-Ordner nach Thread, Empfänger, Betreff und
  Zeit nach dem Entwurf.
- **Outlook per COM:** kein fertiger Baustein trägt alles; Entscheidung für ein eigenes Skript in
  ADR 0016.

## Werkzeuge im Vergleich

| | Claude M365 | Claude Gmail | Softeria | thunderbird-mcp | Google Gmail-MCP | Codex gmail / outlook-email |
|---|---|---|---|---|---|---|
| Absender / Thread | ja / unklar | ja / ja (80 %) | ja / ja (85 %) | ja / ja | ja / ja | ja / ja bzw. unklar |
| Entwurf mit CC, BCC | Entwurf ja, CC/BCC unklar | unklar | ja | ja | ja | unklar |
| PDF-Anhang | **nein** | unklar | Base64 < 3 MB, Upload-Session, Upload-URL | **Pfad** oder Base64 | Base64 bis 25 MB | unklar, eher nein |
| Senden / eigene Bestätigung | ja / je Aufruf, im Modus Auto nicht | wie M365 | ja / nein | ja / **Prüffenster Standard** | ja / nein | ja / Codex-Freigabe |
| Senden abschaltbar | ja | ja | `--read-only`, `--enabled-tools` | in Thunderbird-Optionen | Endpunkt ohne Senden, Scope `gmail.readonly` | Admin: nur lesen |
| Gesendet lesen, Kennungen | ja (85 %) / unklar | unklar | ja / `internetMessageId`, `conversationId`, `sentDateTime` | ja / Message-ID, threadId, Datum | ja (`in:sent`) / id, threadId, date; Message-ID nur als Suchfilter | ja / unklar |
| Mail als Datei | unklar | unklar | `get-mail-message-mime` (.eml) | unklar | unklar | unklar |
| Agenten | claude.ai, Desktop, Claude Code mit claude.ai-Login | wie M365 | jeder MCP-Client | jeder stdio-MCP-Client, lokal | HTTP-OAuth-Clients | nur Codex, ChatGPT |
| Lizenz, Datenweg | proprietär, Proxy bei Anthropic | proprietär, Anthropic | MIT, lokal → Graph | MIT, localhost | proprietär, Google | OpenAI-gehostet |

Befunde:

- **Softeria** nutzt ohne Einstellung eine eigene Entra-App (Client-ID in
  [cloud-config.ts](https://github.com/Softeria/ms-365-mcp-server/blob/main/src/cloud-config.ts),
  README „default Softeria app“); eine Firmen-App über `MS365_MCP_CLIENT_ID`. Werkzeuge u. a.
  `list-mail-messages` (KQL `from:`), `list-mail-folder-messages`, `create-draft-email`,
  `add-mail-attachment`, `send-draft-message`, `move-mail-message`, `get-mail-message-mime`, aber
  auch `delete-mail-message`; deshalb `--enabled-tools`
  ([endpoints.json](https://github.com/Softeria/ms-365-mcp-server/blob/main/src/endpoints.json)).
  `MS365_MCP_REQUIRE_CONFIRM` setzt das Modell selbst, ist also keine menschliche Freigabe.
- **thunderbird-mcp**: `searchMessages` (`from:`, `mid:`), `searchByThread`, `saveDraft` (cc, bcc,
  Anhang per Pfad, liefert Message-ID), `sendMail` mit Prüffenster. Einen gespeicherten Entwurf
  kann es nicht abschicken. Mails, die der Nutzer in einem anderen Programm sendet, sieht es nur
  bei synchronisiertem Gesendet-Ordner (80 %)
  ([api.js](https://github.com/TKasperczyk/thunderbird-mcp/blob/main/extension/mcp_server/api.js)).
- **Google Gmail-MCP**: `create_draft` mit `to[]`, `cc[]`, `bcc[]`, `attachments[]` (Base64),
  `send_message` auch per `draftId`, `search_threads` mit `in:sent` und `rfc822msgid:`. Braucht ein
  eigenes Google-Cloud-Projekt mit OAuth-Client
  ([Konfiguration](https://developers.google.com/workspace/gmail/api/guides/configure-mcp-server)).
- **Codex-Plugins** sind Hüllen um OpenAI-gehostete Konnektoren
  ([openai/plugins](https://github.com/openai/plugins)); Anhänge ohne Primärquelle.

## Outlook per COM

| | Outlook-Classic-MCP | outlook-desktop-mcp | mcp-office (`mailmcp`) | ms-outlook-mcp |
|---|---|---|---|---|
| Repo | anasahmed07 | Aanerud | dosev-ai | AlonSoko |
| Lizenz, Sterne, letzter Commit | MIT, 48, 11.11.2026 | **AGPL-3.0**, 76, 15.05.2026 | MIT, 9, 23.09.2026 | MIT, 1, 19.12.2026 (4 Tage alt) |
| Lesen | Absender, Zeitraum; kein Thread-Werkzeug | Zeitraum | Absender, Zeitraum, Thread | Absender, Zeitraum, Thread |
| Entwurf mit Anhang | nur über `send_mail(save_only=True)` | nein | ja, BCC nur über `edit_draft` | ja |
| Senden am Server abschaltbar | nein | nein | ja (`OUTLOOK_ENABLE_SEND`, Vorgabe aus) | ja (`OUTLOOK_MCP_ALLOW_SEND`, Vorgabe aus) |
| Löschen | `delete_mail`, nur im Client sperrbar | Verschieben nach „Gelöschte“ | hinter Schalter | nach „Gelöschte“, kein Schalter |
| Message-ID | nein | nein | nein | nein (Windows) |
| Mail als Datei | nein | nein | nein | `.msg`, HTML, TXT, PDF; `.eml` abgelehnt |

Keiner vereint Lizenz, Pflege, Sendesperre am Server, Anhang per Pfad und Message-ID. Übernehmbare
MIT-Muster aus Outlook-Classic-MCP: Pfad-Sandbox für Anhänge (`utils/paths.py`), Datumsformat für
den Jet-Filter, Betreff merken gegen Doppelversand. Unter Windows schreibt keiner `.eml`.

## Offen

- CC/BCC und Kennungen der Claude-Konnektoren (Doku schweigt).
- Ob Codex und OpenCode einzelne Werkzeuge eines MCP-Servers sperren können (75 %).
- Ob `X-Unsent: 1` in jedem verbreiteten Mailprogramm einen Entwurf öffnet: Test im Bau.
