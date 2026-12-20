# Skill catalogue

Third-party skills that `/setup` suggests in step 5. Suggest a skill only when it fits a tool
the user named. Every skill here is installed from its source, never copied into this repo or
the working folder by hand.

## Skills

| Skill | Fits | Source | Licence | Checked |
|---|---|---|---|---|
| `docx` | Word documents, also exports from OpenDocument, Pages, OneNote, Google Docs | https://github.com/anthropics/skills/tree/main/skills/docx | Apache 2.0 | 2026-11-26 |
| `pptx` | PowerPoint slides, also exports from Impress, Keynote, Google Slides | https://github.com/anthropics/skills/tree/main/skills/pptx | Apache 2.0 | 2026-11-26 |
| `xlsx` | Excel and CSV, also exports from Calc, Numbers, Google Sheets | https://github.com/anthropics/skills/tree/main/skills/xlsx | Apache 2.0 | 2026-11-26 |
| `pdf` | reading and filling PDF files | https://github.com/anthropics/skills/tree/main/skills/pdf | Apache 2.0 | 2026-11-26 |

Before 06.11.2026 these four were under a proprietary licence. An older local copy can still
carry it; then install afresh from the source.

## Mail tools

What `tool` in `## mail` of `setup/tools.md` can name, with where it comes from. Suggest one only
for the mail program the user named.

| Tool | Fits | Source | Licence | Checked | Install |
|---|---|---|---|---|---|
| `outlook-com` | classic Outlook on Windows (not the new Outlook, not Outlook for Mac) | script `scripts/outlook_com.py` in the skill `mail`, part of mentor-skills | MIT | 2026-12-20 | Nothing to copy: it comes with the plugins. Needs Windows with classic Outlook and `uv` (https://docs.astral.sh/uv/); the first `uv run` installs `pywin32`. Works for agents with a shell on that computer: Claude Code, Codex, OpenCode, Goose, Mistral Vibe CLI. Claude Desktop, claude.ai and agents without a shell cannot run it: use `tool: none` there. |

## One install way per agent

Mixing two ways shows every skill twice. Use exactly the way for the confirmed agent.

| Agent | Way |
|---|---|
| Claude Code, Codex, OpenCode, Goose, Mistral Vibe CLI | In the working folder: `npx skills add anthropics/skills --skill <name> -a claude-code -a codex -y`. It installs into `.agents/skills/`, links it into `.claude/skills/` and writes `skills-lock.json`. Its security summary may flag a skill (for `pptx`: Snyk "Critical", checked 2026-12-04); say so and leave the choice to the user. Needs Node 22. Without a shell, give the user the command to run. |
| Claude Desktop, claude.ai | Click path only. Paid plans have all four built in: Settings > Capabilities, switch on "Code execution and file creation"; then install nothing. Only if they are missing: Customize > Plugins > Add > Add marketplace `anthropics/skills`, then install `document-skills`, which brings all four at once. |
| any other agent | Links only, no install. |

Record per installed skill in `setup/tools.md` under `installed-skills`: name, source, licence,
check date, install way, install date.

## mentor-skills plugins

The assistant (`mentor-skills-assistant`) and the coach (`mentor-skills-coach`) are two plugins
from https://github.com/ThadeNorigar/mentor-skills. When one of them is missing, name it and give
the user the link to the one install way per agent:
https://github.com/ThadeNorigar/mentor-skills#installation. Write no install command from memory.
