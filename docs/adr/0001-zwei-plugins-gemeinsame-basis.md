# 0001 Zwei Plugins aus einem Repo, gemeinsame Basis

**Status:** angenommen, 17.11.2026 (Adrian)

## Kontext

Neben dem Coaching-Kern wünscht Adrian Assistenz-Fähigkeiten: Mails, Datenanalyse,
Präsentationen, KI-Zugang (AWS/Azure), DSGVO-Check, Anonymisierung, Bild/Stimme/Video.
Ein einzelnes Plugin mit rund 35 Skills verwässert den Coach-Kern.

## Entscheidung

Ein Repo `mentor-skills`, drei Skill-Ordner `skills/basis/`, `skills/coach/`,
`skills/assistent/`, daraus zwei Plugins: `mentor-skills-coach` (Basis + Coach) und
`mentor-skills-assistent` (Basis + Assistent). Die Plugin-Manifeste listen Skill-Pfade
einzeln, ein Basis-Skill steht also in beiden Manifesten.

## Folgen

- Basis-Skills werden nur einmal gepflegt.
- Annahme, ungeprüft (Confidence 70 %): Ein Skill-Pfad darf in zwei Plugin-Manifesten
  stehen, ohne dass Agenten ihn doppelt laden, wenn beide installiert sind. Im Prototyp prüfen.
