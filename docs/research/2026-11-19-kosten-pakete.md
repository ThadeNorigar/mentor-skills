# Recherche: Was kosten die vier Pakete im Monat, je nach Nutzung?

Stand 19.11.2026. Ticket `mentor-skills-nm6.17`. Baut auf `docs/research/2026-11-19-dsgvo-pakete.md`
(`docs/research/2026-11-19-dsgvo-pakete.md`) und `docs/research/2026-11-18-ki-zugang-eu.md` (Branch
`docs/research/2026-11-18-ki-zugang-eu.md`) auf. Preise von den Preisseiten der Anbieter, abgerufen am 19.11.2026.
**Alle Token-Mengen sind eigene Schätzungen**, kein Messwert. Gesamt-Confidence 60 %: Die Preise
sind belegt (85 %), die Token-Mengen je Sitzung nicht (50 %).

## Kurzantwort

Monatskosten in Euro, netto (zzgl. USt.). Kurs 1 € = 1,0968 $ (EZB-Referenzkurs 18.11.2026,
[EZB](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/eurofxref-graph-usd.en.html)).
Bei den Verbrauchspaketen steht der realistische Wert, in Klammern die Spanne von günstig bis teuer
(siehe „Rechnung“).

| Paket | Abrechnung | Leicht | Mittel | Intensiv |
|---|---|---|---|---|
| **1. Claude Desktop + Bedrock `eu.`** (Sonnet 5.5) | nach Verbrauch | **ca. 2 €** (1–5) | **ca. 8 €** (3–18) | **ca. 60 €** (25–130) |
| 1a. dasselbe mit Haiku 5.5 (billiges Claude-Modell) | nach Verbrauch | unter 0,50 € | unter 1 € | ca. 2–7 € |
| **2. Claude Team** | Abo, mind. 2 Plätze | **46 €** (36 € bei Jahreszahlung) | 46 € | 46 €, Nutzungsgrenze möglich |
| **3. Mistral Vibe Team** | Abo, vermutlich mind. 2 Plätze | **46 €** (23 € falls 1 Platz geht) | 46 € | 46 € |
| **4a. OpenCode + Mistral-API** (Large 4) | nach Verbrauch | **unter 1 €** | **ca. 2 €** (1–5) | **ca. 16 €** (8–33) |
| **4b. OpenCode + IONOS** (gpt-oss-120b) | nach Verbrauch | **unter 0,50 €** | **ca. 1 €** (1–2) | **ca. 9 €** (9–13) |

**Faustregel für die Einstiegsseite**

> Ein Abo kostet rund 46 € im Monat, egal wie oft Sie es nutzen. Nach Verbrauch zahlen Sie für
> ein wöchentliches Gespräch ein paar Euro, mit Claude etwa 2 bis 8 €. Erst wenn Sie den
> Assistenten jeden Arbeitstag auch für Mails und Folien einsetzen, landet Claude nach Verbrauch
> beim Abopreis oder darüber. Darum: Wer wöchentlich coacht, zahlt nach Verbrauch. Wer täglich
> arbeitet und keine EU-Pflicht hat, nimmt das Abo. Wer täglich arbeitet und Daten in der EU
> braucht, zahlt nach Verbrauch und setzt eine Kostengrenze, zum Beispiel 80 € im Monat.

Ein Abo kauft man für Bequemlichkeit und feste Kosten, nicht zum Sparen. Für eine Einzelperson
zahlt es sich bei Mistral nie aus: Selbst die teure Rechnung mit der Mistral-API bleibt unter dem
Abo-Preis.

## Nutzungsprofile (Annahmen)

| Profil | Was passiert | Sitzungen im Monat |
|---|---|---|
| Leicht | wöchentlicher Check-in, ca. 10 Minuten | 4,3 Check-ins |
| Mittel | dazu Rollenspiele, Entwicklungsplan, Dokumente | 4,3 Check-ins + 4 Vertiefungen |
| Intensiv | täglich, dazu Assistenz mit Mails und Folien | 22 Check-ins + 4 Vertiefungen + 22 Assistenz-Sitzungen |

22 = Arbeitstage im Monat. 4,3 = Wochen im Monat.

## Rechnung

### Warum ein Agent mehr Token braucht als ein Chat

Ein Agent schickt bei **jedem** Modellaufruf den ganzen bisherigen Kontext neu: Systemprompt,
Werkzeugbeschreibungen, geladenen Skill, gelesene Dateien und das bisherige Gespräch. Ein
Werkzeugaufruf (Datei lesen, Ablage schreiben) ist ein eigener Modellaufruf. Darum dominieren
die **Eingabe-Token**, nicht die Antworten.

Hier greift **Prompt Caching**: Ein Kontext, der schon einmal geschickt wurde, kostet beim
nächsten Aufruf nur einen Bruchteil. Bei Sonnet 5.5 kostet ein Cache-Treffer 0,05 × den
Eingabepreis, ein Cache-Schreiben 1,25 × (5-Minuten-Cache)
([Anthropic-Preise](https://platform.claude.com/docs/en/about-claude/pricing)). Bedrock bietet für
Sonnet 5.5 „Explicit Prompt Caching“ mit 5 Minuten und 1 Stunde
([Modellkarte](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-sonnet-5-5.html)).
Ob Claude Desktop auf Bedrock den Cache wirklich nutzt: nicht geprüft, Confidence 70 % (Claude
Code tut es). Fällt eine Denkpause über 5 Minuten, verfällt der Cache und wird neu geschrieben.

### Annahmen je Sitzungsart (Schätzung, Confidence 50 %)

| Sitzungsart | Startkontext | Modellaufrufe | Zuwachs je Aufruf | Ausgabe je Aufruf (inkl. Denken) |
|---|---|---|---|---|
| Check-in (10 Min.) | 28 000 | 12 | 1 500 | 600 |
| Vertiefung (Rollenspiel, Plan, Dokument) | 35 000 | 25 | 1 500 | 800 |
| Assistenz (Mails, Folien) | 30 000 | 30 | 2 000 | 1 500 |

Startkontext = ca. 20 000 Token Systemprompt und Werkzeuge des Agenten + ca. 8 000 Token für
Skill, Nutzerprofil und Ablage (Vertiefung: + Dokument). Den Systemprompt von Claude Desktop/Cowork
und OpenCode hat diese Recherche **nicht gemessen**. Gleiche Annahmen für alle Agenten, damit die
Pakete vergleichbar bleiben; verschiedene Tokenizer zählen denselben Text unterschiedlich
(Claude ab 4.7 ca. 30 % mehr Token, [Anthropic-Preise](https://platform.claude.com/docs/en/about-claude/pricing)).

Daraus je Sitzung (Kontext wächst linear, summiert über alle Aufrufe):

| Sitzungsart | Eingabe gesamt | davon Cache-Schreiben | davon Cache-Treffer | Ausgabe |
|---|---|---|---|---|
| Check-in | 435 000 | 44 500 | 390 500 | 7 200 |
| Vertiefung | 1 325 000 | 71 000 | 1 254 000 | 20 000 |
| Assistenz | 1 770 000 | 88 000 | 1 682 000 | 45 000 |

Beispiel Check-in: Eingabe = 12 Aufrufe, Kontext von 28 000 bis 44 500, Mittel 36 250 × 12 = 435 000.

Je Monat: Leicht 1,9 Mio. Eingabe / 0,03 Mio. Ausgabe; Mittel 7,2 / 0,11; Intensiv 53,8 / 1,2.

### Preise je Million Token

| Modell | Eingabe | Cache-Schreiben | Cache-Treffer | Ausgabe | Quelle |
|---|---|---|---|---|---|
| Sonnet 5.5, `global.` | 2,00 $ | 2,50 $ | 0,10 $ | 10,00 $ | [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing) |
| Sonnet 5.5, `eu.` (+10 %) | 2,20 $ | 2,75 $ | 0,11 $ | 11,00 $ | ebd., „Regional and multi-region endpoints include a 10 percent premium over global endpoints“ |
| Haiku 5.5, `eu.` (Prompt bis 100 000) | 0,11 $ | 0,1375 $ | 0,011 $ | 0,55 $ | ebd., +10 % |
| Mistral Large 4 | 0,70 $ | 0,70 $ (angenommen) | 0,07 $ | 2,10 $ | [Mistral-Doku](https://docs.mistral.ai/inference/pricing) |
| Mistral Small 4 | 0,15 $ | – | 0,015 $ | 0,60 $ | ebd. |
| IONOS gpt-oss-120b | 0,15 € | kein Cache bekannt | – | 0,65 € | [IONOS-Preisliste](https://docs.ionos.com/support/general-information/price-list/ionos-cloud-gmbh-de) |
| IONOS Llama 3.3 70B | 0,65 € | – | – | 0,65 € | ebd. |
| IONOS Qwen3.5-397B | 0,60 € | – | – | 3,60 € | ebd. |

Hinweise:

- Die Bedrock-Preisseite zeigte beim Abruf keine Claude-Preise (dynamisch geladen). Der
  10-%-Aufschlag für `eu.` gegenüber `global.` steht bei Anthropic und deckt sich mit der
  Vorgänger-Recherche ([Bedrock Cross-Region](https://docs.aws.amazon.com/bedrock/latest/userguide/cross-region-inference.html)).
  Dass Bedrock die Listenpreise 1:1 übernimmt: Confidence 80 %. Ob der 0,05-Faktor für
  Cache-Treffer auch auf Bedrock gilt: Confidence 70 %.
- **Neu belegt:** `eu.anthropic.claude-sonnet-5-5` routet von Frankfurt nur nach Frankfurt,
  Stockholm, Mailand, Spanien, Irland und Paris; Zürich und London sind von Frankfurt aus **nicht**
  dabei ([Modellkarte](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-sonnet-5-5.html)).
  Das schließt die offene Frage aus `docs/research/2026-11-18-ki-zugang-eu.md`.
- **Aufgelöst 13.12.2026:** 0,5/1,5 $ ist Large 3, für Large 4 gilt die Doku; siehe
  `2026-12-13-mistral-wege.md`.
- Mistral widerspricht sich: Die Preisseite nennt „Mistral Large“ mit 0,5 $ / 1,5 $
  ([mistral.ai/pricing](https://mistral.ai/pricing)), die Doku 0,70 $ / 2,10 $ für Large 4. Gerechnet
  ist mit dem höheren Wert. Ob die Preise in $ oder € gelten: Seite hat einen Umschalter, abgerufen
  wurden nur $-Werte.
- IONOS-Preise sind Nettopreise in Euro („zuzüglich etwaig anfallender gesetzlicher Umsatzsteuer“).

### Drei Szenarien

- **Günstig:** jeder Wiederholungs-Kontext ist ein Cache-Treffer.
- **Realistisch:** 70 % Treffer, 30 % verfallen (Denkpausen über 5 Minuten) und werden neu geschrieben.
- **Teuer:** doppelter Startkontext (größerer Systemprompt, mehr Werkzeuge, längere Dokumente)
  und nur 50 % Treffer.

Ergebnisse in Euro je Monat (Skript: siehe Anhang):

| Modell | Leicht günstig / real / teuer | Mittel | Intensiv |
|---|---|---|---|
| Sonnet 5.5 `eu.` | 0,96 / 2,17 / 5,01 | 2,98 / 7,81 / 17,79 | 25,42 / 61,96 / 128,05 |
| Sonnet 5.5 `global.` (zum Vergleich, verlässt die EU) | 0,87 / – / – | 2,71 / – / – | 23,11 / – / – |
| Haiku 5.5 `eu.` | 0,06 (ohne Cache 0,20) | 0,18 (0,77) | 1,52 (6,01) |
| Mistral Large 4 | 0,29 / 0,58 / 1,31 | 0,94 / 2,10 / 4,68 | 7,62 / 16,34 / 33,34 |
| IONOS gpt-oss-120b (ohne Cache) | 0,30 / 0,30 / 0,52 | 1,15 / 1,15 / 1,89 | 8,87 / 8,87 / 13,47 |
| IONOS Qwen3.5-397B (ohne Cache) | 1,23 | 4,70 | 36,71 |

Rechenbeispiel Check-in, Sonnet `eu.`, günstig:
44 500 × 2,75 $ + 390 500 × 0,11 $ + 7 200 × 11 $ = 0,122 + 0,043 + 0,079 = 0,245 $ = **0,22 €**.
Ohne Cache: 435 000 × 2,20 $ + 7 200 × 11 $ = 1,036 $ = 0,95 €.

**Der `eu.`-Aufschlag ist klein:** 10 %, im Intensiv-Profil rund 2–6 € im Monat.
**Der Cache ist groß:** Faktor 4–5. Er entscheidet über Abo oder Verbrauch.

### Abo-Preise

| Abo | Preis | Quelle |
|---|---|---|
| Claude Team, Standardplatz | 25 $ monatlich, 20 $ bei Jahreszahlung, 2 bis 150 Plätze | [claude.com/pricing](https://claude.com/pricing) |
| Claude Team, Premiumplatz | 125 $ monatlich, 100 $ jährlich, „5x more usage than standard seats“ | ebd. |
| Mistral Vibe Team | 24,99 $ je Nutzer und Monat, zzgl. Steuern; Karte zeigt „$50 /mo“ neben „Users“ | [mistral.ai/pricing](https://mistral.ai/pricing) |

- Claude Team für eine Person: 2 × 25 $ = 50 $ = **45,59 €**; jährlich 2 × 20 $ = 40 $ = 36,47 €.
- Mistral Vibe Team: Mindestens 2 Plätze steht nirgends ausdrücklich; die „$50 /mo“ deuten darauf
  hin (Confidence 70 %). 2 × 24,99 $ = **45,57 €**, ein Platz 22,78 €. Jahresrabatt 20 % nur laut
  Sekundärquellen, nicht belegt. Den Euro-Preis 24,99 € nennt nur eine Sekundärquelle.
- Claude Team enthält laut Nachrichtenseiten seit Oktober 2026 monatliche API-Guthaben (20 $ je
  Standardplatz). Die Hilfeseite bestätigt das nicht; das Guthaben läuft über die Claude Console,
  also nicht über Bedrock in der EU. Für Paket 1 ohne Belang (Confidence 60 %).
- Abos haben **Nutzungsgrenzen** je 5 Stunden und Woche ([claude.com/pricing](https://claude.com/pricing),
  „fair usage limits“ bei Mistral). Ob ein Standardplatz das Intensiv-Profil trägt: nicht geprüft
  (Confidence 65 %, dass es reicht). Sonst Premiumplatz oder „usage credits“ zu API-Preisen
  ([Hilfe](https://support.claude.com/en/articles/12005970)).
- Paket 1 und 4: keine Grundgebühr. Bedrock On-Demand, OpenCode quelloffen, Mistral- und
  IONOS-API ohne Abo (Confidence 85 %, aus `docs/research/2026-11-19-dsgvo-pakete.md`).

## Wann lohnt was (Break-even)

- **Claude Team gegen Bedrock `eu.`:** Team kostet 45,59 €. Realistisch kostet ein Check-in mit
  Sonnet ca. 0,50 €, eine Vertiefung ca. 1,40 €, eine Assistenz-Sitzung ca. 2 € (aus den
  realistischen Monatswerten zurückgerechnet). Täglicher Check-in plus 4 Vertiefungen = 16,60 €;
  der Rest bis 45,59 € reicht für etwa **14 Assistenz-Sitzungen**. Break-even liegt also bei
  täglichem Coaching plus Assistenz an gut jedem zweiten Arbeitstag. Darunter ist Bedrock billiger,
  darüber Team, solange dessen Nutzungsgrenze hält. Im teuren Szenario kippt es schon bei gut
  einem Drittel des Intensiv-Profils (45,59 / 128 €).
- **Mistral Vibe Team gegen Mistral-API:** Die API bleibt in allen drei Profilen unter dem Abo,
  selbst teuer gerechnet (33 € gegen 46 €). Vibe Team lohnt nur für die einfache Einrichtung.
- **IONOS:** in jedem Profil das billigste Paket. Ob gpt-oss-120b die Coaching-Skills gut führt,
  ist offen (siehe `docs/research/2026-11-19-dsgvo-pakete.md`, Prototyp-Test).
- **Haiku statt Sonnet** senkt Paket 1 um rund den Faktor 15 bis 20. Ob Haiku für Coaching-Gespräche reicht:
  nicht geprüft, eigene Einschätzung Confidence 50 %. Möglicher Mittelweg: Haiku für Assistenz, Sonnet
  für Coaching.

## Offen

- Systemprompt-Größe von Claude Desktop (Cowork) und OpenCode messen: eine echte Sitzung mit
  AWS-Kostenexplorer bzw. Token-Zähler abrechnen. Das ersetzt die Schätzung durch einen Messwert.
- Nutzt Claude Desktop auf Bedrock Prompt Caching, und mit welcher Lebensdauer (5 Min. oder 1 Std.)?
- Nutzungsgrenze Claude Team Standardplatz bei täglicher Assistenz.
- Mistral: Mindestplätze Team, Euro-Preis, Widerspruch Large 0,5 $ gegen 0,70 $.
- Preise veralten (ADR 0009): Die Einstiegsseite sollte Spannen und das Abrufdatum zeigen,
  keine Cent-Beträge.

## Anhang: Rechenskript

```python
S = {"checkin":   dict(start=28000, calls=12, grow=1500, out=600),
     "vertiefung":dict(start=35000, calls=25, grow=1500, out=800),
     "assistent": dict(start=30000, calls=30, grow=2000, out=1500)}
P = {"leicht": {"checkin":4.3},
     "mittel": {"checkin":4.3, "vertiefung":4},
     "intensiv": {"checkin":22, "vertiefung":4, "assistent":22}}
USD_EUR = 1/1.0968
# Eingabe, Cache-Schreiben, Cache-Treffer, Ausgabe je Mio. Token
M = {"Sonnet 5.5 eu.": (2.20, 2.75, 0.11, 11.0, "USD"),
     "Mistral Large 4": (0.70, 0.70, 0.07, 2.10, "USD"),
     "IONOS gpt-oss-120b": (0.15, 0.15, 0.15, 0.65, "EUR")}
def sitzung(s):
    ctx = [s["start"] + i*s["grow"] for i in range(s["calls"])]
    inp = sum(ctx); write = ctx[-1]; read = inp - write; out = s["calls"]*s["out"]
    return inp, write, read, out
def kosten(m, s, h):  # h = Anteil Cache-Treffer
    i, w, r, o = sitzung(s); pi, pw, pr, po, c = M[m]
    k = (w*pw + r*h*pr + r*(1-h)*pw + o*po) / 1e6
    return k * (USD_EUR if c == "USD" else 1)
```
