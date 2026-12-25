# Recherche: Hook beim Sitzungsstart je Agent, Paketkennung im Gateway

**Stand:** 25.12.2026, für `mentor-skills-q62.22` (Spec Leitplanken, Story 20). Baut auf
[2026-12-22-hooks-codex-opencode-litellm.md](2026-12-22-hooks-codex-opencode-litellm.md) und
[2026-12-24-adapter-opencode-codex.md](2026-12-24-adapter-opencode-codex.md) auf. Nur Primärquellen: Quellcode per
Permalink auf Release-Commits, Hersteller-Doku. Dazu Probeläufe ohne Modellkontingent (isoliertes `HOME`, Docker ohne
Netz, Gateway-Attrappe) und der echte Lauf in `tests/test_adapter_docker.py` (Fälle `regelstand-*`).

Kurzlinks:
`CX8` = `https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs` (rust-v0.180.0),
`OC4` = `https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9` (v2.4.4),
`OC6` = `https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2` (v2.6.7),
`LL` = `https://github.com/BerriAI/litellm/blob/669f44005e52b6d6b863c638a96bf55140ff63bd` (v1.108.33).

## Frage

Wie meldet ein Rechner beim Start einer Sitzung, dass sein Regelpaket veraltet ist, in Claude Code, Codex und
OpenCode, ohne je zu sperren? Kann ein normaler Schlüssel einer Person eine Kennung des Pakets im Gateway lesen?

## Ergebnis kurz

1. **Claude Code** (2.1.307, 2.1.319): Hook `SessionStart`, Matcher gegen `source` (`startup`, `resume`, `clear`,
   `compact`, `fork`). `systemMessage` im JSON auf stdout erreicht die Person, `hookSpecificOutput.additionalContext`
   das Modell. Kein Exit-Code und keine Zeitüberschreitung sperrt die Sitzung. Läuft auch bei `claude -p`.
   Sicherheit 95 %.
2. **Codex** (ab 0.114.0, geprüft 0.180.0): `[[hooks.SessionStart]]`, gleiche Felder. Läuft erst zu Beginn des
   ersten Zuges. **`onFailure = "block"` und `continue:false` verwerfen dort den ersten Zug**; darum
   `onFailure = "continue"`. In `codex exec` sieht die Person die `systemMessage` nicht, nur
   „hook: SessionStart Completed“. Sicherheit 95 %.
3. **OpenCode** (2.4.4, 2.6.7): Es gibt kein Startereignis für Hooks. Der Server-Teil des Plugins kann dem Modell
   über den Hook `context` einen Satz geben (im echten Lauf belegt). Die Person erreicht nur ein Toast aus einem
   eigenen Oberflächen-Teil `tui.js` im Plugin-Ordner. Bei `opencode run` gibt es keine Oberfläche und keinen
   Toast. Sicherheit 85 % für das Laden des Oberflächen-Teils, 75 % für den sichtbaren Toast.
4. **LiteLLM** (v1.108.33): Ein normaler Virtual Key liest ein eigenes Feld in `model_info` vollständig über
   `GET /v1/model/info`. Er sieht nur die Modelle, die er nutzen darf; `/v1/models` zeigt `model_info` nicht.
   Sicherheit 95 %.

## 1. Claude Code

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Eingabe | `session_id`, `transcript_path`, `cwd`, `hook_event_name: "SessionStart"`, `source`; laut Doku dazu `model`, `agent_type`, `session_title` | Probe 2.1.307 und 2.1.319, isoliertes `HOME`, ohne Anmeldung; [Doku Hooks, SessionStart input](https://code.claude.com/docs/en/hooks#sessionstart-input) | 95 % |
| Matcher | gegen `source`; ein Matcher `resume` feuert bei einem Neustart nicht | Probe | 95 % |
| Meldung an die Person | `systemMessage`, im echten Lauf in `stream-json` als `{"type":"system","subtype":"hook_response","hook_name":"SessionStart:startup"}` | [Doku, JSON output](https://code.claude.com/docs/en/hooks#json-output); `test_claude_code_regelstand_veraltet_meldet_der_person_und_dem_modell` | 95 %, Anzeige in der Oberfläche 80 % |
| Satz an das Modell | `hookSpecificOutput.additionalContext` (oder reiner stdout), kommt als Erinnerung im Systemprompt an | Probe; echter Lauf (`regelstand_kontext` in der Anfrage an die Attrappe) | 95 % |
| Exit-Codes | Exit 1 und 2 sind „non blocking“; `onFailure: "block"` macht aus 1 eine 2, sperrt aber auch nicht | Probe; [Doku, Exit code 2 behavior per event](https://code.claude.com/docs/en/hooks#exit-code-2-behavior-per-event) („SessionStart, No“) | 95 % |
| Zeitlimit | `timeout` in Sekunden, Standard 600; bei Überschreitung `cancelled`, Sitzung läuft | Probe mit `timeout: 1` gegen `sleep 5` | 95 % |
| Verwaltet | `allowManagedHooksOnly` sperrt nur Hooks von Nutzer, Projekt und Plugins | [Doku, hook locations](https://code.claude.com/docs/en/hooks#hook-locations) | 90 % |

## 2. Codex

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Seit wann | 0.114.0 (Commit `244b2d53`, 10.03.2026, mit `session_start.rs`) | Vergleich mit Tag `rust-v0.114.0` | 90 % |
| Eingabe | `session_id`, `transcript_path`, `cwd`, `hook_event_name`, `model`, `permission_mode`, `source` | [CX8 hooks/schema/generated/session-start.command.input.schema.json](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/hooks/schema/generated/session-start.command.input.schema.json), [CX8 hooks/src/events/session_start.rs L23-80](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/hooks/src/events/session_start.rs#L23-L80) | 95 % |
| Ausgabe | `systemMessage`, `continue`, `stopReason`, `suppressOutput`, `hookSpecificOutput.additionalContext`; leerer stdout ist kein Fehler, ungültiges JSON schon | [CX8 session-start.command.output.schema.json](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/hooks/schema/generated/session-start.command.output.schema.json), [CX8 session_start.rs L218-313](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/hooks/src/events/session_start.rs#L218-L313) | 95 % |
| Sichtbar | Oberfläche: „↳ Hook · <Text>“; `codex exec`: nur `hook: SessionStart Completed`; `--json`: nichts | [CX8 tui/src/history_cell/hook_cell.rs L288-312](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/tui/src/history_cell/hook_cell.rs#L288-L312), [CX8 exec/src/event_processor_with_human_output.rs L331-347](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/exec/src/event_processor_with_human_output.rs#L331-L347); echter Lauf | 85 % (Oberfläche), 95 % (exec) |
| Zeitpunkt | zu Beginn des ersten Zuges, nach der ersten Eingabe, vor dem Modell | [CX8 core/src/hook_runtime.rs L139-209](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/core/src/hook_runtime.rs#L139-L209) | 90 % |
| Sperre | Exit 2, Exit ≠ 0 und Zeitüberschreitung: „Failed“, Zug läuft. `continue:false` und Exit 1 mit `onFailure = "block"`: keine Anfrage am Modell, Zug verworfen | Probe 0.180.0 in Docker; [CX8 hooks/src/engine/mod.rs L269-279](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/hooks/src/engine/mod.rs#L269-L279) | 95 % |
| Zeitlimit | Standard 600 s, mindestens 1 | [CX8 hooks/src/engine/discovery.rs L1075-1096](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/hooks/src/engine/discovery.rs#L1075-L1096) | 95 % |

## 3. OpenCode

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Startereignis | keines unter den Session-Hooks (`fork`, `prompt`, `context`, `compaction`, …); `session.created` nur als Ereignis über `ctx.event.subscribe`, das erste geht vor `setup` verloren | [OC4 packages/plugin/src/promise/session.ts L208-246](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/plugin/src/promise/session.ts#L208-L246); Probe mit `opencode serve` | 85 % |
| Satz an das Modell | `ctx.session.hook("context", e => e.system.push({type: "text", text}))`, je Modellanfrage | [OC4 server.mdx L1455-1468](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/services/site/src/docs/content/build/plugins/server.mdx#L1455-L1468); echter Lauf `test_opencode_regelstand_veraltet_gibt_dem_modell_den_satz` | 95 % |
| Oberflächen-Teil | Datei `tui` (`tui.js`) neben `index.js` im Plugin-Ordner, ohne `package.json`; Export `{id, setup(context)}` mit eigener `id` | [OC4 packages/plugin/src/host.ts L25-63](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/plugin/src/host.ts#L25-L63), [OC6 host.ts L70](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/plugin/src/host.ts#L70), [OC4 packages/plugin/src/tui/plugin.ts L7-14](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/plugin/src/tui/plugin.ts#L7-L14) | 95 % |
| Toast | `context.ui.toast.show({message, title?, variant?, duration?})`, `variant` aus `info`, `success`, `warning`, `error` | [OC4 packages/plugin/src/tui/context.ts L274-287](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/plugin/src/tui/context.ts#L274-L287) | 95 % (Form), 75 % (sichtbar, ohne Terminal nicht geprüft) |
| Laden aus /etc | die Oberfläche übernimmt jedes aktive Plugin des Servers mit `features.tui`; Probe 2.4.4: `GET /api/plugin` meldet `"features":{"server":true,"tui":true}` für den Ordner aus der verwalteten Datei | [OC4 packages/tui/src/plugin/context.tsx L540-551](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/tui/src/plugin/context.tsx#L540-L551), [OC4 core/src/plugin/module.ts L153-158](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/plugin/module.ts#L153-L158) | 85 % |
| Node-APIs | der Oberflächen-Teil läuft im Prozess der Oberfläche (Bun); `node:child_process` wie im Server-Teil, nur asynchron (ein synchroner Aufruf hielte die Oberfläche an) | [OC4 tui/src/plugin/context.tsx L670-680](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/tui/src/plugin/context.tsx#L670-L680) | 80 % |

## 4. LiteLLM

Probe mit dem gepinnten Abbild v1.108.33 und Postgres, ein eigenes Feld in `model_info`, abgefragt mit einem Virtual
Key ohne und einem mit Modellbeschränkung.

| Endpunkt | Kennung sichtbar? |
|---|---|
| `/v1/model/info`, `/model/info` | ja, vollständig; der beschränkte Schlüssel sieht nur seine Modelle |
| `/v2/model/info` | ja, auch fremde Modelle (Befund nebenbei: zeigt einem beschränkten Schlüssel mehr Modelle) |
| `/model_group/info` | nur `description` |
| `/v1/models`, `/public/model_hub` | nein |
| `/model/settings`, `/config/yaml`, `general_settings` | nicht lesbar (401, 422) |

Gefiltert wird nur in `litellm_params` (`api_key` fehlt), `model_info` geht unverändert durch:
[LL proxy/proxy_server.py L17153-17163](https://github.com/BerriAI/litellm/blob/669f44005e52b6d6b863c638a96bf55140ff63bd/litellm/proxy/proxy_server.py#L17153-L17163),
[LL proxy/common_utils/openai_endpoint_utils.py L18-50](https://github.com/BerriAI/litellm/blob/669f44005e52b6d6b863c638a96bf55140ff63bd/litellm/proxy/common_utils/openai_endpoint_utils.py#L18-L50).
Sicherheit 95 %.

## Umsetzung (q62.22)

- Der Compiler schreibt die Paketkennung (`compiler.paket_kennung`) in `hook/selbsttest.json` und als
  `leitplanken_paket` in `model_info` jedes Modells der `config.yaml`.
- `hook/regelstand.py` prüft offline die Dateien und mit Gateway die Kennung (3 Sekunden). Ausgang immer 0.
- Claude Code: `SessionStart` mit Matcher `startup|resume|clear`, ohne `onFailure`. Codex: dasselbe mit
  `onFailure = "continue"`. OpenCode: Server-Teil (Hook `context`) und Oberflächen-Teil `tui.js` (Toast).
- Nicht belegt: der Toast in der echten Oberfläche von OpenCode, die Anzeige der `systemMessage` in den
  Oberflächen von Claude Code und Codex (nur Quellcode und Doku).
