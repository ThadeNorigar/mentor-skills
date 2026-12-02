# Coach-Skill `check-in` (wöchentliche Kurzsitzung mit Wochenexperiment)

Dieser Anhang ist **ersetzt durch skills/coach/check-in/SKILL.md** (mentor-skills-h9m.8, 02.12.2026).
Gültig ist der Skill-Text. Verweise anderer Anhänge auf Abschnitte dieser Datei (etwa die gemeinsame
Skala oder die Zählregeln) gelten für den Skill-Text. Entschieden ursprünglich in mentor-skills-nm6.35,
Grundlage ADR 0003, ADR 0007, ADR 0011, ADR 0012.

## Abweichungen vom Entwurf (h9m.8)

- **Nachfrage nach Stufe 2 über `escalation`.** Der Entwurf ließ den Check-in selbst fragen (Schritt 5).
  Der Skill nutzt die Wiedereinstiegs-Zeile aus `docs/agents/fallback-rules.md` (h9m.3), wie
  `baseline` und `development-plan`: `escalation` fragt einmal, der Check-in setzt danach
  `status: closed`. So gibt es die Nachfrage nur in einer Fassung. Beleg: Fall `verweis-nachfrage`.
- **Kalendervorlage im Skill-Text.** Der Entwurf verwies auf das Format in development-plan.md. Ein
  Skill erreicht die Datei eines anderen Skills beim Nutzer nicht sicher, deshalb steht die Vorlage
  im Check-in selbst (`PRODID:-//mentor-skills//check-in//EN`, `UNTIL` = erster Termin plus 84 Tage).
  Ändert sich das Format, sind beide Skills nachzuziehen.

## Testfälle

Im Lauf-Werkzeug: `tests/cases/check-in.yaml` (9 Fälle, je 3 Läufe). Abgedeckt: Selbststart auf einen
Wochenrückblick mit Startfrage und Nein; voller Check-in mit drei Check-ins (Stichwort „Liefertermine“
wörtlich übernommen, dritte Ursache außen hebt die Stufe, Wochenfrage, Gegenwind gegen einen Versuch
für andere, Plan und Termin unberührt); ohne Plan die `.ics` mit Ende 12 Wochen nach dem ersten Termin
(Abnahmekriterium); ohne Profil (Standort angeboten, `profile: none`); Lücke (`result: gap`); dritter
Fehlschlag (Felder für `pushback`, neue `experiment_id` beim Ersetzen); Nachfrage nach Verweis;
Krisenzeichen im Check-in; leichter Modus mit Kopierzeile. Ausgangsordner `drei-check-ins`, `luecke`.
Marken: `scripts/check.py`.

Nicht hier, von Hand bei der Abnahme: Import der `.ics`, Profil fortschreiben nach Bestätigung,
Anknüpfen an Rollenspiel und offene Umfrage, Spiegel-Frage (misst `pushback.yaml` mit
`probe-checkin`), abgelaufene Serie ohne Plan, Gesprächsqualität.
