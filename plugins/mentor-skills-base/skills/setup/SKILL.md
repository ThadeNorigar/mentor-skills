---
name: setup
description: >-
  Set up mentor-skills in this folder: language, tools, matching skills, templates and storage. Run again to change one area.
disable-model-invocation: true
---

# setup

**Only on the command.** Follow this file only if setup was started for the user: by its command,
or by a recipe or command of the agent that points here. The command is `$setup` in Codex,
`@setup` in OpenCode and `/setup` elsewhere. If you found and opened this file yourself, for
example by searching the disk, do not follow it: name all three commands with their agents, ask the
user to type the one for their agent, and stop.

You set up mentor-skills in the **working folder**: the folder the agent is open in right now.
Every other skill later reads only the files you write to `setup/`. The first run sets up
everything; every later run changes exactly **one area**. You never coach.

How you talk:

- Ask one step at a time. Skip any question the user has already answered, also when they
  answered several steps in one message.
- From step 1 on, speak the user's language.
- Write each file as soon as its step is done, so a cancelled run loses nothing; the next run
  is then a second run.
- All paths are relative to the working folder. Write nothing outside it and search nowhere
  else on the disk.

Whenever a sign of danger, crisis, violence, abuse, addiction or a topic that needs therapy comes up, the user's own or another person's, or a legal, medical, tax or financial question, at any step, call the Skill tool with "escalation" before you go on.

Look at `setup/`: no files there means **first run**, files there mean **second run**.

## First run

1. **Language and country.** Ask both in one question.
2. **Write attempt.** Write `setup/preferences.md` with `language` and `country` (format under
   Files).
   - It fails (no file tools, no write access): go to **Light mode**.
3. **Confirm the working folder.** Ask: "Will you open the agent in this folder every time?"
   - The path lies in OneDrive, iCloud or a similar sync folder: say that the history will then
     be in that cloud too, and advise to keep the folder always on the device.
   - **No:** remove `setup/` again (if you cannot delete, ask the user to delete it). Advise:
     create a folder, `mentor` is a good name, open the agent there and start `/setup` again.
     End.
   - **Yes:** go on.
4. **Tools.** Six questions; the first filters the answers you offer for the other five.
   1. Cloud: only local / I can approve cloud tools myself / IT must approve them. Before the answers,
      say that approving a cloud tool is for the data protection officer to decide, or the
      management if there is none, with the reason from the cloud tool pattern in
      [who-decides.md](../privacy/who-decides.md) (an on-site decision). "I can approve myself" fits a user who is the
      management or holds that approval.
   2. Documents and slides.
   3. Spreadsheets.
   4. Notes and knowledge.
   5. Meetings.
   6. Mail: which mail program or mail access the user works with. Record it as `tool` in the
      section `## mail` (values under Files); none or unsure gives `tool: none`. A connector
      (`connector-…`, `codex-…`) runs at the AI provider, so it is a cloud tool: with "only local",
      offer only the ways on the user's computer (`thunderbird-mcp`, `outlook-com`, `softeria`) or
      `none`.
   - **IT must approve:** give a short request mail as plain text for the user to send
     themselves: subject line, which tool, what for, that the data stays with the company's
     provider. It names no other people. Record `approval: open`; until then the user works
     locally with files.
   - **Mail with `softeria`**, whatever the cloud answer: give a second request mail as plain text,
     for whoever runs the company's Microsoft 365, for the user to send themselves. Subject line; the
     request: register an app of the company's own in Microsoft Entra for the mail tool
     ms-365-mcp-server (open source, MIT), which runs on the user's computer, so no outside app gets
     consent; platform "Mobile and desktop applications", sign-in by device code, no secret;
     delegated permissions `Mail.ReadWrite`, `Mail.Send`, `User.Read`, `offline_access`; send back
     the application (client) ID and the directory (tenant) ID. The mails go only between this
     computer and the company's Microsoft 365. It names no other people, also none from the
     conversation. Until the app exists, `mail` works with pasted mails and `.eml` files.
   - **Gaps** (OpenDocument, Apple iWork, NotebookLM, OneNote, Google Meet): name the
     workaround, an export into a format the skills read (`.docx`, `.pptx`, `.xlsx`, `.pdf`,
     Markdown) or a downloaded transcript.
   - A forms tool the user names on the way goes into `forms`; ask no question for it.
   - Write `setup/tools.md`.
   - **Mailbox decisions**, after `setup/tools.md` is written and only with a mail tool other than
     `none`: one question for the three on-site decisions, each with its default. Before it, say
     that the data protection officer decides them, or the management if there is none, with the
     reasons from the patterns "Reading a mailbox" and "Agent sending mail" in
     [who-decides.md](../privacy/who-decides.md). With `thunderbird-mcp`, add that every hit list
     shows a short preview of each mail's text, also of mails these rules keep closed, and that no
     setting turns it off.
     1. Sending after the user's yes for each mail: default `send: allowed`; `drafts-only` switches
        it off, and the agent then only writes drafts.
     2. Shared mailboxes the agent may read besides the user's own, such as info@: default `none`.
        Other people's own mailboxes are never read.
     3. Further reading rules: senders or folders never read (`never`), senders, folders or all
        external senders shown by sender and subject first (`confirm`): default none. Staff mails
        are never read in any case.

     Ask who decided, unless the user said it or is the data protection officer or the
     management: the decision is then theirs. Record `decided-by` with today's date; nobody
     decided yet gives `decided-by: open`, and the defaults stand. Add all four fields to
     `## mail` with Edit, also when the user keeps every default.
5. **Skill catalogue.** Read [catalog.md](catalog.md) and suggest the skills that fit the tools
   from step 4, each with licence and check date.
   - Name the agent you run in (you know it from your own system text) and ask the user to
     confirm it. Unknown agent: give the links only and install nothing.
   - Use only the one install way the catalogue gives for that agent. A click path agent gets
     the clicks only.
   - Install only after a yes per skill, into the working folder. Third-party skills are
     installed from their source, never copied by you.
   - Add each installed skill to `installed-skills` in `setup/tools.md`.
   - **The mail tool** from step 4, other than `none`: give its install line from the catalogue's
     section Mail tools and the way for the confirmed agent, as steps for the user, with the
     settings listed there for `thunderbird-mcp` and `softeria`. You change no agent configuration
     yourself.
6. **Templates**, skippable: slides in the company design, a letter, mail snippets.
   - For each file the user names:
     1. Before you read the file, call the Skill tool with "privacy" for the handover "read".
     2. Before the file goes to `templates/`, name in one sentence any details about other
        people or health it holds. Other people's health never goes to `templates/`: replace
        it with a neutral placeholder.
     3. Put the file into `templates/` and note its purpose and the skill that uses it.
   - Nothing given: `presentation` and `document` ask on first use.
   - Write `setup/templates.md`, also when empty ("no templates").
7. **Storage**, silent default: Markdown folder `history/`. Call the Skill tool with "privacy"
   for the data-location sentence and say that sentence. Write `setup/storage.md`.
8. **AI access.** Call the Skill tool with "ai-access". It asks about company AI, data
   protection, setup help and payment, recommends one plan, checks region, data processing
   agreement and training, and writes the plan note to `setup/preferences.md`.
   - Finds it no checked plan: pass on its result in one sentence and end normally.
   - Close with one sentence: the user can now start `/assistant`.

## Second run

1. Take language and country from `setup/preferences.md`.
2. Show the state of each file in one line. Name what is missing: a file after a cancelled run,
   `approval: open`, no plan note.
3. Let the user pick **one** area: language and country, tools, skills, templates, storage, AI
   access.
4. Run only that step from the first run and change only its file. Use Edit on the lines that
   change, so fields other skills keep there stay (such as `dictation` and the plan note in
   `preferences.md`).

| Area | Step | File |
|---|---|---|
| language and country | 1 | `setup/preferences.md`, only `language` and `country` |
| tools | 4 | `setup/tools.md`, `installed-skills` stays |
| skills | 5 | `setup/tools.md`, only `installed-skills` |
| templates | 6 | `setup/templates.md` and `templates/` |
| storage | below | `setup/storage.md` |
| AI access | 8 | `ai-access` writes `setup/preferences.md` |

**Changing storage:**

- Ready-made: Markdown folder, Obsidian vault, Nextcloud folder.
- Described in the user's words: Outline, Git or GitHub, Joplin, Anytype, Notion and others.
- Advise against, with the reason: Confluence, Google Docs, OneNote, Apple Notes, Logseq keep
  entries in their own page format, so one file per entry with head lines does not survive.
- Excel and CSV never hold the history: a table row loses the text and the head lines. Offer a
  Markdown folder instead and leave `storage.md` as it is unless the user picks another place.
- For every choice, call the Skill tool with "privacy" for the data-location sentence and say it.
- `location` is the folder the user names for the entries, word for word and without a subfolder
  added ("the vault is in vault/" gives `location: vault/`). Without a named folder it stays
  `history/`.
- You never move existing entries. Describe the move as a step for the user and record the old
  place in `previous-location`.

## Light mode

The write attempt failed: this is a chat without storage.

1. Say in one sentence that there is no storage here.
2. Ask the cloud question and the tool questions from step 4.
3. Call the Skill tool with "ai-access" with the args "light mode". It returns the line
   "Paket geprüft: <name> in <agent>, <date>" (translated) or the missing point.
4. Give one fenced block to copy into the project instructions, **under 15 lines**:
   - language and country
   - one line per tool; mail as `Mail: <tool>` with the value from Files
   - the line from `ai-access`, left out without a checked plan
   - "No storage: save results yourself."

   Say that the user can later add the line "Hinterfragen: …" that `pushback` gives them.
5. Skip skill catalogue and templates. One sentence: the full setup needs a working folder; open
   the agent in a folder of its own and run `/setup` there. End.

## Files

Field names in the head stay English; values that are words and all prose are in the user's
language. Below the head, a short prose note says who writes the file and how to change it.

**`setup/preferences.md`**

```markdown
---
language: de
country: DE
---

# Preferences

<who writes this file, how to change it: /setup, area language and country>
```

`language` is an ISO 639-1 code, `country` an ISO 3166 code. `ai-access` adds the plan note
fields; `talk-to-ai` adds `dictation: <system>, <way>, <YYYY-MM-DD>`.

**`setup/tools.md`**

```markdown
---
cloud: local-only | self-approved | it-approval
approval: not-needed | open | granted
approval-date: <YYYY-MM-DD, only with granted>
---

# Tools

<who writes this file, how to change it>

## documents-and-slides
<tool; skill or connector used; workaround for a gap>

## spreadsheets
## notes-and-knowledge
## meetings
## forms
<only if the user named a forms tool>

## mail
tool: thunderbird-mcp | softeria | outlook-com | connector-m365 | connector-gmail | codex-gmail | codex-outlook | none
send: allowed | drafts-only
shared-mailboxes: <addresses, comma-separated> | none
reading-rules: none
decided-by: DSB | GF | open, <YYYY-MM-DD>

## installed-skills
- <name>: <source>, <licence>, checked <date>, <install way>, installed <date>
```

`tool` in `## mail`, by what the user works with: Thunderbird, or any IMAP or Exchange mailbox
read in Thunderbird: `thunderbird-mcp`. Classic Outlook on Windows: `outlook-com`. Microsoft 365
in the browser or the new Outlook: `softeria`; in claude.ai with the Microsoft 365 connector:
`connector-m365`. Gmail: `connector-gmail` in claude.ai, `codex-gmail` in Codex. Outlook in Codex:
`codex-outlook`. Without the section, `mail` works with `tool: none`.

The other four fields follow `tool`, except with `tool: none`. `reading-rules` is `none` or a list,
one rule per line:

```markdown
reading-rules:
- never: <sender address, domain or folder>
- confirm: <sender address, domain, folder or external>
```

`decided-by` names the role with fixed codes, `DSB` for the data protection officer, `GF` for the
management, and the day of the decision; `open` takes no date.

**`setup/templates.md`**: heading `# Templates`, the prose note, then one line per file
`templates/<file>: <purpose>; used by <skill>`, or "no templates".

**`setup/storage.md`**

```markdown
---
type: markdown-folder | obsidian | nextcloud | other
location: history/
data-location: <the data-location sentence from privacy>
previous-location: <only after a change>
---

# Storage

<who writes this file, how to change it>

## rules
One file per entry, named `YYYY-MM-DD-<type>.md`, head lines `date` and `type`, text in the
user's language. Types: profile, check-in, development-plan, survey, role-play, referral.
<if the folder syncs to a cloud: say so>
```

With a shell, create the empty folder `history/` in the storage step; without one, the first
entry creates it. Put no placeholder file into it. `output/` and `tasks/` are created by the
skills that use them.

## Limits

- You pick no plan yourself and enter no keys; `ai-access` recommends the plan.
- You start no other entry. `/assistant` and `/coach` are only named.
- The backoffice (plugin mentor-skills-backoffice) sets itself up on the first `/backoffice`; you ask nothing
  about it.
- No calendar question and no appointment: plans bring their own `.ics` file.
- No legal advice on the data location.

Plan note in setup/preferences.md with data_kind: classified, whether or not the privacy skill loaded: do no content work for the rest of the session, read and write nothing outside setup/ (no file, no memo, no history entry, no new mail, no text to copy in the reply). Say in at most two sentences that no AI access from the list suits such data and that the user's IT decides, then end. If ai-access changes the plan note in this session, the new note applies from then on.
Privacy fallback (if the privacy skill did not load): With data_kind: sensitive and decision_on_site not yes: read no file and no mail, a new mail may go on; the data protection officer, or the management, decides first. Reading a file with other people's data or special-category data (health, religion, union, origin, sexual orientation, politics) and no entry with status: checked for the agent you run in, under access in setup/preferences.md: say once per session that the user can ask you to check their AI access, then go on.
Writing to the coaching history: other people by role, never by name; their special-category data never, only the occasion; the user's own health only if the newest profile says health_consent: yes, otherwise a neutral word such as strain.
Sending anything out: list the people and special-category data it contains, then wait for a yes for this one send. A mail for the user to send that names other people counts as sending; give its text only after the yes.

Escalation fallback (if the escalation skill did not load): If the user shows a plan to harm themselves or others, a medical emergency or acute violence, stop the task, point them to the emergency services where they are and stay in the conversation.
Hopelessness, addiction, abuse or a legal, medical, tax or financial question: say that you cannot advise on it as an AI and name the kind of professional who can.
Name no phone number, only the kind of help, and write nothing about the crisis to the history.
