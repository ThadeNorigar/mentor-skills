# 0011 Skills springen von selbst an, je Bereich ein Einstieg

**Status:** angenommen, 21.11.2026 (Adrian), Ticket mentor-skills-nm6.2; ergänzt um die Einstiege `/guardrails`
(22.12.2026, mentor-skills-q62.1) und `/backoffice` (25.12.2026, mentor-skills-83b.1)

## Kontext

Der Katalog-Entwurf sah fast nur vom Nutzer aufgerufene Skills vor (`/standort`, `/daten`,
`/praesentation` …), etwa 30 Befehle. Führungskräfte merken sich keine Befehlsliste. Sie schreiben
oder sagen, was sie brauchen („Werte mir diese Tabelle aus“).

## Entscheidung

- Skills springen von selbst an, sobald der Nutzer per Text oder Sprache eine passende Aufgabe nennt.
- Gezielt aufrufbar sind nur drei **Einstiege**: `/setup`, `/assistent`, `/coach`. Jedes weitere
  Plugin bringt genau einen eigenen dazu (`/guardrails`, `/backoffice`, siehe unten).
- Das Skillset hat zwei Bereiche, **Assistent** und **Coach**. Der Weg eines neuen Nutzers beginnt
  beim Assistenten (Arbeitsalltag erleichtern), Coaching folgt.
- Passt ein Satz zu beiden Bereichen („Morgen habe ich ein schwieriges Gespräch“), fragt der Agent
  kurz nach: vorbereiten oder üben. Beides übernimmt `role-play`: auf Wunsch zuerst ein kurzer
  Gesprächsleitfaden, dann das Spiel (ergänzt 26.11.2026, mentor-skills-nm6.35).
- Vierter Einstieg ist `/guardrails` im eigenen Plugin `mentor-skills-guardrails` (Leitplanken):
  Die Führungskraft sieht dort den Stand ihres Regelpakets und den nächsten Schritt; `team-rules`,
  `model-register`, `rollout` und `audit` springen dahinter von selbst an (ergänzt 22.12.2026,
  mentor-skills-q62.1, ADR 0017).
- Fünfter Einstieg ist `/backoffice` im eigenen Plugin `mentor-skills-backoffice` (Backoffice für
  kleine Beratungen): Ohne Auftrag zeigt er den Stand der Vorgänge, mit Auftrag arbeitet er ihn ab.
  Anfrage, Klärung, Angebot, Follow-up, Auftragsbestätigung, Zeiterfassung und Vertrag springen
  dahinter von selbst an; Befehle je Schritt gibt es nicht (ergänzt 25.12.2026, mentor-skills-83b.1,
  Spec `docs/specs/2026-12-16-backoffice.md`).
- Der Wegweiser `/ask-mentor` aus ADR 0008 entfällt als eigener Einstieg; `/assistent` und `/coach`
  übernehmen seine Rolle in ihrem Bereich.

## Folgen

- Die Beschreibung (`description`) jedes Skills entscheidet, ob er anspringt. Sie wird zum
  wichtigsten Text eines Skills und muss in Claude Code, Codex und OpenCode getestet werden.
- Abschaltfelder für den Selbststart (ADR 0002, nm6.3) brauchen nur noch Skills, die nie von selbst
  anspringen dürfen.
- Wie fein die Skills hinter den Einstiegen geschnitten werden, klärt eine Recherche.
