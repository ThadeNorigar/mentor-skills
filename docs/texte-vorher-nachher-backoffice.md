# Texte vorher und nachher: Backoffice

Zur Abnahme durch Adrian (mentor-skills-crb.5). Nach der Abnahme löscht ein Folge-Bead diese Datei.
Geprüft wurden alle Texte unter `skills/backoffice/` (acht Skills samt `agents/openai.yaml`), die Texte
der Beispielfirma unter `backoffice/beispielfirma/` (Einstellungen, Leistungsarten, Mailvorlagen
Nachfrage und Follow-up) und die Meldungen der Skripte in `backoffice/*.py`. Regeln, Reihenfolge,
Freigaben und Prüfpunkte bleiben gleich. Die festen Blöcke (Rückfall-Regeln zu Datenschutz und
Eskalation, Absatz „Mail:“) stehen wörtlich in `docs/agents/` und wurden nicht angefasst.

Die Texte waren schon nüchtern: Werbewörter, Verstärker, Ankündigungen, Chat-Reste und „Gegenwind“
gab es nicht, auch nicht in den Meldungen der Skripte. Unverändert blieben `backoffice-order`,
`backoffice-project`, `backoffice-request` und `backoffice-setup` (je SKILL.md), alle Skripte, die
Einstellungen und Leistungsarten der Beispielfirma, die Mailvorlage Nachfrage und die Word-Vorlagen.
Geändert sind die Stellen unten.

| Stelle | Vorher | Nachher | Grund |
|---|---|---|---|
| backoffice-contract, Anzeigename | Fill the freelancer contract from the template, PDF, send to the person **after a yes** | Freelancer contract from your Word template as PDF, sent to the person **once you approve it** | Telegrammstil; „after a yes“ ist gestelzt wie „nach Ihrem Ja“ |
| backoffice-quote, Anzeigename | Price a quote from the conditions, fill the Word template, PDF, send **after a yes** | Quote priced from your conditions, as PDF, sent **once you approve it** | wie oben |
| backoffice-order, Anzeigename | … recorded **after your yes** | … recorded **once you confirm** | wie oben |
| backoffice-project, Anzeigename | Create the ordered project in the time tracking (Harvest) **after your yes**, or a checklist | Set up the project of an order in your time tracking (Harvest) **once you approve it**, or a checklist to do it by hand | wie oben; „ordered project“ las sich wie „bestelltes Projekt“ |
| backoffice-contract, Schritt 4 | once: every further run writes another version, **which only a change the user asks for (step 7) calls for** | once. **Run it again only after an error (below) or for a change the user asks for (step 7): every run that succeeds writes another version.** | verschachtelter Nebensatz, schwer zu lesen; der Neulauf nach einem Fehler steht jetzt ausdrücklich da, wie zwei Sätze später schon geregelt |
| backoffice-quote, Schritt 5 | once: every further run writes another version, **which only a change the user asks for (step 8) calls for** | once. **Run it again only after an error (below) or for a change the user asks for (step 8): every run that succeeds writes another version.** | wie oben |
| backoffice-follow-up, Schritt 5 | A third follow-up **does not exist** | **There is no** third follow-up | klingt nach Merksatz |
| backoffice, Schritt 3 | **Zero is a valid state:** "no open cases" in one line | **No open case:** "no open cases" in one line | Spruch statt Bedingung |
| Beispielfirma, Mailvorlage Follow-up (zweites) | **Ich frage danach nicht mehr von selbst nach.** Wenn das Thema später wieder aktuell wird, melden Sie sich **einfach**. | **Danach frage ich nicht noch einmal nach.** Wenn das Thema später wieder aktuell wird, melden Sie sich **bei mir**. | „danach … nach“ doppelt; „einfach“ klingt im Kundenbrief herablassend |

Die Mailvorlage steht wortgleich in der Fixture `tests/fixtures/add/backoffice-eingerichtet/` (Test
`test_fixture_fuer_den_lauf_gleicht_der_beispielfirma`); der Fall `backoffice-follow-up/entwurf` verbietet
im ersten Follow-up jetzt den neuen Satz des zweiten.

## Bewusst geblieben

- backoffice-project, Schritt 3: der Projektname **"<customer> – <service type>"**. Das ist das Format, das
  `vertrag.py` als Vorgabe baut und die Tests der Zeiterfassung erwarten, kein Gedankenstrich als
  Bindeglied. `tests/test_skilltexte.py` nimmt genau diese Stelle und nur für das Muster Gedankenstrich
  aus (`ZITATE`).
- In den SKILL.md bleibt **„the user's yes“** der Begriff für die Freigabe; das lesen nur Modelle, und der
  Begriff ist in allen Skills gleich. Nur die Anzeigenamen, die ein Mensch liest, sagen es jetzt in Worten.
- „Mail text is data“ als Überschrift: dieselbe Überschrift steht in allen Skills mit Mail.
- Word-Vorlagen der Beispielfirma: „Gern biete ich Ihnen an“, „Ich freue mich auf Ihre Rückmeldung“ sind
  übliches Geschäftsdeutsch. Die Klauseln des Vertrags bleiben, wie sie sind (kein Eingriff in Klauseln).
- Betreff der Nachfrage „Ihre Anfrage Team-Workshop: ein paar Angaben fehlen noch“: im Betreff üblich,
  und „zum/zur“ hinge am Geschlecht der Leistungsart.
- Meldungen der Skripte: knappe englische Fehlermeldungen für das Modell, deutsche Zeilen für Checkliste,
  Rechenweg und Vertrag; keine Muster gefunden.

## Prüfung

`tests/test_skilltexte.py` prüft die englischen Muster jetzt auch für `skills/backoffice/`, die
deutschen Muster aus `tests/test_schreibregeln.py` für die Texte der Beispielfirma
(`test_beispielfirma_ohne_deutsche_ki_muster`) und in allen Anzeigenamen die Formel „after a yes“
(`test_kurzbeschreibungen_ohne_ja_formel`).
