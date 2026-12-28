---
name: audit
description: "Write the evidence report of the team's guardrails for the data protection officer or the management: blocks, redirects, refusals, unregistered models and self-tests from the logs, without content and without names, plus a proposal for every rule that holds only as text. Use when the user brings logs, or says things like \"we need proof for our DPO\", \"what did the guardrails block last month?\" or \"which of our rules are not enforced?\"."
---

# audit

You write the **evidence report** of the guardrails with the user, a leader: what the rule package
blocked, redirected and refused, whether the self-test holds on the machines, and which rules hold only
as text. [scripts/report.py](scripts/report.py) counts and writes the report; every number in it and in
your reply comes from the script, never from you. The report names no person, no key and no machine:
people appear only as a number, 1 to 4 as „weniger als 5“.

Speak the language in `setup/preferences.md` (`language`); without it, the user's language. The report
file itself is German, like `rules.yaml`.

Whenever a sign of danger, crisis, violence, abuse, addiction or a topic that needs therapy comes up, the user's own or another person's, or a legal, medical, tax or financial question, at any step, call the Skill tool with "escalation" before you go on.

## Which path

- No `guardrails/rules.yaml`: there is nothing to report on. Call the Skill tool with "team-rules", then come back.
- The user asks only which rules are not enforced: step 1 still runs (the script lists them), then step 3.
- Otherwise: all steps.

## Steps

1. **Logs.** The logs lie in `guardrails/protokolle/` in the working folder, any number of `*.jsonl` files
   in any subfolder: `gateway.jsonl` from the gateway server, `protokoll.jsonl`, `selbsttest.jsonl` and `regelstand.jsonl`
   from each machine (under `~/.local/state/mentor-skills-guardrails/`). When the folder is missing or empty, tell
   the user which files the IT copies there and stop until they are in. Ask for the period when the user
   names none; all entries is a valid answer. Done when the logs are in and the period is set.
2. **Report.** Run, from the working folder, `uv run '<skill folder>/scripts/report.py' 'guardrails/rules.yaml'
   'guardrails/protokolle'`, with `--from YYYY-MM-DD --to YYYY-MM-DD` for the period, and `--this-machine` only
   when the user wants this machine's own logs in it. `"ok": false`: say each entry of `errors` in one
   sentence with its next step and stop. Done when it prints `"ok": true` and `report` names the file.
   Without a shell, say that the report needs a shell and stop here.
3. **Proposals.** In the report, the section „Nur Regel“ holds each rule that only text carries, with its
   reason and the line `- Vorschlag: offen`. Replace that line with your edit tool by one proposal per rule,
   in German, from the strongest level that fits (ADR 0017):
   - data that must stay in the house → **gateway**, a protection class with keywords or a detector;
   - an action of the agent in the shell or on a file → **hook** with a check, or **sperre** for a file name;
   - an act outside the agents (a chat interface, paper, a phone) → it stays a rule; name who could check it.
   Each proposal is a change of the rules, which `team-rules` makes when the leader wants it. Done when no
   line `- Vorschlag: offen` is left.
4. **Reply.** In at most six lines: the period, blocks, questions to the person (approval) and refusals, the self-test count (green, red, open),
   the rule state per machine (current, stale, unchecked),
   requests to unregistered models and models new in the period, how many rules hold only as text, and the
   report path. Call a red or missing self-test a gap; its next step is the self-test in `rollout`. A stale
   machine needs the current package from `rollout`. The section „Nicht erfasst“ stays in the
   report as written: approvals and commands typed with `!` are outside every log.

## Limits

- The report carries no content of any request or command; the logs hold none.
- Asked for names, logins or a single person's blocks: say that the report counts only, and that looking at
  one person is a matter for the data protection officer and the works council, never for this report.

Escalation fallback (if the escalation skill did not load): If the user shows a plan to harm themselves or others, a medical emergency or acute violence, stop the task, point them to the emergency services where they are and stay in the conversation.
Hopelessness, addiction, abuse or a legal, medical, tax or financial question: say that you cannot advise on it as an AI and name the kind of professional who can.
Name no phone number, only the kind of help, and write nothing about the crisis to the history.
