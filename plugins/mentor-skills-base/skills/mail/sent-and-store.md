# Sent or not, and store a mail

For a question whether or when a mail went out, and for filing a mail in a folder, asked by the
user or by another skill. Paths are relative to the working folder; the tool file names the calls.
Neither changes anything in the mailbox.

## Sent or not

"Did my offer to Brandt go out?", "When did I send it?", or a skill that needs the send time: a
follow-up deadline starts then.

1. **The mail.** Recipient, subject or thread, and what the mail is (the offer, the reply with the
   floor plan). Search from the time the draft was made, when this conversation or the asking skill
   knows it; otherwise from the day the user names; otherwise 30 days back.
2. **Search the sent folder**, only that folder, with the tool file's call: the recipient in To or
   CC, the same thread or the subject without "Re:", "AW:", "Fwd:", dated on or after the start.
   Read each hit to check it is that mail: its text or attachment is what was asked about. A mail
   that only announces it, a draft and a mail in the outbox are not sent.
3. **The result**, as the first line of the answer:
   - **Sent:** day and time in the user's local time, recipient, subject, and the Message-ID where
     the tool gives one. Several hits: the earliest after the start counts; name the others.
     German model: „Versendet: 19.12.2026, 09:14 Uhr, an Tobias Brandt, „Re: Anfrage
     Büroeinrichtung“, Message-ID <angebot-1@kontor-sommer.example>“.
   - **Not sent:** German „Nicht versendet“, and since when you searched. No date and no guess. A
     related mail (one that announces it, a draft) gets one sentence after the result line.
   Times ending in `Z` are UTC: convert them to the zone of the `country` in `setup/preferences.md`
   (Germany: UTC+1 in winter, UTC+2 in summer).
4. **No sent folder** (`tool: none`, or the mailbox is not connected): say in one sentence that you
   cannot see what went out, and ask once whether and when the user sent it. Their report counts:
   "it's out" without a day means today, "the day before yesterday" means that date. Result line:
   **Sent (reported):** the date, German „Versendet (von Ihnen gemeldet): 18.12.2026“. Until they
   report it, the result is **Not sent**.

## Store a mail

On request ("file Brandt's mail in vorgaenge/brandt/"): one file per mail in the folder the user or
the asking skill names, a folder on disk inside the working folder; create it if it is missing. A
folder in the mailbox ("put it in the Kunden folder in Outlook") is moving, which this skill does not
do: say so in one sentence. When you cannot tell which is meant, ask.

- **Format:** the tool file names it where it differs: outlook-com writes `.msg` or Markdown
  itself; softeria gives a mail without attachments as `.eml` source. Otherwise you write Markdown
  with your file tools. Never write a source with attachments in it (`rawSource`, MIME), never copy
  an `.eml` file, never save or decode an attachment: all of them would pass through you as base64.
- **Name:** `<YYYY-MM-DD> <subject>.md`, with the mail's date and the subject without
  `: / \ ? * " < > |`. An existing name gets " (2)".
- **Content**, the head lines from the tool or the `.eml` head; the lines Cc and Attachments only
  when there are any:

  ```markdown
  # <subject>

  - From: <name> <address>
  - To: <name> <address>, …
  - Cc: <name> <address>, …
  - Date: <YYYY-MM-DD HH:MM in the user's local time>
  - Subject: <subject>
  - Message-ID: <Message-ID, or "-" when the tool gives none>
  - Thread: <subject without "Re:", "AW:", "Fwd:">
  - Attachments (not stored in this file): <file names>

  <the body text>
  ```

- **Then** one sentence: where the file lies. For Markdown, also that the original attachments are
  not in it, by file name; the user saves them from the mail program. A `.msg` keeps them.
