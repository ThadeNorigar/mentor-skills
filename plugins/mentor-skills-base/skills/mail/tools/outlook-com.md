# Tool: outlook-com

Classic Outlook on Windows through the script `scripts/outlook_com.py` in this skill's folder
(ADR 0016). The new Outlook and Outlook for Mac have no COM: there the script cannot connect.

- **Read:** yes: what's new, by sender, thread and period, own mailbox and the shared ones listed.
- **Attachment:** by file path, inside the working folder.
- **Send:** yes, one draft at a time after the yes; the script refuses it without `send: allowed`.
- **Sent or not:** the sent folder, with the Message-ID.
- **Store:** `.msg` with the attachments, or Markdown; the script writes the file.

- **Run:** from the working folder, `uv run '<skill folder>/scripts/outlook_com.py' <command> <options>`,
  one command per call. Every value in single quotes, as the calls below show: unquoted, the shell
  ends the command at a `;` and splits a subject at its spaces. A `'` inside a value becomes `'\''`
  in bash or zsh, `''` in PowerShell. Windows PowerShell 5.1 breaks a value with a `"` inside: leave
  `"` out of values, give addresses alone, without a name in quotes, and write „…“ in a subject. The
  first run installs `pywin32`. Outlook must be installed; it starts on its own if closed.
- **Output:** always JSON. `"ok": true` with the result, or `"ok": false` with `error`: tell the user
  the error in one sentence and change nothing else. An error naming Windows or pywin32 means the
  mailbox is not connected right now.
- **Ids:** every mail carries an `id`; take it from `list`, `search` or `thread` and pass it on as
  `--id`. A moved mail gets a new `id`, given in the answer.
- **Folders:** `folders` lists each mail folder's `path`, `kind` (`inbox`, `sent`, `drafts`,
  `deleted`, `junk`, `outbox`, `archive`, `other`), `items` and `unread`, for each mailbox it
  opens. `--folder`, `--to` and `--parent` take a `path` or one of `inbox`, `sent`, `drafts`.
- **Dates:** `--since` and `--until` as `YYYY-MM-DD`, both days included. Times in the answer are
  the computer's local time.
- **Paths:** attachments, body files, plan files and save folders lie inside the working folder,
  relative or absolute; the script refuses anything outside it.
- **Mailboxes:** the script opens the user's own mailbox and those under `shared-mailboxes` in
  `setup/tools.md` only; `folders` leaves the others out, and an `id` or `path` in one of them is
  refused.

## Read

| Request | Call |
|---|---|
| What's new | `list --unread` (inbox) |
| From a sender | `search --from '<name or address>'` (all folders but trash, junk, drafts, outbox) |
| Thread | one hit, then `thread --id '<id>'`: the whole conversation, sent folder included, oldest first |
| Period | `search --since '<day>' --until '<day>'` (all folders as above) |
| One mail | `read --id '<id>'`: body, `message_id`, `in_reply_to`, `references`, attachments with size |

- `list` and `search` give up to 50 mails (`--max`), newest first, and `total`: say how many more
  there are. Their hits carry sender, recipients, subject, dates, `unread`, `categories` and
  attachment names, no body.
- `search` also takes `--to` (display names of recipients), `--subject`, `--folder`, `--since` and
  `--until`; several criteria must all match. Without `--folder` it searches the user's own mailbox
  only; add `--mailbox '<name>'` (the first part of a `path`) for each shared mailbox from
  `shared-mailboxes`, never for others.

## Draft, send, store

Writing runs only after the yes (SKILL.md, step 5): action draft is `draft`; action send is
`draft`, then `send` with its `id`, both after the one yes. The script cannot forward: a forward
becomes a new mail with `draft` (subject "Fwd: <subject>", the original text quoted below the new
one) and, for send, `send`; say that the original's attachments are missing and name them.

- `draft --to '<addresses>' --cc '<…>' --bcc '<…>' --subject '<text>' --body-file '<file>' --attach '<file>'`
  saves a draft in the Drafts folder and gives its `id` and `created`. Several addresses in one
  option, separated by `;`. `--attach` once per file. Write the text to a file first; `--body`
  takes short text. To answer a mail, `--reply-to '<id>'` (with `--reply-all` for everyone): the
  draft keeps the thread and the quote; `--to`, `--cc`, `--subject` then replace what Outlook
  filled in.
- `send --id '<draft id>'` sends one draft from the Drafts folder. It refuses when `setup/tools.md`
  lacks `send: allowed` under `## mail`. The answer carries `requested`, not the send time.
- **Sent or not** ([sent-and-store.md](../sent-and-store.md)): `search --folder sent --subject '<subject>'
  --since '<day of the draft>'`, and `read` the hit for its `message_id`; the hit's `sent` is the send
  time.
- `save --id '<id>' --dir '<folder>' --format msg` stores the mail as an Outlook file with its
  attachments; `--format md` writes Markdown with From, To, Cc, Date, Subject, Message-ID, Thread
  and the body, and lists the attachments it leaves out under `attachments_missing`. Say which ones are
  missing.

## Sort

- `move --id '<id>' --to '<folder>'`, `category --id '<id>' --name '<category>'` (adds, keeps the others),
  `create-folder --parent '<folder>' --name '<name>'` (an existing folder is reused).
- A sort plan runs in one call: write the steps to a JSON file in the working folder and run
  `plan --file '<file>'`. Each step is one of
  `{"action": "create-folder", "parent": …, "name": …}`, `{"action": "move", "id": …, "to": …}`,
  `{"action": "category", "id": …, "name": …}`, in order under `"steps"`. Name each mail by the
  `id` it had before the plan; the script follows it after a move. The answer gives each step's
  result; a failed step does not stop the others.
- The script refuses moves into the trash, junk, outbox or a folder that holds no mail (calendar,
  contacts), moves out of the archive, and new folders there. It has no command to remove a mail or a folder.
