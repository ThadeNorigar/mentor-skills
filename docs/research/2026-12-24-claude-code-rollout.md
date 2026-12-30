# Recherche: Claude Code im Regelpaket (Schlüssel, Modell, Hook-Fehler, Sandbox)

**Stand:** 24.12.2026, Bead mentor-skills-q62.11. Doku gelesen von einem Hilfsagenten an
code.claude.com; jede Aussage unten mit Quelle. Danach im echten Lauf geprüft: Claude Code 2.1.319
(und 2.1.307 für `onFailure`) im Wegwerf-Container `python:3.11-slim` ohne Netz, mit der Attrappe
`tests/fixtures/leitplanken-agenten/attrappe.py` als Gateway (Messages-API von Anthropic), Paket aus
`guardrails/beispiele/nordlicht-gmbh/rules.yaml`. Test: `uv run pytest -m docker tests/test_adapter_docker.py`.

## Doku

| Frage | Befund | Quelle |
|---|---|---|
| `apiKeyHelper` | Shell-Befehlszeile, läuft über `/bin/sh`; die Ausgabe geht als `X-Api-Key` und als `Authorization: Bearer`. Scheitert der Befehl oder gibt nichts aus, scheitern Anfragen. Neu abgerufen nach fünf Minuten (`CLAUDE_CODE_API_KEY_HELPER_TTL_MS`) und bei 401/403 | https://code.claude.com/docs/en/settings-reference#apikeyhelper, https://code.claude.com/docs/en/authentication#credential-management |
| Modell | `ANTHROPIC_MODEL` gilt vor dem Schlüssel `model`; `ANTHROPIC_DEFAULT_HAIKU_MODEL`, `_SONNET_MODEL`, `_OPUS_MODEL` setzen die Aliase; `ANTHROPIC_SMALL_FAST_MODEL` ist veraltet | https://code.claude.com/docs/en/settings#settings-precedence, https://code.claude.com/docs/en/env-vars |
| Modelle beschränken | `availableModels` in verwalteten Einstellungen beschränkt `/model`, `--model` und `model` | https://code.claude.com/docs/en/settings-example#an-organizations-managed-settings |
| `allowedProviders` | ab 2.1.285, nur verwaltet; `customEndpoint` nur für genau die Adresse aus dem verwalteten `env` | https://code.claude.com/docs/en/settings-reference#allowedproviders |
| Hook-Fehler | Exit 2 sperrt; jeder andere Ausgang lässt durch, außer der Hook trägt `onFailure: "block"` | https://code.claude.com/docs/en/hooks |
| Sandbox | `sandbox.enabled`, `allowUnsandboxedCommands`, `failIfUnavailable`, `network.allowedDomains`, `network.allowManagedDomainsOnly` (nur verwaltet). Gilt für Bash, PowerShell und Monitor, nicht für Lese- und Schreibwerkzeuge, Hooks, MCP-Server; „Bash sandboxing isn't a security boundary“. Linux braucht bubblewrap und socat; WSL2 ja, WSL1 nein | https://code.claude.com/docs/en/settings-reference#sandbox-settings, https://code.claude.com/docs/en/sandboxing, https://code.claude.com/docs/en/sandbox-setup |
| Ort | `/etc/claude-code/managed-settings.json`, dazu `managed-settings.d/*.json`, zusammengeführt | https://code.claude.com/docs/en/managed-settings |
| Prüfen | `/status`, Zeile „Setting sources“ nennt „Enterprise managed settings“; `claude doctor` nennt abgelehnte Einträge | https://code.claude.com/docs/en/managed-settings |

Nicht in der Doku gefunden: ab welcher Version `onFailure` für Hooks gilt, ob verwaltete Einstellungen
`model` setzen können.

## Echter Lauf

| Fall | Ergebnis |
|---|---|
| Schlüssel | `apiKeyHelper` `tr -d '\r\n' < "$HOME/.config/ki-gateway/schluessel"`: jede Anfrage trägt den Schlüssel der Attrappe |
| Modell | Anfragen mit `claude-eu` (Modell der Grundklasse aus `ANTHROPIC_MODEL`) |
| `--model fremd-modell` | ohne `availableModels` kam `fremd-modell` am Gateway an; mit `availableModels` nur `claude-eu` |
| Force-Push | gesperrt mit der Meldung der Regel, Protokoll `claude-code`, `kein-force-push` |
| Hook ohne Python | ohne `onFailure` lief der Befehl (Exit 127, nicht sperrend, wie in q62.5); mit `onFailure: "block"` gesperrt in 2.1.307 und 2.1.319 („blocking because onFailure is "block"“) |
| `Read(**/.env)` | Lesen von `/root/projekt/app/.env` gesperrt („denied by your permission settings“), `env.md` lesbar |
| Stufe streng ohne bubblewrap | Claude Code startet nicht: „Sandbox required but unavailable: … bubblewrap“ |
| Selbsttest im Container | alle drei Agenten grün, `--live` sperrt in Claude Code, Codex und OpenCode; Paket ohne Python: Hook in allen drei rot |

## Offen

- Test-VM mit Ubuntu 24.04, auch Stufe streng (bubblewrap läuft, Claude Code startet): gelaufen am
  25.12.2026, grün; Sandbox für erlaubte Befehle und ihre Netzsperre ungeprüft. Beleg in
  `docs/research/2026-12-25-test-vm-selbsttest.md`.
- WSL2: gelaufen am 30.12.2026, Prüfungen für Laufwerke und Interop echt belegt
  (`docs/research/2026-12-30-wsl2-selbsttest.md`). WSL1 nur mit nachgebildeten `/proc`-Dateien.
- macOS und Windows: Orte aus der Doku, Hook- und Schlüssel-Befehl ungeprüft.
- `onFailure` vor 2.1.307 nicht geprüft; darum Mindestversion 2.1.307.
