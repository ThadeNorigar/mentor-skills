# Entwurf: Skill-Katalog

Die Liste aller angedachten Skills mit Erklärung und Stand für Version 1 steht seit 21.11.2026 in
`docs/entwurf/skill-uebersicht.html` (Ticket mentor-skills-nm6.2). Die frühere Tabelle hier ist
damit abgelöst; die Matt-Vorbilder je Skill stehen in der Git-Geschichte dieser Datei (Stand 17.11.2026).

Grundregel seit ADR 0011: Skills springen von selbst an, gezielt aufrufbar sind nur `/setup`,
`/assistent`, `/coach`.

## Darstellung

Adrian will den Entwurf als **interaktive Landkarte** wie
`docs/vorbild/matt-skills-anleitung.html` (Landkarte, Phasengrenzen, Kontext, Katalog),
lokal als HTML unter `docs/`. Entsteht nach `/to-spec`.

**Form entschieden (19.11.2026, Ticket mentor-skills-nm6.1):** Streckennetz mit Wegweiser als
Einstieg. Oben „Was steht an?“ mit dem empfohlenen Weg je Lage, darunter der U-Bahn-Plan:
Hauptstrecke `/setup` bis `/retro`, Schleifen für Woche und Quartal, Auffahrten für Anlässe,
Werkzeuge bei Bedarf, Basis- und Assistent-Linie; Modell-Skills als „fährt überall mit“.
Prototyp auf dem Wegwerf-Branch `prototype/landkarte` (`docs/entwurf/prototyp-landkarte.html`).
Seit ADR 0011 beginnt die Strecke beim Assistenten; „Was steht an?“ übernehmen die Einstiege
`/assistent` und `/coach`.
