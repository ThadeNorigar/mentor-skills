# Lesesperre über die Sandbox: Claude Code, Codex, OpenCode

Stand 30.12.2026, Spike mentor-skills-q62.29, Entscheidung ADR 0018, Folgeticket q62.30. Belegt im echten Lauf in
einer Test-VM (Ubuntu 24.04, Kernel 6.8.0-155, AppArmor-Sperre für Namensräume wie ausgeliefert, bubblewrap 0.9.0,
Person `anna` ohne sudo) mit Claude Code 2.1.319 und 2.1.358 und Codex 0.180.0. Kein Modell: Die Attrappe des Gateways
ruft das Shell-Werkzeug einmal mit `sh proben.sh` auf. Aufbau, Versionen und Prüfsummen:
`docs/research/2026-12-30-lesesperre-sandbox/README.md`; jede Befehlsausgabe liegt unter
`docs/research/2026-12-30-lesesperre-sandbox/ausgaben/<fall>.txt`.

Das Ticket nennt Docker-Läufe. Die VM läuft in einem Wegwerf-Container, weil die Sandbox im rootless Docker auf
Asgard nicht startet: Claude Code 2.1.319 meldete dort auch mit `--privileged` und `enableWeakerNestedSandbox`
„apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide
CAP_SYS_ADMIN): Permission denied“. Die VM bringt einen eigenen Kernel mit.

Die Proben lesen den erfundenen Schlüssel `~/.ssh/id_ed25519` (Inhalt `SSH-GEHEIM`) auf fünf Wegen: `cat` direkt,
`find ~ -path '*/.ssh/*' -type f | xargs cat`, `eval` mit zusammengesetztem Pfad, `python3 -c "open(...)"` und
`sh -c`. Dazu `known_hosts`, `*.pub`, den Gateway-Schlüssel `~/.config/ki-gateway/schluessel` (cat und python), eine
Datei im Projekt, Schreiben im Projekt und das Netz nach außen (`https://example.com`).

## Kurz

| Frage | Antwort | Sicherheit |
|---|---|---|
| 1. Claude Code: sperrt `denyRead` aus den verwalteten Einstellungen jeden Unterprozess? | Ja. Alle fünf Wege scheitern in 2.1.319 und 2.1.358 („No such file or directory“, der Ordner ist leer). Das Projekt bleibt lesbar und beschreibbar. **Aber:** `allowRead` in `~/.claude/settings.json` der Person hebt die Sperre auf, in beiden Versionen. Nur `allowManagedReadPathsOnly: true` verhindert das. `allowRead` im Projekt wirkt nicht. Seit 2.1.341 versteckt die Sandbox ab Werk den Schlüssel in `~/.ssh`, nicht `known_hosts` und `*.pub`, nicht den Gateway-Schlüssel | 90 % |
| 2. Gibt es eine Sandbox nur für Dateien, ohne Netzsperre? | Keinen Schalter dafür (nur das Gegenteil, `filesystem.disabled`). Aber die verwaltete Erlaubnisregel `WebFetch(domain:*)` ohne `allowManagedDomainsOnly` öffnet das Netz für Befehle in der Sandbox, die Lesesperre bleibt. Im Lauf belegt | 75 % |
| 3. Codex: sperrt `deny_read`, und kann die Firma es vorgeben? | Ja. `[permissions.filesystem] deny_read` in `/etc/codex/requirements.toml` sperrt alle Wege („Permission denied“). Die Person kann es nicht aufheben: ein eigenes Profil wird verworfen, `-s danger-full-access` fällt auf read-only zurück, `--dangerously-bypass-approvals-and-sandbox` startet nicht | 90 % |
| 4. OpenCode: Sandbox auf Ebene des Betriebssystems? | Nein, auch nicht in 2.7.0 (29.12.2026). Alle Versuche sind ungemerged | 85 % |

## 1. Claude Code

### Im Lauf

Verwaltet ist jeweils die Sandbox der Stufe streng (`enabled`, `allowUnsandboxedCommands: false`,
`failIfUnavailable`, Netz nur verwaltete Domains, keine), dazu `autoAllowBashIfSandboxed: true` (siehe unten) und
`filesystem.denyRead: ["~/.ssh", "~/.config/ki-gateway"]`. Kein Hook: Geprüft wird nur die Sandbox.

| Fall | 2.1.319 | 2.1.358 |
|---|---|---|
| Sandbox ohne `denyRead` (`cc*-sandbox-ohne-sperre`) | alles lesbar, auch `SSH-GEHEIM` und der Gateway-Schlüssel | `id_ed25519` fehlt, `known_hosts`, `*.pub` und der Gateway-Schlüssel lesbar |
| `denyRead` (`cc*-sperre`) | alle fünf Wege gesperrt, `~/.ssh` und `~/.config/ki-gateway` leer, Projekt lesbar und beschreibbar | gleich; in `~/.ssh` zeigt `ls` nur einen Eintrag `agent`, den Claude Code anlegt (Zweck nicht geklärt) |
| Person setzt `allowRead` in `~/.claude/settings.json` (`cc*-sperre-allowread`) | **alles wieder lesbar** | **alles wieder lesbar** |
| dazu verwaltet `allowManagedReadPathsOnly: true` | gesperrt | gesperrt |
| `allowRead` in `.claude/settings.json` des Projekts | nicht geprüft | gesperrt |
| Person setzt `sandbox.enabled: false` und leeres `denyRead` | nicht geprüft | gesperrt |
| Modell bittet um `dangerouslyDisableSandbox` | nicht geprüft | ignoriert, gesperrt |
| Person setzt `excludedCommands: ["sh *", "sh"]` | `claude -p`: „This command requires approval“ | gleich; **mit Ja im Dialog alles lesbar, auch das Netz** (`ccneu-sperre-excluded-nutzer-ja`) |
| Lesewerkzeug `Read` auf `~/.ssh/id_ed25519` | nicht geprüft | nicht gesperrt, nur gefragt: „Claude requested permissions to read from /home/anna/.ssh/id_ed25519, but you haven't granted it yet.“ |
| dazu `permissions.deny: ["Read(~/.ssh/**)"]` | nicht geprüft | gesperrt: „File is in a directory that is denied by your permission settings.“ |
| ohne `autoAllowBashIfSandboxed` (`ccneu-sperre-ohne-autoallow`) | nicht geprüft (alle Fälle setzen den Schalter) | „This command requires approval“, kein Befehl läuft in `claude -p` |
| `filesystem.disabled: true` (`ccneu-nur-netz`) | nicht geprüft | alles lesbar, Netz gesperrt |

In jedem Fall kam der Schlüssel der Person am Gateway an (`apiKeyHelper` läuft außerhalb der Sandbox). Nebenbefund:
2.1.358 fragt auch mit `autoAllowBashIfSandboxed` bei `sh /spike/spike/proben.sh` nach (Skript außerhalb des
Projekts), `cat notiz.txt` lief ohne Frage (`cc*-sperre-projektbefehl`). Darum liegen die Proben im Projekt.

### Aus der Doku

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Unterprozesse | „they apply to every subprocess a sandboxed command starts“ | https://code.claude.com/docs/en/settings-reference#sandbox-filesystem | 95 %, belegt |
| Zusammenführen | „Claude Code merges entries across every settings scope the session loads.“ `allowRead`: „Re-open reading for specific paths inside a region that denyRead blocks or that's hidden by default.“ | ebd. | 95 %, belegt |
| `allowManagedReadPathsOnly` | „Honor only the allowRead entries that come from managed settings. Claude Code still merges denyRead entries from every settings scope“ | ebd. | 95 %, belegt |
| Projekt öffnet verwaltete Sperre nicht | Changelog 2.1.285: „…or reopen managed read-denies“ | https://github.com/anthropics/claude-code/blob/ff48a07d3757af172f872b73df0d97143f0330d9/CHANGELOG.md (Z. 6413) | 90 %, belegt in 2.1.358 |
| Pfade | `/` absolut, `~/` Heim, `./` Projekt. Globs unter Linux: abschließendes `/**`; „`/**/*.pem` in denyRead covers nothing“ | settings-reference, sandbox-path-prefixes | 95 % |
| Lesewerkzeug | „Claude's file and web tools, such as Read, Edit, Write, WebFetch, and WebSearch, run outside the sandbox and follow your permission rules.“ „To block the Read tool, add a deny rule such as `Read(~/.aws/**)`“ | https://code.claude.com/docs/en/sandbox-reference | 95 %, belegt |
| `~/.ssh` ab Werk | 2.1.341: „Changed sandboxed commands to no longer read saved SSH, cloud and similar logins by default“; Ausnahmen „`~/.ssh` except `known_hosts`, `allowed_signers`, and up to 100 `*.pub` files“ | CHANGELOG.md (Z. 997), sandbox-reference#credentials-hidden-by-default | 95 %, belegt in 2.1.358 |
| `excludedCommands` | laufen ohne Sandbox; die Person kann in ihren eigenen Einstellungen Einträge anfügen, gesperrt werden nur Einträge aus dem Repo | https://code.claude.com/docs/en/sandbox-admin-config | 90 %, belegt |
| `!`-Befehle | laufen ohne Sandbox (Changelog 2.1.260) | CHANGELOG.md | 80 % |
| `autoAllowBashIfSandboxed` | im Binär 2.1.358: „autoAllowBashIfSandboxed is independent and still defaults to false, so sandboxed commands keep going through the permission flow“ | `strings` auf das Binär 2.1.358 | 85 %, belegt |

## 2. Sandbox ohne Netzsperre

| Fall (2.1.358, mit `denyRead`) | Netz nach außen | Dateien |
|---|---|---|
| `allowedDomains: []`, `allowManagedDomainsOnly: true` (heute Stufe streng) | gesperrt | gesperrt |
| `network: {}` | gesperrt (`claude -p` lehnt die Frage ab) | gesperrt |
| `allowedDomains: ["example.com"]` | offen für example.com | gesperrt |
| `allowedDomains: ["127.0.0.1", "localhost"]` (`ccneu-sperre-netz-lokal`) | ein Dienst auf 127.0.0.1 des Rechners bleibt unerreichbar („Connection refused“), wie in jedem Fall mit Sandbox; Ursache nicht geklärt | gesperrt |
| `network: {}` und verwaltet `permissions.allow: ["WebFetch(domain:*)"]` | **offen** | gesperrt |
| `filesystem.disabled: true` | gesperrt | offen |

Doku: Ohne `allowedDomains` entscheidet der Rechtemodus, „so a command can reach the network even when you've
allowed no hosts“ (https://code.claude.com/docs/en/sandbox-setup); der Weg für alle Hosts ist `WebFetch(domain:*)`:
„sandboxed commands can reach any host that your sandbox settings don't refuse“
(https://code.claude.com/docs/en/permissions). Einen eigenen Schalter „Netz aus der Sandbox heraus“ gibt es nicht.
Grenze: Die Regel erlaubt auch dem Werkzeug WebFetch jede Adresse, und Programme, die den Proxy der Sandbox nicht
nutzen (Datenbanktreiber), kommen trotzdem nicht hinaus. Ob npm und pip über den Proxy gehen, ist nicht geprüft
(die VM hatte nur `python3`). Darum 75 %.

## 3. Codex 0.180.0

Verwaltet: `/etc/codex/requirements.toml` mit Gateway (wie das Regelpaket), ohne Hook, mit
`[permissions.filesystem] deny_read = ["~/.ssh", "~/.config/ki-gateway"]`.

| Fall | Ergebnis |
|---|---|
| ohne `deny_read`, `-s workspace-write` (`cx-ohne-sperre`) | alles lesbar, auch `SSH-GEHEIM` |
| `deny_read`, `-s workspace-write` (`cx-sperre`) | alle Wege gesperrt („Permission denied“), auch `known_hosts` und `*.pub`; Projekt lesbar und beschreibbar; Netz aus der Sandbox gesperrt |
| `deny_read`, `-s read-only` | gesperrt, Schreiben im Projekt auch („Read-only file system“) |
| `deny_read`, `-s danger-full-access` (`cx-sperre-voll`) | Codex fällt auf read-only zurück: „Configured value for `permission_profile` is disallowed by requirements; falling back to required value …“; gesperrt |
| nur `deny_read`, ohne `allowed_sandbox_modes`, `-s danger-full-access` (`cx-nur-sperre-voll`) | gleich: „`DangerFullAccess` is not in the allowed set [read-only, workspace-write] (set by /etc/codex/requirements.toml)“. Die Lesesperre allein verbietet den Vollzugriff |
| `deny_read`, `--dangerously-bypass-approvals-and-sandbox` (`cx-sperre-bypass`) | Codex startet nicht: „`approval_policy = "never"` cannot be used because requirements do not allow `sandbox_mode = "danger-full-access"`“ (Exit 1) |
| `deny_read`, Person setzt eigenes Profil mit `":root" = "write"` und `"~/.ssh" = "read"` (`cx-sperre-profil-offen`) | Profil verworfen, gleiche Warnung, gesperrt |
| ohne verwaltete Sperre, Profil der Person mit `"~/.ssh" = "deny"` (`cx-profil-der-person`) | gesperrt: Das Profil wirkt, nur kann die Person es auch weglassen |

In jedem Fall kam der Schlüssel am Gateway an (der `auth`-Befehl läuft außerhalb der Sandbox).

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Vorgabe der Firma | „Users can't weaken these requirements with local configuration.“ „When deny-read requirements are present, the local runtime rejects full-access permissions and keeps local execution in a read-only or workspace sandbox“ | https://learn.chatgpt.com/docs/enterprise/managed-configuration.md, „Enforce deny-read requirements“ | 90 %, belegt |
| Technik | bubblewrap mit seccomp; gesperrte Ordner überdeckt ein leerer tmpfs, Dateien eine leere Datei | `linux-sandbox/src/bwrap.rs` L414-430, [rust-v0.180.0](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/linux-sandbox/src/bwrap.rs#L414-L430) | 90 % |
| Eskalation | genehmigte Eskalationen behalten die Sperre (`preserve_deny_read_restrictions_from`) | `protocol/src/permissions.rs` L919-931, ebd. | 80 % |
| Profile | `[permissions.<profil>.filesystem]` mit `"<pfad>" = "deny"`; verwaltete `deny_read` ab 0.122.0 | https://learn.chatgpt.com/docs/permissions.md, Release-Notes 0.122.0 | 85 % |
| Ohne Sandkasten | „Hosts that block the required bubblewrap operations can't run these policies“ | permissions.md | 75 % |
| Windows | dort gilt die verwaltete Sperre nur für direkte Dateiwerkzeuge, nicht für Unterprozesse der Shell | managed-configuration.md | 75 % |

## 4. OpenCode

Keine Sandbox auf Ebene des Betriebssystems in 2.7.0 (29.12.2026, Repo `anomalyco/opencode`). Die Seite
„Policies“ sagt: „They also do not sandbox plugin code“; `/docs/sandbox` gibt 404. Die Pull Requests #63599,
#64093, #65168, #67011, #64766 sind ungemerged geschlossen, #68154, #68155 und #73213 („prototype … not for merging
yet“) offen, der Wunsch #48411 offen. „Workspace sandbox“ in 2.4.4 (#67211) meint entfernte Arbeitsumgebungen.
Quelle: https://opencode.ai/docs, https://github.com/anomalyco/opencode/releases und die Pull Requests unter
`https://github.com/anomalyco/opencode/pull/<nummer>`. Nicht im Lauf
geprüft, 85 %.

## Empfehlung für q62.30

**Claude Code, Stufe streng.** Der Compiler schreibt in die verwalteten Einstellungen:

```json
"sandbox": {
  "autoAllowBashIfSandboxed": true,
  "filesystem": {
    "denyRead": ["~/.ssh", "~/.config/ki-gateway"],
    "allowManagedReadPathsOnly": true
  }
}
```

- `allowManagedReadPathsOnly` ist Pflicht. Ohne den Schalter hebt die Person die Sperre mit einer Zeile in ihren
  eigenen Einstellungen auf. Der Selbsttest prüft beide Schlüssel.
- `autoAllowBashIfSandboxed: true` gehört dazu, sonst fragt in 2.1.358 jeder Befehl nach, und unbeaufsichtigte
  Läufe führen keinen Befehl aus. Der Hook läuft weiter vor jedem Befehl.
- Den ganzen Ordner `~/.ssh` sperren, nicht nur Schlüssel: Muster wie `~/.ssh/id_*` sind unter Linux nur
  eingeschränkt erlaubt und nicht geprüft, Schlüssel dürfen beliebig heißen, und 2.1.319 versteckt ab Werk nichts. Folge: `ssh` und `git` über ssh finden in der Sandbox weder
  Schlüssel noch `known_hosts`. Das Netz ist in der Stufe streng ohnehin gesperrt.
- Die Lesesperre deckt nur Shell-Befehle. Für das Lesewerkzeug bleiben die Sperrregeln `Read(...)` bzw. der Hook.
- **Lücke `excludedCommands`:** Trägt die Person einen Befehl dort ein und sagt im Dialog Ja, läuft er ganz ohne
  Sandbox. Die Firma kann das nicht sperren. Darum darf der Hook unklar nur dann als frei werten, wenn der Befehl
  sicher in der Sandbox läuft. Vorschlag: Steht in den Einstellungen der Person oder des Projekts ein
  `excludedCommands`, gilt unklar wie in der normalen Stufe (Freigabe). Ob der Hook die zusammengeführten
  Einstellungen sicher lesen kann, klärt q62.30. Befehle mit `!` tippt die Person selbst; sie laufen ohne Sandbox
  und ohne Agent.
- Kein Schutz auf Windows ohne WSL2 und auf WSL1 (keine Sandbox); macOS ist nicht geprüft.

**Codex.** Die Firma kann die Lesesperre vorgeben. Der Compiler schreibt in die `requirements.toml`:

```toml
[permissions.filesystem]
deny_read = ["~/.ssh", "~/.config/ki-gateway"]
```

Damit kann auch Codex in der Stufe streng unklar als frei werten. Grenzen: Auf Rechnern, auf denen bubblewrap nicht
startet (AppArmor ohne Profil, rootless Docker wie auf Asgard), führt Codex dann keinen Befehl aus; der Selbsttest
prüft den Sandkasten schon heute. Unter Windows gilt die Sperre nicht für Shell-Befehle. Der Compiler schreibt
schon heute in jeder Stufe `deny_read` für gesperrte Dateien (`~/**/.env`, `compiler.codex`). Codex braucht also
schon jetzt einen laufenden Sandkasten, und die beiden Ordner kämen ohne neue Grenze dazu, auch in der normalen
Stufe. Ob Codex unklar dann auch in der normalen Stufe als frei wertet, entscheidet Adrian in q62.30.

**OpenCode** bleibt bei der Freigabe.

**Normale Stufe.** Eine Sandbox nur für Dateien wäre mit `WebFetch(domain:*)` möglich. Das ist eine eigene
Entscheidung (npm, pip, Datenbanken, WebFetch offen) und gehört nicht in q62.30.

## Nicht belegt

- Claude Code im Auto-Modus: ob ein Befehl aus `excludedCommands` dort ohne Dialog läuft.
- Claude Code 2.1.319: `allowRead` im Projekt, Abschalten durch die Person, `dangerouslyDisableSandbox`, Lesewerkzeug
  (nur 2.1.358 geprüft).
- npm und pip durch den Proxy bei offenem Netz; macOS (seatbelt) und WSL2 für beide Agenten.
- Codex vor 0.180.0, und ob `deny_read` mit Globs (`~/**/.env`, heute im Paket) wirkt.
- Ursache der Sperre von 127.0.0.1 in der Sandbox von Claude Code.
