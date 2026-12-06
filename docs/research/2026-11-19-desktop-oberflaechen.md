# Recherche: Gibt es eine offene Desktop-Oberfläche wie T3 Code für Führungskräfte?

Stand 19.11.2026. Ticket `mentor-skills-nm6.19`. Baut auf `2026-11-19-agenten-matrix.md`
(`docs/research/2026-11-19-agenten-matrix.md`) und `2026-11-19-dsgvo-pakete.md` (`docs/research/2026-11-19-dsgvo-pakete.md`)
auf. Primärquellen: Repos (GitHub-API, Lizenzdateien, Quellcode), Hersteller-Doku,
Nutzungsbedingungen. Alle Repo-Daten (Lizenz, letzter Release, letzter Push) am 19.11.2026
über die GitHub-API abgefragt. **Keine Rechtsberatung.** Gesamt-Confidence 70 %.

## Kurzantwort

- **Ja, es gibt fertige Programme.** Drei kommen nah heran: **OpenWork**, **Cherry Studio**,
  **Goose**. Dazu **AionUi**, das wie T3 die offiziellen CLIs startet.
- **Keins erfüllt alle Kriterien ohne Abstrich.** Die häufigste Lücke: Bedrock-EU oder IONOS
  braucht irgendwo eine Konfigurationsdatei oder Umgebungsvariable.
- **Ein eigener T3-Fork lohnt nicht.** Was fehlt, sind kleine Dinge (ein Anbieter-Eintrag, ein
  Region-Feld, eine einfachere Ansicht). Das ist ein Beitrag zu einem bestehenden Projekt,
  kein eigenes Produkt mit Dauerpflege.
- **Claude-Abo in Drittprogrammen:** nur über die unveränderte Claude-Code-CLI mit eigener
  Anmeldung des Nutzers (der T3-Weg). Direkter Abo-Login per OAuth in fremden Programmen ist
  verboten. ChatGPT Plus/Pro dagegen darf in offenen Programmen genutzt werden.
- **Empfehlung:** OpenWork und Cherry Studio im Prototyp mit den echten Skills testen. Wer
  sein Claude-Abo nutzen will, testet zusätzlich AionUi.

## Kriterien

1. Lädt `SKILL.md`-Skills (agentskills.io), aus welchem Ordner
2. Führt Skripte aus (`uv run`) und schreibt in einen lokalen Ordner
3. MCP
4. EU-Modelle: Mistral-API, IONOS AI Model Hub (OpenAI-kompatibel), Bedrock `eu-central-1`
5. Bedienung für Nicht-Entwickler
6. Lizenz, Pflege, Telemetrie
7. Abo nutzbar (legal) statt API-Schlüssel

## Vergleichstabelle

Legende: **ja** = in Primärquelle belegt, **nein** = dort ausgeschlossen oder nicht vorhanden,
**?** = nicht belegt. Prozent = Confidence meiner Einschätzung.

| Kandidat | 1 Skills | 2 Skripte + lokaler Ordner | 3 MCP | 4 EU-Modelle | 5 Nicht-Entwickler | 6 Lizenz, Pflege, Telemetrie | 7 Abo nutzbar (legal) |
|---|---|---|---|---|---|---|---|
| **T3 Code** (Maßstab) | über die gestartete CLI (Claude Code, Codex) | ja, über die CLI | über die CLI | nur was die CLI kann (Claude Code: Bedrock EU) | nein: Entwickler-Oberfläche mit Threads, Diffs, Git | MIT [T1]; v0.1.10 vom 17.11.2026 | Claude und ChatGPT, weil die offiziellen CLIs laufen (80 %) |
| **OpenWork** (different-ai, auf OpenCode) | ja: `~/.config/opencode/skills`, `~/.claude/skills`, `~/.agents/skills`, im Projekt `.opencode/skills`, `.claude/skills` [W1] | ja, OpenCode-Werkzeuge; nur in freigegebenen Ordnern [W2] | ja [W3] | Mistral im Katalog per Oberfläche [W4]; IONOS nur über `opencode.jsonc` [W4]; Bedrock über OpenCode, Region per Umgebungsvariable [O1] | gut: Ordner wählen, Modell wählen, „Summarize this folder" [W2]; Installer für macOS, Windows, Linux [W2]; Migration aus Cowork per Terminal [W3] | MIT außerhalb `ee/` (Team-Teil: EE-Lizenz) [W5]; v0.18.68 vom 18.11.2026, sehr aktiv; Fehlerberichte aus der Desktop-App im Code [W6], Abschaltung ? | ChatGPT Plus/Pro ja [W7]; Claude-Abo nein (70 %, siehe Abschnitt Abo); Mistral über Plan-Schlüssel (70 %) |
| **Cherry Studio** (CherryHQ) | ja: Import aus Ordner oder ZIP mit `SKILL.md`, GitHub-Link, Systemsuche [C1] | ja: Agent liest Dateien, führt Befehle aus, eigener Arbeitsordner mit Datei-Panel [C2][C3] | ja [C4] | Mistral [C5], Bedrock [C6], OpenAI-kompatibel [C4], alles in der Oberfläche (85 %) | gut: Rechte-Modi in normaler Sprache („Ask Before Acting") [C3]; aber viele Funktionen, Doku teils nur Chinesisch | AGPL-3.0 [T1]; v2.2.2 vom 13.11.2026, sehr aktiv; anonyme Nutzungsdaten **standardmäßig an**, abschaltbar [C7] | Agent-Laufzeit „Claude Agent" mit API-Anbietern [C8]; Abo-Login nicht dokumentiert (?) |
| **Goose** (Block, jetzt AAIF) | ja: `~/.agents/skills`, `.agents/skills`, auch `.claude/skills` [G1] | ja über Developer-Erweiterung (Shell, Dateien) (85 %) [G1] | ja, Kern des Programms [G2] | Mistral ja [G3]; OpenAI-kompatibel per Oberfläche [G3]; **Bedrock nur über vorher gesetzte Umgebungsvariablen** [G3] | mittel: Startbildschirm mit Anbieterwahl [G4]; Windows-Installer ohne Admin, macOS als ZIP oder Homebrew [G4]; Oberfläche eher Entwickler-nah (70 %) | Apache-2.0 [T1]; v1.60.1 vom 18.11.2026; Telemetrie **opt-in** [G5] | ChatGPT ja [G4]; Claude über ACP-Adapter auf Claude Code [G6], rechtlich grau (50 %) |
| **AionUi** (iOfficeAI) | ja, eigene Skill-Verwaltung, Import (75 %, Format nicht geprüft) [A1] | ja, eingebauter Agent und alle CLIs [A1] | ja [A1] | Bedrock ja, OpenAI-kompatibel über „Custom" [A1]; Mistral nur über Mistral Vibe CLI oder Custom (70 %) | gut: „paste any API key", fertige Assistenten für Word, Excel, PPT [A1]; viele Agenten-Optionen können überfordern | Apache-2.0 [T1]; v2.2.2 vom 09.09.2026, Push 05.11.2026; Telemetrie ? | startet Claude Code, Codex, Vibe CLI wie T3 → Abo der jeweiligen CLI (75 %) |
| **Eigent** (CAMEL-AI) | ja: `~/.eigent/skills` [E1] | ja, Terminal- und Dokument-Werkzeuge [E2]; Rückfrage-Werkzeug `ask_human` [E3] | ja [E2] | Mistral, Bedrock mit Region-Feld, OpenAI-kompatibel, alles in der Oberfläche [E4] | Installer Windows/macOS [E5]; **ohne Cloud-Konto nur mit Docker und PostgreSQL** [E6] | Apache-2.0 [T1]; v1.0.8 vom 17.11.2026; Langfuse-Telemetrie nur mit eigenen Schlüsseln [E7] | Codex-Abo als eigener Anbieter [E4]; Claude nur API |
| **AnythingLLM** | **nein**: eigenes Format (`plugin.json`, `handler.js`) [Y1] | teils: „Save Files", „File System Agent" [Y2]; Skripte ? | ja [Y3] | Mistral, Bedrock, OpenAI-kompatibel [Y3] | gut, Dokumenten-Chat im Mittelpunkt | MIT [T1]; v1.20.0 vom 17.11.2026; Telemetrie standardmäßig an, abschaltbar [Y3] | nur API-Schlüssel (85 %) |
| **Jan** | Skills im Terminal-Werkzeug „Jan Agent", in der Desktop-App eigener Agenten-Arbeitsbereich (60 %) [J1] | ? | ja [J2] | Mistral ja [J2]; Fokus lokale Modelle | gut, Installer [J2] | Apache-2.0 [T1]; v0.8.8 vom 28.10.2026 | nur API-Schlüssel (85 %) |
| **LobeHub** (früher LobeChat) | ja, Marktplatz für `SKILL.md` [L1] | ? | ja [L1] | ? | Desktop-Apps vorhanden [L1]; Selbstbetrieb braucht PostgreSQL, Redis [L1] | **LobeHub Community License**: abgeleitete Werke verteilen nur mit kommerzieller Lizenz [L2]; v2.3.4 vom 18.11.2026 | ? |
| **Open WebUI** | ja, agentskills.io-Format [OW1] | ja über Pyodide oder „Open Terminal" [OW1] | ja | OpenAI-kompatibel (IONOS, Mistral) | Server-Software; Desktop-App jung (v0.1.4, AGPL) [T1] | eigene Lizenz mit Branding-Pflicht ab 50 Nutzern [OW2]; v0.13.4 vom 17.11.2026 | nur API-Schlüssel (85 %) |
| **LibreChat** | ja, Upload als `.md`/ZIP; kein lokaler Ordner [LC1] | nur in der Code-Sandbox [LC1] | ja [LC2] | Mistral, Bedrock, OpenAI-kompatibel [LC2] | Server-Software mit Mehrbenutzer-Anmeldung, kein Desktop | MIT [T1]; Tag v0.8.9, letzter Commit 17.11.2026 | nur API-Schlüssel (85 %) |

Weitere Funde ohne Tiefenprüfung: Open Cowork (OpenCoworkAI, MIT, letzter Release 23.05.2026),
Open Claude Cowork (Composio, MIT, Push 23.05.2026), Kuse Cowork (MIT, 764 Sterne). Alle
kleiner oder seit Monaten ohne Release; für eine Empfehlung zu riskant (Quelle: GitHub-API).

## Abo statt API-Schlüssel (Kriterium 7)

**Anthropic (Claude Pro, Max, Team)**

- OAuth-Anmeldung ist „intended exclusively for purchasers of Claude … subscription plans and is
  designed to support ordinary use of Claude Code and other native Anthropic applications" [R1].
- „Anthropic does not permit third-party developers to offer Claude.ai login into their own
  applications, or to route requests through Free, Pro, Max, or Ultra plan credentials on behalf
  of their users." Entwickler dürfen keine Claude.ai-Zugangsdaten sammeln, speichern oder
  weiterreichen [R1].
- Für das Agent SDK ausdrücklich: „Unless previously approved, Anthropic does not allow third
  party developers to offer claude.ai login or rate limits for their products, including agents
  built on the Claude Agent SDK" [R2].
- **Ausnahme, die T3 nutzt:** Die Regel hindert nicht daran, dass „an end user [signs] in to the
  unmodified Claude Code binary with their own Claude subscription", auch wenn eine Plattform
  Claude Code betreibt [R1].
- **Bedingungen für ein verteiltes Produkt**, das Claude Code mitliefert oder startet: Commercial
  Terms annehmen, Binary unverändert, keine Anmeldeart entfernen, keine Abrechnung im Namen der
  Nutzer; jeder Nutzer meldet sich selbst an [R1]. Nicht „Claude Code" im eigenen Produktnamen [R1].
- Durchsetzung: OpenCode hat im März 2026 die Claude-Pro/Max-Anmeldung entfernt, nach einer
  rechtlichen Aufforderung von Anthropic (Commit „anthropic legal requests"). Nur Sekundärquellen
  gesichtet, Confidence 75 % [R3].
- **Folge:** T3-Weg (offizielle CLI unverändert starten, Nutzer meldet sich im Anthropic-Ablauf
  an) ist erlaubt, auch für ein verteiltes Produkt unter den Bedingungen oben (Confidence 75 %).
  Goose und Cherry Studio nutzen dagegen Adapter bzw. das Agent SDK; dort ist Abo-Login ohne
  Freigabe nicht erlaubt (Confidence 60 %, weil das SDK intern das Claude-Code-Binary startet
  und die Grenze im Text nicht scharf ist).

**OpenAI (ChatGPT Plus, Pro, Business)**

- „Sign in with ChatGPT" mit Plan-Nutzung ist offiziell: „At launch, ChatGPT plan usage is
  available to open-source projects, personal projects that run locally", Nutzer „Eligible
  ChatGPT Plus and Pro"; bezahlte oder gehostete Apps brauchen die Warteliste [R4][R5].
- Business und Enterprise sind dort nicht genannt (?). Die Codex CLI bietet selbst „Sign in
  with ChatGPT for subscription access" [R6]; als OpenAIs eigener Client ist sie der sichere Weg.
- **Folge:** OpenWork, Goose, Eigent (Codex-Abo) und jedes Programm, das die Codex CLI startet,
  dürfen ein Plus/Pro-Abo nutzen (Confidence 80 %).

**Mistral (Le Chat / Vibe Pro, Team)**

- „Each Mistral plan includes monthly usage that is shared across Studio, the API, and Vibe Code"
  [R7]. Ein Schlüssel aus dem Plan läuft also gegen das Abo-Kontingent.
- Eine Einschränkung auf Mistrals eigene Programme habe ich nicht gefunden. Confidence 70 %, dass
  der Plan-Schlüssel in jedem Programm mit Mistral-Anbieter erlaubt ist.

## Rechtliches zu T3 und Claude Desktop

- **T3 Code:** MIT-Lizenz (GitHub-API, `pingdotgg/t3code`, 19.11.2026). Ein Fork ist rechtlich frei.
- **Claude Desktop** ist nicht quelloffen. Die Consumer Terms (gültig ab 08.10.2025) verbieten
  „To decompile, reverse engineer, disassemble, or otherwise reduce our Services to human-readable
  form", außer soweit geltendes Recht diese Einschränkung untersagt [R8]. Ebenso verboten:
  Zugriff „through automated or non-human means", außer über einen API-Schlüssel [R8].
  Ein Nachbau auf Basis von Claude Desktop scheidet damit aus.

## Was jedem fehlt

- **OpenWork:** IONOS nur per Konfigurationsdatei. Bedrock-Region nur per Umgebungsvariable (über
  OpenCode). Kein Claude-Abo. Telemetrie-Schalter nicht dokumentiert. Firma mit Bezahl-Teil
  (`ee/`), der freie Teil ist MIT.
- **Cherry Studio:** Telemetrie standardmäßig an. AGPL (Fork müsste offen bleiben). Viel Funktion
  auf einmal, Doku teils nur Chinesisch. Skript-Ausführung mit `uv` ungetestet.
- **Goose:** Bedrock nur mit vorher gesetzten Umgebungsvariablen. Oberfläche entwickler-nah.
  Claude-Abo nur über einen rechtlich grauen Adapter.
- **AionUi:** Telemetrie und Skill-Format nicht geprüft. Letzter Release über zwei Monate alt.
  Sehr viele Agenten-Optionen, für Führungskräfte zu breit.
- **Eigent:** Ohne Eigent-Cloud-Konto nur mit Docker und PostgreSQL; damit für die Zielgruppe raus.
- **AnythingLLM, Jan, LibreChat, Open WebUI, LobeHub:** kein vollwertiger Skill-Agent mit lokalem
  Ordner für Nicht-Entwickler, oder Server-Software, oder Lizenzhürden.

## Empfehlung

1. **Kein eigener T3-Fork.** T3 ist eine Entwickler-Oberfläche; ein Fork müsste die Oberfläche
   umbauen und dauerhaft gegen ein sehr aktives Original nachziehen. Die Kandidaten oben bringen
   Chat-Oberfläche, Installer, Skills und MCP schon mit.
2. **Prototyp-Test mit den echten Skills** (Ablage schreiben, Presidio per `uv run`, Bibliothek
   per lokalem MCP) in:
   - **OpenWork + Mistral-API**: EU-Weg ohne US-Konzern beim Modell, nah an Paket 4 der
     DSGVO-Recherche, MIT-Lizenz, beste Cowork-Nähe.
   - **Cherry Studio + Bedrock `eu-central-1`**: Rechte-Modi in normaler Sprache, alle drei
     EU-Anbieter in der Oberfläche.
   - **AionUi + Claude Code mit Abo**, nur falls das Claude-Abo ein Muss ist.
3. **Beitrag statt Fork**, wenn der Test eine Lücke bestätigt:
   - IONOS AI Model Hub als Katalog-Anbieter für OpenCode/OpenWork (Katalog statt `opencode.jsonc`).
   - Region-Feld für Bedrock in der Oberfläche (OpenWork/OpenCode, Goose).
   - Kosten: einige Pull-Requests. Fork: dauerhafte Pflege eines eigenen Electron-Programms.
4. **Für die Einstiegsberatung (ADR 0009):** OpenWork ist ein Kandidat für Paket 4
   („OpenCode Desktop + Mistral/IONOS") und kann es bei bestandenem Test ersetzen.

Confidence der Empfehlung: 70 %. Unsicher bleibt, wie gut die Programme mit unseren Skripten und
der lokalen Bibliothek umgehen; das klärt nur der Prototyp.

## Quellen

Repo-Metadaten (Lizenz, Release, Push) für alle Kandidaten: GitHub-API, abgefragt 19.11.2026. [T1]

- [W1] OpenWork Quellcode Skill-Ordner: https://github.com/different-ai/openwork/blob/main/apps/server/src/skills.ts
- [W2] OpenWork Doku Start: https://openworklabs.com/docs
- [W3] OpenWork Migration aus Cowork: https://openworklabs.com/docs/start-here/migrate-from-claude-cowork
- [W4] OpenWork eigene Modelle: https://openworklabs.com/docs/start-here/connect-your-stack/add-a-custom-llm
- [W5] OpenWork Lizenz und Preise: https://github.com/different-ai/openwork/blob/main/LICENSE ; https://openworklabs.com/docs/start-here/pricing-and-licensing
- [W6] OpenWork Telemetrie-Code: https://github.com/different-ai/openwork/blob/main/apps/server/src/telemetry.ts
- [W7] OpenWork Sign in with ChatGPT: https://openworklabs.com/docs/start-here/connect-your-stack/sign-in-with-chatgpt
- [O1] OpenCode Anbieter (Bedrock-Region, ChatGPT): https://opencode.ai/docs/providers/
- [C1] Cherry Studio Skills: https://github.com/CherryHQ/cherry-studio/blob/main/docs/website/content/i18n/english/advanced-basic/extensions/skills.md
- [C2] Cherry Studio Arbeitsordner: https://github.com/CherryHQ/cherry-studio/blob/main/docs/website/content/i18n/english/advanced-basic/agent-workspace/workspaces-tasks-files.md
- [C3] Cherry Studio Rechte-Modi: https://github.com/CherryHQ/cherry-studio/blob/main/docs/website/content/i18n/english/advanced-basic/agent-workspace/permissions-memory-background.md
- [C4] Cherry Studio Doku (MCP, Anbieter): https://cherryai.com.cn/docs
- [C5] Cherry Studio Mistral: https://github.com/CherryHQ/cherry-studio/blob/main/docs/website/content/i18n/english/pre-basic/providers/mistral.md
- [C6] Cherry Studio Bedrock: https://github.com/CherryHQ/cherry-studio/blob/main/packages/provider-registry/src/providers/aws-bedrock.ts
- [C7] Cherry Studio Datenschutz (20.08.2026): https://github.com/CherryHQ/cherry-studio/blob/main/docs/website/content/i18n/english/about/privacypolicy.md
- [C8] Cherry Studio Agent anlegen, Laufzeiten: https://github.com/CherryHQ/cherry-studio/blob/main/docs/website/content/i18n/english/advanced-basic/agent-workspace/create-agent.md
- [G1] Goose Skills: https://goose-docs.ai/docs/guides/context-engineering/using-skills
- [G2] Goose README: https://github.com/aaif-goose/goose
- [G3] Goose Anbieter: https://goose-docs.ai/docs/getting-started/providers
- [G4] Goose Installation: https://goose-docs.ai/docs/getting-started/installation
- [G5] Goose Nutzungsdaten: https://goose-docs.ai/docs/guides/usage-data
- [G6] Goose ACP-Anbieter: https://goose-docs.ai/docs/guides/acp-providers
- [A1] AionUi README: https://github.com/iOfficeAI/AionUi
- [E1] Eigent Skill-Ordner: https://github.com/eigent-ai/eigent/blob/main/backend/app/service/skill_service.py
- [E2] Eigent README: https://github.com/eigent-ai/eigent
- [E3] Eigent Rückfrage-Werkzeug: https://github.com/eigent-ai/eigent/blob/main/backend/app/agent/toolkit/human_toolkit.py
- [E4] Eigent Anbieterliste: https://github.com/eigent-ai/eigent/blob/main/src/lib/llm.ts
- [E5] Eigent Download: https://www.eigent.ai/download
- [E6] Eigent lokaler Betrieb: https://github.com/eigent-ai/eigent/blob/main/server/README_EN.md
- [E7] Eigent Telemetrie: https://github.com/eigent-ai/eigent/blob/main/backend/app/utils/telemetry/README.md
- [Y1] AnythingLLM eigene Skills: https://docs.anythingllm.com/agent/custom/developer-guide
- [Y2] AnythingLLM Agenten: https://docs.anythingllm.com/agent/overview
- [Y3] AnythingLLM README (MCP, Anbieter, Telemetrie): https://github.com/Mintplex-Labs/anything-llm
- [J1] Jan Skills: https://www.jan.ai/docs/agent/skills (nur über Suchergebnis gesichtet, 60 %)
- [J2] Jan README: https://github.com/janhq/jan
- [L1] LobeHub README: https://github.com/lobehub/lobehub
- [L2] LobeHub Lizenz: https://github.com/lobehub/lobehub/blob/main/LICENSE
- [OW1] Open WebUI Skills: https://docs.openwebui.com/features/workspace/skills (nur über Suchergebnis gesichtet, 70 %)
- [OW2] Open WebUI Lizenz: https://github.com/open-webui/open-webui/blob/main/LICENSE
- [LC1] LibreChat Skills: https://www.librechat.ai/docs/features/skills
- [LC2] LibreChat README: https://github.com/LibreChat-AI/LibreChat
- [R1] Claude Code Legal and compliance: https://code.claude.com/docs/en/legal-and-compliance
- [R2] Agent SDK Überblick: https://code.claude.com/docs/en/agent-sdk/overview
- [R3] OpenCode und Anthropic, Sekundärquellen: https://thenewstack.io/?p=22822734 ; https://www.x-cmd.com/ja/blog/260320
- [R4] OpenAI Sign in with ChatGPT: https://developers.openai.com/siwc
- [R5] OpenAI Cookbook, Sign in with ChatGPT in Open-Source-Apps: https://developers.openai.com/cookbook/articles/sign-in-with-chatgpt
- [R6] Codex Anmeldung: https://learn.chatgpt.com/docs/auth
- [R7] Mistral Abos: https://docs.mistral.ai/admin/billing-usage/subscriptions
- [R8] Anthropic Consumer Terms (gültig ab 08.10.2025), Abschnitt 3: https://www.anthropic.com/legal/consumer-terms
