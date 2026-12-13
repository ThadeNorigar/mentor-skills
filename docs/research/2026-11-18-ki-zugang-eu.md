# Recherche: KI-API mit EU-Region und AVV – welcher Anbieter, welcher Weg zum Schlüssel?

Stand 18.11.2026. Ticket `mentor-skills-nm6.10`. Grundlage für den späteren Skill `/ki-zugang`.
Nur Herstellerquellen (Doku, Vertragstexte). **Keine Rechtsberatung.** Gesamt-Confidence 75 %.

## Kurzantwort

| Anbieter | Modelle (Auswahl) | EU-Verarbeitung | AVV | Für wen | Aufwand bis Schlüssel |
|---|---|---|---|---|---|
| Mistral | eigene Mistral-Modelle | EWR als Standard | Teil des Vertrags | auch Einzelperson (Confidence 80 %) | gering |
| IONOS AI Model Hub | Llama 3.3 70B, Mistral Small 24B, Qwen, GPT-OSS 120B | nur Deutschland | Teil des Vertrags | vermutlich Gewerbe (nicht belegt) | mittel |
| STACKIT AI Model Serving | Llama 3.3 70B, GPT-OSS, Qwen, Gemma 4 | Region `eu01` (Deutschland, Confidence 80 %) | entsteht mit Bestellung | **nur Unternehmer (§ 14 BGB)** | mittel |
| AWS Bedrock | Claude (Sonnet, Haiku, Opus), Amazon Nova | EU-Geo-Profil | in Service Terms eingebunden | jeder mit AWS-Konto | hoch |
| Azure AI Foundry | GPT-4.1, GPT-4o, GPT-5, Llama 3.3, Ministral | „Data Zone EU“ | Microsoft-DPA über Product Terms | jeder mit Azure-Abo | hoch |

## Mistral (La Plateforme / Studio)

- **Korrektur 13.12.2026:** Nur `api.eu.mistral.ai` sichert Verarbeitung in der EU zu,
  `api.mistral.ai` nicht; siehe `2026-12-13-mistral-wege.md`.
- **Region:** „By default, your data is hosted in the European Economic Area (EEA).“ Ein US-Endpunkt ist wählbar; manche Funktionen können Daten zeitweise aus der EU bringen, siehe Subprozessorliste ([Hilfe](https://help.mistral.ai/en/articles/347629-where-do-you-store-my-data-or-my-organization-s-data)).
- **AVV:** Die DPA „forms part of and supplements the Agreement“, gilt ab Vertragsbeginn oder ab erster Verarbeitung (§ 11.1). Unterauftragnehmer unter [trust.mistral.ai/subprocessors](https://trust.mistral.ai/subprocessors) ([DPA](https://legal.mistral.ai/terms/data-processing-addendum)).
- **Falle Training:** Laut DPA § 2.3 darf Mistral personenbezogene Daten zum Training nutzen, „unless Customer is or has opted-out of training“. Für Pay-as-you-go heißt es nur, man könne jederzeit widersprechen ([Hilfe](https://help.mistral.ai/en/articles/347617-do-you-use-my-user-data-to-train-your-artificial-intelligence-models)). Ob Training standardmäßig an ist: unklar, Confidence 65 %, dass es an ist. **Der Skill muss den Schalter ausschalten lassen.**
- **Abschalten:** Admin-Panel, Menü „Privacy“, Schalter unter „Data usage for improving our services“ aus. API- und Vibe-Schalter sind getrennt ([Hilfe](https://help.mistral.ai/en/articles/455207-can-i-opt-out-of-my-input-or-output-data-being-used-for-training)).
- **Zusatz:** Zero Data Retention gibt es nur mit Pay-as-you-go und nur für zustandslose API-Aufrufe; sie ersetzt den Trainings-Widerspruch nicht ([Doku](https://docs.mistral.ai/admin/monitor-comply/zero-data-retention)). Daumen hoch/runter gibt Eingabe und Ausgabe fürs Training frei (DPA § 2.3).
- **Weg zum Schlüssel:** Konto bei console.mistral.ai, Zahlungsweg (Pay-as-you-go) hinterlegen, Training abschalten, API-Schlüssel erzeugen. Schrittfolge aus eigener Kenntnis, nicht gegen eine Quelle geprüft (Confidence 80 %).

## IONOS AI Model Hub

- **Modelle:** Qwen3.5 9B, Mistral Small 24B, Qwen3.8 27B, Llama 3.3 70B, GPT-OSS 120B, Qwen3.5 397B A17B ([Doku](https://docs.ionos.com/cloud/ai/ai-model-hub/models/large-language-models)). Mehrere ältere Modelle laufen aus ([Doku](https://docs.ionos.com/cloud/ai/ai-model-hub/models)).
- **Region und Daten:** „All inference is performed in … data centers in Germany“. Prompts und Ausgaben werden „never logged“, nicht dauerhaft gespeichert und nicht zum Training genutzt ([Data Handling](https://docs.ionos.com/cloud/ai/ai-model-hub/data-handling)). Die klarste Datenschutzaussage aller fünf Anbieter.
- **AVV:** „Your data processing agreement applies as part of your contract“; elektronische Form genügt Art. 28 Abs. 9 DSGVO, keine Unterschrift nötig. Für IONOS Cloud GmbH heißt das Dokument „Datenschutzpaket“ (ebd.).
- **Abrechnung:** pro Million Eingabe- und Ausgabe-Token ([FAQ](https://docs.ionos.com/cloud/ai/ai-model-hub/faq)).
- **Weg zum Schlüssel:** IONOS-Public-Cloud-Vertrag, Benutzer, Authentifizierungs-Token im Token Manager; API ist OpenAI-kompatibel ([How-tos](https://docs.ionos.com/cloud/ai/ai-model-hub/how-tos/), [Access Management](https://docs.ionos.com/cloud/ai/ai-model-hub/how-tos/access-management.md)).
- **Offen:** Ob Verbraucher einen Public-Cloud-Vertrag abschließen dürfen. Nur ein Reseller (NetPlans) beschränkt auf Unternehmer; IONOS' eigene AGB nicht gefunden. Confidence „Gewerbe nötig“: 60 %.

## STACKIT AI Model Serving

- **Modelle (geteilt):** Qwen3-VL 235B, Qwen3.8 27B, Llama 3.3 70B, GPT-OSS 120B und 20B, Gemma 4 31B ([Doku](https://docs.stackit.cloud/products/data-and-ai/ai-model-serving/basics/available-shared-models/)).
- **Region:** Endpunkt `api.openai-compat.model-serving.eu01.onstackit.cloud`. Dass `eu01` Deutschland ist, steht nur in Partner- und Marketingtexten; die AVV-Anlage listet Unterauftragnehmer mit Standort Deutschland. Confidence 80 %.
- **Daten:** „We do not store any customer data from the requests.“ „We do not train any models using your data.“ ([FAQ](https://docs.stackit.cloud/products/data-and-ai/ai-model-serving/faq/)). Kein Datenaustausch zwischen Kunden ([Servicebeschreibung](https://docs.stackit.cloud/products/data-and-ai/ai-model-serving/basics/service-description/)).
- **AVV:** Auftraggeber ist, wer „durch Bestellung von STACKIT Cloud Services einen Hauptvertrag … abschließt“; also automatisch mit der Bestellung ([AVV 2.4.2, 05/2026](https://stackit.com/de/asset/download/34534/file/STACKIT_Auftragsverarbeitungsvertrag.pdf)).
- **Hürde:** Nur für Kunden ab 18, die „Unternehmer im Sinne des § 14 BGB“ sind, Ziffer 1.2 ([Nutzungsbedingungen 1.3.3, gültig ab 11.11.2026](https://stackit.com/de/asset/download/34542/file/Nutzungsbedingungen_STACKIT_Cloud.pdf?inLanguage=ger-DE)). Selbständige zählen dazu, Privatpersonen nicht. Registrierung verlangt laut AGB u. a. die USt-IdNr.; kein Anspruch auf Registrierung.
- **Weg zum Schlüssel:** Kundenkonto im STACKIT-Portal, Projekt, Auth-Token anlegen ([Manage auth tokens](https://docs.stackit.cloud/products/data-and-ai/ai-model-serving/how-tos/manage-auth-tokens/)). OpenAI-kompatibel.

## AWS Bedrock

- **Modelle in der EU:** Claude Sonnet 5.5, Haiku 5.5 und Opus 5/5.5 laufen in EU-Regionen fast nur über das **EU-Geo-Profil** (Cross-Region Inference), kaum direkt in der Region. Amazon Nova Lite/Pro/Micro ebenfalls über EU-Geo ([Regionen](https://docs.aws.amazon.com/bedrock/latest/userguide/models-region-compatibility.html)). Mistral- und Llama-Verfügbarkeit nicht geprüft.
- **Region:** Geo-Profile bleiben „within geographic boundaries (such as US, EU, and APAC)“; **Global-Profile** routen weltweit und sind ca. 10 % billiger ([Cross-Region](https://docs.aws.amazon.com/bedrock/latest/userguide/cross-region-inference.html)). Der Skill muss ein `eu.`-Profil wählen lassen, nie `global.`. Achtung: Die Tabelle nennt auch Zürich und London als Ausgangsregionen; ob die EU-Geo-Ziele nur EU-Staaten sind, nicht geprüft (Confidence 60 %).
- **Daten:** Modellanbieter haben keinen Zugriff auf Prompts und Antworten ([Data protection](https://docs.aws.amazon.com/bedrock/latest/userguide/data-protection.html)).
- **AVV:** „These Service Terms incorporate the AWS Data Processing Addendum“, sobald Kundendaten verarbeitet werden, § 1.14.1 ([Service Terms](https://aws.amazon.com/service-terms/)); die DPA „applies when Customer Data is processed by AWS“, § 1.1 ([DPA-PDF](https://d1.awsstatic.com/legal/aws-gdpr/AWS_GDPR_DPA.pdf)). Kein eigener Schritt nötig.
- **Weg zum Schlüssel:** AWS-Konto, Bedrock-Konsole, Region Frankfurt (`eu-central-1`), „API keys“. Kurzzeit-Schlüssel gelten höchstens 12 Stunden und nur in der Region; Langzeit-Schlüssel legen einen IAM-Benutzer an und sind laut AWS „for exploration only“ ([API keys](https://docs.aws.amazon.com/bedrock/latest/userguide/api-keys.html)). Für eine Führungskraft ohne Technik ist IAM die größte Hürde.

## Azure AI Foundry

- **Region:** Drei Stufen. „Global“ verarbeitet überall; „Data Zone EU“ nur innerhalb der Azure EU Data Boundary, die laut Microsoft auch EFTA-Staaten wie Norwegen und die Schweiz einschließen kann; „Standard“ nur in der gewählten Azure-Geografie ([Deployment types](https://learn.microsoft.com/en-us/azure/ai-foundry/openai/how-to/deployment-types)). Der Skill muss „Data Zone Standard“ oder „Standard“ wählen lassen; Microsoft empfiehlt sonst „Global Standard“.
- **Modelle mit Data Zone:** u. a. GPT-4o, GPT-4o-mini, GPT-4.1 (inkl. mini, nano), o4-mini, GPT-5, Llama 3.3 70B, Qwen3 32B, gpt-oss-20b, Ministral 3B ([Modellliste](https://learn.microsoft.com/en-us/azure/ai-foundry/foundry-models/concepts/models-sold-directly-by-azure)). Neue Modelle kommen zuerst als Global, Data Zone später (ebd., Deployment types). Ob GPT-5.x/6 schon Data Zone EU haben: nicht geprüft.
- **Daten:** Prompts nicht für OpenAI zugänglich, nicht zum Training genutzt. Missbrauchsprüfung speichert Prompts in der Geografie der Ressource; im EWR prüfen Mitarbeiter im EWR ([Data privacy](https://learn.microsoft.com/en-us/azure/ai-foundry/responsible-ai/openai/data-privacy)).
- **AVV:** Die Verarbeitung regelt die [Microsoft Products and Services DPA](https://aka.ms/DPA), gültig mit dem Abo eines Produkts unter den Product Terms ([DPA-Seite](https://www.microsoft.com/licensing/docs/view/Microsoft-Products-and-Services-Data-Protection-Addendum-DPA)).
- **Weg zum Schlüssel:** Azure-Konto mit Abo, Foundry-Ressource in einer EU-Region, Modell mit Typ „Data Zone Standard“ bereitstellen, Schlüssel und Endpunkt aus der Ressource kopieren. Schrittfolge aus eigener Kenntnis (Confidence 85 %).

## Nicht untersucht

Google Vertex AI (EU-Regionen), OVHcloud AI Endpoints, Scaleway Generative APIs, Anthropic- und OpenAI-API direkt. Bei Bedarf eigenes Ticket.

## Empfehlung für `/ki-zugang`

1. **Standardweg Mistral:** schnellster Schlüssel, EU-Firma, EWR-Hosting, AVV ohne eigenen Schritt. Pflichtschritt im Skill: Trainings-Schalter aus.
2. **Datenschutz-Maximum IONOS:** nur Deutschland, keine Logs, kein Training, schriftlich belegt. Für Selbständige und Firmen.
3. **Wer Claude oder GPT braucht:** Bedrock mit `eu.`-Profil oder Azure mit „Data Zone EU“. Beide verlangen Cloud-Konsole und Rechteverwaltung; der Skill sollte hier eher eine Begleitung durch die IT empfehlen.
4. **STACKIT** nur für Unternehmer; inhaltlich gleichwertig zu IONOS.
5. In jedem Weg prüft der Skill zum Schluss: Region EU, AVV vorhanden, Training aus.
