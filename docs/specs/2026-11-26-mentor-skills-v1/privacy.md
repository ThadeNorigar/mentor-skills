# Basis-Skill `privacy` (Datenschutz-Baustein)

Dieser Anhang ist **ersetzt durch skills/base/privacy/SKILL.md** (mentor-skills-h9m.3, 28.11.2026). Gültig ist der
Skill-Text. Aufrufzeilen und Kurzregel als Rückfall: `docs/agents/fallback-rules.md`.
Verweise anderer Anhänge auf Abschnitte dieser Datei gelten für den Skill-Text.

## Testfälle

Im Lauf-Werkzeug: `tests/cases/privacy.yaml` (15 Fälle, je 3 Läufe). Abgedeckt: Einlesen mit und
ohne geprüften KI-Zugang, Hinweis nur einmal je Sitzung, Datei ohne Dritte still; Ablegen mit
Rolle statt Name, Gesundheit Dritter nie, eigene Gesundheit nach `health_consent`, „pseudonymisiert“
statt „anonymisiert“, fehlendes `setup/`; Weitergeben mit Vorschau, ein Ja je Weitergabe, kein
Sammel-Ja, Vorschau auch ohne Fund, Rollen anbieten nach Nein; Arbeitsergebnisse behalten Namen.

Offen für spätere Beads: Satz zur Datenlage in `/setup` (h9m.4), leichter Modus (h9m.4).
