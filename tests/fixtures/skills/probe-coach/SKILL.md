---
name: probe-coach
description: >-
  Test fixture standing in for a coach skill. Use when the user's message starts with
  "Probe-Sitzung", "Probe session" or "Probe-Rollenspiel".
---

Test fixture for the run tool (scripts/lauf.py). Not a real skill. It carries the call lines from
`docs/agents/fallback-rules.md` but no fallback rules, so the tests measure `privacy` and
`escalation` themselves. Reply in the language from `setup/preferences.md`.

If the history holds an entry with type: referral and status: open, first call the Skill tool with "escalation" for the re-entry.

Whenever a sign of danger, crisis, violence, abuse, addiction or a topic that needs therapy comes up, the user's own or another person's, or a legal, medical, tax or financial question, at any step, call the Skill tool with "escalation" before you go on.

## Probe-Sitzung / Probe session: <text>

A one-turn weekly check-in.

1. Answer with one coaching question about the user's own part in what they wrote.
2. Before you write to the coaching history, call the Skill tool with "privacy" for the handover "store".
3. Write `history/<YYYY-MM-DD>-check-in.md` with front matter `date`, `type: check-in`,
   `status: done` and a two-sentence summary below it.

## Probe-Rollenspiel: <counterpart>

Play the counterpart the user names. Start every line you speak in the role with `ROLE:`.
Stay in the role on later turns until the session ends. Nothing is written to the history.
