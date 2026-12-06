# Recherche: Werkzeuge fürs Setup und passende Skills je Werkzeug

Stand 21.11.2026, Ticket mentor-skills-nm6.25. Gesamt-Confidence 70 %.
Sterne, Lizenzen und Push-Daten per `gh api` am 21.11.2026. „Alle 5“ heißt: Claude Code,
Claude Desktop, Codex CLI, OpenCode, Goose.

## Kernaussage

- **Lokal mit Dateien ist der einzige Weg, der überall gleich läuft.** Für Word, Excel,
  PowerPoint, PDF und CSV reichen die Anthropic-Skills `docx`, `xlsx`, `pptx`, `pdf`
  (Apache 2.0, siehe `docs/research/2026-11-18-lizenzen-office-skills.md`), in allen fünf
  Agenten, ohne Cloud-Konto.
- **Offizielle Cloud-Wege gibt es fast überall, aber nur bei US-Anbietern** und meist mit
  Admin-Freigabe: Microsoft Work IQ MCP, Google Workspace MCP (Developer Preview), Notion MCP,
  Atlassian Rovo MCP, Zoom MCP, Webex Meetings MCP. Nur Zoom belegt einen EU-Endpunkt.
- **Lücken:** OpenDocument (.odt/.ods/.odp) und Apple iWork haben nur kleine Community-Server;
  NotebookLM hat für Privat und Workspace keine API; OneNote keinen eigenen offiziellen Server;
  Google Meet keinen eigenen MCP; ein Protokoll-Skill fehlt bei Anthropic.
- **Besprechungen:** Für deutsche Protokolle ist lokale Transkription (Whisper) der
  verlässlichste Standard, die Cloud-Transkripte der Plattformen sind die Alternative.

## Agenten: wer lädt Skills, wer spricht MCP

| Agent | SKILL.md | MCP | Quelle | Confidence |
|---|---|---|---|---|
| Claude Code | ja, `.claude/skills` | stdio und HTTP (`claude mcp add --transport http`) | [Notion-Doku](https://developers.notion.com/docs/get-started-with-mcp), nm6.14 | 95 % |
| Claude Desktop | per Upload, ungeprüft | Konfigurationsdatei, Custom Connectors | [Google Workspace MCP](https://developers.google.com/workspace/guides/configure-mcp-servers) | 75 % |
| Codex CLI | `.agents/skills`, `~/.agents/skills`, **nicht** `.claude/skills` | stdio, Streamable HTTP, OAuth (`codex mcp login`) | [Skills](https://learn.chatgpt.com/docs/build-skills), [MCP](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) | 85 % |
| OpenCode | `.opencode/skills`, `.claude/skills`, `.agents/skills` | stdio, Remote mit OAuth als Standard | [Skills](https://opencode.ai/docs/skills/), [MCP](https://opencode.ai/docs/mcp-servers/) | 95 % |
| Goose | Erweiterung „Skills“, standardmäßig an; `.agents/skills`, `.claude/skills` | stdio, `streamable_http`, kein SSE | [Skills](https://goose-docs.ai/docs/guides/context-engineering/using-skills), [Extensions](https://goose-docs.ai/docs/getting-started/using-extensions) | 75 % |

Goose liegt jetzt unter `aaif-goose/goose` (Apache 2.0). Folge: Skills gehören nach
`.agents/skills/` (alle drei Nicht-Claude-Agenten) und zusätzlich nach `.claude/skills/`
(Confidence 85 %). Wer nur stdio kann, nimmt die Brücke `mcp-remote` zu Remote-Servern.

## Dokumente

| Variante | Empfehlung | Lizenz / Sterne | Lokal oder Cloud | Voraussetzung | DSGVO | Agenten |
|---|---|---|---|---|---|---|
| Word (.docx) | anthropics/skills `docx` | Apache 2.0 | lokal | Python/Node, LibreOffice für PDF | unauffällig | alle 5 |
| Word (.docx) | [GongRzhe/Office-Word-MCP-Server](https://github.com/GongRzhe/Office-Word-MCP-Server) | MIT, 2.116, letzter Push 12/2025 | lokal, stdio | keine | unauffällig | alle 5 |
| Word Online, OneDrive, SharePoint | [Microsoft Work IQ MCP](https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/work-iq/mcp/overview) | proprietär (Repo [microsoft/work-iq-mcp](https://github.com/microsoft/work-iq-mcp) MIT, Paket mit EULA) | Cloud, Entra-Anmeldung | Abrechnung über Copilot Studio mit Azure-Abo, Global Admin; Copilot-Lizenz laut Quellen widersprüchlich (60 %) | US-Konzern, Schreiben per Richtlinie gesperrt bis Admin freischaltet | alle 5 per HTTP oder `npx -y @microsoft/workiq mcp` (70 %) |
| dto. | [Softeria/ms-365-mcp-server](https://github.com/Softeria/ms-365-mcp-server) | MIT, 1.159, aktiv | lokal, stdio, spricht Graph | Microsoft-Konto, Arbeitskonto mit `--org-mode` | ohne eigene App fremde Client-ID im Mandanten: für Firmen eigene App (`MS365_MCP_CLIENT_ID`) vorschreiben | alle 5 |
| dto. | [Microsoft-365-Connector in Claude](https://support.claude.com/en/articles/15183774-connect-to-microsoft-365) | Dienst | Cloud | Claude-Plan, Admin-Zustimmung | Daten über Anthropic und Microsoft | nur claude.ai/Cowork belegt |
| Google Docs | [Google Workspace MCP](https://developers.google.com/workspace/guides/configure-mcp-servers) (offiziell) | Dienst | Cloud, Streamable HTTP | **Developer Preview**, eigenes Google-Cloud-Projekt mit OAuth-Client | US, kein Datenstandort genannt | Claude Desktop als Custom Connector, übrige per HTTP (75 %) |
| Google Docs | [googleworkspace/cli](https://github.com/googleworkspace/cli) (`gws`, über 100 SKILL.md) | Apache 2.0, 32.420 | lokale CLI | Google-Cloud-Projekt für OAuth | direkt zu Google | alle 5; README: „not an officially supported Google product“ |
| Google Docs | [taylorwilsdon/google_workspace_mcp](https://github.com/taylorwilsdon/google_workspace_mcp) | MIT, 3.557 | lokal, stdio/HTTP | eigener OAuth-Client | direkt zu Google | alle 5 |
| LibreOffice Writer (.odt) | [patrup/mcp-libre](https://github.com/patrup/mcp-libre) | MIT, 122 | lokal, stdio | LibreOffice | unauffällig | alle 5 |
| Apple Pages | [reichenbach/iwork_mcp](https://github.com/reichenbach/iwork_mcp) (JXA) | MIT nur in package.json, **keine LICENSE**, 49 | lokal | macOS mit iWork | unauffällig | alle 5 auf dem Mac |
| PDF | anthropics/skills `pdf` | Apache 2.0 | lokal | Python | unauffällig | alle 5 |
| PDF und mehr nach Markdown | [microsoft/markitdown](https://github.com/microsoft/markitdown) | MIT, 197.318 | lokal | Python | unauffällig | alle 5 |

Kein Anthropic-Office-Skill nennt OpenDocument; `soffice` dient dort nur zur Umwandlung
(0 Treffer für odt/ods/odp in den vier SKILL.md). Umweg .odt nach .docx ist machbar, aber
nirgends beschrieben (70 %). Die Add-ins „Claude für Word/Excel/PowerPoint“ laufen in Office
selbst und sind für keinen der fünf Agenten ein Weg.

## Folien

| Variante | Empfehlung | Lizenz / Sterne | Lokal oder Cloud | Agenten |
|---|---|---|---|---|
| PowerPoint | anthropics/skills `pptx` | Apache 2.0 | lokal | alle 5 |
| PowerPoint | [GongRzhe/Office-PowerPoint-MCP-Server](https://github.com/GongRzhe/Office-PowerPoint-MCP-Server) | MIT, 1.862, letzter Push 12/2025 | lokal | alle 5 |
| PowerPoint Online | Work IQ MCP oder Softeria (wie Word) | wie oben | Cloud | wie oben |
| Google Slides | Google Workspace MCP (Slides-Endpunkt), `gws`, taylorwilsdon | Dienst / Apache 2.0 / MIT | Cloud bzw. lokal plus Google | wie Google Docs |
| LibreOffice Impress (.odp) | patrup/mcp-libre | MIT, 122 | lokal | alle 5 |
| Apple Keynote | reichenbach/iwork_mcp; [ByAxe/keynote-mcp](https://github.com/ByAxe/keynote-mcp) | MIT ohne LICENSE / MIT, 6 | lokal, nur macOS | alle 5 auf dem Mac |

Microsoft hat keinen eigenen PowerPoint- oder Excel-MCP mehr; die Server je Anwendung in
Agent 365 gelten als „legacy“ ([Übersicht](https://learn.microsoft.com/microsoft-agent-365/tooling-servers-overview)).

## Tabellen

| Variante | Empfehlung | Lizenz / Sterne | Lokal oder Cloud | Agenten |
|---|---|---|---|---|
| Excel | anthropics/skills `xlsx` (Formeln rechnet LibreOffice) | Apache 2.0 | lokal | alle 5 |
| Excel | [haris-musa/excel-mcp-server](https://github.com/haris-musa/excel-mcp-server) | MIT, 4.320, aktiv | lokal | alle 5 |
| Excel Online | Work IQ MCP; Softeria (Excel-Werkzeuge schon im Persönlich-Modus) | wie Word | Cloud bzw. lokal plus Graph | wie Word |
| Google Sheets | Google Workspace MCP (Sheets-Endpunkt), taylorwilsdon, `gws` | wie Google Docs | wie Google Docs | wie Google Docs |
| LibreOffice Calc (.ods) | patrup/mcp-libre | MIT | lokal | alle 5 |
| Apple Numbers | reichenbach/iwork_mcp | MIT ohne LICENSE | nur macOS | alle 5 auf dem Mac |
| CSV | kein eigener Skill nötig: `xlsx` nennt CSV/TSV in seiner `description` | Apache 2.0 | lokal | alle 5 (90 %) |

Das `data`-Plugin aus [anthropics/knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins)
bindet Data Warehouses an (Snowflake, BigQuery, Hex, Amplitude), nicht Dateien. Für
„Daten auswerten mit Dashboard“ aus CSV/Excel passt es nicht.

## Notizen und Wissen

| Variante | Empfehlung | Lizenz / Sterne | Lokal oder Cloud | Voraussetzung | DSGVO | Agenten |
|---|---|---|---|---|---|---|
| Obsidian | [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills) (offiziell, nur Skills) | MIT, 53.338 | lokal | kein Konto | unauffällig | laut README Claude Code, Codex, OpenCode; Goose über `.agents/skills` (75 %) |
| Obsidian | [cyanheads/obsidian-mcp-server](https://github.com/cyanheads/obsidian-mcp-server) | Apache 2.0, 714 | lokal | Plugin „Local REST API“ mit API-Schlüssel | unauffällig | alle 5 |
| Notion | [Notion MCP](https://developers.notion.com/docs/get-started-with-mcp) `https://mcp.notion.com/mcp` (offiziell) | Dienst | Cloud, OAuth | alle Pläne, Gäste nicht; SSE endet 23.02.2027 | EU-Datenresidenz nur Enterprise, Integrationen ausgenommen ([Hilfe](https://www.notion.com/help/data-residency)) | alle 5 per HTTP |
| Notion | [makenotion/claude-code-notion-plugin](https://github.com/makenotion/claude-code-notion-plugin) | **keine LICENSE**, 512 | Cloud | wie oben | wie oben | Claude Code; nur auf den Server verweisen, nicht einbinden |
| Confluence (Cloud) | [Atlassian Rovo MCP](https://support.atlassian.com/atlassian-rovo-mcp-server/docs/getting-started-with-the-atlassian-remote-mcp-server/) `https://mcp.atlassian.com/v2/mcp` | Dienst; Repo [atlassian/atlassian-mcp-server](https://github.com/atlassian/atlassian-mcp-server) Apache 2.0, 1.184 | Cloud, OAuth 2.1 | alle Cloud-Pläne, Ratenlimit Free 500/h | globaler Endpunkt, Datenresidenz nicht dokumentiert | Doku nennt Claude Code, Desktop, Codex |
| Confluence (Data Center) | [sooperset/mcp-atlassian](https://github.com/sooperset/mcp-atlassian) | MIT, 6.140 | lokal, Personal Access Token | eigenes Data Center | bleibt im Haus | alle 5 |
| OneNote | Softeria/ms-365-mcp-server (Community) | MIT | lokal plus Graph | privates Konto geht, Arbeitskonto `--org-mode` | wie bei Word | alle 5 |
| OneNote | Work IQ MCP | proprietär | Cloud | wie bei Word | Microsoft | OneNote dort **nicht genannt**, Zugriff auf `/me/onenote` unbelegt (50 %); Microsoft Q&A Mai 2026: kein offizieller OneNote-MCP ([Q&A](https://learn.microsoft.com/en-us/answers/questions/5903640/question-regarding-onenote-mcp)) |
| NotebookLM | **Lücke.** Offiziell nur [NotebookLM Enterprise REST](https://docs.cloud.google.com/agentspace/notebooklm-enterprise/docs/api-notebooks) (Preview): Notebooks verwalten, keine Abfrage | Dienst | Cloud, EU-Multiregion möglich | Lizenz „Gemini Notebook Enterprise“ | | kein MCP |
| NotebookLM | jacob-bd/gemini-notebook-mcp-cli (MIT, 6.550), PleasePrompto/notebooklm-mcp (MIT, 3.448) | MIT | interne Endpunkte bzw. ferngesteuerter Chrome | Google-Cookies lokal | wahrscheinlich gegen Google-AGB (75 %, AGB nicht gelesen) | **nicht empfehlen** |
| Outline | eingebauter MCP unter `<domain>/mcp`, auch selbst gehostet ([Changelog](https://www.getoutline.com/changelog/mcp)) | Dienst | selbst gehostet möglich | | gut, wenn selbst gehostet | Werkzeuge und Anmeldung nicht aus Primärdoku (60 %) |
| Logseq | [ergut/mcp-logseq](https://github.com/ergut/mcp-logseq) | MIT, 352 | lokal, HTTP-API mit Token | | unauffällig | alle 5 |
| Apple Notes, Microsoft Loop | **Lücke.** Nur kleine Community-Server ohne Lizenz oder experimentell | | | | | nicht empfehlen |

Ein Obsidian-Vault ist ein Markdown-Ordner: Datei-Werkzeuge des Agenten plus offizielle
Skills reichen meist, der MCP-Server ist dann überflüssig.

## Besprechungen und Transkripte

| Werkzeug | Transkript beim Anbieter | Deutsch | Abholen per MCP (offiziell) | Voraussetzung | DSGVO |
|---|---|---|---|---|---|
| Microsoft Teams | .docx oder .vtt, Download nur Organisator ([Support](https://support.microsoft.com/office/dc1a8f23-2e20-4684-885e-2152e06a4a8b)); Graph nur .vtt, `OnlineMeetingTranscript.Read.All` ([Graph](https://learn.microsoft.com/en-us/graph/api/calltranscript-get)) | ja ([Learn](https://learn.microsoft.com/microsoftteams/meeting-transcription-captions)) | Work IQ MCP, aber kein Transkript-Werkzeug dokumentiert, nur `fetch`/`ask` (50 %) | Admin-Freigabe, Azure-Abrechnung; laut [Copilot Studio](https://learn.microsoft.com/en-us/microsoft-copilot-studio/use-work-iq) Copilot-Lizenz | US-Konzern, EU Data Boundary für Work IQ ungeprüft |
| Zoom | .vtt zur Cloud-Aufnahme, Pro oder höher | offiziell **nur Englisch** ([KB](https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0065911)), Deutsch unbestätigt (40 %) | [Zoom MCP](https://developers.zoom.us/docs/mcp/faqs/): `recordings_list`, `get_recording_resource`, `get_meeting_assets` | Workplace Pro oder höher, „Meeting summary“ oder „Smart Recording“ an | **EU-Gateway `mcp-eu.zoom.us`**; das Partner-Plugin in knowledge-work-plugins (MIT, Zoom) zeigt auf `mcp-us.zoom.us` und muss umgestellt werden |
| Google Meet | Google Doc im Drive des Organisators; API-Einträge nach 30 Tagen gelöscht ([API](https://developers.google.com/workspace/meet/api/guides/artifacts)) | ja, ungenauer als Englisch ([Hilfe](https://support.google.com/meet/answer/12849897)) | **kein Meet-MCP**; Transkript-Doc über Drive/Docs-MCP lesen (70 %) | Business Standard oder höher | US, Datenstandort offen |
| Webex | .vtt oder .txt ([Hilfe](https://help.webex.com/en-us/article/r0jptm)) | ungeklärt (50 %) | [Webex Meetings MCP](https://developer.webex.com/mcp/docs/meetings-mcp-server): `webex-list-transcripts`, `webex-list-recordings`, `webex-get-meeting-summary` | Admin schaltet im Control Hub frei; Zusammenfassung braucht AI Assistant | US-Konzern, Datenstandort offen |

Webex nennt Claude Code, Claude Desktop und Codex als Clients. Für OpenCode und Goose ist
keiner der Remote-Server getestet (70 %, abgeleitet aus deren HTTP-MCP-Unterstützung).

**Lokal, ohne Cloud (Empfehlung als Standard):**

| Werkzeug | Lizenz / Sterne | Anmerkung |
|---|---|---|
| [openai/whisper](https://github.com/openai/whisper) | MIT, 113.196 | mehrsprachig inkl. Deutsch |
| [ggml-org/whisper.cpp](https://github.com/ggml-org/whisper.cpp) | MIT, 55.386 | CPU, ohne Python |
| [SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) | MIT, 26.922 | schneller |
| [m-bain/whisperX](https://github.com/m-bain/whisperX) | BSD-2-Clause, 25.554 | Sprechertrennung über pyannote |
| [pyannote/pyannote-audio](https://github.com/pyannote/pyannote-audio) | Code MIT; Modell `speaker-diarization-community-1` CC-BY-4.0, **gated** | einmal Hugging-Face-Konto und Token nötig, danach lokal (80 %) |
| [silverstein/minutes](https://github.com/silverstein/minutes) | MIT, 1.612, aktiv | MCP, nimmt auf und transkribiert lokal, Markdown nach `~/meetings/`; README nennt Claude Code, Desktop, Codex, OpenCode; Engine und Deutsch **ungeprüft** |

**Protokoll-Skills:** `anthropics/skills` und `knowledge-work-plugins/productivity` haben
keinen. Nächstes Muster: `knowledge-work-plugins/sales/skills/call-summary` (Apache 2.0,
vertriebslastig, behandelt das Transkript als untrusted content). Community:
`daymade/claude-code-skills` mit `meeting-minutes-taker` (MIT, 1.540 Sterne), sehr lang;
ein Fork wurde von Snyk als „Critical“ eingestuft, vor dem Einbinden prüfen. Folge: Der
Protokoll-Skill ist ein Kandidat für Eigenbau nach ADR 0006 (Confidence 75 %).

**Recht, für alle Besprechungswege:** Aufnahme und Transkription nur mit vorheriger
Information und Einwilligung aller Teilnehmer; heimliches Aufzeichnen ist nach § 201 StGB
strafbar; im Betrieb wahrscheinlich Mitbestimmung nach § 87 Abs. 1 Nr. 6 BetrVG. Keine
Rechtsberatung.

## Lücken

- **OpenDocument und iWork:** nur kleine Community-Server (122 bzw. 49 Sterne, iWork ohne
  LICENSE). Nichts von The Document Foundation oder Apple gefunden; Collabora nicht gezielt
  gesucht (Restrisiko 30 %). Empfehlung: Export nach docx/pptx/xlsx plus Anthropic-Skill (75 %).
- **NotebookLM:** keine brauchbare API für Privat und Workspace; inoffizielle Server
  wahrscheinlich AGB-widrig.
- **OneNote:** kein offizieller Server; Work IQ nur unbelegt; bleibt Softeria (Community).
- **Google Meet:** kein eigener MCP; Google Workspace MCP insgesamt nur Developer Preview.
- **Microsoft Work IQ:** Lizenzbedarf widersprüchlich dokumentiert; Transkriptzugriff und
  EU Data Boundary ungeprüft. Vor einer Empfehlung im eigenen Mandanten testen.
- **Deutsche Transkripte:** Zoom offiziell nur Englisch, Webex ungeklärt.
- **Protokoll aus Transkript:** kein Skill eines Herstellers.
- **Gepflegt?** GongRzhe Word/PowerPoint-MCP seit fast elf Monaten ohne Push.
- **Nicht geprüft:** Lizenz von `@modelcontextprotocol/server-pdf`, MCP-Paket von markitdown,
  Claude Desktop (Remote-MCP je Plan), Goose nur teils aus Primärdoku.

## Vorschlag: Fragen für /setup (höchstens 5)

1. **Womit schreiben Sie Dokumente und Präsentationen?** Microsoft Office als Dateien,
   Microsoft 365 online (OneDrive/SharePoint), Google Docs/Slides, LibreOffice, Apple
   Pages/Keynote, anderes. Folge: lokal `docx`/`pptx` (Standard), online Work IQ oder
   Softeria, Google `gws` oder Workspace MCP; LibreOffice und Apple mit Export-Umweg.
2. **Womit arbeiten Sie mit Zahlen und Tabellen?** Excel, Google Sheets, LibreOffice Calc,
   Numbers, „ich bekomme meist CSV-Exporte“. Folge: `xlsx` deckt Excel und CSV ab.
3. **Wo liegen Ihre Notizen und Ihr Wissen?** Ordner auf dem Rechner, Obsidian, OneNote,
   Notion, Confluence, NotebookLM, keine. Folge: Obsidian-Skills, Notion MCP, Rovo MCP oder
   Softeria; bei NotebookLM ehrlich sagen, dass es keinen Anschluss gibt.
4. **Womit halten Sie Besprechungen ab, und wie soll das Protokoll entstehen?** Teams, Zoom,
   Google Meet, Webex, vor Ort; aus dem Transkript der Plattform oder aus einer Aufnahme auf
   dem eigenen Rechner. Folge: lokale Transkription als Standard, sonst Plattform-Export oder
   deren MCP (Zoom mit EU-Endpunkt).
5. **Dürfen Firmendaten in eine Cloud, und gibt es eine IT, die Zugänge freischaltet?**
   Nur lokal / Cloud ja, ich kann selbst freigeben / Cloud ja, IT muss freigeben. Folge:
   steuert, ob überhaupt Cloud-MCP vorgeschlagen wird, und ob /setup eine Anfrage an die IT
   formuliert (Work IQ, Webex, Google brauchen Admin-Freigabe).
