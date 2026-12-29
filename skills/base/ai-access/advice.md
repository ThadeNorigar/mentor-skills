# Plan advice

Five questions lead to exactly one plan from [plans.md](plans.md). Ask one question at a time and
skip any the user has already answered. Offer the answers below in the user's words.

## The questions

1. **Company AI:** "Has your company already approved an AI?" An approved company AI comes first:
   contract and data protection are then already settled.
   - Claude (Team or Enterprise) → **Claude Team**
   - Amazon Bedrock → **Claude Desktop or Claude Code + Amazon Bedrock (EU)**
   - Mistral (Vibe Team) → **Mistral Vibe Team**
   - IONOS AI Model Hub → **OpenCode + IONOS AI Model Hub**
   - Microsoft Azure / Foundry, a model sold by Azure (such as Mistral) → **OpenCode + Azure Foundry
     (Data Zone EU)**
   - An own AI gateway run by the company → **Company gateway**
   - Kiro through an AWS account of the company, or of the own business when self-employed → **Kiro
     Enterprise (Frankfurt)**
   - Langdock → **Langdock**
   - Another one (Copilot, ChatGPT Enterprise, an own server) → no plan from the list: check it as an
     **unknown plan**. Add: ask IT whether it loads skills in the `SKILL.md` format and may write
     files.
   - None → questions 2 to 5.
2. **Data:** "What kind of data will you work on with the AI?" The answer sets the **floor** for
   question 3 (section Floor from the data); it never picks a plan by itself. More than one fits:
   the strictest counts. Asked whether pseudonymising or anonymising lowers the floor: answer from
   the sections Pseudonymised and Anonymised in [matrix.md](matrix.md).
   - `business`: ordinary business data.
   - `sensitive`: health or social data, or a professional secret (doctors, lawyers, tax
     advisers). Set no floor yourself. Explain in at most three bullet points, in everyday words,
     from the patterns "Health and other sensitive data" and "Professional secrecy" in
     [who-decides.md](../privacy/who-decides.md), and say that the data protection officer, or the
     management where there is none, decides which answer to question 3 fits. The user answers
     question 3 with that decision. Not decided yet: the user picks an answer for now, and the plan
     note gets `decision_on_site: open`.
   - `customer-clause`: a contract with a customer rules out US providers.
   - `classified`: classified material, or a network without internet. No plan from the list fits:
     say so, refer the user to their IT and end. The plan note: see `classified` in
     [SKILL.md](SKILL.md).
3. **Operator:** "Which operator is cleared to process your conversations technically?" This is
   an on-site decision: say who decides and why, as in [who-decides.md](../privacy/who-decides.md) (pattern: US operator,
   EU data centre). The user answers with that decision. Offer only answers at or above the floor;
   name a floor in one sentence with its reason.
   - `eu-company`: only European companies, in Europe. No US company sees the content; a little
     more setup, and the model is less sensitive in conversation than the best-known ones.
   - `eu-place`: a data centre in Europe is enough, also with a US operator. Stronger models.
   - `contract`: a data processing agreement is enough, location does not matter. Easiest setup.
4. **Help:** "Will someone help you once with the setup, about an hour?" `yes` / `no`.
5. **Payment:** "Pay as you go or a fixed monthly subscription?" Explain with the rule of thumb
   below when the user is unsure.

## Floor from the data

The floor is the lowest answer to question 3 the data allow. Look up the data in
[matrix.md](matrix.md), table Data category and route: the lowest route marked `fits` is the floor,
with the answer the table Model routes gives for it. Route 1 (`contract`) is the lowest answer, so it
sets no floor. `on site` on every route, as for `sensitive`: the decision on site is the floor. A
decision on site (data protection officer or management) is a floor as well: the answer it gives to
question 3. For `sensitive` the answer to question 3 is the floor also while the decision is open:
the provisional choice holds until the decider speaks.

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
the ranking that runs in the current agent and **meets the floor** (its route in
[matrix.md](matrix.md), table Plans, at or above the floor). Plans marked "company only" count only
when question 1 named them. Without a floor, any
plan in the ranking can be the stay option. No plan in the current agent meets the floor: there is
no stay option.

**Ranking**, most independent of US companies first (ADR 0010):

| Rank | Plan |
|---|---|
| 1 | Goose + Scaleway |
| 2 | OpenCode + IONOS AI Model Hub |
| 3 | OpenCode + Mistral API (EU) |
| 4 | Mistral Vibe Team |
| 5 | Langdock |
| 6 | OpenCode + Azure Foundry (Data Zone EU) |
| 7 | Claude Desktop or Claude Code + Amazon Bedrock (EU) |
| 8 | Kiro Enterprise (Frankfurt) |
| 9 | Claude Team |
| - | Company gateway |

Then ask: stay or switch? Show both plans with their reasons as bullet points, every bullet taken
from the two entries in `plans.md`:

- **Switch to <plan>:** what the user gains (independence, region, operator).
- **What switching costs:** a new agent, installing mentor-skills there again, setup effort, the
  hint of the plan.
- **Stay with <stay option>:** what holds in the current agent, and what the user gives up.

No stay option: say so in one sentence, with the floor as the reason when there is one, and
recommend the switch. The user's choice is the **recommendation**.
