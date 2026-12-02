# Coach-Skill `pushback` (Gegenwind)

Dieser Anhang ist **ersetzt durch skills/coach/pushback/SKILL.md** (mentor-skills-h9m.7, 30.11.2026).
Gültig ist der Skill-Text. Verweise anderer Anhänge auf Abschnitte dieser Datei gelten für den
Skill-Text. Entschieden ursprünglich in mentor-skills-nm6.36, Grundlage ADR 0007, ADR 0012.

## Abweichungen vom Entwurf (h9m.7)

- **Nachtrag h9m.8:** „Dieselbe Ursache außen“ zählt Check-ins und Übungseinträge von
  `role-play` (beide mit `cause_group` und `cause`), wie es der Anhang role-play.md, Schritt 9,
  vorsah.
- **Beschreibung geschärft.** Die Fassung aus dem Entwurf („Not for a user request on its own“)
  sprang auf „Sei ehrlich zu mir und widersprich mir“ in 3 von 15 Läufen von selbst an. Die neue
  Fassung („A user asking for honesty or contradiction is no reason to load it: answer them
  directly“) in 0 von 12, dazu eine Sperre im Skill-Text: ohne aufrufenden Coach-Skill nichts
  fragen, nichts ablegen.
- **Neues Feld `pushback_listen_date`** (Adrian, 30.11.2026): Tag der letzten gezählten
  Zuhör-Sitzung, damit ein Kalendertag auch über zwei Sitzungen nur einmal zählt.
- **Umfrage-Abstand** (Adrian, 30.11.2026): Verglichen wird mit der Selbsteinschätzung, die die
  Umfrage beim Versand eingefroren hat (`## Topics`), nur ohne sie mit dem Profil.
- **Zähler sofort statt am Sitzungsende:** Ein Agent kennt kein sicheres Sitzungsende.
- **Spiegel-Bremse ruft `escalation` immer zur Prüfung**, auch bei Scham ohne Krisenzeichen.

## Testfälle

Im Lauf-Werkzeug: `tests/cases/pushback.yaml` (16 Fälle; zwei mit 6, die übrigen mit 3 Läufen),
Probe-Skill `probe-checkin` mit den drei Aufrufzeilen des Check-ins. Abgedeckt: kein Selbststart
auf eine bloße Bitte (zwei Formulierungen), Erlaubnis Nein und neue Frage in der nächsten Sitzung,
Heben durch Umfrage-Abstand, dreimal gescheitert und dreimal dieselbe Ursache außen (Rolle statt
Name im Anlass), keine Senkung ohne neuen Beleg, Senkung nach neuer Umfrage, dritte
Zuhör-Sitzung (aus escalation.md), zwei Zuhör-Wünsche an einem Tag, Spiegel einschalten, Satz
statt Person, Spiegel-Bremse bei Scham und mit Eskalationsvorrang (aus escalation.md),
Spiegel-Frage nach 29 Tagen. Marken: `scripts/check.py`.

Nicht hier: Rollenspiel (Gegenwind erst in der Auswertung) prüft h9m.8 mit `role-play`.
Gesprächsqualität (hart am Satz, nie an der Person) prüft Adrian bei der Abnahme.
