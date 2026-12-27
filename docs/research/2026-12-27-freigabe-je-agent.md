# Freigabe je Agent: Wie Claude Code, Codex und OpenCode die Person fragen

Stand 27.12.2026, Ticket mentor-skills-q62.26, Entscheidung ADR 0018. Gelesen: Doku von Claude Code
(code.claude.com, hooks.md und permissions.md), Quelltext Codex 0.180.0 (Commit `cc8ab2ea`, Stichproben in 0.171.0
`ccf9be8c`) und OpenCode 2.4.4 (Commit `5b84793f`, Stichproben in 2.6.7 `e78283a2`). Belegt im echten Lauf mit
Attrappen-Modell (`uv run pytest -m docker tests/test_adapter_docker.py`): Claude Code 2.1.319, Codex 0.180.0,
OpenCode 2.4.4.

## Kurz

| Agent | Wie die Person gefragt wird | Ohne Person | Grenze |
|---|---|---|---|
| Claude Code | Hook gibt `permissionDecision: "ask"`, nur in den Modi `default`, `acceptEdits`, `plan` | `claude -p` lehnt die Frage selbst ab, das Modell liest den Grund. In `auto`, `dontAsk`, `bypassPermissions` und ohne Modus sperrt der Hook | Die Freigabe gilt je Dialog; im Firmenpaket zählen nur verwaltete Erlaubnisregeln (`allowManagedPermissionRulesOnly`) |
| Codex | Hook lässt einen einzelnen Befehl durch, die verwaltete Befehlsregel `prefix_rules` mit `decision = "prompt-user"` fragt | `codex exec` lehnt ab, `approval_policy = "never"` macht die Frage zur Sperre | Die Befehlsregel liest nur den Anfang des Befehls; jede andere Form sperrt der Hook mit Hinweis |
| OpenCode | Plugin fragt über `ctx.permission.assert` (Aktion `leitplanken`, `metadata.required`, ohne `save`) und setzt im Hook `evaluate` die Wirkung auf `ask` | `opencode run` lehnt ab, auch mit `--auto` | Ohne geladenes Plugin fragt die Pflichtfrage der Firma (`experimental.tool.auto`, nur Befehlsanfang); mit Plugin kommen bei diesen Befehlen zwei Fragen |

## Claude Code

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Format | `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": "..."}}` mit Exit 0; der Grund „can be shown to the user in the permission prompt“ | hooks.md, PreToolUse decision control | 90 %, im Lauf belegt |
| `claude -p` | „A call that would prompt you is denied there unless something approves it“; „Claude reads the reason in the tool result instead“ | permissions.md | belegt: Werkzeugergebnis enthält den Weg ohne Frage |
| Ja im Lauf | `--permission-prompt-tool` bekommt die Frage des Hooks; Ja lässt genau diesen Aufruf durch, der zweite gleiche Aufruf fragt neu | Lauf `loeschen-ja` (tests/fixtures/leitplanken-agenten/ja_mcp.py) | belegt |
| Auto-Modus | Doku: „ask“ geht normal an den Dialog. Gegen die Doku: K2SO-3sl7 (26.09.2026, Befehl lief ohne Dialog), Fehlerberichte 77212 (`bypassPermissions`) und 79356 (v2.1.215) | permissions.md; claudeissues.com 77212, 79356 | 60 %, darum sperrt der Hook dort |
| `dontAsk` | „Auto-denies every call that would otherwise prompt“ | permissions.md, Tabelle der Modi | 70 % |
| Unteragent | Hooks laufen auch dort (`agent_id`, `agent_type` in der Eingabe); der Dialog erreicht die Person | hooks.md, Subagents | 90 % |
| Kein Signal „niemand da“ | Weder Feld noch Umgebungsvariable dokumentiert; `permission_mode` ist das einzige Merkmal | hooks.md, Common input fields | 90 % |

## Codex

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Hook mit „ask“ | gelesen, aber als „unsupported permissionDecision:ask“ verworfen; ohne `onFailure = "block"` läuft der Befehl durch | `hooks/src/engine/output_parser.rs` L461-463, Test `unsupported_permission_decision_fails_open` in `hooks/src/events/pre_tool_use.rs` L614-643 | 95 % |
| Hook `PermissionRequest` | läuft nur, wenn Codex ohnehin fragt; kann keine Frage auslösen | `hooks/src/events/permission_request.rs` L1-14 | 90 % |
| `prompt-user` | „a fresh human decision, independent of the configured reviewer“; nur Approved, Denied, Abort, nichts gemerkt; nur in verwalteten Regeln | `execpolicy-rules/src/decision.rs` L7-19, `core/src/state/turn.rs` L160-170, `core/src/tools/approvals.rs` L836-899 | 90 % |
| `prompt` | fragt den eingestellten Prüfer (auch `auto_review`), „für die Sitzung erlauben“ möglich: keine Freigabe je Aufruf | `core/src/tools/sandboxing.rs` L80-124 | 90 % |
| `codex exec` | „command execution approval is not supported in exec mode“ | `exec/src/lib.rs` L2763 | belegt im Lauf `loeschen` |
| `approval_policy = "never"` | jede Regel mit Frage wird Sperre; Hook-Eingabe meldet dann `bypassPermissions`, sonst `default` | `core/src/exec_policy.rs` L225-247, `core/src/hook_runtime.rs` L1128-1136 | 90 % |
| `decision = "allow"` in requirements.toml | Ladefehler („not permitted in requirements.toml“) | `config/src/requirements_exec_policy.rs` L85-86 | 95 % |

## OpenCode

| Frage | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Fragen aus dem Plugin | `ctx.permission.assert({sessionID, agent, source, action, resources, save, metadata})`; fragt, wenn die Regeln auf `ask` auflösen; ein Nein wirft | `plugin/src/permission.ts`, `core/src/plugin/host.ts` L507-515, Doku `build/plugins/server.mdx` L738-765 | 85 %, im Lauf belegt |
| Hook `evaluate` | darf `effect` auf `allow`, `ask`, `deny` setzen; läuft nach den eingestellten Regeln, ein eingestelltes `deny` ruft ihn nicht | `core/src/permission.ts` L237-283, `server.mdx` L1750-1790 | 85 % |
| `opencode run` | beantwortet jede Frage selbst mit reject; `--auto` gibt frei, außer `metadata.required === true` | `cli/src/run/noninteractive.ts` L57-112 | belegt im Lauf `loeschen-auto` |
| Netz ohne Plugin | `experimental.tool.auto` mit `deny` auf `shell:<muster>` macht eine Pflichtfrage (`effect: ask`, `required`); eine Sperre in `tool.use` käme vor der Frage des Plugins | `core/src/managed-policy.ts` L55-80 | belegt im Lauf mit kaputtem Plugin |
| Einmal oder immer | „always“ speichert nur mit `save`; ohne `save` zeigt die Oberfläche nur once und reject | `core/src/permission.ts` L414-421, `tui/src/routes/session/permission.tsx` L232-239 | 85 % |

## Nicht belegt

- Das Ja der Person in Codex und OpenCode: Im Lauf ohne Oberfläche gibt es niemanden, der Ja sagt. Belegt ist, dass
  die Frage entsteht und ohne Person abgelehnt wird.
- Claude Code im Auto-Modus mit „ask“: nicht nachgestellt; der Hook gibt dort kein „ask“.
- Ob „nicht mehr fragen“ im echten Dialog von Claude Code ein späteres „ask“ des Hooks in derselben Sitzung
  überspringt. Im Firmenpaket zählen nur verwaltete Erlaubnisregeln; der Lauf mit `--permission-prompt-tool` fragt je
  Aufruf neu.
- Ob `execute.before` in OpenCode eine Zeitgrenze hat, solange die Person überlegt.
