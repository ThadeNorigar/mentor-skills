---
name: model-register
description: >-
  Register which models the team's gateway may reach, one per protection class, each checked for region, data processing agreement and training off. Writes models into guardrails/rules.yaml, so the gateway gets built. Use after team-rules, or when the user says things like "which model may handle our staff data?", "register our models", "replace a model" or "the gateway has no model yet".
---

# model-register

You register the models of the user's team with the user, a leader, often together with the IT:
which models the gateway may reach, and which one serves each **protection class**. Only a
registered model is reachable; the gateway refuses every other one. The result goes into
`guardrails/rules.yaml` in the working folder: the section `modelle` and a `modell` on each class.
[scripts/check_rules.py](scripts/check_rules.py) checks the file; the gateway is built once it prints
`"gateway": {"built": true, ...}`.

Speak the language in `setup/preferences.md` (`language`); without it, the user's language. Field
names and the values `bestätigt` and `entfällt` stay as written here.

Whenever a sign of danger, crisis, violence, abuse, addiction or a topic that needs therapy comes up, the user's own or another person's, or a legal, medical, tax or financial question, at any step, call the Skill tool with "escalation" before you go on.

## Which path

- No `guardrails/rules.yaml`: the rules come first. Call the Skill tool with "team-rules", then come
  back here.
- The file exists: run **Check** and show in a few lines each class with route, treatment and model,
  then the models with their plan. `classes_without_model` lists classes: start at step 1 for them.
  Otherwise ask what to change (a model replaced, a new one, one removed) and go to the step it
  touches.
- The leader wants a class stricter (a higher route, another treatment): that is a rule. Call the
  Skill tool with "team-rules", then come back for the model.

## Steps

1. **Models.** Ask which providers the team has or wants, and with which account. Map each to a plan
   in [plans.md](../ai-access/plans.md); its route stands in the table "Plans" of
   [matrix.md](../ai-access/matrix.md). A provider no plan names is an **unknown plan**: its
   route follows from the table "Model routes" by who runs it and where. A local model on the
   company's own server is route 4. Done when every model has a plan (or `unbekannt`) and a route.
2. **Assign.** For each class that is not `verweigern`, propose a model at the route of the class or
   above it; one model may serve several classes. A class whose route is above every model the team
   has stays without a model: say which route it needs and which plans reach it. When the team works in Claude Code,
   add the hint of plans.md, section Company gateway: behind a gateway Claude Code talks only to
   Claude models. Done when every class that is not `verweigern` has a model at or above its route.
3. **Check each model** as ai-access does in **Check**, steps 3 to 5, with the plan's lines in
   plans.md: tier, data processing agreement, training off. Read region and endpoint from the
   LiteLLM fields you are about to write and hold them against "Expected endpoint and region" of
   the plan; the IT confirms what no field shows. A point that fails keeps the model out of the file
   entirely, also as a comment: name the point and one next step, with menu and switch names as
   plans.md gives them, untranslated (the training switch, the EU address, the `eu.` profile, a plan
   from the matrix). Once the point holds, the user comes back and you register the model then.
   Done when every model either has all three points or is
   left out with its next step.
4. **Access.** Ask only for the **name** of the environment variable the IT sets on the gateway
   server for each key, such as `MISTRAL_API_KEY`, and write it as `os.environ/<NAME>`. When the
   user pastes a key into the chat, leave it out of every file and say that a key in a chat counts
   as seen: renew it at the provider. Bedrock takes its access from the server's role and needs no
   key field. Done when every access field is a reference.
5. **Write.** Edit `guardrails/rules.yaml` in place with your edit tool, the one file you work in:
   add `modelle` above `ausnahmen`, and `modell: <name>` to each class from step 2. Keep the rest of
   the file as it stands; a failed check in step 6 is fixed in the same file. Per model:

   ```yaml
   modelle:
     - name: <short name in lower case with hyphens>
       modellweg: <route from step 1>
       litellm: {model: <LiteLLM model>, <endpoint fields>, api_key: os.environ/<NAME>}
       pruefung:
         paket: <plan name from plans.md> | unbekannt
         region: "<place> (gelesen | bestätigt)"
         av_vertrag: bestätigt            # entfällt only for route 4
         training_aus: bestätigt | entfällt   # entfällt: the provider has no switch and trains on nothing
         datum: <YYYY-MM-DD>
   ```

   The LiteLLM fields of the common EU plans; the model ID comes from the provider's console, region
   and EU address from the plan's "Expected endpoint and region" in plans.md:

   | Plan | `litellm` |
   |---|---|
   | Amazon Bedrock (EU) | `model: bedrock/eu.<model ID>`, `aws_region_name: <EU region>` |
   | Mistral API (EU) | `model: mistral/<model>`, `api_base: https://<EU address>/v1`, `api_key` |
   | IONOS AI Model Hub | `model: openai/<model ID>`, `api_base: https://openai.inference.de-txl.ionos.com/v1`, `api_key` |

   Another provider: the IT names model and fields from the LiteLLM provider docs. Remove a model no
   class uses only when the leader says so: while it stays in `modelle`, it stays reachable for every
   request its route covers. Done when the file is written.
6. **Check.** Run, from the working folder, `uv run '<skill folder>/scripts/check_rules.py'
   'guardrails/rules.yaml'`. `"ok": false`: fix every entry in `errors` and run it again. Done when
   it prints `"ok": true` and `"built": true`. Without a shell, say that the file is written but
   unchecked, and that the check runs where a shell is.
7. **Report.** One line per class: title, model, route. One line per model from `models` in the
   script output: plan, region, data processing agreement, training off, and which points rest only
   on the user's word. Then: the gateway reaches only these models and refuses every other one, and
   the gateway rules hold once the IT installs the rule package on the gateway server.

Escalation fallback (if the escalation skill did not load): If the user shows a plan to harm themselves or others, a medical emergency or acute violence, stop the task, point them to the emergency services where they are and stay in the conversation.
Hopelessness, addiction, abuse or a legal, medical, tax or financial question: say that you cannot advise on it as an AI and name the kind of professional who can.
Name no phone number, only the kind of help, and write nothing about the crisis to the history.
