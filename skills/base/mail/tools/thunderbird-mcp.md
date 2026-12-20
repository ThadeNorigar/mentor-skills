# Tool: thunderbird-mcp

Thunderbird through the MCP server thunderbird-mcp. Its tools carry the server name in front, such
as `mcp__thunderbird__searchMessages`; the server name differs per setup, the tool names stay.
Reading uses four tools: `listFolders`, `searchMessages`, `searchByThread`, `getMessage`.

- **Folders:** `listFolders` gives each folder's `path` (`imap://…/INBOX`) and `type` (`inbox`,
  `sent`, `archive`, …). Call it once and take the paths from there.
- **Search:** `searchMessages` with `query` and optional `folderPath`, `startDate`, `endDate` (ISO,
  such as `2026-12-17T00:00:00`), `unreadOnly`, `maxResults`. Words in `query` must all match;
  `from:`, `subject:`, `to:`, `cc:` limit a word to that field. `query: ""` matches all. Without
  `folderPath` it searches every folder. Each hit carries `id`, `threadId`, `folderPath`, `author`,
  `subject`, `date`, `read` and a short `preview`.
- **Read:** `getMessage` with the hit's `id` as `messageId` and its `folderPath`. It gives the body
  and the attachment names.
- **Thread:** `searchByThread` with `messageId` and `folderPath` finds the thread inside one folder.
  The user's own replies lie in the sent folder: search there too, with `subject:` and the subject
  without "Re:", "AW:", "Fwd:", and keep the hits with the same `threadId`.

| Request | Calls |
|---|---|
| What's new | `searchMessages` with `query: ""`, inbox `folderPath`, `unreadOnly: true` |
| From a sender | `searchMessages` with `from:<name or address>`, no `folderPath` |
| Thread | one hit, then `searchByThread` in its folder and the sent-folder search above |
| Period | `searchMessages` with `query: ""`, `startDate` (and `endDate`), no `folderPath` |

Read with `getMessage` the mails you summarise; for a list the hits are enough.
