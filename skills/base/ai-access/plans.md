# Checked plans

List date: **2026-12-29**. Write this date as `plan_list_version`. Which plan fits whom:
[advice.md](advice.md).

A **plan** is agent + model provider + tier. It is checked when three points hold: region,
data processing agreement (DPA), training off. "Read" fields are configuration fields you read;
everything else the user confirms. "Runs in" names the agents the plan works in.
"Company only" plans count only when the user's company approved them. "Setup" is for the user to
follow; you guide, the user types every key into the agent's own settings, never into the chat.

## Claude Desktop or Claude Code + Amazon Bedrock (EU)

- Runs in: Claude Desktop, Claude Code.
- Model provider: Amazon Web Services (Bedrock). Tier: an AWS account; no Anthropic account.
- Expected endpoint and region: Bedrock in an EU region, inference profile `eu.` (not
  `global.`), for example `eu-central-1` (Frankfurt).
- Read: Claude Code `CLAUDE_CODE_USE_BEDROCK`, `AWS_REGION`, `ANTHROPIC_BEDROCK_REGION_PREFIX`.
  Claude Desktop keeps it in the app profile: ask, the user sees it under Developer >
  Configure Third-Party Inference.
- DPA: part of the AWS service terms, no separate step.
- Training switch: none, Bedrock does not train on prompts. Write `training_off: not applicable`.
- Independence: low. EU region and DPA, but Amazon and Anthropic are US companies.
- Setup effort: high, one to two hours with help. On Windows the install needs administrator rights.
- Setup:
  1. Create an AWS account. In the Bedrock console enable the Anthropic models (use case form),
     region `eu-central-1`.
  2. Create access: a Bedrock API key or sign-in through SSO. Set a budget alert at AWS.
  3. Claude Desktop: install, do not sign in, enable Developer Mode under Help > Troubleshooting,
     then enter Bedrock with the `eu.` profile under Developer > Configure Third-Party Inference.
     Claude Code: set the three read fields above in its settings.
- Note: AWS is a US company.

## Claude Team

- Runs in: Claude Code, Claude Desktop, claude.ai (light mode).
- Model provider: Anthropic. Tier: Team (at least two seats). Pro and Max are consumer tiers.
- Expected region: USA. Data is stored in the US under standard contractual clauses (SCC):
  Anthropic is not certified under the EU-US Data Privacy Framework (official list, evidence
  2026-12-13). Write `region: USA (confirmed)` and `note: USA (SCC).`
- DPA: part of the Commercial Terms of a Team account, no separate step.
- Training switch: none, Team content is not used for training. `training_off: not applicable`.
- Independence: low. Storage in the USA, covered by standard contractual clauses.
- Setup effort: low, about 15 minutes.
- Setup: create a Claude Team account (also for one person), then sign in with it in the agent.

## Mistral Vibe Team

- Runs in: Mistral Vibe (desktop app or Vibe CLI).
- Model provider: Mistral AI. Tier: Team.
- Expected region: EU, only through the address `api.eu.mistral.ai`. Read: Vibe CLI
  `config.toml` field `api_base`. `api.mistral.ai` makes no promise where it computes
  (evidence 2026-12-13).
- DPA: part of the Team contract, no separate step.
- Training switch: yes, on by default. Path: admin area > Privacy. API and Vibe have separate
  switches; both must be off.
- Independence: medium. European company, but data centres of Microsoft, Google and CoreWeave.
- Setup effort: low. Hint: unproven whether the desktop app connects local tools and writes to
  storage; if not, part of the assistant is missing.
- Setup: book the Team tier, switch both training switches off, install the Vibe app and sign in.
- Note: the EU address fixes the place, not the operator.

## OpenCode + Mistral API (EU)

- Runs in: OpenCode (desktop or terminal).
- Model provider: Mistral AI, API with a business account.
- Expected endpoint: `api.eu.mistral.ai`, the only address that keeps inference in the EU.
  `api.mistral.ai` makes no promise where it computes: a mismatch. Read: `opencode.json`, field
  `baseURL` (evidence 2026-12-13).
- DPA: part of the API contract, no separate step.
- Training switch: yes, for the API, in the admin area > Privacy.
- Independence: medium, as for Mistral Vibe Team.
- Setup effort: medium, some technical work for account and provider. Hint: the EU address costs
  a surcharge on the list price and offers no agents, batch or files; accounts and billing may
  run outside the EU.
- Setup: create a business account and an API key, switch training off for the API, install
  OpenCode, add a custom provider with the address `api.eu.mistral.ai` and the key.

## OpenCode + IONOS AI Model Hub

- Runs in: OpenCode.
- Model provider: IONOS (Germany). Tier: business customers and the self-employed only.
- Expected region: Germany. Read: `opencode.json`, field `baseURL` (an IONOS address).
- DPA: part of the IONOS contract, no separate step.
- Training switch: none, IONOS does not train on prompts. `training_off: not applicable`.
- Independence: high. Model at IONOS in Germany. OpenCode comes from a US company and fetches a
  model catalogue on start; conversations do not go there.
- Setup effort: medium, best with help.
- Setup: create a business account for the AI Model Hub and an API key, install OpenCode, add a
  custom provider with the IONOS address (`baseURL`) and the key.

## Goose + Scaleway

- Runs in: Goose Desktop.
- Model provider: Scaleway Generative APIs (France). Also for private persons.
- Expected region: Paris. Read: the provider entry in the Goose configuration, if it lies in
  the working folder; otherwise ask, the user sees it in Goose under the provider settings.
- DPA: not yet evidenced for this list. The user confirms it; write
  `note: DPA confirmed by the user.`
- Training switch: none, Scaleway does not train on prompts. `training_off: not applicable`.
- Independence: high, the only checked plan where no conversation touches a US company. Goose
  comes from a US foundation but sends nothing when telemetry is declined.
- Setup effort: medium, 30 to 60 minutes, no configuration file. Hint: the model is less sensitive
  in conversation than the best-known ones.
- Setup: create a Scaleway account and an API key under Generative APIs, conclude the DPA, install
  Goose Desktop, decline telemetry on first start, choose Scaleway as provider and paste the key.

## Company gateway

- Company only. Runs in: Claude Code, OpenCode.
- The company's IT runs an own gateway in front of a model; the agent talks to the gateway.
  Model provider: the model behind it, which the IT names.
- Expected region: the region of the model behind the gateway, as the IT names it.
- Read: Claude Code `ANTHROPIC_BASE_URL` (the gateway address); OpenCode `opencode.json`, field
  `baseURL`. A key or token is only "set" or "missing".
- DPA: between the company and the model provider; the user confirms the IT has it.
- Training switch: as for the model behind the gateway; the user confirms it is off.
- Independence: as the operator and model behind the gateway.
- Setup effort: low for the user once the IT gives a personal key, best with a monthly limit.
- Setup: the IT gives the gateway address and a personal key. Claude Code: put both into its
  settings (`ANTHROPIC_BASE_URL` and the key). OpenCode: a custom provider with that `baseURL`.
- Hint: behind a gateway Claude Code talks to only Claude models; Anthropic does not support
  routing it to other models (evidence 2026-12-13). The IT runs the gateway software at a fixed
  version and updates it soon: in March 2026 a release of a common gateway on PyPI carried a
  credential stealer.
- Note: the gateway sees every conversation; write its operator into `note`.

## OpenCode + Azure Foundry (Data Zone EU)

- Company only. Runs in: OpenCode (desktop or terminal).
- Model provider: Microsoft Azure (Foundry), only a model "sold by Azure", for example Mistral
  Large; Mistral sees no conversation. A partner model the maker sells itself (Claude in Foundry)
  is not this plan: check it as an unknown plan. Tier: the company's Azure subscription.
- Expected endpoint and region: a deployment of type "Data Zone Standard" in the EU, which may
  include EFTA states such as Norway and Switzerland, or "Standard" in an EU region. "Global
  Standard" computes anywhere: a mismatch (evidence 2026-12-21). The type is not in a file, so
  write `region: EU (confirmed)`.
- Read: `opencode.json`, field `baseURL`: the address of the company's Foundry resource,
  `https://<resource>.services.ai.azure.com/openai/v1` (or `.openai.azure.com/openai/v1`). Write
  it as `endpoint: <resource>.services.ai.azure.com/openai/v1`, without the resource name. Ask
  for the deployment type and the model; the IT sees both in the Foundry portal under the
  deployment.
- DPA: the Microsoft Products and Services DPA, part of the Azure subscription, no separate step.
  Microsoft is certified under the EU-US Data Privacy Framework (evidence 2026-12-21).
  Professional secrecy (§ 203 StGB): an own addendum from Microsoft is not evidenced for this
  list; the company asks Microsoft, the data processing agreement does not replace it.
- Training switch: none, Azure does not train on prompts. `training_off: not applicable`.
  Abuse monitoring stores prompts in the geography of the resource, reviewed by staff in the EEA
  unless Microsoft documents an exception. Only customers with a Microsoft account team or in an
  eligible program can apply to change it, and not for models released from 2027-01-15 on
  (evidence 2026-12-21).
- Independence: low. EU data centre, but Microsoft is a US company and subject to the CLOUD Act.
- Setup effort: low for the user once the IT has deployed the model; the deployment needs an
  Azure administrator.
- Setup:
  1. The IT creates a Foundry resource in an EU region and deploys the model with type
     "Data Zone Standard" (or "Standard"), never "Global Standard", which the portal suggests.
  2. The IT gives the address with `/openai/v1` and a key, and sets a budget alert in Azure; it
     warns, it does not stop the cost.
  3. Install OpenCode, add a custom provider with that address as `baseURL` and the key.
- Note: Microsoft is a US company.

## Kiro Enterprise (Frankfurt)

- Company only. A self-employed person with an own AWS account for the business counts as the
  company. Runs in: Kiro (IDE or CLI). Install way: README, untested.
- Model provider: AWS, through Kiro's own Bedrock account. Kiro offers no Mistral model and takes
  no own keys or endpoints (evidence 2026-12-13).
  Tier: Kiro through an AWS account of the company or of the own business, with sign-in through
  IAM Identity Center ("Your organization"). A single subscription with Google, GitHub or Builder ID
  stores data in the US with training on: known unsuitable.
- Expected region: Kiro profile Europe (Frankfurt), `eu-central-1`. Claude, MiniMax and Qwen models
  stay in the EU; GPT, Grok, Kimi, DeepSeek, GLM and Claude Fable route outside it. Advise a fixed
  EU model.
- Read: the sign-in and the profile region, before you ask (evidence 2026-12-29, the paths on
  Windows and macOS from Kiro's issue tracker, untested here). Write
  `endpoint: Kiro profile <region>` and `region: Frankfurt (read)` for `eu-central-1`.
  - Kiro CLI: `kiro-cli whoami`. Its first line names the sign-in: "Logged in with IAM Identity
    Center" fits; Builder ID, Google or GitHub is a single subscription. The line
    `arn:aws:codewhisperer:<region>:...` under "Profile" names the region.
  - Kiro IDE, sign-in: `kiro-auth-token.json` in the folder `.aws/sso/cache` of the home folder
    (Windows `%USERPROFILE%\.aws\sso\cache`). Only the fields `authMethod` and `provider`:
    `IdC` with `Enterprise` fits; `social` (Google, Github) or `BuilderId` is a single subscription.
  - Kiro IDE, region: `profile.json` in `Kiro/User/globalStorage/kiro.kiroagent`, below
    `%APPDATA%` on Windows, `~/Library/Application Support` on macOS, `~/.config` on Linux
    (or `$XDG_CONFIG_HOME`). The
    region is the part after `codewhisperer:` in the profile address (`arn`).
  - These files hold access tokens. Read them with a command that prints only the named fields
    where you can; never repeat a token, the e-mail, the start address or the account number.
    Leave the other files in `.aws/sso/cache` alone (they hold a client secret), and also
    `.aws/config`, `.aws/credentials` and every AWS command or console.
  - Nothing found: ask how the user signs in to Kiro (through the organization with IAM Identity
    Center, or with Builder ID, Google or GitHub) and which region the Kiro profile has; whoever
    set up Kiro in the AWS console sees it there.
- DPA: the AWS DPA through the AWS service terms, no separate step (evidence 2026-11-19).
- Training switch: none, content of enterprise users is not used. `training_off: not applicable`.
- Independence: low. AWS and the model makers are US companies.
- Setup effort: as Bedrock, plus a fixed monthly fee. Hint: Kiro is a code editor, and it cannot
  lock the three entries, so they can start on their own.
- Setup: the IT adds the user to Kiro with the Frankfurt profile; install Kiro, sign in through
  the company, pick a fixed EU model.
- Note: AWS is a US company.

## Langdock

- Company only. Runs in: Langdock (web, desktop), as light mode: no local storage, no local
  scripts. Install way: README, untested.
- Model provider: models on Microsoft Azure in the EU, run by Langdock (Germany). Tier: business
  customers only.
- Expected region: EU. Some models run outside it; the admin switches them off.
- Read: nothing; ask.
- DPA: concluded with the contract, no separate step (evidence 2026-11-19).
- Training switch: none, Langdock does not train on customer content. `training_off: not
  applicable`.
- Independence: medium. German operator, but Microsoft runs the data centres.
- Setup effort: low for the user once the admin set up the workspace.
- Setup: the admin allows EU models only; upload the skills as described in the README.
- Note: Microsoft is a US company.

## Known unsuitable

Consumer tiers have no DPA for business use: Claude Free, Pro and Max; Mistral Le Chat and Vibe
Pro; ChatGPT Plus; Kiro single subscriptions. ChatGPT Business and the Gemini app offer EU data
residency only in their enterprise tiers. Result: `status: mismatch`, reason in one sentence, then
the advice.
