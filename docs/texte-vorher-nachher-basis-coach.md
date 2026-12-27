# Texte vorher und nachher: Basis und Coach

Zur Abnahme durch Adrian (mentor-skills-crb.2). Nach der Abnahme löscht ein Folge-Bead diese Datei.
Geprüft wurden alle Texte unter `skills/base/` (setup samt Katalog, ai-access samt Hilfsdateien,
privacy samt Hilfsdateien, escalation, mail samt Werkzeugdateien) und `skills/coach/` (coach,
baseline, check-in, development-plan, pushback, role-play, stakeholder-survey), dazu die Anzeigenamen
in `agents/openai.yaml`. Regeln, Reihenfolge, Freigaben und Prüfpunkte bleiben gleich. Die festen
Blöcke (Rückfall-Regeln zu Datenschutz und Eskalation) stehen wörtlich in `docs/agents/` und wurden
nicht angefasst.

Die Texte waren schon nüchtern: Werbewörter, Ankündigungen, Chat-Reste und „Gegenwind“ gab es nicht.
Geändert sind die Stellen unten. Unverändert blieben `skills/base/setup`, `ai-access`, `privacy` und
`mail`: Dort fand weder der Test noch das Lesen eine Floskel; die Texte sind Anweisungen mit Feldern
und Werten. Bewusst geblieben sind Gegensätze, die Inhalt sind: „The counterpart is the user's
assumption, not the real person“ (role-play), „not a validated instrument, not a full 360-degree
review“ (stakeholder-survey), „never a business target, never a trait“ (development-plan). „just say `/coach`“ in Mustersätzen
an den Nutzer bleibt: So sagt man es im Büro, anders als „simply“ in einer Regel. Ebenso die
deutschen Zeilen „Paket geprüft: …“ und „Fremder Blick (…)“: Andere Skills lesen die erste als Format,
die zweite folgt dem Glossar („den fremden Blick holen“).

| Skill | Vorher | Nachher | Grund |
|---|---|---|---|
| baseline | Who gives you **honest contradiction**? | Who **openly disagrees with you**? | „honest“ als Verstärker; gemeint ist Widerspruch |
| baseline, Profilformat | who **contradicts honestly** (role) | who **openly disagrees with the user** (role) | wie oben |
| stakeholder-survey | **Name anonymity honestly**, one sentence per channel | **Say plainly how anonymous the answers are**, one sentence per channel | Verstärker, „Name anonymity“ ist schief |
| stakeholder-survey | When the answers are in, just say '**Here are the answers to my survey**' and paste them. | When the answers are in, **paste them with a line such as 'my survey answers'**. | Ankündigungsformel als Mustersatz für den Nutzer |
| stakeholder-survey, Beschreibung | how people around them see them **- team, peers, boss, board -** or wants … | how people around them see them **(team, peers, boss, board)**, or wants … | Bindestrich als Gedankenstrich |
| development-plan, Kopierblock | Ziel 1: <behaviour> **–** Wochenfrage: <question> | Ziel 1: <behaviour>**,** Wochenfrage: <question> | Gedankenstrich als Bindeglied in einer deutschen Zeile |
| escalation | the calling task **simply** goes on | the calling task goes on | Füllwort |
| pushback | The assistant **stays fully at your service**: slides, documents, minutes. | **You can still use the assistant for** slides, documents and minutes. | Dienerfloskel; im Büro sagt man, was weiter geht |
| role-play | Then I won't rehearse with you. The assistant **stays fully at your service**: slides, documents, minutes. | Then I won't rehearse with you. **You can still use the assistant for** slides, documents and minutes. | wie oben |
| coach | name the assistant … as what **stays fully usable** | name the assistant … as what **the user can still use** | Verstärker, gleiche Stelle wie bei pushback |
| check-in | baseline (in German: **Standort**) | baseline (in German: **Standortbestimmung**) | Glossarbegriff; „Standort“ allein ist doppeldeutig (Ort der Firma) |
| role-play | baseline (in German: **Standort**) | baseline (in German: **Standortbestimmung**) | wie oben |

## Glossar

| Vorher | Nachher | Grund |
|---|---|---|
| Karte: Titel, **Besitzer**, Termin, … | Karte: Titel, **zuständige Person**, Termin, … | wie die Board-Ansicht seit crb.3 |

## Prüfung

`tests/test_skilltexte.py` prüft die Muster jetzt auch für `skills/base/` und `skills/coach/`, dazu
neu den Glossareintrag der Karte. Die Testfälle in `tests/cases/` erwarten „Standort“ als Teilwort
und bleiben gültig.
