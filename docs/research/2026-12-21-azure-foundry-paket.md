# Recherche: Paket OpenCode + Azure Foundry (Data Zone EU)

Stand 21.12.2026. Ticket `mentor-skills-8jf.5`, Entscheidung ADR 0014. Prüfung der Aussagen aus dem
Ticket an Primärquellen durch einen Hilfsagenten, dazu die eigene Einrichtung vom 13.12.2026
(eine Mistral-Large-4-Bereitstellung in einer Foundry-Ressource in einer EU-Region). Ergänzt
`2026-11-18-ki-zugang-eu.md` (Abschnitt Azure AI Foundry) und `2026-12-13-mistral-wege.md`.
**Keine Rechtsberatung.** Gesamt-Confidence 80 %.

## Befunde

| Aussage | Ergebnis | Quelle | Confidence |
|---|---|---|---|
| Missbrauchsprüfung gilt für alle „models sold by Azure“, auch Nicht-OpenAI-Modelle; gespeichert in der Azure-Geografie der Ressource, geprüft von Mitarbeitenden im EWR („unless documented exceptions apply“) | stimmt | [Data privacy](https://learn.microsoft.com/en-us/azure/ai-foundry/responsible-ai/openai/data-privacy) | 85 % |
| Ändern oder Abschalten der Missbrauchsprüfung nur per Antrag, „only to customers and partners managed by a Microsoft account team or under an eligible program“; für Modelle ab 15.01.2027 gar nicht mehr | stimmt | [Limited access](https://learn.microsoft.com/en-us/azure/ai-foundry/responsible-ai/openai/limited-access) | 90 % |
| Zusatzvereinbarung für Berufsgeheimnisträger (§ 203 StGB) für Azure | **nicht belegt**: frühere Vertragsergänzung zum Microsoft Customer Agreement nur noch bei Dritten zu finden, die Microsoft-PDFs liefern 404, die Privacy and Security Terms nennen § 203 nicht | [Privacy and Security Terms](https://www.microsoft.com/licensing/terms/de-DE/product/PrivacyandSecurityTerms/SS) | 55 % |
| Microsoft Corporation unter dem EU-US Data Privacy Framework zertifiziert | stimmt (auch DPF-Liste vom 13.12.2026, `2026-12-13-mail-skillset-firma.md`) | [Privacy statement](https://www.microsoft.com/en-us/privacy/privacystatement) | 85 % |
| Microsoft empfiehlt „Global Standard“, der Bereitstellungsdialog wählt ihn vor | stimmt: „For most workloads, start with Global Standard.“ | [Deployment types](https://learn.microsoft.com/en-us/azure/ai-foundry/foundry-models/concepts/deployment-types) | 80 % |
| „Data Zone Standard“ EU verarbeitet nur in EU-Staaten | teilweise: Datenschutzseite „any other European Union Member Nation“, Seite zu den Typen „can include … EFTA … such as Norway and Switzerland“ | wie oben | 80 % |
| OpenAI-kompatible Adresse `https://<ressource>.services.ai.azure.com/openai/v1` (auch `.openai.azure.com/openai/v1`), auch für Nicht-OpenAI-Modelle | stimmt; in der eigenen Einrichtung musste der Pfad `/openai/v1` dabei stehen, nur der Host führte auf einen falschen Pfad | [API lifecycle](https://learn.microsoft.com/en-us/azure/ai-foundry/openai/api-version-lifecycle) | 95 % |
| Auftragsverarbeitung über die Microsoft Products and Services DPA, gültig mit dem Abo | stimmt | [DPA](https://www.microsoft.com/licensing/docs/view/Microsoft-Products-and-Services-Data-Protection-Addendum-DPA), `2026-11-18-ki-zugang-eu.md` | 85 % |
| Kein Training auf Prompts und Antworten, nicht für Modellhersteller zugänglich | stimmt | [Data privacy](https://learn.microsoft.com/en-us/azure/ai-foundry/responsible-ai/openai/data-privacy), `2026-11-18-ki-zugang-eu.md`, `2026-12-13-mistral-wege.md` | 85 % |
| Bereitstellungstyp „Standard“ verarbeitet nur in der gewählten Azure-Geografie | stimmt | [Deployment types](https://learn.microsoft.com/en-us/azure/ai-foundry/openai/how-to/deployment-types), `2026-11-18-ki-zugang-eu.md` | 80 % |
| Azure-Budgets warnen, sie stoppen keine Kosten; ein Schlüssel hat kein eigenes Limit | aus eigener Kenntnis, nicht an einer Quelle geprüft | – | 75 % |
| Partnermodelle, die der Hersteller selbst verkauft (etwa Claude in Foundry), sind nicht „sold by Azure“ | stimmt sinngemäß: „A 'model sold by Azure' … includes Azure OpenAI models“, Partnermodelle laufen unter den Bedingungen ihres Herstellers | [Data privacy](https://learn.microsoft.com/en-us/azure/ai-foundry/responsible-ai/openai/data-privacy) | 70 % |
| Mistral Large 4 „sold by Azure“, Data Zone Standard EU | stimmt (eigene Einrichtung: Typ „Data Zone Standard (EUR)“, Lebenszyklus Preview) | `2026-12-13-mistral-wege.md` | 85 % |

## Folgen für mentor-skills

- `plans.md`: Paket „OpenCode + Azure Foundry (Data Zone EU)“, nur über die Firmen-KI.
- Region im Paket: „EU“, mit dem Hinweis, dass EFTA-Staaten dazugehören können.
- § 203 StGB: nicht als „verfügbar“ zusagen, sondern auf die Pflicht zur Verpflichtung des
  Dienstleisters verweisen und die Firma bei Microsoft nachfragen lassen.
- Unabhängigkeit niedrig: Microsoft ist ein US-Unternehmen (CLOUD Act), auch im EU-Rechenzentrum.

## Offen

- Preise Data Zone EU für Mistral Large 4 (nicht gelesen).
- Ob die Vertragsergänzung zu § 203 StGB heute für Azure gilt: beim Microsoft-Vertrieb klären.
