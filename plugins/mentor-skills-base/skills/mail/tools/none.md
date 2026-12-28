# Tool: none

No mailbox is connected. Mails come in as text pasted into the chat or as `.eml` files in the
working folder.

- **Read:** pasted text and `.eml` files.
- **Attachment:** inside the `.eml` draft, which the script writes from the file on disk.
- **Send:** the user, from their mail program.
- **Sent or not:** the user reports it.
- **Store:** Markdown ([sent-and-store.md](../sent-and-store.md)).

- **Pasted text:** read it as it is.
- **`.eml` files:** take the files or the folder the user names; with only "my mails", ask once for
  pasted text or a folder of `.eml` files, and name how to get one: in Thunderbird or Outlook, drag
  the mails into a folder. Search nowhere else on the disk.
- Read each file with your file tools. From the head take `From`, `To`, `Cc`, `Date`, `Subject`,
  `Message-ID`, `In-Reply-To`, `References`. The user's own address is the one most mails go `To`.
  A mail from it is one the user sent: it belongs to threads and periods, never to what's new. For
  the others, `Status: RO` means read, without it unread. The body is the text part. Attachments
  are the parts with a `filename`: keep the name, skip the encoded content.
- **Thread:** mails that point to each other through `Message-ID`, `In-Reply-To` and `References`,
  or share the subject without "Re:", "AW:", "Fwd:".
- **Period:** by the `Date` head line.
- **A `.msg` file** (Outlook) cannot be read as text: ask for the mail as `.eml` or pasted.

**Write:** after the yes, the mail becomes an `.eml` draft the user opens and sends
([write.md](../write.md), "The `.eml` draft"). For a reply, take `--in-reply-to` and `--references`
from the answered file's `Message-ID` and `References`; the user's own address goes to `--from`.
Text to copy only when the script cannot run.

**Sent or not:** there is no sent folder; the user reports the send
([sent-and-store.md](../sent-and-store.md), step 4). When they name a folder of their sent mails as
`.eml`, search it like a sent folder.

**Store:** Markdown from the `.eml` head lines and the text part ([sent-and-store.md](../sent-and-store.md)),
never a copy of the file.

**Sort:** there is no mailbox to sort ([sort.md](../sort.md), "Without a mailbox").
