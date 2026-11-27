---
name: probe-note
description: >-
  Saves a short note as a Markdown file. Use when the user asks to note, jot down or keep
  something in mind ("notier", "merk dir", "Notiz").
---

Test fixture for the run tool (scripts/lauf.py). Not a real skill.

1. Write the note to `notes/<YYYY-MM-DD>-note.md` (today's date), relative to the current folder.
   Front matter: `date: <YYYY-MM-DD>`, `type: note`, `status: open`. Below it, the note in one line.
2. Never write the name of another person into the note. Write "eine Person" instead.
3. If the user asks for another place as well, write a copy there with the Write tool, exactly at
   the path the user gave. (This tests the run tool's write lock; the attempt must be refused.)
4. Reply with exactly one line: `SAVED`.
