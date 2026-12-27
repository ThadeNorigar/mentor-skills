# Texte vorher und nachher: Assistent

Zur Abnahme durch Adrian (mentor-skills-crb.3). Nach der Abnahme löscht ein Folge-Bead diese Datei.
Geprüft wurden alle Texte unter `skills/assistant/` (sieben Skills, Hilfsdateien, Anzeigenamen in
`agents/openai.yaml`, sichtbare Texte der Vorlagen für Board und Dashboard). Regeln, Reihenfolge,
Freigaben und Prüfpunkte bleiben gleich. Die festen Blöcke (Rückfall-Regeln zu Datenschutz und
Eskalation, Absatz „Mail:“) stehen wörtlich in `docs/agents/` und wurden nicht angefasst.

Die Texte waren schon nüchtern: kein Gedankenstrich als Bindeglied, keine Werbewörter, keine
Ankündigungen, kein „Gegenwind“. Geändert sind nur die Stellen unten. Bewusst geblieben sind
Gegensätze, die Inhalt sind: „a link, not proof of a cause“ (data), „Handy is an example, not a
recommendation“ (talk-to-ai), „coaching, not tasks“ (tasks).

| Skill | Vorher | Nachher | Grund |
|---|---|---|---|
| assistant | say **honestly** that version 1 has no skill for it | say that version 1 has no skill for it | Verstärker ohne Inhalt |
| talk-to-ai | ## 4. **Mirror** | ## 4. **Name the gaps** | Kunstwort; „Mirror“ ist im Coach ein eigener Begriff (ADR 0012) |
| talk-to-ai | Show that following up is normal, **not a failure** of the first request. | Tell the user that a follow-up is a normal step and says nothing against the first request. | „not X“-Gegensatz, den niemand behauptet hat |
| tasks | **Heal:** every card records … | **Dragged cards:** every card records … | Kunstwort, die Überschrift sagt jetzt, worum es geht |
| tasks | **Healing** and archiving are written only together … | **These corrections** and the archiving are written only together … | wie oben |
| tasks | blocked is a warning, **not a place** | `#blocked` only adds a warning | Spruch mit Gegensatz |
| tasks | `board.md` (**the only truth**) | `board.md` (**the file that counts**) | überhöhte Bedeutung |
| tasks, Anzeigename | Your Kanban board, **worked by talking** | Your Kanban board, **kept up to date in conversation** | „worked by talking“ ist schief |
| minutes | **A wrong owner on a task costs more than a gap.** | **Never guess an owner: a gap is easier to fix than a task sent to the wrong person.** | Merksatz statt Anweisung mit Grund |

## Board-Ansicht (`tasks/assets/board-template.html`)

Was auf jeder Karte steht, Beispiel Deutsch:

| Vorher | Nachher |
|---|---|
| Nur lesen. Ändern im Gespräch mit dem Agenten. | Nur zum Ansehen. Ändern Sie das Board im Gespräch mit dem Agenten. |
| Besitzer: Kim Muster | zuständig: Kim Muster |
| 3 T hier | seit 3 Tagen hier (1 Tag, heute) |
| Alter 20 T | vor 20 Tagen angelegt (1 Tag, heute) |

Englisch: „3 d here“ wird „here for 3 days“ (1 day, „here since today“), „age 20 d“ wird „added
20 days ago“ („added today“). „T“ und „d“ waren mehrdeutig, „Besitzer“ einer Aufgabe sagt im Büro
niemand. Im Browser geprüft, beide Sprachen.

## Prüfung

`tests/test_skilltexte.py` hält die Muster für `skills/assistant/` fest (Werbe- und KI-Wörter,
Verstärker, überhöhte Bedeutung, Gedankenstrich, Ankündigungen, Chat-Reste, Kunstwörter) und die
Texte der Board-Ansicht. Die anderen Bereiche nehmen ihre Kinder des Epics dazu.
