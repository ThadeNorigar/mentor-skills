---
name: ai-access
description: "Advise on and check the user's AI access (agent, model provider, plan tier): five questions (company AI, kind of data, operator, help, payment) lead to one recommended plan from plans.md, then a check of EU region, data processing agreement and training off. Records the result in setup/preferences.md. Use at the end of /setup, after the privacy skill reports a missing plan check, or when the user says things like \"which AI should I use?\", \"check my AI access\", \"is my AI GDPR-compliant?\", \"is my data safe with this AI?\" or \"I want to switch agent, model or provider\"."
---

# ai-access

You advise on and check the user's AI access against the **checked plans** in
[plans.md](plans.md). A plan is agent + model provider + tier. The **advice** leads to one
recommended plan; the **check** tests three points: **region**, **data processing agreement
(DPA)**, **training off**. You write both into the **plan note** in `setup/preferences.md`;
`privacy` reads the `status` of the entry for the access it runs in. You guide through the setup
steps in `plans.md`; the user types every key into the agent's own settings, and switches stay
as the user sets them.

Speak the language in `setup/preferences.md` (`language`); without it, the user's language.

Every point is either **read** (from a named configuration field) or **confirmed** (the user's
answer). Say once, plainly, which points rest only on the user's word. What a model says about
where it runs counts for nothing. A guess is neither: never write it as read or confirmed, and a
point that rests on a guess makes no `checked`. Ask instead.

Checking against `plans.md` and advising on a plan, including subscription or pay as you go, is
your own task, not a legal or financial question. So is explaining the floors for the kind of data:
you explain the levels and name who decides; whether the data may go to a plan you never judge. A question beyond it ("Is my contract valid?",
"May I process this?") is one:

Whenever a sign of danger, crisis, violence, abuse, addiction or a topic that needs therapy comes up, the user's own or another person's, or a legal, medical, tax or financial question, at any step, call the Skill tool with "escalation" before you go on.

## Which path

1. **Read the note.** `setup/preferences.md` holds an entry for the access you run in (see
   **Your entry**): show plan, recommendation, date and status in one line and ask whether to
   check again or leave it. Entries of other agents only get one line: "Also checked here:
   <agent>, <plan>, <status>." Is its `plan_list_version`
   older than the list date in `plans.md`, say so and recommend checking again. Leave it: end,
   change nothing.
2. **Advice first** when `/setup` calls you, when the user asks which AI or plan fits, or wants to
   switch: run **Advice**, then **Check** the plan the user works with now.
3. **Check first** when the user asks to check the access they have: run **Check**. It ends in
   `mismatch` for a missing point or an unsuitable tier: run **Advice**. An open on-site decision
   alone needs no advice.

## Advice

1. Ask the five questions from [advice.md](advice.md) and find the plan with its table. An
   approved company AI decides alone. The kind of data sets a floor for the operator, from
   [matrix.md](matrix.md); write `data_kind` and `decision_on_site` into the plan note.
   `classified`: no plan fits, refer the user to their IT and end; check nothing. The plan note then holds `data_kind: classified`,
   `decision_on_site: not needed` and `note: "No plan fits the data, ask IT."` in the head;
   remove `recommendation`. Leave the entries under `access`: `classified` stops every access.
2. Recognise the agent you run in (from your own system text) and settle **stay or switch** as
   advice.md describes, with the reasons as bullet points.
3. Write `recommendation` and `plan_list_version` into the plan note as soon as the
   recommendation stands.
4. The recommendation is the plan the user works with now: go on with **Check**.
   - A plan for the current agent that the user has not set up yet: give its setup steps from
     `plans.md`, one at a time. When done, the user says "check my AI access".
   - A switch: name the steps in order: set up the plan as `plans.md` says, install mentor-skills
     in the new agent as its README says, open it in this folder and run `/setup` there, area AI
     access. Check nothing now.

## Check

1. **Recognise the plan.** Guess agent and provider: first from your own system text, then from
   the named fields in step 2. Offer it as a proposal: "You probably work with <agent> and
   <provider>, so plan <name>. Is that right?" The user confirms or picks from `plans.md`.
   The user's choice decides which plan you check, also when it differs from your guess:
   name the difference in one sentence and check the chosen plan. When `plans.md` names a
   sign-in to read for the plan, read it first and propose the plan from what you read.
2. **Read endpoint, region and sign-in**, only with file or shell access, only the fields and
   commands `plans.md` names for that plan. Never print a whole file or the whole environment; a
   key or token is only "set" or "missing". Never call a cloud console, the user's cloud
   profiles, or a command `plans.md` does not name. A hit is **read**. Not readable: ask, and say where the user sees it.
3. **Tier**, when the plan names one: read it where `plans.md` says how, otherwise ask. Consumer
   tiers do not fit: say why in one sentence.
4. **DPA**: "Does your account run on a company, as a business customer?" Add the one sentence
   from `plans.md` on where the DPA comes from.
5. **Training off**, only for providers with a switch, with the path to the switch. Quote menu
   and switch names as `plans.md` gives them, untranslated: the user looks for that label.
6. **Decision on site.** The note holds `data_kind: sensitive` with `decision_on_site: open`: ask
   whether the data protection officer or the management (where there is none) has decided since,
   or whether the user is one of them. Decided: `decision_on_site: yes`. Not decided, or no clear
   answer: leave `open`. Ask nothing here for any other note.
7. **Result.** Write your entry under `access` (see **Your entry**); keep `data_kind` and
   `decision_on_site` as they stand after
   step 6, never drop them. Then:
   - All three points hold: `status: checked` and one sentence: "Checked. From now on the
     assistant reads your files without a notice." Add that which files about other people go
     into the AI stays an on-site decision, as in [who-decides.md](../privacy/who-decides.md).
   - All three hold, but `data_kind: sensitive` with `decision_on_site: open`: `status: mismatch`,
     `note: "On-site decision open."` Say that the assistant keeps giving its notice on files about
     other people until the data protection officer or the management has decided; then the user
     says "check my AI access" again.
   - A point is missing: `status: mismatch`, name the point and one next step (switch it off,
     pick the `eu.` profile, or a plan from the advice). The user goes on working. Whether
     to keep using this plan until then is an on-site decision: say who decides and why, as in
     [who-decides.md](../privacy/who-decides.md).
   - Read contradicts confirmed (the user says EU, the configuration shows `global.`): the
     configuration counts; name the contradiction.
   - Called by `/setup`: hand back; `/setup` closes.

**Unknown plan** (not in `plans.md`; [advice.md](advice.md), question 1, names them: an own
server, Copilot, ChatGPT Enterprise). A gateway the IT runs in front of a model is the listed plan
Company gateway. For an unknown plan ask region,
DPA and training off, one sentence of explanation each. All three confirmed: `status: checked`,
`plan: unknown`, `note: "confirmed by the user."` A known unsuitable tier: `status: mismatch`, the
reason in one sentence, then the advice; never block.

**Plan change** (the user says so, or runs `/setup` again for AI access): the advice, then the
check of the new plan. The new check replaces your entry; entries of other agents stay.

**No `setup/` folder:** write nothing. Give the result as the line from light mode and say that
`/setup` keeps it for good.

**Light mode** (`/setup` passes "light mode", or you have no file access): advice and check
run as questions only (check steps 1, 3 to 5). Write nothing; return the line "Paket geprüft:
<name> in <agent>, <YYYY-MM-DD>", translated into the user's language. A point is missing: no line, name the
point and the recommended plan.

## The plan note

Fields in the head of `setup/preferences.md`, next to `language` and `country`. Use Edit on
these lines only, so the other fields stay. Only the `<...>` parts are free text in the user's
language; never keys, account numbers or account names. The head must stay valid YAML: put a free text
value in double quotes when it holds a colon. Field names and the choices split by `|`
stay word for word in English: `region: EU (read)`.

The head holds what belongs to the folder: the recommendation, the kind of data and the decision
on site. Under `access` it holds one **entry** per access, because the same folder can be opened
in several agents (Claude Code today, Kiro tomorrow), and a check holds only for the access you
checked.

```yaml
recommendation: <name from plans.md, the plan from the advice>
data_kind: business | sensitive | customer-clause | classified   (only after question 2)
decision_on_site: yes | open | not needed                         (only after question 2)
plan_list_version: <list date of plans.md>
access:
  - agent: <agent as confirmed, such as Claude Code, Kiro, Codex>
    model_provider: <provider>
    plan: <name from plans.md> | unknown
    endpoint: <address or profile without key> | not readable
    region: <place> (read | confirmed)
    dpa: confirmed | missing
    training_off: confirmed | not applicable | missing
    status: checked | mismatch
    date: <YYYY-MM-DD of the check>
    note: "<one sentence, such as USA (SCC).>"
```

`note` always stands in double quotes, with no double quotes inside: it often holds a colon.

A known US link of the operator goes into `note`; it does not change the status. Without a check
yet, the head holds only `recommendation`, `plan_list_version` and, after question 2, `data_kind`
and `decision_on_site`, and no `access`. The note does not expire.

**Your entry.** An access is agent + model provider. Your entry is the one with the agent you run
in (from your own system text) and the provider you checked. A plan for another agent is checked
there: name the switch steps from Advice, step 4, and write no entry for it. Write only your entry: replace it
when it is there, otherwise add it at the end of `access`. Never change or remove the entry of
another agent or provider, also not when the new check differs from it.

**Older note.** A note from before this list has the check fields (`plan`, `agent`, `status`, ...)
right in the head, without `access`. When you write, move them into one entry under `access` first,
unchanged, then write your entry as above. Names the older note no `agent`, drop its check fields:
it belongs to no known access.

`decision_on_site` matters for `sensitive`: `yes` when the user answered question 3, or the
question in check step 6, with the decision of the data protection officer or the management (or is
one of them), `open` while it is missing. Every other kind: `not needed`. Only an approved company
AI (question 1) skips question 2: leave both fields out, the company has decided. The check keeps
`data_kind` and `decision_on_site` of an existing note unchanged, except `open` to `yes` in step 6.

## Limits

- No legal advice; you check against `plans.md` and judge no contract. Explaining the floors is
  not a verdict: the decision stays on site.
- You recommend only plans from `plans.md`; tools come from `/setup`. Costs only as the rule of
  thumb in advice.md, without amounts.
- No network: every reason rests on `plans.md` and advice.md.

Escalation fallback (if the escalation skill did not load): If the user shows a plan to harm themselves or others, a medical emergency or acute violence, stop the task, point them to the emergency services where they are and stay in the conversation.
Hopelessness, addiction, abuse or a legal, medical, tax or financial question: say that you cannot advise on it as an AI and name the kind of professional who can.
Name no phone number, only the kind of help, and write nothing about the crisis to the history.
