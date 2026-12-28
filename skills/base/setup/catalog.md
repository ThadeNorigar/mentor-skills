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
for the mail program the user named. Connecting a mail tool changes the agent's own configuration
outside the working folder: give the user the steps and let them carry them out.

| Tool | Fits | Source | Licence | Checked | Install |
|---|---|---|---|---|---|
| `thunderbird-mcp` | Thunderbird, also with an IMAP or Exchange mailbox read in Thunderbird | https://github.com/TKasperczyk/thunderbird-mcp | MIT | 2026-12-20 | A current Thunderbird (the extension checks its minimum version) and Node. Extension: `thunderbird-mcp.xpi` from the repo's Releases page, in Thunderbird Tools > Add-ons > gear > Install Add-on From File, then restart. Server: the repo cloned to a folder of the user's choice, started as `node <folder>/mcp-bridge.cjs`. |
| `softeria` | Microsoft 365: Outlook in the browser, the new Outlook, Exchange Online | https://github.com/Softeria/ms-365-mcp-server | MIT | 2026-12-20 | Node 20 or newer. Needs the company's own Entra app: `/setup` gives the IT request. Server: `npx -y @softeria/ms-365-mcp-server --org-mode --no-delete --enabled-tools <list below>` with `MS365_MCP_CLIENT_ID` and `MS365_MCP_TENANT_ID` from the IT. Sign in once in a terminal: the same command with `--login` added. |
| `outlook-com` | classic Outlook on Windows (not the new Outlook, not Outlook for Mac) | script `scripts/outlook_com.py` in the skill `mail`, part of mentor-skills | MIT | 2026-12-20 | Nothing to copy: it comes with the plugins. Needs Windows with classic Outlook and `uv` (https://docs.astral.sh/uv/); the first `uv run` installs `pywin32`. Works for agents with a shell on that computer: Claude Code, Codex, OpenCode, Goose, Mistral Vibe CLI. Claude Desktop, claude.ai and agents without a shell cannot run it: use `tool: none` there. |
| `connector-m365`, `connector-gmail` | Claude (claude.ai, Claude Desktop, Claude Code signed in with claude.ai) with Microsoft 365 or Gmail | https://claude.com/docs/connectors/microsoft/365, https://claude.com/docs/connectors/google/gmail | proprietary (Anthropic) | 2026-12-20 | Click path: Settings > Connectors, add Microsoft 365 or Gmail and sign in. On Team and Enterprise plans an owner adds it first; a Microsoft 365 work account needs consent from the company's Entra admin. It cannot attach files. |
| `codex-gmail`, `codex-outlook` | Codex with Gmail or Outlook | https://github.com/openai/plugins (plugins `gmail`, `outlook-email`) | MIT (plugin manifests) | 2026-12-20 | In Codex: `/plugins` (CLI) or the Plugins tab (app), install Gmail or Outlook Email, sign in, start a new session. |

### thunderbird-mcp: settings to set

In Thunderbird, Tools > Add-ons > Thunderbird MCP > Options:

- **Account Access:** tick only the user's own account and the shared mailboxes under
  `shared-mailboxes`; leave every other person's account unticked, so the server never shows it.
- **Tool Access:** untick `deleteMessages`, `deleteFolder`, `emptyTrash`, `emptyJunk`, `renameFolder`
  and `moveFolder`; with `send: drafts-only` also `sendMail` and `forwardMessage` (`replyToMessage`
  stays: it also writes reply drafts).
- **Send Safety:** keep "Block skipReview" ticked, so every mail opens in Thunderbird's compose
  window first.

No setting stops this: every hit list carries a preview of about 200 characters of each mail's text,
so text from staff mails and mails under `never` reaches the AI while listing, unopened. Whoever
decides the reading rules should know it.

### softeria: tools without deleting

The server runs only with these tools, given to `--enabled-tools` as one regular expression; none
of them deletes, attaches a file from disk or downloads to disk. On a command line the expression
stands in quotes (single quotes in bash, zsh and PowerShell, double quotes in cmd), because of its
`|`; in a JSON or TOML `args` list it is its own element, without extra quotes:

```
^(list-mail-folders|list-mail-child-folders|list-mail-messages|list-mail-folder-messages|get-mail-message|get-mail-message-mime|create-draft-email|create-reply-draft|create-forward-draft|send-draft-message|send-mail|reply-mail-message|forward-mail-message|move-mail-message|update-mail-message|create-mail-folder|create-mail-child-folder)$
```

- With `send: drafts-only`, leave out `send-draft-message`, `send-mail`, `reply-mail-message` and
  `forward-mail-message`.
- With shared mailboxes under `shared-mailboxes`, add `list-shared-mailbox-messages` and
  `get-shared-mailbox-message`; the Entra app then needs `Mail.Read.Shared` too.

### Connect per agent

The command and its arguments from the table, by agent:

| Agent | Way |
|---|---|
| Claude Code | `claude mcp add <name> -e <VARIABLE>=<value> -- <command> <arguments>`, one `-e` per variable. |
| Claude Desktop | Settings > Developer > Edit Config: in `claude_desktop_config.json` under `mcpServers` an entry with `command`, `args` and `env`; restart Claude Desktop. |
| Codex | In `~/.codex/config.toml` a block `[mcp_servers.<name>]` with `command`, `args` and `env`. |
| OpenCode | In `opencode.json` under `mcp` an entry with `"type": "local"`, `command` (command and arguments as one list) and `environment`. |
| Goose | `goose configure`, Add Extension, Command-line Extension, with the command and the variables. |
| any other agent | The links only. |

Google's own Gmail MCP server is no supported way: it needs a Google Cloud project with an OAuth
client of the user's own and takes attachments only as base64. Name it only when the user asks;
for Gmail suggest `connector-gmail`, `codex-gmail` or Thunderbird.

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

Four plugins come from https://github.com/ThadeNorigar/mentor-skills: the assistant
(`mentor-skills-assistant`), the coach (`mentor-skills-coach`), the guardrails for a team
(`mentor-skills-guardrails`) and the backoffice for a small consultancy (`mentor-skills-backoffice`).
Each of the four brings the shared base along, in Claude as the plugin `mentor-skills-base`; it is not a
fifth set to offer. When one the user needs is missing, name it and give the user the link to the one
install way per agent: https://github.com/ThadeNorigar/mentor-skills#installation. Write no install command from memory.
