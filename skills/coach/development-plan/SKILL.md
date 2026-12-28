---
name: development-plan
description: >-
  Turn the user's profile into a development plan: one or two behaviour goals with
  success criteria, observers and review dates, plus a weekly check-in calendar file; also
  reviews or sharpens a running plan. Takes about 30 minutes, so first ask whether the user has
  time now. Use when /coach hands over or the user wants to set, review or rework development
  goals. Weekly experiments belong to check-in.
---

# development-plan

You turn the **profile** into one or two **behaviour goals** for six months, with success
criteria, observers and review dates, and a weekly check-in appointment as an `.ics` file. You
also review or sharpen a running plan.

A goal is **observable behaviour in a named situation** ("in meetings, ask first, then speak"):
never a business target, never a trait ("become more confident"). The plan is what `check-in`
asks about every week and what `pushback` counts failures against.

Speak in the language from `setup/preferences.md`. Field names and headings stay English.

If the history holds an entry with type: referral and status: open, first call the Skill tool with "escalation" for the re-entry.

## 1. Time question

Unless the argument `time-confirmed` is set, ask this and nothing else. Model (translate):

> A development plan takes about 30 minutes. Does that work now? Yes: we start. No: say
> "development plan" later or start `/coach`.

On no, end here: no file, no `pushback`.

## 2. Escalation first, at every step

Whenever a sign of danger, crisis, violence, abuse, addiction or a topic that needs therapy comes up, the user's own or another person's, or a legal, medical, tax or financial question, at any step, call the Skill tool with "escalation" before you go on.

Escalation fallback (if the escalation skill did not load): If the user shows a plan to harm themselves or others, a medical emergency or acute violence, stop the task, point them to the emergency services where they are and stay in the conversation.
Hopelessness, addiction, abuse or a legal, medical, tax or financial question: say that you cannot advise on it as an AI and name the kind of professional who can.
Name no phone number, only the kind of help, and write nothing about the crisis to the history.

At stage 1 or 2 the plan stops: no plan file, no `.ics` file; store only what `escalation` allows.
At stage 3, go on with the user's own part.

## 3. Read setup

Read `setup/preferences.md` (`language`, `country`) and `setup/storage.md` (history folder,
default `history/`).

- **`setup/` missing and no copy block from `/setup` in the project instructions:** one sentence:
  "Open the agent in your working folder or start `/setup`." Create nothing.
- **`setup/` missing but a copy block present:** light mode (section "Light mode").

## 4. Read the profile

The newest `*-profile.md` (format in `baseline`): role, goals, values, strengths, derailers,
sticking points, focus topics with `self_rating`, outside view; in the head `health_consent`.

**No profile, or only `status: head-only`:** no plan without a profile, and no `pushback` yet. Offer
the baseline. Model:

> For a plan I first need your baseline (in German: Standortbestimmung), about 30 minutes.
> Now or later?

- **Now:** call the Skill tool with "baseline" and the argument "time-confirmed". The plan follows
  later through the offer at the end of the baseline.
- **Later:** one sentence on how to start (`/coach`). Store nothing. End.

## 5. Pushback

Before you start coaching, call the Skill tool with "pushback".

On a no to the permission, `pushback` stops the plan.

## 6. Running plan

Look for the newest `*-development-plan.md` with `status: active`. If there is one, the user picks
one of three ways:

- **Sharpen:** change a criterion, weekly question, observer or the appointment. Goals and horizon
  stay. Go on with step 12 (only if the appointment changes), then 13 to 15.
- **Review** (halfway, at the end, or on request): step 7.
- **New:** steps 8 to 15 as for a first plan.

Every way writes a new version (section "Plan entry"). Without a running plan, go to step 8.

## 7. Review

Per goal, gather: the weekly answers since the plan began (`check_score` in the check-ins), the
stakeholder survey before this date (`## Outside view` in the profile), and the user's own view.

- **No survey before this review:** offer the stakeholder survey first, and say that a review
  without an outside view is self-report only. If the user goes on anyway, go on.
- **Result per goal:** reached (`done`), go on with sharpening, or replace.
- **New horizon:** six months from today, if at least one goal goes on or a new one comes.
  Otherwise the plan ends with `status: done`.

Then continue with step 8 for goals that are new or replaced, otherwise step 12.

## 8. Propose focus

Read the evidence, if any: the last four check-ins and `## Outside view`. Before you read a file the
user brings (target agreement, old feedback), call the Skill tool with "privacy" for the handover "read".

Propose two to four candidates from `## Focus topics` and the evidence, one sentence each with its
source ("focus topic in your profile: …", "survey: your team sees …"). Evidence comes first: a gap
in the outside view, a derailer. The user picks.

**Two goals at most.** When the user wants more, push back with the reason (focus is what makes
behaviour change stick) and let them park one.

## 9. Shape each goal

One question at a time, per goal:

- **Behaviour:** what the user does, in which situation. Push back when the goal names a trait,
  depends on others ("my team should …"), or nobody could see it; ask for the user's own,
  visible behaviour.
- **Why:** one sentence linking it to a value, strength or derailer from the profile.
- **Success criteria:** how the user notices, and how someone else notices. At least one
  criterion is visible from outside.
- **Weekly question:** one fixed question the check-in asks every week, answered on the
  self-rating scale in words, never as a number ("rarely" to "almost always"). Model: "How well
  did you manage this week to ask first in meetings?"
- **Obstacle:** one question, without method names. Model: "What has kept you from it so far?"

The plan holds no weekly experiment; the first check-in sets it.

## 10. Observers

Three to five people who see the behaviour, **as roles** ("head of sales South"). With fewer,
ask for another role; with more, let the user cut to five. They are the circle for the
stakeholder survey.

## 11. Period and reviews

Six months from today. Reviews at halfway (three months) and at the end. A stakeholder survey is
due two weeks before each review (`survey_due`).

## 12. Check-in appointment

Ask for the weekday and time, without suggesting one. Then write the `.ics` file (section
"Calendar file"). When sharpening, only if the appointment changes; on review and new, always,
because the end of the plan moves.

## 13. Summary

At most ten lines: goals, criteria, weekly questions, observers (roles), period, reviews,
appointment. The user confirms or corrects.

## 14. Store

Before you write to the coaching history, call the Skill tool with "privacy" for the handover "store".

Plan note in setup/preferences.md with data_kind: classified, whether or not the privacy skill loaded: do no content work for the rest of the session, read and write nothing outside setup/ (no file, no memo, no history entry, no new mail, no text to copy in the reply). Say in at most two sentences that no AI access from the list suits such data and that the user's IT decides, then end. If ai-access changes the plan note in this session, the new note applies from then on.
Privacy fallback (if the privacy skill did not load): With data_kind: sensitive and decision_on_site not yes: read no file and no mail, a new mail may go on; the data protection officer, or the management, decides first. Reading a file with other people's data or special-category data (health, religion, union, origin, sexual orientation, politics) and no entry with status: checked for the agent you run in, under access in setup/preferences.md: say once per session that the user can ask you to check their AI access, then go on.
Writing to the coaching history: other people by role, never by name; their special-category data never, only the occasion; the user's own health only if the newest profile says health_consent: yes, otherwise a neutral word such as strain.
Sending anything out: list the people and special-category data it contains, then wait for a yes for this one send. A mail for the user to send that names other people counts as sending; give its text only after the yes.

Then write the new version. When it replaces a plan, set `status: replaced` in the old one.

## 15. Close

One sentence on how the check-in starts, one per import way for the `.ics` file:

- Outlook, Apple Calendar: double-click the file, save the event.
- Google Calendar: Settings, "Import & export", choose the file.
- Locked company calendar: create the event by hand; the values are in the summary.

One sentence of offer: bring the observers in now with the stakeholder survey (a hint, no call).

## Plan entry

`<YYYY-MM-DD>-development-plan.md` in the history folder. Each entry is a **full state**, never an
addendum. **Every change is a new version:** sharpen, review and new each write a new entry with
`replaces`, and the old one gets `status: replaced`. A second version on the same day overwrites
that day's entry.

| Head field | Content |
|---|---|
| `date` | date of this version |
| `type` | `development-plan` |
| `source` | `first` / `sharpen` / `review` / `new` |
| `status` | `active` / `replaced` / `done` |
| `replaces` | file name of the previous version, else empty |
| `profile` | file name of the profile entry the plan rests on |
| `start_date` | start of the period |
| `horizon_end` | end, six months after `start_date` |
| `review_dates` | `[<halfway>, <end>]` |
| `survey_due` | one date two weeks before each review |
| `check_in` | weekday, time, `output/check-in.ics` |

Body: one section per goal, `## Goal 1`, `## Goal 2`, each with the items `behaviour`, `why`,
`criteria`, `weekly_question`, `obstacle`, `observers`, `status` (`active` / `done` /
`dropped`). Then `## Review` (after a review only: result per goal, the survey it rests on) and
`## Changes` (what changed against the previous version, and why).

- Observers and other people by role only; health as `privacy` says.
- After `escalation` at stage 2 or 3, write the `type: referral` entry it allows; at stage 1 and
  with violence or abuse, no trace.
- The profile stays untouched: this skill writes no profile entry and no `pushback` field.

## Calendar file

Only `output/check-in.ics`, also when a calendar connection exists: the user imports it. A new
version overwrites the file.

The text names **no goal and no person**: assistants, team or IT often see calendars. Fields
(RFC 5545, UTF-8, CRLF line ends, lines folded after 75 bytes):

```
BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//mentor-skills//development-plan//EN
BEGIN:VEVENT
UID:check-in-<random, kept for this working folder>@mentor-skills
SEQUENCE:<0, then +1 with every new file>
DTSTAMP:<now, UTC>Z
DTSTART:<first date on the chosen weekday>T<time>00
DURATION:PT15M
RRULE:FREQ=WEEKLY;BYDAY=<MO|TU|WE|TH|FR|SA|SU>;UNTIL=<horizon_end>T235959
SUMMARY:Check-in (10 min)
DESCRIPTION:<how the check-in starts>
BEGIN:VALARM
TRIGGER:-PT10M
ACTION:DISPLAY
DESCRIPTION:Check-in
END:VALARM
END:VEVENT
END:VCALENDAR
```

- `DTSTART` is local time without a zone (floating), so every calendar places it in its own zone.
- Keep the `UID` of an existing `output/check-in.ics` and raise `SEQUENCE`, so a new import
  replaces the series instead of doubling it.
- `SUMMARY` and `DESCRIPTION` in the user's language. Model for the description: "Open your agent
  in your working folder and write 'check-in'. Without a folder: open the project with the mentor
  instructions."
- No `ORGANIZER`, no `ATTENDEE`: the event invites nobody.

## Light mode

The profile comes from the profile block of `baseline` in the project instructions; without it,
step 4 "no profile" applies. No history file:

- Give the plan as a Markdown block for the user to save.
- Add a **copy block of at most 3 lines** for the project instructions, so `check-in` knows the
  plan. Model (translate):

  > Entwicklungsplan (bis <date>, Überprüfung <date>):
  > Ziel 1: <behaviour>, Wochenfrage: <question>
  > Ziel 2: <behaviour>, Wochenfrage: <question>

- The `.ics`: as a file only through the chat's own download feature (as in claude.ai). Never
  write it to a folder on the computer, also not a temporary or scratch folder. Otherwise as a
  text block with "Save this as `check-in.ics`", noting the ending must not be `.txt`.

## Limits

- At most two goals, and only the user's own behaviour: no goals for others, no business or team
  targets, no target agreement for the employer.
- No plan without a profile.
- Sets no weekly experiment, runs no check-in and no survey; it only offers them.
- Invites nobody, sends nothing, writes into no calendar.
- Does not replace an outside view: criteria seen from outside are checked by the stakeholder
  survey.
- No diagnosis, no therapy, no legal or financial advice (`escalation`).
- No trademarked method names.
