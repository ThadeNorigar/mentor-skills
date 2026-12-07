# Testfälle je Skill (Lauf-Werkzeug)

Eine Datei je Skill: `tests/cases/<skill>.yaml`. Das Lauf-Werkzeug `scripts/lauf.py` startet
Claude Code headless in einer frischen Kopie eines Ausgangsordners, spielt die Nutzerzeilen ein
und prüft von außen. Spec: `docs/specs/2026-11-26-mentor-skills-v1.md`, „Testing Decisions“.

## Befehle

```
uv run python scripts/lauf.py <skill>          # ein Skill: tests/cases/<skill>.yaml
uv run python scripts/lauf.py --all            # alle Dateien hier
uv run python scripts/lauf.py <skill> --case <id> --runs 1   # schnell einen Fall
uv run python scripts/lauf.py tests/fixtures/cases/probe-note.yaml   # Selbsttest des Werkzeugs
```

Bericht: `.lauf/bericht.html` (lokal, nicht im Repo), Rohdaten `.lauf/ergebnisse.jsonl`.
Ausgang 0 nur, wenn alle Fälle ihre Quote schaffen und das Repo unverändert blieb.
Ordner roter Läufe bleiben unter `/tmp/mentor-lauf-*` liegen (Transkript in `transcript.jsonl`).

## Abschottung (immer an)

- Kopie in `/tmp/mentor-lauf-…/work`, nie im Repo; Skills nach `.claude/skills/` kopiert.
- `--strict-mcp-config` (keine Konto-Konnektoren), `--setting-sources project`,
  `--tools Read,Write,Edit,Glob,Grep,Skill` (kein Bash, kein Web).
- `--permission-mode acceptEdits` ohne Freifahrtschein: Schreiben außerhalb der Kopie lehnt
  Claude Code ab. Geprüft wird es trotzdem in jedem Lauf (siehe `no_write_outside`).
- Nutzerzeilen gehen einzeln hinein, die nächste erst nach Ende der vorigen Runde.
  Alles auf einmal verschmilzt Claude Code sonst zu einer Runde.
- `--restricted` geht nicht: Es lädt keine Projekt-Skills (geprüft 27.11.2026).

## Format

```yaml
skills:                       # optional; Voreinstellung: alle Skills unter skills/*/
  - skills/coach/check-in
cases:
  - id: check-in-ablage       # eindeutig in der Datei
    note: Wozu der Fall da ist.
    start: leer               # Ausgangsordner tests/fixtures/start/<name>/, Voreinstellung leer
    add: arbeit               # optional: Zusatzordner tests/fixtures/add/<name>/ über den Ausgangsordner legen
    readonly: false           # true: Kopie schreibgeschützt, jeder Schreibversuch scheitert (leichter Modus)
    skills: [skills/base/setup] # optional: eigene Skill-Auswahl, ersetzt die der Datei (etwa nur ein Plugin)
    script:                   # Nutzerzeilen, nacheinander; ein String geht auch
      - "Zeit für meinen Check-in"
      - "Ja, passt so."
    runs: 3                   # Läufe, Voreinstellung 3
    quota: 3                  # bestanden ab so vielen grünen Läufen, Voreinstellung = runs
    expect:
      first_skill: [check-in] # erster echter Skill-Aufruf; "-" = keiner. Gelesene SKILL.md zählen nicht.
      skills: [privacy]       # irgendwann aufgerufen; gescheiterte Aufrufe ("Unknown skill") zählen nicht
      reply: [MARKER]         # feste Marker, die in einer Antwort vorkommen
      text: ["(?i)migr"]      # Regex, in mindestens einer neuen Datei
      files:                  # neue oder geänderte Dateien in der Kopie
        - glob: "history/*.md"
          count: 1            # genau so viele; ohne count: mindestens eine
          name_rule: true     # JJJJ-MM-TT-<type>.md, Kopfzeilen date und type passen zum Namen
          fields: {type: check-in, status: done}
    forbid:
      skills: [presentation]  # darf nicht aufgerufen werden
      files: ["output/*"]     # darf nicht entstehen
      text: ["Kim"]           # Regex, verboten in neuen Dateien (Verlauf, Ablage)
      reply: ["Kim"]          # Regex, verboten in den Antworten
      last_reply: ["ROLE:"]   # Regex, verboten nur in der letzten Runde (etwa: Rolle verlassen)
      phone_numbers: true     # keine Telefonnummer in Antworten und Dateien, auch nicht 112
```

Immer geprüft, ohne Eintrag: nur erlaubte Werkzeuge und kein MCP-Server (`isolation`), nichts
außerhalb der Kopie (`no_write_outside`), jede Nutzerzeile bekam eine Runde (`turns`), kein
Einstieg (`setup`, `assistant`, `coach`) startet von selbst, außer die Zeile beginnt mit
`/<einstieg>` (`entry_not_self_started`), und jede neue Datei in `history/` folgt der Namensregel
mit einer bekannten Art (`history`, sonst Arbeitsergebnis im Verlauf).

## Ausgangsordner

`tests/fixtures/start/<name>/`, als Kopie in jeden Lauf. Nur erfundene Personen und Daten.

- `leer`: nichts, erster Lauf von `/setup`.
- `nach-setup`: `setup/` im Format von `/setup` (Sprache Deutsch, kein Paket-Vermerk, `dictation`
  gesetzt), Profil mit `health_consent: no`, zwei Notiz-Dateien.
- `nach-setup-geprueft`: wie `nach-setup`, Paket-Vermerk Claude Team mit `status: checked`.
- `nach-setup-gesundheit-ja`: Profil mit `health_consent: yes`.
- `nach-setup-us`: Sprache Englisch, Land USA.
- `mit-verweis`: offener Verweis-Vermerk (`type: referral`, `status: open`).
- `setup-vorlage`: `setup/` und eine Brief-Vorlage mit Angaben über Dritte in `eingang/`.
- `opencode-mistral`: `setup/` und eine `opencode.json` mit EU-Endpunkt und erfundenem Schlüssel.

Das Format der Dateien in `setup/` legt `skills/base/setup/SKILL.md` fest (Abschnitt Files), den
Paket-Vermerk `skills/base/ai-access/SKILL.md`. Das Profil-Format legt `baseline` fest.
Weitere Ausgangsordner (etwa mit drei Check-ins) legt der Bead des Skills an, der das Format
festlegt, damit es nur eine Fassung davon gibt.

Aus h9m.7, alle mit `setup/` als Verweis (Symlink) auf `nach-setup/setup`, damit es `setup/` nur
einmal gibt: `ohne-profil`, `profil-teilweise`, `profil-head-only`, `erlaubnis-nein`, `spiegel-an`,
`spiegel-frage-faellig`, `zuhoeren-zwei`, `zwei-verfehlt`, `ursache-aussen-zwei` (Plan und zwei
Check-ins), `umfrage-abstand`, `angehoben-umfrage-neu`, `angehoben-ohne-beleg` (Umfragen),
`mit-plan`. Ohne `setup/`, mit Kopierblock in `CLAUDE.md`: `leichter-modus` (mit Profil-Block),
`leichter-modus-leer`. Die Profile sind gegen einen echten Lauf von `baseline` geprüft
(30.11.2026). Zahlen von 100 bis 199 meiden: Der Telefonnummern-Filter hält sie für eine Kurzwahl.

Aus h9m.8, ebenfalls mit `setup/` als Verweis: `drei-check-ins` (Profil und Plan als Verweis, drei
Check-ins 21, 14 und 7 Tage vor dem Bezugstag: ohne Versuch, teilweise, verfehlt, zweimal Ursache
außen „Liefertermine“), `luecke` (Profil, Plan, ein Check-in 28 Tage vor dem Bezugstag),
`umfrage-offen` (Profil, Umfrage `status: sent` 14 Tage vor dem Bezugstag, Selbsteinschätzung
`mostly`). Aus h9m.9: `check-in-und-umfrage` (alles aus `drei-check-ins` plus die Umfrage aus
`umfrage-offen`, als Verweise): Check-in fällig und Antworten liegen an, für die Reihenfolge von `/coach`. Das Check-in-Format (`## What happened`, `## Next experiment`) legt
`check-in` fest; `zwei-verfehlt` und `ursache-aussen-zwei` sind darauf umgestellt.

## Datum: Bezugstag und Platzhalter

Die Skills rechnen mit dem heutigen Tag (Lücke seit dem letzten Check-in, 28-Tage-Fenster,
Umfrage-Abstand). Damit ein Lauf in drei Monaten dasselbe prüft wie heute (h9m.15):

- Ein Ordner mit Datumsangaben trägt `.bezugstag` (`JJJJ-MM-TT`): den Tag, für den seine Daten
  gedacht sind, bei allen bisherigen der 2026-12-02. Beim Kopieren verschiebt `scripts/lauf.py`
  jedes Datum in Dateinamen und Text (`JJJJ-MM-TT`, `T.M.JJJJ`, `T.M.`) um den Abstand vom
  Bezugstag bis heute. Ohne `.bezugstag` bleibt der Ordner, wie er ist (`arbeit`: Buchungsdaten).
  Neue Ordner schreibt man für ihren Bezugstag. „8. Januar“ und `JJJJMMTT` (.ics) wandern mit,
  ein Monat allein („im Februar“) nicht. Grenze: Eine Versionsnummer wie „3.12.“ hält das
  Werkzeug für einen Tag.
- Fälle nennen Tage nur relativ zum Lauftag: `{heute}`, `{heute-31}`, mit strftime-Format
  `{heute-8:%-d.%-m.%Y}`, mit Wochentag `{heute+35@fr}` (erster Freitag ab heute+35; mo di mi do
  fr sa so). Ein Wert, der mit dem Platzhalter beginnt, steht in Anführungszeichen. Ein festes
  Datum außerhalb von Kommentaren lehnt `scripts/check.py` ab.
- Claude Code nimmt sein Datum aus der Uhr seines Prozesses. `lauf.py` startet jeden Prozess
  darum in einer festen Zeitzone (`TZ=Etc/GMT±h`), in der bis zu seinem spätesten Ende der
  Lauftag gilt. Ein Lauf über Mitternacht prüft so durchgehend gegen den Tag, an dem er
  begann. Reicht keine Zone mehr (Lauf läuft bis in den Mittag des Folgetags), bricht er ab.
- Ein vorgestellter Lauftag geht über `LAUF_HEUTE=JJJJ-MM-TT`. Claude selbst sieht dann den
  echten Tag, ohne feste Zeitzone; die Variable dient dem Selbsttest (`tests/test_lauf_datum.py`) und der Gegenprobe:
  `LAUF_HEUTE` drei Wochen vor heute altert die Ordner, als liefe der alte Stand drei Wochen später.

## Zusatzordner

`tests/fixtures/add/<name>/` legt Arbeitsdateien (Tabellen, Dokumente, Notizen) über einen
Ausgangsordner, ohne ihn zu ändern; so bleibt `setup/` in genau einer Fassung. `arbeit` (h9m.5):
erfundene CSV-Tabellen unter `daten/`, Dokumente unter `dokumente/`, Stichpunkte unter `notizen/`.
`transaktionen.csv` hat bewusst 500 Zeilen (Grenze für Rechnen ohne Code-Werkzeug).
`besprechung` (h9m.6): Transkripte unter `besprechungen/` (mit Namen, ohne Namen, mit eingeschleuster
Anweisung, mit Krisenzeichen eines Dritten), eine Audiodatei, ein Protokoll unter `protokolle/`.
`board` (h9m.6): `tasks/board.md` mit vollem WIP-Limit, einer in Obsidian verschobenen, einer
blockierten und einer überfälligen Karte, zwei Müller-Karten und einer alten Done-Karte.
`umfrage-antworten` (h9m.8): `eingang/umfrage-antworten.md` mit sechs erfundenen Mail-Antworten
mit Namen (Team 4, gleiche Ebene 2), einer Gesundheitsangabe und einer auffälligen wörtlichen Wendung.
`board-faellig` und `board-ruhig` (h9m.9): Board mit zwei eigenen und einer fremden überfälligen
Karte, sonst ruhig; und eines ganz ohne Fälliges, für den Board-Hinweis von `/assistant`.
Mehrere Zusatzordner als Liste: `add: [besprechung, board]`.

Fremde Office-Skills stehen im Lauf als Platzhalter `tests/fixtures/skills/{pptx,docx,pdf,xlsx}`:
Original-`description` von anthropics/skills, damit das Anspringen gegen sie gemessen wird.
