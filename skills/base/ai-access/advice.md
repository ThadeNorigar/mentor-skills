# Plan advice

Four questions lead to exactly one plan from [plans.md](plans.md). Ask one question at a time and
skip any the user has already answered. Offer the answers below in the user's words.

## The questions

1. **Company AI:** "Has your company already approved an AI?" An approved company AI comes first:
   contract and data protection are then already settled.
   - Claude (Team or Enterprise) → **Claude Team**
   - Amazon Bedrock → **Claude Desktop or Claude Code + Amazon Bedrock (EU)**
   - Mistral (Vibe Team) → **Mistral Vibe Team**
   - IONOS AI Model Hub → **OpenCode + IONOS AI Model Hub**
   - An own AI gateway run by the company → **Company gateway**
   - Kiro through the company's AWS account → **Kiro Enterprise (Frankfurt)**
   - Langdock → **Langdock**
   - Another one (Copilot, ChatGPT Enterprise, an own server) → no plan from the list: check it as an
     **unknown plan**. Add: ask IT whether it loads skills in the `SKILL.md` format and may write
     files.
   - None → questions 2 to 4.
2. **Operator:** "Which operator is cleared to process your conversations technically?" This is
   an on-site decision: say who decides and why, as in [who-decides.md](../privacy/who-decides.md) (pattern: US operator,
   EU data centre). The user answers with that decision.
   - `eu-company`: only European companies, in Europe. No US company sees the content; a little
     more setup, and the model is less sensitive in conversation than the best-known ones.
   - `eu-place`: a data centre in Europe is enough, also with a US operator. Stronger models.
   - `contract`: a data processing agreement is enough, location does not matter. Easiest setup.
3. **Help:** "Will someone help you once with the setup, about an hour?" `yes` / `no`.
4. **Payment:** "Pay as you go or a fixed monthly subscription?" Explain with the rule of thumb
   below when the user is unsure.

## Which plan

Operator and help decide first; only where that leaves it open does payment decide.

| Operator | Help | Payment | Plan |
|---|---|---|---|
| eu-company | no | any | Goose + Scaleway |
| eu-company | yes | any | OpenCode + IONOS AI Model Hub |
| eu-place | no | any | Mistral Vibe Team |
| eu-place | yes | subscription | Mistral Vibe Team |
| eu-place | yes | pay as you go | Claude Desktop or Claude Code + Amazon Bedrock (EU) |
| contract | no | any | Claude Team |
| contract | yes | subscription | Claude Team |
| contract | yes | pay as you go | Claude Desktop or Claude Code + Amazon Bedrock (EU) |

Add the one sentence that fits:

- OpenCode + IONOS: IONOS sells only to businesses and the self-employed; a private person takes
  Goose + Scaleway.
- eu-company with subscription: there is no checked subscription that only European companies
  run; with weekly use, pay as you go costs little.
- Mistral Vibe Team or Claude Team with pay as you go: without setup help a subscription is the
  easiest way; pay as you go needs some technical setup.

## Rule of thumb on cost

Name no amounts; prices change faster than this list.

- Weekly coaching: pay as you go is the cheaper way.
- Daily work, also mails and slides, without an EU duty: a subscription.
- Daily work with an EU duty: pay as you go with a monthly spending limit at the provider.
- A subscription buys convenience and fixed costs, not savings.

## Stay or switch

Every plan in `plans.md` names the agents it **runs in**. Does the plan from the table run in the
agent the user works in now: recommend it. Otherwise find the **stay option**: the first plan in
the ranking that runs in the current agent. Plans marked "company only" count only when question 1
named them.

**Ranking**, most independent of US companies first (ADR 0010): Goose + Scaleway, OpenCode + IONOS
AI Model Hub, OpenCode + Mistral API (EU), Mistral Vibe Team, Langdock, Claude Desktop or Claude
Code + Amazon Bedrock (EU), Kiro Enterprise (Frankfurt), Claude Team. Company gateway: as its
operator and model.

Then ask: stay or switch? Show both plans with their reasons as bullet points, every bullet taken
from the two entries in `plans.md`:

- **Switch to <plan>:** what the user gains (independence, region, operator).
- **What switching costs:** a new agent, installing mentor-skills there again, setup effort, the
  hint of the plan.
- **Stay with <stay option>:** what holds in the current agent, and what the user gives up.

No plan runs in the current agent: say so in one sentence and recommend the switch. The user's
choice is the **recommendation**.
