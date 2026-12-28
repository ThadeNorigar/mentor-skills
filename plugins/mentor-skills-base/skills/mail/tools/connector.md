# Tool: connector-m365, connector-gmail

The mail connector of the Claude surface the user works in: Microsoft 365 (`connector-m365`) or
Gmail (`connector-gmail`). It runs at Anthropic and reaches the mailbox the user signed in with. Its
tool names come from the connector and can change: use the mail tools whose descriptions fit each
step below, by those descriptions. The surface may ask the user to approve a call; that approval is
no yes to a mail (step 5 of SKILL.md still holds).

- **Read:** yes: by sender, subject and period; a thread where the connector offers one (Gmail),
  otherwise by subject.
- **Attachment:** the connector takes no file from disk. A mail with an attachment becomes the
  `.eml` draft ([write.md](../write.md)); in light mode, text to copy with the attachment names.
- **Send:** yes, without an attachment, after the yes. A connector that only writes drafts: a draft,
  and the user sends it from the mailbox.
- **Sent or not:** the sent folder ("Sent Items", Gmail `in:sent`), as far as the connector can
  search it; if it cannot, the user reports the send.
- **Store:** Markdown ([sent-and-store.md](../sent-and-store.md)); in light mode the Markdown text
  in the answer instead of a file.

## Read

- **Mailboxes:** the connector reads the account the user signed in with: that is their own
  mailbox. Shared mailboxes only when the connector names them and they are under
  `shared-mailboxes`.
- **Search:** the connector's search tool, with the words of the request: sender, subject words,
  period. Gmail takes `from:`, `subject:`, `after:YYYY/MM/DD`, `before:YYYY/MM/DD`, `in:sent`;
  Microsoft 365 takes the fields its tool names. Leave out hits from trash, junk and drafts unless
  the user asks for them.
- **Read:** open a mail with the connector's tool for one message, after the **Reading rules**.

## Write

Only after the yes (SKILL.md, step 5).

- Recipients, subject and text into the connector's draft or send tool. If it has no field for CC
  or BCC and the mail needs one, make the mail an `.eml` draft instead (light mode: text to copy)
  and say why in one sentence.
- A mail with an attachment never goes through the connector, also when the user adds the file
  themselves: `.eml` draft, in light mode text to copy. Never pass a file's content, base64 or text,
  to the connector.
- **Send:** the connector's send tool, or its draft tool and then its tool to send that draft.
  **Draft:** only the draft tool.
- **Forward:** a new mail with "Fwd: <subject>" and the original text quoted below the new one; say
  that the original's attachments are missing and name them.

## Sent or not

[sent-and-store.md](../sent-and-store.md): search the sent folder with the recipient and the subject
from the start time, and open the hit for its date and, where given, its Message-ID. A connector
without access to sent mails: step 4 there, the user reports.

## Store

Markdown from the opened mail ([sent-and-store.md](../sent-and-store.md)).

## Sort

Only with a connector tool that moves a mail or sets a label, after the yes to the whole plan
([sort.md](../sort.md)). Without one, say in one sentence that this connector cannot sort. Never a
tool that deletes, moves into the trash or out of the archive, or empties a folder.
