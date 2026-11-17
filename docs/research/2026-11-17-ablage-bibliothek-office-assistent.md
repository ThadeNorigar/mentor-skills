# Recherche: Ablage, Fachbuch-Bibliothek, Office-Werkzeuge, Assistent, Vorlagen

Stand 17.11.2026. Gesamt-Confidence 75 %.

## Ablageorte

| Ort | MCP-Anbindung | Schreiben | Sensible Daten |
|---|---|---|---|
| Markdown-Ordner / Git | keine nötig | ja | am besten, lokal |
| Obsidian | Community, Plugin „Local REST API“ ([mcpservers](https://mcpservers.org/servers/cyanheads/obsidian-mcp-server)); Vault ist Markdown | ja | lokal |
| Logseq | wenige Community-Server ([chatforest](https://chatforest.com/reviews/note-taking-knowledge-management-mcp-servers/)) | ja | lokal |
| Notion | offiziell, `mcp.notion.com` ([stacklok](https://docs.stacklok.com/toolhive/guides-mcp/notion-remote)) | ja | Cloud USA |
| Outline | seit Feb. 2026 eingebaut, auch selbst gehostet ([changelog](https://www.getoutline.com/changelog/mcp)) | ja | selbst gehostet gut |
| Confluence | offiziell, Rovo MCP ([Atlassian](https://www.atlassian.com/blog/announcements/atlassian-rovo-mcp-ga)) | ja | Cloud |
| OneDrive/SharePoint | offiziell, braucht Copilot-Lizenz ([MS Learn](https://learn.microsoft.com/microsoft-agent-365/mcp-server-reference/odspremoteserver)) | ja | Cloud |
| OneNote | kein offizieller Server; Community Softeria, MIT ([glama](https://glama.ai/mcp/servers/@Softeria/ms-365-mcp-server)) | ja | Cloud |
| Google Drive/Docs | Belege dünn ([chatforest](https://chatforest.com/reviews/document-collaboration-wiki-mcp-servers/)) | ja | Cloud |
| Apple Notes | Community, ohne Schreibzugriff | nein | lokal, Mac |

Matts Muster ([setup-Skill](https://github.com/mattpocock/skills/blob/main/skills/engineering/setup-matt-pocock-skills/SKILL.md)): einmal abfragen, Prosa-Datei schreiben, Skills lesen nur den Verweis. Confidence 85 %.

## Fachbuch-Bibliothek

- NotebookLM: API nur in der Enterprise-Version, Lizenz pro Nutzer ([Google Cloud](https://docs.cloud.google.com/agentspace/notebooklm-enterprise/docs/api-notebooks)); MCP-Server inoffiziell. Ungeeignet. Confidence 80 %.
- [shinpr/mcp-local-rag](https://mcpservers.org/servers/shinpr/mcp-local-rag): PDF, DOCX, Markdown, LanceDB lokal, ohne Cloud-Schlüssel.
- Karpathys „LLM-Wiki“: Modell pflegt Markdown-Wiki aus Rohquellen, ohne Vektoren ([noze.it](https://www.noze.it/en/insights/llm-wiki/)); Grenzen bei Masse ([implicator](https://www.implicator.ai/karpathys-llm-wiki-got-16-million-views-the-code-isnt-the-point-2/)).
- Urheberrecht (keine Rechtsberatung, Confidence 60 %): [§ 53](https://www.gesetze-im-internet.de/urhg/__53.html) nicht bei Erwerbszwecken; [§ 44b](https://www.gesetze-im-internet.de/urhg/__44b.html) TDM erlaubt mit Vorbehalt und Löschpflicht, wörtliche Ausgabe strittig ([LG Hamburg Annotation](https://www.ivir.nl/publications/annotatie-bij-landgericht-hamburg-27-september-2024-kneschke-laion/annotatie_auteursrecht_2025_1)); Kopierschutz umgehen verboten ([§ 95a/b](https://www.gesetze-im-internet.de/urhg/__95b.html)).

## Office

- `anthropics/skills`: docx, pptx, xlsx, pdf jetzt Apache 2.0 laut README und `skills/pptx/LICENSE.txt` ([README](https://github.com/anthropics/skills)). Confidence 85 %; docx/xlsx/pdf-Lizenzdateien einzeln nicht geöffnet.
- Google Workspace: verbreitet `taylorwilsdon/google_workspace_mcp`.
- LibreOffice headless, Marp, Slidev, reveal.js: **nicht geprüft**.

## Assistent / Chief of Staff

- [anthropics/knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins), Apache 2.0, 11 Plugins: `productivity` (Aufgaben, Kalender, Kontext), `enterprise-search`, `data`, `marketing`, `legal`; Werkzeuge über `.mcp.json` austauschbar.
- [davekilleen/dex](https://github.com/davekilleen/dex), MIT: Tagesplanung, Meetings, Personenseiten im Vault; Kalender nur Mac.
- `mimurchison/claude-chief-of-staff`, `kbanc85/claudia`: nicht geprüft.

## Vorlagen

`anthropics/skills` enthält `brand-guidelines`, `theme-factory`, `internal-comms`, `doc-coauthoring`
([Ordner](https://github.com/anthropics/skills/tree/main/skills)); Regeln als Text in `SKILL.md`,
Dateien im Skill-Ordner. Wie `brand-guidelines` Vorlagen abfragt: nicht gelesen.

## Offen (nicht recherchiert)

- DSGVO-konforme KI-Anbieter mit EU-Region und AVV (AWS Bedrock Frankfurt, Azure AI Foundry EU Data Zone, Mistral, IONOS, STACKIT, Google Vertex EU).
- Anonymisierung: Microsoft Presidio, Qualität auf Deutsch.
- Bild-, Stimm-, Videoerzeugung: lokal vs. Cloud, Lizenzen, DSGVO.
