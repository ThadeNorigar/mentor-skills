# Recherche: Welche Ablagen für den Coaching-Verlauf, welche mit Vorlage?

Stand 22.11.2026. Gesamt-Confidence 70 %. Baut auf
[2026-11-17-ablage-bibliothek-office-assistent.md](2026-11-17-ablage-bibliothek-office-assistent.md)
auf (dort: erste MCP-Übersicht) und auf ADR 0003 (Vorlagen für Markdown-Ordner, Obsidian, Outline)
und ADR 0010 (möglichst unabhängig von US-Anbietern). Excel/CSV sind als Ablage ausgeschlossen.

## Was die Ablage leisten muss

- **Inhalt:** Profil (wachsende Prosa), Tagebuch (wöchentliche Check-ins mit Experiment:
  Hypothese, Versuch, Ergebnis), Entwicklungsplan (1–2 Ziele, Kriterien, Review-Termine),
  Stakeholder-Umfrage (nach Rolle verdichtet, ohne Namen). Also: Prosa plus datierte Einträge.
- **Agent liest und schreibt zuverlässig**, in allen Ziel-Agenten (Claude Desktop/Code, Codex,
  OpenCode/OpenWork, Goose). Der kleinste gemeinsame Nenner aller dieser Agenten ist das
  Dateisystem des Arbeitsordners; MCP-Fernserver mit OAuth kann nicht jeder Agent gleich gut
  (Notion und Outline verweisen stdio-only-Clients auf die Brücke `mcp-remote`,
  [Notion](https://developers.notion.com/guides/mcp/get-started-with-mcp),
  [Outline](https://docs.getoutline.com/s/guide/doc/mcp-6j9jtENNKL)).
- **Datenschutz:** Gesundheitsangaben sind besondere Kategorien nach
  [Art. 9 DSGVO](https://dsgvo-gesetz.de/art-9-dsgvo/). Notiert der Nutzer nur über sich selbst,
  greift womöglich die Haushaltsausnahme ([Art. 2 Abs. 2 lit. c](https://dsgvo-gesetz.de/art-2-dsgvo/));
  bei beruflichem Zweck und bei Aussagen über Stakeholder eher nicht. Keine Rechtsberatung,
  Confidence 55 %. Folge für das Design: lokal vor Cloud, EU vor USA (ADR 0010).

## Verbreitung (DACH): was belegt ist

- **Office-Umfeld:** Microsoft 365 führt in deutschen Unternehmen; eine Anbieterstudie nennt 93 %
  Marktanteil, 41 % nutzen auch Google ([Empower Office-Studie 2025](https://www.empowersuite.com/hubfs/Marketing/Downloads/Office%20Study/Office%20Study%202025/Office-studie-2025-empower-de.pdf),
  Befragung von ca. 1.000 Büroangestellten, Anbieterquelle). Daraus folgt: OneDrive/SharePoint
  und OneNote sind bei Führungskräften fast immer schon da. Confidence 70 %.
- **Souveränität:** 71 % der Unternehmen nutzen US-Cloud-Anbieter, nur 8 % würden sie bevorzugen;
  91 % bevorzugen deutsche Anbieter; 85 % halten Deutschland für zu abhängig von US-Clouds
  ([Bitkom Cloud Report 2026](https://www.bitkom.org/sites/main/files/2026-06/17062026-bitkom-studienbericht-cloud-report-2026.pdf), S. 21–23, n=603).
- **Betriebssystem:** Desktop Deutschland Oktober 2026: Windows 75,5 %, macOS/OS X zusammen
  ca. 17,4 % ([StatCounter](https://gs.statcounter.com/os-market-share/desktop/germany)).
  Apple Notizen erreicht also höchstens eine Minderheit.
- **Obsidian:** keine offizielle Nutzerzahl; Schätzungen um 1–1,5 Mio. weltweit, alle aus
  Sekundärquellen ([MacStories](https://www.macstories.net/news/obsidians-popularity-explained/)).
- **Notion, Logseq, Anytype, Joplin, Outline:** keine belastbaren DACH-Nutzungszahlen gefunden.
  Notion wird in Bewertungsportalen als Marktführer bei Notiz-Werkzeugen geführt
  ([OMR Reviews](https://omr.com/de/reviews/product/notion)), das misst aber keine Verbreitung.
- **Lücke:** Keine Studie gefunden, die Notiz- oder Wissenswerkzeuge speziell bei Führungskräften
  in DACH erhebt. Alle Aussagen zur Verbreitung unter Führungskräften sind Ableitungen.

## Vergleich

Lesart: **Agent** = liest und schreibt zuverlässig in allen Ziel-Agenten; **Aufwand** = für
Nicht-Entwickler bis zum ersten Eintrag.

| Ablage | Anbindung (Quelle) | Agent | Datenschutz | Prosa + Datum | Aufwand |
|---|---|---|---|---|---|
| **Lokaler Markdown-Ordner** | Dateien im Arbeitsordner, kein MCP | sehr gut | lokal, nichts verlässt den Rechner | gut (eine Datei je Check-in) | sehr gering |
| **Obsidian** | Vault = Markdown-Ordner; dazu offizielle CLI seit 1.12.4 mit `create`, `append`, `daily:append`, `search`, braucht laufende App ([Changelog](https://obsidian.md/changelog/2026-02-27-desktop-v1.12.4/), [CLI-Hilfe](https://obsidian.md/help/cli)) | sehr gut (Dateien), CLI optional | lokal; Sync optional, Ende-zu-Ende verschlüsselt, Region Frankfurt wählbar, Betreiber DigitalOcean ([Sync-Regionen](https://obsidian.md/help/sync/region)) | sehr gut (Tagesnotizen, Verlinkung) | gering; App kostenlos auch für die Arbeit ([Obsidian](https://obsidian.md/blog/free-for-work/)), Lizenz proprietär |
| **Outline** | MCP eingebaut seit 18.02.2026: suchen, Dokumente anlegen und bearbeiten, Kommentare ([Changelog](https://www.getoutline.com/changelog/mcp)); selbst gehostet: eigene Domain + `/mcp`, nur Streamable HTTP, OAuth ([Doku](https://docs.getoutline.com/s/guide/doc/mcp-6j9jtENNKL)) | gut, wenn der Agent Remote-MCP mit OAuth kann | **Cloud-Version: USA** (AWS, Fly.io, Heroku, OpenAI als Unterauftragnehmer, [DPA](https://docs.getoutline.com/s/dpa)); selbst gehostet in der EU gut | gut | hoch (Server betreiben) oder Cloud mit US-Hosting |
| **Git / GitHub** | Dateien lokal; GitHub offizieller MCP-Server, MIT ([github-mcp-server](https://github.com/github/github-mcp-server)) | sehr gut lokal | lokal gut; GitHub-Konto = US-Anbieter | gut (Verlauf je Änderung) | hoch für Nicht-Entwickler (Commit, Push, Konflikte) |
| **Nextcloud (WebDAV / Notes)** | Synchronisierter Ordner = Markdown-Dateien; Community-MCP mit Notes-CRUD und WebDAV ([PyPI](https://pypi.org/project/nextcloud-mcp-server/)), kein offizieller Server | sehr gut über Sync-Ordner | EU, selbst oder beim deutschen Hoster | gut | mittel (Konto beim Hoster + Desktop-Client) |
| **Sync-Ordner OneDrive / iCloud / Dropbox** | Markdown-Ordner im Sync-Verzeichnis; Achtung: „Nur online“-Dateien liegen nicht lokal, nur angeheftete („Immer auf diesem Gerät behalten“) sind sicher da ([Microsoft](https://support.microsoft.com/office/save-disk-space-with-onedrive-files-on-demand-for-windows-0e6860d3-d9f3-4971-b321-7092438fb38e)) | gut, wenn Ordner angeheftet | US-Anbieter; bei Firmen-OneDrive liest ggf. die IT mit | gut | gering, meist schon installiert |
| **Joplin** | Offizieller MCP-Server auf dem Web-Clipper-Dienst, HTTP, Schreib-Tools einzeln zuschaltbar, Claude Desktop nur über `mcp-remote` ([Joplin-Hilfe](https://joplinapp.org/help/apps/ai_mcp)) | mittel (App muss laufen, Brücke nötig) | lokal, Sync wählbar (u. a. WebDAV/Nextcloud) | gut | mittel |
| **Anytype** | Offizieller MCP-Server, MIT ([anytype-mcp](https://github.com/anyproto/anytype-mcp)), über lokale API mit Schlüssel | mittel (App muss laufen, API-Versionen wechseln) | lokal, Ende-zu-Ende verschlüsselt; Client nur „source available“ | mittel (Objekte statt Dateien) | mittel |
| **Logseq** | Nur Community-MCP über die HTTP-API der App; DB-Version ändert das Schema, Unterstützung „beta“ ([mcp-logseq](https://github.com/ergut/mcp-logseq)) | schwach bis mittel (Umbruch Datei → DB) | lokal | gut (Journal) | mittel |
| **Notion** | Offizieller Remote-MCP `mcp.notion.com`, OAuth, Codex und Claude Code dokumentiert ([Notion](https://developers.notion.com/guides/mcp/get-started-with-mcp)) | gut, wenn Remote-MCP mit OAuth geht | US-Hosting; EU-Speicherort (Frankfurt/Irland) **nur im Enterprise-Tarif**, Verarbeitung auch außerhalb ([Notion](https://www.notion.com/help/data-residency)) | gut | gering (wenn schon genutzt) |
| **Confluence** | Offiziell Rovo MCP (siehe Vorrecherche) | gut | Cloud; EU/DE-Speicherort nur in bezahlten Tarifen, nicht alle Daten erfasst ([Atlassian](https://support.atlassian.com/security-and-access-policies/docs/understand-data-residency/)) | mittel (Wiki, Firmenraum) | gering in Firmen mit Confluence |
| **Google Docs** | Offizielle Workspace-MCP-Server, öffentliche Developer-Preview seit 01.05.2026, eigenes Google-Cloud-Projekt mit OAuth-Client nötig ([Google](https://developers.google.com/workspace/guides/configure-mcp-servers), [Ankündigung](https://workspaceupdates.googleblog.com/2026/05/agent-tools-and-security-updates-for-workspace-developers.html)) | schwach (Preview, Einrichtung für Laien zu schwer) | US-Anbieter | mittel (Dokumente statt Einträge) | hoch |
| **OneNote** | Kein offizieller MCP-Server ([MS Q&A](https://learn.microsoft.com/en-us/answers/questions/5903640/question-regarding-onenote-mcp)); Work IQ MCP von Microsoft greift über Graph auf M365 zu, OneNote-Abdeckung unbelegt ([MS Learn](https://learn.microsoft.com/en-us/microsoft-365-copilot/extensibility/work-iq/mcp/overview)); sonst Community oder kommerziell | schwach | Cloud, US-Anbieter, Firmen-Tenant | gut für Menschen, HTML-Seiten für Agenten | gering zum Schreiben von Hand, hoch für den Agenten |
| **Apple Notizen** | Keine API; Community-MCP über AppleScript, nur macOS, Titel müssen exakt passen ([apple-notes-mcp](https://github.com/sweetrb/apple-notes-mcp)) | schwach | lokal/iCloud | mittel | gering, aber nur Mac |

Korrektur zur Vorrecherche: Dort stand für Apple Notizen „ohne Schreibzugriff“. Inzwischen gibt es
Community-Server mit `create_note` (Quelle oben). Für Outline stand „selbst gehostet gut“; die
Cloud-Version liegt laut DPA in den USA.

## Befund

1. **Dateien schlagen Schnittstellen.** Nur ein Markdown-Ordner funktioniert in allen
   Ziel-Agenten ohne MCP, ohne OAuth und ohne laufende App. Obsidian, Nextcloud und Sync-Ordner
   sind im Kern derselbe Ordner. Eine Vorlage für „Markdown-Ordner“ deckt also mehrere Orte ab;
   nur der Speicherort und der Datenschutzhinweis unterscheiden sich. Confidence 85 %.
2. **Cloud-Wikis sind für Art.-9-Daten eines Einzelnutzers schwer zu begründen.** Notion,
   Confluence und Outline-Cloud speichern in den USA oder nur gegen Enterprise- bzw. bezahlten
   Tarif in der EU (Quellen oben). Wer ein Firmen-Wiki nutzt, legt Gesundheits- und
   Selbstbildnotizen zudem in einen Raum, den der Arbeitgeber verwaltet. Confidence 75 %.
3. **Outline als Vorlage nur selbst gehostet.** Die Vorlage aus ADR 0003 trägt für die
   Zielgruppe wenig: Selbst hosten können Nicht-Entwickler kaum, die Cloud liegt in den USA.
   Confidence 65 %.
4. **Nextcloud ist der souveräne Cloud-Weg.** Deutsche Hoster, Markdown-Dateien im
   Sync-Ordner, passt zu ADR 0010 und zum Bitkom-Befund (91 % bevorzugen deutsche Anbieter).
   Für den Agenten braucht es keinen MCP-Server. Confidence 70 %.
5. **OneNote und Apple Notizen** sind verbreitet, aber für Agenten unzuverlässig: kein
   offizieller Schreibweg, HTML bzw. AppleScript. Confidence 75 %.

## Empfehlung

**Vorlagen mitliefern (3):**

| Vorlage | Warum | Confidence |
|---|---|---|
| **Markdown-Ordner** (Voreinstellung), mit Varianten-Hinweis für Nextcloud-, OneDrive-, iCloud-Sync-Ordner | läuft überall, lokal; Sync-Varianten brauchen nur Pfad, Hinweis „Ordner anheften“ und Datenschutzhinweis | 85 % |
| **Obsidian** | gleicher Ordner, aber bessere Lese-Oberfläche für den Nutzer (Tagesnotizen, Links); CLI optional | 80 % |
| **Nextcloud** (als eigene Vorlage oder als benannte Variante der ersten) | souveräne EU-Cloud für mehrere Geräte, ADR 0010 | 65 % |

**Freie Beschreibung (Setup schreibt die Anleitung nach Angaben des Nutzers):** Outline
(selbst gehostet), Git/GitHub (für technisch Versierte), Joplin, Anytype, Notion. Bei Notion
und Outline-Cloud weist das Setup auf US-Speicherort und Art. 9 hin. Confidence 70 %.

**Abraten:** Confluence (Firmenraum, Arbeitgeber verwaltet), Google Docs (Preview, Einrichtung
zu schwer, US), OneNote und Apple Notizen (kein verlässlicher Schreibweg), Logseq bis die
DB-Version und ihre MCP-Server stabil sind. Abraten heißt: Setup nennt den Grund und schlägt den
Markdown-Ordner im selben Sync-Dienst vor, verbietet aber nichts. Confidence 70 %.

**Folge für ADR 0003:** Outline von „Vorlage“ zu „freie Beschreibung“ verschieben, Nextcloud
aufnehmen. Das entscheidet Adrian; diese Recherche ändert den ADR nicht.

## Offen

- Verbreitung von Notiz-Werkzeugen bei Führungskräften in DACH: keine Primärquelle gefunden.
- Ob Goose und OpenCode/OpenWork Remote-MCP mit OAuth ohne `mcp-remote` können: nicht geprüft.
- Haushaltsausnahme für Selbstcoaching mit Bezug zur Arbeit: juristisch nicht geklärt.
- Nextcloud-MCP (Community) nicht im Code geprüft; für die Empfehlung nicht nötig, weil der
  Sync-Ordner reicht.
