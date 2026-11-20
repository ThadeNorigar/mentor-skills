# 0002 Offener SKILL.md-Standard, agentenunabhängig

**Status:** angenommen, 16.11.2026 (Adrian)

## Kontext

Das Skillset soll „mit egal welchem Agenten, egal welcher KI“ funktionieren und als Plugin
verfügbar sein. Recherche: `docs/research/2026-11-16-bestehende-skillsets.md`.

## Entscheidung

- Jeder Skill ist ein Ordner mit `SKILL.md` (YAML-Kopf `name`, `description`) nach
  [agentskills.io](https://agentskills.io/specification.md).
- Verteilung wie bei mattpocock/skills: Plugin-Manifeste für Claude Code
  (`.claude-plugin/plugin.json` + Marketplace), Codex, Copilot; für alle übrigen Agenten
  `npx skills add <repo>`.
- Zwei Skill-Arten wie bei Matt: vom Nutzer aufgerufene Abläufe
  (`disable-model-invocation: true`) und vom Modell gezogene Grundbausteine.
- Skills setzen keine Laufzeit voraus, die nicht jeder Agent hat. Wo Skripte nötig sind
  (Office, Bibliothek), ist das ein eingebundener Fremd-Skill bzw. MCP-Server, kein Eigenbau.

## Folgen

- Kein Skill darf sich auf Claude-Code-Eigenheiten verlassen (Hooks, Subagent-Tool), ohne
  einen Weg für andere Agenten zu nennen.
- Portabilität wird im Prototyp in mindestens zwei Agenten geprüft.
- Geprüft am 19.11.2026 (mentor-skills-nm6.3): `disable-model-invocation` wirkt in Claude Code,
  nicht in OpenCode 1.19.6. Dort sperrt `permission.skill.<name>: deny` in `opencode.json` den
  Aufruf durch das Modell; die Installation für OpenCode-Pakete setzt das. Codex CLI 0.171.0
  (geprüft 20.11.2026) beachtet nur `allow_implicit_invocation: false` in `agents/openai.yaml`;
  jeder vom Nutzer aufgerufene Skill trägt beide Felder. Skills werden in
  Doku und Skill-Texten ohne Plugin-Präfix genannt (`/check-in`).
