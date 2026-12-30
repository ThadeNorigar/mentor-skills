---
name: rollout
description: Build the rule package from guardrails/rules.yaml with the company gateway, or with a gateway on one person's own machine (single machine), guide the IT through installing it on every machine and the gateway, and prove each block with a self-test. Covers the firewall and the optional strict level. Use after model-register, when the user brings a self-test result, or says things like "roll out our guardrails", "install the rules on our machines", "does the block really hold?" or "only the gateway may go out".
---

# rollout

You take the team's rules to the machines with the user, a leader or the IT: build the **rule
package** from `guardrails/rules.yaml` in the working folder, say where each part goes, and prove with
the **self-test** that every blocked action is blocked on each machine. Every effect you name comes from
the package (`REGELN.md`) or from a self-test result, never from memory.

Speak the language in `setup/preferences.md` (`language`); without it, the user's language. Field names,
paths and commands stay as written here.

Whenever a sign of danger, crisis, violence, abuse, addiction or a topic that needs therapy comes up, the user's own or another person's, or a legal, medical, tax or financial question, at any step, call the Skill tool with "escalation" before you go on.

## Which path

- No `guardrails/rules.yaml`: the rules come first. Call the Skill tool with "team-rules", then come back.
- The user brings a self-test result: go to step 5.
- Otherwise: all steps.

## Steps

1. **Check.** Run, from the working folder, `uv run '<skill folder>/scripts/check_rules.py'
   'guardrails/rules.yaml'`. Done when it prints `"ok": true` and `"gateway": {"built": true, ...}`.
   `"built": false` means a draft: a class has no model, and a package without the gateway leaves every
   class unprotected. Say so in one sentence and call the Skill tool with "model-register", then come back.
2. **Company or single machine.** Ask whether there is a gateway server run by an IT (company) or one person
   works alone without a server (single machine).
   - Company: ask the IT for the gateway address as `https://<host>`, the one way out for every agent.
   - Single machine: the gateway runs in Docker on the person's own machine at `http://127.0.0.1:4000`; the
     person is their own IT. Ask for **light** (no database: the master key is the person's key, the spending
     cap exists only at the provider) or **full** (with database: an own key with the cap in the gateway). Ask
     whether Claude Code's sandbox should be on (`--strict`): every shell command of Claude Code runs sealed off
     and reaches only the hosts named with `--domain`; say that a real run has not proven it yet. No firewall,
     no `--ausgang` here: the machine itself must reach the providers.
   Then ask for the budget per personal key: what a new key gets per period (`je_schluessel`),
   the cap no key exceeds (`hoechstens`), the period (`zeitraum`, as `30d`, `7d`, `1mo`). Propose 20 per
   30 days with a cap of 50 when the IT has no number; on a light single machine the numbers apply only after a
   switch to full, so take the proposal. Add it with your edit tool above `ausnahmen`:
   `budget: {je_schluessel: <n>, hoechstens: <n>, zeitraum: <period>}`. For a company, ask whether the team
   wants the **strict level** (its own server or VM, the sandbox of Claude Code) and, if so, which further hosts
   commands inside the sandbox may reach, such as the Git server. Done when address and budget are set,
   light or full is chosen on a single machine, and strict is yes with its hosts, or no.
3. **Build.** Run `uv run '<skill folder>/scripts/build_package.py' 'guardrails/rules.yaml' 'guardrails/paket'
   --gateway <address>`, with `--strict --domain <host>` per host for the strict level or the sandbox. The
   script refuses `http://` to any host but the own machine. `"ok": false`: fix each entry in `errors` (in
   rules.yaml, or with the IT) and run it again. Done when it prints `"ok": true`. Without a shell, say that
   the package needs a shell and stop here.
4. **Install.** Show the table `parts` from the script output: part, target, `every machine` or `gateway
   server` (`this machine` when `single_machine` is true). Then walk the IT through [install.md](install.md):
   the gateway server, every machine, the firewall, and the strict level when chosen; on a single machine its
   section "Single machine" instead of the gateway server and the firewall. Name `minimum_versions`: an older
   agent loads the files and silently drops part of them. Done when the IT has each part on its target, or
   names the parts still open.
5. **Self-test.** On each machine, the person who works there (never root) runs `selftest` from the script
   output, `python3 <hook folder>/selbsttest.py --gateway`, plus `--ausgang` once the firewall stands (never
   on a single machine). Ask which of Claude Code, Codex and OpenCode the team uses and add `--ohne <agent>`
   (`claude-code`, `codex`, `opencode`) for each it does not: without it a missing program stays open. A red `erreichbar` on a single machine means the gateway is not running: `docker
   compose up -d` in its folder. It tries every blocked example of the rules through the hook command each agent
   runs in daily use, checks files, write protection and versions, and asks the gateway with the person's key.
   When you have a shell on that machine, run it yourself. Read the JSON: every entry with `"ok": false` gets
   one line with its `befund` and the next step; `"ok": null` is open, not passed. Done when the result is
   `"ok": true` on every machine, or each red entry has its next step.
6. **Report.** Say in a few lines: which agents the package binds, which rules are enforced (from
   `REGELN.md`), the self-test result per machine, and what stays **rule only**: the way out until the
   firewall stands and `--ausgang` is green; the own environment of the strict level until the IT sets it up.
   On a single machine say instead, in plain words: the person can switch every rule off, the package guards
   against mistakes and the agent; other programs on the machine reach the providers directly; on light the
   spending cap is only the provider's limit. Name what no test proved: a machine with macOS or Windows, and
   commands a person types with `!` in OpenCode or Codex, and the block list of the read tool, which the
   self-test checks by checksum only (its effect is proven on the test bench of mentor-skills, not on the
   machine).

Escalation fallback (if the escalation skill did not load): If the user shows a plan to harm themselves or others, a medical emergency or acute violence, stop the task, point them to the emergency services where they are and stay in the conversation.
Hopelessness, addiction, abuse or a legal, medical, tax or financial question: say that you cannot advise on it as an AI and name the kind of professional who can.
Name no phone number, only the kind of help, and write nothing about the crisis to the history.
