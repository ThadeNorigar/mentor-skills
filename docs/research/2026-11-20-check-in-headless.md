# Ergebnis: Basis-Skill in zwei Plugins, headless auf Asgard

Prüfung zu mentor-skills-nm6.3 am 19.11.2026, ohne Adrian, mit dem Probe-Skill
`skills/basis/check-in` (Stand Commit 2d462db).

## Aufbau

- **Claude Code 2.1.319**: Marketplace aus diesem Ordner, beide Plugins
  (`mentor-skills-coach`, `mentor-skills-assistent`) installiert, beide führen
  `./skills/basis/check-in`. Läufe mit `claude -p --output-format stream-json`.
- **OpenCode 1.19.6**: kostenloses Modell `opencode/big-pickle` (Mistral-Schlüssel
  nicht nötig, geprüft wird der Agent, nicht das Modell). Skill-Liste mit
  `opencode debug skill`, Läufe mit `opencode run`.

## Befunde

| Frage | Claude Code | OpenCode |
| --- | --- | --- |
| Basis-Skill doppelt bei zwei Plugins? | Nein. Ein Eintrag, Präfix des ersten Plugins (`mentor-skills-coach:check-in`). Der Name des zweiten Plugins (`mentor-skills-assistent:check-in`) läuft dann ins Leere. Ist nur das Assistent-Plugin aktiv, heißt er `mentor-skills-assistent:check-in`. | Liest keine Claude-Plugins. Liegt der Skill in `.opencode/skills` und `.claude/skills`, erscheint er einmal (die Kopie aus `.claude/skills` gewinnt). |
| Aufruf ohne Präfix `/check-in` | Läuft, Skill startet mit Schritt 1 (sucht `mentor/storage.md`). | `--command check-in` läuft. |
| `disable-model-invocation: true` | Wirkt: Das Modell sieht den Skill nicht und startet ihn bei „Ich möchte meinen wöchentlichen Check-in machen.“ nicht. | **Wirkt nicht**: Modell sieht den Skill und startet ihn bei derselben Bitte selbst. Das Feld kommt im Programm nicht vor. |
| Ersatz in OpenCode | – | `opencode.json` mit `"permission": {"skill": {"check-in": "deny"}}`: Modell sieht den Skill nicht mehr, `--command check-in` läuft weiter. |
| Skill-Inhalt portabel? | Ja. | Ja: anderes Modell, fragt auf Deutsch eine Frage nach der anderen, Ablage im Arbeitsordner. |

Nicht geprüft: Verhalten der OpenWork-Oberfläche (folgt in mentor-skills-9ta), Mistral-Modelle.

## Nachtrag 20.11.2026: Codex CLI 0.171.0

Skill in `.agents/skills/check-in`, Anmeldung mit ChatGPT-Konto, `codex exec`.

| Fall | Ergebnis |
| --- | --- |
| Mit `agents/openai.yaml` (`allow_implicit_invocation: false`) | Modell sieht den Skill nicht. Auf „Ich möchte meinen wöchentlichen Check-in machen.“ stellt es eigene Fragen („Was lief gut?“), der Skill bleibt zu. |
| Nur `disable-model-invocation: true` im Kopf, ohne `openai.yaml` | **Wirkt nicht**: Modell sieht den Skill, liest `SKILL.md` und startet ihn selbst. |
| Gezielt mit `$check-in` | Skill läuft trotz Sperre: sucht das Journal, fragt zuerst nach der Absicht der Woche. |

Codex braucht also beide Felder, wie geplant. Die Sandbox von Codex startet auf Asgard
nicht (Ubuntu sperrt Namensräume für normale Nutzer per AppArmor, `bwrap` scheitert);
die Läufe mit Dateizugriff liefen deshalb im Wegwerf-Ordner ohne Sandbox. Für das
Skill-Verhalten spielt das keine Rolle.

## Folgen

- Der Basis-Ordner bleibt in beiden Plugins, kein drittes Plugin.
- Doku und Skills nennen Skills immer ohne Präfix (`/check-in`), nie mit Plugin-Namen.
- Installation für OpenCode/OpenWork schreibt die `deny`-Zeilen für alle vom Nutzer
  aufgerufenen Skills in `opencode.json`.
