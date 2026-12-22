# Recherche: Hooks in OpenCode und Codex, LiteLLM-Callback auf `/v1/messages`, Codex `requirements.toml`

**Stand:** 22.12.2026 (Probelauf in der Nacht zum 23.12.2026), für `mentor-skills-q62.2`. Alle Quellen am
22.12.2026 abgerufen. Nur Primärquellen: Quellcode per Permalink, Doku in den Repos und auf den Seiten der
Hersteller, Releases, Issues und PRs im Original-Repo. Ein Probelauf gegen LiteLLM in Docker mit Attrappen-Modell
und Claude Code als Client; kein Modellkontingent verbraucht.

## Gelesene Stände

| Werkzeug | Repo | Version / Commit | Release |
|---|---|---|---|
| OpenCode | [anomalyco/opencode](https://github.com/anomalyco/opencode) | v2.6.7, Commit `e78283a2` | 22.12.2026; lokal installiert ist v2.4.4 (02.12.2026) |
| Codex CLI | [openai/codex](https://github.com/openai/codex) | `rust-v0.179.0`, Commit `def35dcf` | 17.12.2026 (letzte stabile; danach nur Alphas 0.180/0.181 vom 22.12.2026); lokal 0.171.0 |
| LiteLLM | [BerriAI/litellm](https://github.com/BerriAI/litellm) | v1.108.33 (LTS), Commit `669f4400` | 18.12.2026 |
| Claude Code | lokal | 2.1.319 | nur als Client im Probelauf |

Kurzlinks unten:
`OC` = `https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2`,
`OCD` = `OC/services/site/src/docs/content`,
`CX` = `https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs`,
`LL` = `https://github.com/BerriAI/litellm/blob/669f44005e52b6d6b863c638a96bf55140ff63bd`.
Die Codex-Doku liegt seit kurzem unter `learn.chatgpt.com` (308-Umleitung von `developers.openai.com/codex/...`).

## Frage

Welche Hooks und verwalteten Einstellungen tragen die Leitplanken in OpenCode und Codex (Adapter an denselben
Hook-Kern, q62.8), und greift ein LiteLLM-Callback verlässlich auf dem Weg von Claude Code (`/v1/messages`,
Streaming, Tool-Argumente), um Modell umzuschreiben und zu verweigern (q62.6)?

## Ergebnis kurz

1. **OpenCode 2.x hat den Hook, aber unter neuem Namen.** V1 `"tool.execute.before"` läuft in V2 nicht mehr;
   V2 heißt `ctx.tool.hook("execute.before", ...)`. Werfen im Hook verweigert genau diesen Aufruf, das Modell
   sieht die Meldung als Fehler des Werkzeugs. Sicherheit 90 %.
2. **OpenCode `policies` mit `provider.use` gibt es wirklich** (stabil seit v2.0.28), dazu `tool.use`, das jede
   Permission-Prüfung hart sperrt, auch nach „Allow always". Verwaltet in `/etc/opencode/opencode.json`; Nutzer
   und Projekt können eine verwaltete Sperre nicht aufheben. Sicherheit 90 %.
3. **OpenCode-Plugins sind fail-open:** Lädt das Plugin nicht, warnt OpenCode nur und läuft weiter. Darum gehört
   die Grundsperre in `policies` (reine Konfiguration), das Plugin mit dem Kern nur obendrauf. Sicherheit 85 %.
4. **Codex hat echte Hooks** (`PreToolUse`, Claude-Code-kompatibel: Exit 2 mit Grund auf stderr sperrt). Verwaltet
   über `[hooks]` in `requirements.toml`, `allow_managed_hooks_only = true`, und je Handler `onFailure = "block"`
   für fail-closed. Der Claude-Code-Adapter lässt sich fast unverändert nutzen. Sicherheit 85 % (Code), Lauf ungeprüft.
5. **Codex `requirements.toml` legt Anbieter und Adresse fest:** `model_provider`, `allowed_model_providers`,
   `model_providers` (vollständige Definition, ersetzt die konfigurierte), Kurzform `gateway`. `-c` und
   `config.toml` werden dagegen geprüft und fallen auf einen erlaubten Wert zurück. Sicherheit 85 %.
6. **LiteLLM v1.108.33: Ein eigener `CustomLogger` greift auf `/v1/messages`, auch mit `stream: true`.** Im
   Probelauf: `async_pre_call_hook` lief mit `call_type=anthropic_messages`, `data["model"]` umschreiben leitete
   an ein anderes Modell um (der Client sieht weiter den angefragten Namen), eine `HTTPException` verweigerte vor
   dem Anbieter; Claude Code zeigte `API Error: 400 <Satz>`. `async_post_call_streaming_iterator_hook` bekam die
   rohen SSE-Bytes inklusive `input_json_delta` und konnte sie umschreiben. Belegt (Probelauf), Sicherheit 90 %.
7. **Die eingebaute Presidio-Rückübersetzung bleibt kaputt** (#46087, #31950, #49638, #52045, #48029 offen). Grund
   für `/v1/messages`: Guardrails mit `apply_guardrail` laufen dort über den Umweg `unified_guardrail`, der
   Textänderungen verwirft. Ein eigener Callback ist davon nicht betroffen. Sicherheit 85 %.
8. **Abbild-Tag:** `ghcr.io/berriai/litellm:v1.108.33` (LTS, 18.12.2026), Digest
   `sha256:3cb4df70b7ef8029c6b8cbf7421b11b96e4eee9636bb8e49bdf47f4737eef35c`. Löst v1.108.28 aus dem IT-Kit ab;
   beide enthalten den Teilfix #30028 (erstmals in v1.90.0, 27.06.2026). Belegt.

## 1. OpenCode

### Hook vor Werkzeugaufrufen

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| V1-Hook in V2? | „V1 plugin implementations do not run in V2." Ziel der Migration: `tool.execute.before` → `ctx.tool.hook("execute.before", ...)` | [OCD/build/plugins/migrate-v1.mdx L11, L147-165, L185](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/build/plugins/migrate-v1.mdx#L147-L165) | 95 % |
| Plugin-Form V2 | `export default Plugin.define({ id, async setup(ctx) { await ctx.tool.hook("execute.before", (event) => {...}) } })`, Import aus `@opencode/plugin` | [OCD/build/plugins/server.mdx L1935-1968](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/build/plugins/server.mdx#L1935-L1968) | 95 % |
| Ereignis | `{ tool, info?, codemode, sessionID, agent, messageID, id, input }`; `tool` und `input` sind beschreibbar (Umbenennen, Eingabe ersetzen) | [OC/packages/plugin/src/effect/tool.ts L25-35](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/plugin/src/effect/tool.ts#L25-L35), [OC/packages/core/src/tool.ts L247-259](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/tool.ts#L247-L259) | 95 % |
| Werkzeugnamen und Eingaben (V2) | `shell` `{command, workdir?, timeout?, background?}`; `read` `{path, offset?, limit?}`; `edit` `{path, oldString, newString, replaceAll?}`; `write` `{path, content}`; `patch` `{patchText}`; `subagent`, `glob`, `grep`, `webfetch`. V1 hieß es `bash` und `filePath` | [OC/packages/core/src/tool/plugin/shell.ts L34, L80-92](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/tool/plugin/shell.ts#L80-L92), [read.ts L18-20](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/tool/plugin/read.ts#L18-L20), [edit.ts L19-27](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/tool/plugin/edit.ts#L19-L27), [write.ts L15-22](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/tool/plugin/write.ts#L15-L22), [patch.ts L20-23](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/tool/plugin/patch.ts#L20-L23) | 90 % |
| Sperren | Werfen (Promise-Plugin) wird zu `Tool.Error` mit der Meldung; „Only execute.before may reject a call; a rejection fails that call alone". Das Modell bekommt den Fehler als Werkzeugergebnis und macht weiter | [OC/packages/plugin/src/promise/adapter.ts L273-292, L786-789](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/plugin/src/promise/adapter.ts#L273-L292), [OC/packages/core/src/plugin/hooks.ts L26](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/plugin/hooks.ts#L26) | 90 % |
| Reichweite | Jeder Modellaufruf eines Werkzeugs läuft über `beforeExecute`, auch MCP-Werkzeuge und Aufrufe in Code-Mode-Programmen (`codemode: true`); Unteragenten nutzen denselben Werkzeugdienst | [OC/packages/core/src/tool.ts L371-385, L717-722](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/tool.ts#L717-L722), CHANGELOG [#63633](https://github.com/anomalyco/opencode/pull/63633), [#64515](https://github.com/anomalyco/opencode/pull/64515) | 80 % (Unteragenten aus dem Aufbau geschlossen, nicht getestet) |
| Lücke Code Mode | Im experimentellen „full Code Mode" liest `Bun.file` Dateien mit Read-Permission, aber **ohne** `execute.before` je Datei. Schalter `full_codemode` ist ein Flag („work in progress"); `OPENCODE_FLAGS=all` schaltet alle Flags an | [OC/packages/core/src/codemode/bun.ts L40, L596-620](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/codemode/bun.ts#L596-L620), [OC/packages/schema/src/config/flag.ts L22](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/schema/src/config/flag.ts#L22), CHANGELOG [#61557](https://github.com/anomalyco/opencode/pull/61557) | 75 % |
| `!`-Befehle des Nutzers | Laufen über `SessionShell.start` → `Shell.create`, **ohne** Werkzeug-Hook und ohne Permission. Nur `ctx.shell.hook("create.before")` sieht sie; der kann Befehl ändern, aber nicht scheitern | [OC/packages/core/src/session/shell.ts L11-26](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/session/shell.ts#L11-L26), [OC/packages/core/src/shell.ts L945](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/shell.ts#L945), hooks.ts L26 | 80 % |
| Zweiter Hookpunkt | `ctx.permission.hook("evaluate")` sieht die vom Scanner zerlegten Befehle (`resources`) und kann `effect` auf `deny` setzen; läuft nicht nach einem konfigurierten `deny` | [OCD/build/plugins/server.mdx L1779-1820](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/build/plugins/server.mdx#L1779-L1820) | 85 % |
| Python-Kern aufrufen | Das Binär ist mit Bun v1.4.4 gebaut (Zeichenkette im lokalen 2.4.4-Binär), Plugins laufen in Bun: `Bun.spawn`/`node:child_process` mit JSON auf stdin, Exit-Code und stderr lesen. Fail-closed liegt beim Adapter: jede Ausnahme, Zeitüberschreitung (eigener Timer, OpenCode setzt keinen), fehlendes `python3`, Exit ≠ 0 und ≠ 2 → `throw` | Schluss aus Plugin-API oben; Bun-Version aus dem Binär | 75 % |
| Plugin-Ladefehler | **fail-open:** `failed to load plugin` als Warnung, OpenCode läuft weiter. Gleiche ID zweimal: die erste in Ladereihenfolge gewinnt, die zweite gilt als Fehler | [OC/packages/core/src/plugin/supervisor.ts L55-60, L100-111](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/plugin/supervisor.ts#L55-L60) | 85 % |

### Fundorte, verwaltete Konfiguration, Abschalten

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Plugin-Orte | Auto: `.opencode/plugins/*.ts|js` und Paketordner, global `~/.config/opencode/plugins/`, System `/etc/opencode/plugins/`. Ausdrücklich: `"plugins": [...]` in `opencode.json(c)` (npm, Git, Pfad). V1 hieß der Schlüssel `plugin` | [OCD/plugins.mdx](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/plugins.mdx), [OCD/config.mdx L29-50](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/config.mdx#L29-L50) | 90 % |
| Verwaltete Konfiguration | Linux `/etc/opencode/opencode.json`, macOS `/Library/Application Support/opencode` plus MDM `ai.opencode.managed`, Windows `%ProgramData%\opencode` plus `HKLM\SOFTWARE\Policies\opencode`. Der Systempfad hängt an keiner Umgebungsvariable | [OCD/enterprise.mdx L9-32](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/enterprise.mdx#L9-L32), [OC/packages/core/src/config/discovery.ts L31-41](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/config/discovery.ts#L31-L41) | 95 % |
| Vorrang Einstellungen | Verwaltet lädt zuletzt und schlägt alles, auch `OPENCODE_CONFIG_CONTENT` (liegt direkt darunter). `OPENCODE_CONFIG`, `OPENCODE_CONFIG_DIR` verschieben nur Nutzer-Ebenen; `OPENCODE_DISABLE_PROJECT_CONFIG` schaltet nur das Projekt ab | [OC/packages/core/src/config.ts L364-434](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/config.ts#L364-L434), [OC/packages/cli/src/server-process.ts L123-135](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/cli/src/server-process.ts#L123-L135) | 85 % |
| Vorrang Policies | Umgekehrt: breitere Quelle zählt später; MDM > System > Console > global > Projekt. „A repository cannot re-enable a provider you deny globally." | [OCD/policies.mdx L296-325](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/policies.mdx#L296-L325) | 95 % |
| Plugin abschalten per `"-id"` | Möglich aus jeder Ebene; nur `opencode.config.policy` und `opencode.provider.opencode` sind geschützt. Liegt unser Plugin nur in `/etc/opencode/plugins/`, gehört es zu den „entdeckten", und ein Projekt-`"-id"` entfernt es („Explicit config is applied last"). Abhilfe: Plugin zusätzlich in `plugins` der Systemdatei nennen (wird zuletzt angewandt) und `plugin.use` `*` sperren, eigenen absoluten Pfad freigeben (blockt auch ein Projekt-Plugin mit gleicher ID) | [OCD/plugins.mdx L74-90](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/plugins.mdx#L74-L90), [OC/packages/core/src/config/plugin/source.ts L118-165](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/config/plugin/source.ts#L118-L165), [OCD/policies.mdx L195-221](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/policies.mdx#L195-L221), [OCD/enterprise.mdx L539-558](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/enterprise.mdx#L539-L558) | 70 % (Reihenfolge aus dem Code gelesen, nicht getestet) |
| Plugin-Datei ändern | `/etc/opencode` gehört root; ein Agent als normaler Nutzer kann es nicht. Unter Windows ist `C:\ProgramData` ohne ACL-Härtung für alle beschreibbar (Doku gibt `icacls`-Befehle) | [OCD/enterprise.mdx L577-592](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/enterprise.mdx#L577-L592) | 85 % |
| Schalter wie `--pure` | In 2.6.7 nicht gefunden. `--auto` genehmigt alles, was nicht ausdrücklich verweigert ist; `deny` und Policies bleiben | `opencode --help` (2.4.4), Suche im Code | 75 % |
| `permissions` | V2-Array `{action, resource, effect}`, letzte Regel gewinnt, Agentenregeln zuletzt; damit überschreibbar durch Projekt und Agent. Standard fragt bei `*.env`. Shell-Ressourcen sind die vom Scanner zerlegten Teilbefehle; `eval` und Unlesbares scheitern, sobald eine Shell-`deny` greift | [OCD/permissions.mdx](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/permissions.mdx) (Abschnitte Scanner L196, Defaults L216) | 90 % |

### `policies` und `provider.use` im Detail

| Aktion | Wirkung | Quelle | Sicherheit |
|---|---|---|---|
| `provider.use` | Anbieter verschwindet aus Katalog und Modellwahl, egal woher er kommt (Umgebungsvariable, Konto, Plugin, Konfig). Muster: zuerst `*` sperren, dann eigene ID freigeben | [OCD/policies.mdx L83-110](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/policies.mdx#L83-L110) | 95 % |
| `tool.use` | Ressource `<aktion>:<wert>` (z. B. `shell:git push *`, `read:*/.env`, `edit:*.env`); „Blocked by configuration policy", wirkt nach Agentenregeln und gespeicherten Freigaben. `allow` hebt nur eine frühere Sperre auf | [OCD/policies.mdx L112-152](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/policies.mdx#L112-L152) | 95 % |
| `integration.use` / `.connect`, `mcp.use`, `skill.use`, `plugin.use`, `websearch.use`, `experimental.tool.auto`, `experimental.permission.save`, `experimental.server.pair` | Versionen: 2.2.3 / 2.2.6 / 2.4.4 / 2.4.6; ältere Clients ignorieren die Aktionen | [OCD/policies.mdx L39-50](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/policies.mdx#L39-L50), [OCD/enterprise.mdx L652-666](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/enterprise.mdx#L652-L666) | 95 % |
| Grenze | „Policies do not configure endpoints or credentials". Die Adresse (`providers.<id>.settings.baseURL`) gehört deshalb als Einstellung in die Systemdatei; die schlägt gleichnamige Nutzer- und Projektwerte | [OCD/policies.mdx L354-357](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/policies.mdx#L354-L357), [OCD/config.mdx L108-119](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/config.mdx#L108-L119) | 85 % |
| Fehlerhafte Statements | Werden mit Warnung verworfen, der Rest gilt: Compiler muss gültige Statements erzeugen, Selbsttest liest `opencode debug config` | [OCD/policies.mdx L49-50](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/policies.mdx#L49-L50), [OCD/enterprise.mdx L644-650](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/enterprise.mdx#L644-L650) | 90 % |
| LiteLLM als Anbieter | Eingebaute Anbieter-ID `litellm` (ab 2.6.0), Beispiel mit `provider.use` nur `litellm` | [OCD/enterprise.mdx L374-400](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/enterprise.mdx#L374-L400) | 85 % |

## 2. Codex CLI

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Hooks vor Werkzeugen? | Ja: `PreToolUse` (dazu `PermissionRequest`, `PostToolUse`, `SessionStart`, `UserPromptSubmit`, `Stop`, `SubagentStart/Stop`, Compact). Feature `hooks`, stabil, Standard an | [CX/hooks/schema/generated](https://github.com/openai/codex/tree/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/hooks/schema/generated), [CX/features/src/lib.rs L1734-1739](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/features/src/lib.rs#L1734-L1739) | 95 % |
| Orte | `[hooks]` in jeder `config.toml`; `hooks.json` in `/etc/codex/`, `$CODEX_HOME/`, `.codex/` (vertrautes Projekt); Plugins; verwaltet `[hooks]` in `requirements.toml` mit `managed_dir` | [Doku Hooks](https://learn.chatgpt.com/docs/hooks), [CX/config/src/hook_config.rs L42-47](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/config/src/hook_config.rs#L42-L47) | 90 % |
| Eingabe | JSON auf stdin wie Claude Code: `session_id`, `turn_id`, `cwd`, `hook_event_name`, `model`, `permission_mode`, `tool_name`, `tool_input`, `tool_use_id`, `agent_id`/`agent_type` bei Unteragenten. Shell und `apply_patch` tragen `tool_input.command`, MCP die Argumente | [CX/hooks/src/events/pre_tool_use.rs L183-217](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/hooks/src/events/pre_tool_use.rs#L183-L217), [Doku Hooks](https://learn.chatgpt.com/docs/hooks) | 90 % |
| Ausgabe / Sperre | Exit 2 mit Grund auf stderr sperrt; oder Exit 0 mit `hookSpecificOutput.permissionDecision: "deny"`. Exit 2 ohne stderr gilt als Fehler | [CX/hooks/src/events/pre_tool_use.rs L285-300](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/hooks/src/events/pre_tool_use.rs#L285-L300) | 95 % |
| Matcher | Shell als `Bash`, `exec_command`, `apply_patch` auch als `Edit`/`Write`, MCP-Werkzeuge; nicht: gehostete Werkzeuge wie WebSearch, direkte MCP-Apps | [Doku Hooks](https://learn.chatgpt.com/docs/hooks) | 85 % |
| fail-closed | Je Handler `onFailure = "block"` (Standard `continue`): Fehler, Zeitüberschreitung, falsche Ausgabe sperren dann. Nur für synchrone Hooks. **Die Doku sagt noch, Fehler sperren nicht**; sie nennt `onFailure` nicht. Im installierten 0.171.0 steckt die Zeichenkette `onFailure` | [CX/protocol/src/hooks.rs L163-167, L231-237](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/protocol/src/hooks.rs#L163-L167), [CX/hooks/src/engine/mod.rs L264-279](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/hooks/src/engine/mod.rs#L264-L279), [CX/hooks/src/engine/discovery.rs L692-712](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/hooks/src/engine/discovery.rs#L692-L712) | 80 % |
| Zeitlimit | Standard 600 s je Hook | [Doku Hooks](https://learn.chatgpt.com/docs/hooks) | 85 % |
| Vertrauen | Nicht verwaltete Hooks laufen erst nach Freigabe per Hash (`/hooks`); verwaltete gelten als vertraut und sind nicht abschaltbar. `allow_managed_hooks_only = true` ignoriert Nutzer-, Projekt-, Sitzungs- und Plugin-Hooks (nur in `requirements.toml` wirksam) | [Doku Hooks](https://learn.chatgpt.com/docs/hooks), [CX/../docs/config.md](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/docs/config.md), [CX/hooks/src/engine/discovery.rs L144-148](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/hooks/src/engine/discovery.rs#L144-L148) | 90 % |
| `!`-Befehle des Nutzers | Kein Hook im Pfad `user_shell_command.rs` gefunden | Suche in [CX/core/src/user_shell_command.rs](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/core/src/user_shell_command.rs) | 75 % |
| Hersteller-Vorbehalt | „Treat tool hooks as a useful guardrail, not a complete enforcement boundary." | [Doku Hooks](https://learn.chatgpt.com/docs/hooks) | Zitat |
| `notify` | Älterer Ruf nach Abschluss eines Zuges, kann nichts sperren | [CX/hooks/src/legacy_notify.rs](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/hooks/src/legacy_notify.rs) | 80 % |
| Exec-Policy | `.rules` (Starlark `prefix_rule`) und `[rules] prefix_rules` in `requirements.toml` mit `decision = "prompt"` oder `"forbidden"`; strengste Entscheidung gewinnt. Präfixregeln greifen auf Wortfolgen am Anfang: `git push origin main --force` trifft ein Muster `git push --force` nicht | [CX/config/src/requirements_exec_policy.rs L15-40](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/config/src/requirements_exec_policy.rs#L15-L40), [Doku Managed configuration](https://learn.chatgpt.com/docs/enterprise/managed-configuration) | 80 % |
| Lesesperre im Sandkasten | `[permissions.filesystem] deny_read` in `requirements.toml`, additiv über alle Ebenen; Vollzugriff wird dann abgelehnt. Wirkt nur mit laufendem Sandkasten (hier wegen AppArmor nicht prüfbar) | [CX/config/src/requirements_layers/permissions.rs L1-40](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/config/src/requirements_layers/permissions.rs#L1-L40), [Doku Managed configuration](https://learn.chatgpt.com/docs/enterprise/managed-configuration) | 70 % |

Folgerung: Der Codex-Adapter ist fast der Claude-Code-Adapter (`tool_name`, `tool_input.command`, Exit 2). Unterschiede:
Matcher-Namen (`Bash`, `exec_command`, `apply_patch`), und Codex hat kein eigenes Lesewerkzeug; `.env` liest es über die Shell.

## 3. Codex `requirements.toml`

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Fundorte, aufsteigender Vorrang | System `/etc/codex/requirements.toml` (Windows `%ProgramData%\OpenAI\Codex\requirements.toml`) < Cloud (Admin-Konsole „Agent security") < alt `/etc/codex/managed_config.toml` < MDM macOS `com.openai.codex:requirements_toml_base64` | [CX/config/src/loader/mod.rs L147-179](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/config/src/loader/mod.rs#L147-L179), [Doku Managed configuration](https://learn.chatgpt.com/docs/enterprise/managed-configuration) | 85 % (Doku und Code-Kommentar ordnen Cloud und System gleich) |
| Schlüssel (vollständig, 0.179.0) | `gateway`, `config_server`, `allowed_login_methods`, `allowed_chatgpt_workspaces`, `cli_auth_credentials_store`, `chatgpt_base_url`, `sqlite_home`, `unsafe_enforce_sqlite_journal_mode`, `log_dir`, `model_catalog_json`, `model_provider`, `allowed_model_providers`, `model_providers`, `check_for_update_on_startup`, `allow_login_shell`, `feedback`, `allowed_approval_policies`, `allowed_approvals_reviewers`, `allowed_sandbox_modes`, `allowed_permission_profiles`, `default_permissions`, `remote_sandbox_config`, `allowed_web_search_modes`, `allow_managed_hooks_only`, `allow_browser_and_computer_use`, `allow_appshots`, `allow_local`, `allow_remote_control`, `computer_use`, `browser_use`, `in_app_browser`, `windows`, `features`, `hooks`, `mcp_servers`, `plugins`, `workspace_announcements`, `marketplaces`, `otel`, `apps`, `rules`, `enforce_residency`, `network_proxy` (Alias `experimental_network`), `application`, `permissions`, `auto_review`, `models`, `additional_developer_instructions`, `guardian_policy_config`, `guardian_extra_policy` | [CX/config/src/config_requirements.rs L1247-1316](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/config/src/config_requirements.rs#L1247-L1316) | 95 % |
| Für q62.8 wichtig | `model_provider`: feste Wahl, schlägt lokale und Sitzungs-Konfig. `allowed_model_providers`: erlaubte Anbieter, eigene IDs brauchen eine verwaltete Definition, leere Liste = keine Inferenz. `model_providers`: vollständige Definitionen, ersetzen die konfigurierten (damit `base_url` fest). `allowed_approval_policies`, `allowed_sandbox_modes`/`allowed_permission_profiles`, `[features] hooks = true` anheften, `hooks` + `allow_managed_hooks_only`, `rules.prefix_rules`, `permissions.filesystem.deny_read`, `mcp_servers` (Name und Identität müssen passen; leer = keine) | ebd. L1263-1269; [Doku Managed configuration](https://learn.chatgpt.com/docs/enterprise/managed-configuration) | 85 % |
| Kurzform `gateway` | Erzeugt `config_server` **und** einen Anbieter `gateway` mit `base_url = <root>/v1`, `wire_api = Responses`, Katalog `/v1/models`. Setzt also einen Konfigurationsserver voraus; für LiteLLM ist der direkte Weg über `model_providers` die sichere Wahl | [CX/config/src/requirements_layers/gateway.rs L42-106](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/config/src/requirements_layers/gateway.rs#L42-L106) | 70 % |
| Vorrang vor `config.toml` und `-c` | „CLI `--config key=value` overrides apply to the base, but managed layers override them." Verstöße: „the local client falls back to a compatible value and notifies the user." Projekt-`config.toml` darf `model_provider`, `model_providers`, `openai_base_url`, `notify`, `profile(s)` gar nicht setzen | [Doku Managed configuration](https://learn.chatgpt.com/docs/enterprise/managed-configuration), [CX/config/src/loader/mod.rs L133-146](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/config/src/loader/mod.rs#L133-L146) | 85 % |
| `--dangerously-bypass-approvals-and-sandbox` | Setzt „never" plus Vollzugriff; die Doku zeigt `--ask-for-approval never` und `--yolo` als von Requirements geblockt. Den Schalter selbst nennt sie nicht | [CX/utils/cli/src/shared_options.rs L63](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/utils/cli/src/shared_options.rs#L63), [Doku Managed configuration](https://learn.chatgpt.com/docs/enterprise/managed-configuration) | 70 % |
| `CODEX_HOME`, eigener Anbieter | `CODEX_HOME` verschiebt nur Nutzer-Ebene; `/etc/codex` bleibt. Eigener Anbieter scheitert an `allowed_model_providers` | Loader-Kommentar oben | 80 % |
| `--dangerously-bypass-hook-trust` | Überspringt nur die gespeicherte Vertrauensprüfung nicht verwalteter Hooks | [Doku Hooks](https://learn.chatgpt.com/docs/hooks) | 85 % |

## 4. Wirkung je Agent für die Durchstich-Regeln

| Agent | Force-Push sperren | `.env` nicht lesen |
|---|---|---|
| OpenCode | **erzwungen** erreichbar: Plugin mit Kern über `execute.before` auf `shell`, dazu verwaltete Policies als Netz unter dem Plugin (`tool.use shell:git push *--force*`, `* -f*`, `*+*` usw.) und `plugin.use`-Schutz. Rest: `!`-Befehle des Nutzers laufen ohne Hook, ein Ladefehler des Plugins lässt nur die Policies übrig. Sicherheit 70 % | **erzwungen** für das Lesewerkzeug: verwaltetes `tool.use read:*.env`, `read:*/.env`, `read:*.env.*` (gilt auch für `Bun.file` in Code Mode, weil dort dieselbe Read-Permission fragt). Über die Shell (`cat .env`) nur so gut wie der Kern; gleiche Grenze wie Claude Code. Sicherheit 80 % |
| Codex | **erzwungen** erreichbar: verwalteter `PreToolUse`-Hook (Matcher `Bash|exec_command`) mit `onFailure = "block"`, `allow_managed_hooks_only = true`, `[features] hooks = true`; zusätzlich `prefix_rules` `forbidden` für die direkten Formen. Rest: `!`-Befehle, Doku nennt `onFailure` noch nicht. Sicherheit 70 % | **geprüft bis erzwungen:** Codex liest über die Shell, also Kern-Prüfung auf `Bash` (braucht eine `.env`-Prüfung für Shell-Befehle im Kern). Echte Grenze `permissions.filesystem.deny_read` nur mit laufendem Sandkasten. Ohne Beleg im Lauf „geprüft". Sicherheit 60 % |

„Erzwungen" gilt erst mit dem Test aus der Spec (Sperre und Durchlassen je Regel), also nach q62.8.

## 5. LiteLLM `/v1/messages`

### Probelauf (v1.108.33, Docker, Attrappe statt Anbieter)

Aufbau: Attrappe spricht Anthropic-SSE (Text plus `tool_use` mit zwei `input_json_delta`), zwei Modelle `modell-a`
und `modell-b` auf dieselbe Attrappe mit verschiedenen Upstream-Namen, ein `CustomLogger` als `callbacks`,
`turn_off_message_logging: true`. Client: `curl` und Claude Code 2.1.319 (`-p`, `ANTHROPIC_BASE_URL` auf den Proxy,
Attrappen-Schlüssel). Container, Netz und Dateien danach gelöscht; das Abbild blieb im lokalen Cache.

| Prüfung | Ergebnis | Sicherheit |
|---|---|---|
| `async_pre_call_hook` auf `/v1/messages` | Aufgerufen, `call_type=anthropic_messages`, mit `stream=True` und `False` | belegt |
| Modell umschreiben | `data["model"] = "modell-b"` → Attrappe bekam `claude-upstream-b`; Antwort trägt weiter `modell-a` (Restamp) | belegt |
| Verweigern per `HTTPException(400)` | Vor dem Anbieter (Attrappe bekam nichts); Antwort `{"type":"error","error":{"type":"invalid_request_error","message":"<Satz>"}}`, HTTP 400, auch bei `stream: true`. Claude Code zeigt `API Error: 400 <Satz>` | belegt |
| Verweigern per `ModifyResponseException` | HTTP 200 mit Assistententext. Bei `stream: true` kommt **ein** `data:`-Block mit ganzer Nachricht statt der SSE-Ereignisfolge; Claude Code 2.1.319 zeigte den Satz trotzdem als Antwort | belegt für diese Version |
| `async_post_call_streaming_iterator_hook` | Aufgerufen, Brocken sind `bytes` mit mehreren SSE-Rahmen, darunter `input_json_delta`; Umschreiben im Hook kam beim Client an (Text und Tool-Argumente). In einem anderen Pfad kam ein `dict`-Brocken | belegt |
| `async_post_call_success_hook` | Nur ohne Streaming aufgerufen | belegt |

### Quellcode und Issues

| Befund | Quelle | Sicherheit |
|---|---|---|
| `/v1/messages` läuft über `base_process_llm_request` mit `route_type="anthropic_messages"`; `pre_call_hook` vor `route_request`, Fehlerbehandlung mappt `HTTPException` auf Anthropic-Fehler-JSON | [LL/litellm/proxy/anthropic_endpoints/endpoints.py L160-222, L313](https://github.com/BerriAI/litellm/blob/669f44005e52b6d6b863c638a96bf55140ff63bd/litellm/proxy/anthropic_endpoints/endpoints.py#L160-L222), [LL/litellm/proxy/common_request_processing.py L2617, L3068](https://github.com/BerriAI/litellm/blob/669f44005e52b6d6b863c638a96bf55140ff63bd/litellm/proxy/common_request_processing.py#L2617) | 90 % |
| Rückgabe eines Strings aus `async_pre_call_hook` wird zu `HTTPException(400)` | [LL/litellm/proxy/utils.py L2543-2557](https://github.com/BerriAI/litellm/blob/669f44005e52b6d6b863c638a96bf55140ff63bd/litellm/proxy/utils.py#L2543-L2557) | 90 % |
| Streaming-Iterator: Für `anthropic_messages` werden `CustomGuardrail`-Klassen mit `apply_guardrail` auf `unified_guardrail` umgeleitet, außer `use_native_lifecycle_hooks = True`; ein schlichter `CustomLogger` bekommt den rohen Strom | [LL/litellm/proxy/utils.py L389, L4851-4877](https://github.com/BerriAI/litellm/blob/669f44005e52b6d6b863c638a96bf55140ff63bd/litellm/proxy/utils.py#L4851-L4877) | 90 % |
| Eingebaute Umleitung: `SensitiveDataRouteException(route_to_model, session_id, sticky_session_routing=True)` setzt `data["model"]` und merkt sich die Sitzung (braucht Hook `sensitive_data_routing`; Registrierung als eingebaute Guardrail ist PR [#37480](https://github.com/BerriAI/litellm/pull/37480), offen) | [LL/litellm/exceptions.py L1412-1440](https://github.com/BerriAI/litellm/blob/669f44005e52b6d6b863c638a96bf55140ff63bd/litellm/exceptions.py#L1412-L1440), [LL/litellm/proxy/utils.py L3448-3495](https://github.com/BerriAI/litellm/blob/669f44005e52b6d6b863c638a96bf55140ff63bd/litellm/proxy/utils.py#L3448-L3495) | 70 % (nicht im Probelauf) |

| Issue/PR | Titel (gekürzt) | Datum | Status | Betroffen | Kern | Sicherheit |
|---|---|---|---|---|---|---|
| [#46087](https://github.com/BerriAI/litellm/issues/46087) | Presidio output_parse_pii never restores streamed /v1/messages | 12.10.2026 | offen; Maintainer reproduziert am 17.12.2026 auf main `8782fe8b` | ab mindestens v1.105.0 bis main | Presidio-Streaminghook läuft auf `/v1/messages` nie (Umweg `unified_guardrail`, `block_only` verwirft Textänderungen); mit Flag gepatcht zerbrechen über Deltas geteilte Platzhalter | 95 % |
| [#31950](https://github.com/BerriAI/litellm/issues/31950) | Presidio unmasks content but never tool_calls arguments | 02.07.2026 | offen; Teilfix für Nicht-Streaming in PR #50669 genannt; noch reproduziert auf v1.112.2 (15.12.2026) | v1.89.0-rc.2 bis v1.112.2 | `apply_guardrail` liest nur Texte, Tool-Argumente bleiben Platzhalter (auch auf der Anfrageseite) | 90 % |
| [#49638](https://github.com/BerriAI/litellm/issues/49638) | Presidio masking degrades to unnumbered tokens when stream=true | 02.11.2026 | offen; Maintainer reproduziert teilweise auf main `62f584e` (17.12.2026) | `/chat/completions`, v1.109.1 | Bei Streaming unnummerierte Platzhalter, Rückübersetzung unmöglich, verschiedene Werte fallen zusammen | 90 % |
| [#52045](https://github.com/BerriAI/litellm/issues/52045) | output_parse_pii undone by default presidio_filter_scope | 16.11.2026 | offen | — | Zurückübersetzte Werte werden erneut maskiert | 80 % (nur Titel gelesen) |
| [#48029](https://github.com/BerriAI/litellm/issues/48029) | restores a placeholder already in the request to an unrelated value | 23.10.2026 | offen | — | Falsche Rückübersetzung | 80 % (nur Titel gelesen) |
| [PR #30028](https://github.com/BerriAI/litellm/pull/30028) | unmask PII tokens in Anthropic native SSE streaming bytes | 09.06.2026 | gemergt 10.06.2026 in Sammelzweig, Commit `1bcf4a26` | — | Fügt `_unmask_sse_bytes_chunk` hinzu; erstmals in **v1.90.0** (27.06.2026), auch in v1.108.28 und v1.108.33. Läuft laut #46087 auf `/v1/messages` aber nie. Folge-PRs #30131, #30206, #30316 (Puffer über Deltas) geschlossen | 85 % |

Neuere Suche (Issues und PRs ab 08/2026 zu `/v1/messages` mit Hook, Guardrail, Streaming): keine weitere Meldung,
dass `async_pre_call_hook` oder ein `CustomLogger`-Iterator dort ausfällt. Sicherheit 65 % (Volltextsuche, viel Rauschen).

## 6. Abbild-Tag

| Tag | Datum | Art | Teilfix #30028 | Empfehlung |
|---|---|---|---|---|
| `v1.108.28` | 08.12.2026 | LTS (IT-Kit) | ja | ablösen |
| **`v1.108.33`** | 18.12.2026 | LTS, „1.108.33 (LTS)" | ja (`presidio.py` L1579) | **pinnen**, mit Digest `sha256:3cb4df70b7ef8029c6b8cbf7421b11b96e4eee9636bb8e49bdf47f4737eef35c` (`docker pull` am 22.12.2026) |
| `v1.115.0` | 22.12.2026 | stabil, kein LTS | ja | nicht für Prod, zu frisch |

Quelle: [Releases](https://github.com/BerriAI/litellm/releases) per `gh api`, Probelauf. Das IT-Kit
(`docs/it-kit/firmen-gateway/`) nennt v1.108.28 und sollte nachziehen.

## Folgen für q62.8

- OpenCode-Plugin in V2-Form schreiben (`Plugin.define`, `ctx.tool.hook("execute.before")`); V1 `"tool.execute.before"` läuft in 2.x nicht.
- Adapter übersetzt `shell.command` → `{"werkzeug": "Bash", "befehl"}`, `read/edit/write.path` → `{"werkzeug": "Read"|"Edit"|"Write", "pfad"}`; `patch.patchText` und MCP zunächst durchlassen und protokollieren.
- Adapter ruft `python3` per `Bun.spawn` mit JSON auf stdin; jede Ausnahme, eigener Timeout, fehlendes `python3`, Exit ≠ 0 → `throw` (fail-closed im Hook).
- Plugin-Ladefehler ist fail-open: Compiler erzeugt immer verwaltete `policies` als Netz (`provider.use` erst `*` sperren, dann Gateway-ID; `tool.use` für `read:*.env`, `shell:git push *` mit Force-Formen).
- Systemdatei `/etc/opencode/opencode.json` nennt das Plugin ausdrücklich in `plugins` und setzt `plugin.use` `*` deny plus Freigabe des eigenen absoluten Pfads (gegen `"-id"` und gleichnamige Projekt-Plugins).
- Gateway-Adresse als Einstellung `providers.<id>.settings.baseURL` in die Systemdatei, nicht in `policies`; Selbsttest mit `opencode debug config`.
- Codex-Adapter = Claude-Code-Adapter mit Matcher `Bash|exec_command|apply_patch`; verwaltet in `requirements.toml` `[hooks]` mit `onFailure = "block"`, `allow_managed_hooks_only = true`, `[features] hooks = true`.
- Codex-`requirements.toml`: `model_provider`, `allowed_model_providers = [<id>]`, `model_providers.<id>` mit fester `base_url`; Kurzform `gateway` meiden (setzt Konfigurationsserver voraus, `wire_api` Responses).
- Kern braucht für Codex eine `.env`-Prüfung auf Shell-Befehlen; dazu `permissions.filesystem.deny_read` erzeugen, Wirkung „geprüft", bis ein Lauf mit Sandkasten sie belegt.
- Echter Lauf je Agent prüft auch: `!`-Befehle des Nutzers (beide ohne Hook), `onFailure = "block"` mit absichtlich kaputtem Hook, Projekt-`"-id"` gegen das OpenCode-Plugin.
- Mindestversionen festschreiben: OpenCode ≥ 2.4.6 (Policy-Aktionen), Codex ≥ 0.171.0 (`onFailure` im Binär), besser die geprüfte Version pinnen.

## Folgen für q62.6

- Callback als eigener `CustomLogger` (oder `CustomGuardrail` ohne `apply_guardrail` bzw. mit `use_native_lifecycle_hooks = True`), nicht über die Presidio-Guardrail.
- Einordnen und Umleiten in `async_pre_call_hook`: `data["model"]` setzen trägt auf `/v1/messages`, auch mit `stream: true` (Probelauf v1.108.33).
- Verweigern mit `HTTPException(status_code=400, detail={"error": "<Satz>"})`: Claude Code zeigt `API Error: 400 <Satz>`, nichts geht zum Anbieter. `ModifyResponseException` liefert bei Streaming kein gültiges SSE und ist nur zweite Wahl.
- Prüfen, ob die Umleitung die Modellrechte des Schlüssels umgeht (Prüfung läuft vor dem Hook auf das angefragte Modell); Ziel-Modell gegen die Schutzklasse und den Schlüssel selbst prüfen.
- Streaming-Hook muss `bytes`-Brocken mit mehreren SSE-Rahmen und auch `dict`-Brocken verarbeiten; für Rückübersetzung (q62.7) Puffer über Rahmen und Deltas, Platzhalter können geteilt ankommen.
- `async_post_call_success_hook` läuft bei Streaming nicht: Protokoll nicht dort, sondern im Pre-Call und am Stromende schreiben.
- Weitere Wege abdecken: OpenCode nutzt `/v1/chat/completions` (OpenAI-kompatibel), Codex `/v1/responses`; Callback je `call_type` testen.
- `SensitiveDataRouteException` mit `sticky_session_routing` als eingebaute Umleitung je Sitzung prüfen, bevor eigene Sitzungslogik entsteht.
- Abbild `ghcr.io/berriai/litellm:v1.108.33@sha256:3cb4df70b7ef8029c6b8cbf7421b11b96e4eee9636bb8e49bdf47f4737eef35c` pinnen; Test im Repo gegen genau dieses Abbild mit Attrappen-Anbieter (Aufbau wie im Probelauf: SSE mit `input_json_delta`).
- Eingebaute Presidio-Rückübersetzung nicht nutzen, solange #46087, #31950, #49638 offen sind; Klassen mit Pseudonymisierung bis q62.3 verweigern oder umleiten.

## Offen

- OpenCode und Codex nicht mit Modell laufen lassen; alle Hook-Befunde dort aus Quellcode und Doku.
- Ob Claude Code bei HTTP 400 vom Gateway erneut versucht, ist nicht gemessen (im Probelauf kamen mehrere Pre-Call-Aufrufe je Lauf, auch Nebenanfragen).
- `onFailure` in Codex ist undokumentiert; ein Hersteller-Wechsel des Verhaltens fiele erst im Test auf.
