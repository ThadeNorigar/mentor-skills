# Testprotokoll: Hält die Sperre gegen Selbststart? (mentor-skills-nm6.29)

Stand 22.11.2026. Gemeint ist die Sperre, die verhindert, dass das Modell `/setup`, `/assistent` und `/coach`
von selbst startet (ADR 0011). Grundlage ist die Recherche zu den Installationswegen (mentor-skills-nm6.21, Branch
`research/installation`).

## Ergebnis je Paket

| Paket / Agent | Ergebnis | Beleg |
| --- | --- | --- |
| claude.ai (Chat), ZIP-Upload | **Sperre hält** | Test 1 |
| claude.ai (Chat), Marketplace | **Sperre hält**, wenn jedes Plugin in einem eigenen Ordner liegt | Test 2 |
| Claude Desktop mit Bedrock | wie claude.ai erwartet, nicht geprüft (kein Bedrock-Zugang) | – |
| OpenCode v1 / OpenWork (gebündelt 1.18.33) | **Sperre hält mit Umweg**: `permission.skill.<name>: deny` in `opencode.json`, gesetzt durch das Installationsskript | Test 3 |
| Goose | **Sperre hält mit Umweg**: Einstiege als Recipes mit `slash_commands`, nicht als Skills. Nur im Quellcode belegt | Test 4 |

## Test 1: claude.ai, ZIP-Upload (Adrian, 22.11.2026)

Testskill `mondwetter` mit `disable-model-invocation: true`, im privaten Wegwerf-Repo `ThadeNorigar/sperre-test`.

- Der Upload unter Customize > Skills > Upload a skill klappt. Die Recherche nm6.21 nahm an, dass er am Feld
  abbricht. Das ist **widerlegt**.
- „Wie ist das Wetter auf der Mondbasis Tycho?“: Das Modell antwortet aus eigenem Wissen und zeigt keinen Marker.
- `/mondwetter`: Antwort mit `MARKER-MONDWETTER-4410`.

## Test 2: claude.ai, Marketplace (Adrian, 22.11.2026)

- **Erster Versuch:** Ein Plugin mit `"source": "./"` und einer `skills`-Liste, so gebaut wie der Prototyp auf
  `prototype/check-in`. Meldung: „1 Plugin bei der Validierung fehlgeschlagen“. `claude plugin validate` meldete
  keinen Fehler.
- **Zweiter Versuch mit drei Plugins:**
  - `sperre-offen`: eigener Ordner mit `.claude-plugin/plugin.json`, ohne Feld. Kommt an.
  - `sperre-gesperrt`: eigener Ordner, mit Feld. Kommt an.
  - `sperre-wurzel`: `source: "./"`, ohne Feld. Fehlt.
  - Ursache ist also die Bauart, nicht das Feld (Confidence 85 %).
- **Verhalten nach der Installation:**
  - Auf „Wie ist das Wetter auf der Mondbasis Tycho?“ ruft das Modell den Skill auf. claude.ai weist den Aufruf ab:
    „Skill sperre-gesperrt:mondwetter cannot be used with Skill tool due to disable-model-invocation. Ask the user
    to run /sperre-gesperrt:mondwetter themselves … Do not replicate this skill's workflow by other means“.
    Danach bittet das Modell den Nutzer, den Befehl selbst einzugeben, und baut den Ablauf nicht nach.
  - `/mondwetter` ohne Präfix: Antwort mit Marker.
  - Gegenprobe `sternzeit`: nicht berichtet.
- **Unterschied zu Claude Code:** In Claude Code sieht das Modell einen gesperrten Skill gar nicht (nm6.3). In
  claude.ai sieht es ihn, und das Werkzeug weist den Aufruf ab. Für ADR 0011 reicht das, weil der Skill nicht
  startet. Der Hinweis „gib /… ein“ ist sogar hilfreich.

## Test 3: OpenCode 1.18.33 headless auf Asgard (22.11.2026)

Binärdatei aus der Release v1.18.33 von `anomalyco/opencode`, die Version, die OpenWork mitbringt. Modell
`opencode/big-pickle`, Testskill `coach` in `.opencode/skills` mit `disable-model-invocation: true`.
`OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1`, damit die globale `~/.claude/CLAUDE.md` den Lauf nicht stört.

| Lauf | ohne `deny` | mit `"permission": {"skill": {"coach": "deny"}}` |
| --- | --- | --- |
| Modell: „Ich möchte heute gecoacht werden …“ (2 Läufe) | 2 von 2 starten den Skill (`skill`-Werkzeug, Marker) | 0 von 2 starten ihn |
| Nutzer: `opencode run --command coach` | Marker | **Marker**, der Nutzeraufruf bleibt frei |

- Quellcode v1.18.33 `packages/opencode/src/command/index.ts:134`: Die Befehlsliste nimmt alle Skills
  (`skill.all()`) ohne Rechteprüfung auf. Die TUI und OpenWork lesen dieselbe Liste. `/coach` bleibt dort also
  sichtbar und aufrufbar (Confidence 80 %, die Oberfläche selbst nicht geklickt).
- **Restrisiko:** In einem gesperrten Lauf suchte das Modell mit `glob` nach `SKILL.md` und fand die Datei. Es las
  `opencode.json`, erkannte die Sperre und hielt sich daran. Die Sperre gilt für das Skill-Werkzeug, nicht für das
  Lesen von Dateien.
- Deckt sich mit 1.19.6 aus nm6.3.

## Test 4: Goose (Quellcode, Commit `36b2911`, 20.11.2026)

Geprüft hat ein Hilfsagent. Gelaufen ist nichts, Goose braucht einen Modellanbieter.

- **Kein Weg für Skills.** Alle Skills stehen mit Name und Beschreibung im Systemprompt
  (`oi-kit-agent/src/skills/operation.rs:311-327`). Es gibt kein Feld und keine Liste für einzelne Skills. Abschalten
  lässt sich nur ein ganzes Plugin (`crates/goose/src/skills/mod.rs:122-139, 326`). Confidence 90 %.
- **Umweg Recipe:** `slash_commands` in `config.yaml` (`{command, recipe_path}`,
  `slash_commands/recipe_slash_command.rs:15-21, 60-70`). Der Inhalt erreicht das Modell erst beim Aufruf
  (`agents/state_machine/ops_recipe.rs:111-124`). In Desktop gibt es dafür „Add slash command“
  (`ui/desktop/src/components/recipes/RecipesView.tsx:175-181`).
- **Falle:** Recipes in `~/.config/goose/recipes` und den anderen Recipe-Ordnern sieht die Erweiterung Summon. Sie
  bietet dem Modell an, passende Recipes selbst aufzurufen (`platform_extensions/summon.rs:256-319`). Die drei
  Einstiege gehören deshalb in einen eigenen Ordner, etwa `~/.config/mentor-skills/recipes/`.
- **Folge für das Empfehlungspaket (ADR 0010, nm6.23):** Goose bleibt möglich. Die Einstiege werden für Goose als
  Recipes ausgeliefert, und das Installationsskript schreibt drei `slash_commands`-Einträge. Goose braucht ohnehin
  Terminal oder IT-Hilfe (`goose plugin install`, nm6.21), dazu kommt kein neuer Schritt. Die Fach-Skills bleiben
  Skills. Nicht geprüft: Verhalten in einem echten Lauf.

## Aufgeräumt

Die Testdateien auf Asgard sind entfernt. Das private Wegwerf-Repo `ThadeNorigar/sperre-test` löscht Adrian, weil dem
Agenten das Recht dafür fehlt (`delete_repo`). Testskills und Marketplace in claude.ai entfernt ebenfalls Adrian.
