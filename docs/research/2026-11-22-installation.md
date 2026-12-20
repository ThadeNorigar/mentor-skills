# Recherche: Installationswege der Skills je Paket

Stand 22.11.2026, Ticket mentor-skills-nm6.21. Gesamt-Confidence 65 %.
Alle Webquellen am 22.11.2026 abgerufen. Quellcode am 20. bis 22.11.2026 aus den Repos gelesen:
vercel-labs/skills v1.9.0, mistral-vibe `e76235b`, anomalyco/opencode `ee5fe34` (v2.3.2) und
Release v1.19.6, different-ai/openwork `bd492bc`, aaif-goose/goose `36b2911` (v1.60.2), openai/codex
Hauptzweig. **Keiner der Wege ist selbst ausprobiert**; die Prozentwerte stammen aus Doku und Code.
Baut auf ADR 0002, 0009, 0010, 0011 und `research/werkzeuge-setup` auf.

## Frage

Wie kommen die Skills aus einem öffentlichen GitHub-Repo zum Nutzer (Führungskraft, kein
Entwickler), ohne dass er von Hand in versteckte Ordner kopiert? Ein Weg je Paket, möglichst
einer für alle. Zusatzbedingungen: `permission.skill.<name>: deny` für OpenCode/OpenWork,
`agents/openai.yaml` für Codex, Ablage in `.agents/skills` und `.claude/skills`.

## Kurzantwort

- **Ein Repo, zwei Türen.** Tür 1 ist die Datei `.claude-plugin/marketplace.json`. Sie wird ohne
  Terminal gelesen von Claude Desktop (auch mit Bedrock), Claude Team, Claude Code, Codex und
  OpenWork Cloud. Tür 2 ist `npx skills add <repo>` (vercel-labs/skills) für OpenCode, Goose und
  Vibe CLI. Tür 2 braucht Terminal und Node 22.
- **Claude Desktop und Claude Team: Klickweg vorhanden.** „Customize > Plugins > Add > Add
  marketplace“ mit `owner/repo`, Updates per Schalter „Sync automatically“. Im Team-Plan stellt ein
  Owner per „Sync from GitHub“ für alle bereit, auf Wunsch „Installed by default“. Confidence 80 %.
- **Codex: ein Befehl.** `codex plugin marketplace add owner/repo` liest dieselbe
  `marketplace.json` und aktualisiert sich beim Start. Confidence 85 %.
- **Goose, OpenCode, OpenWork lokal und Vibe CLI: kein Klickweg.** Goose hat „Add Skill“ als
  „Coming soon“ versteckt, OpenWork hat den GitHub-Import am 07.10.2026 abgebaut, OpenCode zeigt
  nur einen Doku-Link. Bleibt ein Terminal-Befehl, also einmalige IT-Hilfe (Frage 3 der
  Einstiegsberatung). Confidence 80 %.
- **Mistral Vibe im Browser (Vibe Work): nur Abtippen.** Skill von Hand anlegen, Workspace-Admin
  kann für alle einschalten. Kein Import aus GitHub belegt. Confidence 75 %.
- **Kein fertiger Installer schreibt `opencode.json`.** Für OpenCode v1 (in OpenWork gebündelt:
  v1.18.33) bleibt ein kleines Skript oder ein Anleitungsschritt. OpenCode v2 beachtet
  `disable-model-invocation` selbst und braucht den Eintrag nicht. Confidence 80 %.
- **Zwei Konflikte mit ADR 0002:** (1) Der Skill-Upload in claude.ai lehnt jedes Feld außer `name`,
  `description`, `license`, `compatibility`, `metadata`, `allowed-tools` mit hartem Fehler ab, also
  auch `disable-model-invocation`. Ob der Plugin-Weg dieselbe Prüfung hat, ist nicht belegt.
  (2) In OpenCode v1 heißt `deny` laut Doku „hidden from agent, access rejected“. Ob der Nutzer
  `/coach` dann noch aufrufen kann, ist nicht belegt.

## Bestehende Installer (OSS-first)

| Werkzeug | Agenten | Ziel | Braucht | Updates | `opencode.json`? | Quelle |
|---|---|---|---|---|---|---|
| **Claude-Plugin-Marketplace** (`.claude-plugin/marketplace.json`) | Claude Desktop, claude.ai, Cowork, Claude Code, Codex, OpenWork Cloud; Vibe liest das Plugin-Format | Konto (claude.ai) bzw. Cache `~/.claude/plugins/`, `~/.codex/plugins/cache/` | nichts (claude.ai); CLI und git (Claude Code) | ja | nein | [C2], [C5], [X1] |
| **vercel-labs/skills** (`npx skills add`) | 79 Agenten, darunter Claude Code, Codex, OpenCode, Goose, Mistral Vibe; OpenWork nicht | siehe unten | Node >= 22.20 | `skills check`, `skills update`, Lockfile | nein, kein Post-Install | [V1], [V2] |
| `gh skill` (GitHub CLI 2.103.3, „preview“) | etwa 50, darunter Goose, Vibe, OpenCode, Codex, Claude Code | `.agents/skills`, `--scope user` | gh, Anmeldung | `gh skill update` | nein; schreibt Herkunft ins Frontmatter | `gh skill --help` |
| numman-ali/openskills | Claude Code und alles mit AGENTS.md | `.claude/skills`, `.agent/skills` (Einzahl) | Node >= 20.6 | ? | nein, schreibt AGENTS.md | [V3]; letzter Push 18.01.2026 |
| gotalab/skillport | per MCP oder CLI | eigener Ordner | Python, uv | ? | nein | [V4] |
| Smithery, skillsmp | nicht geprüft | | | | | |

**vercel-labs/skills im Detail** (MIT, 40.423 Sterne, v1.9.0 vom 16.11.2026):

| Agent | Projekt | Benutzer (`-g`) |
|---|---|---|
| Claude Code | `.claude/skills` | `~/.claude/skills` |
| Codex | `.agents/skills` | `~/.agents/skills` |
| OpenCode | `.agents/skills` | `~/.config/opencode/skills` |
| Goose | `.goose/skills` | `~/.config/goose/skills` |
| Mistral Vibe | `.vibe/skills` | `~/.vibe/skills` |

Quelle: `src/agents.ts` [V1]. Eine Kopie liegt kanonisch in `.agents/skills/<name>`, die übrigen
Agentenordner zeigen per Symlink darauf; `--copy` erzeugt echte Kopien (`src/installer.ts`).
Mitkopiert wird alles außer `metadata.json`, `.git`, `__pycache__`, also auch `agents/openai.yaml`
(`src/skill-hash.ts`). Das Werkzeug liest `.claude-plugin/marketplace.json` samt `skills`-Pfaden
(`docs/creating-skills.md`), findet also `skills/basis/` ohne Zusatzdatei. Auswahl mit `--skill`,
`-a <agent>`, `-y`. Telemetrie anonym, aus mit `DO_NOT_TRACK=1`. Damit erfüllt es die Bedingung
„`.agents/skills` und `.claude/skills`“ (mit `-a claude-code -a codex`). Ob die Symlinks unter
Windows ohne Admin-Rechte gelingen, ist nicht geprüft.

mattpocock/skills warnt: Plugin und `npx skills` zusammen ergeben jeden Skill doppelt (README).
Pro Agent also nur eine Tür.

**Gemeinsamer Ordner `skills/basis` im Marketplace:** Pfade mit `..` sind verboten. Zwei erlaubte
Wege: beide Plugins mit `source: "./"` und eigenem `skills`-Array im Eintrag, oder Symlinks im
Plugin-Ordner, die beim Kopieren in den Cache aufgelöst werden [C6]. Claude Desktop mit Bedrock holt
keine Plugins, deren `source` in einem fremden Repo oder Submodul liegt [C4].

## 1. Claude Desktop mit Bedrock Frankfurt

- **Grundlage:** „Claude Desktop on third-party platforms“ ist offiziell, mit Bedrock, Vertex,
  Foundry oder eigenem Gateway. Chat, Cowork und Code sind enthalten; Skills, Plugins, Hooks und
  Plugin-Marketplaces auch. Es fehlen Web- und Mobilzugang, Teilen und Sprachmodus [C3]. 95 %.
- **Einrichtung des Backends** ist IT-Arbeit: Entwicklermodus, „Configure Third-Party Inference“
  oder eine JSON-Datei importieren bzw. per Geräteverwaltung (MDM) verteilen [C3]. Passt zu Frage 3
  der Einstiegsberatung.
- **Weg für den Nutzer (Empfehlung):** Customize > Plugins > Add > Add marketplace >
  `owner/mentor-skills` > beide Plugins installieren. Kein Terminal. Ohne Admin-Sperre stehen
  `userPluginMarketplacesEnabled` und `userPluginUploadsEnabled` auf `true` [C4]. Confidence 75 %.
- **Weg für die IT (besser):** `allowedPluginMarketplaces` mit
  `{"source":"github","repo":"owner/repo"}` und `auto_install`. Dann muss `ref` eine volle
  Commit-SHA sein, das Gerät braucht git (Git for Windows, Xcode Command Line Tools) [C4]. Updates
  dann nur durch neue SHA in der Verteilung.
- **Ablage:** lokal, nur für dieses Gerät. Ein im Code-Tab hinzugefügter Marketplace gilt nur dort,
  einer aus Chat/Cowork nur dort [C4].
- **Grenzen bei aktivem Skill-Scanning:** höchstens 100 KB je Textdatei, 400 KB Text gesamt, keine
  Office-Dateien im Skill [C4].
- **Ausweg ZIP-Upload:** Customize > Skills > + > Upload a skill, ein Skill je ZIP, Ordner als
  oberste Ebene [C1]. Für rund 20 Skills untauglich, Updates nur durch erneutes Hochladen (60 %).
- **Claude Code mit `CLAUDE_CODE_USE_BEDROCK=1`:** Die Bedrock-Seite nennt als Einschränkungen nur
  `/logout` und WebSearch [C7]. Plugins laufen lokal, sollten also gehen (80 %, Schluss, kein Beleg).
  Synced Plugins aus claude.ai fallen ohne claude.ai-Anmeldung vermutlich weg (70 %).

## 2. Claude Team (claude.ai Team-Plan)

- **Admin:** Organization settings > Plugins & skills > Add > **Sync from GitHub** (Marketplace-Repo)
  oder Add marketplace. Je Plugin „Default access“: Not available, Available to install, **Installed
  by default**, Required. Nur Owner und Primary Owner, nicht die Rolle „Admin“ [C2]. 90 %.
- **Nutzer:** nichts. Bei „Installed by default“ steht das Plugin unter Customize > Plugins in
  claude.ai, Desktop und Cowork und kommt als Synced Plugin auch in Claude Code an [C2], [C5].
- **Updates:** Re-sync oder „Sync automatically“ per Webhook auf den Standardzweig [C2].
- **Voraussetzung:** „Code execution and file creation“ muss für die Organisation an sein [C1].
- **Ohne Owner-Freigabe:** jeder Nutzer wie in Abschnitt 1 per Add marketplace, sofern die Policy
  „User-created skills“ nicht aus ist [C2].
- **Leichter Modus:** In Chat laden Skills und Commands, Agents und Hooks werden ignoriert;
  ein Ordner `bin/` auf oberster Ebene verhindert die Installation ganz [C5].

## 3. Mistral Vibe

- **Vibe Work im Browser (früher Le Chat):** Context > Skills > New Skill, Titel, Beschreibung,
  SKILL.md und Zusatzdateien von Hand eintragen. Geltung „Personal“ oder „Workspace“;
  Workspace-Admins können Skills für alle erzwingen [M1]. Kein Terminal, aber jeder Skill wird
  abgetippt, Updates von Hand. Import aus GitHub nicht belegt. Aufruf widersprüchlich dokumentiert:
  `/{skill-name}` [M1] gegen `@` [M2]. Confidence 75 %.
- **Vibe CLI:** liest `~/.vibe/skills`, `~/.agents/skills`, im Projekt `.vibe/skills`,
  `.agents/skills` (nach Vertrauens-Bestätigung). `.claude/skills` nicht, dafür gibt es den
  eingebauten Skill `/vibe:import` [M3]. Versteht `disable-model-invocation` und
  `user-invocable` [M3]. Kein eigener Installationsbefehl; Plugins in `~/.vibe/plugins` dürfen das
  Format `.claude-plugin/plugin.json` haben [M3]. Weg: `npx skills add owner/repo -g -a codex`
  (landet in `~/.agents/skills`, das Vibe liest; 70 %, nicht getestet). Confidence 70 %.
- **Teamweit, experimentell:** `experimental_enable_registry_skills` holt Workspace-Skills von
  api.mistral.ai [M3]. Wäre die Brücke Browser zu CLI, aber experimentell.
- **Vibe Desktop** (macOS, Windows teils „Coming soon“) ist der Code-Modus; Skill-Import nicht
  belegt [M4]. 70 %.
- **Bewertung:** Vibe hat kein Paket, das ohne Terminal und ohne Abtippen zu uns passt.

## 4. OpenWork und OpenCode Desktop

- **OpenCode Desktop:** Settings > Extensions > Skills listet nur und verlinkt die Doku [O1]. Zwei
  Wege ohne versteckten Ordner, beide mit einmaligem Eingriff in die Konfiguration:
  - `skills`-Liste in `opencode.json` mit HTTP-Katalog (`index.json`); neue `version` lädt neu,
    Listen mehrerer Dateien werden zusammengeführt [O2]. Ob raw.githubusercontent.com als Katalog
    taugt, ist nicht getestet (70 %).
  - **OpenCode-Plugin:** `opencode plugin add github:owner/repo` oder `"plugins": [...]` in der
    globalen `~/.config/opencode/opencode.jsonc`; mit Zweig prüft OpenCode alle 24 Stunden auf
    Updates. Ein Plugin kann Skills hinzufügen (`ctx.skill.transform`) und Rechte setzen
    (`ctx.permission`) [O3]. **Das wäre der einzige Weg, der die Sperre mitbringt**, aber eigener
    Code (JavaScript) und nur in v2 belegt. Confidence 60 %.
- **Sperre gegen Selbstaufruf:** v2 beachtet `disable-model-invocation: true` und
  `metadata.opencode/autoinvoke: false` (`packages/core/src/config/plugin/skill-file.ts`) [O4].
  v1 (Release v1.19.6) wertet nur `permission.skill` aus (`packages/opencode/src/skill/index.ts`)
  [O4]. Format v1: `"permission": {"skill": {"setup": "deny"}}`; v2: geordnete Liste
  `"permissions": [{"action":"skill","resource":"setup","effect":"deny"}]` [O5].
- **OpenWork lokal:** liest `.opencode/skills`, `.claude/skills` sowie global
  `~/.config/opencode/skills`, `~/.claude/skills`, `~/.agents/skills` [W1]. „From GitHub“-Import
  abgebaut in v0.18.57 vom 07.10.2026 [W2]. Gebündelt ist OpenCode **v1.18.33**, also gilt die
  v1-Sperre [W1]. Weg: `npx skills add owner/repo -g -a claude-code -a codex` plus Eintrag in
  `~/.config/opencode/opencode.json`. Confidence 70 %.
- **OpenWork Cloud (Team, 10 $ je Nutzer und Monat):** Collections > Import from GitHub, oder
  „GitHub Sources“ mit Abgleich bei jedem Push. Verlangt `.claude-plugin/plugin.json` oder
  `marketplace.json`. Das Team installiert nichts, die Skills stehen unter Settings > Library [W3].
  Ob die Sperre dort gesetzt wird: nicht belegt. Confidence 70 %.

## 5. Goose Desktop (Paket „souverän“: Goose und Scaleway)

- **Oberfläche:** Skills-Seite listet nur, „Add Skill“ ist versteckt und als „Coming soon“
  markiert (`ui/desktop/src/components/skills/SkillsView.tsx`) [G1]. 85 %.
- **Recipes und Deep-Links helfen nicht:** Recipes (`goose://recipe?config=…`) kennen kein Feld
  `skills`, nur `instructions`, `extensions` und Unterrezepte [G2]. Extension-Links
  (`goose://extension?cmd=…`) erlauben nur `npx`, `uvx`, `jbang`, `docker`, `goosed` oder eine
  HTTP-Adresse [G3]. Ein MCP-Server, der Skill-Inhalte liefert, wäre möglich, ist aber nirgends
  als Weg beschrieben und wäre Eigenbau.
- **Weg A, eigener Plugin-Befehl:** `goose plugin install --auto-update https://github.com/owner/repo.git`,
  landet in `~/.agents/plugins/<name>/`, Updates mit `goose plugin update`. Braucht git (Aufruf von
  `git clone` in `crates/goose/src/plugins/mod.rs`). Erkennt `plugin.json`, `.plugin/plugin.json`
  oder `.goose-plugin/plugin.json`, **nicht** `.claude-plugin/` [G4]. Skill-Namen bekommen den
  Plugin-Namen davor (`assistent:check-in`). Confidence 70 %.
- **Weg B:** `npx skills add owner/repo -g -a codex` legt in `~/.agents/skills` ab, das Goose liest
  (`crates/goose/src/skills/mod.rs`). Braucht Node 22. Confidence 70 %.
- **Sperre gegen Selbstaufruf: gibt es nicht.** Der Skill-Kopf kennt nur `name`, `description`,
  `metadata`; abschalten lassen sich nur ganze Plugins (`disabledPlugins`) [G1]. Folge für
  ADR 0011: `/setup`, `/assistent`, `/coach` können in Goose auch von selbst anspringen.
- **Bewertung:** Für das empfohlene souveräne Paket gibt es keinen Weg ohne Terminal. Weg A ist
  näher am Ziel (Updates eingebaut, keine Node-Laufzeit), braucht aber ein zweites Manifest im Repo.

## 6. Codex CLI als Nebenagent

- `codex plugin marketplace add owner/repo`, dann `codex plugin add assistent@mentor-skills`
  (`codex-rs/cli/src/plugin_cmd.rs`). Codex liest `.claude-plugin/marketplace.json` und
  `.claude-plugin/plugin.json` (`codex-rs/core-plugins/src/marketplace.rs`), ein eigenes
  `.codex-plugin` ist unnötig; so macht es auch mattpocock/skills [X1]. Updates beim Start
  (`core-plugins/src/manager.rs`). Cache `~/.codex/plugins/cache/…` [X2]. Confidence 85 %.
- Ohne Plugin liest Codex `.agents/skills` bis zur Repo-Wurzel und `~/.agents/skills` [X3].
- `agents/openai.yaml` mit `policy.allow_implicit_invocation: false` wird ausgewertet
  (`codex-rs/skills/src/metadata.rs`), mit `$setup` bleibt der Skill aufrufbar. Die Datei liegt im
  Skill-Ordner und reist bei beiden Wegen mit. Confidence 85 %.

## Tabelle Weg × Paket

Legende: **ja** = belegt und ohne Zusatz, **T** = Terminal nötig, **–** = geht nicht, **?** = nicht belegt.

| Weg | Claude Desktop (Bedrock) | Claude Team | Vibe Work (Browser) | Vibe CLI | OpenWork lokal | OpenWork Cloud | OpenCode | Goose | Codex | Updates | Sperre der Einstiege |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Add marketplace (Klick) | **ja** | **ja** | – | – | – | – | – | – | – | ja, Schalter | ? Frontmatter-Prüfung |
| Org-Sync durch Owner | IT per MDM | **ja**, Nutzer tut nichts | Workspace-Admin, von Hand | experimentell | – | **ja** (GitHub Sources) | – | – | – | ja | ? |
| ZIP-Upload | ja, je Skill | ja, je Skill | – | – | – | – | – | – | – | neu hochladen | **bricht** an `disable-model-invocation` |
| `claude`/`codex plugin` | Code-Tab, T | Code-Tab, T | – | – | – | – | – | – | **ja**, T | ja | ja |
| `npx skills add` | Code-Tab, T | Code-Tab, T | – | T + Node | T + Node | – | T + Node | T + Node | T + Node | `skills update` | nur Codex (`openai.yaml`), OpenCode v2, Vibe |
| `goose plugin install` | – | – | – | – | – | – | – | T + git | – | ja | – (gibt es in Goose nicht) |
| OpenCode-Plugin | – | – | – | – | ? (v1 gebündelt) | – | T, einmal | – | – | alle 24 h | **ja**, eigener Code |
| Von Hand abtippen | – | – | **einziger Weg** | – | – | – | – | – | – | von Hand | – |

## Empfehlung

1. **Das Repo trägt ein Manifest für alle: `.claude-plugin/marketplace.json`** mit den Plugins
   `assistent` und `coach`, beide mit `source: "./"` und eigenem `skills`-Array, damit
   `skills/basis/` ohne `..` geteilt wird. Das bedient Claude Desktop, Claude Team, Claude Code,
   Codex, OpenWork Cloud und `npx skills`. Confidence 80 %.
2. **Je Paket genau ein Weg:**

   | Paket | Weg | Wer | Confidence |
   |---|---|---|---|
   | Claude Desktop mit Bedrock | IT legt den Marketplace per Konfiguration fest; sonst Nutzer per Add marketplace | IT, sonst Nutzer mit 5 Klicks | 75 % |
   | Claude Team | Owner: Sync from GitHub, Installed by default | Owner einmal | 80 % |
   | Mistral Vibe | Vibe CLI: `npx skills add owner/repo -g -a codex -y`; Vibe Work nur leichter Modus mit 3 Einstiegen von Hand | IT-Hilfe | 55 % |
   | OpenWork / OpenCode | `npx skills add owner/repo -g -a claude-code -a codex -y`, danach Sperre in `opencode.json` per Skript | IT-Hilfe | 60 % |
   | Goose mit Scaleway | `goose plugin install --auto-update <repo>.git` (zweites Manifest `.plugin/plugin.json`) | IT-Hilfe | 60 % |
   | Codex | `codex plugin marketplace add owner/repo` | Nutzer oder IT, ein Befehl | 85 % |

3. **„Ein Weg für alle“ gibt es nicht** (Confidence 85 %). Der kleinste gemeinsame Nenner ohne
   Terminal ist der Claude-Marketplace; er erreicht das empfohlene souveräne Paket (ADR 0010) nicht.
   Für die Nicht-Claude-Pakete ist einmalige IT-Hilfe unvermeidbar. Die Einstiegsberatung muss das
   bei Goose, OpenCode und Vibe offen sagen.
4. **Ein eigenes Skript ist nur für die OpenCode-v1-Sperre nötig** und bleibt klein: drei Einträge
   `permission.skill` in die globale `opencode.json` mergen. Kein eigener Installer, solange
   `npx skills` und `goose plugin` die Dateien bringen (OSS-first). Ein vollständiger Eigen-Installer
   (Einzeiler ohne Node) lohnt erst, wenn der Prototyp zeigt, dass Node 22 die IT-Hilfe überfordert.

## Offene Punkte

- **Prüft „Add marketplace“ in claude.ai das Frontmatter wie der ZIP-Upload?** Wenn ja, scheitern
  alle Skills mit `disable-model-invocation`. Einmal mit einem Test-Plugin hochladen. Fällt der Test
  rot aus, braucht ADR 0002 einen zweiten Weg für die Einstiege (z. B. nur über die `description`).
- **Sperrt `deny` in OpenCode v1 auch den Nutzeraufruf `/coach`?** Doku: „hidden from agent, access
  rejected“. nm6.3 prüfte nur den Modellaufruf. Test in OpenWork mit gebündeltem v1.18.33.
- **Goose hat keine Sperre.** ADR 0011 hinnehmen (Einstiege springen dort von selbst an) oder die
  `description` der Einstiege so schreiben, dass sie nur auf ausdrücklichen Wunsch anspringen.
- **Zwei Manifeste für Goose:** `.plugin/plugin.json` neben `.claude-plugin/`. Ob Goose dann zwei
  Plugins aus einem Repo installieren kann, ist nicht belegt.
- **Doppelte Skills:** Wer Plugin und `npx skills` mischt, sieht jeden Skill doppelt. Die
  Einrichtungsanleitung nennt je Paket nur einen Weg.
- **Windows:** Symlinks von `npx skills` ohne Admin-Rechte und git für Goose und Bedrock-MDM
  ungeprüft.
- **`npx skills -g` für Goose und OpenCode:** Ziel `~/.config/goose/skills` bzw.
  `~/.config/opencode/skills`; ob Goose den ersten Ordner liest, ist nicht geprüft. Darum oben
  `-a codex` (Ziel `~/.agents/skills`, von Goose, Vibe und OpenWork gelesen).
- **Free-Plan von Claude:** Skills laut einer Quelle ab Free, laut anderer ab Pro (50 %).
- **Smithery, skillsmp:** nicht geprüft.

## Quellen

Alle abgerufen am 22.11.2026, Quellcode am 20. bis 22.11.2026.

- [C1] Skills in Claude: https://support.claude.com/en/articles/12512180-using-skills-in-claude ;
  https://claude.com/docs/skills/overview.md ; https://claude.com/docs/skills/how-to.md
- [C2] Plugins für die Organisation: https://claude.com/docs/plugins/admin.md ;
  https://claude.com/docs/plugins/overview.md
- [C3] Claude Desktop on third-party: https://claude.com/docs/third-party/claude-desktop/overview.md ;
  https://claude.com/docs/third-party/claude-desktop/feature-matrix.md ;
  https://claude.com/docs/third-party/claude-desktop/in-app-configuration.md ;
  https://claude.com/docs/third-party/claude-desktop/configuration.md
- [C4] Erweiterungen in Desktop on third-party: https://claude.com/docs/third-party/claude-desktop/extensions.md
- [C5] Plugin-Unterstützung je Oberfläche: https://claude.com/docs/plugins/platform-support.md ;
  https://claude.com/docs/plugins/build.md
- [C6] Claude Code Plugins: https://code.claude.com/docs/en/plugin-marketplaces ;
  https://code.claude.com/docs/en/plugins/host-marketplace.md ;
  https://code.claude.com/docs/en/plugins/org.md ; https://code.claude.com/docs/en/discover-plugins
- [C7] Claude Code mit Bedrock: https://code.claude.com/docs/en/amazon-bedrock.md
- [C8] Erlaubte Frontmatter-Felder beim Upload: https://code.claude.com/docs/en/skills
- [V1] vercel-labs/skills: https://github.com/vercel-labs/skills (`src/agents.ts`, `src/installer.ts`,
  `src/skill-hash.ts`, `src/skill-lock.ts`, `docs/commands.md`, `docs/creating-skills.md`)
- [V2] mattpocock/skills README: https://github.com/mattpocock/skills
- [V3] openskills: https://github.com/numman-ali/openskills
- [V4] skillport: https://github.com/gotalab/skillport
- [M1] Vibe Work Skills: https://docs.mistral.ai/vibe/work/web/skills
- [M2] Vibe Übersicht: https://docs.mistral.ai/vibe
- [M3] mistral-vibe: https://github.com/mistralai/mistral-vibe (`vibe/core/skills/models.py`,
  `vibe/core/config/harness_files/_paths.py`, `vibe/core/plugins/_claude.py`, `CHANGELOG.md`)
- [M4] Vibe Desktop: https://docs.mistral.ai/vibe/code/desktop/overview
- [O1] OpenCode Desktop: https://github.com/anomalyco/opencode (`packages/app/src/settings/providers/extensions.tsx`)
- [O2] OpenCode Skills: https://opencode.ai/docs/skills/ ; v1: https://opencode.ai/v1/docs/skills/
- [O3] OpenCode Plugins: https://opencode.ai/docs/plugins/
- [O4] OpenCode Quellcode: `packages/core/src/config/plugin/skill-file.ts` (Hauptzweig),
  `packages/opencode/src/skill/index.ts` (Release v1.19.6)
- [O5] OpenCode Rechte: https://opencode.ai/docs/permissions/
- [W1] OpenWork: https://github.com/different-ai/openwork (`apps/server/src/skills.ts`, `constants.json`)
- [W2] OpenWork Changelog: `packages/docs/changelog.mdx` im Repo
- [W3] OpenWork Cloud: https://openworklabs.com/docs (Abschnitte „Plugins“, „GitHub Sources“,
  „Pricing and licensing“)
- [G1] Goose: https://github.com/aaif-goose/goose (`ui/desktop/src/components/skills/SkillsView.tsx`,
  `crates/goose/src/skills/mod.rs`)
- [G2] Goose Recipes: https://goose-docs.ai/docs/guides/recipes/recipe-reference
- [G3] Goose Extensions: https://goose-docs.ai/docs/getting-started/using-extensions
- [G4] Goose Plugins: https://goose-docs.ai/docs/guides/context-engineering/plugins ;
  `crates/goose/src/plugins/mod.rs`, `crates/goose/src/plugins/formats/open_plugins.rs`
- [X1] Codex Plugins: https://github.com/openai/codex (`codex-rs/cli/src/plugin_cmd.rs`,
  `codex-rs/core-plugins/src/marketplace.rs`, `codex-rs/core-plugins/src/manager.rs`)
- [X2] Codex Plugin-Doku: https://developers.openai.com/plugins/build/plugins
- [X3] Codex Skills: https://learn.chatgpt.com/docs/build-skills
