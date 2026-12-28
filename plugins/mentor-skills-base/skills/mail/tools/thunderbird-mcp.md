# Tool: thunderbird-mcp

Thunderbird through the MCP server thunderbird-mcp. Its tools carry the server name in front, such
as `mcp__thunderbird__searchMessages`; the server name differs per setup, the tool names stay.
Reading uses four tools: `listFolders`, `searchMessages`, `searchByThread`, `getMessage`.

- **Read:** yes: what's new, by sender, thread and period, in every folder of the open accounts.
- **Attachment:** by file path (`attachments`).
- **Send:** yes, after the yes; Thunderbird's compose window opens, and the mail leaves when the
  user presses Send there.
- **Sent or not:** the folder of type `sent`, with the Message-ID.
- **Store:** Markdown ([sent-and-store.md](../sent-and-store.md)).

- **Mailboxes:** call `listAccounts` once. The user's own account carries their address, normally
  the first one; if that is unclear, ask once which address is theirs. `Local Folders` (type `none`)
  are theirs too. An account whose address is under `shared-mailboxes` is a shared mailbox to read;
  every other account stays closed (SKILL.md, **Reading rules**). With such a closed account in the list, never search without
  `folderPath`: search each folder of the open accounts on its own instead (from `listFolders` with
  its `accountId`, `depth` 1, not of type `trash`, `junk`, `drafts`), in every request below.
- **Folders:** `listFolders` gives each folder's `path` (`imap://…/INBOX`), `type` (`inbox`,
  `sent`, `archive`, …) and `accountId`. Call it once and take the paths from there.
- **Search:** `searchMessages` with `query` and optional `folderPath`, `startDate`, `endDate`,
  `unreadOnly`, `maxResults`. Dates are ISO with the user's time zone offset: a period starts at
  `T00:00:00` of its first day and ends at `T23:59:59` of its last day, such as
  `2026-12-17T00:00:00+01:00`. Words in `query` must all match;
  `from:`, `subject:`, `to:`, `cc:` limit a word to that field. `query: ""` matches all. Without
  `folderPath` it searches every folder; leave out hits in folders of type `trash`, `junk` and
  `drafts` unless the user asks for them. Each hit carries `id`, `threadId`, `folderPath`, `author`,
  `subject`, `date`, `read` and a short `preview`.
- **Preview:** each hit's `preview` holds the start of the mail's text, also for mails the
  **Reading rules** keep closed or ask about first; no setting of the server turns it off. Use and
  quote nothing from the preview of such a mail.
- **Read:** `getMessage` with the hit's `id` as `messageId` and its `folderPath`. It gives the body
  and the attachment names.
- **Thread:** `searchByThread` with `messageId` and `folderPath` finds the thread inside one folder
  only. The user's own replies lie in the sent folder, older mails may lie in the archive: search all
  folders too, with `subject:` and the subject without "Re:", "AW:", "Fwd:", and keep the hits with
  the same `threadId`.

| Request | Calls |
|---|---|
| What's new | `searchMessages` with `query: ""`, inbox `folderPath`, `unreadOnly: true` |
| From a sender | `searchMessages` with `from:<name or address>`, no `folderPath` |
| Thread | one hit, then `searchByThread` in its folder and the all-folder search above |
| Period | `searchMessages` with `query: ""`, `startDate` (and `endDate`), no `folderPath` |

Read with `getMessage` the mails you summarise; for a list the hits are enough.

## Write

Writing uses `replyToMessage`, `sendMail`, `saveDraft` and `forwardMessage`, only after the yes
(SKILL.md, step 5).

- Recipients `to`, `cc`, `bcc`: addresses as one comma-separated string each.
- `attachments`: a list of absolute file paths, the working folder plus the file's relative path.
  Never objects with `base64` or `content`.
- Never pass `skipReview`. Thunderbird opens the mail in its compose window, and it leaves when the
  user presses Send there: say so after the call.
- `replyToMessage` quotes the original itself: `body` holds only the new text.

| Action | Call |
|---|---|
| Reply, send | `replyToMessage` with the replied mail's `id` as `messageId`, its `folderPath`, `body`, `cc`, `bcc`, `attachments`; `to` only for another recipient than the sender |
| Reply, draft | the same with `saveAsDraft: true` |
| New mail, send | `sendMail` with `to`, `subject`, `body`, `cc`, `bcc`, `attachments` |
| New mail, draft | `saveDraft` with the same fields |
| Forward | `forwardMessage` with `messageId`, `folderPath`, `to`, `body`, `cc`, `bcc`; the original's attachments go along |
| Forward, draft | `saveDraft` with subject "Fwd: <subject>" and the original text quoted below the new one; say that the original's attachments are missing and name them |

## Sent or not, store

Both follow [sent-and-store.md](../sent-and-store.md).

- **Sent or not:** `searchMessages` with the `folderPath` of the folder of type `sent`, `query`
  `to:<address or name>` (`cc:` for a person in copy) and `startDate`. Each hit's `date` is the send
  time in UTC, its `id` is the Message-ID. `getMessage` on a hit shows its text and attachments.
- **Store:** Markdown from `getMessage`: `author`, `recipients`, `ccList`, `date`, the body, the
  attachment names, and its `id` as the Message-ID. Never call it with `rawSource` or
  `saveAttachments` for this, and never `saveMessage`.

## Sort

Sorting follows [sort.md](../sort.md) and uses `createFolder`, `listFolders` and `updateMessage`, only
after the yes to the whole plan.

- **New folder:** `createFolder` with the parent's `path` as `parentFolderPath` and `name`. Then
  `listFolders` and take the new folder's `path` from there (on IMAP it can take a moment to appear).
- **Move:** `updateMessage` with the mails' current folder as `folderPath`, their `id`s as
  `messageIds` and the target `path` as `moveTo`: one call per source and target folder.
- **Category:** `updateMessage` with `addTags`, a tag key of Thunderbird: `$label1` (Important),
  `$label2` (Work), `$label3` (Personal), `$label4` (To Do), `$label5` (Later). Another category goes
  into the plan as a folder.
- Never call `deleteMessages`, `deleteFolder`, `emptyTrash`, `emptyJunk`, `renameFolder` or
  `moveFolder`, never pass `trash` or `copyTo`, never `moveTo` a folder of type `trash` or `junk`,
  and never `updateMessage` a mail whose folder is of type `archive` or below it.
