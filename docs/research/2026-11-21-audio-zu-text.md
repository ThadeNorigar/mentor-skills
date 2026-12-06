# Recherche: Audio zu Text – lokal oder beim Anbieter?

Stand 21.11.2026. Ticket `mentor-skills-nm6.26`. Baut auf `docs/research/2026-11-18-ki-zugang-eu.md` (nm6.10),
`docs/research/2026-11-19-dsgvo-pakete.md` (nm6.15) und `docs/research/2026-11-19-souveraenes-paket.md` (nm6.23) auf und folgt ADR 0010
(möglichst unabhängig von US-Unternehmen) und ADR 0011 (Skills springen selbst an). Alle Quellen
am 21.11.2026 abgerufen; GitHub-Daten (Lizenz, Version, Sterne, letzter Push) über die GitHub-API.
**Keine Rechtsberatung.** Gesamt-Confidence 70 %.

## Kurzantwort

- **Erste Wahl ist kein Audio, sondern das fertige Transkript.** Teams und Google Meet liefern
  Transkripte mit Sprechernamen (.docx/.vtt bzw. Google-Dokument). Der Protokoll-Skill nimmt diese
  Dateien direkt; keine weitere Spracherkennung, kein weiterer Datenweg.
- **Für eigene Aufnahmen ist lokal der Standard, in jedem Paket.** Eine Desktop-App (Vibe auf
  Windows, macOS und Linux; MacWhisper auf dem Mac) macht offline Text, auf Wunsch mit
  Sprecher-Trennung. Auf Deutsch liegen offene Modelle bei etwa 4 bis 5,5 % Wortfehlern, die
  besten Cloud-Dienste bei 2,3 bis 3,8 %. Für Protokolle reicht das (Confidence 70 %).
- **Cloud nur als Zusatz, und dann beim Paket-Anbieter.** Sprecher-Trennung plus EU bietet nur
  Mistral Voxtral (mit Training-Widerspruch) und die US-Konzerne AWS und Azure. Scaleway und
  IONOS sind sauber EU, können aber keine Sprecher trennen.
- **Diktieren: Mac lokal, Windows nicht.** macOS diktiert Deutsch auf dem Gerät (Confidence 80 %).
  Win+H und Word-Diktieren laufen über Microsoft-Cloud (Azure). Wer unter Windows lokal diktieren
  will, nimmt eine App wie Handy (MIT, offline).
- **Der Skill transkribiert nicht selbst.** Er nimmt Text entgegen und verweist für Audio auf die
  App des Pakets. Ein eigenes Python-Skript mit Whisper wäre für Nicht-Entwickler die größere
  Hürde (Installation, Modelle, HuggingFace-Token für Sprecher-Trennung).

## (a) Lokale Spracherkennung

### Engines

| Engine | Lizenz, Version | Hardware | Sprecher-Trennung | Quelle |
|---|---|---|---|---|
| whisper.cpp | MIT, v1.9.5 (06.10.2026) | CPU, Apple Silicon (Metal, Core ML), CUDA, Vulkan; Speicher: small 852 MB, medium 2,1 GB, large 3,9 GB | nur experimentell und nur englisch (`small.en-tdrz`), für Deutsch praktisch keine (85 %) | [README](https://raw.githubusercontent.com/ggml-org/whisper.cpp/master/README.md) |
| faster-whisper | MIT, v1.2.1 (31.10.2025) | 13 min Audio: RTX 3070 Ti, large-v2, 63 s (etwa 12-fach Echtzeit, 4,5 GB VRAM); CPU i7-12700K, small int8, 1:42 min (etwa 7,6-fach, 1,5 GB RAM) | nein | [README](https://raw.githubusercontent.com/SYSTRAN/faster-whisper/master/README.md) |
| WhisperX | BSD-2-Clause, v3.8.6 (25.05.2026) | unter 8 GB GPU, CPU mit int8 möglich; Deutsch hat Modell für Wort-Zeitstempel | ja, über pyannote; **HuggingFace-Token und Zustimmung zu Nutzungsbedingungen nötig** | [README](https://raw.githubusercontent.com/m-bain/whisperX/main/README.md) |
| pyannote community-1 | Software MIT (4.1.1), Modell CC-BY-4.0, „gated“ | nach einmaligem Download offline | ist das Trennwerkzeug selbst; besseres „Precision-2“ nur in der pyannoteAI-Cloud | [Modellkarte](https://huggingface.co/pyannote/speaker-diarization-community-1) |

Neuere offene Modelle:

- **Whisper large-v3-turbo**: MIT, 809 Mio. Parameter, Decoder von 32 auf 4 Schichten gekürzt,
  „way faster, minor quality degradation“ ([Modellkarte](https://huggingface.co/openai/whisper-large-v3-turbo)).
- **NVIDIA Parakeet TDT 0.6B v3**: CC-BY-4.0, 25 europäische Sprachen inkl. Deutsch, ab 2 GB RAM,
  offiziell nur NVIDIA unter Linux ([Modellkarte](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3));
  auf dem Mac über die Portierung parakeet-mlx nutzbar.
- **NVIDIA Canary-1B-v2**: CC-BY-4.0, Deutsch, ab 6 GB RAM, offiziell NVIDIA/Linux ([Modellkarte](https://huggingface.co/nvidia/canary-1b-v2)).
- **Mistral Voxtral Mini (4,7 Mrd.) und Small (24,3 Mrd.)**: Apache-2.0 ([Paper](https://arxiv.org/html/2507.13264v1)).
  Voxtral Mini 4B Realtime: lokal ab 16 GB Grafikspeicher, Mac über MLX ([Modellkarte](https://huggingface.co/mistralai/Voxtral-Mini-4B-Realtime-2602)).
  Die Transkriptionsmodelle **mit** Sprecher-Trennung gibt es nur über die Mistral-API
  ([Mistral](https://mistral.ai/news/voxtral-transcribe-2), Confidence 85 %).
- **Cohere Transcribe 03-2026**: Apache-2.0, gated, 14 Sprachen inkl. Deutsch
  ([Modellkarte](https://huggingface.co/CohereLabs/cohere-transcribe-03-2026); Lizenz nur über Suchergebnis, 75 %).
  Cohere ist ein kanadisches Unternehmen; für lokale Nutzung ohne Datenweg ohne Belang.

### Qualität auf Deutsch (Wortfehlerrate in %, niedriger ist besser)

Voxtral-Paper, Tabellen 4 bis 6 ([arXiv 2507.13264](https://arxiv.org/html/2507.13264v1)):

| Modell | FLEURS | Common Voice | MLS |
|---|---|---|---|
| Whisper large-v3 (lokal) | 5,46 | 6,25 | 5,72 |
| Voxtral Mini (lokal) | 4,40 | 6,07 | 7,09 |
| Voxtral Small (lokal, groß) | 3,38 | 3,74 | 5,57 |
| Voxtral Mini Transcribe (API) | 3,54 | 4,85 | 5,64 |
| GPT-4o mini Transcribe (API) | 3,76 | 6,72 | 5,44 |

Open ASR Leaderboard, Paper-Tabelle 4, Spalte DE (CoVoST-2 und FLEURS;
[arXiv 2510.06961](https://arxiv.org/html/2510.06961v4); Mittelwert-Annahme 75 %):
ElevenLabs Scribe v2 (Cloud) 2,27; AssemblyAI Universal 3 Pro (Cloud) 2,34; Voxtral Small 3,01;
Cohere Transcribe 3,84; Canary-1B-v2 4,10; Parakeet v3 4,20; Whisper large-v3 4,26.

Einordnung: Lokal liegt etwa 1,5 bis 2 Prozentpunkte hinter den besten Cloud-Diensten. Alle Werte
stammen aus sauberen Testsätzen; echte Besprechungen mit Raumhall und Durcheinanderreden sind
schlechter, wie viel, ist nicht gemessen. **Praxistest mit einer eigenen deutschen
Meeting-Aufnahme nötig.** Die Werte für large-v3-turbo auf Deutsch fehlen in beiden Tabellen.

### Hardware für den Nutzer

- Ein aktueller Laptop reicht für Sprachnotizen mit Modellen bis „medium“ oder turbo; die großen
  Modelle brauchen etwa 4 GB Speicher (whisper.cpp-README). Mac mit Apple Silicon ist am
  einfachsten (Metal, Core ML).
- Eine Stunde Meeting auf einem Laptop ohne Grafikkarte dauert eher eine halbe bis ganze Stunde
  als Minuten. Hochgerechnet aus dem CPU-Benchmark von faster-whisper (small, 7,6-fach); für large
  deutlich langsamer. Eigene Messung fehlt (Confidence 55 %).

### Desktop-Apps für Nicht-Entwickler

| App | Systeme | Preis, Lizenz | Lokal | Sprecher-Trennung | Hersteller | Quelle |
|---|---|---|---|---|---|---|
| **Vibe** | Win, macOS, Linux | kostenlos, MIT, v3.3.8 (21.11.2026) | ja, „no data ever leaves your device“; optionale Zusammenfassung über Claude-API ist Cloud | ja | nicht geprüft | [GitHub](https://github.com/thewh1teagle/vibe) |
| **MacWhisper** | macOS, iOS | gratis, Pro einmalig 64 EUR | ja; Cloud-Anbieter optional zuschaltbar | ja („Automatic Speaker Recognition“) | Good Snooze, **Niederlande** | [macwhisper.com](https://macwhisper.com) |
| Buzz | Win, Linux, macOS (Apple Silicon) | MIT, v1.4.5 | ja | ja („Speaker identification“) | nicht geprüft | [GitHub](https://github.com/chidiwilliams/buzz) |
| Spokenly | Win, macOS, Linux, iOS, Android | lokal 0 USD, Local+ 39 USD einmalig | „Local Only Mode“ sperrt Netz | ja (Desktop) | nicht angegeben | [spokenly.app](https://spokenly.app) |
| Aiko | macOS, iOS | 24 USD einmalig | ja, App Store „No data collected“ | nein | Sindre Sorhus | [sindresorhus.com/aiko](https://sindresorhus.com/aiko) |
| **Handy** | Win, macOS, Linux | kostenlos, MIT, v0.10.1 | ja (Whisper oder Parakeet) | nein; **nur Diktat**, keine Dateien | nicht geprüft | [GitHub](https://github.com/cjpais/Handy) |
| Superwhisper | Mac, Win, iOS, Android | Free, Pro-Preis nicht gelesen | offline gut nur auf Apple Silicon | nicht erwähnt | nicht angegeben | [superwhisper.com](https://superwhisper.com) |

Telemetrie der Apps ist für keine belegt; Datenschutzerklärungen nicht gelesen. Vor einer
Empfehlung in `/setup` nachholen (Prüfmaßstab aus `docs/research/2026-11-19-souveraenes-paket.md`).

## (b) Dienste der Modell-Anbieter

| Anbieter | Dienst, Modell | EU-Verarbeitung (Betreiber) | Training, Aufbewahrung | Preis je Stunde | Sprecher | Grenzen | Privatperson | Quelle |
|---|---|---|---|---|---|---|---|---|
| **Mistral** (FR) | `voxtral-mini-transcribe-3`, `voxtral-small-transcribe-3` | `api.eu.mistral.ai` „EU und EFTA“ (+10 %); ob Voxtral dort verfügbar ist: offen (50 %); Betreiber laut nm6.23 u. a. Microsoft, Google, CoreWeave | AVV § 2.3: Training erlaubt, solange kein Widerspruch; Zero Data Retention existiert, Weg nicht beschrieben | V3 0,0035 USD/min = 0,21 USD | **ja**, bis 10 Sprecher | keine Dateigrenze genannt, Kontext 65.536 Tokens; V2 bis 3 h | AVV „For Commercial Customers“; offen | [Transkription](https://docs.mistral.ai/studio/audio/speech-to-text/transcribe-files), [Sprecher](https://docs.mistral.ai/studio/audio/speech-to-text/diarize-speakers), [Modell, Preis](https://docs.mistral.ai/models/voxtral-mini-transcribe-3-0.md), [Region](https://docs.mistral.ai/studio/regional-inference), [AVV](https://legal.mistral.ai/terms/data-processing-addendum) |
| **Scaleway** (FR) | `openai/whisper-large-v3` über `/v1/audio/transcriptions`; Voxtral nur als Chat-Modell, läuft aus | Paris, Betreiber OPCORE | kein Training; Speicherung nur bei Störungen bis 2 Wochen | 0,003 EUR/min = 0,18 EUR, je Sekunde, erste 60 min frei (Preis aus Suchausschnitt, 70 %) | nein (85 %) | nicht angegeben | laut nm6.23 ja | [Audio-Doku](https://raw.githubusercontent.com/scaleway/docs-content/main/pages/generative-apis/how-to/query-audio-models.mdx), [FAQ](https://raw.githubusercontent.com/scaleway/docs-content/main/pages/generative-apis/faq.mdx), [Datenschutz](https://raw.githubusercontent.com/scaleway/docs-content/main/pages/generative-apis/reference-content/data-privacy.mdx), [Modelle](https://www.scaleway.com/en/docs/generative-apis/reference-content/supported-models) |
| **IONOS** (DE) | Whisper Large v3 | Deutschland | kein Training | 0,0025 EUR/min = 0,15 EUR zzgl. USt. | **nein** (`diarized_json` gibt Fehler 400), keine Untertitel | **15 MiB je Datei** | **nein**, nur Gewerbe | [Modell](https://docs.ionos.com/cloud/ai/ai-model-hub/models/speech-to-text-models/whisper-large-v3), [Produkt](https://cloud.ionos.de/managed/ai-model-hub) |
| Azure AI Speech (US) | Fast und Batch Transcription | Germany West Central, West Europe; Verarbeitung in der Region | Fast speichert nichts; Batch im Kundenspeicher mit Löschfrist | West Europe: Batch 0,18 USD, Fast 0,36 USD (Aktion 0,10) | ja, 2 bis 35, nur Mono | Fast unter 5 h und 500 MB | Privatkonto möglich (ohne Quelle) | [Regionen](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/regions), [Fast](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/fast-transcription-create), [Datenschutz](https://learn.microsoft.com/en-us/azure/ai-foundry/responsible-ai/speech-service/speech-to-text/data-privacy-security), [Preis-API](https://prices.azure.com/api/retail/prices) |
| AWS Transcribe (US) | Batch `de-DE` | Frankfurt `eu-central-1` | **Inhalte dürfen zur Verbesserung genutzt und außerhalb der Region gespeichert werden**, Widerspruch nur per AI-Opt-out-Richtlinie in AWS Organizations; Aufträge 90 Tage | 0,36 USD | ja, im Preis | 2 GB, 8 h | Privatkonto möglich (ohne Quelle) | [Endpunkte](https://docs.aws.amazon.com/general/latest/gr/transcribe.html), [Preis](https://aws.amazon.com/transcribe/pricing/), [Opt-out](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_ai-opt-out.html) |
| OpenAI (US) | `gpt-4o-transcribe`, `gpt-4o-mini-transcribe`, `whisper-1`, `gpt-4o-transcribe-diarize` | EU-Residenz (`eu.api.openai.com`) nur per „Contact sales“, über Cloudflare; **Diarize-Modell nicht in der EU-Liste** | kein Training als Standard, Missbrauchsprotokolle 30 Tage | 0,18 bis 0,36 USD | nur Diarize-Modell, abgekündigt zum 26.02.2027 | 25 MB | ja, aber EU nur Vertrieb | [Preise](https://developers.openai.com/api/docs/pricing), [Speech-to-Text](https://developers.openai.com/api/docs/guides/speech-to-text), [Residenz](https://developers.openai.com/api/docs/guides/data-residency.md), [Daten](https://developers.openai.com/api/docs/guides/your-data) |

Kurz geprüft: **OVHcloud** (FR) whisper-large-v3 für 0,147 EUR je Stunde, bis 2 GB und 3 h, Region
und Sprecher nicht angegeben ([Katalog](https://www.ovhcloud.com/de/public-cloud/ai-endpoints/catalog/whisper-large-v3/)).
**STACKIT** hat kein Spracherkennungsmodell ([Katalog](https://docs.stackit.cloud/stackit/en/models-licenses-319914532.html)).
**AssemblyAI** (US) hat einen EU-Endpunkt, 0,15 USD/h plus 0,02 USD/h für Sprecher
([Preise](https://www.assemblyai.com/pricing.md)).

Ergebnis: **Kein Anbieter erfüllt EU-Firma, EU-Betreiber, Sprecher-Trennung und
Privatpersonen zugleich.** Die Kosten sind in jedem Fall klein (0,15 bis 0,40 je Stunde Audio).

## (c) Transkripte aus Teams, Zoom, Meet

| Werkzeug | Voraussetzung | Deutsch | Format, Sprecher | Ablage, Zugriff | Quelle |
|---|---|---|---|---|---|
| **Teams** | Admin-Richtlinie (für neue Richtlinien an); Lizenz in keiner Primärquelle gefunden, vermutlich in M365 Business/Enterprise enthalten (70 %). Copilot im Meeting aus heißt auch Transkription aus | ja (DE, CH) | .docx oder .vtt, mit Namen und Zeitstempeln | OneDrive des Organisators bzw. SharePoint des Kanals; Download standardmäßig nur Organisator und Co-Organisatoren. Weg: Meeting-Chat, „Recap“, „Transcript“, „Download“ | [Learn](https://learn.microsoft.com/en-us/microsoftteams/meeting-transcription-captions), [Support](https://support.microsoft.com/en-us/office/view-live-transcription-in-microsoft-teams-meetings-dc1a8f23-2e20-4684-885e-2152e06a4a8b), [Ablage](https://learn.microsoft.com/en-us/microsoftteams/meeting-recording) |
| **Zoom** | Pro oder höher, Cloud-Aufzeichnung und Audio-Transkript eingeschaltet; **lokale Aufzeichnung hat kein Transkript** | **widersprüchlich**: KB0064927 ja, KB0065911 „only supports English“ (50 %) | .vtt | Webportal, „Recordings & Transcripts“ (Menüweg 75 %) | [KB0064927](https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0064927), [KB0065911](https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0065911) |
| **Google Meet** | Business Standard oder höher, Workspace Individual; standardmäßig an | ja | Dokument in Drive (Google-Dokument 90 %) | Drive des Organisators, Ordner „Google Meet“; Mail-Link an Host; am Kalendertermin | [Hilfe](https://support.google.com/meet/answer/12849897?hl=en) |

Graph-API für Teams (`callTranscript`, `text/vtt` mit Sprechern) braucht Admin-Rechte und
Zugriffsrichtlinie ([Learn](https://learn.microsoft.com/en-us/graph/api/calltranscript-get)) und ist
für die Zielgruppe kein Weg. Der Nutzer lädt die Datei selbst herunter und legt sie in die Ablage.

KI-Zusammenfassungen der Werkzeuge (Teams Intelligent Recap mit Premium, Zoom AI Companion,
Gemini „Take notes for me“) erledigen einen Teil des Protokolls schon. Zoom schreibt dazu „Data may
be processed within U.S. based data centers“ ([KB0057960](https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0057960)).
Für den Skill gilt: Ein vorhandenes Transkript ist der bessere Rohstoff als eine Fremd-Zusammenfassung,
weil Entscheidungen und Aufgaben sonst aus zweiter Hand kommen (eigene Einschätzung).

Datenschutz: Das Transkript liegt dann schon beim Meeting-Anbieter (meist Microsoft oder Google).
Der Skill fügt keinen neuen Empfänger hinzu, schickt den Text aber an den Modell-Anbieter des
Pakets. Personendaten Dritter sind hier die Regel: Anonymisierung (Presidio, `docs/research/2026-11-18-anonymisierung-deutsch.md`) vor dem Senden anbieten.

## (d) Vorhandene Skills und MCP-Server

| Name | Engine | Lizenz | Sterne, letzter Push | Einordnung |
|---|---|---|---|---|
| [cathrynlavery/voice-memo-organizer](https://github.com/cathrynlavery/voice-memo-organizer) | lokal: Parakeet MLX oder whisper.cpp | keine angegeben | 61, 22.05.2026 | Claude-Code-Skill für Apple-Sprachmemos mit Einsteiger-Anleitung; nur Mac; ohne Lizenz nicht übernehmbar |
| [silverstein/minutes](https://github.com/silverstein/minutes) | lokal | MIT | 1.612, 21.11.2026 | MCP-Server (34 Werkzeuge) plus 23 Skills, Mac und Linux; am weitesten, aber kein Windows |
| [jftuga/transcript-critic](https://github.com/jftuga/transcript-critic) | lokal: whisper.cpp | MIT | 55, 30.04.2026 | Skill |
| [AugustusW/audio-tldr-skill](https://github.com/AugustusW/audio-tldr-skill) | lokal | MIT | 45, 13.10.2026 | Skill |
| [nhatvu148/video-transcriber-mcp-rs](https://github.com/nhatvu148/video-transcriber-mcp-rs) | lokal: whisper.cpp | Apache-2.0 | 20, 01.11.2026 | MCP-Server |
| [elevenlabs/elevenlabs-mcp](https://github.com/elevenlabs/elevenlabs-mcp) | Cloud (US) | MIT | 1.557, 20.08.2026 | offizieller Anbieter-Server, verletzt ADR 0010 |

`anthropics/skills` hat keinen Transkriptions-Skill (GitHub-API). Die MCP-Registry
([registry.modelcontextprotocol.io](https://registry.modelcontextprotocol.io)) listet unter „transcri“
fast nur Cloud-Dienste und YouTube-Werkzeuge. skills.sh und awesome-mcp-servers nicht durchsucht.

Einordnung nach ADR 0006 (einbinden statt nachbauen): `minutes` lohnt einen Blick für Nutzer mit
Mac oder Linux, setzt aber lokalen MCP voraus, den Mistral Vibe Desktop nicht kann (nm6.23). Für
Version 1 genügt der Verweis auf eine Desktop-App; der Skill selbst arbeitet nur mit Text.

## (e) Diktieren je Betriebssystem

| Weg | Lokal oder Cloud | Deutsch | Kürzel | Quelle |
|---|---|---|---|---|
| **Windows 11 Sprachtippen** | **Cloud** (Azure Speech), braucht Internet; Schalter „Online-Spracherkennung“ unter Datenschutz und Sicherheit > Spracherkennung | ja | Win+H | [Support](https://support.microsoft.com/en-us/windows/use-voice-typing-to-talk-instead-of-type-on-your-pc-fec94565-c4bd-329d-e59a-af033fa5689f), [Datenschutz](https://support.microsoft.com/en-us/windows/speech-voice-activation-inking-typing-and-privacy-149e0e60-7c93-dedd-a0d8-5731b71a4fef) |
| Windows Fluid Dictation | lokal, nur Copilot+-PCs | **nur Englisch** | – | wie oben |
| Windows Sprachzugriff | lokal, „without an internet connection“ | 70 % | – | [Support](https://support.microsoft.com/en-us/topic/get-started-with-voice-access-bd2aa2dc-46c2-486c-93ae-3d75f7d053a4) |
| **macOS / iOS Diktat** | auf dem Gerät, sofern die Tastatur-Einstellung es anzeigt, sonst an Apple; Audio wird nur mit Zustimmung gespeichert | ja, on-device für DE/AT/CH (80 %) | Mikrofontaste; eigenes Kürzel unter Tastatur > Diktat („zweimal Fn“ 75 %) | [Apple Datenschutz](https://www.apple.com/legal/privacy/data/en/ask-siri-dictation/), [Verfügbarkeit](https://www.apple.com/macos/feature-availability/), [Hilfe](https://support.apple.com/guide/mac-help/use-dictation-mh40584/mac) |
| Word / Outlook Diktieren (M365) | **Cloud**, Microsoft speichert laut eigener Aussage weder Audio noch Text | ja | Alt+` (Mac Option+F1) | [Support](https://support.microsoft.com/en-us/office/dictate-your-documents-in-word-3876e05f-3fcc-418f-b8ab-db7ce0d11d3c) |
| Linux | nichts eingebaut; nerd-dictation, Speech Note (nicht geprüft, 85 %) | – | – | [nerd-dictation](https://github.com/ideasman42/nerd-dictation) |
| Android Gboard | Deutsch ja; offline nur in Community-Quellen (75 %) | ja | – | [Gboard](https://support.google.com/gboard/answer/11197787?hl=en) |
| **Handy** (App, alle Systeme) | lokal, Whisper oder Parakeet | ja (über Modelle) | eigenes Kürzel | [GitHub](https://github.com/cjpais/Handy) |

Folge für den Lern-Teil „Diktieren statt Tippen“: Win+H ist der leichteste Einstieg, schickt aber
Sprache an Microsoft. Für Diktate mit Personaldaten oder Vertraulichem unter Windows Handy
empfehlen; auf dem Mac genügt das eingebaute Diktat, nachdem in den Tastatur-Einstellungen
„auf dem Gerät“ geprüft ist.

## Empfehlung je Paket

Für **alle** Pakete gleich:

1. Meeting in Teams oder Meet: Transkript herunterladen und dem Skill geben.
2. Eigene Aufnahme oder Sprachnotiz: lokal mit **Vibe** (alle Systeme, Sprecher-Trennung) oder
   **MacWhisper** (Mac, EU-Hersteller). Text in die Ablage, Skill macht das Protokoll.
3. Diktat: Mac eingebautes Diktat (lokal), Windows **Handy** für Vertrauliches, Win+H nur für
   Unkritisches.

Zusätzlich je Paket, wenn der Rechner zu langsam ist oder lokale Apps nicht erlaubt sind:

| Paket (nm6.15, nm6.23) | Cloud-Weg für Audio | Warum |
|---|---|---|
| **Souverän: Goose Desktop + Scaleway** (Empfehlung nach ADR 0010) | Scaleway Whisper large-v3 (Paris, OPCORE, kein Training) | gleicher Anbieter, kein neuer Vertrag, kein US-Betreiber; **ohne Sprecher-Trennung**. Für Meetings mit mehreren Sprechern lokal bleiben |
| Claude Desktop + AWS Bedrock Frankfurt | AWS Transcribe Frankfurt | Sprecher-Trennung, 0,36 USD/h; **vorher AI-Opt-out-Richtlinie in AWS Organizations setzen**, sonst darf AWS Inhalte zur Verbesserung außerhalb der Region nutzen. Mit IT-Hilfe, wie das ganze Paket |
| Claude Team | keiner | Anthropic bietet keine Transkription an; ein zweiter Anbieter hieße zweiter Vertrag. Lokal bleiben |
| Mistral Vibe Team | Mistral Voxtral, `diarize=true`, EU-Endpunkt | Sprecher-Trennung, 0,21 USD/h; **Training im Admin-Panel abschalten**; Verfügbarkeit von Voxtral auf `api.eu.mistral.ai` vorher prüfen |
| OpenCode + IONOS | IONOS Whisper (nur Gewerbe) | Deutschland, kein Training; 15 MiB je Datei, keine Sprecher. Lange Meetings lokal |
| OpenCode + Mistral | wie Vibe Team | dito |

Nicht empfohlen: OpenAI (EU-Residenz nur über Vertrieb, Sprecher-Modell nicht in der EU und
abgekündigt), Azure Speech nur für Nutzer, die ohnehin ein Azure-Paket haben (gibt es in nm6.15
nicht), Zoom-Cloud-Transkript für Deutsch erst nach Test.

## Folgen für den Protokoll-Skill

- Eingang: Text, .vtt, .docx; Audio nur mit Hinweis auf die App des Pakets.
- `.vtt` von Teams enthält Sprecher-Tags (`<v Name>`): der Skill nutzt sie für „wer hat was gesagt“.
- Vor dem Senden an das Modell auf Personendaten Dritter hinweisen, Anonymisierung anbieten.
- `/setup` fragt das Betriebssystem ab und nennt die passende App; Telemetrie der Apps vorher prüfen.

## Offen

- Praxistest: eine erfundene deutsche Meeting-Aufnahme (2 bis 4 Sprecher, 30 min) durch Vibe
  (turbo und large-v3), MacWhisper und Voxtral; Fehlerquote und Sprecherzuordnung vergleichen.
- Telemetrie und Firmensitz von Vibe, Buzz, Handy, Spokenly; Datenschutzerklärung MacWhisper.
- Mistral: Voxtral am EU-Endpunkt, maximale Dateilänge, Weg zu Zero Data Retention, Privatpersonen.
- Scaleway: offizieller Audiopreis (Seite sperrt Abrufe), Dateigrenze.
- AWS: steht Transcribe ausdrücklich auf der Opt-out-Liste (90 %, nicht einzeln geprüft).
- Teams: nötige Lizenz und ob Transkripte unter die EU-Speicherzusage fallen (75 %).
- Zoom: Deutsch im Cloud-Transkript (Widerspruch der Hilfeseiten).
- Windows-Sprachzugriff auf Deutsch; Whisper-Paper-Anhang (Deutsch-Werte) nicht ausgelesen.
