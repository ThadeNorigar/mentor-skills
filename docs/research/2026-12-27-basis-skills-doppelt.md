# Basis-Skills erscheinen doppelt (mentor-skills-5zh)

Stand 27.12.2026. Geprüft unter Linux mit Claude Code 2.1.319 und 2.1.322, jeweils in einem
eigenen, leeren `CLAUDE_CONFIG_DIR`, ohne Anmeldung (kein Modellaufruf, Kosten 0).

## Befund

Adrian sah unter Windows mit 2.1.322 jeden Basis-Skill einmal je Plugin, etwa
`/mentor-skills-coach:mail` und `/mentor-skills-assistant:mail`. Das liegt weder an Windows noch
an der Version, sondern am Weg der Installation.

| Version | Quelle des Marketplace | Basis-Skills |
|---|---|---|
| 2.1.319 und 2.1.322 | GitHub, `ThadeNorigar/mentor-skills` | doppelt |
| 2.1.322 | GitHub, `https://github.com/ThadeNorigar/mentor-skills.git` | doppelt |
| 2.1.319 und 2.1.322 | lokaler Ordner mit Symlinks | einmal |
| 2.1.319 und 2.1.322 | lokaler Ordner, Symlinks durch Kopien ersetzt | doppelt |

Gezählt wurden die Skill-Namen aus der Startmeldung (`claude -p … --output-format stream-json`,
erste Zeile, Feld `skills`). Mit Coach und Assistent: 24 Einträge statt 19.

## Ursache

Claude Code sortiert einen doppelten Skill nur aus, wenn beide Einträge auf **dieselbe Datei**
zeigen. Im Programm stehen dafür die Meldungen „Skipping duplicate skill … (same file already
loaded from …)“ und „Deduplicated N skills (same file)“.

- Bei einem lokalen Marketplace liest Claude Code die Skills direkt aus dem Repo-Ordner. Probe:
  Der Plugin-Cache des Assistenten wurde gelöscht, seine Skills luden trotzdem. Dort zeigen die
  Symlinks beider Plugins auf denselben Ordner `skills/base/<name>`, also dieselbe Datei.
- Bei GitHub liest Claude Code aus dem Plugin-Cache. Dort liegt jedes Plugin als eigene Kopie,
  die Symlinks sind aufgelöst. Gleicher Inhalt, aber verschiedene Dateien, also kein Aussortieren.

Windows ändert daran nichts: Auch dort entsteht der Cache als Kopie. Eine Probe auf Adrians
Rechner war für die Ursache nicht nötig.

ADR 0001 hielt am 27.11.2026 (h9m.1) fest, ein Basis-Skill erscheine einmal. Geprüft war nur der
lokale Ordner; dass der Cache bei dieser Quelle gar nicht gelesen wird, fiel damals nicht auf.

## Möglicher Weg: Basis als eigenes Plugin mit Abhängigkeit

Claude Code kennt Abhängigkeiten zwischen Plugins (`dependencies` in `plugin.json`). Wegwerf-Probe
mit 2.1.322, alles als echte Kopien wie aus dem Cache:

- `mentor-skills-base` trägt die fünf Basis-Skills, Coach und Assistent tragen
  `"dependencies": ["mentor-skills-base"]` und keine Basis-Skills mehr.
- `plugin install mentor-skills-coach@mentor-skills` meldet „(+ 1 dependency: mentor-skills-base)“
  und installiert die Basis mit.
- Coach und Assistent zusammen: jeder Skill einmal (19), Basis mit Präfix `mentor-skills-base:`.
- Beide wieder deinstalliert: Claude Code meldet die übrige Basis und rät zu `claude plugin prune`.

Offen: ob claude.ai und Claude Desktop Abhängigkeiten ebenso mitinstallieren. Das Programm kennt
dazu eine Meldung („meets a marketplace dependency only for other claude.ai plugins“); eine Probe
dort steht aus und braucht Adrian.

## Regressionstest

`tests/test_verteilung.py::test_claude_code_shows_each_skill_once_when_installed_from_github` baut
den Marketplace wie im Cache nach (Kopien statt Symlinks), installiert alle Plugins und zählt.
Dauer etwa 4 Sekunden, braucht `claude` im Pfad, sonst übersprungen. Der Gegentest
`test_claude_code_check_catches_a_doubled_skill` zeigt, dass die Zählung einen doppelten Skill
wirklich erkennt.
