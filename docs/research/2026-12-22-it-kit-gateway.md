# Recherche: IT-Kit für das Firmen-Gateway

**Stand:** 22.12.2026, für `mentor-skills-h9m.23`. Ergebnis: `docs/it-kit/firmen-gateway/`.
Alle Quellen am 22.12.2026 abgerufen.

## Frage

Gibt es ein fertiges Open-Source-Kit, das für die IT einer Firma drei Dinge bündelt: LiteLLM als
Gateway mit Schlüssel und Budget je Person, verwaltete Einstellungen für Claude Code mit
Sperrliste und eine Secret-Prüfung vor Commits? Und welche Schlüssel und Versionen gelten heute?

## Ergebnis

**Kein fertiges Kit** (Sicherheit etwa 80 %, ausgewertet wurden Namen und READMEs aus der
GitHub-Suche). Es gibt Teilstücke:

| Repo | Lizenz | Deckt ab | Fehlt |
|---|---|---|---|
| [anthropics/claude-code `examples/settings`](https://github.com/anthropics/claude-code/tree/main/examples/settings) | keine Open-Source-Lizenz („All rights reserved“) | Vorlagen streng, locker, Sandbox; MDM-Beispiele | Gateway, Secret-Prüfung |
| [aaron-mcallister/claude-code-governance](https://github.com/aaron-mcallister/claude-code-governance) | MIT | Vorlage für verwaltete Einstellungen, Guard-Hook, Tests | Gateway, Secret-Prüfung |
| [moghaddas/claude-code-settings-sync](https://github.com/moghaddas/claude-code-settings-sync) | MIT | Verteilung der verwalteten Einstellungen ohne MDM | Gateway, Secret-Prüfung |
| [jalcalaroot/aws-claude-code-governance](https://github.com/jalcalaroot/aws-claude-code-governance) | MIT-0 | Budget je Person über ein AWS-Gateway | LiteLLM; verwaltete Einstellungen erst geplant |
| [BerriAI/litellm `deploy/compose`](https://github.com/BerriAI/litellm/blob/main/litellm/deploy/compose/docker-compose.yml) | MIT | Compose mit Postgres | festes Tag (nutzt `main-stable`), alles außer dem Gateway |

Entscheidung: eigenes Kit in eigenen Worten, nichts übernommen. Die Vorlagen von Anthropic nur als
Verweis, weil ohne Open-Source-Lizenz.

## Fakten für das Kit

### Claude Code, verwaltete Einstellungen

- Orte: Linux und WSL `/etc/claude-code/managed-settings.json`, macOS
  `/Library/Application Support/ClaudeCode/managed-settings.json`, Windows
  `C:\Program Files\ClaudeCode\managed-settings.json`; MDM über `com.anthropic.claudecode` bzw.
  `HKLM\SOFTWARE\Policies\ClaudeCode` ([managed-settings](https://code.claude.com/docs/en/managed-settings)).
- `permissions.disableBypassPermissionsMode: "disable"`, `allowManagedHooksOnly`,
  `allowManagedPermissionRulesOnly` (nur verwaltet), `apiKeyHelper` (Ausgabe geht als
  `X-Api-Key` und `Authorization: Bearer`), `env` für jede Sitzung
  ([settings-reference](https://code.claude.com/docs/en/settings-reference)).
- `allowedProviders` (nur verwaltet, ab v2.1.285) mit `customEndpoint` lässt nur die
  `ANTHROPIC_BASE_URL` aus dem verwalteten `env`-Block zu
  ([llm-gateway](https://code.claude.com/docs/en/llm-gateway)).
- Sperrregeln: `Read(//**/.env)` deckt das ganze Dateisystem, `~/` das Home; Read-Sperren greifen
  bei `cat` und ähnlichen, nicht bei jedem Programm, das selbst liest. Eine echte Grenze zieht
  erst die Sandbox ([permissions](https://code.claude.com/docs/en/permissions)).
- Hinter einem Gateway nur Claude-Modelle: Anthropic „doesn't support routing Claude Code to
  non-Claude models through any gateway“ ([llm-gateway](https://code.claude.com/docs/en/llm-gateway)).

### LiteLLM

- Stabile Abbilder heißen heute LTS, die Form `-stable` erscheint nicht mehr. Gewählt:
  `ghcr.io/berriai/litellm:v1.108.28` (LTS, 08.12.2026,
  [Release](https://github.com/BerriAI/litellm/releases/tag/v1.108.28)). Das Tag `lts` wandert und
  gilt deshalb nicht als fest. Die Doku rät: „Pin a tested release tag or digest before
  production“ ([docker_quick_start](https://docs.litellm.ai/docs/proxy/docker_quick_start)).
- Schlüssel und Budgets: `general_settings.master_key: os.environ/…`, `database_url`,
  `litellm_settings.default_key_generate_params` und `upperbound_key_generate_params` mit
  `max_budget`, `budget_duration`, `models` ([virtual_keys](https://docs.litellm.ai/docs/proxy/virtual_keys),
  [key_budgets](https://docs.litellm.ai/docs/proxy/key_budgets)).
- `turn_off_message_logging: true` hält Inhalte aus dem Protokoll, Kosten zählen weiter
  ([logging](https://docs.litellm.ai/docs/proxy/logging)). Ob die Datenbank selbst Inhalte
  speichert, sagt die Seite nicht; die Anleitung lässt das nach dem Aufsetzen prüfen.
- Mistral: Präfix `mistral/`, `MISTRAL_API_KEY` ([providers/mistral](https://docs.litellm.ai/docs/providers/mistral)).
- Vorfälle 2026: `docs/research/2026-12-13-mistral-wege.md`, Abschnitt LiteLLM.

### gitleaks und Postgres

- gitleaks v8.30.1 (21.03.2026, [Releases](https://github.com/gitleaks/gitleaks/releases)); Hook-ID
  `gitleaks` mit `gitleaks git --pre-commit --redact --staged --verbose`
  ([.pre-commit-hooks.yaml](https://github.com/gitleaks/gitleaks/blob/master/.pre-commit-hooks.yaml));
  `protect` ist seit v8.19.0 veraltet; `[extend] useDefault = true` erweitert die Standardregeln
  ([README](https://github.com/gitleaks/gitleaks/blob/master/README.md)).
- `postgres:16.16` (12.11.2026, [Release Notes](https://www.postgresql.org/docs/release/16.16/)).

## Offen

- Kein Lauf gegen ein echtes Gateway (Bead: kein laufendes Gateway, kein Modellzugang). Ob
  LiteLLM v1.108.28 die Obergrenze bei `/key/generate` wie dokumentiert durchsetzt, prüft die IT
  mit Schritt 2 aus Abschnitt 6 der Anleitung.
- Die Modell-ID für Claude über Bedrock in der EU ist ein Beispiel; sie wechselt mit jedem Modell.
