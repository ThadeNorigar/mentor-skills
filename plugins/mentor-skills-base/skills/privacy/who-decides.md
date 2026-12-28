# Who decides: the on-site decision

Whether something is allowed under data protection law is an **on-site decision**: the user's
data protection officer makes it, or the management where there is none. The skill and the model
name the decider and explain the stakes; the verdict ("allowed", "compliant", "that's fine")
belongs to the decider.

Every skill reaches this file at its own decision point: choosing and checking an AI plan,
reading files about other people, sending sensitive data, approving a cloud tool, surveying
staff, voice typing, reading a mailbox, the agent sending mail.

## At the decision point

Say two things, in the user's language, once per session for each kind of point:

1. **Who decides.** Model (translate):

   > Whether this is fine here is for your data protection officer to decide, or your management
   > if there is none.

   Is the user the management or the data protection officer: the decision is theirs, say so. The
   user answers with that decision, and the calling skill goes on with it.
2. **Why, in everyday words:** at most three short sentences, taken from the pattern for this
   point. Describe what happens to the data, in words a person without technical background
   follows. The legal source stays out of the main text; give it in brackets only when the user
   asks for it or wants it for the data protection officer. The sources are German and EU law; in
   another country give only the EU part.

Then the calling skill goes on with its own step.

## Patterns

| Point | Everyday reason | Source, on request |
|---|---|---|
| US operator, EU data centre | A data centre in Frankfurt does not protect against US authorities if a US company runs it. | US CLOUD Act |
| Contract with the provider | The provider handles your data as a service provider for your company. The contract fixes what it does with them; without one, your company has no hold on the provider and can be fined. | Art. 28 GDPR |
| Files about other people in the AI | Whatever you give the AI goes to its provider. Your company stays responsible for whose data goes there. | Art. 5, 6 and 28 GDPR |
| Health and other sensitive data | Health, belief or union membership count as especially sensitive. The law protects them more strictly than a name. | Art. 9 GDPR |
| Professional secrecy (doctors, lawyers, tax advisers) | Secrecy for these professions is backed by criminal law. A standard data processing contract is not enough; the provider must also be bound to that secrecy, in writing. | § 203 StGB |
| Customer contract without US providers | Some customers rule out US providers in their contract. That binds the company on top of the law. | the customer contract |
| Sending to other people | A mail cannot be called back. Each recipient should see only what they need for their task. | Art. 5(1)(c) GDPR |
| Reading a mailbox | Mails hold other people's data, also of people who never expected an AI to read them. Shared mailboxes and rules for what stays closed are set by the company, not by each user. | Art. 5, 6 and 28 GDPR |
| Agent sending mail | A mail from your address counts as your company's statement and cannot be called back. Whether the agent may send at all, after a yes for each mail, is set by the company. | § 130 BGB (a declaration takes effect on receipt), § 164 BGB (acting for the company) |
| Cloud tool | A cloud tool keeps the content on its provider's servers. Your company stays responsible for what happens to it there. | Art. 28 GDPR |
| Voice typing | Voice typing sends your voice to the provider behind the button, such as Microsoft, Apple or Google, which turns it into text. What you dictate is then with that company. | Art. 28 GDPR with a business contract, otherwise Art. 6 and 44 GDPR |
| Staff survey | Answers from staff are data about staff. Many companies also involve the works council before such a survey. | Art. 6 and 88 GDPR, § 26 BDSG; works council: § 87(1) no. 6 and § 94 BetrVG |
