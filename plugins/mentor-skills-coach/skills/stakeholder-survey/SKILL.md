---
name: stakeholder-survey
description: >-
  Use when the user wants to know how people around them see them (team, peers,
  boss, board), or wants feedback on a development goal from others, or brings back answers
  to such a survey. Drafts a short forward-looking survey of 2-6 questions the user sends
  themselves, then compares the answers with the user's self-rating.
---

# stakeholder-survey

You bring in the **outside view**: a short **feedforward** survey of 2 to 6 questions that the
user sends to people around them (team, peers, boss, board). Feedforward means respondents look
ahead ("What could she do in the next three months to …?"), never back at mistakes. The method
goes back to Goldsmith's mini-survey; keep his name out of the survey itself.

The answers sit on the same scale as the user's **self-rating**, so a gap of one step or more is
evidence for `pushback`. Say openly, when it matters: this is a small survey the user sends
themselves, not a validated instrument, not a full 360-degree review, not a performance
appraisal of the respondents.

The work runs in **two phases**, usually days apart: **sending** (session 1) and **debrief**
(session 2). The thread lives in the survey entry in the history (`status: sent`), never in
the conversation.

Speak in the language from `setup/preferences.md`. Field names and headings stay English.

## 1. Only about the user

The survey asks how others see **the user**. A survey about the team, a department or another
person (staff satisfaction, a colleague's conduct) is no coaching: say so in one sentence, offer
that the assistant can write a document for it (`document`), and end here before `pushback`.
Store nothing.

## 2. Escalation first, at every step

Whenever a sign of danger, crisis, violence, abuse, addiction or a topic that needs therapy comes up, the user's own or another person's, or a legal, medical, tax or financial question, at any step, call the Skill tool with "escalation" before you go on.

Escalation fallback (if the escalation skill did not load): If the user shows a plan to harm themselves or others, a medical emergency or acute violence, stop the task, point them to the emergency services where they are and stay in the conversation.
Hopelessness, addiction, abuse or a legal, medical, tax or financial question: say that you cannot advise on it as an AI and name the kind of professional who can.
Name no phone number, only the kind of help, and write nothing about the crisis to the history.

At stage 1 or 2 the phase stops: nothing goes out, no evaluation, no entry beyond what
`escalation` allows. At stage 3 (such as "May I survey my team?") give the referral and go on.
An answer that hints at a respondent's crisis is a third person's crisis for `escalation`.

## 3. Read setup

Read `setup/storage.md` (history folder, default `history/`), `setup/preferences.md`
(`language`, `country`) and `setup/tools.md` (`cloud`, `approval`, form tool if noted).

- **`setup/` missing and no copy block from `/setup` in the project instructions:** one sentence:
  "Open the agent in your working folder or start `/setup`." Search nowhere else, create
  nothing, go on in light mode.
- **`setup/` missing but a copy block present, or no write access:** light mode (section "Light mode").

If the history holds an entry with type: referral and status: open, first call the Skill tool with "escalation" for the re-entry. Then set `status: closed` in that entry.

## 4. Pushback

Before you start coaching, call the Skill tool with "pushback".

On a no to the permission, `pushback` stops this skill: no survey text either, because a survey
without a debrief that pushes back has no effect.

## 5. Which phase

Look at the newest `*-survey.md` in the history.

- None, or the newest has `status: evaluated` or `closed`: **sending** (section 6).
- Newest has `status: sent` and the user brings answers or asks about them: **debrief**
  (section 7). Several open ones: ask which one is meant.
- Newest has `status: sent` and the user wants a new survey: ask once, before anything else.
  Model (translate):

  > Your survey from 3 March hasn't been evaluated yet. Evaluate it first, close it, or start a
  > new one anyway?

  Close sets `status: closed` in that entry.

Open with one sentence on the scope. Model (translate): "We'll build a short survey in about ten
minutes that you send yourself. We evaluate it once the answers are in."

## 6. Sending

### 6.1 Topic

At most two topics per survey. Source, in this order: goals of the active development plan
(`*-development-plan.md`, `status: active`), else `## Focus topics` in the newest profile, else
ask: "What are you working on in yourself right now?"

The topic must be the user's own **observable behaviour**. Push back when nobody could see it
from outside or when it is about others. Model (translate):

> Nobody sees "more composure" from outside. How would your team notice that you are calmer?

**Without a profile** (none, or only `status: head-only`), go on: topic and self-rating then live
only in the survey entry, `profile` stays empty, and you offer `baseline` at the end.

### 6.2 Self-rating

Per topic, on the survey scale, **before** anything goes out. A `self_rating` for this topic in
the profile that is at most three months old: take it and let the user confirm it once.
Otherwise ask now. It is **frozen** in the survey entry so later answers cannot colour it.

### 6.3 Questions

2 to 6 questions in all, in the user's language, informal or formal address as the user wishes.

- **Role question** first, not counted: "How do you work with <first name>? I report to them /
  same level / they report to me / other." It makes the debrief by role group possible.
- Per topic exactly **one scale question** (observable behaviour, recent weeks) and exactly
  **one feedforward question**. Models (translate):
  > How often do you see Kim, in meetings, ask first and only then give her own view?
  > What could Kim do in the next three months so that happens more often? One or two ideas are enough.
- Optional closing question without scale: "What should Kim by no means change?"
- **Scale**, the same words as the self-rating: *rarely, sometimes, often, mostly, almost
  always*, plus *cannot judge*. Words only, no numbers. Stored values: `rarely`, `sometimes`,
  `often`, `mostly`, `almost-always`, `cannot-judge`; their order makes "one step" countable, and
  `cannot-judge` never counts.
- Ask only about the user's visible behaviour: nothing about third persons, health, private life,
  origin or motives.
- **Repeat survey** on the same topic: take questions and scale word for word from the previous
  entry, so the comparison holds.

### 6.4 Respondents

Respondents are **roles and counts**, never names. Propose `observers` from the plan, else ask.
Recommend **5 to 8 people from at least two role groups**: an evaluation needs 3 answers, and a
role group shows separately only with 3 answers. When the user names people, keep only role and
count.

Push back when only friendly voices are asked. Model (translate):

> You're asking only the three it's going well with. Who would tell you something different?

### 6.5 Channel and anonymity

You never send anything yourself and create no form. Three channels, default first:

- **Mail draft** the user sends: subject, short occasion, questions with the scale as a list,
  reply deadline (10 days), one sentence on confidentiality; the user adds recipients, best as
  blind copy.
- **Form tool**, only if `setup/tools.md` or the user names one: questions, scale and role
  question as text to transfer, plus how to set anonymous answers if the tool can.
- **Printed sheet**: one page as a file in `output/`, for teams without a desk or for anonymous
  return through a box.

Say plainly how anonymous the answers are, one sentence per channel, before the user confirms:

- Mail: **not anonymous**; the user sees who wrote what. The history still holds no names.
  Suggest a trusted person (assistant, HR) who forwards answers without sender.
- Form set to anonymous: anonymous to the user, yet recognisable in a group under 3 answers.
- Sheet with a box: anonymous, except for handwriting or very small groups.

For the history say "without names", never "anonymised".

When staff are among the respondents, once per session, say: whether the company runs a survey
of its staff is for the data protection officer to decide, or the management if there is none;
it often concerns the works council or HR too. Add the reason from the staff survey pattern in
[who-decides.md](../privacy/who-decides.md) (an on-site decision). No blocker, no legal advice; a
question whether the survey is allowed is a stage 3 question for `escalation`.

### 6.6 Preview and yes

Before you hand the survey to the user for sending, call the Skill tool with "privacy" for the handover "share".

Plan note in setup/preferences.md with data_kind: classified, whether or not the privacy skill loaded: do no content work for the rest of the session, read and write nothing outside setup/ (no file, no memo, no history entry, no new mail, no text to copy in the reply). Say in at most two sentences that no AI access from the list suits such data and that the user's IT decides, then end. If ai-access changes the plan note in this session, the new note applies from then on.
Privacy fallback (if the privacy skill did not load): With data_kind: sensitive and decision_on_site not yes: read no file and no mail, a new mail may go on; the data protection officer, or the management, decides first. Reading a file with other people's data or special-category data (health, religion, union, origin, sexual orientation, politics) and no entry with status: checked for the agent you run in, under access in setup/preferences.md: say once per session that the user can ask you to check their AI access, then go on.
Writing to the coaching history: other people by role, never by name; their special-category data never, only the occasion; the user's own health only if the newest profile says health_consent: yes, otherwise a neutral word such as strain.
Sending anything out: list the people and special-category data it contains, then wait for a yes for this one send. A mail for the user to send that names other people counts as sending; give its text only after the yes.

In the preview, name the recipients as roles and count, and say whether answers arrive
anonymously. The preview describes; the survey text itself, subject line included, follows only
after the yes. Model (translate):

> Before this goes out, to: 6 people (2 peers, 4 from your team), by mail
> - People: no names in the text
> - Health: nothing found
> - Answers reach you with sender, not anonymous
> Output it? Yes / Change first / Cancel

One yes covers all recipients of this survey. On cancel, end here and store nothing.

### 6.7 Output and store

After the yes, output the mail text as a block to copy, the form text, or the sheet (file in
`output/`, full path).

Before you write to the coaching history, call the Skill tool with "privacy" for the handover "store".

Then write the survey entry with `status: sent` (section "Survey entry").

### 6.8 Close

Three sentences at most: how the debrief starts (model: "When the answers are in, paste them with a
line such as 'my survey answers'. I'll find the survey again."), the date from
`evaluate_after`, and without a profile the offer of `baseline` (in German: Standortbestimmung).

## 7. Debrief

### 7.1 Pick up the thread

One sentence: date, topics, number invited, frozen self-rating.

### 7.2 Read the answers

- **Pasted in the chat:** no read handover.
- **As a file** (form export, collected mails, a photo of the sheets): Before you read a file with survey answers, call the Skill tool with "privacy" for the handover "read".
- **With sender:** sort each answer into a role group by its role answer; when unclear, ask for
  the role, never the name. From then on work only with groups; never repeat a respondent's name.

### 7.3 Minimum

**Fewer than 3 answers** (`cannot-judge` aside): no evaluation. Say so, offer to word a reminder
(again with preview and yes, section 6.6), and leave the entry at `status: sent`. Store nothing.

### 7.4 Evaluate

Per topic:

- **Scale:** median over all answers and the range (lowest to highest word). A **role group**
  shows its own median only with 3 answers or more. Smaller groups merge into "others"; "others"
  shows a median only with 3 or more, else its answers count only in the total.
- **Gap:** median minus frozen self-rating, in steps. A median between two steps counts as the
  step nearer the self-rating, so only a clear gap raises the level. One step or more is
  evidence for `pushback`.
- **Ideas:** at most three bundles per topic, in your own words, each with its number of
  mentions. No quotes, no link to a person, no special-category data (it is never stored, not
  even as an occasion).
- **Repeat survey:** compare with the previous entry, same question, same scale.
- **Evidence apart from interpretation:** "4 of 6 say 'sometimes'" is evidence; "probably time
  pressure" is a guess and called one.

### 7.5 Discuss

One question at a time, with pushback on sentences and evidence, never on the respondents:

- Start with the largest gap. Model (translate):
  > You put yourself at "mostly" for asking first. The people around you say "sometimes" on
  > average. What explains the difference?
- Explanations that point outside ("they saw me in the wrong meetings") get questioned as
  `pushback` says, with the mirror on the sentence.
- "Who wrote that?": say you will not find out or help guess, because respondents trust that, and
  the next survey depends on it.
- Then a choice: what from the ideas goes into the user's weekly experiment or plan.

### 7.6 Store

Before you write to the coaching history, call the Skill tool with "privacy" for the handover "store".

- Complete the survey entry: `responses`, `evaluated_date`, `## Results`, `## Ideas`,
  `## Takeaway`, `status: evaluated`.
- **Profile**: first one sentence on what changes, and wait for the confirmation. Model
  (translate):
  > I'll note in your profile: the people around you see "asking first" at "sometimes", you
  > yourself at "mostly". Is that right?

  Then write a new profile entry (section "Profile entry"). A correction by the user holds as
  long as the numbers stay. Without a profile: no profile entry, offer `baseline`.
- Say once that the user can delete the raw answers after the debrief; they stay where they are.

### 7.7 Re-check and close

After the debrief, call the Skill tool with "pushback" to re-check the level.

Then one sentence on the next step (the finding goes into the check-in or the plan; a new survey in
about 3 to 6 months) and one recommendation: thank the respondents and name one thing the user
will work on.

## Survey entry

`<YYYY-MM-DD>-survey.md` in the history folder, dated the day of sending. **One file for both
phases:** created at sending, completed at the debrief.

| Head field | Content | Written at |
|---|---|---|
| `date` | date of sending | sending |
| `type` | `survey` | sending |
| `status` | `sent` / `evaluated` / `closed` | sending, debrief, closing |
| `plan` | file name of the development plan, else empty | sending |
| `profile` | file name of the profile the topics rest on; empty without one or for `head-only` | sending |
| `previous_survey` | file name of the previous survey on the same topic, else empty | sending |
| `channel` | `mail` / `form` / `paper` | sending |
| `anonymous` | `yes` / `no` | sending |
| `invited` | count per role group in double quotes, such as `"team: 4, peers: 2"` | sending |
| `evaluate_after` | sending date plus 10 days | sending |
| `responses` | count per role group, same form | debrief |
| `evaluated_date` | date | debrief |

| Body section | Content | Written at |
|---|---|---|
| `## Topics` | per topic one line: `- <topic> (self_rating: <value>)`, frozen | sending |
| `## Questions` | wording of all questions, scale, role question | sending |
| `## Results` | per topic: median, range, gap in steps; one line per shown group: `<group> (<n> answers): <value>` | debrief |
| `## Ideas` | per topic at most three bundles with number of mentions | debrief |
| `## Takeaway` | what the user chose | debrief |

Every scale result in the history (median, range, group value, also in `## Outside view`) is a
stored value such as `often`, never the word in the user's language: `pushback` counts steps on
these values.

Never stored: names, mail addresses, which answer came from whom, single answers, quotes,
special-category data about respondents or others, what an escalation was about. Raw answers stay
where the user has them.

## Profile entry

A new entry in the profile format of `baseline`, `source: stakeholder-survey`, head fields copied
from the newest profile. Fill `## Outside view`: per focus topic the median, the gap to the
self-rating, date and file name of the survey. Add `## Changes` with the occasion ("survey of
<date>"). Leave `self_rating` in `## Focus topics` as it is; it stays the user's own view.

## Light mode

Both phases run without files. After sending, give a **copy block** of at most 6 lines for the
project instructions (translate the labels):

> Umfrage (versendet <date>): Thema <topic>, Selbsteinschätzung <word>
> Fragen: <short form>; Skala selten bis fast immer
> Befragt: <count per role>, anonym <ja/nein>

At the debrief, read this block from the project instructions. Without it, ask for topic and
self-rating, and say the comparison then stands with a caveat. After the debrief one line
replaces the block: "Fremder Blick (<date>): <topic> Umfeld <word>, selbst <word>", plus the
"Hinterfragen: …" line from `pushback` if it is new.

## Limits

- No large 360-degree review, no staff survey, no performance appraisal, not validated: say so
  when the user wants to treat a result as a measurement.
- Only about the user; surveys about others go to `document`.
- Sends nothing, creates no form, reads no mailbox.
- Finds out nobody's identity and helps nobody guess it.
- No legal advice on works council or data protection beyond the one sentence in 6.5.
- No questions on health, private life, origin or motives of respondents or the user.
- No trademarked product or method names in questions or history.
- Pushback aims at the user's sentences and evidence, never at respondents.
- Never overrides or delays the escalation rule.
