# mentor-skills

Skills für Führungskräfte, die sich ohne bezahlten Coach selbst entwickeln wollen: ein
**Assistent** für den Arbeitsalltag und ein **Coach** für die eigene Führung. Die Skills folgen dem
offenen [`SKILL.md`-Standard](https://agentskills.io/specification.md) und laufen in mehreren Agenten.

Aufrufen muss man nur drei **Einstiege**: `setup` (Arbeitsordner einrichten), `assistant` und
`coach`. Alle anderen Skills springen von selbst an, sobald man sagt, was man braucht.

## Installation

**Je Agent genau ein Weg.** Wer zwei Wege mischt, sieht jeden Skill doppelt. Aktualisieren heißt:
denselben Weg noch einmal ausführen.

| Agent | Weg | Stand |
|---|---|---|
| Claude Code | [Marketplace](#claude-code) | geprüft |
| Claude Desktop, claude.ai | [Marketplace per Klick](#claude-desktop-claudeai) | geprüft |
| Codex | [`npx skills`](#codex) | Installation geprüft, Modelllauf ungeprüft |
| OpenCode, OpenWork | [Skript](#opencode-openwork) | geprüft (OpenCode 2.4.4) |
| Goose | [Skript](#goose) | Installation geprüft, Modelllauf ungeprüft |
| Mistral Vibe | [`npx skills`](#mistral-vibe) | Installation geprüft, Modelllauf ungeprüft |

Ungeprüft heißt: Die Dateien landen nachweislich am richtigen Ort, ein echter Lauf mit dem Modell
steht aus. `npx` und die Skripte brauchen Node.js 22 oder neuer.

### Claude Code

```
/plugin marketplace add ThadeNorigar/mentor-skills
/plugin install mentor-skills-assistant@mentor-skills
/plugin install mentor-skills-coach@mentor-skills
```

Eines der beiden Plugins genügt; die gemeinsamen Basis-Skills erscheinen auch mit beiden nur einmal.
Danach Claude Code neu starten. Einstieg: `/setup`.

### Claude Desktop, claude.ai

Customize > Plugins > Add > Add marketplace `ThadeNorigar/mentor-skills`, dann
`mentor-skills-assistant` und/oder `mentor-skills-coach` installieren. Einstieg: `/setup`.

### Codex

```
npx skills add ThadeNorigar/mentor-skills -g -a codex -s '*' -y
```

Legt alle Skills nach `~/.agents/skills`. Einstieg: `$setup`. Nicht über `codex plugin`
installieren: Codex verwirft dabei die Skills (Recherche
`docs/research/2026-12-04-verteilung-je-agent.md`, Abschnitt 4).

### OpenCode, OpenWork

```
git clone https://github.com/ThadeNorigar/mentor-skills
node mentor-skills/install/opencode.mjs
```

Das Skript installiert alle Skills nach `~/.agents/skills` und sperrt in
`~/.config/opencode/opencode.json` (oder `.jsonc`) die drei Einstiege für das Modell. Eine
vorhandene Datei sichert es vorher als `.bak`; Kommentare darin gehen verloren. Einstieg: `@setup`
in der Oberfläche. `opencode run "@setup"` startet den Einstieg nicht, dort ist `@setup` nur Text.

### Goose

```
git clone https://github.com/ThadeNorigar/mentor-skills
node mentor-skills/install/goose.mjs
```

Goose kann einen Skill nicht für das Modell sperren. Das Skript installiert daher alle Skills außer
den drei Einstiegen nach `~/.config/goose/skills`. Die Einstiege werden Rezepte (Recipes) in
`~/.local/share/mentor-skills/goose/`, aufrufbar als `/setup`, `/assistant` und `/coach`. Die
Rezepte lesen den Skill-Text aus dem geklonten Ordner; der Ordner muss also bleiben.

Goose liest auch `~/.agents/skills`. Liegen dort schon Skills aus dem Codex- oder OpenCode-Weg, sieht
Goose die Einstiege doch als Skill und könnte sie von selbst starten.

### Mistral Vibe

```
npx skills add ThadeNorigar/mentor-skills -g -a mistral-vibe -s '*' -y
```

Legt alle Skills nach `~/.vibe/skills`. Wie man dort einen Einstieg aufruft, ist ungeprüft.

## Für Mitwirkende

Aufbau und Regeln stehen in `CLAUDE.md`, die Entscheidungen in `docs/adr/`, Begriffe in
`GLOSSARY.md`. Prüfen: `uv run python scripts/check.py` und `uv run pytest`.

Lizenz: MIT, siehe `LICENSE` und `THIRD_PARTY_NOTICES.md`.
