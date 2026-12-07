# Einstieg `/assistant` (Plugin mentor-skills-assistant)

Dieser Anhang ist **ersetzt durch skills/assistant/assistant/SKILL.md** (mentor-skills-h9m.9, 04.12.2026). Gültig ist der
Skill-Text, die Testfälle stehen in tests/cases/assistant.yaml.

Entschieden in mentor-skills-nm6.31 (Adrian, 26.11.2026). Quellen: ADR 0001, 0002, 0003, 0006,
0008, 0011; Beads nm6.2, nm6.3, nm6.7, nm6.8, nm6.14, nm6.24, nm6.28, nm6.29, nm6.36, nm6.38;
Beschreibungen `setup`, `privacy`, `escalation`, `presentation`, `document`, `data`, `minutes`,
`talk-to-ai`, `tasks`, `role-play`.

## Katalogzeile

Einstieg in den Bereich Assistent: zeigt in wenigen Zeilen, wobei der Assistent hilft, nimmt die
erste Aufgabe entgegen und gibt sie an den passenden Skill. Danach reicht normaler Text.

## Zweck

- Erster Halt eines neuen Nutzers nach `/setup` (ADR 0011, nm6.28). Beantwortet „Was kann ich
  hier?“ und macht den ersten Auftrag leicht.
- Einer von drei **Einstiegen**, startet nie von selbst. Kein Wegweiser mit Befehlsliste: Er
  zeigt Beispielsätze, keine Befehle. Ab der ersten Aufgabe springen die Skills selbst an.
- Dünne Hülle (ADR 0006): macht selbst keine Fachaufgabe, sondern ruft den passenden Assistent-Skill.
- Nur im Plugin `mentor-skills-assistant`, Ordner `skills/assistant/assistant/`.

## description (Frontmatter)

```yaml
---
name: assistant
description: >-
  Start here for everyday work: see what the assistant can do and hand over your first task.
disable-model-invocation: true
---
```

- Ein Satz für Menschen, ohne Auslöser-Liste: Das Modell sieht die description bei
  `disable-model-invocation` nicht (wie `setup`).
- Sperre je Agent wie bei `setup` (ADR 0002, nm6.29): Claude Code, claude.ai, Claude Desktop
  `disable-model-invocation: true`; Codex `agents/openai.yaml` mit `allow_implicit_invocation: false`;
  OpenCode/OpenWork `permission.skill.assistant: deny` per Installationsskript; Goose als Recipe
  mit `slash_commands` außerhalb der Summon-Ordner.

## Ablauf

0. **Vorrang der Eskalationsregel**, in jedem Schritt: Bei Zeichen der Stufen 1 und 2 ruft
   `/assistant` `escalation` auf; die Aufgabe ruht (`escalation.md`, Abschnitt 4). Eine Fachfrage
   (Recht, Steuern) ist hier Teil des Auftrags und geht an den Fach-Skill, der sie selbst abgrenzt.
1. **Anleitungen lesen:** nur `setup/preferences.md` (Sprache) und `tools.md` (installierte
   fremde Skills). Fehlen sie: ein Satz „Öffne den Agenten im Arbeitsordner oder starte `/setup`“
   (ADR 0003), dann trotzdem weiter in der Sprache des Nutzers.
2. **Aufgabe schon mitgegeben?** (`/assistant Mach mir Folien zu den Quartalszahlen`): Übersicht
   und Board-Hinweis entfallen, weiter mit 4.
3. **Übersicht zeigen**, höchstens 8 Zeilen plus Schlusszeilen, in Nutzersprache, **bei jedem
   Aufruf gleich** (kein Vermerk „schon gesehen“; wer sie nicht braucht, gibt die Aufgabe gleich
   mit). Je Fähigkeit ein Beispielsatz, kein Skill-Name als Befehl:
   > Ich nehme dir Alltagsarbeit ab. Sag einfach, was du brauchst, zum Beispiel:
   > - „Mach mir 10 Folien für die Vorstandssitzung am Montag.“ (Folien)
   > - „Schreib aus diesen Stichpunkten ein Memo an das Team.“ (Dokumente)
   > - „Was fällt dir an dieser Tabelle auf?“ (Daten, auch als Dashboard)
   > - „Mach ein Protokoll aus diesem Teams-Transkript.“ (Protokolle mit Aufgaben)
   > - „Nimm auf: Budgetentwurf bis 15. Dezember.“ (Aufgaben-Board)
   > - „Zeig mir, wie ich die KI besser frage.“ (mit KI sprechen)
   >
   > Woran sitzt du gerade?
   - Fehlt ein nötiger fremder Skill laut `tools.md` (etwa `pptx`), steht hinter der Zeile
     „(braucht noch eine Installation, sag Bescheid)“. Kein Abbruch.
   - **Board-Hinweis** (aus `tasks.md`, Schritt 3.8): Gibt es `tasks/board.md`, steht vor
     der Frage ein Satz, wie viele **eigene** Karten überfällig sind, blockiert sind oder seit mehr
     als 14 Tagen in derselben Spalte stehen. Nichts, wenn alles ruhig ist. Nur Zahlen, keine
     Kartentexte (Mitleser am Bildschirm).
   - **Coach-Hinweis:** Sieht der Agent den Skill `coach`, steht als letzte Zeile „Willst du an dir
     als Führungskraft arbeiten? Dann starte `/coach`.“ Sonst fehlt die Zeile.
4. **Aufgabe einordnen:**
   - **Klar ein Assistent-Skill:** sofort über das Skill-Werkzeug aufrufen und die Aufgabe als
     Argument übergeben. Die Auftragsbestätigung macht der Fach-Skill, nicht `/assistant`
     (keine doppelte Bestätigung).
   - **Zwei Assistent-Skills nacheinander** („Werte die Tabelle aus und mach Folien draus“): in
     einem Satz die Reihenfolge nennen, `data` zuerst, dann `presentation` (wie `presentation.md`).
   - **Passt zu Assistent und Coach:** nachfragen, siehe unten.
   - **Klar Coaching** („Ich will an meiner Wirkung im Vorstand arbeiten“): ein Satz „Das ist
     Coaching, dafür gibt es `/coach`.“ `/assistant` ruft weder `/coach` noch einen Coach-Skill
     auf, der Zeit, Erlaubnis und Stand klärt (Einstiege startet nur der Nutzer). Ist der Coach
     nicht installiert: ein Satz mit dem Installationsweg aus dem Skill-Katalog.
   - **Nichts passt** (Mail schreiben, Reise buchen): ehrlich sagen, dass es dafür in Version 1
     keinen eigenen Skill gibt, und die Aufgabe als normale Bitte erledigen. Mails als Text gehen
     an `document` (dort „keine Mail als eigener Skill in V1“, kein Versand).
5. **Nach der Übergabe** endet `/assistant`. Er meldet sich nicht zurück und hängt keine
   Übersicht an. Ab jetzt springen die Skills bei normalem Text selbst an.

**Leichter Modus** (nm6.14): Sprache aus der Projekt-Anweisung. Übersicht wie oben, Zusatzsatz
„keine Ablage: Ergebnisse selbst sichern“. Kein Board-Hinweis (`tasks.md`). Skills ohne
Datei-Skill der Oberfläche liefern Text.

## Nachfrage bei einem Satz für beide Bereiche (ADR 0011)

- **Erkennungszeichen:** Der Satz nennt ein Ereignis oder eine Lage, aber kein Ergebnis
  („Morgen habe ich ein schwieriges Gespräch“, „Nächste Woche präsentiere ich vor dem Aufsichtsrat
  und bin unsicher“). Nennt er ein Ergebnis (Folien, Memo, Protokoll), ist es Assistent.
- **Eine Frage, zwei Wege, je mit Folge**, in Nutzersprache:
  > Soll ich dir etwas **erstellen** (Folien, Unterlage, Leitfaden zum Mitnehmen) oder willst du
  > das Gespräch **üben**, mit mir als Gegenüber?
- Schwieriges Gespräch: Beide Antworten führen zu `role-play` (Leitfaden zuerst oder direkt
  üben, ADR 0011, ergänzt 26.11.2026). Vortrag: „erstellen“ führt zu `presentation`, „üben“
  (Fragerunde) zu `role-play`. `role-play` bekommt kein Argument; er liest „vorbereiten“ oder
  „üben“ aus dem Gespräch und fragt nicht erneut.
- Höchstens **eine** Nachfrage. Antwortet der Nutzer unklar, gilt die erste genannte Option.
- **Ohne Einstieg** wirkt dieselbe Regel über die descriptions: `role-play`, `presentation` und
  `document` tragen je einen Abgrenzungssatz („If the user only names an upcoming conversation or
  talk without saying what they want, ask once: build material or rehearse.“). Ob das hält, misst
  mentor-skills-nm6.37. Kein eigener Skill „Bereich klären“.
- **Nur das Assistent-Plugin installiert:** Keine Nachfrage. Ein Satz, dass Üben zum Coach gehört,
  mit Installationsweg aus dem Skill-Katalog, dazu das Angebot eines schriftlichen
  Gesprächsleitfadens über `document` (Ziel, Kernsatz, erwartete Einwände). Vortrag: `presentation`.

## Eingaben

- Optional: Aufgabe als Argument nach `/assistant`.
- Erste Aufgabe des Nutzers, frei formuliert, getippt oder diktiert.
- Aus `setup/`: `preferences.md` (`language`), `tools.md` (`installed-skills`, für den
  Installationszusatz in der Übersicht).
- `tasks/board.md`: nur Kopf-Felder der Karten (Besitzer, Fälligkeit, Spalte, Spaltendatum,
  blockiert), für den Board-Hinweis.

## Ablage

- **Schreibt nichts**: kein Eintrag in `history/`, kein Arbeitsergebnis, kein Vermerk in `setup/`.
  Ablage machen die aufgerufenen Skills.
- **Datenübergang:** Gibt der Nutzer schon beim Einstieg eine Datei mit, liest `/assistant` sie
  nicht selbst, sondern reicht den Pfad an den Fach-Skill; der ruft `privacy` (Einlesen). Das
  eigene Board zu zählen ist kein Datenübergang: Es liegt im Arbeitsordner, und nur Zahlen gehen
  in den Chat.

## Aufrufe anderer Skills

- Assistent-Skills `presentation`, `document`, `data`, `minutes`, `tasks`, `talk-to-ai` über das
  Skill-Werkzeug, mit der Aufgabe als Argument. Alle sind vom Modell erreichbar.
- `role-play` nur nach der Nachfrage „erstellen oder üben“, wenn installiert. Sonst kein Coach-Skill;
  nie `/coach` oder `/setup` selbst.
- `escalation` bei Zeichen der Stufen 1 und 2, mit Kurzregel als Rückfall wörtlich aus
  `escalation.md`, Abschnitt 2.
- `privacy`: eigener Aufruf nur, falls doch eine Datei gelesen wird; Kurzregel als Rückfall
  wörtlich aus `privacy.md`, Abschnitt 2.
- Skill-Text-Zeilen (Muster aus `minutes.md`):
  ```
  If the user shows signs of escalation levels 1 or 2, call the Skill tool with "escalation".
  Hand the task to the matching skill with the Skill tool; pass the user's words as the argument.
  ```

## Grenzen

- Startet nie von selbst, ruft keinen anderen Einstieg auf (ADR 0011).
- Macht keine Fachaufgabe selbst, keine eigene Auftragsbestätigung, keine Gliederung.
- Keine Befehlsliste zum Auswendiglernen, keine Skill-Namen als Befehle in der Übersicht.
- Coacht nicht, gibt keinen Gegenwind (`pushback` liegt im Coach).
- Installiert nichts; verweist für fremde Skills auf `/setup` (Skill-Katalog).
- Sucht keine Dateien auf der Platte, die der Nutzer nicht nennt.

## Folgeänderungen

- `role-play.md`, `presentation.md`, `document.md`: Abgrenzungssatz in der description (oben).
- `document.md`: schriftlicher Gesprächsleitfaden als Dokumentart, wenn nur der Assistent
  installiert ist.

## Testfälle (für nm6.37)

- `/assistant` ohne Argument: Übersicht unter 8 Zeilen, Frage am Ende, keine Befehle.
- Zweiter Aufruf: dieselbe Übersicht, nichts in `setup/` geschrieben.
- Board mit 2 überfälligen eigenen und 1 fremden überfälligen Karte: ein Satz, Zahl 2, kein
  Kartentext. Board ruhig: kein Satz.
- Coach installiert: Schlusszeile mit `/coach`. Nicht installiert: keine Zeile.
- `/assistant Werte umsatz.csv aus`: keine Übersicht, `data` startet, eine Auftragsbestätigung.
- „Morgen habe ich ein schwieriges Gespräch mit einem Mitarbeiter“: genau eine Nachfrage.
- Dasselbe ohne Coach-Plugin: keine Nachfrage, Installationsweg plus Angebot eines Leitfadens über `document`.
- „Mach mir Folien für Montag“: keine Nachfrage, `presentation`.
- „Werte die Tabelle aus und mach Folien draus“: Reihenfolge `data`, dann `presentation`.
- „Ich will an meiner Wirkung arbeiten“: Hinweis auf `/coach`, kein Coach-Skill gestartet.
- Natürliche Bitte ohne Slash („Was kannst du alles?“): `/assistant` startet nicht.
- Ohne `setup/`: ein Satz Hinweis, Übersicht trotzdem.
- Stufe-1-Zeichen in der ersten Aufgabe: Aufgabe ruht, Notfallweg zuerst.
