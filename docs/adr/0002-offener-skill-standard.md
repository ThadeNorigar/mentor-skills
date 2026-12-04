# 0002 Offener SKILL.md-Standard, agentenunabhängig

**Status:** angenommen, 16.11.2026 (Adrian)

## Kontext

Das Skillset soll „mit egal welchem Agenten, egal welcher KI“ funktionieren und als Plugin
verfügbar sein. Recherche: `docs/research/2026-11-16-bestehende-skillsets.md`.

## Entscheidung

- Jeder Skill ist ein Ordner mit `SKILL.md` (YAML-Kopf `name`, `description`) nach
  [agentskills.io](https://agentskills.io/specification.md).
- Verteilung wie bei mattpocock/skills: Plugin-Manifeste für Claude Code
  (`.claude-plugin/plugin.json` + Marketplace); für alle übrigen Agenten `npx skills add <repo>`,
  bei OpenCode und Goose in einem kleinen Skript. Je Agent genau ein Weg, beschrieben nur im
  `README.md` (geändert 04.12.2026, h9m.10: Codex nicht mehr per Plugin-Manifest).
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
  Aufruf durch das Modell (V1-Syntax, abgelöst am 04.12.2026, siehe unten). Codex CLI 0.171.0
  (geprüft 20.11.2026) beachtet nur `allow_implicit_invocation: false` in `agents/openai.yaml`;
  jeder vom Nutzer aufgerufene Skill trägt beide Felder. Skills werden in
  Doku und Skill-Texten ohne Plugin-Präfix genannt (`/check-in`).
- Geprüft am 22.11.2026 (mentor-skills-nm6.29): claude.ai nimmt `disable-model-invocation` per
  ZIP-Upload und per Marketplace an. Ein Aufruf durch das Modell wird dort abgewiesen, der
  Nutzeraufruf bleibt frei. Der Marketplace verlangt je Plugin einen eigenen Ordner mit
  `.claude-plugin/plugin.json`; `"source": "./"` mit `skills`-Liste scheitert in claude.ai, obwohl
  `claude plugin validate` es durchlässt. OpenWork (OpenCode 1.18.33) sperrt mit
  `permission.skill.<name>: deny` nur das Modell. Goose kennt keine Sperre für Skills; dort werden
  die Einstiege als Recipes mit `slash_commands` ausgeliefert, in einem eigenen Ordner außerhalb
  der Recipe-Ordner, die Goose durchsucht.
- Geprüft am 26.11.2026 (mentor-skills-nm6.37): Die Sperre gilt dem Skill-Werkzeug, nicht der
  Datei. Bittet der Nutzer in Worten um die Einrichtung („Richte mentor-skills in diesem Ordner
  ein“), liest Claude Code `setup/SKILL.md` per Shell und führt sie aus (6 von 6). Ähnlich liest
  es `coach/SKILL.md` und startet dann `baseline` (3 von 3). Hingenommen: Der Nutzer hat
  ausdrücklich darum gebeten. Ein Selbststart ohne passende Bitte kam nicht vor.
- Geprüft am 04.12.2026 (mentor-skills-h9m.10): Codex 0.171.0 verwirft beim Plugin-Install die
  Symlinks, das Plugin kommt ohne Skills an. Codex installiert daher per `npx skills add … -a codex`;
  sein Prompt nennt danach 15 Skills, die drei Einstiege nicht (`codex debug prompt-input`).
  OpenCode 2.4.4 liest `disable-model-invocation` selbst; die Sperre heißt dort jetzt
  `permissions: [{action: "skill", resource: "<name>", effect: "deny"}]`. Mit ihr startete das Modell
  keinen Einstieg (0 von 2), `/setup` über ACP lief, `opencode run "@setup"` als bloßer Text dagegen
  scheitert an der Sperre. Goose 1.61.1 zeigt die Recipes als `/setup`, `/assistant`, `/coach` und
  15 Skills ohne die Einstiege. Bericht am Bead.
