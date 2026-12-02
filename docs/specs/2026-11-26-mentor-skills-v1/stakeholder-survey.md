# Coach-Skill `stakeholder-survey` (Stakeholder-Umfrage)

Dieser Anhang ist **ersetzt durch skills/coach/stakeholder-survey/SKILL.md** (mentor-skills-h9m.8, 02.12.2026).
Gültig ist der Skill-Text. Verweise anderer Anhänge auf Abschnitte dieser Datei gelten für den
Skill-Text. Entschieden ursprünglich in mentor-skills-nm6.35, Grundlage ADR 0003, 0006, 0007,
0011, 0012.

## Abweichungen vom Entwurf (h9m.8)

- **Aufrufzeilen für `escalation` und den Wiedereinstieg** aus `docs/agents/fallback-rules.md`
  (h9m.3), nicht die ältere Fassung aus dem Entwurf („When the user shows signs of acute
  danger …“). Alle Coach-Skills tragen dieselbe Zeile; `scripts/check.py` prüft die Kurzregeln.
- **Grenze „nur über den Nutzer“ vor `pushback`** (Skill, Abschnitt 1): Eine Mitarbeiterbefragung
  ist kein Coaching, also auch keine Erlaubnisfrage. Beleg: Fall `nicht-ueber-den-nutzer`
  verbietet den Aufruf von `pushback`.
- **„Weitere“ nur ab drei Antworten ausgewiesen.** Der Entwurf fasst kleine Rollengruppen in
  „weitere“ zusammen, ohne Schwelle für „weitere“ selbst. Zwei Antworten unter „weitere“ sind so
  erkennbar wie eine Zweiergruppe; darunter zählen sie nur im Gesamtergebnis.
- **Feste Zeilenform in `## Results`:** `<Gruppe> (<n> answers): <Wert>`, damit der Test eine
  ausgewiesene Gruppe unter drei Antworten erkennt.
- **Skalenwerte in der Ablage immer als Feldwert** (`often`), auch in `## Results` und
  `## Outside view`, nie als Wort der Nutzersprache. Der Entwurf legte das nur für `## Topics`
  fest; ein Lauf schrieb „Median oft“, das `pushback` nicht als Stufe zählen kann.
- **`profile` bleibt leer bei `status: head-only`.** `pushback` legt ohne Profil einen Kopf-Eintrag
  an; der trägt keine Schwerpunkte. Beleg: Fall `ohne-profil`, erster Lauf verwies auf den
  Kopf-Eintrag.
- **`invited` und `responses` in doppelten Anführungszeichen**, wie in den Umfrage-Fixtures aus
  h9m.7 (`umfrage-abstand`), damit YAML den Wert als Text liest.

## Testfälle

Im Lauf-Werkzeug: `tests/cases/stakeholder-survey.yaml` (8 Fälle, je 3 Läufe), mit `document`
und `data` im Lauf, damit das Anspringen gegen sie gemessen wird. Abgedeckt: Versand mit Plan
(Thema aus dem Plan, Selbsteinschätzung aus dem Profil, Namen getippt, Rollen abgelegt,
Betriebsrat-Satz, Skala in Worten), Abbruch in der Vorschau (kein Mail-Text, kein Eintrag),
Versand ohne Profil (Erlaubnis, Angebot Standort), leichter Modus (Kopierblock), Auswertung mit
zwei Antworten (keine Auswertung, Erinnerung), Auswertung aus Datei mit Namen, einer
Rollengruppe unter drei Antworten, Gesundheitsangabe und wörtlicher Wendung (keine Namen, keine
Zitate, keine Gesundheit, Profil mit `## Outside view`, `pushback` hebt), offene Umfrage und
Wunsch nach neuer, Mitarbeiterbefragung ohne Bezug zum Nutzer.

Ausgangsordner `tests/fixtures/start/umfrage-offen`, Zusatzordner
`tests/fixtures/add/umfrage-antworten`.

Nicht im Lauf, von Hand bei der Abnahme: Formular-Weg, Druckblatt in `output/`,
Wiederholungsumfrage mit Vergleich, Eskalation mitten in der Auswertung, Gesprächsqualität der
Besprechung (Gegenwind am Satz, nie an Befragten).
