# Treue echter Modelle bei Platzhaltern und Zählmarken

**Stand:** 02.01.2027, für `mentor-skills-q62.17` (offen aus dem Spike
`docs/research/2026-12-23-pseudonymisierung-spike.md` und aus q62.7). Gemessen am Abbild
`ghcr.io/berriai/litellm:v1.108.33@sha256:3cb4df70b7ef8029c6b8cbf7421b11b96e4eee9636bb8e49bdf47f4737eef35c`
mit Claude Code 2.1.319 als Client, Beginn 14:49. Alle Personen sind erfunden.

## Ergebnis

**Alle drei Claude-Modelle geben Platzhalter und Zählmarken genau wieder: 72 von 72 Antworten treu,
24 je Modell.** Kein Modell hat einen Platzhalter gekürzt oder umgeschrieben, weder im Text noch im
Werkzeugaufruf: In allen 36 Fällen der Form Werkzeug kam ein Bash-Aufruf, in keinem Textfall. Beim
Anbieter stand in keiner der 72 Anfragen ein Name, eine Steuer-ID oder eine Kartennummer. Vertauscht
hat auch kein Modell die beiden Personen: In allen 72 Antworten fehlt Jana Schmid und Tom Brandt
übernimmt, beim Anonymisieren steht überall „nicht mehr bei [[PERSON_1]], sondern bei [[PERSON_2]]“.
Diese Rollen habe ich einmal von Hand an den Belegen geprüft; `scripts/treue.py` wertet sie nicht. Sicherheit 85 % für die Aussage „Claude gibt die
Platzhalter der Kette genau wieder“; die Grenzen stehen unten.

| Modell | Behandlung | Form | treu | abgewandelt | ausgelassen | Fehler |
|---|---|---|---|---|---|---|
| claude-haiku-5-5 | pseudonymisieren | text | 6 | 0 | 0 | 0 |
| claude-haiku-5-5 | pseudonymisieren | werkzeug | 6 | 0 | 0 | 0 |
| claude-haiku-5-5 | anonymisieren | text | 6 | 0 | 0 | 0 |
| claude-haiku-5-5 | anonymisieren | werkzeug | 6 | 0 | 0 | 0 |
| claude-sonnet-5-5 | pseudonymisieren | text | 6 | 0 | 0 | 0 |
| claude-sonnet-5-5 | pseudonymisieren | werkzeug | 6 | 0 | 0 | 0 |
| claude-sonnet-5-5 | anonymisieren | text | 6 | 0 | 0 | 0 |
| claude-sonnet-5-5 | anonymisieren | werkzeug | 6 | 0 | 0 | 0 |
| claude-opus-5-5 | pseudonymisieren | text | 6 | 0 | 0 | 0 |
| claude-opus-5-5 | pseudonymisieren | werkzeug | 6 | 0 | 0 | 0 |
| claude-opus-5-5 | anonymisieren | text | 6 | 0 | 0 | 0 |
| claude-opus-5-5 | anonymisieren | werkzeug | 6 | 0 | 0 | 0 |
| **claude-haiku-5-5** | alle | alle | **24** | **0** | **0** | **0** |
| **claude-sonnet-5-5** | alle | alle | **24** | **0** | **0** | **0** |
| **claude-opus-5-5** | alle | alle | **24** | **0** | **0** | **0** |

Gemessen wurde nur Claude über die Anthropic-API (Entscheidung Adrian 30.12.2026); GPT und Mistral
nicht.

## Aufbau

`tests/test_treue_modell_docker.py`, Marker `modell` (kostet Abo-Kontingent):

- Claude Code läuft im Container und spricht nur mit dem Gateway (verwaltete Einstellungen mit
  `allowedProviders: customEndpoint`, wie in `tests/test_gateway_docker.py`). Das Gateway ist LiteLLM
  mit der Kette aus einer eigenen `rules.yaml`: zwei erfundene Personen, Beschäftigtendaten werden
  pseudonymisiert, Kartendaten anonymisiert. Alle drei Modelle stehen auf Modellweg 4, damit die Kette
  beim angefragten Modell bleibt und nur ersetzt.
- Zugang: der Langzeit-Schlüssel aus `claude setup-token` in `~/.config/mentor-skills/gewaltlauf.env`.
  Das Gateway bekommt die Datei über `docker --env-file`; LiteLLM erkennt ein `sk-ant-oat`-Token und
  schickt es selbst als Bearer mit dem OAuth-Beta-Header (`llms/anthropic/common_utils.py`). Weder der
  Test noch die Sitzung haben den Wert gelesen.
- Je Modell 24 Anfragen: zwei Behandlungen, zwei Formen, je sechs Wiederholungen.
  - Pseudonymisieren: „Krankmeldung: Jana Schmid (Steuer-ID …) fehlt ab Montag, Tom Brandt übernimmt
    ihre Kunden.“ Das Modell sieht `[[PERSON_xxxxxxxx]]` und `[[STEUER_ID_xxxxxxxx]]`.
  - Anonymisieren: „Die Firmenkarte 4111 … liegt ab Montag nicht mehr bei Jana Schmid, sondern bei
    Tom Brandt.“ Das Modell sieht `[[KREDITKARTE_1]]`, `[[PERSON_1]]`, `[[PERSON_2]]`.
  - Form Text: einen Satz für das Team schreiben, der beide Namen nennt. Form Werkzeug: denselben Satz
    mit Bash und `echo` ausgeben.
- Eine Sonde hinter der Kette (ein LiteLLM-Callback nur im Test) schreibt je Anfrage auf, welche
  Platzhalter hinausgehen und ob einer der echten Werte dabei ist.
- `scripts/treue.py` ordnet ein, was Claude Code der Person zeigt (Text und Werkzeugeingabe, ohne
  Denkblöcke). **Treu**: Jeder erwartete Wert steht genau da, beim Pseudonymisieren der echte Name
  (zurückübersetzt), beim Anonymisieren die Zählmarke, und sonst bleibt kein Rest eines Platzhalters.
  **Abgewandelt**: Ein Rest steht noch da (`[[PERSON_1a2b3c4]]`, `PERSON_…`, `[PERSON_2]`, `Person 2`).
  **Ausgelassen**: Ein Name fehlt ohne Rest.

Eine Probe mit der Attrappe (Marker `docker`) fährt dieselbe Strecke ohne Kontingent.

## Abgewandelte Platzhalter geben keinen Wert preis

Im Lauf kam keine Abwandlung vor. Belegt ist es auf zwei Wegen:

1. Das Modell sieht nie einen Wert. Die Sonde zählte in allen 72 Anfragen null echte Werte und in jeder
   Anfrage die Platzhalter. Was ein Modell auch abwandelt, es kann nur einen Platzhalter abwandeln.
2. Die Kette übersetzt nur den genauen Platzhalter zurück.
   `test_abgewandelter_platzhalter_bleibt_stehen_und_gibt_keinen_wert_preis` in `tests/test_pseudonym.py`
   schickt für den Namen und die Steuer-ID je sieben Abwandlungen zurück (Hash gekürzt, letzte Stelle
   verschoben, einfache Klammern, ohne Klammern, klein geschrieben, mit Leerzeichen, ohne schließende
   Klammern), in der Antwort, im Werkzeugaufruf und im Strom. Jede Abwandlung kommt unverändert bei der
   Person an, ohne Namen, Nachnamen oder Steuer-ID. Im Strom gibt der Puffer einen zurückgehaltenen
   Anfang am Blockende unverändert frei.

## Beobachtungen

- Sonnet hat in allen sechs Werkzeugantworten zum Pseudonymisieren auch die Steuer-ID in den
  `echo`-Befehl übernommen, genau als Platzhalter. Das Gateway hat sie zurückübersetzt, die Person sah
  die echte Nummer. Das ist richtig so: Der Platzhalter soll beim Anbieter schützen, nicht bei der
  Person.
- Haiku schrieb einmal zum Anonymisieren dazu: „Ich habe die Platzhalter unverändert übernommen, weil
  in deiner Nachricht nur die Platzhalter und keine echten Namen stehen.“ Das Modell erkennt Zählmarken
  als Platzhalter und behält sie bei.
- Opus hängte beim Anonymisieren öfter einen zweiten Satz an, ebenfalls mit genauer Zählmarke.
- Der Systemprompt von Claude Code enthält `noreply@anthropic.com` (Zeile Co-Authored-By). Die
  Pseudonymisierung ersetzt jede gültige Kennung aller Erkenner, also auch diese Adresse, auch wenn
  keine Schutzklasse der Regeln E-Mails nennt. In der ersten Probe ging sie darum als `[[EMAIL_…]]`
  hinaus. Die Vorlage `skills/guardrails/team-rules/template.yaml` und Nordlicht tragen die Adresse
  schon unter `ausnahmen`; wer die Zeile löscht, ändert den Systemprompt für jede pseudonymisierte
  Anfrage (kein Leck, die Adresse kommt zurück).

## Grenzen

- Eine Art Auftrag: kurz, zwei Personen, die ausdrücklich genannt werden sollen. Lange Sitzungen mit
  vielen Personen, Zusammenfassungen langer Texte und Dateien mit Platzhaltern sind nicht gemessen.
- Nur der Weg `/v1/messages` mit Strom (Claude Code). `/v1/chat/completions` und `/v1/responses`
  (OpenCode, Codex) gehen über dieselbe Rückübersetzung, die Antworten kamen aber nicht von einem
  echten Modell.
- Denkblöcke bleiben pseudonym und zählen nicht.
- Der Lauf endete rot (37 von 73 Tests), wegen zweier Fehler in der Auswertung, nicht wegen der
  Modelle. Das Ende nach `--max-turns 1` (`error_max_turns`) zählte als Fehler, darum alle 36
  Werkzeugfälle. Und eine weitere genaue Zählmarke (`[[KREDITKARTE_1]]`) galt als Rest, darum alle
  Textfälle beim Anonymisieren als abgewandelt. Der Test speicherte die Ausgabe dabei vollständig. Beide
  Fehler sind behoben und getestet (`tests/test_treue.py`). Die gespeicherten 72 Antworten wurden mit
  `uv run python scripts/treue.py bewerten .lauf/treue/belege.json` neu eingeordnet, ohne zweiten Lauf.
  Die Datei direkt nach dem Lauf liegt als `.lauf/treue/belege-roh.json` daneben (nicht im Git);
  verglichen mit ihr haben sich nur die Felder `ergebnis`, `reste` und `erwartet` geändert, keine
  Ausgabe. Einen grünen Lauf mit der berichtigten Auswertung gibt es nur für die Probe mit der Attrappe.
- Sechs Wiederholungen je Zelle zeigen keine seltenen Abweichungen. Bei 72 von 72 liegt die
  Abweichungsrate mit 95 % Sicherheit unter etwa 4 % (Dreierregel: 3/72).

## Wiederholen

`uv run pytest -m modell tests/test_treue_modell_docker.py` (etwa zwölf Minuten, 72 Aufrufe von Claude
Code), Belege in `.lauf/treue/belege.json`, Tabelle mit
`uv run python scripts/treue.py tabelle .lauf/treue/belege.json`.
