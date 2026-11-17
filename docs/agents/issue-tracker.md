# Issue tracker: Beads

Aufgaben dieses Repos liegen in **Beads** (`bd`), lokal in Dolt unter `.beads/`. Präfix: `mentor-skills-`.

## Konventionen

- Eine Aufgabe ist ein Bead (`bd create`). Größere Vorhaben sind ein Epic mit Kind-Beads (`--parent`).
- Eine Spec liegt als Markdown unter `docs/specs/<datum>-<thema>.md` und wird am Bead per `--spec-id` verlinkt.
- Triage-Zustand steht als Label am Bead (siehe `triage-labels.md`).
- Kommentare und Verlauf: `bd update <id> --append-notes "…"`.
- Abgleich: `bd dolt push` nach dem Commit (Profil Team-maintainer, siehe `CLAUDE.md`).

## Wenn ein Skill sagt „im Tracker veröffentlichen“

`bd create "<Titel>" --body-file <datei> [-l <labels>] [--parent <id>] [--deps blocked-by:<id>]`

## Wenn ein Skill sagt „Ticket holen“

`bd show <id>`. Der Nutzer nennt meist die ID oder den Titel; sonst `bd list` / `bd ready`.

## Wayfinding operations

Für `/wayfinder`. Die **Karte** ist ein Epic, ihre Tickets sind Kind-Beads.

- **Karte**: Epic mit Label `wayfinder:map`, `bd create "<Titel>" -t epic -l wayfinder:map --body-file <datei>`. Der Body enthält Destination / Notes / Decisions so far / Fog.
- **Kind-Ticket**: `bd create "<Frage>" --parent <karten-id> -l wayfinder:<typ>` mit Typ `research`, `prototype`, `grilling` oder `task`. Die Frage steht im Body.
- **Blocking**: `--deps blocked-by:<id>` beim Anlegen, später `bd dep add <id> <blocker-id>`.
- **Frontier**: `bd ready --parent <karten-id>`, offene, unblockierte, nicht beanspruchte Kinder; das älteste zuerst.
- **Claim**: `bd update <id> --claim` vor jeder Arbeit.
- **Resolve**: Antwort per `bd update <id> --append-notes "## Answer …"`, dann `bd close <id>`, dann einen Zeiger (Kernaussage + Bead-Titel) unter „Decisions so far“ im Body der Karte ergänzen (`bd update <karten-id> --body-file <datei>`).
