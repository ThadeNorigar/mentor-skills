# Beschreibung: `/setup`

Dieser Anhang ist **ersetzt durch skills/base/setup/SKILL.md** (mentor-skills-h9m.4, 30.11.2026). Gültig ist der
Skill-Text. Verweise anderer Anhänge auf Abschnitte dieser Datei gelten für den Skill-Text.

Entschieden in mentor-skills-nm6.30 (26.11.2026), Ablauf aus mentor-skills-nm6.28.

## 1. Zweck

- `/setup` richtet das Skillset im **Arbeitsordner** ein: Sprache, Werkzeuge, passende fremde
  Skills, Vorlagen, Ablage. Alle anderen Skills lesen danach nur die Dateien in `setup/` (ADR 0003).
- Einer von drei **Einstiegen**, startet nie von selbst (ADR 0011). Basis-Skill, steckt in beiden
  Plugins (ADR 0001, nm6.3).
- Enthält **Skill-Katalog** und **Vorlagen** als Abschnitte, keine eigenen Skills (nm6.24).
- Der erste Lauf richtet alles ein, jeder weitere ändert genau einen Bereich.

## 2. Ablauf

### Erster Lauf (keine Dateien in `setup/`)

1. **Sprache und Land fragen.** Ab hier spricht der Agent in der Nutzersprache (ADR 0008). Das
   Land braucht `escalation` für die passenden Hilfe-Wege (nm6.36).
2. **Schreibversuch:** `setup/` im aktuellen Ordner anlegen.
   - Der Arbeitsordner ist der Ordner, in dem der Agent gerade offen ist. `setup/`, `history/`
     und `templates/` liegen direkt darin.
   - Gelingt der Versuch: weiter mit 3.
   - Scheitert er: **leichter Modus** (siehe unten). Ende.
3. **Arbeitsordner bestätigen:** „Öffnest du hier künftig jeden Agenten?“
   - Liegt der Pfad in OneDrive oder iCloud: Hinweis, dass damit auch der Verlauf in der Cloud
     liegt, Rat „immer auf dem Gerät behalten“ (ADR 0003).
   - Bei **Nein:** `/setup` entfernt das leere `setup/` wieder. Der Nutzer legt einen Ordner an
     (empfohlener Name `mentor`), öffnet den Agenten dort neu und startet `/setup` neu. Ende.
   - Bei **Ja:** Sprache und Land nach `setup/preferences.md` schreiben.
4. **Werkzeuge** (fünf Fragen, nm6.25):
   1. Cloud-Frage zuerst: nur lokal / selbst freigeben / IT muss freigeben. Sie filtert die
      Antwortmöglichkeiten der übrigen vier.
   2. Dokumente und Folien.
   3. Tabellen.
   4. Notizen und Wissen.
   5. Besprechungen.
   - Bei „IT muss freigeben“: kurze Anfrage-Mail als Text, die der Nutzer selbst verschickt.
     Ohne Vorschau und Ja: Sie enthält keine Angaben über Dritte. `tools.md` vermerkt
     „Freigabe offen“, bis dahin lokal mit Dateien.
   - Bei Lücken (OpenDocument, iWork, NotebookLM, OneNote, Meet): Umweg nennen, etwa Export in
     ein unterstütztes Format.
   - Schreibt `setup/tools.md`.
5. **Skill-Katalog:** `catalog.md` laden, passende fremde Skills zu den Antworten aus 4
   vorschlagen, je mit Lizenz und Prüfdatum.
   - Agent erkennen: Der Agent nennt sich selbst, der Nutzer bestätigt per Frage. Unbekannter
     Agent: nur Link, keine Installation.
   - Genau **ein** Installationsweg je Agent (nm6.21: gemischte Wege zeigen Skills doppelt).
   - Nach Ja installiert der Agent in den Arbeitsordner (`.agents/skills` und `.claude/skills`).
     Bei Agenten mit Klickweg (Claude Desktop) zeigt `/setup` nur die Klicks.
   - Fremde Skills werden verlinkt und installiert, nie kopiert.
   - Ergänzt `setup/tools.md` um die installierten Skills.
6. **Vorlagen** fragen, überspringbar.
   - Dateien kommen nach `templates/`, `setup/templates.md` vermerkt je Datei den Zweck.
   - Einlesen der Dateien ist ein Datenübergang: `privacy` aufrufen (nm6.8).
   - Leer gelassen: `presentation` und `document` fragen beim ersten Einsatz.
   - Schreibt `setup/templates.md`, auch leer mit Vermerk „keine Vorlagen“.
7. **Ablage still** als Voreinstellung: Markdown-Ordner `history/`, ein Satz zur Datenlage
   (Speicherort, Anbieter, aus `privacy`). Ändern über `/setup`. Schreibt `setup/storage.md`.
8. **`ai-access`** aufrufen: prüft Region, AVV, Training; Paket-Vermerk nach
   `setup/preferences.md` (ADR 0009).
   - Findet `ai-access` kein geprüftes Paket, nennt `/setup` nur dessen Ergebnis und endet normal.
   - Schluss: ein Satz mit Hinweis auf `/assistant`.

**Für alle Schritte:** Jede Datei wird sofort nach ihrem Abschnitt geschrieben. Ein Abbruch
verliert nichts, der nächste Lauf ist ein zweiter Lauf.

### Zweiter Lauf (Dateien in `setup/` vorhanden)

1. Sprache und Land aus `preferences.md` übernehmen.
2. Stand je Datei in einer Zeile zeigen, fehlende Teile nennen (nach Abbruch, „Freigabe offen“).
3. Nutzer wählt **einen** Bereich: Sprache und Land, Werkzeuge, Skills, Vorlagen, Ablage, KI-Zugang.
4. Nur dieser Abschnitt läuft, nur diese Datei wird neu geschrieben. Felder, die andere Skills
   dort eintragen (etwa `dictation` in `preferences.md`), bleiben beim Neuschreiben erhalten.
5. **Ablage ändern:**
   - Vorlagen für Markdown-Ordner, Obsidian, Nextcloud.
   - Frei beschrieben: Outline, Git/GitHub, Joplin, Anytype, Notion und anderes.
   - Abraten mit Grund: Confluence, Google Docs, OneNote, Apple Notizen, Logseq.
   - Excel und CSV nie für den Verlauf.
   - Datenlage bei jeder Wahl (ADR 0003, nm6.4).
   - Kein automatischer Umzug: `/setup` beschreibt den Umzug vorhandener Einträge als Handgriff
     und vermerkt den alten Ort in `storage.md`.

### Leichter Modus (Schreibversuch gescheitert)

1. Ein Satz: hier gibt es keine Ablage.
2. Cloud-Frage und die vier Werkzeugfragen wie oben.
3. `ai-access` aufrufen.
4. Block zum Kopieren in die Projekt-Anweisung, **unter 15 Zeilen**:
   - Sprache und Land
   - Werkzeuge, je eine Zeile
   - „Paket geprüft: <Name>, <Datum>“ aus `ai-access`; `privacy` liest die Zeile wie den
     Paket-Vermerk. Ohne geprüftes Paket entfällt die Zeile.
   - Satz „keine Ablage: Ergebnisse selbst sichern“
   - Später ergänzt der Nutzer hier die Zeile „Gegenwind: Erlaubnis …, Spiegel …“, die `pushback`
     ausgibt (nm6.36).
5. Skill-Katalog und Vorlagen entfallen. Ein Satz verweist für den vollen Betrieb auf die
   Einstiegsberatung. Ende.

## 3. Eingaben

**Fragt:**
- Sprache und Land
- Bestätigung Arbeitsordner (Ja/Nein)
- Cloud-Erlaubnis (drei Stufen) und vier Werkzeugfragen
- Bestätigung des erkannten Agenten
- Ja/Nein je vorgeschlagenem fremden Skill
- Vorlagen-Dateien und ihren Zweck (überspringbar)
- im zweiten Lauf: welcher Bereich, bei Ablage die Wahl
- keine Kalenderfrage: Der Entwicklungsplan erzeugt immer eine `.ics`-Datei

**Liest:**
- Pfad des aktuellen Ordners (OneDrive-/iCloud-Hinweis)
- vorhandene Dateien in `setup/` (erster oder zweiter Lauf)
- Vorlagen-Dateien, die der Nutzer nennt
- `catalog.md` im eigenen Skill-Ordner, nur in Schritt 5: fremde Skills mit Lizenz, Prüfdatum,
  Installationsweg je Agent

## 4. Ablage

- Alle Dateien liegen direkt im Arbeitsordner.
- Anleitungen in `setup/` als Prosa nach dem Muster von Matts `issue-tracker.md`.
- Feste englische Überschriften (die Feldnamen unten), Text darunter in Nutzersprache.

| Datei | Geschrieben | Felder |
|---|---|---|
| `setup/preferences.md` | Schritt 3 (Sprache, Land), Schritt 8 (Paket) | `language`; `country`; `plan`: Agent, Modell-Anbieter, Region, AVV ja/nein, Training aus ja/nein, Prüfdatum (aus `ai-access`); `dictation`: System, Weg, Datum (schreibt `talk-to-ai`) |
| `setup/tools.md` | Schritt 4, ergänzt in 5 | `cloud`: nur lokal / selbst freigeben / IT muss freigeben; `approval`: offen / erteilt, mit Datum; `documents-and-slides`, `spreadsheets`, `notes-and-knowledge`, `meetings`: je Werkzeug, genutzter Skill oder Anschluss, Umweg bei Lücke; `forms` (optional, ohne eigene Frage): Formular-Werkzeug, nur wenn der Nutzer bei den Werkzeugfragen eines nennt (nennt er es erst in `stakeholder-survey`, verweist der Skill auf `/setup`, Bereich Werkzeuge); `installed-skills`: Name, Quelle, Lizenz, Prüfdatum, Installationsweg, Datum |
| `setup/templates.md` | Schritt 6 | je Vorlage: Datei in `templates/`, Zweck (Folien im Firmendesign, Brief, Mail-Baustein), nutzender Skill; oder „keine Vorlagen“ |
| `setup/storage.md` | Schritt 7, zweiter Lauf | `type` (Voreinstellung Markdown-Ordner); `location` (`history/` oder Pfad/Dienst); `data-location`: Speicherort und Anbieter; `rules`: eine Datei je Eintrag, Name `JJJJ-MM-TT-<type>.md`, Kopfzeilen `date` und `type`, Text in Nutzersprache; Arten: Profil, Check-in, Entwicklungsplan, Umfrage (`survey`), Rollenspiel (`role-play`), Verweis-Vermerk (`referral`); Cloud-Sync-Hinweis, falls zutreffend; `previous-location` nach Ablagewechsel |
| `templates/` | Schritt 6 | Vorlagen-Dateien des Nutzers |
| `history/` | Schritt 7 (leerer Ordner) | Einträge schreiben die Coach-Skills, nicht `/setup` |
| `output/` | angelegt beim ersten Bedarf vom nutzenden Skill, nicht von `/setup` | Arbeitsergebnisse ohne Quelldatei; `.ics` von `development-plan` und `check-in` |
| `tasks/` | angelegt beim ersten Bedarf vom nutzenden Skill, nicht von `/setup` | Board `board.md`, Ansicht `board.html`, `.ics` von `tasks` |

## 5. Aufrufe anderer Skills

- **`privacy`** an jedem Datenübergang (nm6.8, nm6.24: ausdrücklicher Aufruf, kein Selbststart):
  - Einlesen der Vorlagen-Dateien (Schritt 6).
  - Datenlage-Satz zur Ablage (Schritt 7, zweiter Lauf Ablage).
  - Die IT-Anfrage-Mail ist kein Aufruf: keine Angaben über Dritte, der Nutzer versendet selbst.
- **Kurzregel als Rückfall**, falls der `privacy`-Aufruf ausbleibt (drei Zeilen im Skill-Text):
  - Beim Einlesen von Vorlagen auf Angaben über andere Personen und Gesundheit achten.
  - Solche Angaben in einem Satz benennen, bevor die Datei nach `templates/` kommt.
  - Gesundheitsangaben anderer nie übernehmen.
- **`ai-access`** am Ende des ersten Laufs, im leichten Modus vor dem Kopierblock und im zweiten
  Lauf bei Bereich KI-Zugang.
- **Fremde Skills** nur installieren, nicht ausführen.
- Am Ende ein **Hinweis** auf `/assistant`, kein Aufruf: Einstiege startet nur der Nutzer.

## 6. Grenzen

- Wählt kein Paket und trägt keine Schlüssel ein; das macht die Einstiegsberatung (ADR 0009).
- Startet nie von selbst und ruft keinen anderen Einstieg auf (ADR 0011).
- Sucht nicht auf der Platte nach Anleitungen, schreibt nichts außerhalb des Arbeitsordners (ADR 0003).
- Kopiert keine fremden Skills, installiert nur über den einen Weg je Agent.
- Installiert nichts bei unbekanntem Agenten.
- Legt keinen Coaching-Verlauf in Excel oder CSV an.
- Zieht vorhandenen Verlauf beim Ablagewechsel nicht selbst um.
- Stellt keine Kalenderfrage und legt keinen Termin an.
- Coacht nicht und führt keine Standortbestimmung.
- Keine Rechtsberatung zur Datenlage; Rechtsfragen über die Eskalationsregel (nm6.8).

## 7. Frontmatter

```yaml
---
name: setup
description: >-
  Set up mentor-skills in this folder: language, tools, matching skills, templates and storage. Run again to change one area.
disable-model-invocation: true
---
```

- `description` ist ein Satz für Menschen ohne Auslöser-Liste; das Modell sieht sie bei
  `disable-model-invocation` nicht.
- Sperre gegen Selbststart je Agent (ADR 0002, nm6.3, nm6.29):
  - Claude Code, claude.ai, Claude Desktop: `disable-model-invocation: true`.
  - Codex: zusätzlich `agents/openai.yaml` mit `allow_implicit_invocation: false`.
  - OpenCode/OpenWork: `permission.skill.setup: deny` in `opencode.json`, setzt das
    Installationsskript.
  - Goose: Einstieg als Recipe mit `slash_commands`, außerhalb der von Summon durchsuchten Ordner.
