# mentor-skills

Skills for executives who want to develop themselves without a paid coach: an **assistant** for
everyday work and a **coach** for their own leadership, plus **guardrails** for the team's AI work and a
**backoffice** for small consultancies. The skills follow the open
[`SKILL.md` standard](https://agentskills.io/specification.md) and run in several agents.

The skills talk to you in German. They are written for German-speaking executives.

You call only the **entry points**: `setup` (prepares your working folder) and one per skill set,
`coach`, `assistant`, `guardrails` and `backoffice`. All other skills start by themselves as soon as you
say what you need.

## Before you start: pick an AI package

Every skill needs an agent and a model provider that meet your data protection needs. Not sure
which ones? The starting guide at **[adrianphilipp.de/einstieg](https://adrianphilipp.de/einstieg)**
asks four questions and names one package. Then install the skills for that agent below.

## Installation

**Exactly one way per agent.** Mixing two ways shows every skill twice. To update, run the same
way again.

**Four skill sets, each works on its own, any combination works:**

| Set | Plugin | Entry point | For |
|---|---|---|---|
| Coach | `mentor-skills-coach` | `coach` | your own leadership |
| Assistant | `mentor-skills-assistant` | `assistant` | everyday work |
| Guardrails | `mentor-skills-guardrails` | `guardrails` | rules for the team's AI work, enforced as code |
| Backoffice | `mentor-skills-backoffice` | `backoffice` | requests, quotes, follow-ups, orders, time tracking, contracts for a small consultancy |

Each set brings the base skills (`setup`, `ai-access`, `privacy`, `escalation`, `mail`). If you add a
set later, run its command; the base skills stay installed only once.

**Guardrails and backoffice need a shell with [`uv`](https://docs.astral.sh/uv/)**, the backoffice also
LibreOffice for the PDFs; ways without admin rights are in `docs/research/2026-12-25-docx-zu-pdf.md`
(German), tested on Linux, not yet on Windows and macOS. Mail goes through the base skill `mail`.
Their scripts live in the repo and are linked into the skills. The Claude marketplace brings them
along. **`npx skills` (Codex, Mistral Vibe, Kiro, and the OpenCode and Goose scripts) installs the
two sets without their scripts** (tested with skills@1.10.1): the skills land, but every step that
runs a script fails. Until that is fixed, use guardrails and backoffice in Claude Code.

| Agent | Way | Coach, assistant | Guardrails, backoffice |
|---|---|---|---|
| Claude Code | [Marketplace](#claude-code) | tested | backoffice tested, guardrails install untested |
| Claude Desktop, claude.ai | [Marketplace by click](#claude-desktop-claudeai) | tested | untested |
| Codex | [`npx skills`](#codex) | model run tested (Codex 0.171.0); asked in words, setup did not start (0 of 5), [see note](#codex) | without their scripts |
| OpenCode, OpenWork | [Script](#opencode-openwork) | tested (OpenCode 2.4.4) | without their scripts |
| Goose | [Script](#goose) | install tested, model run untested (bead `mentor-skills-h9m.28`) | without their scripts |
| Mistral Vibe | [`npx skills`](#mistral-vibe) | install tested, model run untested (bead `mentor-skills-h9m.28`) | without their scripts |
| Kiro | [`npx skills`](#kiro) | install tested, model run untested | without their scripts |
| Langdock | [Upload ZIP](#langdock) | untested | untested, no shell there |

Untested means: we checked that the files land in the right place, but nobody has run the skills
with a model there yet. `npx` and the scripts need Node.js 22 or newer.

### Claude Code

Add the marketplace once, then install each set you want, in any combination:

```
/plugin marketplace add ThadeNorigar/mentor-skills
/plugin install mentor-skills-coach@mentor-skills
/plugin install mentor-skills-assistant@mentor-skills
/plugin install mentor-skills-guardrails@mentor-skills
/plugin install mentor-skills-backoffice@mentor-skills
```

Leave out the lines of the sets you do not want. The shared base skills appear only once, even with
several plugins. Then restart Claude Code. Entry point: `/setup`, then the entry point of each set
(`/coach`, `/assistant`, `/guardrails`, `/backoffice`).

### Claude Desktop, claude.ai

Customize > Plugins > Add > Add marketplace `ThadeNorigar/mentor-skills`, then install the sets you
want: `mentor-skills-coach`, `mentor-skills-assistant`, `mentor-skills-guardrails`,
`mentor-skills-backoffice`. Entry point: `/setup`. Guardrails and backoffice are untested here and
need a shell.

### Codex

One command per set; for several sets run each of their commands.

Coach:

```
npx skills add ThadeNorigar/mentor-skills -g -a codex -s setup ai-access privacy escalation mail coach baseline check-in development-plan pushback role-play stakeholder-survey -y
```

Assistant:

```
npx skills add ThadeNorigar/mentor-skills -g -a codex -s setup ai-access privacy escalation mail assistant data document minutes presentation talk-to-ai tasks -y
```

Guardrails:

```
npx skills add ThadeNorigar/mentor-skills -g -a codex -s setup ai-access privacy escalation mail guardrails audit model-register rollout team-rules -y
```

Backoffice:

```
npx skills add ThadeNorigar/mentor-skills -g -a codex -s setup ai-access privacy escalation mail backoffice backoffice-contract backoffice-follow-up backoffice-order backoffice-project backoffice-quote backoffice-request backoffice-setup -y
```

All four:

```
npx skills add ThadeNorigar/mentor-skills -g -a codex -s '*' -y
```

Puts the skills into `~/.agents/skills`. Entry point: `$setup`. Do not install via `codex plugin`:
Codex drops the skills that way (research `docs/research/2026-12-04-verteilung-je-agent.md`,
section 4).

Codex hides the entry points from the model, but they stay on disk. Asked in plain words to
"set up mentor-skills", the model still finds `setup/SKILL.md` by searching the disk. The first paragraph of that
file tells it to stop there. In 5 of 5 runs it did not start setup and asked for the command;
one of them named `/setup` instead of `$setup` (bead `mentor-skills-h9m.29`, one wording, without
the Codex sandbox). Questions about coaching or daily work did not start an entry point (bead
`mentor-skills-h9m.17`). Start setup with `$setup`.

### OpenCode, OpenWork

Any choice of sets, as arguments in any order:

```
git clone https://github.com/ThadeNorigar/mentor-skills
node mentor-skills/install/opencode.mjs coach
```

```
node mentor-skills/install/opencode.mjs coach assistant guardrails backoffice
```

Without an argument the script installs coach and assistant:

```
node mentor-skills/install/opencode.mjs
```

The script installs the skills of the chosen sets into `~/.agents/skills` and, in
`~/.config/opencode/opencode.json` (or `.jsonc`), blocks their entry points for the model: `setup`
and one per set. A later run with another set keeps the earlier blocks. It backs up an existing file
as `.bak` first; comments in it are lost. Entry point: `@setup` in the interface.
`opencode run "@setup"` does not start the entry point, there `@setup` is plain text.

Backoffice and guardrails arrive here without their scripts, as with `npx skills` (see
[the note above](#installation)). On Goose the two entry points `/backoffice` and `/guardrails` read
from the cloned folder and find their scripts; the other skills of the two sets do not.

### Goose

Any choice of sets, as arguments in any order:

```
git clone https://github.com/ThadeNorigar/mentor-skills
node mentor-skills/install/goose.mjs coach
```

```
node mentor-skills/install/goose.mjs coach assistant guardrails backoffice
```

Without an argument the script installs coach and assistant:

```
node mentor-skills/install/goose.mjs
```

Goose cannot block a skill for the model. So the script installs the skills of the chosen sets,
except the entry points, into `~/.config/goose/skills`. The entry points become recipes in
`~/.local/share/mentor-skills/goose/`, callable as `/setup` and one per set (`/coach`, `/assistant`,
`/guardrails`, `/backoffice`). The recipes read the skill text from the cloned folder, so the folder
must stay.

Goose also reads `~/.agents/skills`. If skills from the Codex or OpenCode way already sit there, Goose
sees the entry points as skills after all and could start them by itself.

Backoffice and guardrails arrive here without their scripts, as with `npx skills` (see
[the note above](#installation)). On Goose the two entry points `/backoffice` and `/guardrails` read
from the cloned folder and find their scripts; the other skills of the two sets do not.

### Mistral Vibe

One command per set; for several sets run each of their commands.

Coach:

```
npx skills add ThadeNorigar/mentor-skills -g -a mistral-vibe -s setup ai-access privacy escalation mail coach baseline check-in development-plan pushback role-play stakeholder-survey -y
```

Assistant:

```
npx skills add ThadeNorigar/mentor-skills -g -a mistral-vibe -s setup ai-access privacy escalation mail assistant data document minutes presentation talk-to-ai tasks -y
```

Guardrails:

```
npx skills add ThadeNorigar/mentor-skills -g -a mistral-vibe -s setup ai-access privacy escalation mail guardrails audit model-register rollout team-rules -y
```

Backoffice:

```
npx skills add ThadeNorigar/mentor-skills -g -a mistral-vibe -s setup ai-access privacy escalation mail backoffice backoffice-contract backoffice-follow-up backoffice-order backoffice-project backoffice-quote backoffice-request backoffice-setup -y
```

All four:

```
npx skills add ThadeNorigar/mentor-skills -g -a mistral-vibe -s '*' -y
```

Puts the skills into `~/.vibe/skills`. How to call an entry point there is untested.

### Kiro

In your working folder, one command per set; for several sets run each of their commands.

Coach:

```
npx skills add ThadeNorigar/mentor-skills -a kiro-cli -s setup ai-access privacy escalation mail coach baseline check-in development-plan pushback role-play stakeholder-survey -y
```

Assistant:

```
npx skills add ThadeNorigar/mentor-skills -a kiro-cli -s setup ai-access privacy escalation mail assistant data document minutes presentation talk-to-ai tasks -y
```

Guardrails:

```
npx skills add ThadeNorigar/mentor-skills -a kiro-cli -s setup ai-access privacy escalation mail guardrails audit model-register rollout team-rules -y
```

Backoffice:

```
npx skills add ThadeNorigar/mentor-skills -a kiro-cli -s setup ai-access privacy escalation mail backoffice backoffice-contract backoffice-follow-up backoffice-order backoffice-project backoffice-quote backoffice-request backoffice-setup -y
```

All four:

```
npx skills add ThadeNorigar/mentor-skills -a kiro-cli -s '*' -y
```

Kiro reads skills from `.kiro/skills/` in the project. Kiro cannot block a skill for the model: the
entry points could start by themselves. Compliant with data protection only through the
company's AWS account with the Frankfurt profile (package Kiro Enterprise in
`skills/base/ai-access/plans.md`).

### Langdock

Zip each skill folder and upload it to Langdock as a skill: the skills under
`plugins/mentor-skills-<set>/skills/` for each set you want. Langdock has no local storage: the skill
set runs in light mode, and you save results yourself. Guardrails and backoffice need a shell and do
not run there.

## For contributors

Structure and rules are in `CLAUDE.md`, decisions in `docs/adr/`, terms in `GLOSSARY.md` (all in
German). Checks: `uv run python scripts/check.py` and `uv run pytest`.

License: MIT, see `LICENSE` and `THIRD_PARTY_NOTICES.md`.
