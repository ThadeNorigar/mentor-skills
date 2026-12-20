# Tool: softeria

Microsoft 365 (Outlook in the browser, the new Outlook, Exchange Online) through the MCP server
ms-365-mcp-server by Softeria, signed in through the company's own Entra app. Its tools carry the
server name in front, such as `mcp__ms365__list-mail-messages`; the server name differs per setup,
the tool names stay. The server runs with the tool list from the skill catalogue, which holds no
tool that deletes.

- **Read:** yes: what's new, by sender, thread and period, in every folder of the user's mailbox.
- **Attachment:** not by path. A mail with an attachment becomes the `.eml` draft
  ([write.md](../write.md)).
- **Send:** yes, without an attachment, after the yes.
- **Sent or not:** the folder `sentitems`, with `internetMessageId` and `sentDateTime`.
- **Store:** `.eml` for a mail without any attachment, Markdown for one with attachments (below).

## Read

- **Folders:** `list-mail-folders` gives each folder's `id` and `displayName`. Instead of an `id`,
  `mailFolderId` takes the names `inbox`, `sentitems`, `drafts`, `archive`.
- **Search:** `list-mail-messages` searches every folder, `list-mail-folder-messages` one folder
  (`mailFolderId`). Both take either `search` or `filter`, never both in one call:
  - `search`: KQL, the whole value in double quotes, such as `"from:brandt"`, `"subject:Angebot"`,
    `"to:t.brandt@brandt-moebel.example sent>=2026-12-14"`.
  - `filter`: OData, such as `isRead eq false`, `receivedDateTime ge 2026-12-14T00:00:00Z`,
    `conversationId eq '<id>'`, joined with `and`.
  - Also `top` (default 10, up to 1000) and `orderby`. A period runs from `T00:00:00` of its first
    day to `T23:59:59` of its last day, in UTC (`Z`), converted from the user's time zone. Each hit carries
  `id`, `subject`, `from`, `toRecipients`, `ccRecipients`, `receivedDateTime`, `isRead`,
  `hasAttachments`, `conversationId`, `internetMessageId` and `bodyPreview`. Leave out hits in
  Deleted Items, Junk Email and Drafts unless the user asks for them.
- **Read:** `get-mail-message` with the hit's `id` as `messageId`; with `expand: attachments` it
  also names the attachments. Never `get-mail-message-mime` for reading.
- **Thread:** one hit, then `list-mail-messages` with `filter` `conversationId eq '<its
  conversationId>'`: the whole conversation, sent folder included. Sort it oldest first.
- **Mailboxes:** the tools above read the user's own mailbox. A shared mailbox under
  `shared-mailboxes`: `list-shared-mailbox-messages` and `get-shared-mailbox-message` with its
  address as `userId`, never with another address (SKILL.md, **Reading rules**). Without these tools
  in this session, say in one sentence that the shared mailbox is not connected.

| Request | Calls |
|---|---|
| What's new | `list-mail-folder-messages` with `mailFolderId: inbox`, `filter: isRead eq false` |
| From a sender | `list-mail-messages` with `search: "from:<name or address>"` |
| Thread | one hit, then `list-mail-messages` with its `conversationId` |
| Period | `list-mail-messages` with `filter` on `receivedDateTime` (`ge` and `le`) |

## Write

Only after the yes (SKILL.md, step 5). A mail with an attachment never goes through this tool: it
becomes the `.eml` draft ([write.md](../write.md)). Never `add-mail-attachment`, never `attachments`
with `contentBytes`, never `upload-attachment-from-file`: each would pass the file through you or
leave the way the skill set fixes.

- Recipients as Graph lists: `toRecipients`, `ccRecipients`, `bccRecipients`, each
  `[{"emailAddress": {"address": "<address>"}}]`. The text under `body` as
  `{"contentType": "text", "content": "<text>"}`.

| Action | Call |
|---|---|
| Reply, send | `reply-mail-message` with the replied mail's `id` as `messageId`, `body` `{"comment": "<text>", "message": {"ccRecipients": […], "bccRecipients": […]}}`; it quotes the original itself |
| Reply, draft | `create-reply-draft` with the same `messageId` and `body` |
| New mail, send | `send-mail` with `body` `{"message": {subject, body, toRecipients, ccRecipients, bccRecipients}, "saveToSentItems": true}` |
| New mail, draft | `create-draft-email` with `body` `{subject, body, toRecipients, ccRecipients, bccRecipients}` |
| Send a draft | `send-draft-message` with the draft's `id`, only after a yes to exactly that draft |
| Forward | `forward-mail-message` with `messageId`, `body` `{"comment": "<text>", "toRecipients": […]}`; the original's attachments go along |
| Forward, draft | `create-forward-draft` with the same `messageId` and `body` |

## Sent or not

[sent-and-store.md](../sent-and-store.md): `list-mail-folder-messages` with `mailFolderId:
sentitems` and `search` `"to:<address> sent>=<YYYY-MM-DD of the start>"` (`cc:` for a person in
copy, `subject:<word>` for the subject). Each hit's `sentDateTime` is the send time in UTC, its
`internetMessageId` the Message-ID. `get-mail-message` on a hit shows its text and attachments.

## Store

[sent-and-store.md](../sent-and-store.md), with one difference: this tool gives the mail's source.

- **Without attachments:** first `get-mail-message` with `expand: attachments`. Only when it lists
  no attachment at all, also no inline one such as a logo in the signature:
  `get-mail-message-mime` with the mail's `id` as `messageId` gives the whole mail as text under
  `rawResponse`. Write that text unchanged into `<YYYY-MM-DD> <subject>.eml` (name rule as there).
  An `.eml` opens in every mail program.
- **With attachments**, inline ones included, or when the answer carries `contentBytes` or a part in
  base64: the source would pass through you as base64. Markdown as in sent-and-store.md, the
  attachments named as not stored. Never `download-bytes-to-file`.

## Sort

[sort.md](../sort.md), only after the yes to the whole plan.

- **Move:** `move-mail-message` with `messageId` and `body` `{"destinationId": "<folder id or
  name>"}`. The moved mail gets a new `id`, given in the answer.
- **Category:** `update-mail-message` with `body` `{"categories": [<the mail's categories>,
  "<new>"]}`: the list replaces the old one, so keep the existing ones in it.
- **New folder:** `create-mail-folder` with `body` `{"displayName": "<name>"}` for a folder on the
  top level, `create-mail-child-folder` with the parent as `mailFolderId` for a subfolder; take the
  new `id` from the answer.
- Never `delete-mail-message`, never a move into `deleteditems` or `junkemail`, never a move of a
  mail out of `archive` or its subfolders.
