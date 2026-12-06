# Recherche: Anonymisierung deutscher Texte – Presidio und Alternativen

Stand 18.11.2026. Ticket `mentor-skills-nm6.9`. Quellen: Repos, Modellkarten, eigener Probelauf.
Gesamt-Confidence 75 %. Lizenzen und Pflegezustand zum Zeitpunkt der Abfrage (GitHub-API, Hugging-Face-API).

## Kurzantwort

- **Presidio taugt für Deutsch, aber nicht ab Werk.** Man muss ein deutsches spaCy-Modell und die
  deutschen Erkenner selbst einschalten. Dann findet es Namen, Firmen, Orte, Mail, Telefon, IBAN und
  deutsche Nummern (Steuer-ID, KVNR u. a.) zuverlässig.
- **Gesundheitsangaben erkennt kein geprüfter Kandidat auf Deutsch.** „Depression“ oder „Burn-out“
  bleiben stehen. Dafür braucht der Skill eine eigene Wortliste oder einen Hinweis an den Nutzer.
- **Empfehlung:** Presidio (MIT) als Kern, gekapselt in einem kleinen CLI-Skript im Skill
  (`uv run`), deutsche Konfiguration fest eingebaut, plus eigene Begriffsliste für Gesundheit.
  MCP-Server nur optional. Confidence 75 %.

## Presidio

**Lizenz und Pflege**

- MIT, aktiv: Release 2.2.366 am 27.10.2026, letzter Push 18.11.2026, rund 11 900 Sterne
  ([Repo](https://github.com/data-privacy-stack/presidio), [Releases](https://github.com/data-privacy-stack/presidio/releases)).
- **Neu 2026: nicht mehr Microsoft.** Das Projekt ist an die Community-Organisation „Data Privacy
  Stack“ übergegangen, weiter MIT, gesteuert von einem Technical Steering Committee; Docker-Images
  jetzt unter `ghcr.io/data-privacy-stack/presidio-*`
  ([project_transition.md](https://github.com/data-privacy-stack/presidio/blob/main/docs/project_transition.md)).
  Alte `microsoft/presidio`-Links leiten um. Folge: Pflege hängt an Freiwilligen. Risiko gering
  bis mittel (Confidence 60 %).
- Läuft vollständig lokal (Python-Pakete, spaCy-Modell); Cloud-Erkenner (Azure) sind optional
  ([third_party-Ordner](https://github.com/data-privacy-stack/presidio/tree/main/presidio-analyzer/presidio_analyzer/predefined_recognizers/third_party)).

**Deutsch**

- Standard ist nur Englisch: „In its default configuration, it contains recognizers and models for
  English.“ ([languages.md](https://github.com/data-privacy-stack/presidio/blob/main/docs/analyzer/languages.md)).
  Auch `default_recognizers.yaml` nennt nur `en`
  ([Datei](https://github.com/data-privacy-stack/presidio/blob/main/presidio-analyzer/presidio_analyzer/conf/default_recognizers.yaml)).
- Kontextwörter (z. B. „iban“, „bank“) sind sprachabhängig und müssen für Deutsch neu gesetzt
  werden ([languages.md](https://github.com/data-privacy-stack/presidio/blob/main/docs/analyzer/languages.md)).
- Fertige Mehrsprachen-Konfiguration mit `de_core_news_md`
  ([spacy_multilingual.yaml](https://github.com/data-privacy-stack/presidio/blob/main/presidio-analyzer/presidio_analyzer/conf/spacy_multilingual.yaml)).
- **Seit März 2026 deutsche Erkenner** (PR #1909, Prüfziffern nachgezogen in #1990), im Standard
  **abgeschaltet**: Steuer-ID, Steuernummer, Reisepass, Personalausweis, Sozialversicherung,
  Krankenversichertennummer, Kfz-Kennzeichen, Handelsregister, PLZ, LANR, BSNR, USt-ID,
  Führerschein ([Ordner germany](https://github.com/data-privacy-stack/presidio/tree/main/presidio-analyzer/presidio_analyzer/predefined_recognizers/country_specific/germany)).
- IBAN: sprachunabhängig per Regex plus Prüfsumme, Standardsprache aber `en`
  ([iban_recognizer.py](https://github.com/data-privacy-stack/presidio/blob/main/presidio-analyzer/presidio_analyzer/predefined_recognizers/generic/iban_recognizer.py)).
- Namen, Orte, Firmen kommen aus dem spaCy-NER. `de_core_news_lg`: F 0,849 (P 0,853, R 0,844),
  Labels PER/LOC/ORG/MISC, MIT ([Modellkarte](https://huggingface.co/spacy/de_core_news_lg)).
  Ein DATE-Label hat das deutsche Modell nicht.
- Gesundheit: Der `MedicalNERRecognizer` nutzt `blaze999/Medical-NER`, Sprache `en`
  ([Quelltext](https://github.com/data-privacy-stack/presidio/blob/main/presidio-analyzer/presidio_analyzer/predefined_recognizers/ner/medical_ner_recognizer.py)).
  Für Deutsch nicht belegt.
- Ersetzen: replace, redact, mask, hash, encrypt; `encrypt` ist mit `DeanonymizeEngine` umkehrbar
  ([anonymizer/index.md](https://github.com/data-privacy-stack/presidio/blob/main/docs/anonymizer/index.md)).
  Wichtig für den Assistenten: Antwort der KI später zurückübersetzen.
- Presidio selbst warnt: „no guarantee that Presidio will find all sensitive information“
  ([README](https://github.com/data-privacy-stack/presidio)).

**Probelauf** (18.11.2026, Presidio 2.2.366, `de_core_news_md`, erfundener Text, n = 1;
Skript im Anhang)

| Angabe | Ergebnis |
|---|---|
| Namen (Henrike Wellendorf, Bernd Fallersleben, Dr. Osterkamp) | erkannt, PERSON 0,85 |
| Firmen (Kranich Logistik GmbH, Lambda Bau AG) | erkannt, ORGANIZATION 0,85 |
| Adresse (Lindenallee 14, 90402 Nürnberg) | erkannt als LOCATION |
| Mail, Telefon, IBAN | erkannt (1,00 / 0,75 / 1,00) |
| Krankenversichertennummer | erkannt, im Ergebnis aber als `<PERSON>` ersetzt (Überlappung) |
| Datum („3. März“) | nicht erkannt (kein Datums-Erkenner zugeschaltet) |
| **Gesundheit („Depression“, „Burn-out-Diagnose“)** | **nicht erkannt** |

Ein Text ist keine Messung. Er zeigt nur: Mit Konfiguration geht es, Gesundheit fehlt.
Confidence für „Namen/Firmen meist erkannt“ in Gesprächsnotizen: 70 %.

## Alternativen (lokal, ohne Cloud)

| Kandidat | Lizenz | Pflege | Deutsch | Bewertung |
|---|---|---|---|---|
| [GLiNER](https://github.com/urchade/GLiNER) + [gliner_multi_pii-v1](https://huggingface.co/urchade/gliner_multi_pii-v1) | Apache 2.0 | Repo aktiv (11/2026), Modell von 04/2024 | ja (6 Sprachen laut Tags) | Freie Labels, u. a. `iban`, `address`, `organization`, `medical condition`. Trainiert auf synthetischen Daten, keine Zahlen. Presidio hat dafür schon einen `GLiNERRecognizer` ([Quelltext](https://github.com/data-privacy-stack/presidio/blob/main/presidio-analyzer/presidio_analyzer/predefined_recognizers/ner/gliner_recognizer.py)). Stärkster Kandidat für Gesundheit, ungeprüft (Confidence 50 %). |
| [GLiNER2-Guardrails-PII-Multi](https://huggingface.co/fastino/GLiNER2-Guardrails-PII-Multi) ([Repo](https://github.com/fastino-ai/GLiNER2)) | Apache 2.0 | aktiv (09/2026) | ja | 42 Typen inkl. IBAN, Adresse; **keine** Organisation, **keine** Gesundheit. 0,3 B, CPU. Keine deutschen Zahlen. |
| [nobody](https://github.com/naeyn/nobody) + [nobody-pii-de](https://huggingface.co/naeyn/nobody-pii-de) | Apache 2.0 | Einzelperson, 2 Sterne, 07/2026 | „German-first“ | Prüfziffer-Regeln (IBAN, Steuer-ID) plus GLiNER; CLI. Eigene Zahlen: F1 0,795 auf deutschem Benchmark, Adressen schwach (F1 0,565). Kein Gesundheitstyp. Bus-Faktor 1. |
| [OpenAI Privacy Filter](https://huggingface.co/openai/privacy-filter) | Apache 2.0 | 04/2026, seither still | „Primarily English“ | 8 feste Typen, keine Organisation, keine Gesundheit; Leistung auf Nicht-Englisch kann fallen. |
| [Piiranha](https://huggingface.co/iiiorg/piiranha-v1-detect-personal-information) | **CC BY-NC-ND 4.0** | 11/2025 | ja | Nicht kommerziell, keine Bearbeitung: für ein Open-Source-Skillset ungeeignet. |
| [Flair ner-german-large](https://huggingface.co/flair/ner-german-large) | Code MIT, Modell unklar | Modell 2022 | ja, F1 92,31 (CoNLL-03) | Besser als spaCy bei Namen, aber Sammlung als „Noncommercial use only“ markiert, CoNLL-03-Daten lizenzbeschränkt. Nicht empfehlen (Confidence 70 %). |
| [KatherLab/deidentifier](https://github.com/KatherLab/deidentifier) | **AGPL-3.0** | aktiv (11/2026), 6 Sterne | ja, klinisch | Web-App, Regeln plus lokales LLM (Ollama). „internal evaluation tool“. Zu schwer und AGPL. |
| [GERNERMED](https://github.com/frankkramer-lab/GERNERMED) | MIT | ruht seit 10/2023 | ja, Medizin | Erkennt Medikamente, Dosis u. ä., keine Diagnosen im Alltagstext. Ungepflegt. |
| [LLM Guard](https://github.com/protectai/llm-guard) | MIT | **archiviert** | über Presidio | Ausgeschieden. |
| [nerwhal / OpenRedact](https://github.com/openredact/nerwhal) | MIT | **archiviert** | ja | Ausgeschieden. |

Recherche nach weiteren deutschen Werkzeugen ergab nur Forschungsprototypen. Confidence „nichts
Wesentliches übersehen“: 70 %.

## Einbindung in einen agentenunabhängigen Skill

- **MCP-Server gibt es nur von Einzelpersonen**, kein offizieller:
  [cmalpass/mcp-presidio](https://github.com/cmalpass/mcp-presidio) (MIT, 0 Sterne, letzter Push
  12/2025, stdio, 10 Werkzeuge; Deutsch nur nach Nachinstallation von `de_core_news_lg`),
  [apasupul/mcp_presidio_server](https://github.com/apasupul/mcp_presidio_server) (keine Lizenz,
  09/2025). Nicht als Abhängigkeit geeignet.
- **CLI**: [insightsengineering/presidio-cli](https://github.com/insightsengineering/presidio-cli)
  (Lizenz NOASSERTION, 6 Sterne): „CLI tool that analyzes text for PII Entities“, gibt nur
  Fundstellen als JSON aus, ersetzt nichts (README).
- **Vorschlag: eigenes kleines Skript im Skill**, `scripts/anonymisieren.py`, mit PEP-723-Kopf, aufgerufen per
  `uv run`. Jeder Agent mit Shell kann es ausführen; kein Server, kein MCP-Setup. Der Probelauf
  im Anhang ist genau so gebaut und lief ohne Installation außer `uv`.
  - Eingabe Text oder Datei, Ausgabe pseudonymisierter Text plus lokale Zuordnungstabelle
    (Platzhalter ↔ Original), damit die KI-Antwort zurückübersetzt werden kann.
  - Deutsche Erkenner, deutsche Kontextwörter, IBAN/Mail/Telefon auf `de`.
  - Eigene Begriffsliste Gesundheit (Presidio `PatternRecognizer` mit `deny_list`) als Lücke-Füller.
  - Optional später: GLiNER-Erkenner zuschalten, wenn Messung zeigt, dass er Gesundheit trifft.
- Kosten: erster Lauf lädt Presidio und das spaCy-Modell (md rund 40 MB, lg größer); danach offline.
- MCP später als dünne Hülle um dasselbe Skript, falls ein Agent ohne Shell bedient werden soll.

## Offene Punkte

- Messung mit 20 bis 30 erfundenen Coaching-Notizen: Trefferquote Namen, Firmen, Gesundheit; md
  gegen lg; GLiNER zugeschaltet.
- Was „anonymisiert“ rechtlich heißt: Ersetzen ist Pseudonymisierung, keine Anonymisierung
  (so auch [nobody](https://github.com/naeyn/nobody)). Das gehört in den Datenschutz-Baustein
  (`mentor-skills-nm6.8`).

## Anhang: Probelauf-Skript

```python
# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = [
#   "presidio-analyzer==2.2.366",
#   "presidio-anonymizer==2.2.366",
#   "de_core_news_md @ https://github.com/explosion/spacy-models/releases/download/de_core_news_md-3.8.0/de_core_news_md-3.8.0-py3-none-any.whl",
# ]
# ///
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_analyzer.predefined_recognizers import (
    IbanRecognizer, EmailRecognizer, PhoneRecognizer, SpacyRecognizer,
    DePlzRecognizer, DeHealthInsuranceRecognizer, DeTaxIdRecognizer,
)
from presidio_anonymizer import AnonymizerEngine

TEXT = "..."  # erfundener Text, siehe Tabelle oben

provider = NlpEngineProvider(nlp_configuration={
    "nlp_engine_name": "spacy",
    "models": [{"lang_code": "de", "model_name": "de_core_news_md"}],
})
registry = RecognizerRegistry(supported_languages=["de"])
for r in (
    IbanRecognizer(supported_language="de", context=["iban", "konto", "bank"]),
    EmailRecognizer(supported_language="de"),
    PhoneRecognizer(supported_language="de", supported_regions=("DE",), context=["telefon", "tel", "erreichbar"]),
    SpacyRecognizer(supported_language="de"),
    DePlzRecognizer(), DeHealthInsuranceRecognizer(), DeTaxIdRecognizer(),
):
    registry.add_recognizer(r)
analyzer = AnalyzerEngine(nlp_engine=provider.create_engine(), registry=registry, supported_languages=["de"])
res = analyzer.analyze(text=TEXT, language="de")
print(AnonymizerEngine().anonymize(text=TEXT, analyzer_results=res).text)
```
