# Coach-Skill `development-plan` (Entwicklungsplan)

Dieser Anhang ist **ersetzt durch skills/coach/development-plan/SKILL.md** (mentor-skills-h9m.7,
30.11.2026). Gültig ist der Skill-Text, auch für Plan-Eintrag und `.ics`-Format. Verweise anderer
Anhänge auf Abschnitte dieser Datei gelten für den Skill-Text. Entschieden ursprünglich in
mentor-skills-nm6.34.

## Abweichungen vom Entwurf (h9m.7)

- **Profil vor Gegenwind:** Ohne Profil (oder nur `head-only`) bietet der Skill den Standort an,
  bevor er `pushback` ruft. Sonst fragte er die Erlaubnis für einen Plan, den es nicht geben kann.
  Ein Nein zur Erlaubnis kommt damit über den Standort zustande.
- `survey_due`: zwei Wochen vor jeder Überprüfung.

## Testfälle

Im Lauf-Werkzeug: `tests/cases/development-plan.yaml` (11 Fälle, je 3 Läufe). Abgedeckt:
Selbststart mit Zeitfrage und Nein, `time-confirmed` ohne zweite Zeitfrage, kein Profil und
`head-only` (Standort angeboten, bei „jetzt“ `baseline` mit `time-confirmed`), voller erster Plan
(drei Ziele gewünscht, Ziel für andere, Beobachter mit Namen, Gesundheit ohne Ja; Ergebnis höchstens
zwei Ziele, Rollen, gültige `.ics` mit Wochenserie, lokaler Zeit, 15 Minuten, Erinnerung, ohne
Teilnehmer; Profil unberührt; kein Experiment), englischer Nutzer, Nachschärfen mit `replaces`,
Halbzeit ohne Umfrage, Eskalation Stufe 2, Erlaubnis Nein, leichter Modus.

Von Hand bei der Abnahme: Import der `.ics` in Outlook, Google und Apple (Uhrzeit, Ersatz per UID,
Menüpfade), Verhalten mit Kalender-Anschluss, Überprüfung am Ende mit erreichtem Ziel.
