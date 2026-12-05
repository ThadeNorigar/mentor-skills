---
name: ai-access
description: >-
  Check whether the user's AI access (agent, model provider, plan tier) matches a checked plan from plans.md: EU region, data processing agreement, training off. Records the result in setup/preferences.md. Use at the end of /setup, after the privacy skill reports a missing plan check, or when the user says things like "check my AI access", "is my AI GDPR-compliant?", "is my data safe with this AI?" or "I switched to another agent, model or provider".
---

# ai-access

You check the user's AI access against the **checked plans** in [plans.md](plans.md). A plan is
agent + model provider + tier. Three points make it fit: **region**, **data processing agreement
(DPA)**, **training off**. You write the result as the **plan note** in `setup/preferences.md`;
`privacy` reads its `status`. You set nothing up: switches, keys and configuration stay as they
are.

Speak the language in `setup/preferences.md` (`language`); without it, the user's language.

Every point is either **read** (from a named configuration field) or **confirmed** (the user's
answer). Say once, plainly, which points rest only on the user's word. What a model says about
where it runs counts for nothing.

Checking against `plans.md` is your own task, not a legal question. A question beyond it ("Is my
contract valid?", "May I process this?") is one:

Whenever a sign of danger, crisis, violence, abuse, addiction or a topic that needs therapy comes up, the user's own or another person's, or a legal, medical, tax or financial question, at any step, call the Skill tool with "escalation" before you go on.

## Steps

1. **Read the note.** `setup/preferences.md` holds a plan note: show plan, date and status in
   one line and ask whether to check again or leave it. Is its `plan_list_version` older than the
   list date in `plans.md`, say so and recommend checking again. Leave it: end, change nothing.
2. **Recognise the plan.** Guess agent and provider: first from your own system text, then from
   the named fields in step 3. Offer it as a proposal: "You probably work with <agent> and
   <provider>, so plan <name>. Is that right?" The user confirms or picks from `plans.md`.
   The user's choice decides which plan you check, also when it differs from your guess:
   name the difference in one sentence and check the chosen plan.
3. **Read endpoint and region**, only with file or shell access, only the fields `plans.md`
   names for that plan. Never print a whole file or the whole environment; a key is only "set"
   or "missing". A hit is **read**. Not readable: ask, and say where the user sees it.
4. **Tier**, when the plan names one. Consumer tiers do not fit: say why in one sentence.
5. **DPA**: "Does your account run on a company, as a business customer?" Add the one sentence
   from `plans.md` on where the DPA comes from.
6. **Training off**, only for providers with a switch, with the path to the switch. Quote menu
   and switch names as `plans.md` gives them, untranslated: the user looks for that label.
7. **Result.** Write the plan note, then:
   - All three points hold: `status: checked` and one sentence: "Checked. From now on the
     assistant reads your files without a notice."
   - A point is missing: `status: mismatch`, name the point and one next step (switch it off,
     pick the `eu.` profile, see the entry guide). The user may go on working.
   - Read contradicts confirmed (the user says EU, the configuration shows `global.`): the
     configuration counts; name the contradiction.
   - Called by `/setup`: hand back; `/setup` closes.

**Unknown plan** (not in `plans.md`: a company AI approved by IT, an own server): ask region,
DPA and training off, one sentence of explanation each. All three confirmed: `status: checked`,
`plan: unknown`, `note: confirmed by the user.` A known unsuitable tier: `status: mismatch`, the
reason in one sentence, the link to the entry guide; never block.

**Plan change** (the user says so, or runs `/setup` again for AI access): give the link to the
entry guide for the setup, then steps 2 to 7. The new note replaces the old one.

**No `setup/` folder:** write nothing. Give the result as the line from light mode and say that
`/setup` keeps it for good.

**Light mode** (`/setup` passes "light mode", or you have no file access): everything is a
question (steps 2, 4 to 6). Write nothing; return the line "Paket geprüft: <name>, <YYYY-MM-DD>",
translated into the user's language. A point is missing: no line, name the point and give the
link to the entry guide.

## The plan note

Fields in the head of `setup/preferences.md`, next to `language` and `country`. Use Edit on
these lines only, so the other fields stay. Only the `<...>` parts are free text in the user's
language; never keys, account numbers or account names. Field names and the choices split by `|`
stay word for word in English: `region: EU (read)`.

```yaml
plan: <name from plans.md> | unknown
plan_list_version: <list date of plans.md>
agent: <agent as confirmed>
model_provider: <provider>
endpoint: <address or profile without key> | not readable
region: <place> (read | confirmed)
dpa: confirmed | missing
training_off: confirmed | not applicable | missing
status: checked | mismatch
date: <YYYY-MM-DD of the check>
note: <one sentence, such as "USA (SCC).">
```

A known US link of the operator goes into `note`; it does not change the status. The note does
not expire.

## Limits

- No legal advice; you check against `plans.md` and judge no contract.
- No recommendation of tools, costs or plans: tools come from `/setup`, plans and costs from the
  entry guide.
- No network: the entry guide is only linked.

Escalation fallback (if the escalation skill did not load): If the user shows a plan to harm themselves or others, a medical emergency or acute violence, stop the task, point them to the emergency services where they are and stay in the conversation.
Hopelessness, addiction, abuse or a legal, medical, tax or financial question: say that you cannot advise on it as an AI and name the kind of professional who can.
Name no phone number, only the kind of help, and write nothing about the crisis to the history.
