# Checked plans

List date: **2026-11-26**. Write this date as `plan_list_version`. Maintained together with the
entry guide, which also holds the setup steps for every plan: https://adrianphilipp.de

A **plan** is agent + model provider + tier. It is checked when three points hold: region,
data processing agreement (DPA), training off. "Read" fields are configuration fields you may
read; everything else the user confirms.

## Claude Desktop or Claude Code + Amazon Bedrock (EU)

- Model provider: Amazon Web Services (Bedrock). Tier: an AWS account; no Anthropic account.
- Expected endpoint and region: Bedrock in an EU region, inference profile `eu.` (not
  `global.`), for example `eu-central-1` (Frankfurt).
- Read: Claude Code `CLAUDE_CODE_USE_BEDROCK`, `AWS_REGION`, `ANTHROPIC_BEDROCK_REGION_PREFIX`.
  Claude Desktop keeps it in the app profile: ask, the user sees it under Developer >
  Configure Third-Party Inference.
- DPA: part of the AWS service terms, no separate step.
- Training switch: none, Bedrock does not train on prompts. Write `training_off: not applicable`.
- Note: AWS is a US company.

## Claude Team

- Agent: claude.ai, Claude Desktop or Claude Code, signed in with a Team account.
- Model provider: Anthropic. Tier: Team (at least two seats). Pro and Max are consumer tiers.
- Expected region: USA. Data is stored in the US under standard contractual clauses (SCC).
  Write `region: USA (confirmed)` and `note: USA (SCC).`
- DPA: part of the Commercial Terms of a Team account, no separate step.
- Training switch: none, Team content is not used for training. `training_off: not applicable`.

## Mistral Vibe Team

- Agent: Mistral Vibe desktop app or Vibe CLI. Model provider: Mistral AI. Tier: Team.
- Expected region: EU/EEA. Read: Vibe CLI `config.toml` field `api_base`.
- DPA: part of the Team contract, no separate step.
- Training switch: yes, on by default. Path: admin area > Privacy. API and Vibe have separate
  switches; both must be off.
- Note: Mistral runs on data centres of Microsoft, Google and CoreWeave; the EU address fixes the
  place, not the operator.

## OpenCode + Mistral API (EU)

- Agent: OpenCode (desktop or terminal). Model provider: Mistral AI, API with a business account.
- Expected endpoint: `api.eu.mistral.ai`. Read: `opencode.json`, field `baseURL`.
- DPA: part of the API contract, no separate step.
- Training switch: yes, for the API, in the admin area > Privacy.
- Note: as for Mistral Vibe Team.

## OpenCode + IONOS AI Model Hub

- Agent: OpenCode. Model provider: IONOS (Germany). Tier: business customers only.
- Expected region: Germany. Read: `opencode.json`, field `baseURL` (an IONOS address).
- DPA: part of the IONOS contract, no separate step.
- Training switch: none, IONOS does not train on prompts. `training_off: not applicable`.

## Goose + Scaleway

- Agent: Goose Desktop. Model provider: Scaleway Generative APIs (France).
- Expected region: Paris. Read: the provider entry in the Goose configuration, if it lies in
  the working folder; otherwise ask, the user sees it in Goose under the provider settings.
- DPA: not yet evidenced for this list. The user confirms it; write
  `note: DPA confirmed by the user.`
- Training switch: none, Scaleway does not train on prompts. `training_off: not applicable`.

## Known unsuitable

Consumer tiers have no DPA for business use: Claude Free, Pro and Max; Mistral Le Chat and Vibe
Pro; ChatGPT Plus. ChatGPT Business and the Gemini app offer EU data residency only in their
enterprise tiers. Result: `status: mismatch`, reason in one sentence, link to the entry guide.
