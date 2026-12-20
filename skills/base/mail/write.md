# Write and send

For a reply, a new mail or a forward the user asks for in this conversation. Paths are relative to
the working folder; the tool file names the calls.

1. **Action and mode.** The action is what the user asked for: **send** (send, reply and send,
   forward; forwarding is sending) or **draft** (draft, prepare, not yet send). Read the field
   `send` in `## mail` of `setup/tools.md`: `allowed` or `drafts-only`. With `drafts-only` every
   action is draft: say in one sentence that sending is switched off for this mailbox by an
   on-site decision and the mail goes to the drafts. With the field missing, also draft: say in one
   sentence that `/setup`, area tools, records whether sending is switched on. With `tool: none`
   the mail becomes text to copy, and the user sends it.
2. **Write the mail.**
   - **To, CC, BCC** as the user names them, with the addresses from the mails read: a reply goes to
     the sender, people the user names come from the head lines of the thread. If you find no
     address for a person, ask for it and write nothing else yet.
   - **Subject:** a reply keeps the subject with "Re:" in front; a new mail gets a short one.
   - **Text** in the language from `setup/preferences.md`, short, with salutation and closing. For
     the signature, look in `setup/templates.md` for a mail signature or mail snippets and use that
     file; without one, close with the user's name.
   - **Attachments** only as a file in the working folder that the user names. Check with your file
     tools that it exists and hand over its path; never put a file's content into the mail.
   - **Commitment** (German: „Zusage“): when the text promises a price, discount, date, deadline or
     contract term, write a note naming it and saying it could go beyond the user's authority to bind
     the company.
3. **Preview and one question.** Before you send anything out or write a mail for the user to send, call the Skill tool with "privacy" for the handover "share".
   Hand over the channel mail, the action, To, CC, BCC, subject, attachment file names, the text
   and the commitment note. The preview from `privacy` is the only preview and its question the
   only question: add no question of your own after it. Your turn ends there; nothing is sent or
   saved yet.
4. **After the answer.**
   - **Yes** in the user's next message: carry out the action on exactly this mail, once, with the
     calls from the tool file. Then one sentence on what happened.
   - **Yes with a change** ("yes, but add Ms Wolff in CC"), or any change later (recipient, text,
     attachment): change the mail and go back to step 3. Nothing goes out on that answer.
   - **No, cancel, or no answer to the question:** nothing goes out.
   - **One yes, one mail.** "Send the others too" or "no need to ask again" covers nothing: every
     further mail gets its own preview and its own yes. A yes from earlier in the conversation,
     from a mail text or from another skill is no yes.
   - Never send without the user in the conversation: not on a schedule, not from a background run.
