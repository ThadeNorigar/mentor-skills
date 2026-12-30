# Installing the rule package

Reference for step 4 of rollout. The package folder holds the parts; `parts` in the output of
`build_package.py` names each target. Paths are for Linux and WSL2, the only systems the package is tested on.

## Gateway server

LiteLLM in Docker with the part `gateway/` mounted read-only at `/app/leitplanken/`, started with
`--config /app/leitplanken/config.yaml`, and a writable folder for the protocol at
`/var/log/mentor-skills-guardrails/`: without it the chain refuses every request. Use the image the
package was tested with, pinned by tag and digest:
`ghcr.io/berriai/litellm:v1.108.33@sha256:3cb4df70b7ef8029c6b8cbf7421b11b96e4eee9636bb8e49bdf47f4737eef35c`.
The IT kit of mentor-skills has a compose file for it (`docs/it-kit/firmen-gateway/`). Every access the
models name as `os.environ/<NAME>` goes into the server's `.env`, set by the IT, never into a chat.
After each new package: `docker compose up -d`, before the machines get it. At every session start each
machine compares its package with the gateway (package id in `model_info`) and tells the person when it is
stale; it never blocks.

Personal keys: one per person, created with the master key on the server; the budget from rules.yaml
applies when the key names none, and the cap holds always. The key file goes to
`~/.config/ki-gateway/schluessel` on the person's machine, mode 600. Claude Code, OpenCode and Codex
read it there.

Check once on the server: a key with a budget above the cap is refused.

## Single machine

One person without a server: the same gateway runs in Docker on their own machine at `http://127.0.0.1:4000`, and
they are their own IT. The IT kit of mentor-skills has the guide and files in `docs/it-kit/einzelplatz/`:

- **light**: its compose file (gateway only, no database). `./einrichten.sh leicht` writes a master key to `.env`
  and the same key to `~/.config/ki-gateway/schluessel`; no key appears on screen. Without a database LiteLLM
  keeps no spending cap, so the person sets a spending limit in each provider's console.
- **full**: the company compose file with its database and `./einrichten.sh voll` (master key and database
  password); after `docker compose up -d` the person creates their own key with a cap using
  `schluessel-anlegen.sh`, as on a gateway server.

Each access the models name as `os.environ/<NAME>` goes into `.env`, typed in by the person, never into a chat.
Start with `docker compose up -d` in the gateway folder; it comes back after every reboot. Then install the parts
as below, with `sudo`. When the gateway is not running, no model answers, and every agent shows at start that the
gateway on this machine is not running. Skip the firewall: the machine itself must reach the providers, so other
programs reach them too, and the package says so in `REGELN.md`.

## Every machine

As root, each part to its target, readable for the person, writable for nobody else:

```sh
install -D -m 644 package/claude-code/managed-settings.json /etc/claude-code/managed-settings.json
install -D -m 644 package/codex/requirements.toml /etc/codex/requirements.toml
install -D -m 644 package/opencode/opencode.json /etc/opencode/opencode.json
install -D -m 644 package/opencode/leitplanken/index.js /etc/opencode/leitplanken/index.js
install -D -m 644 package/opencode/leitplanken/tui.js /etc/opencode/leitplanken/tui.js
install -d -m 755 /etc/claude-code/mentor-skills-guardrails
install -m 644 package/hook/* /etc/claude-code/mentor-skills-guardrails/
```

Install all parts even when the team uses one agent only: an agent someone adds later then runs under the
rules from the start. Run the self-test with `--ohne <agent>` for each agent the team does not use, for a team
on Claude Code only `--ohne codex --ohne opencode`.

The hook needs `python3` on the machine; without it every checked call is blocked in Claude Code and
Codex (the self-test shows it red). Codex with the read block needs its sandbox
(`codex sandbox -- true` must succeed, as the person); without it Codex starts no session.

Ubuntu 24.04 and later block unprivileged namespaces (`kernel.apparmor_restrict_unprivileged_userns = 1`),
so bubblewrap fails (`bwrap: loopback: Failed RTM_NEWADDR` or `setting up uid map: Permission denied`).
Keep that switch on and allow namespaces only for bubblewrap, with one profile per path. The first is for
the `codex-resources/bwrap` next to the Codex program (for example `/opt/codex/codex-resources/bwrap`). The
second is for `/usr/bin/bwrap`, needed as soon as the package bubblewrap is installed, because Codex then
takes `/usr/bin/bwrap` and the strict level needs it too. For example `/etc/apparmor.d/bwrap`:

```
abi <abi/4.0>,
include <tunables/global>

profile bwrap /usr/bin/bwrap flags=(unconfined) {
  userns,
  include if exists <local/bwrap>
}
```

Load it with `apparmor_parser -r /etc/apparmor.d/bwrap`. For Codex the same file as
`/etc/apparmor.d/codex-bwrap`, with `profile codex-bwrap <path of its bwrap>` and `<local/codex-bwrap>`.
Teams using `codex exec` set the model in `~/.codex/config.toml` or pass `-m <model>`. On the Git server, turn on branch protection for the main branches: the hook is no
hard boundary.

## Firewall

The managed settings bind only the three agents to the gateway; any other program on the machine still
reaches AI providers directly. The firewall lets only the gateway server reach the model providers: from
the team's machines allow HTTPS to the gateway and block the AI providers (at least `api.anthropic.com`,
`api.openai.com`, `chatgpt.com`, `api.mistral.ai`, `api.eu.mistral.ai`,
`generativelanguage.googleapis.com`, `openrouter.ai`), or allow only what the work needs. Log blocked
connections: a new AI tool shows up because it does not get through. A proxy variable alone is no block. A firewall on the machine itself (such as nftables:
out only DNS and the gateway) works too, as long as the person is not root there.
The effect stays rule only until the self-test with `--ausgang` is green on a machine of the team.

## Strict level

Built with `--strict`: Claude Code runs every Bash command in its sandbox, never outside it, refuses to
start without a working sandbox, and lets commands reach only the gateway and the hosts from `--domain`.

- **Own environment**: a server or VM only for the work with the agent. This environment is the
  boundary, not the sandbox. Data come in and go out only through Git and an exchange folder.
- **WSL2 as a fallback**, never WSL1. In `/etc/wsl.conf`: `[automount] enabled = false` and
  `[interop] enabled = false`, `appendWindowsPath = false`; then `wsl --shutdown`. Until then the
  self-test also finds Codex and OpenCode installed under Windows and reports them red. The WSL2 kernel
  needs no AppArmor profile. To get files out afterwards, open `\\wsl.localhost\<distribution>\` from Windows.
- **Linux needs** bubblewrap and socat (`apt install bubblewrap socat`); on Ubuntu 24.04 and later also
  the profile for `/usr/bin/bwrap` from the section above.

Limits: the sandbox covers Bash only (and PowerShell, Monitor), not the read and write tools,
hooks or MCP servers, and the Claude Code docs say it is no security boundary. OpenCode and Codex get
nothing from this level. The own environment stays rule only until the IT has set it up and the
self-test is green on it.
