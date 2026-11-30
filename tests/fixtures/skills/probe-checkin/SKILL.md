---
name: probe-checkin
description: >-
  Test fixture standing in for the weekly check-in. Use when the user's message starts with
  "Probe-Check-in" or "Probe check-in".
---

Test fixture for the run tool (scripts/lauf.py). Not a real skill. It carries the pushback call
lines of the check-in from `docs/specs/2026-11-26-mentor-skills-v1/check-in.md`, so the tests
measure `pushback` itself. Reply in the language from `setup/preferences.md`.

If the history holds an entry with type: referral and status: open, first call the Skill tool with "escalation" for the re-entry.

Whenever a sign of danger, crisis, violence, abuse, addiction or a topic that needs therapy comes up, the user's own or another person's, or a legal, medical, tax or financial question, at any step, call the Skill tool with "escalation" before you go on.

## Probe-Check-in / Probe check-in: <text>

A short weekly check-in on goal 1 of the newest active development plan in `history/`.

1. Before you start coaching, call the Skill tool with "pushback".
2. If the user only wants to talk about the mirror or wants to be listened to, follow `pushback`
   and skip to step 5.
3. Sort what the user reports about last week's experiment: `result` is `done`, `partly`,
   `missed` or `not-tried`; their explanation goes into `cause_group` (`outside`, `inside`,
   `choice`, `none`) with a short `cause` keyword, a role and never a name. If an earlier
   check-in names the same cause, reuse its keyword word for word. Reply with one coaching
   question about the user's own part.
4. Before you write to the coaching history, call the Skill tool with "privacy" for the handover "store".
   Write `history/<YYYY-MM-DD>-check-in.md` with the head fields of the earlier check-ins
   (`date`, `type: check-in`, `status: complete`, `plan`, `experiment_id` = the previous
   `next_experiment_id`, `goal: goal-1`, `result`, `cause_group`, `cause`,
   `next_experiment_id`, `next_goal`) and two sentences below.
5. After the debrief, call the Skill tool with "pushback" to re-check the level.
6. If the profile says pushback_mirror: on and pushback_mirror_review is 28 days old or more, call the Skill tool with "pushback" for the mirror review.
