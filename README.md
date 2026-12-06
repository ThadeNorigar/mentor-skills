# mentor-skills

Skills für Führungskräfte, die sich ohne bezahlten Coach selbst entwickeln wollen: ein
**Assistent** für den Arbeitsalltag und ein **Coach** für die eigene Führung. Die Skills folgen dem
offenen [`SKILL.md`-Standard](https://agentskills.io/specification.md) und laufen in mehreren Agenten.

Aufrufen muss man nur drei **Einstiege**: `setup` (Arbeitsordner einrichten), `assistant` und
`coach`. Alle anderen Skills springen von selbst an, sobald man sagt, was man braucht.

## Installation

**Je Agent genau ein Weg.** Wer zwei Wege mischt, sieht jeden Skill doppelt. Aktualisieren heißt:
denselben Weg noch einmal ausführen.

**Zwei Skillsets, jedes geht allein:** Coach und persönlicher Assistent. Jedes bringt die Basis-Skills
(`setup`, `ai-access`, `privacy`, `escalation`) mit. Wer das zweite Set später nachholt, führt
dessen Befehl aus; die Basis bleibt einmal da.

| Agent | Weg | Stand |
|---|---|---|
| Claude Code | [Marketplace](#claude-code) | geprüft |
| Claude Desktop, claude.ai | [Marketplace per Klick](#claude-desktop-claudeai) | geprüft |
| Codex | [`npx skills`](#codex) | Installation geprüft, Modelllauf ungeprüft |
| OpenCode, OpenWork | [Skript](#opencode-openwork) | geprüft (OpenCode 2.4.4) |
| Goose | [Skript](#goose) | Installation geprüft, Modelllauf ungeprüft |
| Mistral Vibe | [`npx skills`](#mistral-vibe) | Installation geprüft, Modelllauf ungeprüft |
| Kiro | [`npx skills`](#kiro) | Installation geprüft, Modelllauf ungeprüft |
| Langdock | [ZIP hochladen](#langdock) | ungeprüft |

Ungeprüft heißt: Die Dateien landen nachweislich am richtigen Ort, ein echter Lauf mit dem Modell
steht aus. `npx` und die Skripte brauchen Node.js 22 oder neuer.

### Claude Code

Coach allein:

```
/plugin marketplace add ThadeNorigar/mentor-skills
/plugin install mentor-skills-coach@mentor-skills
```

Assistent allein:

```
/plugin marketplace add ThadeNorigar/mentor-skills
/plugin install mentor-skills-assistant@mentor-skills
```

Beide:

```
/plugin marketplace add ThadeNorigar/mentor-skills
/plugin install mentor-skills-coach@mentor-skills
/plugin install mentor-skills-assistant@mentor-skills
```

Die gemeinsamen Basis-Skills erscheinen auch mit beiden Plugins nur einmal. Danach Claude Code neu
starten. Einstieg: `/setup`.

### Claude Desktop, claude.ai

Customize > Plugins > Add > Add marketplace `ThadeNorigar/mentor-skills`, dann installieren:
Coach allein `mentor-skills-coach`, Assistent allein `mentor-skills-assistant`, beide beide. Einstieg: `/setup`.

### Codex

Coach allein:

```
npx skills add ThadeNorigar/mentor-skills -g -a codex -s setup ai-access privacy escalation coach baseline check-in development-plan pushback role-play stakeholder-survey -y
```

Assistent allein:

```
npx skills add ThadeNorigar/mentor-skills -g -a codex -s setup ai-access privacy escalation assistant data document minutes presentation talk-to-ai tasks -y
```

Beide:

```
npx skills add ThadeNorigar/mentor-skills -g -a codex -s '*' -y
```

Legt die Skills nach `~/.agents/skills`. Einstieg: `$setup`. Nicht über `codex plugin`
installieren: Codex verwirft dabei die Skills (Recherche
`docs/research/2026-12-04-verteilung-je-agent.md`, Abschnitt 4).

### OpenCode, OpenWork

Coach allein:

```
git clone https://github.com/ThadeNorigar/mentor-skills
node mentor-skills/install/opencode.mjs coach
```

Assistent allein:

```
git clone https://github.com/ThadeNorigar/mentor-skills
node mentor-skills/install/opencode.mjs assistant
```

Beide:

```
git clone https://github.com/ThadeNorigar/mentor-skills
node mentor-skills/install/opencode.mjs
```

Das Skript installiert die Skills des Sets nach `~/.agents/skills` und sperrt in
`~/.config/opencode/opencode.json` (oder `.jsonc`) dessen Einstiege für das Modell: `setup` und
`coach` bzw. `assistant`. Eine
vorhandene Datei sichert es vorher als `.bak`; Kommentare darin gehen verloren. Einstieg: `@setup`
in der Oberfläche. `opencode run "@setup"` startet den Einstieg nicht, dort ist `@setup` nur Text.

### Goose

Coach allein:

```
git clone https://github.com/ThadeNorigar/mentor-skills
node mentor-skills/install/goose.mjs coach
```

Assistent allein:

```
git clone https://github.com/ThadeNorigar/mentor-skills
node mentor-skills/install/goose.mjs assistant
```

Beide:

```
git clone https://github.com/ThadeNorigar/mentor-skills
node mentor-skills/install/goose.mjs
```

Goose kann einen Skill nicht für das Modell sperren. Das Skript installiert daher die Skills des Sets
außer den Einstiegen nach `~/.config/goose/skills`. Die Einstiege werden Rezepte (Recipes) in
`~/.local/share/mentor-skills/goose/`, aufrufbar als `/setup` und `/coach` bzw. `/assistant`. Die
Rezepte lesen den Skill-Text aus dem geklonten Ordner; der Ordner muss also bleiben.

Goose liest auch `~/.agents/skills`. Liegen dort schon Skills aus dem Codex- oder OpenCode-Weg, sieht
Goose die Einstiege doch als Skill und könnte sie von selbst starten.

### Mistral Vibe

Coach allein:

```
npx skills add ThadeNorigar/mentor-skills -g -a mistral-vibe -s setup ai-access privacy escalation coach baseline check-in development-plan pushback role-play stakeholder-survey -y
```

Assistent allein:

```
npx skills add ThadeNorigar/mentor-skills -g -a mistral-vibe -s setup ai-access privacy escalation assistant data document minutes presentation talk-to-ai tasks -y
```

Beide:

```
npx skills add ThadeNorigar/mentor-skills -g -a mistral-vibe -s '*' -y
```

Legt die Skills nach `~/.vibe/skills`. Wie man dort einen Einstieg aufruft, ist ungeprüft.

### Kiro

Im Arbeitsordner. Coach allein:

```
npx skills add ThadeNorigar/mentor-skills -a kiro-cli -s setup ai-access privacy escalation coach baseline check-in development-plan pushback role-play stakeholder-survey -y
```

Assistent allein:

```
npx skills add ThadeNorigar/mentor-skills -a kiro-cli -s setup ai-access privacy escalation assistant data document minutes presentation talk-to-ai tasks -y
```

Beide:

```
npx skills add ThadeNorigar/mentor-skills -a kiro-cli -s '*' -y
```

Kiro liest Skills aus `.kiro/skills/` im Projekt. Kiro kann einen Skill nicht für das Modell
sperren: Die drei Einstiege könnten von selbst starten. Datenschutzgerecht nur über das AWS-Konto
der Firma mit Profil Frankfurt (Paket Kiro Enterprise in `skills/base/ai-access/plans.md`).

### Langdock

Je Skill den Ordner als ZIP packen und in Langdock als Skill hochladen: die Skills unter
`plugins/mentor-skills-coach/skills/` (Coach), `plugins/mentor-skills-assistant/skills/`
(Assistent) oder beide. Langdock
hat keine lokale Ablage: Das Skillset läuft im leichten Modus, Ergebnisse speichert man selbst.

## Für Mitwirkende

Aufbau und Regeln stehen in `CLAUDE.md`, die Entscheidungen in `docs/adr/`, Begriffe in
`GLOSSARY.md`. Prüfen: `uv run python scripts/check.py` und `uv run pytest`.

Lizenz: MIT, siehe `LICENSE` und `THIRD_PARTY_NOTICES.md`.
