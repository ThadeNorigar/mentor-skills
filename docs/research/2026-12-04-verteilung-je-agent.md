# Recherche: Verteilung je Agent (OpenCode, Goose, npx skills, Codex)

Stand 04.12.2026, für Bead mentor-skills-h9m.10. Nur Primärquellen: Quellcode und Doku in den Repos
der Werkzeuge, dazu `--help` und Trockenläufe der lokal installierten Programme. Blogposts zählen nicht als Beleg.

## Gelesene Stände

| Werkzeug | Repo (Umleitung) | Version / Commit |
|---|---|---|
| OpenCode | `sst/opencode` → [anomalyco/opencode](https://github.com/anomalyco/opencode) (`gh api repos/sst/opencode`) | v2.4.4 (Release 03.12.2026), Commit `bcc8ce64` |
| Goose | `block/goose` → [aaif-goose/goose](https://github.com/aaif-goose/goose) | v1.62.0, Commit `fa09753f` |
| skills-CLI | [vercel-labs/skills](https://github.com/vercel-labs/skills) | 1.10.1, Commit `71e158fd`, Probelauf mit `npx skills@1.10.1` |
| Codex CLI | [openai/codex](https://github.com/openai/codex) | Quellcode `6cc7213b`, Probelauf mit installiertem `codex-cli 0.171.0` |
| Mistral Vibe | [mistralai/mistral-vibe](https://github.com/mistralai/mistral-vibe) | 3.2.1, Commit `0634fdb8` (nur Gegenprobe) |

Kurzlinks unten: `OC` = `https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790`,
`GO` = `https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56`,
`SK` = `https://github.com/vercel-labs/skills/blob/71e158fd4abf3aa2f1c9d51d06e83d74a1cfa862`,
`CX` = `https://github.com/openai/codex/blob/6cc7213bfe77e9f5082eb0293992b523285c6512`,
`VB` = `https://github.com/mistralai/mistral-vibe/blob/0634fdb8368ad71b1f52597c2ad82339f5163d87`.

## Kernbefunde vorab

- **Codex verliert über den Marketplace alle Skills.** Trockenlauf: `codex plugin add mentor-skills-coach@mentor-skills`
  meldet Erfolg, der Plugin-Cache enthält aber nur `.claude-plugin/plugin.json` und `skills/.gitkeep`. Die Symlinks fallen
  beim Kopieren weg (Beleg in Abschnitt 4). Der Weg aus der Spec („Codex per Befehl über marketplace.json") trägt so nicht.
- **OpenCode 2.x liest `disable-model-invocation: true` selbst.** Die Sperre per `permission.skill.<name>: deny` ist
  V1-Syntax; V2 nutzt ein `permissions`-Array. Das Installationsskript ist damit höchstens Absicherung, nicht Pflicht.
- **Goose kennt `disable-model-invocation` nicht.** Die Einstiege dürfen dort nicht als Skill liegen; Recipes mit
  `slash_commands` außerhalb der Summon-Ordner funktionieren laut Code.
- **`npx skills add <lokaler Pfad>` listet jeden Skill genau einmal** (16 von 16 heute vorhandenen; `assistant` und
  `coach` fehlen noch, h9m.9).

## 1. OpenCode

| Frage | Befund | Quelle | Confidence |
|---|---|---|---|
| Fundorte global | `~/.config/opencode/skills`, dazu kompatibel `~/.claude/skills`, `~/.agents/skills` | [OC services/site/src/docs/content/skills.mdx L40-49](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/services/site/src/docs/content/skills.mdx#L40-L49) | 95 % |
| Fundorte Projekt | `.opencode/skills`, `.claude/skills`, `.agents/skills`, vom Arbeitsordner bis zur Wurzel | ebd. L48-51 | 95 % |
| Weitere Quellen | `"skills": ["./pfad", "~/pfad", "https://…/"]` in `opencode.json(c)`; V1 hieß das `skills.paths`/`skills.urls` | [skills.mdx L68-91](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/services/site/src/docs/content/skills.mdx#L68-L91), [migrate-v1.mdx L298-317](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/services/site/src/docs/content/migrate-v1.mdx#L298-L317) | 95 % |
| Symlinks | Werden gefolgt: Der Scanner ruft bei `SymbolicLink` `stat` auf und behandelt das Ziel als Datei oder Ordner | [packages/core/src/config/plugin/skill-scan.ts L21-26](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/packages/core/src/config/plugin/skill-scan.ts#L21-L26) | 90 % |
| Doppelte Skills | Schlüssel ist die ID aus dem Ordnernamen; ein späterer Fund überschreibt den früheren. Beide Plugin-Ordner als Quelle ergeben `setup` einmal | [packages/core/src/config/plugin/skill.ts L201](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/packages/core/src/config/plugin/skill.ts#L201), [skills.mdx L165-183](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/services/site/src/docs/content/skills.mdx#L165-L183) | 90 % |
| `disable-model-invocation` | Wird gelesen: `true` setzt `autoinvoke: false`, der Skill fehlt in der Liste fürs Modell | [packages/core/src/config/plugin/skill-file.ts L48-50](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/packages/core/src/config/plugin/skill-file.ts#L48-L50), [packages/core/src/skill/instructions.ts L62-66](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/packages/core/src/skill/instructions.ts#L62-L66), [skills.mdx L136-145](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/services/site/src/docs/content/skills.mdx#L136-L145) | 90 % |
| Lücke bei `autoinvoke: false` | Das `skill`-Werkzeug prüft nur die Permission, nicht `autoinvoke`. Rät das Modell die ID `setup`, lädt es den Skill trotzdem | [packages/core/src/tool/plugin/skill.ts L46-56](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/packages/core/src/tool/plugin/skill.ts#L46-L56); Doku: „can still be loaded explicitly by ID" ([skills.mdx L145](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/services/site/src/docs/content/skills.mdx#L145)) | 80 % |
| Syntax der Sperre (V2) | `"permissions": [{ "action": "skill", "resource": "setup", "effect": "deny" }]`, letzte passende Regel gewinnt; je Agent unter `agents.<id>.permissions` | [skills.mdx L208-228](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/services/site/src/docs/content/skills.mdx#L208-L228), [permissions.mdx L118, L132-138](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/services/site/src/docs/content/permissions.mdx#L118) | 90 % |
| V1-Syntax `permission.skill.<name>: deny` | Laut Migrationsdoku weiter „supported", V2-Wert gewinnt bei Konflikt. Dass gerade `permission.skill` umgesetzt wird, steht dort nicht ausdrücklich | [migrate-v1.mdx L86-121](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/services/site/src/docs/content/migrate-v1.mdx#L86-L121) | 65 % |
| Wirkung von `deny` aufs Modell | Versteckt den Skill und lässt das `skill`-Werkzeug scheitern | [packages/core/src/skill.ts L87-88](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/packages/core/src/skill.ts#L87-L88), Werkzeug wie oben | 90 % |
| Wirkung von `deny` auf den Nutzer (`@setup`) | **Quellen widersprechen sich im Ton.** Doku: „Hides matching skills from the model and rejects loading" ([skills.mdx L226](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/services/site/src/docs/content/skills.mdx#L226)). Code: der Nutzerpfad `Session.skill` → `SessionSkill.get` holt den Skill ohne Permission-Prüfung ([packages/core/src/session/skill.ts L10-16](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/packages/core/src/session/skill.ts#L10-L16), [session.ts L255-264](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/packages/core/src/session/session.ts#L255-L264)). Ob die TUI-Auswahl verweigerte Skills überhaupt anbietet, ist ungeprüft | — | 60 %, dass `@setup` trotz `deny` läuft |
| Plugin/Marketplace | Plugins sind Code-Pakete (npm, Git) mit `opencode plugin add`; kein Skill-Marketplace, keine `marketplace.json`. Für Skills gibt es nur Ordner, `skills`-Einträge oder HTTP-Kataloge mit `index.json` | [plugins.mdx L1-60, L92-127](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/services/site/src/docs/content/plugins.mdx#L92-L127), [skills.mdx L95-119](https://github.com/anomalyco/opencode/blob/bcc8ce64612bc1a71a291a6ad1c609a54e939790/services/site/src/docs/content/skills.mdx#L95-L119) | 85 % |

Lokal nicht installiert (`which opencode` leer), also kein `--help` und kein Probelauf.

## 2. Goose

| Frage | Befund | Quelle | Confidence |
|---|---|---|---|
| Liest Goose `SKILL.md`? | Ja, über die eingebaute Plattform-Erweiterung „Skills", nicht über Summon. Summon lädt Recipes, Agents und Subrecipes | [documentation/docs/guides/context-engineering/using-skills.md L9-11](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/documentation/docs/guides/context-engineering/using-skills.md#L9-L11), [documentation/docs/mcp/summon-mcp.md L12-17](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/documentation/docs/mcp/summon-mcp.md#L12-L17) | 95 % |
| Skill-Ordner | Projekt: `.agents/skills`, `.goose/skills`, `.claude/skills`. Global: `~/.agents/skills`, `~/.config/goose/skills`, `~/.claude/skills`, `~/.config/agents/skills`, dazu Plugin-Ordner | [crates/goose/src/skills/mod.rs L324-395](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/crates/goose/src/skills/mod.rs#L324-L395) | 90 % |
| Symlinks beim Lesen | Werden gefolgt, auch aus dem Ordner heraus; Doppelte nach Name: der erste Fund gewinnt | [crates/oi-kit-agent/src/skills/discovery.rs L226-229, L185-207](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/crates/oi-kit-agent/src/skills/discovery.rs#L226-L229) | 90 % |
| `disable-model-invocation` | **Nicht unterstützt.** Der Frontmatter-Typ kennt nur `name`, `description`, `metadata` | [crates/goose/src/skills/mod.rs L29-41](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/crates/goose/src/skills/mod.rs#L29-L41) | 85 % |
| Skills als Slash-Befehle | Jeder gefundene Skill ist auch `/name` für den Nutzer; ein Recipe-Befehl gleichen Namens verdrängt den Skill | [crates/goose/src/slash_commands/skill_slash_command.rs L14-26](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/crates/goose/src/slash_commands/skill_slash_command.rs#L14-L26) | 85 % |
| Eigenes Manifest (Plugin) | `goose plugin install <git-url>` klont das Repo und sucht das Manifest **an der Wurzel**: `.goose-plugin/plugin.json`, `.plugin/plugin.json` oder `plugin.json`. `.claude-plugin/` wird nicht erkannt. Ein Repo = ein Plugin | [crates/goose/src/plugins/formats/open_plugins.rs L14-18, L41-66](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/crates/goose/src/plugins/formats/open_plugins.rs#L14-L18), [plugins.md L118-137, L195-205](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/documentation/docs/guides/context-engineering/plugins.md#L195-L205) | 90 % |
| Plugin-Skills: Namen | Werden mit Plugin-Namen versehen (`mentor-skills:check-in`), die `name`-Zeile in `SKILL.md` wird umgeschrieben. Widerspricht der Spec-Regel „Skills ohne Präfix nennen" | [open_plugins.rs L99-108](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/crates/goose/src/plugins/formats/open_plugins.rs#L99-L108), [plugins.md L72](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/documentation/docs/guides/context-engineering/plugins.md#L72) | 90 % |
| Plugin-Install und Symlinks | `copy_dir_all` kopiert nur echte Ordner und Dateien, Symlinks fallen weg. `plugins/*/skills` wäre leer; ein Manifest müsste über `skills.paths` direkt auf `skills/<bereich>/<name>` zeigen | [crates/goose/src/plugins/mod.rs L407-424](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/crates/goose/src/plugins/mod.rs#L407-L424), [open_plugins.rs L318-337](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/crates/goose/src/plugins/formats/open_plugins.rs#L318-L337) | 85 % |
| Recipe-Format | YAML, Pflicht: `title`, `description`, dazu `instructions` oder `prompt`; optional `parameters`, `version` usw. | [documentation/docs/guides/recipes/recipe-reference.md L37-56](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/documentation/docs/guides/recipes/recipe-reference.md#L37-L56) | 95 % |
| `slash_commands` | In `~/.config/goose/config.yaml`: `slash_commands: - command: "setup"  recipe_path: "/abs/pfad.yaml"`. Beliebiger Pfad, ein Parameter, Name darf nicht mit eingebauten Befehlen kollidieren | [documentation/docs/guides/context-engineering/slash-commands.md L36-44, L83-89](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/documentation/docs/guides/context-engineering/slash-commands.md#L36-L44), [crates/goose/src/slash_commands/recipe_slash_command.rs L60-70](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/crates/goose/src/slash_commands/recipe_slash_command.rs#L60-L70) | 90 % |
| Von Summon durchsuchte Recipe-Ordner | `.goose/recipes`, `.agents/recipes` (Projekt); `$GOOSE_RECIPE_PATH`, `~/.goose/recipes`, `~/.config/goose/recipes`, `~/.agents/recipes` (global) | [crates/goose/src/agents/platform_extensions/summon.rs L255-272](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/crates/goose/src/agents/platform_extensions/summon.rs#L255-L272) | 90 % |
| Einstiege als reine Nutzer-Befehle | Machbar: Recipe in einem Ordner außerhalb dieser Liste (z. B. `~/.local/share/mentor-skills/goose/`), per `slash_commands` verdrahtet. Summon sieht es nicht, das Modell also nicht | Schluss aus den zwei Zeilen darüber | 75 % |
| `goose skills` CLI | Nur `list`, kein Install | [crates/goose-cli/src/cli.rs L749, L2423-2425](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/crates/goose-cli/src/cli.rs#L2423-L2425) | 85 % |

Lokal nicht installiert, kein Probelauf.

## 3. `npx skills add` (vercel-labs/skills)

| Frage | Befund | Quelle | Confidence |
|---|---|---|---|
| Quellen | `owner/repo`, Git-URL, Unterpfad, `--ref`/`@tag`, lokaler Pfad (`npx skills add ./pfad`) | [docs/commands.md L15-47](https://github.com/vercel-labs/skills/blob/71e158fd4abf3aa2f1c9d51d06e83d74a1cfa862/docs/commands.md#L15-L47) | 95 % |
| Suche im Repo | Wurzel, `skills/` bis drei Ebenen tief, dazu Plugin-Ordner aus `.claude-plugin/marketplace.json` und `plugin.json` | [src/skills/discovery.ts L280-305](https://github.com/vercel-labs/skills/blob/71e158fd4abf3aa2f1c9d51d06e83d74a1cfa862/src/skills/discovery.ts#L280-L305), [src/skills/plugin-manifest.ts L51-113](https://github.com/vercel-labs/skills/blob/71e158fd4abf3aa2f1c9d51d06e83d74a1cfa862/src/skills/plugin-manifest.ts#L51-L113) | 90 % |
| Symlinks und Doppelte | Der Ordner-Durchlauf betritt keine verlinkten Ordner (`entry.isDirectory()`); zusätzlich Abgleich über den echten Pfad von `SKILL.md` und über den Namen. Links nach außerhalb des Repos werden verworfen | [src/skills/discovery.ts L252-262, L317-327, L343](https://github.com/vercel-labs/skills/blob/71e158fd4abf3aa2f1c9d51d06e83d74a1cfa862/src/skills/discovery.ts#L252-L262) | 90 % |
| **Probelauf** | `npx skills@1.10.1 add <worktree> --list` (eigenes HOME): „Found 16 skills", jeder Name genau einmal (`uniq -c` = 1 für alle 16) | Ausgabe 04.12.2026 | belegt |
| Installation | Kanonische Kopie in `~/.agents/skills/<name>` (echte Ordner, inkl. `agents/openai.yaml`), für andere Agenten Symlinks darauf; `--copy` für Kopien | Probelauf `-g -a opencode codex mistral-vibe -s '*' -y`; [docs/commands.md L145-152](https://github.com/vercel-labs/skills/blob/71e158fd4abf3aa2f1c9d51d06e83d74a1cfa862/docs/commands.md#L145-L152) | belegt |
| Agenten | `mistral-vibe` (`.vibe/skills`, `~/.vibe/skills`), `opencode` (`.agents/skills`), `codex` (`.agents/skills`, `~/.agents/skills`), `goose` (`.goose/skills`, `~/.config/goose/skills`) | [src/agents/definitions.ts L235-243, L389-397, L536-544, L563-571](https://github.com/vercel-labs/skills/blob/71e158fd4abf3aa2f1c9d51d06e83d74a1cfa862/src/agents/definitions.ts#L536-L544), [docs/agents.md L19, L37, L51, L54](https://github.com/vercel-labs/skills/blob/71e158fd4abf3aa2f1c9d51d06e83d74a1cfa862/docs/agents.md#L51-L54) | 95 % |
| Widerspruch OpenCode global | Doku: `~/.config/opencode/skills/`. Probelauf: landete als „universal" in `~/.agents/skills`, `~/.config/opencode/skills` blieb leer. OpenCode liest beide Orte, also folgenlos | [docs/agents.md L54](https://github.com/vercel-labs/skills/blob/71e158fd4abf3aa2f1c9d51d06e83d74a1cfa862/docs/agents.md#L54) gegen Probelauf | belegt |
| Flags | `-a <agents…>` Zielagent, `-g` global, `-s <namen/globs>` Auswahl, `-l` nur listen, `-y` ohne Rückfrage, `--copy`, `--all` | [docs/commands.md L73-86](https://github.com/vercel-labs/skills/blob/71e158fd4abf3aa2f1c9d51d06e83d74a1cfa862/docs/commands.md#L73-L86) | 95 % |
| Sperrfelder | Das CLI fasst `disable-model-invocation` und `openai.yaml` nicht an, kopiert sie nur mit. Ob sie wirken, entscheidet der Agent | grep in `src/` ohne Treffer | 85 % |

Gegenprobe Vibe: `disable-model-invocation: true` heißt dort „only be invoked explicitly by the user"
([VB vibe/core/skills/models.py L97-103](https://github.com/mistralai/mistral-vibe/blob/0634fdb8368ad71b1f52597c2ad82339f5163d87/vibe/core/skills/models.py#L97-L103)). Confidence 85 %.

## 4. Codex CLI

| Frage | Befund | Quelle | Confidence |
|---|---|---|---|
| Befehl | `codex plugin marketplace add <lokaler Pfad | owner/repo[@ref] | Git-URL>` mit `--ref`, `--sparse`; dann `codex plugin add PLUGIN@MARKETPLACE` | `codex plugin marketplace add --help`, `codex plugin add --help` (0.171.0) | belegt |
| Liest `.claude-plugin/marketplace.json`? | Ja, neben `.agents/plugins/marketplace.json` und `.cursor-plugin/marketplace.json` | [codex-rs/core-plugins/src/marketplace.rs L20-25](https://github.com/openai/codex/blob/6cc7213bfe77e9f5082eb0293992b523285c6512/codex-rs/core-plugins/src/marketplace.rs#L20-L25) | belegt (Probelauf: „Added marketplace `mentor-skills`") |
| Plugin-Manifest | `.codex-plugin/plugin.json`, `.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json` | [codex-rs/exec-server-protocol/src/protocol.rs L56-60](https://github.com/openai/codex/blob/6cc7213bfe77e9f5082eb0293992b523285c6512/codex-rs/exec-server-protocol/src/protocol.rs#L56-L60) | 95 % |
| **Symlinks beim Plugin-Install** | **Fallen weg.** `copy_dir_recursive` kopiert nur `is_dir()`/`is_file()` ohne Linkauflösung; Test `agent_plugin_install_skips_symlinked_skill_file` sichert das ab | [codex-rs/core-plugins/src/store.rs L605, L736-760](https://github.com/openai/codex/blob/6cc7213bfe77e9f5082eb0293992b523285c6512/codex-rs/core-plugins/src/store.rs#L736-L760), [store_tests.rs L507](https://github.com/openai/codex/blob/6cc7213bfe77e9f5082eb0293992b523285c6512/codex-rs/core-plugins/src/store_tests.rs#L507) | belegt |
| **Probelauf** | Eigenes `CODEX_HOME`: `codex plugin add mentor-skills-coach@mentor-skills` → „Added plugin"; Cache `plugins/cache/mentor-skills/mentor-skills-coach/0.1.0/` enthält nur `.claude-plugin/plugin.json` und `skills/.gitkeep`, **0 Skills** | Ausgabe 04.12.2026 | belegt |
| Skill-Ordner | Repo: `.agents/skills` vom Arbeitsordner aufwärts; Nutzer: `~/.agents/skills` und `$CODEX_HOME/skills`; dazu Admin und System | [codex-rs/ext/skills/src/host_roots.rs L145-177, L245](https://github.com/openai/codex/blob/6cc7213bfe77e9f5082eb0293992b523285c6512/codex-rs/ext/skills/src/host_roots.rs#L145-L177) | 85 % |
| Symlinks beim Lesen der Skill-Ordner | Gefolgt für User, Repo, Admin; ignoriert für System | [codex-rs/ext/skills/src/loader/host.rs L162-163](https://github.com/openai/codex/blob/6cc7213bfe77e9f5082eb0293992b523285c6512/codex-rs/ext/skills/src/loader/host.rs#L162-L163) | 90 % |
| `allow_implicit_invocation: false` | Wird befolgt: Skill bleibt registriert, fehlt aber im Prompt (`hidden_from_prompt`); Aufruf per `$skill` geht weiter | [codex-rs/ext/skills/src/provider/host.rs L170-172](https://github.com/openai/codex/blob/6cc7213bfe77e9f5082eb0293992b523285c6512/codex-rs/ext/skills/src/provider/host.rs#L170-L172), [codex-rs/skills/src/assets/samples/skill-creator/references/openai_yaml.md L47-49](https://github.com/openai/codex/blob/6cc7213bfe77e9f5082eb0293992b523285c6512/codex-rs/skills/src/assets/samples/skill-creator/references/openai_yaml.md#L47-L49) | 90 % |

## 5. Empfehlung je Agent

| Agent | Ein Weg | Sperre der Einstiege | Beleglage |
|---|---|---|---|
| Claude Code, Desktop, Team | `marketplace.json` (unverändert) | `disable-model-invocation` | belegt (h9m.12) |
| Codex | `npx skills add ThadeNorigar/mentor-skills -g -a codex -s '*' -y` → `~/.agents/skills`, mit `agents/openai.yaml` | `allow_implicit_invocation: false` wirkt dort | Install belegt (Probelauf), Sperre belegt aus Quelle, Modelllauf ungeprüft |
| OpenCode | `npx skills add … -g -a opencode -s '*' -y`; Skript nur für die Zusatzsperre `permissions` (V2-Syntax) | `disable-model-invocation` wirkt schon; `deny` schließt die Lücke „Modell rät ID" | Fundorte und Felder belegt aus Quelle; Lauf ungeprüft |
| Mistral Vibe | `npx skills add … -g -a mistral-vibe -s '*' -y` | `disable-model-invocation` wirkt | belegt aus Quelle; Lauf ungeprüft |
| Goose | Skript: `npx skills add … -g -a goose -s <15 Namen ohne Einstiege> -y`, legt drei Recipes nach `~/.local/share/mentor-skills/goose/` und trägt `slash_commands` in `~/.config/goose/config.yaml` ein | Einstiege gar nicht als Skill, nur als Recipe | belegt aus Quelle; Lauf ungeprüft. `goose plugin install` nicht empfohlen (Präfix, Wurzel-Manifest, Symlinks) |

Für Codex weicht das von der Spec ab („Codex per Befehl über marketplace.json"). Alternative mit Spec-Treue: Plugin-Ordner
mit echten Kopien statt Symlinks (Bauschritt vor dem Commit). Das kippt aber ADR 0001 für alle Agenten. Entscheidung nötig.

## Offene Punkte für den Probelauf

1. Codex: Liest es die per `npx skills` installierten 18 Skills, und startet das Modell `setup`/`assistant`/`coach`
   nicht selbst (0 von 2), während `$setup` läuft?
2. OpenCode: Läuft `@setup` trotz `deny`? Bietet die TUI einen verweigerten Skill überhaupt an? Wird die V1-Form
   `permission.skill.setup: deny` in 2.4.x noch umgesetzt?
3. OpenCode ohne `deny`: Lädt das Modell `setup` per geratener ID (Lücke aus Abschnitt 1)? Davon hängt ab, ob das Skript nötig ist.
4. Goose: Greift `/setup` aus `slash_commands`, wenn das Recipe nur auf `SKILL.md` im Repo verweist? Und sieht Goose die
   Einstiege nicht doch, falls der Nutzer für Codex oder OpenCode alle 18 nach `~/.agents/skills` installiert hat
   (Goose liest diesen Ordner mit)?
5. `npx skills add` mit GitHub-Quelle statt lokalem Pfad: wieder 18 einmalig? (Lokal belegt, Git-Klon ungeprüft.)
6. Vibe 3.2.1 kann Claude-Plugins selbst importieren (`VB vibe/core/plugins/_claude.py`). Ob es `marketplace.json` mit
   Symlinks schluckt, ist nicht geprüft; falls ja, wäre das ein zweiter Weg und muss entfallen.
