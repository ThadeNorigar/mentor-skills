# Recherche: Welche Agenten führen SKILL.md-Skills aus, und wie weit?

Stand 19.11.2026. Ticket `mentor-skills-nm6.14`. Nur Hersteller-Dokumentation; jede Aussage
mit Link. Wo eine Seite die Frage nicht beantwortet, steht „nicht belegt“ oder eine
Confidence. Ergänzt und korrigiert `2026-11-16-bestehende-skillsets.md`, die teils auf
Sekundärquellen stand.

## Zwei Dinge, die gern verwechselt werden

- **Agent** = das Programm, das Skills liest, Werkzeuge aufruft, Dateien anfasst
  (Claude Code, Codex, OpenCode, Cursor …).
- **Modell-Anbieter** = wer das Sprachmodell rechnet (Anthropic, OpenAI, Mistral, Google,
  oder ein Cloud-Betreiber wie AWS Bedrock, Azure/Microsoft Foundry, IONOS).
- Manche Agenten sind fest an einen Anbieter gebunden (Claude Code: nur Claude-Modelle),
  andere sind frei (OpenCode, Codex CLI, Mistral Vibe CLI). Für die Frage „läuft unser
  Skillset?“ zählt der Agent; für „bleiben die Daten in der EU?“ zählt der Anbieter samt Region.

## Was der Standard verspricht

- Skill = Ordner mit `SKILL.md` (`name`, `description`), optional `scripts/`, `references/`,
  `assets/` ([agentskills.io](https://agentskills.io/home)).
- **Progressive Disclosure:** Beim Start nur Name und Beschreibung, beim Treffer der volle
  Text, Skripte und Referenzen erst bei Bedarf (ebd.).
- Die Client-Liste auf [agentskills.io/clients](https://agentskills.io/clients.md) wird per
  JavaScript gerendert und war nicht auslesbar; die Matrix stützt sich deshalb auf die Doku
  jedes Herstellers.

## Matrix 1: Agent x Fähigkeit

Legende: **ja** = in der Herstellerdoku belegt; **nein** = dort ausgeschlossen;
**?** = nicht belegt (Confidence in Klammern, wenn ich eine Einschätzung habe).

| Agent | Skills automatisch (über `description`) | Skripte ausführen | Dateien lesen/schreiben (lokal) | MCP-Server | Plugins / Marketplace |
|---|---|---|---|---|---|
| **Claude Code** (Terminal, IDE, Code-Tab der Desktop-App) | ja [1] | ja, `scripts/` „executed, not loaded“ [1] | ja | ja, lokal und remote [3] | ja, `/plugin`, beliebige Git-Marketplaces [3] |
| **Claude Chat** (claude.ai Web, Desktop-Chat, Mobile) | ja, eigene Skills einzeln einschalten; Code-Ausführung muss an sein [2] | ja, in der Sandbox („requires code execution“) [2] | nein, nur Upload/Download in der Sandbox (85 %) | nur Remote-MCP über Connectors; lokale MCP „Ignored“ [3] | ja, Customize > Plugins, Hooks/Agents „Ignored“ [3] |
| **Claude Cowork** (Desktop) | ja [3] | ja, in der Cowork-VM [5] | ja, auf freigegebene Ordner beschränkt [5] | ja, lokal wenn Sitzung auf dem Rechner läuft [3] | ja [3] |
| **Codex CLI / IDE** (OpenAI) | ja, `allow_implicit_invocation` abschaltbar [6] | ja [6] | ja | ja, stdio und Streamable HTTP [8] | ja, `/plugins`, Marketplaces [9] |
| **ChatGPT** (Web/Desktop/Mobile) | ja [6] | ? (50 %) | nein (85 %) | ja, als Teil von Plugins [9] | ja, Plugin-Verzeichnis [9]; Skills laut Help Center nur Business/Enterprise/Healthcare/Edu [10] (70 %, Seite lieferte 403) |
| **GitHub Copilot** (CLI, VS Code, Visual Studio, JetBrains, Cloud Agent) | ja, „when relevant“ [11]; Mechanik über `description` nicht beschrieben (85 %) | ja, Skill = „instructions, scripts, and resources“ [11] | ja (CLI/IDE) | ja, `copilot mcp add` [13] | ja, Marketplaces `awesome-copilot` u. a. [13] |
| **Cursor** | ja [14] | ja, `scripts/` [14] | ja | ja [15] | ja, Cursor Marketplace, Team-Marketplaces [15] |
| **OpenCode** | ja, Modell ruft `skill`-Tool mit ID [16] | ja, auf Anweisung im Skill [16] | ja | ja, lokal und remote [18] | ? (eigene Plugin-API, kein Skill-Marketplace belegt) |
| **Gemini CLI** (Google) | ja, mit **Zustimmungsdialog** je Aktivierung [19] | ja, gebündelte Skripte lesbar nach Aktivierung [19] | ja | ja [21] | ja, Extensions bündeln Skills und MCP [19][21] |
| **Antigravity CLI** (Nachfolger der Gemini CLI) | ja, `/skills` [23] | ? (85 %, Coding-Agent) | ja (85 %) | ja (80 %, Import aus Claude Code/Codex laut Changelog [23]) | ja, „Antigravity plugins“ [22] |
| **Mistral Vibe CLI** („Vibe Code“) | ja, `disable-model-invocation` abschaltbar [24] | ? nicht beschrieben; hat aber ein `bash`-Tool [25] (90 %) | ja, steuerbar über `outside_workdir` [25] | ja, `mcp_servers` [25] | nein belegt; Skills aus `.vibe/skills` und `.agents/skills` [24] |
| **Mistral Vibe Work** (früher **Le Chat**) | ja, „Work picks the Skill up automatically“ [26] | ? Code Interpreter vorhanden (bezahlte Pläne) [28], Skript-Ausführung aus Skills nicht beschrieben | nein, nur angehängte Dateien (85 %) | ja, Custom MCP Connectors, Einrichtung nur durch Admin [29] (75 %) | nein (Skills per Formular, „New Skill“) [26] |

Fußnote „Le Chat“: Mistral hat Le Chat in **Vibe** umbenannt („Le Chat is now Vibe“), mit den
Oberflächen Work (Web) und Code (CLI) [27]. Wer „Le Chat“ sagt, meint heute Vibe Work.

Fußnote „Gemini CLI“: Seit 18.06.2026 bedient die Gemini CLI keine Google-AI-Pro/Ultra- und
Gratis-Nutzer mehr; sie bleibt für Code-Assist-Standard/Enterprise und bezahlte API-Schlüssel.
Skills, Hooks, Subagents und Extensions ziehen nach Antigravity CLI um, ohne volle
Gleichwertigkeit zum Start [22].

## Matrix 2: Agent x Modellwahl

| Agent | Modelle | Eigener API-Schlüssel | EU-Weg |
|---|---|---|---|
| **Claude Code** | nur Claude; Gateways für Nicht-Claude-Modelle „not supported“ [4] | ja: Anthropic Console, Bedrock, Vertex, Foundry, Claude Platform on AWS [4] | **Bedrock EU**: Präfix `eu.` bei `eu-*`-Region oder `ANTHROPIC_BEDROCK_REGION_PREFIX=eu` [7]; Vertex EU-Regionen (siehe [5]) |
| **Claude Chat/Cowork (claude.ai)** | nur Claude, Anthropic-gehostet | nein (Abo) | nein, Anthropic-Infrastruktur |
| **Claude Desktop on 3P** | nur Claude | ja: Vertex, Bedrock, Foundry, Gateway, Anthropic API [5] | ja: Bedrock und Vertex bieten Claude „in the EU, UK, and Asia/Pacific“; **Foundry nur Global oder US Data Zone** [5]. Skills, Plugins, MCP verfügbar [5]. Kein Web/Mobile. |
| **Codex CLI** | frei: OpenAI, Bedrock (`amazon-bedrock`), GCP, Ollama, LM Studio, eigene Anbieter [12] | ja, `env_key`, Beispiel `MISTRAL_API_KEY` [12] | Bedrock-Region frei wählbar [12]; Azure-Beispiel [12]; OpenAI-Datenresidenz über regionale `base_url` [12]; IONOS über OpenAI-kompatiblen Anbieter (80 %, siehe [31]) |
| **ChatGPT** | nur OpenAI-Modelle | nein | über ChatGPT-Workspace-Residenz (nicht geprüft) |
| **GitHub Copilot** | OpenAI, Anthropic, Google, Microsoft, Moonshot, xAI [30] | BYOK (Public Preview, Enterprise): Anthropic, AWS Bedrock, Google AI Studio, Microsoft Foundry, OpenAI, OpenAI-kompatibel, xAI; gilt in Chat, CLI, IDEs [12b] | Bedrock-BYOK möglich; Region nicht beschrieben (?) |
| **Cursor** | OpenAI, Anthropic, Google, xAI, eigene u. a. [32] | ja: OpenAI, Anthropic, Google, Azure OpenAI, AWS Bedrock; **nur Chat-Modelle**, Zero Data Retention gilt dann nicht, Schlüssel läuft über Cursor-Backend [33] | Bedrock/Azure über BYOK; Anfragen gehen trotzdem über Cursor-Server [33] |
| **OpenCode** | frei, inkl. lokal (Ollama, LM Studio, vLLM) [17] | ja: Anthropic, OpenAI, Google, Bedrock, Azure, Vertex, OpenRouter, OpenAI-kompatibel [17] | **Bedrock EU** (Region frei, Standard `us-east-1`) [17]; Azure; **Mistral und IONOS** über `openai-compatible` (Mistral nicht im Katalog belegt) [17][31] |
| **Gemini CLI** | nur Gemini [20] | ja: Gemini-API-Schlüssel, Vertex AI [20] | Vertex `GOOGLE_CLOUD_LOCATION` frei [20] |
| **Antigravity CLI** | Gemini und Claude (Sonnet/Opus) [23] | Google-Konto/Cloud-Projekt [23] | ? |
| **Mistral Vibe CLI** | Mistral, plus eigene OpenAI-kompatible Anbieter (Beispiel OpenRouter) [25] | ja, `api_key_env_var` [25] | Mistral: Daten „by default … hosted in the European Union“ [34]; IONOS über OpenAI-kompatibel (80 %) |
| **Mistral Vibe Work** | Mistral (Oberfläche zeigt Mistral Large 4) [27] | nein | Mistral EU-Hosting als Standard, einzelne Funktionen können Daten außerhalb der EU verarbeiten [34] |

IONOS: Der AI Model Hub bietet eine OpenAI-kompatible API (`https://openai.inference.de-txl.ionos.com/v1`,
Rechenzentrum Berlin) [31]. Jeder Agent mit „OpenAI-kompatiblem Anbieter“ kann ihn ansprechen;
ob Tool-Calling mit dem jeweiligen Modell für Agentenarbeit reicht, ist nicht geprüft (60 %).

## Was unser Skillset je Agent verliert

Grundlage: ADR 0002 (keine Laufzeit voraussetzen), 0003 (Ablage im lokalen Markdown-Ordner als
Voreinstellung), 0005 (Bibliothek als lokaler MCP-Server, Auszüge als Rückfall), 0006 (Office
über eingebundene Fremd-Skills).

- **Claude Code, Codex CLI, OpenCode, Cursor, Copilot (CLI/IDE):** praktisch nichts.
  Abstriche nur bei Agenten-Eigenheiten: `disable-model-invocation` kennen Claude Code [1],
  Cursor [14], OpenCode [16], Vibe CLI [24]; Codex nutzt stattdessen
  `allow_implicit_invocation: false` in `agents/openai.yaml` [6]. Copilot dokumentiert kein
  Gegenstück (?). Folge: Nutzer-Abläufe können in Codex/Copilot ungefragt anspringen,
  wenn wir nur das Claude-Feld setzen.
- **Gemini CLI:** jede Skill-Aktivierung braucht eine Zustimmung [19]. Der Coach, der mehrere
  Grundbausteine zieht, fragt dann mehrfach nach. Für Privatnutzer ohne API-Schlüssel ist die
  Gemini CLI seit Juni 2026 ohnehin weg [22].
- **Antigravity CLI:** Skills und Plugins ja; Details (Abschalten der Automatik, Skripte) nicht
  belegt. Erst im Prototyp prüfen.
- **Mistral Vibe CLI:** kein Plugin-Marketplace belegt, Verteilung nur über Ordner
  (`.agents/skills`) bzw. `npx skills add`. `allowed-tools` wird ignoriert [24].
- **Claude Chat (claude.ai/Desktop-Chat/Mobile):** kein lokaler Ablage-Ordner (ADR 0003),
  keine lokale Bibliothek per MCP (ADR 0005, nur Remote-MCP) [3]; Hooks und Subagents
  ignoriert [3]. Rückfall: Auszüge als Markdown, Ablage in einem Remote-Dienst (Notion,
  Google Drive …) per Connector.
- **Claude Cowork / Claude Desktop on 3P:** fast alles; Ordnerzugriff nur auf freigegebene
  Ordner [5]. Für EU-Pflicht (Bedrock/Vertex EU) der stärkste Claude-Weg mit Oberfläche [5].
- **ChatGPT:** Skills nur in Business/Enterprise/Healthcare/Edu (70 %) [10]; kein lokaler
  Ordner; Skript-Ausführung nicht belegt. Für Einzelnutzer mit Plus/Pro wahrscheinlich nicht
  nutzbar, dann bleibt nur Codex.
- **Mistral Vibe Work (Le Chat):** Skills nur per Formular, kein Repo-Import belegt [26];
  Ablage und Bibliothek nur über Admin-eingerichtete Remote-MCP-Connectors [29]; Skripte
  nicht belegt. Rückfall wie bei Claude Chat.

## Empfehlung

- **Zielagenten erster Klasse:** Claude Code, Codex CLI, OpenCode, Copilot, Cursor. Alle
  laden Skills über die Beschreibung, führen Skripte aus, schreiben lokale Dateien und binden
  MCP ein.
- **EU-Antwort für die Zielgruppe:** OpenCode oder Mistral Vibe CLI mit Mistral oder IONOS,
  oder Claude Code / Claude Desktop on 3P mit Bedrock `eu.`. Der Skill „KI-Zugang-Anleitung“
  (ADR 0006) sollte genau diese drei Wege nennen.
- **Chat-Oberflächen** (Claude Chat, ChatGPT, Vibe Work) als „leichter Modus“: Coaching-Gespräch
  ja, lokale Ablage und Bibliothek nein. Setup muss das erkennen und eine Remote-Ablage anbieten.
- **Skill-Kopf doppelt absichern:** `disable-model-invocation: true` für Claude/Cursor/OpenCode/Vibe
  und `agents/openai.yaml` mit `allow_implicit_invocation: false` für Codex.
- **Portabilitätstest (ADR 0002)** in Claude Code und OpenCode mit Mistral-Modell; das deckt
  beide Achsen ab (anderer Agent, anderer Anbieter).

## Quellen

1. Claude Code Skills: https://code.claude.com/docs/en/skills
2. Skills in claude.ai: https://support.claude.com/en/articles/12512180-using-skills-in-claude
3. Plugin-Komponenten je Oberfläche (Chat/Cowork/Claude Code): https://claude.com/docs/plugins/platform-support
4. Claude Code Deployment-Optionen: https://code.claude.com/docs/en/third-party-integrations ; Gateways, „doesn't support routing Claude Code to non-Claude models“: https://code.claude.com/docs/en/llm-gateway
5. Claude Desktop on 3P: https://claude.com/docs/third-party/claude-desktop/overview ; Funktionsumfang: https://claude.com/docs/third-party/claude-desktop/feature-matrix ; Erweiterungen: https://claude.com/docs/third-party/claude-desktop/extensions
6. Codex/ChatGPT Skills: https://learn.chatgpt.com/docs/build-skills (Weiterleitung von https://developers.openai.com/codex/skills)
7. Claude Code auf Bedrock, Präfix `eu.`: https://code.claude.com/docs/en/amazon-bedrock
8. Codex MCP: https://developers.openai.com/codex/mcp
9. Codex/ChatGPT Plugins: https://learn.chatgpt.com/docs/plugins
10. Skills in ChatGPT (Pläne): https://help.openai.com/en/articles/20001066-skills-in-chatgpt (403 beim Abruf, Inhalt aus Suchergebnis; Confidence 70 %)
11. Copilot Agent Skills: https://docs.github.com/en/copilot/concepts/agents/about-agent-skills
12. Codex Modell-Anbieter: https://learn.chatgpt.com/docs/config-file/config-advanced
12b. Copilot BYOK: https://docs.github.com/en/copilot/how-tos/administer-copilot/manage-for-enterprise/use-your-own-api-keys
13. Copilot CLI Plugins und MCP: https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/plugins-finding-installing ; https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers
14. Cursor Skills: https://cursor.com/docs/context/skills
15. Cursor Plugins/MCP: https://cursor.com/docs/plugins
16. OpenCode Skills: https://opencode.ai/docs/skills/
17. OpenCode Anbieter: https://opencode.ai/docs/providers/
18. OpenCode MCP: https://opencode.ai/docs/mcp-servers/
19. Gemini CLI Skills: https://geminicli.com/docs/cli/skills/
20. Gemini CLI Anmeldung/Modelle: https://geminicli.com/docs/get-started/authentication/
21. Gemini CLI MCP: https://geminicli.com/docs/tools/mcp-server/
22. Übergang Gemini CLI zu Antigravity CLI: https://developers.googleblog.com/en/an-important-update-transitioning-gemini-cli-to-antigravity-cli/
23. Antigravity Modelle und CLI: https://antigravity.google/docs/models/ ; https://antigravity.google/docs/cli/reference ; https://antigravity.google/docs/changelog/ (nur über Suchergebnis gesichtet, Confidence 75 %)
24. Mistral Vibe CLI Skills: https://docs.mistral.ai/vibe/code/cli/skills
25. Mistral Vibe CLI Konfiguration: https://docs.mistral.ai/vibe/code/cli/configuration
26. Vibe Work Skills: https://docs.mistral.ai/getting-started/quickstarts/vibe-work/create-first-skill
27. Vibe (früher Le Chat): https://mistral.ai/products/vibe/
28. Chat vs. Work vs. Code: https://docs.mistral.ai/vibe/choose-chat-work-code
29. Custom MCP Connectors: https://docs.mistral.ai/le-chat/knowledge-integrations/connectors/mcp-connectors (nur über Suchergebnis gesichtet, Confidence 75 %)
30. Copilot Modelle: https://docs.github.com/en/copilot/reference/ai-models/supported-models
31. IONOS AI Model Hub: https://docs.ionos.com/cloud/ai/ai-model-hub/ai-model-hub
32. Cursor Modelle: https://cursor.com/docs/models
33. Cursor eigene Schlüssel: https://cursor.com/docs/settings/api-keys
34. Mistral Datenspeicherort: https://help.mistral.ai/en/articles/347629-where-do-you-store-my-data-or-my-organization-s-data (nur über Suchergebnis gesichtet, Confidence 75 %)
