# Recherche: Souveränes Paket aus Agent und Modell ohne US-Unternehmen

Stand 19.11.2026. Ticket `mentor-skills-nm6.23`, Grundlage für ADR 0010. Baut auf
`2026-11-18-ki-zugang-eu.md` (`docs/research/2026-11-18-ki-zugang-eu.md`), `2026-11-19-dsgvo-pakete.md`
(`docs/research/2026-11-19-dsgvo-pakete.md`), `2026-11-19-desktop-oberflaechen.md` (`docs/research/2026-11-19-desktop-oberflaechen.md`),
`2026-11-19-deutsche-abo-plattformen.md` (`docs/research/2026-11-19-deutsche-abo-plattformen.md`) und
`2026-11-19-kosten-pakete.md` (`docs/research/2026-11-19-kosten-pakete.md`) auf. Was dort belegt ist, steht hier nur
als Verweis. Alle neuen Quellen am 19.11.2026 abgerufen; Quellcode am selben Tag aus den Repos
gelesen (Hauptzweig, bei OpenCode Release v1.19.6). **Keine Rechtsberatung.** Gesamt-Confidence 65 %.

## Kurzantwort

- **Empfehlung: Goose Desktop mit Scaleway Generative APIs** (Modell Qwen3.5-397B, Alternative
  Mistral Medium 3.5). Es ist das einzige gefundene Paket, bei dem **kein Inhalt** des Gesprächs
  ein US-Unternehmen berührt, das auch **Privatpersonen** buchen dürfen und das sich ohne
  Konfigurationsdatei einrichten lässt. Confidence 60 %.
- **Mistral ist weniger souverän, als es aussieht.** Firma in Paris, aber 19 von 26
  Unterauftragnehmern haben eine US-Mutter, darunter **Microsoft, Google und CoreWeave als
  Rechenzentren** für API und Vibe, Stripe für die Zahlung, Cloudflare vor allem. Der EU-Endpunkt
  `api.eu.mistral.ai` garantiert den **Ort** (EU und EFTA), nicht den **Betreiber**.
- **Wer souverän sein will, nimmt Mistral-Modelle bei Scaleway statt bei Mistral.** Scaleway
  betreibt in Paris mit einem EU-Rechenzentrumsbetreiber und schreibt ausdrücklich, nicht dem
  CLOUD Act zu unterliegen.
- **Kein Agent ist frei von US-Bezug.** Goose (US-Stiftung), OpenCode und OpenWork (US-Firmen),
  Cherry Studio und vermutlich AionUi (China). Entscheidend ist darum, ob **Daten** zum Hersteller
  fließen. Bei Goose: Telemetrie nur nach Zustimmung, kein Konto. Der US-Bezug bleibt
  Lieferkette (Download über GitHub, Weiterentwicklung), kein Datenweg.
- **Größter Preis: Qualität.** Bei empathischer Gesprächsführung liegen Mistral-Modelle in der
  einzigen gefundenen Rangliste (EQ-Bench) im Schlussfeld, Qwen3.5-397B im Mittelfeld, Claude
  und GPT vorn. Ob das Paket fürs Coaching reicht: **Praxistest nötig**, nicht belegt.
- **Frage 2 der Einstiegsberatung** fragt künftig nach dem Betreiber, nicht nach dem Ort
  (Vorschlag am Ende).

## Prüfmaßstab

Ein Baustein ist umso unabhängiger, je weniger dieser Punkte ein US-Unternehmen trifft (ADR 0010):

| Kürzel | Punkt | Warum |
|---|---|---|
| Si | Sitz und Eigentümer | Wer Weisungen nach US-Recht befolgen muss |
| RZ | Rechenzentrum und dessen Betreiber | CLOUD Act greift beim Betreiber, nicht beim Ort |
| UA | Unterauftragnehmer mit US-Mutter im Datenweg | dito |
| Te | Telemetrie, Fehlerberichte | Metadaten fließen ab, oft an PostHog US oder Sentry US |
| An | Anmeldung | Konto beim Hersteller, Login über Google, Apple, Microsoft, GitHub |
| Ab | Abrechnung | Stripe und PayPal sind US-Firmen; sehen Zahlungs-, nicht Gesprächsdaten |

Dazu die DSGVO-Mindestpunkte aus `docs/research/2026-11-19-dsgvo-pakete.md`: EU-Region, AVV, Training aus. Und die
Fähigkeiten S (Skills), A (Ablage im lokalen Ordner), P (Skripte), M (lokaler MCP),
K (ohne Kommandozeile bedienbar).

**Abstufung im Datenweg:** Inhalte (Prompts, Antworten, Dateien) wiegen schwerer als
Metadaten (Telemetrie, IP), diese schwerer als Zahlungsdaten, diese schwerer als reine
Lieferkette (Download, Quellcode-Herkunft). Diese Gewichtung ist eine eigene Festlegung.

## Bewertung: Modell-Anbieter

Legende: **frei** = kein US-Unternehmen belegt, **US** = US-Unternehmen belegt, **?** = offen.

| Anbieter | Si | RZ (Betreiber) | UA im Inhalts-Datenweg | An | Ab | DSGVO (Region, AVV, Training) | Privatperson? | Mistral-Modelle | Confidence |
|---|---|---|---|---|---|---|---|---|---|
| **Scaleway** Generative APIs | frei: Paris, Iliad-Gruppe (Vorwissen, 75 %) [SC1] | frei: Paris, Betreiber OPCORE (EU) [SC2] | frei: keiner gelistet [SC2] | eigenes Konto (Google-/GitHub-freier Weg vermutet, 80 %) | ? Kreditkarte (Abwickler nicht gelistet); SEPA nach Identitätsprüfung [SC4] | Paris, kein Speichern außer bei Fehler/Missbrauch bis 2 Wochen, kein Training; „not subject to extraterritorial laws such as the American Cloud Act“ [SC1] | **ja**, Kontotyp „Personal project“ | Medium 3.5, Small 3.2 [SC3] | 80 % |
| **OVHcloud** AI Endpoints | frei: Roubaix, Familie Klaba 79 %, KKR/TowerBrook je ca. 2 % [OV3] | frei: eigene RZ in der EU [OV1] | frei: nur Konzern, für einzelne Modelle Shadow (FR) [OV1][OV2] | eigenes Konto (80 %) | Karte, SEPA, wahlweise PayPal (US) [OV4] | EU, nichts gespeichert, kein Training, AVV in den Bedingungen [OV1] | **ja** | nur Small 3.2 [OV5] | 80 % |
| **IONOS** AI Model Hub | frei: Montabaur, United Internet | frei: DE | frei laut Doku (aus `ki-zugang-eu`) | Vertrag | Rechnung | sehr gut (aus `ki-zugang-eu`) | **nein**: „ausschließlich an Gewerbetreibende“ [IO1] | Small 24B | 85 % |
| **STACKIT** | frei: Neckarsulm, Schwarz Gruppe | frei: DE | ? Liste nicht gelesen | Vertrag | Rechnung | sehr gut (aus `ki-zugang-eu`) | **nein**, nur § 14 BGB | keins [ST1] | 75 % |
| **Mistral** API (`api.eu.mistral.ai`) | frei: Paris [MI1]; Investoren u. a. a16z, General Catalyst, Lightspeed, NVIDIA, BlackRock-Fonds, Salesforce Ventures (US, Minderheit) [MI2][MI3] | **US**: Microsoft (Schweden, Norwegen), Google (NL, BE), CoreWeave (EWR) neben eigenem Mistral Compute (FR) [MI4] | **US**: s. RZ; dazu Cloudflare (weltweit), Kong, Sentry, CrowdStrike, Wiz [MI4] | eigenes Konto; Apple/Google/Microsoft-Login wählbar, nicht nötig [MI6] | **US**: Stripe [MI4] | EU/EFTA-Ort garantiert, 10 % Aufpreis; Konto- und Abrechnungsdaten ausgenommen; Agents, Batch, Files nicht regional [MI5]; Training-Schalter nötig (aus `ki-zugang-eu`) | ja | alle | 90 % |
| Telekom LLM Hub | frei: Bonn | frei für offene Modelle (DE); GPT/Claude/Gemini auf Azure/GCP | ? | Vertrag | Rechnung | ? | faktisch nein: 1.000 € Mindestumsatz [TK1] | Small 4 | 65 % |
| Aleph Alpha | Heidelberg, Übernahme durch Cohere (Kanada) unterschrieben, Freigabe offen [AA1] | – | – | – | – | – | nein, kein Selbstbedienungszugang (65 %) | – | 65 % |
| *Vergleich: AWS Bedrock `eu.`* | **US** | **US** (Frankfurt u. a.) | **US** | AWS-Konto | **US** | gut (aus `dsgvo-pakete`) | ja | – | 90 % |

**Wer betreibt Mistrals Rechenzentren?** Die Unterauftragnehmerliste [MI4] nennt für „Cloud
Infrastructure“ Microsoft (Schweden, Norwegen), Google (Niederlande, Belgien; USA nur für den
US-Endpunkt) und als „Inference Provider“ CoreWeave (EWR), dazu „Mistral Compute, France“.
Welcher Anteil der Anfragen wo läuft, sagt Mistral nicht. Der EU-Endpunkt wählt nur „Multiple data
centers in EU and EFTA countries“ [MI5], also nicht den Betreiber. Das eigene Rechenzentrum in
Bruyères-le-Châtel (Essonne) ist nur durch Sekundärquellen belegt (Betreiber Eclairion, 44 MW;
frenchweb.fr, euronews.com, 30.03.2026). Confidence 85 %, dass ein Teil der EU-Inferenz bei
US-Betreibern läuft.

**Mistral-Funktionen, die Daten in die USA bringen** (aus der Liste abgeleitet, 85 %):
Websuche (Brave), Bilderzeugung (Black Forest Labs), Telefonnummer-Prüfung (Twilio), Zahlung
(Stripe), Code Interpreter über E2B (Foundrylabs Inc., US-Firma, Standort FR/BE/NL) [MI4].

## Bewertung: Agenten

| Agent | Si | Te (Standard) | An | EU-Endpunkt in der Oberfläche | S A P M K | Confidence |
|---|---|---|---|---|---|---|
| **Goose** Desktop | **US**: Agentic AI Foundation in der Linux Foundation, vorher Block Inc. [G1] | **aus**: PostHog US nur nach ausdrücklicher Zustimmung („Returns true only if the user has explicitly opted in“, `crates/goose/src/posthog.rs`); zusätzlich `GOOSE_TELEMETRY_OFF=1` | kein Konto | **ja**: Scaleway, OVHcloud, Mistral fest im Katalog; Formular „OpenAI Compatible“ für eigene Adresse [G2] | ja ja ja ja mittel (Oberfläche entwicklernah, aus `desktop-oberflaechen`) | 85 % |
| **OpenCode** Desktop (Beta) | **US**: Anomaly Innovations, Inc., San Francisco [OC1] | keine Produkt-Telemetrie gefunden (75 %); beim Start Modellkatalog von `models.opencode.ai`, dessen Server-Code IP, Land und Pfad an PostHog US meldet (`sst/models.dev`, `packages/function/src/worker.ts`; Zuordnung 65 %), abschaltbar mit `OPENCODE_DISABLE_MODELS_FETCH`; Update-Prüfung an | kein Konto | ja in v1.19.6 (Dialog „Custom provider“ mit baseURL); Scaleway, OVHcloud, STACKIT, Mistral im Katalog, IONOS nicht [OC2] | ja ja ja ja mittel; Hauptzweig wird gerade zu v2 umgebaut | 75 % |
| **Mistral Vibe CLI** | frei: Mistral, Paris; Apache-2.0, nimmt keine Pull-Requests an | **an**: Ereignisse an `api.mistral.ai`, Fehler an Sentry; `enable_telemetry = false` und `enable_update_checks = false` stellen jeden Kontakt ab [VB1] | kein Konto nötig, API-Schlüssel reicht [VB2] | `api_base` in `config.toml`; regionale Hosts senden laut Code keine Telemetrie [VB3] | ja ja ja ja **nein** (Kommandozeile) | 85 % |
| **Mistral Vibe Desktop** (Work) | frei: Mistral; nicht quelloffen | ? nicht dokumentiert | Mistral-Konto nötig | **keine Regionswahl gefunden** | S nur im Web-Editor, A unklar (lokale Ordner nur als Kontext), P nur Cloud-Sandbox (E2B, US-Firma), M nur entfernte HTTPS-Server durch Admin, K ja [VB4][VB5][VB6] | 80 % |
| **OpenWork** | **US**: Different AI, Inc., San Francisco [OW1] | **an**: PostHog US, Schalter unter Einstellungen; Sentry nur nach Cloud-Anmeldung; Datenschutzerklärung widerspricht dem Code [OW2] | kein Konto | **nein**: eigene Adresse nur per `opencode.jsonc` [OW3] | ja ja ja ja gut | 85 % |
| **Cherry Studio** | China: CherryHQ, Lizenzgeber Shanghai Qianhui Technology (75 %) | **an** (Haken vorgesetzt): PostHog US, Sentry US; Vorfall April 2026: Daten trotz Schalter gesendet (Issue #14387) | kein Konto | ja (API-Host-Feld); Mistral im Katalog | ja ja ja ja gut | 80 % |
| **AionUi** | ? iOfficeAI, Sitz nicht angegeben, vermutlich China (40 %) | **an, kein Schalter gefunden**: Sentry mit Geräte-Kennung, tägliches Hochladen der Logs | kein Konto | ja („Custom“ mit base url) | ja ja ja ja gut | 70 % |

Updates und Downloads laufen bei Goose, OpenWork und AionUi über GitHub Releases (Microsoft),
bei OpenCode über opencode.ai, bei Cherry Studio über einen eigenen Server. Das ist Lieferkette,
kein Datenweg.

## Rangfolge aller Pakete nach Unabhängigkeit

Sortiert nach US-Berührung im Datenweg (Inhalte vor Metadaten vor Zahlung), dann nach Bedienbarkeit.

| Rang | Paket | US im Inhalt | US in Metadaten | US in Zahlung | K | Privatperson | Kommentar |
|---|---|---|---|---|---|---|---|
| **1** | **Goose Desktop + Scaleway** (Qwen3.5-397B oder Mistral Medium 3.5) | nein | nein (Telemetrie aus) | ? (Kartenabwickler offen) | mittel | ja | **Empfehlung.** Ohne Datei einrichtbar |
| 2 | OpenCode Desktop + Scaleway | nein | Katalogabruf, Update-Prüfung (abschaltbar nur per Umgebungsvariable) | ? | mittel | ja | Beta, v2-Umbau läuft |
| 3 | Goose oder OpenCode + OVHcloud (Qwen3.5-397B) | nein | wie oben | nein bei SEPA | mittel | ja | Kein Mistral Medium; keine CLOUD-Act-Aussage gefunden |
| 4 | Goose/OpenCode + IONOS oder STACKIT | nein | wie oben | nein | mittel | **nein** | Beste Datenschutzaussage, nur für Selbständige und Firmen |
| 5 | Mistral Vibe CLI + `api.eu.mistral.ai` | **ja** (Microsoft, Google, CoreWeave möglich) | nein bei Telemetrie aus | ja (Stripe) | **nein** | ja | Für technisch Versierte; ganzer Weg bei einem EU-Hersteller |
| 6 | Goose/OpenCode + Mistral-API EU | ja (wie 5) | wie 1/2 | ja | mittel | ja | Bequem, aber Betreiber wie 5 |
| 7 | OpenWork + Scaleway oder Mistral | nein bzw. ja | ja (PostHog US, an) | ? / ja | gut | ja | Eigene Adresse nur per Datei |
| 8 | Mistral Vibe Team Desktop (Paket 3) | ja (wie 5, dazu E2B, Brave) | ? | ja | gut | ja | Einfachster EU-Weg; lokaler MCP fehlt; Training-Schalter |
| 9 | Langdock / meinGPT (leichter Modus) | ja (Azure bzw. OpenAI/Anthropic/Google) | ? | ? | gut | nein | aus `deutsche-abo-plattformen` |
| 10 | Cherry Studio + Scaleway | nein | ja (an, Vorfall) | ? | gut | ja | Telemetrie-Vorgeschichte |
| 11 | AionUi + beliebig | nein bis ja | ja (kein Schalter) | – | gut | ja | Log-Upload ohne Abschaltung |
| 12 | Claude Desktop + Bedrock `eu.` (Paket 1) | ja (AWS, Anthropic-App) | abschaltbar | ja | gut | ja | DSGVO-tauglich, nicht unabhängig |
| 13 | Claude Team (Paket 2) | ja, Speicherung USA | ja | ja | gut | ja | |

Confidence der Rangfolge: 65 % für die Plätze 1 bis 6, 75 % für die übrigen.

## Empfehlungspaket im Detail

**Goose Desktop + Scaleway Generative APIs**

- **Modell:** Qwen3.5-397B (bester belegter Kompromiss aus Empathie-Rangliste und Werkzeugaufrufen,
  Confidence 65 %); Alternative Mistral Medium 3.5, wenn ein europäisches Modell gewünscht ist.
  Hinweis: Qwen stammt von Alibaba (China). Die Gewichte laufen bei Scaleway, es fließen keine
  Daten zum Modellhersteller; die Herkunft ist Lieferkette.
- **Kosten:** Qwen3.5-397B 0,60 € / 3,60 € je Mio. Token, Mistral Medium 3.5 1,50 € / 7,50 €;
  1 Mio. Token gratis [SC3, Web-Archiv-Kopie, 75 %]. Größenordnung wie IONOS Qwen3.5-397B in
  `docs/research/2026-11-19-kosten-pakete.md`: rund 1 € leicht, 5 € mittel, 37 € intensiv (übertragen, nicht neu
  gerechnet; Scaleway hat keinen belegten Prompt-Cache).
- **DSGVO:** Region Paris, kein Speichern, kein Training [SC1]. **AVV-Abschluss bei Scaleway nicht
  geprüft** (Lücke).
- **Einrichtung (mittel):** Scaleway-Konto als „Personal project“, Zahlungsmittel, API-Schlüssel;
  Goose installieren, Anbieter „Scaleway“ wählen, Schlüssel einfügen, Telemetrie-Frage verneinen.
  Kein JSON, keine Umgebungsvariable. Für eine Führungskraft ohne IT: 30–60 Minuten mit Anleitung
  (eigene Schätzung, 55 %).
- **Fähigkeiten:** Skills aus `~/.agents/skills`, Shell und Dateien über die Developer-Erweiterung,
  MCP als Kern (aus `desktop-oberflaechen`). Ob Qwen bzw. Mistral die Werkzeuge zuverlässig
  bedient, ist Teil des Praxistests.

## Coaching-Tauglichkeit von Mistral- und offenen Modellen

Belegt ist nur eine Benchmark-Familie für Gesprächsführung, bewertet durch andere Modelle:

| Rangliste | Modell | Platz | Quelle |
|---|---|---|---|
| EQ-Bench 4 (33 Modelle, mehrere Runden) | Claude Opus 5 / GPT-5.5 / Qwen3.6-27B / Mistral Medium 3.5 | vorn / vorn / Mittelfeld / **letzter** (Elo 1365 / 1295 / 1015 / 983) | [EQ4] |
| EQ-Bench 3 (83 Modelle) | Qwen3.5-397B / Mistral Small 3.2 / gpt-oss-120b / Mistral Large 2411 | 30 / 60 / 62 / 67 | [EQ3] |

- **Werkzeugaufrufe:** tau²-bench, offizielle Einreichung: Qwen3.5-397B mit Denkmodus 82–98 %
  Erfolg im ersten Versuch, bei viermaliger Wiederholung im Einzelhandel 60 % [TAU]. BFCL (ältere
  Stände): Mistral Medium 2505 37,6 %, bei mehreren Gesprächsrunden rund 10 %; Llama 3.3 70B 31,9 %
  [BFCL]. Zahlen für Mistral Medium 3.5 und gpt-oss-120b nur von Aggregatoren (40 %).
- **Kein Beleg** für: Treue zu langen Skill-Anweisungen, Rollenspiel-Qualität, Coaching im Deutschen,
  Llama 3.3 70B bei Empathie.
- **Einschätzung:** Mistral-Modelle sind für empathische Gesprächsführung schwächer als Claude und
  GPT (Confidence 75 %, eine Benchmark-Familie). Ob Qwen3.5-397B die Coaching-Skills ausreichend
  führt: **Praxistest**, nicht belegt.
- **Praxistest-Vorschlag:** Standortbestimmung und zwei Check-ins mit denselben erfundenen Fällen in
  Goose mit Qwen3.5-397B, Mistral Medium 3.5 und als Maßstab Claude über Bedrock `eu.`; bewerten
  nach Gegenwind (widerspricht es?), Skill-Treue, Ablage geschrieben, deutscher Ton.

## Offene Lücken

- Scaleway: AVV-Abschluss, Zahlungsabwickler für Karten, Anmeldung ohne Google/GitHub (80 %),
  Preise nur aus Web-Archiv-Kopie, Unterauftragnehmerliste von Juli 2025.
- OVHcloud und Telekom: keine eigene Aussage zum CLOUD Act gefunden; beide haben US-Töchter.
- Kein Inferenzdienst mit BSI C5 oder SecNumCloud bestätigt.
- Mistral: Anteil der Inferenz bei Microsoft, Google, CoreWeave gegenüber Mistral Compute;
  Telemetrie der Vibe-Desktop-App; Regionswahl in Desktop/Web; SEPA oder Rechnung; Microsoft-
  Beteiligung von 2024 in keiner Primärquelle gefunden.
- Sentry-Regionen bei OpenWork, AionUi und Vibe CLI (stecken im Build).
- AionUi: Firmensitz.
- OpenCode: ob `models.opencode.ai` vom geprüften models.dev-Server bedient wird (65 %); Stand der
  Oberfläche nach dem v2-Umbau.
- Goose: Bedienbarkeit für Nicht-Entwickler nur eingeschätzt (70 %), nicht getestet.
- Coaching-Qualität offener Modelle: Praxistest.

## Vorschlag: Frage 2 der Einstiegsberatung

Heute: „Daten nur in der EU oder AVV reicht“. Das trennt nach **Ort**. ADR 0010 verlangt eine
Trennung nach **Betreiber**: Ein Rechenzentrum in Frankfurt oder Schweden schützt nicht, wenn
Amazon, Microsoft oder Google es betreiben.

Neuer Wortlaut (Vorschlag):

> **Wer darf Ihre Gespräche technisch verarbeiten?**
>
> - **Nur europäische Firmen, in Europa (Empfehlung).** Kein US-Unternehmen sieht Ihre Inhalte.
>   Dafür: etwas mehr Einrichtung, und das Modell ist im Gespräch weniger feinfühlig als die
>   bekanntesten Modelle.
> - **Rechenzentrum in Europa reicht, auch bei einem US-Betreiber.** Datenschutzvertrag und
>   EU-Standort, aber US-Behörden können Zugriff verlangen (CLOUD Act). Stärkere Modelle.
> - **Ein Datenschutzvertrag reicht, Speicherort egal.** Einfachste Einrichtung, Daten können in
>   den USA liegen.

Zuordnung: Antwort 1 führt zu Rang 1 bis 4 (Rang 4 nur für Selbständige und Firmen), Antwort 2 zu
Paket 1 (Bedrock) oder Mistral Vibe Team, Antwort 3 zu Claude Team. Die Frage „freigegebene
Firmen-KI“ bleibt davor.

## Quellen (abgerufen 19.11.2026)

- [SC1] Scaleway Generative APIs, Datenschutz: https://raw.githubusercontent.com/scaleway/docs-content/main/pages/generative-apis/reference-content/data-privacy.mdx
- [SC2] Scaleway Unterauftragnehmer (Stand Juli 2025, über Web-Archiv-Kopie): https://www.scaleway.com/en/subprocessorlist/
- [SC3] Scaleway Modelle (Stand 14.08.2026): https://raw.githubusercontent.com/scaleway/docs-content/main/pages/generative-apis/reference-content/supported-models.mdx ; Preise (403, Web-Archiv-Kopie): https://www.scaleway.com/en/pricing/model-as-a-service/
- [SC4] Scaleway Zahlungsmittel: https://www.scaleway.com/en/docs/billing/how-to/add-payment-method/
- [OV1] OVHcloud Besondere Bedingungen Public Cloud, Anhang 10 „AI Endpoints“ (18.11.2026): https://contract.eu.ovhapis.com/1.0/pdf/Conditions_particulieres_OVH_Stack-gb.pdf
- [OV2] OVHcloud Unterauftragnehmer (16.10.2025): https://contract.eu.ovhapis.com/1.0/pdf/OVH_Sub_processors-de.pdf
- [OV3] OVHcloud Aktionäre: https://corporate.ovhcloud.com/en/investor-relations/shareholders-and-governance/
- [OV4] OVHcloud Zahlungsmittel: https://docs.ovhcloud.com/de/guides/account-and-service-management/managing-billing-payments-and-services/manage-payment-methods
- [OV5] OVHcloud AI-Endpoints-Katalog: https://www.ovhcloud.com/en/public-cloud/ai-endpoints/catalog/
- [IO1] IONOS Cloud Preisliste (29.10.2026): https://docs.ionos.com/support/general-information/price-list/ionos-cloud-gmbh-de
- [ST1] STACKIT Modelle und Lizenzen (04.11.2026): https://docs.stackit.cloud/stackit/en/models-licenses-319914532.html
- [TK1] T-Systems LLM Hub Tarife (ab 01.08.2026): https://docs.llmhub.t-systems.net/plans
- [AA1] Cohere und Aleph Alpha (Sekundärquelle): https://thelogic.co/news/cohere-aleph-alpha-deal-terms-agreed/
- [MI1] Mistral Datenschutzerklärung (Sitz): https://legal.mistral.ai/terms/privacy-policy
- [MI2] Mistral Series C: https://mistral.ai/news/mistral-ai-raises-1-7-b-to-accelerate-technological-progress-with-ai/
- [MI3] Mistral Series D: https://mistral.ai/news/mistral-makes-sovereign-open-weight-ai-to-frontier/
- [MI4] Mistral Unterauftragnehmer (im Browser ausgelesen, 26 Einträge): https://trust.mistral.ai/subprocessors
- [MI5] Mistral Regional Inference: https://docs.mistral.ai/inference/regional-inference ; Ankündigung: https://mistral.ai/news/regional-inference-open-models-new-compute/
- [MI6] Mistral Anmeldeseite `v2.auth.mistral.ai`; Datenstandort: https://help.mistral.ai/en/articles/347629-where-do-you-store-my-data-or-my-organization-s-data
- [VB1] Vibe CLI ohne Netz: https://docs.mistral.ai/vibe/code/cli/offline-models
- [VB2] Vibe CLI Einrichtung und Schlüssel: https://docs.mistral.ai/vibe/code/cli/install-setup ; https://docs.mistral.ai/vibe/code/cli/api-keys-profiles
- [VB3] Vibe CLI Quellcode: https://github.com/mistralai/mistral-vibe (`vibe/core/config/_defaults.py`, `vibe/core/config/vibe_schema.py`)
- [VB4] Vibe Work Desktop: https://docs.mistral.ai/vibe/work/desktop
- [VB5] Vibe Work Skills: https://docs.mistral.ai/vibe/work/web/skills
- [VB6] Vibe Work MCP-Connectoren: https://docs.mistral.ai/vibe/work/web/connectors/mcp-connectors ; Code-Modus Desktop: https://docs.mistral.ai/vibe/code/desktop/overview
- [G1] Goose README: https://github.com/aaif-goose/goose
- [G2] Goose Quellcode: `crates/goose/src/posthog.rs`, `crates/oi-kit-providers/src/declarative/definitions/scaleway.json`, `CustomProviderForm.tsx`
- [OC1] OpenCode Datenschutzerklärung: https://opencode.ai/legal/privacy-policy
- [OC2] OpenCode Quellcode v1.19.6 (`packages/core/src/models-dev.ts`, `dialog-custom-provider.tsx`, `share/session.ts`): https://github.com/anomalyco/opencode ; Katalog: https://github.com/sst/models.dev (`providers/`, `packages/function/src/worker.ts`)
- [OW1] OpenWork Datenschutzerklärung: https://openworklabs.com/privacy
- [OW2] OpenWork Quellcode: `apps/app/src/app/lib/analytics.ts`, `apps/desktop/electron/sentry.mjs` in https://github.com/different-ai/openwork
- [OW3] OpenWork eigene Modelle: https://openworklabs.com/docs/start-here/connect-your-stack/add-a-custom-llm
- Cherry Studio Quellcode: `src/main/services/AnalyticsService.ts`, `src/main/services/errorReporting/sentry.ts`, Issue #14387 in https://github.com/CherryHQ/cherry-studio
- AionUi Quellcode: `packages/desktop/src/sentry.ts`, `modelPlatforms.ts` in https://github.com/iOfficeAI/AionUi
- [EQ4] EQ-Bench 4 (Stand 24.10.2026): https://eqbench.com/eqbench4/eqbench4_data.js
- [EQ3] EQ-Bench 3: https://eqbench.com/eqbench3.js
- [TAU] tau²-bench, Einreichung Qwen3.5-397B: https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/qwen3.5-397b-a17b-think_sierra_2026-03-02/submission.json
- [BFCL] Berkeley Function Calling Leaderboard (Stand 12.04.2026): https://gorilla.cs.berkeley.edu/data_overall.csv
