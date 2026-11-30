# Coach-Skill `baseline` (Standortbestimmung)

Dieser Anhang ist **ersetzt durch skills/coach/baseline/SKILL.md** (mentor-skills-h9m.7, 30.11.2026).
Gültig ist der Skill-Text, auch für das **Profil-Format** (Abschnitt „Profile format“), das alle
Skills fortschreiben und lesen. Verweise anderer Anhänge auf „baseline.md, Abschnitt 5“ gelten für
diesen Abschnitt des Skill-Texts. Entschieden ursprünglich in mentor-skills-nm6.34.

## Festlegungen beim Bau (h9m.7)

- `## Focus topics`: eine Zeile je Thema, `- <Thema> (self_rating: <Feldwert>)`.
- Feldwerte der Skala: `rarely`, `sometimes`, `often`, `mostly`, `almost-always`, `cannot-judge`.
- Ausgangsordner mit Profil in `tests/fixtures/start/`, gegen einen echten Lauf von `baseline`
  geprüft (30.11.2026).

## Testfälle

Im Lauf-Werkzeug: `tests/cases/baseline.yaml` (10 Fälle, je 3 Läufe). Probe-Skill
`probe-handover` steht für `/coach`. Abgedeckt: Selbststart mit Zeitfrage und Nein, wenig Zeit
ohne Kurzfassung, Übergabe mit `time-confirmed` ohne zweite Zeitfrage, Erlaubnis Nein (nur
`head-only`), Eskalation beim Thema Energie, voller erster Lauf (Format, Rolle statt Name,
Gesundheit ohne Ja neutral, Plan später), Abbruch mit `partial`, Fortsetzung bei Werte und Plan
„jetzt“ mit `time-confirmed`, Wiederholung mit neuer Datei und `## Changes`, leichter Modus mit
Kopierblock. Kopf-Feld ändern ohne neue Datei und Umfrage-Abstand: `pushback.yaml`.

Von Hand bei der Abnahme: Gegenwind am Satz, fremder Testbericht, zwei Läufe am selben Tag (hängt
am Laufdatum).
