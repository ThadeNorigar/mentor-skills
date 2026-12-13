# Recherche: Mistral-Modelle über Bedrock, Azure, Vertex, LiteLLM und Kiro

Stand 13.12.2026. Ticket `mentor-skills-4yi`. Web-Recherche durch einen Hilfsagenten,
Primärquellen. Ergänzt `2026-11-18-ki-zugang-eu.md`, `2026-11-19-souveraenes-paket.md` und
`2026-12-13-mail-skillset-firma.md`. **Keine Rechtsberatung.** Gesamt-Confidence 80 %.

## Kurzantwort

- **AWS Bedrock: ja, aber nur kleine und mittlere Mistral-Modelle in der EU.** Devstral 2,
  Magistral Small, Ministral 3, Voxtral laufen direkt in Frankfurt (und Stockholm, Irland,
  Mailand). **Mistral Large 3 gibt es auf Bedrock in keiner EU-Region.** Auftragsverarbeiter ist
  AWS, Mistral sieht nichts.
- **Kiro: nein.** Kein Mistral-Modell, keine eigenen Schlüssel oder Endpunkte.
- **LiteLLM: ja, als Bündel vor allen Wegen.** Kern MIT, Budgets und Schlüssel je Person frei,
  SSO und Audit-Logs kostenpflichtig. 2026 ein Lieferketten-Angriff auf PyPI und mehrere kritische
  Lücken im Proxy; nur mit festgepinnten Images und zügigen Updates betreiben.
- **Große Mistral-Modelle in der EU:** Azure Foundry „Data Zone Standard“ EU (Large 3, Large 4,
  Medium 3.5) oder Mistral direkt über `api.eu.mistral.ai`.
- **Claude Code und Claude Desktop bleiben bei Claude.** Anthropic unterstützt kein Routing auf
  Nicht-Claude-Modelle über ein Gateway, auch wenn LiteLLM eine Anleitung dafür hat.

## Wege im Überblick

| Weg | Mistral-Modelle | EU-Ort | Auftragsverarbeiter | Agenten |
|---|---|---|---|---|
| Mistral direkt, `api.eu.mistral.ai` | Large 4, Medium 3.5 u. a. | EU und EFTA, 10 % Aufpreis | Mistral AI (FR) | Vibe CLI, OpenCode, Goose |
| Bedrock serverlos in der Region | Devstral 2 123B, Magistral Small 2509, Ministral 3 (3B/8B/14B), Voxtral Small | Frankfurt, Stockholm, Irland, Mailand | AWS | OpenCode, Goose; Vibe CLI über die OpenAI-kompatible Adresse (70 %) |
| Bedrock EU-Geo-Profil | Pixtral Large | Frankfurt, Stockholm, Irland, Paris | AWS | wie oben |
| Bedrock Mistral Large 3 | – | **keine EU-Region** | – | – |
| Azure Foundry, „sold by Azure“ | Large 3, Large 4, Medium 3.5, OCR 4 | Data Zone Standard EU (u. a. germanywestcentral, swedencentral) | Microsoft | Goose, OpenCode (Katalog lückenhaft) |
| Google Vertex AI | Medium 3, Small 3.1, Codestral 2 | nur europe-west4 (Niederlande) | Google | OpenCode |
| IONOS / Scaleway / OVHcloud | Small 24B / Medium 3.5, Small 3.2 / Small 3.2 | Deutschland / Paris / EU | der Anbieter | OpenCode, Goose, Vibe CLI |
| STACKIT | kein Mistral-Chatmodell (75 %) | – | – | – |
| Kiro Enterprise | **keins** | – | – | – |
| LiteLLM, selbst betrieben | alles oben | wie der Anbieter dahinter | Anbieter dahinter; die Firma betreibt das Gateway | Clients mit OpenAI- oder Anthropic-Format |

## Befunde

### AWS Bedrock

- 13 Mistral-Modelle im Katalog ([Model cards](https://docs.aws.amazon.com/bedrock/latest/userguide/model-cards.html)).
  Ministral 3 und Devstral 2 schon als „Legacy“, Ende März/April 2027.
- In der Region (kein Geo-, kein Global-Profil): Devstral 2, Magistral Small, Ministral 3 8B/14B,
  Voxtral Small in eu-central-1, eu-north-1, eu-west-1, eu-south-1
  ([Ministral 14B](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-mistral-ai-ministral-14b-3-0.html),
  [Magistral Small](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-mistral-ai-magistral-small-2509.html),
  [Devstral 2](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-mistral-ai-devstral-2-123b.html),
  [Voxtral](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-mistral-ai-voxtral-small-24b-2507.html)).
  OpenAI-kompatible Adresse `https://bedrock-runtime.<region>.amazonaws.com/openai/v1` mit
  Bedrock-API-Schlüssel.
- Mistral Large 3 nur USA, Tokio, Mumbai, Sydney, São Paulo
  ([Model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-mistral-ai-mistral-large-3.html)).
  Pixtral Large nur über `eu.`-Profil
  ([Model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-mistral-ai-pixtral-large.html)).
- Preise je Mio. Token, Frankfurt: Devstral 2 0,48 USD Eingabe, 2,40 USD Ausgabe
  ([Pricing](https://aws.amazon.com/bedrock/pricing/), Zuordnung zur Region 75 %).
- Datenfluss: Modellanbieter „don't have access to Amazon Bedrock logs or to customer prompts and
  completions“ ([Data protection](https://docs.aws.amazon.com/bedrock/latest/userguide/data-protection.html)).

### Kiro

- Modelltabelle ohne Mistral ([Models](https://kiro.dev/docs/models/)). Im EU-Profil bleiben Claude
  (ohne Fable), MiniMax M2.1/M2.5, Qwen3 Coder Next in der EU; GPT-5.6 und Amazon Ergo laufen dort
  über Global.
- Eigene Schlüssel oder Endpunkte: offener Wunsch
  ([Issue #8939](https://github.com/kirodotdev/Kiro/issues/8939)). 90 %.

### LiteLLM

- Lizenz MIT außer `litellm/enterprise/` ([LICENSE](https://github.com/BerriAI/litellm/blob/main/LICENSE)).
  Frei: virtuelle Schlüssel, Budgets, Ratenlimits, Ausgaben, Admin-Oberfläche, Presidio-Guardrails.
  Lizenz: SSO ab 6 Nutzern, Audit-Logs, Rollen, Secret Manager, Guardrails je Team
  ([Enterprise](https://docs.litellm.ai/docs/enterprise)).
- Mistral über `mistral/` mit `api_base: https://api.eu.mistral.ai/v1` (im Code geprüft, nicht
  getestet, 85 %), dazu `bedrock/`, `azure_ai/`, `vertex_ai/`.
- `/v1/messages` im Anthropic-Format für alle Anbieter
  ([Doku](https://docs.litellm.ai/docs/anthropic_unified)). Anthropic: „doesn't support routing
  Claude Code to non-Claude models through any gateway“
  ([LLM gateway](https://code.claude.com/docs/en/llm-gateway)).
- Sicherheit: litellm 1.82.7/1.82.8 auf PyPI enthielten am 24.03.2026 etwa 40 Minuten lang einen
  Zugangsdaten-Dieb ([Blog](https://docs.litellm.ai/blog/security-update-march-2026)); mindestens
  31 Hinweise zum Proxy seit Januar 2026, 5 kritisch
  ([Advisories](https://github.com/BerriAI/litellm/security/advisories)).

### Mistral direkt, Azure, Vertex

- `api.mistral.ai` „does not commit to a specific inference location“; nur `api.eu.mistral.ai`
  sichert die EU zu, mit 10 % Aufpreis, ohne Agents, Batch und Files; die Steuerebene (Konten,
  Abrechnung) kann außerhalb liegen ([Regional inference](https://docs.mistral.ai/inference/regional-inference)).
  **Korrigiert `2026-11-18-ki-zugang-eu.md`** („EWR als Standard“).
- Azure Data Zone EU: „data processed within any EU member nation“
  ([Regionen](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability));
  Ein- und Ausgaben „are NOT available to … other providers“
  ([Data privacy](https://learn.microsoft.com/en-us/azure/foundry/responsible-ai/openai/data-privacy)). 85 %.
- Vertex: Mistral nur in europe-west4 ([Locations](https://cloud.google.com/vertex-ai/generative-ai/docs/learn/locations)).

### Agenten

- OpenCode und Goose können alle Wege ([models.dev](https://models.dev/api.json),
  [Goose providers](https://github.com/block/goose/blob/main/documentation/docs/getting-started/providers.md)).
- Mistral Vibe CLI: Mistral und eigene OpenAI-kompatible Anbieter
  ([Configuration](https://docs.mistral.ai/vibe/code/cli/configuration)).
- Codex CLI: eigene Anbieter nur mit `wire_api = "responses"`
  ([Config](https://learn.chatgpt.com/docs/config-file/config-reference)); Mistrals Responses API ist
  Preview. 60 %.
- Claude Code, Claude Desktop 3P, Kiro: kein Mistral.

## Folgen für mentor-skills

- `plans.md`, Kiro: „no Mistral, no own endpoints“ ergänzen.
- `plans.md`, OpenCode + Mistral API: 10 % Aufpreis und die Grenzen von `api.eu.mistral.ai` nennen.
- Neues Paket prüfen: OpenCode oder Goose mit Mistral über Bedrock Frankfurt (AWS als einziger
  Auftragsverarbeiter, für Firmen mit AWS-Konto).
- `h9m.23` (IT-Kit Firmen-Gateway): LiteLLM mit festgepinnter Version, Hinweis auf die Vorfälle 2026.

## Offen

- Bedrock-Preise in Frankfurt für Magistral, Ministral, Voxtral.
- Modellliste hinter `api.eu.mistral.ai` (`models.list` mit Schlüssel).
- Codex mit Mistral-Responses und LiteLLM `mistral/` mit EU-Adresse: ungetestet.
- Azure-Preise Data Zone EU, Vertex-Residenzseite nicht gelesen.
