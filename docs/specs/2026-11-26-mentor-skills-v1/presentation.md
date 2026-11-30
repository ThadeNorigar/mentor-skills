# Skill `presentation` (Plugin mentor-skills-assistant)

Dieser Anhang ist **ersetzt durch skills/assistant/presentation/SKILL.md** (mentor-skills-h9m.5, 30.11.2026). Gültig ist der
Skill-Text, die Testfälle stehen in tests/cases/presentation.yaml.

Beschreibung für Version 1, entschieden im Grilling mit Adrian am 26.11.2026 (Ticket
„Beschreibung von presentation und document“, mentor-skills-nm6.32). Quellen: ADR 0002, 0003,
0006, 0008, 0011; Beads nm6.2, nm6.7, nm6.8, nm6.12, nm6.14, nm6.24, nm6.25, nm6.28.

## Katalogzeile

Aus Anlass, Stichpunkten, Dokument oder Zahlen entsteht ein Foliensatz in der Firmenvorlage:
erst Auftragsbestätigung und Gliederung, dann die Datei.

## Zweck

Die Führungskraft sagt, wofür sie Folien braucht, und bekommt einen fertigen Foliensatz. Der
Skill ist eine dünne Hülle (ADR 0006): Er bestätigt den Auftrag, holt die Vorlage, lässt die
Gliederung bestätigen und übergibt das Bauen dem fremden Skill `pptx`.

## description (Frontmatter)

```yaml
description: >-
  Builds a slide deck for a talk or meeting the user has to give: restates the brief
  (template, topic, length, audience), gets an outline approved, then produces the
  slides in the user's company template. Use when the user needs slides, a deck or a
  pitch for an upcoming meeting, board session or talk. Not for written reports or
  letters (document) and not for analysing a table (data); if numbers still need
  analysing, data runs first. Not for rehearsing the Q&A (role-play). If the user only
  names an upcoming talk without saying what they want, ask once: build slides or rehearse.
```

Leitwort: **Folien für einen Anlass** (slides for a talk). Die description zielt auf den Anlass,
nicht auf die Datei; `pptx` bleibt für die Dateiarbeit und wird von diesem Skill aufgerufen. Ob
unser Skill vor `pptx` greift, prüft mentor-skills-nm6.37.

## Ablauf

1. **Anleitungen lesen:** `setup/tools.md` (Werkzeug für Folien, Cloud-Freigabe),
   `templates.md` (Firmenvorlage), `preferences.md` (Sprache, Paket-Vermerk). Fehlen sie, ein
   Satz: Agent im Arbeitsordner öffnen oder `/setup` starten (ADR 0003); weiterarbeiten.
2. **Quellen einlesen:** Gibt der Nutzer eine Datei mit (Dokument, Tabelle, alter Foliensatz),
   zuerst `privacy` (Datenübergang Einlesen, nm6.8). Tabellen mit offener Rechenfrage gehen
   zuerst an `data`; zurück kommen Kernaussagen und Zahlen.
3. **Auftragsbestätigung:** ein Satz, was der Agent verstanden hat, z. B. „Ich erstelle dir eine
   .pptx mit der Vorlage ‚Firma 2026‘ zum Thema Quartalszahlen, etwa 10 Folien für den Vorstand.“
   Was nicht gesagt wurde (Publikum, Länge, Ziel), schlägt er als Annahme vor, statt es
   abzufragen. Der Nutzer bestätigt oder korrigiert.
4. **Vorlage:** Firmenvorlage aus `templates.md` / `templates/`. Ist `templates.md` leer
   (Setup übersprungen), einmal nach der Firmenvorlage fragen; Antwort dort vermerken, auch
   „keine“, damit die Frage nicht wiederkommt. Ohne Vorlage wählt `pptx` das Aussehen selbst.
5. **Gliederung bestätigen:** je Folie eine Kernaussage als Satz, Reihenfolge, grobe Form (Text,
   Zahl, Grafik). Entfällt, wenn der Nutzer fertige Folientexte mitbringt oder „direkt bauen“
   sagt. `pushback` aufrufen, wenn kein Ziel erkennbar ist oder die Gliederung für die Zeit viel
   zu lang ist.
6. **Bauen:** Ist `pptx` installiert, Auftrag übergeben (Gliederung, Vorlage, Sprache,
   Sprechernotizen). Fehlt er, den Installationsweg aus dem Skill-Katalog anbieten; nach Ja
   installiert der Agent. Lehnt der Nutzer ab: Gliederung, Folientexte und Sprechernotizen als
   Text im Chat.
7. **Ergebnis zeigen:** Pfad, Folienzahl, je offene Lücke ein Satz (fehlende Zahl,
   Platzhalterbild).
8. **Cloud-Werkzeug (Google Slides, PowerPoint Online):**
   - Zuerst immer die .pptx-Datei zum Hochladen.
   - Vermerkt `tools.md` den Cloud-Anschluss als freigegeben und eingerichtet, bietet der Skill
     an, direkt hineinzuschreiben; vorher `privacy` mit Vorschau und Ja (Weitergeben).
   - Steht dort „Freigabe offen“ oder „IT muss freigeben“, hilft der Skill bei der Freigabe:
     Er verweist auf die Anfrage-Mail aus `/setup` und erzeugt sie bei Bedarf neu.
9. **Weitergeben** (Mail, Upload, Freigabelink): vorher `privacy`, Vorschau der Personen- und
   Gesundheitsangaben, ein Ja je Weitergabe (nm6.8).

**Leichter Modus** (nm6.14): Angaben aus der Projekt-Anweisung. Bringt die Chat-Oberfläche einen
Datei-Skill mit, entsteht eine .pptx zum Herunterladen, sonst Gliederung, Folientexte und
Sprechernotizen als Text. Hinweis „keine Ablage: Ergebnis selbst sichern“.

## Eingaben

- Pflicht: Anlass oder Thema, frei formuliert.
- Optional: Stichpunkte, Dokument, Tabelle, alter Foliensatz.
- Aus `setup/`: Werkzeug, Cloud-Freigabe, Firmenvorlage, Sprache.

## Ablage

- Arbeitsergebnis (Glossar): neben der Quelldatei, ohne Quelle in `output/`. Namen
  bleiben drin; Schutz ist die Vorschau vor der Weitergabe (nm6.8).
- **Nichts nach `history/`**: Folien sind kein Coaching-Verlauf.
- Überarbeitete Foliensätze bekommen einen neuen Namen (`<name>-v2.pptx`), das Original bleibt.

## Grenzen

- Keine Berichte, Memos, Briefe (`document`); rechnet nicht selbst (`data`).
- Baut keine Dateien selbst: kein eigenes Skript, kein PPTX-Code (ADR 0006).
- Keynote und LibreOffice Impress: immer .pptx, beide öffnen sie; kein .odp/.key.
- Kein Vortragstraining (`role-play`), keine Bildgenerierung in V1.

## Fremde Skills

- **`pptx`** aus github.com/anthropics/skills, Ordner `skills/pptx`, Apache 2.0 (seit
  06.11.2026). Geprüft am 26.11.2026, Commit e4bb5d9 vom 16.11.2026. Verlinken und installieren,
  nicht kopieren (nm6.12).
- Kann: neu bauen mit `pptxgenjs`, bearbeiten und Vorlagen (.potx) über das XML, Text auslesen,
  Vorschaugitter, Prüfung, Bild-QA. Bringt eigene Inhaltsregeln mit (eine Botschaft je Folie);
  die wiederholt unser Skill nicht.
- Braucht: Node mit `pptxgenjs`, Python mit `python-pptx`, `Pillow`, `defusedxml`, `lxml`;
  LibreOffice und Poppler für die Bild-QA.
- **Eigener Beitrag:** Auftragsbestätigung, Gliederung, Vorlage aus `templates.md`, Cloud-Weg mit
  Freigabehilfe, Rückfall ohne Skill und im leichten Modus, Aufrufe von `privacy` und `pushback`,
  Abgrenzung zu `document` und `data`.
