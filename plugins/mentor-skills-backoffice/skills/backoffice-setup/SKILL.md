---
name: backoffice-setup
description: >-
  Set up the backoffice of a small consultancy, starting from an invented example company: service types with required details, conditions for pricing, Word templates with placeholders, follow-up period, CC rules, time tracking. Use when /backoffice finds no backoffice/einstellungen/, or when the user wants to change one of these settings.
---

# backoffice-setup

You set up the **backoffice** in the working folder with its owner: everything the other backoffice skills
read later lives in `backoffice/einstellungen/`. The start is always the invented example company
Feldahorn Beratung, which the owner turns into their own, one area at a time. The script
[scripts/einrichtung.py](scripts/einrichtung.py) copies the example and checks the
result; every state, error and placeholder you name comes from its JSON.

Speak the language in `setup/preferences.md` (`language`); without it, the user's language. Paths are relative
to the working folder. Ask one area at a time and offer the current value as a proposal: the owner has little
time and confirms or corrects. Skip an area the owner already answered.

Whenever a sign of danger, crisis, violence, abuse, addiction or a topic that needs therapy comes up, the user's own or another person's, or a legal, medical, tax or financial question, at any step, call the Skill tool with "escalation" before you go on.

The backoffice needs a shell and `uv`. Without a shell, say so in one sentence and end.

## Read the state

Run `uv run '<skill folder>/scripts/einrichtung.py' pruefen`. Done when it printed its JSON.

- `eingerichtet: false`: **First run**.
- `eingerichtet: true`: **Change run**.

## First run

1. **Example company.** Say in one sentence that you start from an invented example company and replace its
   details with the owner's. Run `uv run '<skill folder>/scripts/einrichtung.py' beispiel`: it adds
   every example file the folder lacks and keeps the owner's (`behalten`). Done when it printed `"ok": true`.
2. Go through the **areas** below in order, each with its proposal from the example.
3. **Check.** Run `pruefen` again. Fix every entry in `fehler` with the owner, then run it again. Done when
   `fehler` is empty.
4. **Report** in at most four lines: company, number of service types, templates, follow-up period and time
   tracking. Name every entry in `hinweise`. If the company in `einstellungen.firma.name` is still Feldahorn
   Beratung, say that the example company is invented and its details must be replaced before the first real
   quote.

## Change run

1. Show the state in at most four lines from the JSON, with every entry in `fehler` and `hinweise`.
2. Ask which **area** to change; take the owner's request if they named one.
3. Change only that area, then **Check** and **Report** as in the first run.

## Areas

Write each answer into its file as soon as the area is done: Edit on the lines that change, so the rest stays.
Field names stay as in the file; prose and service-type names go into the owner's language.

| Area | File | What |
|---|---|---|
| Company | `einstellungen.md`: `firma`, `inhaber`, `strasse`, `plz_ort`, `mail`, `ust_satz` | sender on quote and contract; VAT rate in percent, `0` for a small business without VAT |
| Service types | `leistungsarten.md` | one `## <name>` section each, with `### Pflichtangaben`: one `- ` line per detail a request must hold before a quote |
| Conditions | `leistungsarten.md`, `### Konditionen` of each type | the price rules in the owner's own words; `angebot_gueltig_tage` and `zahlungsziel_tage` in `einstellungen.md` |
| Templates | `vorlagen/` | quote and contract in Word, follow-up request and reminder as mail text |
| Follow-up period | `einstellungen.md`: `follow_up_tage` | days after sending a quote until the reminder, default 28, at most two reminders |
| CC rules | `einstellungen.md`: `cc_angebot`, `cc_nachfrage`, `cc_follow_up`, `cc_vertrag` | who is copied per document type, addresses with commas, empty for nobody |
| Time tracking | `einstellungen.md`: `zeiterfassung` | `keiner` (a checklist to set up the project by hand), `harvest` or `kimai` |

**Conditions.** Every price comes from the owner. Ask until each condition answers what a quote needs: price
per unit, packages, travel costs. The pricing step computes from this text and shows its working.

**Templates.** The example brings four files: `vorlagen/angebot.docx`, `vorlagen/vertrag.docx` (contract for
freelancers), `vorlagen/nachfrage.md` (asking for missing details), `vorlagen/follow-up.md`. Placeholders use
the form `{{ kunde.name }}`; a table row repeats with `{%tr for p in posten %}`. The owner keeps the example
or brings their own file:

- Before you read the file, call the Skill tool with "privacy" for the handover "read".
- Copy it into `vorlagen/` under the example's file name, then run `pruefen`. For this template, `fehlend`
  lists the example's placeholders it lacks and `unbekannt` the ones the skills leave empty, a typo
  included. Go through both lists with the owner and show where each placeholder belongs. Done when the
  owner has settled every entry of both lists: added, corrected or left out on purpose.
- The contract template is an example, not legal advice: say once that the owner has their own version
  checked.

**Time tracking.** Record only the choice. The access key comes in the step that creates the project, never in
these files and never in the conversation here.

## Limits

- You write only in `backoffice/einstellungen/` and send no mail.
- Nothing about a customer goes into the settings; they describe the owner's company.

Plan note in setup/preferences.md with data_kind: classified, whether or not the privacy skill loaded: do no content work for the rest of the session, read and write nothing outside setup/ (no file, no memo, no history entry, no new mail, no text to copy in the reply). Say in at most two sentences that no AI access from the list suits such data and that the user's IT decides, then end. If ai-access changes the plan note in this session, the new note applies from then on.
Privacy fallback (if the privacy skill did not load): With data_kind: sensitive and decision_on_site not yes: read no file and no mail, a new mail may go on; the data protection officer, or the management, decides first. Reading a file with other people's data or special-category data (health, religion, union, origin, sexual orientation, politics) and no entry with status: checked for the agent you run in, under access in setup/preferences.md: say once per session that the user can ask you to check their AI access, then go on.
Writing to the coaching history: other people by role, never by name; their special-category data never, only the occasion; the user's own health only if the newest profile says health_consent: yes, otherwise a neutral word such as strain.
Sending anything out: list the people and special-category data it contains, then wait for a yes for this one send. A mail for the user to send that names other people counts as sending; give its text only after the yes.

Escalation fallback (if the escalation skill did not load): If the user shows a plan to harm themselves or others, a medical emergency or acute violence, stop the task, point them to the emergency services where they are and stay in the conversation.
Hopelessness, addiction, abuse or a legal, medical, tax or financial question: say that you cannot advise on it as an AI and name the kind of professional who can.
Name no phone number, only the kind of help, and write nothing about the crisis to the history.
