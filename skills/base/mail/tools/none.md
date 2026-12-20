# Tool: none

No mailbox is connected. Mails come in as text pasted into the chat or as `.eml` files in the
working folder.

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

**Write:** after the yes, give the mail as text to copy: To, CC, BCC and subject on their own
lines, then the text, then the attachments by file name for the user to add. The user sends it.
