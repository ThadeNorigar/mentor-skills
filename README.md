# mentor-skills

Skills for executives who want to develop themselves without a paid coach: an **assistant** for
everyday work and a **coach** for their own leadership. The skills follow the open
[`SKILL.md` standard](https://agentskills.io/specification.md) and run in several agents.

The skills talk to you in German. They are written for German-speaking executives.

You call only three **entry points**: `setup` (prepares your working folder), `assistant` and
`coach`; the backoffice plugin brings its own, `backoffice`. All other skills start by themselves as soon
as you say what you need.

## Before you start: pick an AI package

Every skill needs an agent and a model provider that meet your data protection needs. Not sure
which ones? The starting guide at **[adrianphilipp.de/einstieg](https://adrianphilipp.de/einstieg)**
asks four questions and names one package. Then install the skills for that agent below.

## Installation

**Exactly one way per agent.** Mixing two ways shows every skill twice. To update, run the same
way again.

**Two skill sets, each works on its own:** coach and personal assistant. Each brings the base skills
(`setup`, `ai-access`, `privacy`, `escalation`, `mail`). If you add the second set later, run its command;
the base skills stay installed only once.

**Backoffice for a small consultancy** (`mentor-skills-backoffice`, own entry point `backoffice`):
requests, quotes, follow-ups, orders, time tracking and contracts for freelancers. Install tested only
in Claude Code, through the marketplace below. It needs a shell with
[`uv`](https://docs.astral.sh/uv/) and LibreOffice for the PDFs; ways without admin rights are in
`docs/research/2026-12-25-docx-zu-pdf.md` (German), tested on Linux, not yet on Windows and macOS.
Mail goes through the base skill `mail`.

| Agent | Way | Status |
|---|---|---|
| Claude Code | [Marketplace](#claude-code) | tested |
| Claude Desktop, claude.ai | [Marketplace by click](#claude-desktop-claudeai) | tested |
| Codex | [`npx skills`](#codex) | model run tested (Codex 0.171.0); asked in words, setup did not start (0 of 5), [see note](#codex) |
| OpenCode, OpenWork | [Script](#opencode-openwork) | tested (OpenCode 2.4.4) |
| Goose | [Script](#goose) | install tested, model run untested (bead `mentor-skills-h9m.28`) |
| Mistral Vibe | [`npx skills`](#mistral-vibe) | install tested, model run untested (bead `mentor-skills-h9m.28`) |
| Kiro | [`npx skills`](#kiro) | install tested, model run untested |
| Langdock | [Upload ZIP](#langdock) | untested |

Untested means: we checked that the files land in the right place, but nobody has run the skills
with a model there yet. `npx` and the scripts need Node.js 22 or newer.

### Claude Code

Coach only:

```
/plugin marketplace add ThadeNorigar/mentor-skills
/plugin install mentor-skills-coach@mentor-skills
```

Assistant only:

```
/plugin marketplace add ThadeNorigar/mentor-skills
/plugin install mentor-skills-assistant@mentor-skills
```

Both:

```
/plugin marketplace add ThadeNorigar/mentor-skills
/plugin install mentor-skills-coach@mentor-skills
/plugin install mentor-skills-assistant@mentor-skills
```

Backoffice, alone or next to the others:

```
/plugin marketplace add ThadeNorigar/mentor-skills
/plugin install mentor-skills-backoffice@mentor-skills
```

The shared base skills appear only once, even with several plugins. Then restart Claude Code. Entry
point: `/setup`, for the backoffice `/backoffice`.

### Claude Desktop, claude.ai

Customize > Plugins > Add > Add marketplace `ThadeNorigar/mentor-skills`, then install: coach only
`mentor-skills-coach`, assistant only `mentor-skills-assistant`, or both. Entry point: `/setup`. The
backoffice is `mentor-skills-backoffice`, entry point `/backoffice` (untested here).

### Codex

Coach only:

```
npx skills add ThadeNorigar/mentor-skills -g -a codex -s setup ai-access privacy escalation mail coach baseline check-in development-plan pushback role-play stakeholder-survey -y
```

Assistant only:

```
npx skills add ThadeNorigar/mentor-skills -g -a codex -s setup ai-access privacy escalation mail assistant data document minutes presentation talk-to-ai tasks -y
```

Both:

```
npx skills add ThadeNorigar/mentor-skills -g -a codex -s '*' -y
```

Puts the skills into `~/.agents/skills`. Entry point: `$setup`. Do not install via `codex plugin`:
Codex drops the skills that way (research `docs/research/2026-12-04-verteilung-je-agent.md`,
section 4).

Codex hides the three entry points from the model, but they stay on disk. Asked in plain words to
"set up mentor-skills", the model still finds `setup/SKILL.md` by searching the disk. The first paragraph of that
file tells it to stop there. In 5 of 5 runs it did not start setup and asked for the command;
one of them named `/setup` instead of `$setup` (bead `mentor-skills-h9m.29`, one wording, without
the Codex sandbox). Questions about coaching or daily work did not start an entry point (bead
`mentor-skills-h9m.17`). Start setup with `$setup`.

### OpenCode, OpenWork

Coach only:

```
git clone https://github.com/ThadeNorigar/mentor-skills
node mentor-skills/install/opencode.mjs coach
```

Assistant only:

```
git clone https://github.com/ThadeNorigar/mentor-skills
node mentor-skills/install/opencode.mjs assistant
```

Both:

```
git clone https://github.com/ThadeNorigar/mentor-skills
node mentor-skills/install/opencode.mjs
```

The script installs the skills of the set into `~/.agents/skills` and, in
`~/.config/opencode/opencode.json` (or `.jsonc`), blocks its entry points for the model: `setup`
and `coach` or `assistant`. It backs up an existing file as `.bak` first; comments in it are lost.
Entry point: `@setup` in the interface. `opencode run "@setup"` does not start the entry point,
there `@setup` is plain text.

### Goose

Coach only:

```
git clone https://github.com/ThadeNorigar/mentor-skills
node mentor-skills/install/goose.mjs coach
```

Assistant only:

```
git clone https://github.com/ThadeNorigar/mentor-skills
node mentor-skills/install/goose.mjs assistant
```

Both:

```
git clone https://github.com/ThadeNorigar/mentor-skills
node mentor-skills/install/goose.mjs
```

Goose cannot block a skill for the model. So the script installs the skills of the set, except the
entry points, into `~/.config/goose/skills`. The entry points become recipes in
`~/.local/share/mentor-skills/goose/`, callable as `/setup` and `/coach` or `/assistant`. The recipes
read the skill text from the cloned folder, so the folder must stay.

Goose also reads `~/.agents/skills`. If skills from the Codex or OpenCode way already sit there, Goose
sees the entry points as skills after all and could start them by itself.

### Mistral Vibe

Coach only:

```
npx skills add ThadeNorigar/mentor-skills -g -a mistral-vibe -s setup ai-access privacy escalation mail coach baseline check-in development-plan pushback role-play stakeholder-survey -y
```

Assistant only:

```
npx skills add ThadeNorigar/mentor-skills -g -a mistral-vibe -s setup ai-access privacy escalation mail assistant data document minutes presentation talk-to-ai tasks -y
```

Both:

```
npx skills add ThadeNorigar/mentor-skills -g -a mistral-vibe -s '*' -y
```

Puts the skills into `~/.vibe/skills`. How to call an entry point there is untested.

### Kiro

In your working folder. Coach only:

```
npx skills add ThadeNorigar/mentor-skills -a kiro-cli -s setup ai-access privacy escalation mail coach baseline check-in development-plan pushback role-play stakeholder-survey -y
```

Assistant only:

```
npx skills add ThadeNorigar/mentor-skills -a kiro-cli -s setup ai-access privacy escalation mail assistant data document minutes presentation talk-to-ai tasks -y
```

Both:

```
npx skills add ThadeNorigar/mentor-skills -a kiro-cli -s '*' -y
```

Kiro reads skills from `.kiro/skills/` in the project. Kiro cannot block a skill for the model: the
three entry points could start by themselves. Compliant with data protection only through the
company's AWS account with the Frankfurt profile (package Kiro Enterprise in
`skills/base/ai-access/plans.md`).

### Langdock

Zip each skill folder and upload it to Langdock as a skill: the skills under
`plugins/mentor-skills-coach/skills/` (coach), `plugins/mentor-skills-assistant/skills/`
(assistant), or both. Langdock has no local storage: the skill set runs in light mode, and you save
results yourself.

## For contributors

Structure and rules are in `CLAUDE.md`, decisions in `docs/adr/`, terms in `GLOSSARY.md` (all in
German). Checks: `uv run python scripts/check.py` and `uv run pytest`.

License: MIT, see `LICENSE` and `THIRD_PARTY_NOTICES.md`.
