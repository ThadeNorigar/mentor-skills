# 0001 Zwei Plugins aus einem Repo, gemeinsame Basis

**Status:** angenommen, 17.11.2026 (Adrian). Ergänzt 22.12.2026: drittes Plugin `mentor-skills-guardrails` mit derselben Basis (ADR 0017, mentor-skills-q62.1). Ergänzt 25.12.2026: viertes Plugin `mentor-skills-backoffice` mit derselben Basis (Spec `docs/specs/2026-12-16-backoffice.md`, mentor-skills-83b.4). Geändert 28.12.2026: Die Basis ist ein eigenes Plugin `mentor-skills-base` (mentor-skills-5zh, Nachtrag unten).

## Kontext

Neben dem Coaching-Kern wünscht Adrian Assistenz-Fähigkeiten: Mails, Datenanalyse,
Präsentationen, KI-Zugang (AWS/Azure), DSGVO-Check, Anonymisierung, Bild/Stimme/Video.
Ein einzelnes Plugin mit rund 35 Skills verwässert den Coach-Kern.

## Entscheidung

Ein Repo `mentor-skills`, drei Skill-Ordner `skills/base/`, `skills/assistant/`,
`skills/coach/`, daraus zwei Plugins: `mentor-skills-assistant` (Basis + Assistent) und
`mentor-skills-coach` (Basis + Coach).

Bauart (27.11.2026, Bead mentor-skills-h9m.1): Jedes Plugin hat einen eigenen Ordner
`plugins/<name>/` mit `.claude-plugin/plugin.json` (nm6.29: `"source": "./"` mit Skill-Liste
scheitert in claude.ai). Sein Ordner `skills/` enthielt bis 1fu nur Symlinks auf `skills/base/*` und
den eigenen Bereich (Entscheidung Adrian, 27.11.2026; bis 5zh, seitdem nur den eigenen Bereich). `scripts/check.py` prüfte, dass jeder
Basis-Skill in beiden Plugins liegt und jeder Eintrag ein Symlink ist (seit 5zh und 1fu: Nachträge unten;
heute liegen dort Kopien, geschrieben von `scripts/skripte_spiegeln.py`).

## Folgen

- Basis-Skills werden nur einmal gepflegt.
- Geprüft (nm6.3, 19.11.2026): Sind beide Plugins installiert, zeigt Claude Code einen
  Basis-Skill einmal, mit dem Präfix des ersten Plugins.
- Geprüft (h9m.1, 27.11.2026, Claude Code 2.1.319): Die Installation aus dem lokalen
  Marketplace kopiert den Symlink als echte Datei in den Plugin-Cache; ein Probe-Basis-Skill
  erscheint mit beiden Plugins einmal und springt an.
  **Widerlegt für GitHub (5zh, 27.12.2026, 2.1.319 und 2.1.322):** Das galt nur für den lokalen
  Ordner, aus dem Claude Code direkt liest. Von GitHub installiert, liest es die Kopien im Cache und
  zeigt jeden Basis-Skill einmal je Plugin. Beleg: `docs/research/2026-12-27-basis-skills-doppelt.md`.
- Geprüft (h9m.12, 04.12.2026, Adrian): Der Marketplace-Sync in claude.ai löst Symlinks auf.
  Ein Probe-Skill, der nur über einen Symlink im Plugin-Ordner lag, kam an, wurde geladen und
  antwortete mit Marker, genau wie die Kontrolle mit echter Datei.
- Geprüft (h9m.10, 04.12.2026, skills 1.10.1): `npx skills add` findet trotz Symlinks jeden der
  18 Skills genau einmal, abgesichert in `tests/test_verteilung.py`. Codex dagegen verwirft beim
  Plugin-Install die Symlinks; es installiert deshalb über `npx skills` (ADR 0002).

## Nachtrag 28.12.2026: Die Basis wird ein eigenes Plugin (5zh, Entscheidung Adrian)

- Die fünf Basis-Skills liegen nur noch im Plugin `mentor-skills-base`. Die vier Sets tragen keine
  Basis-Skills mehr, sondern `"dependencies": ["mentor-skills-base"]` in ihrer `plugin.json`. Claude
  Code installiert die Basis mit dem ersten Set mit und zeigt jeden Skill einmal, auch wenn der Cache
  Kopien statt Symlinks hält wie nach einer Installation von GitHub. Geprüft am 27.12. mit 2.1.322
  (Prototyp, Neuinstallation), am 28.12. mit 2.1.307 und 2.1.319 (Neuinstallation, Update, Deinstallation,
  über einen Git-Server wie GitHub). Der Test
  `tests/test_verteilung.py::test_claude_code_shows_each_skill_once_when_installed_from_github` baut den
  Cache mit Kopien nach und installiert nicht von GitHub.
- Kein Feld `version` in `marketplace.json` und `plugin.json`: Mit fester Nummer erkennt Claude Code
  kein Update, ohne zählt jeder Commit. `scripts/check.py` verbietet das Feld.
- Der Einstieg heißt in der Liste `mentor-skills-base:setup`; Texte schreiben weiter `/setup`.
- Codex, `npx skills` und die Skripte für OpenCode und Goose ändern sich nicht: Sie nehmen die Basis aus
  `plugins/mentor-skills-base` und den eigenen Bereich (`install/sets.mjs`).
- Offen: ob claude.ai und Claude Desktop die Abhängigkeit mitinstallieren (mentor-skills-5zh.3, Probe
  durch Adrian). Unter Windows ohne Symlink-Recht kommt kein Skill an, egal in welchem Plugin
  (mentor-skills-1fu, Nachtrag unten).

## Nachtrag 28.12.2026: Kopien statt Symlinks in den Plugins (1fu, Entscheidung Adrian)

- Unter Windows steht Git meist auf `core.symlinks=false`, auch mit Entwicklermodus (Klon auf Freya,
  28.12.). Jeder Symlink unter `plugins/*/skills/` kam als Textdatei mit dem Linkpfad an,
  `claude plugin install` meldete trotzdem Erfolg und brachte keinen Skill.
- Darum ist jeder Eintrag unter `plugins/<plugin>/skills/` ein echter Ordner, eine Kopie von
  `skills/<bereich>/<name>` samt Skript-Kopien. Gepflegt wird weiter nur `skills/`; die Kopien schreibt nur
  `scripts/skripte_spiegeln.py` (Tabelle `PLUGINS`, gleiches Muster wie die Skripte aus ydk), `check.py` meldet
  jede abweichende, fehlende oder überzählige Kopie und jeden Symlink unter `plugins/`.
- Preis: Das Repo trägt jeden Skill zweimal (rund 3,8 MB unter `plugins/`). `npx skills@1.10.1` findet trotzdem
  jeden Skill genau einmal (`tests/test_verteilung.py::test_npx_skills_lists_each_skill_once`), Claude Code
  ebenso, weil jeder Skill in genau einem Plugin liegt.
- Beleg im Test: `tests/test_verteilung.py::test_claude_code_brings_every_skill_from_a_windows_clone` baut einen
  Klon nach, in dem jeder Symlink eine Textdatei ist, und installiert alle Plugins daraus.
