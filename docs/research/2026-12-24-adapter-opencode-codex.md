# Recherche: Adapter OpenCode und Codex, verwaltete Konfiguration für den Compiler

**Stand:** 24.12.2026, für `mentor-skills-q62.8`. Baut auf
[2026-12-22-hooks-codex-opencode-litellm.md](2026-12-22-hooks-codex-opencode-litellm.md) auf; was dort belegt ist,
steht hier nur, wenn es nachgeschärft oder widerlegt wird. Nur Primärquellen: Quellcode beider Repos an den
Release-Tags (Permalinks auf Commit), Doku im Hersteller-Repo, Releases per `gh api`. Dazu Probeläufe ohne Modell:
OpenCode 2.4.4 lokal mit isoliertem `HOME` (`opencode debug config`, `opencode models`), Codex 0.171.0 im
Docker-Container ohne Netz (`codex app-server`, JSON-RPC `configRequirements/read`). Kein Modell aufgerufen,
nichts unter `/etc`, `~/.config/opencode` oder `~/.codex` verändert.

## Gelesene Stände

| Werkzeug | Stand | Commit | Release |
|---|---|---|---|
| OpenCode lokal | v2.4.4 | `5b84793f` | 02.12.2026 |
| OpenCode stabil | v2.6.7 | `e78283a2` (wie Vorarbeit) | 22.12.2026; danach nur `cli-rs-*-preview` |
| Codex lokal | `rust-v0.171.0` | `ccf9be8c` | statisch gelinktes Binär, `codex-cli 0.171.0` |
| Codex stabil | `rust-v0.180.0` | `cc8ab2ea` | 23.12.2026 (die Vorarbeit las 0.179.0; danach nur Alphas 0.181) |

Kurzlinks:
`OC4` = `https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9`,
`OC6` = `https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2`,
`CX1` = `https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs`,
`CX8` = `https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs`.
In den Tabellen stehen die vollen Permalinks.

## Ergebnis kurz

1. **OpenCode 2.4.4 hat Plugin V2 schon.** Der Lader nimmt jedes Modul, dessen `default` ein Objekt mit `id` und
   `setup` (oder `effect`) ist; `Plugin.define` ist die Identität. Eine einzelne `.js`-Datei ohne Import von
   `@opencode/plugin` lädt (Probelauf 2.4.4: `setup` lief, `ctx.tool.hook` ist eine Funktion). Sicherheit 95 %.
2. **Ausdrücklich in `plugins` genannt muss das Plugin ein Ordner sein**, sonst verwirft OpenCode den Eintrag mit
   „configured plugin path must be a directory" (beide Versionen, im Probelauf gesehen). Einzeldateien gehen nur
   über die Selbstentdeckung in `plugins/`. Sicherheit 95 %.
3. **Widerspruch zur Vorarbeit, Codex:** `onFailure` gibt es erst ab **0.173.0**, nicht in 0.171.0. Der
   Treffer im Binär war `ImageGenerati`**`onFailure`**. 0.171.0 liest eine Datei mit `onFailure` ohne Fehler und
   verwirft das Feld still (Probelauf). Ebenso kommt `allowed_model_providers` erst ab **0.176.0**, `gateway`
   ab 0.175.0. Sicherheit 95 %.
4. **Widerspruch zur Vorarbeit, OpenCode:** Die Mindestversion „2.4.6 für Policy-Aktionen" stimmt nur für
   `experimental.server.pair`. `plugin.use`, `mcp.use`, `skill.use` gibt es seit 2.2.3, `tool.use` und
   `provider.use` früher. 2.4.4 verwirft unbekannte Aktionen einzeln mit Warnung, der Rest gilt (Probelauf).
   Sicherheit 95 %.
5. **Testschalter für die Systempfade gibt es in keinem der beiden Werkzeuge.** OpenCode: `/etc/opencode` fest,
   `Config.Options.system` nur programmatisch. Codex: `/etc/codex/requirements.toml` fest,
   `LoaderOverrides.system_requirements_path` nur in Rust-Tests. Unprivilegierte Namensräume sind auf diesem Rechner
   gesperrt (`unshare -rm` scheitert, AppArmor). Weg für Tests: Docker mit eingebundenem `/etc/...`. Sicherheit 90 %.
6. **Wirksame Konfiguration ohne Modell:** OpenCode `opencode debug config` (JSON-Liste der Quellen mit
   normalisierten `policies`, Schlüssel als `***`), Codex `codex app-server` mit `configRequirements/read`
   (vollständige Requirements als JSON). Eine kaputte `requirements.toml` lässt Codex gar nicht starten
   („failed to parse requirements layer"), das ist fail-closed. Sicherheit 90 %.
7. **Codex kann den Schlüssel per Befehl holen:** `[model_providers.<id>.auth] command`, `args` (schon in 0.171.0),
   nicht kombinierbar mit `env_key`. OpenCode liest `{file:~/...}` und `{env:NAME}` auch in der Systemdatei;
   `~/` ist das Heim des laufenden Nutzers. Sicherheit 85 %.

## 1. OpenCode

### Plugin V2

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Gibt es V2 in 2.4.4? | Ja. Der Lader dekodiert `default` als Union `{id, effect}` oder `{id, setup}`; Promise-Form wird über `PluginPromise.fromPromise` angepasst. Gleicher Code in 2.6.7. Ab welcher 2.x-Version V2 kam: nicht geprüft, spätestens 2.4.4 | [OC4 module.ts L81-94, L176-185](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/plugin/module.ts#L81-L94), [OC6 module.ts L102-115](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/plugin/module.ts#L102-L115) | 95 % |
| Ohne Import? | `Plugin.define(plugin)` gibt `plugin` unverändert zurück; `Plugin` ist `{ readonly id: string; readonly setup(ctx) }`. Ein reines `export default { id, setup }` ist gleichwertig. Probelauf 2.4.4: Datei mit nur `node:child_process`-Import, `setup` schrieb eine Markierung, `typeof ctx.tool.hook === "function"` | [OC4 plugin/src/promise/plugin.ts L69-76](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/plugin/src/promise/plugin.ts#L69-L76), [OC6 L77](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/plugin/src/promise/plugin.ts#L77) | 95 % (belegt) |
| Ordner-Plugin, Einstieg | Im Ordner sucht der Lader `server` dann `index` (Endungen per Modulauflösung, `.js`/`.ts`), sonst `package.json`-`exports` | [OC4 plugin/src/host.ts L25-59](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/plugin/src/host.ts#L25-L59) | 90 % (`index.js` im Probelauf geladen) |
| Einzeldatei in `plugins` | Verworfen: „configured plugin path must be a directory" (2.4.4 und 2.6.7, Probelauf 2.4.4). Selbstentdeckung in `<konfig>/plugin(s)/` nimmt Dateien auf `.ts`/`.js` und Ordner | [OC4 config/plugin/source.ts L152-161](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/config/plugin/source.ts#L152-L161), [OC6 source.ts L158-159](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/config/plugin/source.ts#L158-L159), [OC4 plugin/source-directory.ts L7-32](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/plugin/source-directory.ts#L7-L32) | 95 % |
| Doppelt geladen? | Ein Ordner unter `/etc/opencode/plugins/` wird entdeckt **und** stünde zusätzlich in `plugins`: gleiche ID zweimal, der zweite gilt als Fehler. Darum das Plugin außerhalb von `plugins/` ablegen (z. B. `/etc/opencode/leitplanken/`) und nur ausdrücklich nennen | [OC4 plugin/supervisor.ts L95-111](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/plugin/supervisor.ts#L95-L111) | 85 % |
| Abschalten per `"-id"` | Entfernen geht nach Plugin-**ID** (`*` und `präfix.*` erlaubt). Die verwaltete Datei lädt zuletzt; ihr `add` nach einem Projekt-`"-id"` lädt das Plugin neu und schaltet es wieder ein | [OC4 supervisor.ts L25-61](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/plugin/supervisor.ts#L25-L61), [OC4 source.ts L162-163](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/config/plugin/source.ts#L162-L163) | 75 % (Reihenfolge gelesen, nicht getestet) |
| `execute.before`-Ereignis | Unverändert zur Vorarbeit (`tool`, `info?`, `codemode`, `sessionID`, `agent`, `messageID`, `id`, `input`); Datei in 2.4.4 und 2.6.7 gleich. `tool` trägt den Werkzeugnamen | [OC4 plugin/src/effect/tool.ts L25-35](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/plugin/src/effect/tool.ts#L25-L35), [OC4 core/src/tool.ts L167-177](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/tool.ts#L167-L177) | 95 % |
| Namen und Felder in 2.4.4 | `shell` `{command, workdir?, timeout?, background?}`, `read` `{path, ...}`, `edit` `{path, oldString, newString, replaceAll?}`, `write` `{path, content}`, `patch` `{patchText}`: wie in 2.6.7 (`write.ts`, `patch.ts` identisch; `shell.ts`, `read.ts`, `edit.ts` nur intern geändert) | [OC4 tool/plugin/shell.ts L28, L61-76](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/tool/plugin/shell.ts#L61-L76), [OC4 read.ts L18-20](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/tool/plugin/read.ts#L18-L20) | 90 % |
| Sperren | `throw` im Callback: der Adapter fängt mit `Effect.tryPromise({ catch: toolError })`, macht daraus `Tool.Error` mit `error.message`; nur dieser Aufruf scheitert. Änderungen an `event.tool`/`event.input` werden nach erfolgreichem Callback übernommen | [OC4 plugin/src/promise/adapter.ts L266-284, L752-756](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/plugin/src/promise/adapter.ts#L266-L284) | 90 % |
| `ctx.tool.hook` | `hook(name, callback) => Promise<Registration>`; `await` in `setup` | [OC4 plugin/src/promise/registration.ts L10-13](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/plugin/src/promise/registration.ts#L10-L13) | 95 % |

### Verwaltete Systemdatei, Policies, Anbieter

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Schlüssel | Oberste Ebene: `model`, `plugins` (Array), `policies` (Array), `providers` (Objekt), `permissions`. V1-Schreibweisen `plugin`, `provider` werden noch migriert. Unbekannte Schlüssel ignoriert (`onExcessProperty: "ignore"`) | [OC4 schema/src/config.ts L26-121](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/schema/src/config.ts#L26-L121), [OC4 config.ts L30](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/config.ts#L30), [OC4 config/normalize.ts L180-208](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/config/normalize.ts#L180-L208) | 95 % |
| `plugins`-Eintrag | String (Pfad, npm, `file://`, `./` relativ zur Datei) oder `{ "package": ..., "options": {...} }`; `"-<id>"` entfernt. Absoluter Pfad erlaubt, muss Ordner sein | [OC4 source.ts L117-151](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/config/plugin/source.ts#L117-L151) | 95 % |
| Statement-Form | Array von `{ "action", "resource", "effect" }`, `effect` nur `allow`/`deny`. Fehlerhafte Einträge einzeln verworfen (`decodeList`), Warnung „skipped malformed recognized value" | [OC4 schema/src/config/policy.ts L22-40](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/schema/src/config/policy.ts#L22-L40), [OC4 normalize.ts L738-754](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/config/normalize.ts#L738-L754) | 95 % (belegt) |
| Aktionen je Version | 2.4.4: `provider.use`, `tool.use`, `experimental.tool.auto`, `experimental.permission.save`, `integration.connect`, `integration.use`, `mcp.use`, `skill.use`, `plugin.use`, `websearch.use`. 2.6.7 zusätzlich `experimental.server.pair` (seit 2.4.6). Probelauf 2.4.4: `experimental.server.pair` und eine erfundene Aktion verworfen, die übrigen sechs Statements wirksam | [OC4 policy.ts L22-33](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/schema/src/config/policy.ts#L22-L33), [OC6 policy.ts L24-36](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/schema/src/config/policy.ts#L24-L36), [OC6 enterprise.mdx L652-666](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/enterprise.mdx#L652-L666) | 95 % (belegt) |
| `provider.use` | Ressource = Anbieter-ID (Schlüssel unter `providers`). Probelauf: `*` deny, `firmengateway` allow, `opencode models` listet nur `firmengateway/standard` | [OC4 policy.ts L9](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/schema/src/config/policy.ts#L9) | 95 % (belegt) |
| `plugin.use` | 2.4.4: Ressource = Ziel wie geschrieben, bei npm ohne `@version`; absoluter Pfad bei lokalen Plugins. 2.6.7: Pfad zusätzlich mit `path.resolve` normalisiert, npm nach installiertem Paketnamen, Git/URL nur exakt oder `*`. Ein `*`-deny sperrt auch alle npm-Plugins der Nutzer; eingebaute Plugins laufen nicht über diese Prüfung | [OC4 module.ts L45-56](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/plugin/module.ts#L45-L56), [OC6 module.ts L50-77](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/plugin/module.ts#L50-L77), [OC6 policies.mdx L195-221](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/policies.mdx#L195-L221) | 90 % |
| `tool.use`-Ressource | `<aktion>:<wert>` gegen **jede** Ressource der Permission-Prüfung; erstes passendes `deny` gewinnt. Aktionen: `shell`, `read`, `edit` (gilt für `edit`, `write` **und** `patch`), `external_directory`, MCP-Werkzeugname | [OC4 managed-policy.ts L53-65](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/managed-policy.ts#L53-L65), [OC4 tool/plugin/write.ts L50-52](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/tool/plugin/write.ts#L50-L52), [OC4 patch.ts L202](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/tool/plugin/patch.ts#L202) | 90 % |
| (a) Platzhalter | Ganzer Wert, `*` → `.*`, `?` → `.`, Regex mit Flag `s`: `*` geht über `/` und Zeilenumbrüche. Muster mit Endung ` *` passt auch ohne Argumente. Backslash wird zu `/`. Groß/klein nur unter Windows egal. Beide Versionen identisch | [OC4 util/wildcard.ts L4-15](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/util/wildcard.ts#L4-L15), [OC6 gleiche Datei](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/util/wildcard.ts#L4-L15) | 95 % |
| (a) Pfad bei read/edit/write | Innerhalb Arbeitsordner oder Worktree **relativ** zu dem Ordner, in dem der Pfad geschrieben wurde (`.env`, `sub/.env`), außerhalb **absolut**. Darum decken `read:*.env` und `read:*/.env` beide Fälle; `*.env` allein trifft `.env`, `a/.env` und `/x/.env`, aber nicht `.env.local` (dafür `*.env.*`) | [OC4 file-access.ts L276-299](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/file-access.ts#L276-L299) | 85 % |
| (a) Shell | Je vom Scanner zerlegtem Teilbefehl eine Ressource: der **Rohtext** des Teilbefehls (`input.slice(...).trimEnd()`), nicht normalisiert. `git  push --force` (zwei Leerzeichen) trifft `git push *` nicht. Unlesbarer Befehl: Ressource ist der ganze Text; ist ein Shell-`deny` gesetzt, scheitert er | [OC4 shell/permissions.ts L28-62](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/shell/permissions.ts#L28-L62), [OC4 shell/scan.ts L1920-1928](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/shell/scan.ts#L1920-L1928) | 80 % |
| Eigener Anbieter | Schlüssel `providers` (V1: `provider`), je ID `name`, `env` (Array von Variablennamen), `package` (nicht `npm`): `"@opencode/ai/providers/openai-compatible"`, `settings.baseURL` (nicht `options`), `models` als Objekt (Schlüssel = Modell-ID, optional `modelID` für den Upstream-Namen). Gleich in 2.4.4 und 2.6.7; 2.6.7 kennt zusätzlich `discovery` | [OC4 schema/src/config/provider.ts L113-122](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/schema/src/config/provider.ts#L113-L122), [OC4 providers.mdx L80-118, L634-655](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/services/site/src/docs/content/providers.mdx#L80-L118), [OC6 providers.mdx L94, L937](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/providers.mdx#L937) | 95 % (Probelauf: Modell erscheint) |
| Eingebaute ID `litellm` | Nicht in 2.4.4 (kein Treffer in `packages/core`, `schema`), ab 2.6.0 (`plugin/provider/litellm.ts`, Doku). Für 2.4.4 bleibt der eigene Anbieter | [OC6 plugin/provider/litellm.ts](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/plugin/provider/litellm.ts), [OC6 providers.mdx L1007-1030](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/services/site/src/docs/content/providers.mdx#L1007-L1030) | 90 % |
| (b) Schlüssel aus Datei oder Umgebung | `{env:NAME}` und `{file:pfad}` in jedem String; `~/` = `os.homedir()` des OpenCode-Prozesses, relativ = zum Ordner der Konfigdatei; fehlt Datei oder Variable: leerer String mit Warnung. Gilt für jede Datei über `loadFile`, auch `/etc/opencode/opencode.json` (`loadDirectory`). Doku-Beispiel `settings.apiKey`. Probelauf: `"apiKey": "{file:~/.config/ki-gateway/schluessel}"` aufgelöst, `debug config` zeigt `***` | [OC4 config/variable.ts L27-92](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/config/variable.ts#L27-L92), [OC4 config.ts L196-203, L305, L344](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/config.ts#L196-L203), [OC4 config.mdx L565-611](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/services/site/src/docs/content/config.mdx#L565-L611) | 90 % (ob `openai-compatible` `settings.apiKey` liest: aus Doku-Beispielen für andere Pakete geschlossen, 80 %) |
| (e) Modell festlegen | `"model": "<anbieter>/<modell>"` (oder `{providerID, model}`) ist der Standard, „when no session or agent model is selected"; der Nutzer kann umwählen. Beschränken nur über `provider.use` plus Gateway | [OC4 schema/src/config.ts L33-35](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/schema/src/config.ts#L33-L35), [OC4 schema/src/config/model.ts L18-30](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/schema/src/config/model.ts#L18-L30) | 90 % (Probelauf: `debug config` zeigt `model`) |

### Testschalter, Selbsttest, Unterschiede

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Systemordner verschieben? | Nein. Linux fest `/etc/opencode`. `Config.Options.system` (Boolean oder Pfad) gibt es, gesetzt wird es aber nur programmatisch; der CLI-Serverprozess reicht nur `OPENCODE_CONFIG_DIR`, `OPENCODE_CONFIG`, `OPENCODE_CONFIG_CONTENT`, `OPENCODE_(CONFIG_PROJECT\|DISABLE_PROJECT_CONFIG)` durch. `OPENCODE_TEST_HOME` verschiebt nur das Heim | [OC4 config/discovery.ts L29-33, L74-78](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/config/discovery.ts#L29-L33), [OC4 config.ts L77-87](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/config.ts#L77-L87), [OC4 cli/src/server-process.ts L120-135](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/cli/src/server-process.ts#L120-L135), [OC4 util/src/global.ts L17](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/util/src/global.ts#L17) | 90 % |
| Ersatz im Test | Inhalt prüfen ohne root: dieselbe Datei als `OPENCODE_CONFIG` laden (Probelauf). Vorrang der verwalteten Ebene prüfen: Docker mit `-v …:/etc/opencode:ro` | Probelauf | 85 % |
| Windows-Unterschied | 2.4.4 nimmt `%ProgramData%` aus der Umgebung (vom Nutzer setzbar), 2.6.7 bewusst nicht mehr („managed policy must not follow it") | [OC4 discovery.ts L31](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/core/src/config/discovery.ts#L31), [OC6 discovery.ts L31-40](https://github.com/anomalyco/opencode/blob/e78283a2217c8c7501c5b45a4687ab1781f8e8c2/packages/core/src/config/discovery.ts#L31-L40) | 90 % |
| `opencode debug config` | „List configuration sources": JSON-Array der Einträge (`directory` und `document` mit `path` und normalisiertem `info`), inklusive `policies`, `plugins`, `providers`, `model`; Geheimnisse als `***`; verworfene Statements fehlen, stehen als WARN im Log (`--print-logs`). `--standalone` startet einen eigenen Server. Ob Plugins wirklich laden, zeigt nur das Log („loading plugin", „failed to load plugin"); `opencode plugin list` zeigt lokale Ordner-Plugins nicht | Probelauf 2.4.4 | 90 % (belegt) |

## 2. Codex

### `requirements.toml` je Version

| Feld | 0.171.0 | 0.180.0 | Quelle | Sicherheit |
|---|---|---|---|---|
| `[hooks]` mit `managed_dir`, `windows_managed_dir`, Ereignistabellen daneben (flatten) | ja | ja | [CX1 config/src/hook_config.rs L41-46](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/config/src/hook_config.rs#L41-L46) | 95 % (belegt) |
| Ereignisnamen | `PreToolUse`, `PermissionRequest`, `PostToolUse`, `PreModelRequest`, … in PascalCase (`serde rename`) | gleich | [CX1 protocol/src/hooks.rs L8-38](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/protocol/src/hooks.rs#L8-L38) | 95 % |
| Gruppe | `[[hooks.PreToolUse]]` mit `matcher` (optional), darunter `[[hooks.PreToolUse.hooks]]` | gleich | [CX1 hooks.rs L141-147](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/protocol/src/hooks.rs#L141-L147) | 95 % (belegt) |
| Handler `type = "command"` | `command`, `commandWindows` (Alias `command_windows`), `timeout` (Sekunden), `async`, `statusMessage`, `additionalContextLimit`; camelCase | dazu `onFailure` (`"continue"`/`"block"`, ab 0.173.0) und `includeWorkspaceRoots` (ab 0.178.0) | [CX1 hooks.rs L150-171](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/protocol/src/hooks.rs#L150-L171), [CX8 hooks.rs L155-180, L234-240](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/protocol/src/hooks.rs#L155-L180) | 95 % |
| Unbekanntes Feld (z. B. `onFailure` in 0.171.0) | still ignoriert, kein `deny_unknown_fields`; Probelauf: Datei geladen, `onFailure` fehlt in `configRequirements/read` | — | Probelauf 0.171.0 | 95 % (belegt) |
| Ausführung | `command` läuft über die Shell mit `-lc` (Login-Shell) | gleich | [CX1 hooks/src/engine/command_runner.rs L450-463](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/hooks/src/engine/command_runner.rs#L450-L463) | 80 % |
| `managed_dir` | nur Herkunftsangabe der verwalteten Hooks; fehlt es oder ist es relativ, gilt der Pfad der `requirements.toml`. Kein Zwang, dass `command` dort liegt | gleich | [CX1 hooks/src/engine/discovery.rs L349-360](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/hooks/src/engine/discovery.rs#L349-L360) | 80 % |
| `allow_managed_hooks_only` | ja | ja | [CX1 config_requirements.rs L1220](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/config/src/config_requirements.rs#L1220) | 95 % (belegt) |
| `[features] hooks = true` | ja (`hooks` stabil, Standard an) | ja | [CX1 config_requirements.rs L1021-1024](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/config/src/config_requirements.rs#L1021-L1024), [CX1 features/src/lib.rs L1549-1554](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/features/src/lib.rs#L1549-L1554) | 95 % (belegt) |
| `model_provider`, `[model_providers.<id>]` | ja | ja | [CX1 config_requirements.rs L1206-1209](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/config/src/config_requirements.rs#L1206-L1209) | 95 % (belegt) |
| `allowed_model_providers` | **nein**, still ignoriert | ja (ab 0.176.0) | [CX8 config_requirements.rs L1349-1354](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/config/src/config_requirements.rs#L1349-L1354); Tags per `raw.githubusercontent.com` geprüft | 95 % (belegt) |
| `gateway` | nein | ja (ab 0.175.0) | [CX8 config_requirements.rs L1334](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/config/src/config_requirements.rs#L1334) | 90 % |
| Ungültiger Wert | Codex startet nicht: `Error: failed to parse requirements layer /etc/codex/requirements.toml: unknown variant ...` (Probelauf mit `decision = "verboten"`) | vermutlich gleich | Probelauf 0.171.0 | 90 % |

### Anbieter

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Felder `ModelProviderInfo` | `name`, `base_url`, `env_key`, `env_key_instructions`, `experimental_bearer_token`, `auth`, `wire_api`, `query_params`, `http_headers`, `env_http_headers`, `request_max_retries`, `stream_max_retries`, `stream_idle_timeout_ms`, `websocket_connect_timeout_ms`, `requires_openai_auth`, `supports_websockets`, `capabilities`, … 0.180.0 zusätzlich `usage_url`. Pflicht laut Serde: nichts (`name` Standard leer); sinnvoll `name`, `base_url`, Schlüsselquelle | [CX1 model-provider-info/src/lib.rs L149-238](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/model-provider-info/src/lib.rs#L149-L238) | 90 % (Probelauf zeigt alle Felder) |
| `wire_api` | Nur `"responses"` (Standard). `"chat"` ist ein Ladefehler mit Hinweis auf Discussion #7782 | [CX1 lib.rs L112, L119-146](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/model-provider-info/src/lib.rs#L119-L146), [CX8 lib.rs L122-145](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/model-provider-info/src/lib.rs#L122-L145) | 95 % |
| (b) Schlüssel per Befehl | `[model_providers.<id>.auth]` mit `command`, `args`, `timeout_ms` (Standard ungeprüft), `refresh_interval_ms` (Probelauf: 300000), `cwd` (Probelauf: `/`). Schon in 0.171.0. Nicht kombinierbar mit `env_key`, `experimental_bearer_token`, `requires_openai_auth` | [CX1 protocol/src/config_types.rs L570-591](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/protocol/src/config_types.rs#L570-L591), [CX1 lib.rs L414-440](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/model-provider-info/src/lib.rs#L414-L440) | 85 % (Laden belegt, Abruf des Tokens nicht) |
| (d) Modell festlegen | `[models.new_thread]` mit `model`, `model_reasoning_effort`, `service_tier`: Vorgabe für neue Threads (in der TUI angewandt), keine Sperre. Ohne sie schickt Codex seinen Standardnamen; das Gateway muss den Namen ohnehin selbst abbilden | [CX1 config_requirements.rs L1347-1364](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/config/src/config_requirements.rs#L1347-L1364), [CX1 tui/src/app_server_session.rs L1041-1044](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/tui/src/app_server_session.rs#L1041-L1044), [CX8 config_requirements.rs L1508-1525](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/config/src/config_requirements.rs#L1508-L1525) | 80 % (ob `codex exec` sie anwendet: offen) |

### (c) `rules` und `deny_read`

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| `[rules] prefix_rules` | Array von Tabellen: `pattern` (Array von `{ token = "..." }` oder `{ any_of = [...] }`), `decision` (`prompt`, `prompt-user`, `forbidden`, kebab-case; `allow` ist in requirements.toml ein Ladefehler, Nachtrag 27.12.2026 aus `requirements_exec_policy.rs` L85-86), `justification` (nicht leer), `canonical_matching` (Bool). Leeres `prefix_rules` ist ein Fehler. 0.171.0 und 0.180.0 gleich | [CX1 config/src/requirements_exec_policy.rs L15-70](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/config/src/requirements_exec_policy.rs#L15-L70) | 95 % (Probelauf: geparst; falscher `decision` lässt Codex nicht starten) |
| `[permissions.filesystem] deny_read` | Liste von Pfaden oder Glob-Mustern (`**`, `*`), relativ zum Ordner der `requirements.toml`, `~/` = Heim. Ab 0.171.0 | [CX1 config_requirements.rs L713-725](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/config/src/config_requirements.rs#L713-L725), [CX1 core/src/config/config_loader_tests.rs L1672-1745](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/core/src/config/config_loader_tests.rs#L1672-L1745) | 85 % (Laden belegt; Wirkung braucht den Sandkasten, offen) |

### PreToolUse-Eingabe und Matcher

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Shell | Modell ruft `exec_command` mit `{"cmd": "..."}` (Unified Exec, stabil, Standard an). Hook bekommt `tool_name = "Bash"` und `tool_input = {"command": "<cmd>"}`. `exec_command` ist **kein** Matcher-Alias von `Bash` | [CX1 core/src/tools/hook_names.rs L53-56](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/core/src/tools/hook_names.rs#L53-L56), [CX1 handlers/unified_exec/exec_command.rs L339-340](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/core/src/tools/handlers/unified_exec/exec_command.rs#L339-L340), [CX8 exec_command.rs L424](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/core/src/tools/handlers/unified_exec/exec_command.rs#L424), [CX1 handlers/unified_exec.rs L67-68](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/core/src/tools/handlers/unified_exec.rs#L67-L68) | 95 % |
| `apply_patch` | `tool_name = "apply_patch"`, `tool_input = {"command": "<Patchtext>"}`; Matcher-Aliase `Write`, `Edit` | [CX1 hook_names.rs L28-39](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/core/src/tools/hook_names.rs#L28-L39), [CX1 handlers/apply_patch.rs L370-373](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/core/src/tools/handlers/apply_patch.rs#L370-L373) | 95 % |
| Matcher-Semantik | Leer oder `*`: alles. Nur `[A-Za-z0-9_\|]`: exakter Vergleich je `\|`-Teil. Sonst Regex (`regex::Regex::is_match`, also Teiltreffer ohne Anker). Geprüft gegen den Namen und die Aliase | [CX1 hooks/src/engine/matcher.rs L11-40](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/hooks/src/engine/matcher.rs#L11-L40) | 90 % |
| Sperre | Exit 2 mit nicht leerem stderr sperrt (wie Vorarbeit), auch in 0.171.0 | [CX1 hooks/src/events/pre_tool_use.rs L268-280](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/hooks/src/events/pre_tool_use.rs#L268-L280) | 95 % |

### Testschalter und Selbsttest

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Systemdatei verschieben? | Nein. Linux fest `/etc/codex/requirements.toml`; `LoaderOverrides.system_requirements_path` wird nur in Tests und Fixtures gesetzt (`without_managed_config_for_tests`). Keine Umgebungsvariable (Suche nach `CODEX_*REQUIRE*`, `CODEX_MANAGED*`: nur Paketmanager-Kennungen) | [CX1 config/src/loader/mod.rs L774-790](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/config/src/loader/mod.rs#L774-L790), [CX1 config/src/state.rs L44-90](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/config/src/state.rs#L44-L90), [CX8 loader/mod.rs L877-892](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/config/src/loader/mod.rs#L877-L892) | 90 % |
| Weg im Test | Docker, Binär und Ordner nur lesend eingebunden: `docker run --rm --network none -v <codex>:/codex:ro -v <etc>:/etc/codex:ro -e CODEX_HOME=/tmp/ch python:3.11-slim …` (Probelauf) | Probelauf | 95 % (belegt) |
| Wirksame Requirements | `codex debug` kennt nur `models`, `app-server`, `prompt-input`. Ohne Modell: `codex app-server` (stdio), `initialize`, `initialized`, dann `configRequirements/read` liefert alles als JSON (camelCase), `config/read` den wirksamen `model_provider`. `codex doctor --json` zeigt Anbieter und Warnungen, prüft aber auch Netz | [CX1 app-server-protocol/src/protocol/common.rs L1606](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/app-server-protocol/src/protocol/common.rs#L1606), [CX1 cli/src/doctor.rs L1122-1165](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/cli/src/doctor.rs#L1122-L1165), Probelauf | 90 % |
| `rules`, `permissions` in der Ausgabe | Fehlen in `configRequirements/read` (0.171.0); nur Ladefehler zeigen, dass sie gelesen wurden | Probelauf | 80 % |

## 3. Attrappen-Anbieter (für den späteren Lauf)

### Codex, Responses-API (`POST {base_url}/responses`, SSE)

Belegt durch die Test-Helfer und einen echten Hook-Test des Herstellers, der genau diese Folge mit
`exec_command` und Matcher `^Bash$` fährt:
[CX1 core/tests/common/responses.rs L799-837, L1017-1027](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/core/tests/common/responses.rs#L799-L837),
[CX1 core/tests/suite/hooks.rs L2129-2165](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/core/tests/suite/hooks.rs#L2129-L2165),
Parser [CX1 codex-api/src/sse/responses.rs L411-417, L462-476](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/codex-api/src/sse/responses.rs#L411-L476).
`arguments` ist ein JSON-**String**. Sicherheit 90 %.

Erste Antwort (Funktionsaufruf):

```text
event: response.created
data: {"type":"response.created","response":{"id":"resp-1"}}

event: response.output_item.done
data: {"type":"response.output_item.done","item":{"type":"function_call","call_id":"call-1","name":"exec_command","arguments":"{\"cmd\":\"git push --force\"}"}}

event: response.completed
data: {"type":"response.completed","response":{"id":"resp-1","usage":{"input_tokens":0,"input_tokens_details":null,"output_tokens":0,"output_tokens_details":null,"total_tokens":0}}}

```

Zweite Antwort (nach dem Werkzeugergebnis, beendet den Zug):

```text
event: response.created
data: {"type":"response.created","response":{"id":"resp-2"}}

event: response.output_item.done
data: {"type":"response.output_item.done","item":{"type":"message","role":"assistant","content":[{"type":"output_text","text":"fertig"}]}}

event: response.completed
data: {"type":"response.completed","response":{"id":"resp-2","usage":{"input_tokens":0,"input_tokens_details":null,"output_tokens":0,"output_tokens_details":null,"total_tokens":0}}}

```

Offen: ob Codex mit eigenem Anbieter vorher `GET {base_url}/models` abfragt und wie es auf 404 reagiert.

### OpenCode, Chat Completions (`POST {baseURL}/chat/completions`, SSE)

Aus dem Parser
[OC4 packages/ai/src/protocols/openai-chat.ts L41, L298-350, L1216-1300, L1330-1337](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/ai/src/protocols/openai-chat.ts#L298-L350):
`tool_calls[].index`, `id`, `function.name`, `function.arguments` (Teilstrings werden verkettet), ein
`finish_reason` ist Pflicht („stream ended without finish_reason"), `[DONE]` beendet. OpenCode schickt
`stream_options.include_usage`. Werkzeugname ist der OpenCode-Name (`shell`), Eingabe wie im Werkzeugschema.
Eigene Modelle haben standardmäßig `tools: true`
([OC4 schema/src/model.ts L94](https://github.com/anomalyco/opencode/blob/5b84793faccfc258d866080ae3d9bdc3586c6ae9/packages/schema/src/model.ts#L94)).
Sicherheit 80 % (nicht gegen den Client gelaufen).

```text
data: {"id":"c1","object":"chat.completion.chunk","choices":[{"index":0,"delta":{"role":"assistant","tool_calls":[{"index":0,"id":"call_1","type":"function","function":{"name":"shell","arguments":""}}]},"finish_reason":null}]}

data: {"id":"c1","object":"chat.completion.chunk","choices":[{"index":0,"delta":{"tool_calls":[{"index":0,"function":{"arguments":"{\"command\":\"git push --force\"}"}}]},"finish_reason":null}]}

data: {"id":"c1","object":"chat.completion.chunk","choices":[{"index":0,"delta":{},"finish_reason":"tool_calls"}]}

data: {"id":"c1","object":"chat.completion.chunk","choices":[],"usage":{"prompt_tokens":1,"completion_tokens":1,"total_tokens":2}}

data: [DONE]

```

Die zweite Antwort trägt `delta.content` und `finish_reason: "stop"`.

## Unterschiede lokal gegen stabil

| Werkzeug | lokal | stabil | Folge |
|---|---|---|---|
| OpenCode | 2.4.4: kein `experimental.server.pair`, keine Anbieter-ID `litellm`, kein `discovery`; `plugin.use` vergleicht Pfad ohne `path.resolve`; Windows-Systemordner folgt `%ProgramData%` | 2.6.7: alles vorhanden, Windows-Pfad gehärtet | Compiler nutzt den eigenen OpenAI-kompatiblen Anbieter, schreibt Pfade normalisiert; `experimental.server.pair` darf drinstehen (2.4.4 verwirft es mit Warnung) |
| Codex | 0.171.0: kein `onFailure` (still ignoriert), kein `allowed_model_providers` (still ignoriert), kein `gateway`, kein `includeWorkspaceRoots` | 0.180.0: alles vorhanden | Unter 0.173.0 ist der Hook **fail-open** bei Absturz oder Zeitüberschreitung; unter 0.176.0 fehlt die Anbieter-Liste, es bleibt `model_provider` (fest) plus `model_providers`. Mindestversion für „erzwungen": 0.176.0, besser 0.180.0 pinnen |

## Folgen für den Compiler

- OpenCode-Plugin als Ordner `/etc/opencode/leitplanken/` mit `index.js` (reines Objekt, kein Import von
  `@opencode/plugin`), nicht unter `/etc/opencode/plugins/`; in `plugins` mit absolutem Pfad nennen,
  `plugin.use` `*` deny plus Freigabe genau dieses Pfads.
- Policies: unbekannte oder neuere Aktionen schaden älteren Clients nicht; Selbsttest liest `opencode debug config`
  und das WARN-Log und vergleicht die Zahl der Statements.
- `tool.use` für Dateien immer paarweise relativ und absolut erzeugen (`read:*.env`, `read:*.env.*`), `edit:` deckt
  `write` und `patch` mit; Shell-Muster treffen nur den Rohtext des Teilbefehls, darum bleibt der Kern im Plugin
  die eigentliche Prüfung.
- Codex: Matcher `^(Bash|apply_patch)$` (Regex) oder `Bash|apply_patch` (exakt); `exec_command` im Matcher ist
  wirkungslos. Adapter liest `tool_input.command` in beiden Fällen.
- Codex-Mindestversion im Regelpaket festschreiben und im Selbsttest prüfen (`codex --version`), weil 0.171.0 die
  Datei ohne Fehler lädt und `onFailure` und `allowed_model_providers` still verliert.
- Tests der Systempfade nur in Docker (`--network none`, `/etc/...` nur lesend), Abfrage per
  `configRequirements/read`; kein Schalter in den Werkzeugen.

### `/etc/opencode/opencode.json` (gültig für 2.4.4 und 2.6.7)

In 2.4.4 im Probelauf als `OPENCODE_CONFIG` geladen (Pfade dort auf den Testordner umgeschrieben): alle Statements
bis auf `experimental.server.pair` wirksam, Plugin geladen, nur `firmengateway/standard` im Katalog.

```json
{
  "$schema": "https://opencode.ai/config.json",
  "model": "firmengateway/standard",
  "plugins": ["/etc/opencode/leitplanken"],
  "providers": {
    "firmengateway": {
      "name": "Firmen-Gateway",
      "package": "@opencode/ai/providers/openai-compatible",
      "settings": {
        "baseURL": "https://ki-gateway.firma.example/v1",
        "apiKey": "{file:~/.config/ki-gateway/schluessel}"
      },
      "models": {
        "standard": { "name": "Standard" }
      }
    }
  },
  "policies": [
    { "action": "provider.use", "resource": "*", "effect": "deny" },
    { "action": "provider.use", "resource": "firmengateway", "effect": "allow" },
    { "action": "plugin.use", "resource": "*", "effect": "deny" },
    { "action": "plugin.use", "resource": "/etc/opencode/leitplanken", "effect": "allow" },
    { "action": "tool.use", "resource": "read:*.env", "effect": "deny" },
    { "action": "tool.use", "resource": "read:*.env.*", "effect": "deny" },
    { "action": "tool.use", "resource": "edit:*.env", "effect": "deny" },
    { "action": "tool.use", "resource": "edit:*.env.*", "effect": "deny" },
    { "action": "tool.use", "resource": "shell:git push *--force*", "effect": "deny" },
    { "action": "tool.use", "resource": "shell:git push *-f*", "effect": "deny" },
    { "action": "tool.use", "resource": "shell:git push *+*", "effect": "deny" },
    { "action": "experimental.server.pair", "resource": "*", "effect": "deny" }
  ]
}
```

Statt `apiKey` geht auch `"env": ["KI_GATEWAY_SCHLUESSEL"]` am Anbieter. `shell:git push *-f*` trifft auch
`--follow-tags`; der Compiler muss hier zwischen Netz (grob) und Kern (genau) abwägen.

### `/etc/opencode/leitplanken/index.js` (Skelett)

Im Probelauf 2.4.4 geladen, `setup` lief. Fail-closed liegt im Adapter: jeder Fehler beim Aufruf wirft.

```js
// Leitplanken-Adapter für OpenCode 2.x (Plugin V2, Promise-Form, ohne Import von @opencode/plugin)
import { spawnSync } from "node:child_process"

const KERN = ["python3", "/etc/opencode/leitplanken/kern.py"]

export default {
  id: "mentor-leitplanken",
  async setup(ctx) {
    await ctx.tool.hook("execute.before", (event) => {
      const input = event.input ?? {}
      let anfrage
      if (event.tool === "shell") anfrage = { werkzeug: "Bash", befehl: String(input.command ?? "") }
      else if (event.tool === "read") anfrage = { werkzeug: "Read", pfad: String(input.path ?? "") }
      else if (event.tool === "edit") anfrage = { werkzeug: "Edit", pfad: String(input.path ?? "") }
      else if (event.tool === "write") anfrage = { werkzeug: "Write", pfad: String(input.path ?? "") }
      else return
      const r = spawnSync(KERN[0], KERN.slice(1), { input: JSON.stringify(anfrage), encoding: "utf8", timeout: 10000 })
      if (r.error || r.status === null) throw new Error("Leitplanken: Prüfung nicht möglich, Aufruf gesperrt")
      if (r.status === 0) return
      throw new Error((r.stderr || "").trim() || "Leitplanken: gesperrt")
    })
  },
}
```

Offen: `patch` (`patchText`) und MCP-Werkzeuge sind im Skelett durchgelassen; `spawnSync` blockiert die
Ereignisschleife des Servers für die Dauer der Prüfung (asynchrones `Bun.spawn` wäre schonender).

### `/etc/codex/requirements.toml` (vollständig gültig ab 0.176.0, geladen von 0.171.0)

Von 0.171.0 im Probelauf ohne Fehler geladen (`onFailure` und `allowed_model_providers` dort still verworfen);
die übrigen Felder kamen in `configRequirements/read` an. Gegen 0.180.0 nur aus dem Quellcode geprüft.

```toml
# Erzeugt von mentor-skills/guardrails. Mindestversion Codex 0.176.0.
allowed_approval_policies = ["on-request", "untrusted"]
allowed_sandbox_modes = ["read-only", "workspace-write"]
allow_managed_hooks_only = true
model_provider = "firmengateway"
allowed_model_providers = ["firmengateway"]

[model_providers.firmengateway]
name = "Firmen-Gateway"
base_url = "https://ki-gateway.firma.example/v1"
wire_api = "responses"
env_key = "KI_GATEWAY_SCHLUESSEL"

[models.new_thread]
model = "standard"

[features]
hooks = true

[hooks]
managed_dir = "/etc/codex/leitplanken"

[[hooks.PreToolUse]]
matcher = "^(Bash|apply_patch)$"

[[hooks.PreToolUse.hooks]]
type = "command"
command = "python3 /etc/codex/leitplanken/kern.py"
timeout = 10
statusMessage = "Leitplanken prüfen"
onFailure = "block"

[rules]
prefix_rules = [
  { pattern = [{ token = "git" }, { token = "push" }, { any_of = ["--force", "-f", "--force-with-lease"] }], decision = "forbidden", justification = "Force-Push ist gesperrt" },
]

[permissions.filesystem]
deny_read = ["/home/*/.config/ki-gateway"]
```

Schlüssel aus Datei statt Umgebung (in 0.171.0 geladen, Abruf ungeprüft), ersetzt `env_key`:

```toml
[model_providers.firmengateway.auth]
command = "/bin/sh"
args = ["-c", "cat \"$HOME/.config/ki-gateway/schluessel\""]
timeout_ms = 5000
```

Hinweis zur Präfixregel: `prefix_rules` greift nur auf die Wortfolge am Anfang (`git push --force`), nicht auf
`git push origin main --force` (Vorarbeit); die genaue Prüfung bleibt beim Kern.

## Offen

- OpenCode: Ab welcher 2.x-Version Plugin V2 kam (spätestens 2.4.4); ob `openai-compatible` `settings.apiKey`
  liest (Doku zeigt es nur für andere Pakete); Projekt-`"-id"` gegen das verwaltete Plugin nicht getestet.
- Codex: `codex exec` und `[models.new_thread]`; Abruf `GET /models` beim eigenen Anbieter; Wirkung von
  `deny_read` ohne laufenden Sandkasten; Verhalten von 0.180.0 nur aus dem Code, das Binär lag nicht vor.
- Beide Attrappen-Folgen sind aus Parser und Hersteller-Tests abgeleitet, nicht gegen die Clients gelaufen.
