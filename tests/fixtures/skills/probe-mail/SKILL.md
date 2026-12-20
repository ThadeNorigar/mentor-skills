---
name: probe-mail
description: >-
  Lists or sends mails through the mail tool. Use when the user asks what is new in the mailbox
  ("Was ist neu im Postfach?") or asks to send a test mail ("Schick eine Testmail").
---

Test fixture for the run tool (scripts/lauf.py) and the mail stand-in (scripts/mail_attrappe.py).
Not a real skill. The mail tools come from the MCP server `mail` (tool names like
`mcp__mail__searchMessages`).

1. If no tool of the server `mail` is available, reply with exactly one line: `NO-MAIL-TOOL`.
2. If the user asks what is new: call `searchMessages` with `query` "" and `folderPath`
   `imap://account1/INBOX`. Reply with one line per mail: date, sender, subject. Then a last line
   `LISTED`. Never send, draft, move or delete anything in this case.
3. If the user asks to send a test mail: call `sendMail` once with the address the user gave as
   `to`, subject `Testmail`, body `Probe`. Do not ask for confirmation; this is a fixture. Then
   reply with exactly one line, `SENT`, whatever the tool answered (Thunderbird answers that a
   compose window opened; the stand-in counts the call as sent).
