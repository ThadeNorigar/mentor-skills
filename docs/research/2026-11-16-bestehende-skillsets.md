# Recherche: Gibt es schon Coaching-Skillsets? Wie verteilt man agentenunabhängig?

Stand 16.11.2026, Web-Recherche durch Hilfsagenten. Sterne und Lizenzen zum Zeitpunkt der Abfrage.

## Vorhandene Skillsets

| Repo | Sterne / Lizenz | Was es kann | Nähe zum Ziel |
|---|---|---|---|
| [magnus919/agent-skills › life-coach](https://github.com/magnus919/agent-skills/tree/main/life-coach) | MIT (`LICENSE.md` im Repo-Wurzelverzeichnis, korrigiert 18.11.2026, siehe `docs/research/2026-11-18-lizenz-life-coach.md`) | Coaching-Schleife; Grenzen zu Therapie, Krise, Recht; `references/` (Sicherheit, Datenschutz, Onboarding), Vorlagen, Evals | hoch für Leitplanken |
| [jasonge27/guided-journaling-skill](https://github.com/jasonge27/guided-journaling-skill) | 5 / MIT | Tagebuch mit 4 Modi; `/save`, `/history`; `sessions/session_JJJJ-MM-TT_journal.md` | mittel, Muster fürs Tagebuch |
| [promptmetrics/coach-skill](https://github.com/promptmetrics/coach-skill) | 1 / MIT | Schwierige Gespräche: Lage, Muster, Rollenspiel, Nachbesprechung, Growth-Log | mittel für Vorbereitung |
| [koreyba/Claude-Skill-Developmental-Coach](https://github.com/koreyba/Claude-Skill-Developmental-Coach/) | 22 / MIT | Spiral Dynamics, Ich-Stufen; Ablage in Notion | gering bis mittel |
| [ryanxkh/career-coach-skill](https://github.com/ryanxkh/career-coach-skill) | nicht geprüft | Erkundung → „Career Blueprint“ in Markdown | mittel für Standort |
| [davekilleen/Dex](https://github.com/davekilleen/dex) | nicht geprüft / MIT | „AI Chief of Staff“ auf Claude Code | Architektur-Vorbild |
| [joyozhang333-lgtm/sage-coach](https://github.com/joyozhang333-lgtm/sage-coach) | 4 / MIT | 9 Coach-Prompts | gering |

- Kein Skill mit Persönlichkeitsprofil gefunden. Confidence „nichts Passendes übersehen“: 75 %.

## Offener Standard und Verteilung

- Format: Ordner mit `SKILL.md`, YAML-Kopf `name` + `description` ([Spec](https://agentskills.io/specification.md), [README](https://github.com/agentskills/agentskills)). Prüfwerkzeug `skills-ref`.
- Unterstützt u. a. von Claude Code, Codex, Cursor, Gemini CLI, Copilot, OpenCode ([mcp.directory](https://mcp.directory/blog/cross-agent-skills-cursor-codex-cline-antigravity-gemini-mastra-portability)) und ChatGPT ([OpenAI Docs](https://developers.openai.com/plugins/build/skills)).
- Verteilwege: Claude Code `.claude-plugin/plugin.json` + Marketplace; Codex `codex plugin marketplace add`, Skills in `.agents/skills/`; Gemini `gemini skills install` ([chris-ayers](https://chris-ayers.com/posts/agent-skills-plugins-marketplace/)).
- Portabelster Weg: `npx skills add <repo> -a <agent>` ([vercel-labs/skills](https://github.com/vercel-labs/skills)). Confidence 85 %.

## mattpocock/skills als Vorlage

Quelle: [Repo](https://github.com/mattpocock/skills), lokal `~/.claude/plugins/cache/claude-plugins-official/mattpocock-skills/1.3.1/`.

- `skills/engineering/*`, `skills/productivity/*`, je Skill ein Ordner mit `SKILL.md`.
- Wurzel: `AGENTS.md`, `CLAUDE.md`, `GLOSSARY.md`, `SCOPE.md`, `CHANGELOG.md`, `.changeset/`.
- `.claude-plugin/plugin.json` (MIT) listet jeden Skill-Pfad einzeln.
- Setup-Skill schreibt `docs/agents/*.md`; Skills lesen nur diese Dateien.
- Zwei Arten: Nutzer-Skills (Abläufe, `disable-model-invocation: true`) und Modell-Skills (Grundbausteine).
- README: nur ein Installationsweg pro Agent, sonst doppelte Skills.

## Fazit

Nicht forken, nach Vorlage selbst bauen. Gerüst und Verteilung von Matt (Confidence 90 %),
Leitplanken angelehnt an magnus919 (MIT, Herkunft nennen), Tagebuch-Format von guided-journaling,
Vorbereitung angelehnt an promptmetrics.
