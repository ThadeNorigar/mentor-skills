# Spike: Pseudonymisierung mit Rückübersetzung in der Gateway-Kette

**Stand:** 23.12.2026, für `mentor-skills-q62.3` (baut auf q62.6 und der Recherche
`docs/research/2026-12-22-hooks-codex-opencode-litellm.md`, Abschnitt 5, auf). Gemessen am Abbild
`ghcr.io/berriai/litellm:v1.108.33@sha256:3cb4df70b7ef8029c6b8cbf7421b11b96e4eee9636bb8e49bdf47f4737eef35c`
mit der Attrappe `tests/gateway_attrappe.py` und Claude Code 2.1.319 als Client. Kein Modellkontingent
verbraucht. Alle Personen erfunden.

## Ergebnis

**Ja.** Ein eigener Callback (`guardrails/gateway/pseudonym.py`, eingehängt in `leitplanken.py`)
ersetzt Kennungen und Namen in der Anfrage durch Platzhalter und übersetzt Antwort, Streaming-Text und
Tool-Argumente zurück, auf allen drei Wegen (`/v1/messages`, `/v1/chat/completions`, `/v1/responses`),
mit und ohne Strom. Belegt durch `tests/test_pseudonym.py` (20 Fälle am Callback) und
`tests/test_gateway_docker.py` (6 Fälle am echten Abbild, dazu ein echter Lauf mit Claude Code:
Text und Bash-Aufruf tragen den Namen, der Anbieter sah nur Platzhalter). Sicherheit 90 % für die
Mechanik; offen ist, wie treu ein echtes Modell die Platzhalter wiedergibt (unten).

**Presidio für Namen: nein.** Namen kommen über eine Personenliste (`personen` in kette.json, Erkenner
`person`), nicht über NER. Begründung unten. Sicherheit 80 %.

**Upstream:** möglich, aber nicht nötig. Der eigene Callback hängt nicht an den offenen Issues.
PR-Vorschlag siehe unten; nicht eingereicht.

## Formen am echten Abbild (Sonde)

Ein Sonden-Callback hat je Weg Typ und Inhalt der Hook-Argumente aufgezeichnet und `Attrappe`
umgeschrieben; geprüft wurde, ob die Änderung beim Client ankommt.

| Weg | Ohne Strom (`async_post_call_success_hook`) | Mit Strom (`async_post_call_streaming_iterator_hook`) | Änderung kommt an |
|---|---|---|---|
| `/v1/messages` | `dict` (Rückgabe ersetzt die Antwort) | `bytes` mit mehreren SSE-Rahmen je Brocken; ein Rahmen kann über Brocken geteilt sein | ja |
| `/v1/chat/completions` | `ModelResponse` (Felder setzen) | `ModelResponseStream` je Delta | ja |
| `/v1/responses` | `ResponsesAPIResponse` | pydantic-Ereignisse: Deltas, dazu `*.done`, `output_item.done`, `response.completed` mit dem ganzen Text | ja |

Falle: `ChatCompletionMessageToolCall` und `BaseLiteLLMOpenAIResponseObject` tragen ihre Felder in
`__pydantic_extra__`, `vars()` ist leer. Der erste Docker-Lauf ließ darum Tool-Argumente (Chat ohne
Strom) und `output_item.done` (Responses mit Strom) pseudonym; Regressionstest
`test_felder_in_pydantic_extras_werden_zurueckuebersetzt`.

## Lösung

- Platzhalter `[[ART_xxxxxxxx]]` (z. B. `[[PERSON_…]]`, `[[STEUER_ID_…]]`): nur ASCII, nichts, was JSON
  maskiert; der Hash ist ein HMAC über den Wert mit einem Salz des laufenden Gateways (nie gespeichert).
  Derselbe Wert trägt in jeder Anfrage denselben Platzhalter, weil Claude Code den Verlauf jedes Mal neu
  schickt und Denkblöcke mit Signatur unverändert zurückkommen müssen.
- Ersetzt wird alles, was die Kette liest (`kette.inhalt`), außer den Feldern, die LiteLLM selbst
  einträgt. Werte: jede gültige Kennung aller Erkenner, jeder Name aus `personen`.
- Zurück nur, was diese Anfrage ersetzt hat (#48029), Antwort nicht neu geprüft (#52045), nummeriert
  auch im Strom (#49638), Tool-Argumente in allen Formen (#31950: `input_json_delta`, `tool_use.input`,
  `tool_calls[].function.arguments`, `function_call_arguments.delta`), in JSON-Feldern maskiert eingesetzt.
- Strom: Ein Puffer je Textstrom hält nur das Ende zurück, das Anfang eines vergebenen Platzhalters sein
  kann (höchstens dessen Länge minus 1), und gibt es am Blockende frei (`content_block_stop`,
  `finish_reason`, `*.done`). SSE-Rahmen werden über `bytes`-Brocken zusammengesetzt (#46087, zweiter Teil).
  Ohne Pseudonymisierung bleibt der Strom Byte für Byte gleich.
- Denkblöcke (`thinking`, `signature_delta`) bleiben pseudonym: Die Signatur gilt sonst nicht mehr.
- Die Zuordnung lebt nur im Speicher der Anfrage und endet mit der Antwort, auch bei Verweigerung.
  Protokoll: `ersetzt` als Zahl; kein Wert, kein Platzhalter (geprüft in Protokoll, Container-Log und
  `LiteLLM_SpendLogs`).

Eingeschaltet wurde das im Spike über `pseudonymisierung: true` in kette.json. Nachtrag q62.7: Schalter
und `ersatz` sind abgebaut, die `behandlung` der Schutzklasse wählt, die Personenliste steht in rules.yaml.

## Namen: Presidio oder Liste

Presidio erkennt Namen mit spaCy-NER. Gemessen mit spaCy 3.8.21, `de_core_news_md` und
`de_core_news_lg` (Skript `docs/research/2026-12-23-ner-messung.py`, 18 erfundene Sätze mit 15 Namen, dazu 27.725 Zeichen
Agenten-Kontext aus CLAUDE.md, `kette.py` vor dem Spike und einem Skill; nach dem Spike ist `kette.py` länger):

| | md | lg | Personenliste |
|---|---|---|---|
| Namen in Sätzen erkannt | 13 von 15 | 13 von 15 | alle, die auf der Liste stehen |
| verpasst | „Koch“, kleingeschriebenes „kai“ | „Weber“, „kai“ | jeder, der fehlt |
| Fehltreffer in Sätzen | 1 („Fasse“) | 1 („Fasse“) | 0 |
| Fehltreffer im Agenten-Kontext | 29, nach dem Spike 32 (u. a. „Claude Code“, „dict“, „getattr“, Regex-Teile) | 28, nach dem Spike 29 (u. a. „None“, „MELDUNG_WEG“) | 2 (das Wort „Muster“ bei Nachname Muster) |
| Zeit für den Agenten-Kontext | 1,2 s | 0,85 s | unter 1 ms |

Folgen:
- Eine Anfrage von Claude Code trägt Systemprompt, Werkzeugbeschreibungen und Dateien. NER darüber
  ersetzte Bezeichner im Code und in Werkzeugschemas und machte die Anfrage unbrauchbar. NER nur auf
  dem Nutzertext ließe Namen in gelesenen Dateien und Tool-Ergebnissen durch.
- Kleinschreibung („schreib an kai“), wie sie im Chat mit Agenten üblich ist, erkennt NER nicht.
- Presidio bräuchte ein eigenes Abbild mit deutschem Modell (das offizielle hat nur Englisch), einen
  weiteren Dienst und etwa eine Sekunde je Anfrage.
- Die Liste schützt nur, wer auf ihr steht. Für Beschäftigtendaten ist das der Kern (das eigene Team,
  aus HR oder von der Führungskraft); Kunden und Bewerber fehlen. Ein Fehltreffer der Liste schadet
  wenig: Die Rückübersetzung stellt das Wort in der Antwort wieder her.

Entscheidung: Liste als Erkenner `person` in q62.7, Wirkung ehrlich benannt („schützt die Personen der
Liste“). Presidio bleibt eine spätere Option für freie Texte ohne Code, nicht für Agenten.

## PR-Vorschlag an BerriAI/litellm (nicht eingereicht)

Für die eingebaute Presidio-Rückübersetzung auf `/v1/messages`:
1. `litellm/proxy/utils.py` L4851–4877: Presidio mit `output_parse_pii` setzt
   `use_native_lifecycle_hooks = True` (oder wird dort wie `mask_response_content` ausgenommen), damit
   der eigene Streaming-Hook statt `unified_guardrail` läuft (#46087, erster Teil).
2. `proxy/guardrails/guardrail_hooks/presidio.py`, `_unmask_sse_bytes_chunk`: Puffer je Inhaltsblock
   und über `bytes`-Brocken, der nur Anfänge bekannter Platzhalter zurückhält (Algorithmus wie
   `pseudonym.Puffer`; die geschlossenen PRs #30131, #30206, #30316 wollten das).
3. Rückübersetzung auch in `input_json_delta`, `tool_use.input` und `tool_calls[].function.arguments`
   (#31950), JSON-maskiert.
Mit Testfällen aus `tests/test_pseudonym.py`. Einreichen wäre ein Beitrag, kein Muss für die Leitplanken.

## Offen

- **Treue eines echten Modells:** Ob Claude, GPT oder Mistral `[[PERSON_1a2b3c4d]]` immer genau
  wiedergeben, ist nicht gemessen (Attrappe). Ein abgewandelter Platzhalter bleibt beim Nutzer stehen,
  er gibt keinen Wert preis. Ein kurzer Lauf je Modell gehört zu q62.7. Sicherheit 80 %.
  Nachtrag q62.17 (02.01.2027): Haiku, Sonnet und Opus 5.5 gaben in 72 von 72 Antworten Platzhalter und
  Zählmarken genau wieder, in Text und Werkzeugaufruf; Bericht `docs/research/2027-01-02-treue-platzhalter.md`.
  GPT und Mistral nicht gemessen.
- Neustart des Gateways: neues Salz, neue Platzhalter. Alte Denkblöcke im Verlauf tragen dann
  Platzhalter, die niemand mehr auflöst (bleiben pseudonym).
- Ein Denkblock mit echtem Wert im Verlauf würde ersetzt, und der Anbieter lehnte die Signatur ab
  (Fehler statt Leck).
- Responses: `reasoning_summary_text.delta` ohne Puffer; ein dort geteilter Platzhalter bleibt stehen.
- Werte in JSON-maskierter Form (`ü`) in der Anfrage findet weder die Kette noch die Ersetzung.
- Endet ein Chat- oder Responses-Strom ohne Endmarke, geht ein Rest im Puffer verloren (nur bei
  abgebrochenem Strom).
- Responses: Ein zurückgehaltenes Delta fehlt in der Folge, der freigegebene Rest trägt die
  `sequence_number` des letzten Deltas (Lücke und Doppel). Ob Codex das prüft, ist nicht gemessen.
- SSE-Rahmen mit mehreren `data:`-Zeilen oder `\r\n` als Trenner gehen unverändert durch (Platzhalter
  bleiben stehen, kein Wert geht hinaus); LiteLLM v1.108.33 schickt beides nicht.
- **Ein Name allein löst keine Schutzklasse aus:** `person` ist noch kein Erkenner in `kette.ERKENNER`;
  Namen werden nur ersetzt, wenn eine Kennung oder ein Stichwort die Klasse schon ausgelöst hat. Gehört
  zu q62.7 (Erkenner `person`, den eine Schutzklasse nennen kann). Erledigt mit q62.7.
- Nachtrag q62.7, Zählmarken beim Anonymisieren: Verschiedene Formen derselben Person („Jana Schmid“,
  „jana“) tragen verschiedene Nummern, und die Nummer hängt an der Reihenfolge der Funde je Anfrage. Ein
  `[[PERSON_1]]` aus einer früheren Antwort im Verlauf kann in der nächsten Runde eine andere Person
  meinen, wenn neue Namen weiter vorn stehen. Kein Leck, aber unscharf.
- Nachtrag q62.7: Gebeugte Namen erkennt die Liste nur im Genitiv mit „s“ („Schmids“, „Tom’s“), keine
  anderen Endungen.
- Spec (Zeile „Gateway-Kette“) nennt noch „Presidio plus eigene Erkenner“; nachziehen mit q62.7. Erledigt mit q62.7.
