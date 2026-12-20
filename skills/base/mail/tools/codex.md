# Tool: codex-gmail, codex-outlook

The Codex plugins for Gmail (`codex-gmail`) and Outlook (`codex-outlook`): connectors hosted by
OpenAI that Codex offers as tools. Their tool names come from the plugin and can change: use the
mail tools whose descriptions fit each step below, by those descriptions. Codex asks the user to
approve a call unless they set it otherwise; that approval is no yes to a mail (step 5 of SKILL.md
still holds).

- **Read:** yes: by sender, subject and period; a thread where the plugin offers one, otherwise by
  subject.
- **Attachment:** the plugin takes no file from disk. A mail with an attachment becomes the `.eml`
  draft ([write.md](../write.md)).
- **Send:** yes, without an attachment, after the yes.
- **Sent or not:** the sent folder, as far as the plugin can search it (Gmail `in:sent`, Outlook
  "Sent Items"); if it cannot, the user reports the send.
- **Store:** Markdown ([sent-and-store.md](../sent-and-store.md)).

## Read

- **Mailboxes:** the plugin reads the account the user signed in with: that is their own mailbox.
  Shared mailboxes only when the plugin names them and they are under `shared-mailboxes`.
- **Search:** the plugin's search tool, with the words of the request: sender, subject words,
  period. Gmail takes `from:`, `subject:`, `after:YYYY/MM/DD`, `before:YYYY/MM/DD`, `in:sent`;
  Outlook takes the fields its tool names. Leave out hits from trash, junk and drafts unless the
  user asks for them.
- **Read:** open a mail with the plugin's tool for one message, after the **Reading rules**.

## Write

Only after the yes (SKILL.md, step 5).

- Recipients, subject and text into the plugin's draft or send tool. If it has no field for CC or
  BCC and the mail needs one, make the mail an `.eml` draft instead and say why in one sentence.
- A mail with an attachment never goes through the plugin: `.eml` draft. Never pass a file's
  content, base64 or text, to the plugin.
- **Send:** the plugin's send tool, or its draft tool and then its tool to send that draft. **Draft:**
  only the draft tool.
- **Forward:** a new mail with "Fwd: <subject>" and the original text quoted below the new one; say
  that the original's attachments are missing and name them.

## Sent or not

[sent-and-store.md](../sent-and-store.md): search the sent folder with the recipient and the
subject from the start time, and open the hit for its date and, where given, its Message-ID. A plugin
without access to sent mails: step 4 there, the user reports.

## Store

Markdown from the opened mail ([sent-and-store.md](../sent-and-store.md)).

## Sort

Only with a plugin tool that moves a mail or sets a label, after the yes to the whole plan
([sort.md](../sort.md)). Without one, say in one sentence that this plugin cannot sort. Never a tool
that deletes, moves into the trash or out of the archive, or empties a folder.
