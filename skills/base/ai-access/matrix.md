# Matrix: model route, data category, plan

The one place for which **model route** each **data category** needs and which route each plan in
[plans.md](plans.md) takes. `ai-access` reads it for the floor, for stay or switch and when the user
asks what pseudonymising or anonymising changes; the guardrails read it to propose a route per protection class and to register a
model. This matrix is a **template**: the data protection officer decides, or the management where
there is none. Say who decides and why as in [who-decides.md](../privacy/who-decides.md); the
reasons in everyday words live there, not here.

## Model routes

A model route is how a model is reached. A higher route is stricter.

| Route | Meaning | Answer to question 3 |
|---|---|---|
| 0 | consumer tier, no DPA for business use | unsuitable |
| 1 | US provider with a DPA | contract |
| 2 | EU region at a US group, or an EU company on US-run data centres | eu-place |
| 3 | EU company without a US parent, in Europe | eu-company |
| 4 | local, own server or network | none: no plan from the list, ask IT |

## Data category and route

`fits`: the template says this route is enough. `on site`: the template sets nothing, the data
protection officer or the management decides. `IT`: no listed plan fits, the IT builds it. `no`: does
not fit. A data category's **floor** is its lowest route marked `fits`. Several categories in one
request: the strictest counts. The key in the first column is the `data_kind` of the plan note. The columns Pseudonymised and Anonymised say what the treatment does to the floor.

| Data category | 0 | 1 | 2 | 3 | 4 | Pseudonymised | Anonymised | Source |
|---|---|---|---|---|---|---|---|---|
| business | no | fits | fits | fits | fits | same floor | same floor | Art. 28, 44–46 GDPR |
| sensitive | no | on site | on site | on site | on site | same floor | same floor | Art. 9 GDPR, § 80 SGB X, § 393 SGB V, § 203 StGB |
| customer-clause | no | no | no | fits | fits | same floor | same floor | the customer contract |
| classified | no | no | no | no | IT | no | no | VSA, BSI approval |
| never | no | no | no | no | no | no | no | AI Act Art. 5 |

- `business`: ordinary business data, also personal data such as names and mail addresses of
  staff or customers. The research names employee data as a reason for route 2; the template leaves
  the choice above route 1 to the company.
- `sensitive`: health or social data (route 2 only with C5 type 2 and a branch in Germany), or a
  professional secret of doctors, lawyers, tax advisers (route 3 under a strict reading; a DPA does
  not replace the written duty of secrecy). The research rules out route 1 for both; the template
  still sets nothing here, because the decision is on site (ADR 0014).
- `customer-clause`: a customer contract rules out US providers. The clause binds the content, so
  no treatment lowers it.
- `classified`: classified material, a network without internet.
- `never`: practices the AI Act bans on every route, such as emotion recognition at the workplace.
  A ban on the practice, not on data: no treatment makes it allowed.

## Pseudonymised

The gateway replaces each name on the **person list** and each identifier its detectors find
(mail, IBAN, tax ID, social security number, card number) with a placeholder, and translates the
answer back. Everything else leaves in plain text: a person missing from the list, a role, a date,
the story around them. Pseudonymised data stay personal data for the company, which holds the key.
For the provider they count as not personal only when it cannot point to the person by other means,
and the plain text around the placeholders often lets it. A transfer outside the EU stays a
transfer. So the floor stays where the data category puts it, and the gateway picks the model as for
passing through: at or above the route of the protection class. Pseudonymising lowers the harm if
the provider leaks; it does not lower the route.

## Anonymised

The gateway replaces the same names and identifiers with **count markers** (`[[PERSON_1]]`) and
keeps nothing to translate back. Only data that no longer point to a person are outside data
protection law, and that depends on the rest of the text: a role, a date or a rare event can still
point to one person. The template keeps the floor of the data category; a lower route for a class that
is only anonymised is an on-site decision.

## Plans

The route each plan in [plans.md](plans.md) takes: the highest route the plan meets. Its answer to
question 3 stands in the table Model routes.

| Plan | Route |
|---|---|
| Goose + Scaleway | 3 |
| OpenCode + IONOS AI Model Hub | 3 |
| OpenCode + Mistral API (EU) | 2 |
| Mistral Vibe Team | 2 |
| Langdock | 2 |
| OpenCode + Azure Foundry (Data Zone EU) | 2 |
| Claude Desktop or Claude Code + Amazon Bedrock (EU) | 2 |
| Kiro Enterprise (Frankfurt) | 2 |
| Claude Team | 1 |
| Company gateway | as its operator |

Mistral is a European company, but its data centres are run by Microsoft, Google and CoreWeave. The
research lists it at route 3 with that restriction; this list counts it as route 2.

## Sources

- Routes and data categories: `docs/research/2026-12-13-mail-skillset-firma.md`, section 3 (routes 1
  to 4, DPF list of 2026-12-13, CLOUD Act).
- Mistral, Bedrock, Azure: `docs/research/2026-12-13-mistral-wege.md`.
- Plans and their evidence: [plans.md](plans.md).
- Person list, placeholders, count markers: `docs/research/2026-12-23-pseudonymisierung-spike.md`,
  sections Namen and Offen.
- Pseudonymised and anonymised data: GDPR Art. 4(5) and Recital 26, CJEU C-413/23 P of 2025-09-04,
  EDPB Guidelines 01/2025; AI Act Art. 5(1)(f): `docs/research/2026-12-23-pseudonymisierung-recht.md`.
