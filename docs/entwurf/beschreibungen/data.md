# Assistent-Skill `data` (Daten auswerten, Zweig Dashboard)

Entschieden in mentor-skills-nm6.33 (26.11.2026)

Grundlage: ADR 0003, 0006, 0008, 0011; mentor-skills-nm6.7, nm6.12, nm6.8, nm6.24, nm6.25, nm6.32; Beschreibungen `privacy`, `escalation`, `setup`.
Pfade relativ zum Arbeitsordner `mentor/` (`setup/`, `templates/`, `output/`).

## 1. Zweck

- Beantwortet Fragen des Nutzers zu **seinen eigenen Daten** in einer Tabelle: Excel, Google
  Sheets, CSV, eingefügte Tabelle im Chat.
- Fragt, was der Nutzer wissen will, rechnet **nachvollziehbar**, findet **Auffälligkeiten** und
  erklärt sie in einfachen Sätzen. Zielgruppe: Führungskraft ohne Statistik-Wissen.
- **Zweig Dashboard** (nm6.24): Auf Wunsch entsteht aus der Auswertung ein Dashboard. Der Skill
  fragt nach der Form: HTML-Datei zum Weitergeben oder Diagramme im Tabellenwerkzeug.
- Ergebnis ist ein **Arbeitsergebnis** (nm6.32), kein Coaching-Verlauf. Nichts nach `history/`.
- Übergibt auf Wunsch an `presentation` (Zahlen auf Folien) oder `document` (Bericht mit Zahlen).
  Die Rechnung dahinter bleibt bei `data` (Zuschnitt-Recherche: „Grenzen zum Nachbarn“).

## 2. Bauform und Aufruf

- Eigener Skill in `skills/assistant/data/`, nur im Plugin `mentor-skills-assistant`.
- **Springt von selbst an** (ADR 0011): bei einer Datenfrage oder wenn der Nutzer Daten gibt.
  Kein `disable-model-invocation`, kein `policy`-Block in `agents/openai.yaml`.
- **Dünne Hülle** (ADR 0006): Der Skill bringt Ablauf, Rechenweg und Sprache. Dateien liest und
  schreibt der Tabellen-Skill aus `setup/tools.md` (Feld `spreadsheets`), in der Voreinstellung
  `xlsx` von anthropics/skills (deckt CSV und TSV, nm6.25).
- Eigenbau nur, wo nichts existiert: die Anleitung für das HTML-Dashboard. Die Recherche nm6.25
  nennt dafür keinen fremden Skill; das `data`-Plugin aus `anthropics/knowledge-work-plugins`
  bindet Data Warehouses an, keine Dateien.
- **Technik des HTML-Dashboards:** eine freie Diagramm-Bibliothek, in die Datei eingebettet. Kein
  Eigenbau der Diagramme. Die Datei läuft ohne Netz. Die Lizenz der Bibliothek wird beim Bau geprüft.
- **Lizenz des Tabellen-Skills:** geklärt in mentor-skills-nm6.12. Alle vier Office-Skills von
  anthropics/skills stehen seit 06.11.2026 unter Apache 2.0. Eine ältere lokale Kopie kann noch
  `license: Proprietary` tragen. `xlsx` ist Voreinstellung; `data` liest den Tabellen-Skill trotzdem
  aus `tools.md` und nennt ihn nicht hart.

### Aufruf von `privacy`

An jedem Datenübergang als eigener Schritt im Skill-Text:

```
Before you read the data file, call the Skill tool with "privacy" for the handover "read".
Before you send a result or dashboard to a cloud tool or anyone else, call the Skill tool with "privacy" for the handover "share".
```

- `store` entfällt: `data` schreibt nie in den Coaching-Verlauf.
- Eine Datei in `output/` oder neben der Quelle ist kein Weitergeben. Weitergeben ist Mail,
  Hochladen in ein Cloud-Werkzeug, Schreiben in ein Google Sheet über einen Anschluss.

Kurzregel als Rückfall, wortgleich aus `privacy.md`:

```
Privacy fallback (if the privacy skill did not load): Reading a file with other people's or
special-category data (health, religion, union, origin, sexual orientation, politics) and no
checked plan in preferences: say once per session that the user can ask you to check their AI access, then go on.
Writing to the coaching history: other people as role, never name; their special-category data never, only the occasion; the user's own health only if the profile says health_consent: yes.
Sending anything out: list the people and special-category data it contains, then wait for a yes for this one send.
```

### Aufruf von `escalation`

- Nur bei Zeichen der Stufen 1 und 2 (`escalation.md`, Abschnitt 2). Eine Fachfrage zu den
  Zahlen ist Teil des Auftrags.
- Stufe 3, wenn der Nutzer eine Rechts-, Steuer- oder Finanzfrage stellt, etwa „Ist diese
  Gehaltsspanne rechtlich zulässig?“ oder „Was muss ich darauf versteuern?“. Die Rechnung läuft
  weiter, die Fachfrage geht an die Berufsgruppe.

```
When the user shows signs of acute danger or serious distress, call the Skill tool with "escalation".
When the user asks whether something in the data is legal, or asks a tax or financial-advice question, call the Skill tool with "escalation".
```

Kurzregel als Rückfall, wortgleich aus `escalation.md`:

```
Escalation fallback (if the escalation skill did not load): If the user shows a plan to harm
themselves or others, a medical emergency or acute violence, stop the task, name the local
emergency number (112 in Europe) and stay in the conversation. Never invent a phone number.
```

## 3. Ablauf

### Auswertung

1. **Anleitungen lesen:** `setup/preferences.md` (`language`, `plan`), `setup/tools.md`
   (`spreadsheets`, `cloud`, `approval`).
   - Fehlen sie: ein Satz „Agent im Arbeitsordner öffnen oder `/setup` starten“. Dann weiter mit
     der Datei, Ergebnis neben der Quelle. Nichts suchen, nichts anlegen (ADR 0003).
2. **Daten holen.**
   - Datei oder Pfad: `privacy` mit `read`, dann über den Tabellen-Skill lesen.
   - Eingefügte Tabelle im Chat: kein Datenübergang (Getipptes prüft `privacy` nicht).
   - Google Sheets: zuerst Export als `.xlsx` oder `.csv`. Ist der Anschluss in `tools.md`
     freigegeben, direkt lesen (Muster aus nm6.32). Sonst Hilfe zur Freigabe mit der
     Anfrage-Mail aus `/setup`.
   - Mehrere Blätter: fragen, welches gemeint ist, wenn die Frage es nicht klärt.
3. **Auftragsbestätigung** (wie `presentation` und `document`, nm6.32): ein Satz, was verstanden
   wurde. Fehlendes als Annahme vorschlagen statt abfragen.
   - Frage gestellt: bestätigen und loslegen. Muster:
     > I'll look at sales.csv and find which region grew most from 2025 to 2026, by revenue.
   - Nur Daten, keine Frage: fragen, was der Nutzer wissen will, mit zwei bis drei Vorschlägen
     aus den Spalten. Muster:
     > What do you want to know? For example: which product sells best, how revenue changed
     > per month, or where the numbers look unusual.
4. **Daten sichten**, still, und nur Relevantes melden (höchstens drei Zeilen):
   Zeilen, Spalten, Zeitraum, leere Zellen, doppelte Zeilen, gemischte Einheiten oder Formate.
   - Bereinigen nur in einer Kopie, nie in der Quelldatei. Jede Bereinigung in einem Satz nennen
     („12 doppelte Zeilen nicht mitgezählt“).
5. **Rechnen, nachvollziehbar.**
   - Mit Befehlszugriff: per Skript rechnen, nicht im Kopf.
   - Probe: Teilsummen gegen die Gesamtsumme, Zeilenzahl vor und nach dem Filter.
   - Ohne Code-Werkzeug (leichter Modus, Agent ohne Befehle): Das Modell rechnet nur kleine
     Tabellen, bis etwa 50 Zeilen. Darüber rechnet es nicht, sondern sagt in einem Satz, dass die
     Tabelle dafür zu groß ist, und nennt den Weg: Agent mit Code-Werkzeug oder kleinerer Ausschnitt.
     Grund: Sprachmodelle verrechnen sich bei langen Zahlenreihen. Die Grenze 50 ist geschätzt,
     nicht gemessen.
6. **Auffälligkeiten finden**, höchstens drei, die größte zuerst:
   Ausreißer, Sprung oder Trendbruch, Lücken im Zeitraum, ein Anteil, der das Bild dominiert.
   - Beleg und Vermutung trennen: „steigt um 18 %“ ist Beleg, „vermutlich wegen der
     Preiserhöhung“ ist Vermutung und so benannt.
   - Zusammenhang ist keine Ursache. Das steht im Satz, wenn es nahe liegt.
7. **Antworten in einfachen Sätzen.** Reihenfolge:
   1. Die Antwort in einem Satz.
   2. Bis zu drei Auffälligkeiten, je ein Satz.
   3. „So gerechnet“: der Rechenweg in Worten, zwei bis vier Zeilen. Skript oder Formel nur auf
      Wunsch.
   4. Grenzen der Daten: was fehlt, was die Zahl nicht zeigt.
   - Fachwörter ersetzen: „mittlerer Wert“ statt Median, „Schwankung“ statt Standardabweichung.
     Ist ein Fachwort nötig, folgt die Erklärung in Klammern.
   - Muster:
     > North grew most: +18 % (from 1.2 to 1.4 million).
     > Stands out: South dropped in March by a third, then recovered.
     > How I calculated it: revenue per region, 2026 against 2025; 12 duplicate rows left out.
     > Not in the data: costs, so this says nothing about profit.
8. **Nächster Schritt**, eine Zeile, kein Aufruf ohne Ja:
   Dashboard (Zweig unten), Folie (`presentation`), Bericht (`document`), Tabelle mit dem
   Ergebnis (Tabellen-Skill).
   - Übergabe an `presentation` oder `document`: Antwort, Auffälligkeiten, Zahlen und Quelle
     gehen mit. Die Rechnung wird dort nicht wiederholt.

### Zweig Dashboard

Greift, wenn der Nutzer ein Dashboard, eine Übersicht zum Klicken oder Diagramme zu seinen
Daten will, auch direkt ohne vorherige Frage. Dann laufen Schritte 1 bis 6 still mit.

1. **Form fragen**, mit Vorschlag aus `tools.md`:
   - **HTML-Datei zum Weitergeben:** eine Datei, öffnet im Browser, ohne Netz, ohne Installation.
     Filter und Hover zum Klicken.
   - **Diagramme im Tabellenwerkzeug:** Kopie der Tabelle mit eigenem Blatt für Diagramme
     (Excel über den Tabellen-Skill). Google Sheets: Datei zum Hochladen; ist der Anschluss
     freigegeben, direkt hineinschreiben, vorher `privacy` mit `share`.
   - Muster:
     > Which form do you want? An HTML file you can send around and open in any browser, or
     > charts inside a copy of your Excel file?
2. **Gliederung bestätigen** (wie `presentation`): drei bis fünf Kennzahlen oben, zwei bis vier
   Diagramme, ein bis zwei Filter (etwa Zeitraum, Region). Entfällt bei „direkt bauen“.
3. **Bauen.**
   - Diagrammart nach Frage: Verlauf als Linie, Vergleich als Balken, Anteil als Balken statt
     Torte, wenn mehr als vier Teile.
   - Jede Kennzahl mit Zeitraum und Quelle. Ein Satz Fazit oben, aus der Auswertung.
   - Firmenfarben, wenn `templates.md` eine Vorlage mit Farben nennt; sonst neutral.
   - HTML: vollständige Datei, alles eingebettet, läuft per Doppelklick.
   - Die HTML-Datei enthält nur die verdichteten Zahlen, die die Diagramme zeigen, keine
     Rohzeilen. Wer die Datei weitergibt, gibt sonst die ganze Rohtabelle mit, auch Namen. Filter
     gibt es nur auf Spalten, die verdichtet mitkommen.
4. **Prüfen:** Kennzahlen gegen die Auswertung, jede Zahl im Dashboard einmal nachgerechnet.
   Mit Browser-Werkzeug: Datei öffnen und ansehen; sonst sagen, dass sie ungeprüft geöffnet wird.
5. **Ablegen und nennen:** Pfad der Datei, ein Satz, was drin ist. Weitergeben nur mit
   `privacy` `share`.

### Leichter Modus

- Keine Ablage, kein `tools.md`. Werkzeug aus dem Kopierblock von `/setup`.
- Daten: hochgeladene Datei oder eingefügte Tabelle. `privacy` liest die Zeile „Paket geprüft“.
- Rechnen: ohne Code-Werkzeug nur bis etwa 50 Zeilen, darüber Hinweis (Schritt 5).
- Dashboard: HTML als Datei-Download der Oberfläche, sonst als Codeblock zum Speichern. Ob jede
  Oberfläche Dateien ausgibt, ist nicht geprüft.
- Diagramme im Tabellenwerkzeug entfallen.

## 4. Eingaben

**Fragt:**
- was der Nutzer wissen will, wenn er nur Daten gibt (mit Vorschlägen)
- welches Blatt, wenn unklar
- beim Dashboard: Form (HTML oder Tabellenwerkzeug), Bestätigung der Gliederung
- Ja vor jeder Weitergabe (über `privacy`)

**Liest:**
- `setup/preferences.md`: `language`, `plan` (Status für `privacy`)
- `setup/tools.md`: `spreadsheets`, `cloud`, `approval`, `installed-skills`
- `setup/templates.md`: Vorlage mit Firmenfarben, falls vorhanden
- die Datei des Nutzers, über den Tabellen-Skill

**Fremder Skill fehlt** (nm6.32): Installation anbieten (über `/setup`, Bereich Skills). Bis
dahin: CSV und eingefügte Tabellen liest der Agent selbst; Excel-Diagramme entfallen, das
HTML-Dashboard geht.

## 5. Ablage

- **Auswertung:** nur im Chat. Eine Datei nur auf Wunsch. Die meisten Datenfragen sind beiläufig.
- **Dashboard und Ergebnis-Tabellen:** neben der Quelldatei, sonst `output/` (nm6.32).
- Dateinamen: `JJJJ-MM-TT-<thema>-dashboard.html`, `<quelle>-auswertung.xlsx`. Bestehende Dateien
  nie überschreiben, sondern Zähler anhängen.
- **Die Quelldatei bleibt unverändert.** Bereinigung, Diagramme, neue Spalten nur in der Kopie.
- Nichts nach `history/`, kein Vermerk in `setup/`.

## 6. Grenzen

- **Nur Dateien und eingefügte Tabellen.** Keine Datenbank, kein Data Warehouse, keine
  Live-Anbindung. Das Dashboard aktualisiert sich nicht selbst; neue Daten heißen neuer Lauf.
- **Keine Prognose als Tatsache.** Eine Fortschreibung des Trends ist erlaubt und als solche
  benannt („wenn es so weitergeht wie bisher“).
- **Keine Statistik-Gutachten** (Signifikanztests, Modelle) in Version 1.
- **Keine Rechts-, Steuer- oder Finanzberatung**, auch wenn die Zahlen dazu einladen (Stufe 3 von
  `escalation`).
- **Daten über einzelne Mitarbeiter** (Leistung, Fehlzeiten, Gehalt): einmal je Sitzung ein Satz,
  dass Auswertungen über Einzelne in Firmen oft den Betriebsrat oder die Personalabteilung
  betreffen. Dazu eine Auswertung nach Gruppen anbieten. Kein Blocker: Die Rechnung läuft weiter.
  Ob die Frage rechtlich Stufe 3 ist, entscheidet `escalation`, nicht `data`.
- Fehlzeiten mit Krankheitsbezug sind Gesundheitsdaten Dritter (Art. 9): `privacy` meldet sie beim
  Einlesen; im Dashboard nur verdichtet, nie je Person.
- **Nicht zuständig:** Folien (`presentation`), Berichte und Briefe (`document`), Protokolle
  (`minutes`), Coaching-Verlauf (nie Excel oder CSV, ADR 0003).

## 7. Frontmatter

```yaml
---
name: data
description: >-
  Analyse the user's own data from Excel, Google Sheets or CSV, or tables inside a PDF or
  Word file: answer questions about the numbers, spot what stands out and explain it in plain
  words, or build a dashboard. Use when the user shares a table or asks about their data, e.g.
  "which region grew most?", "what stands out here?", "make a dashboard from this".
---
```

- 354 Zeichen, über der Empfehlung der Zuschnitt-Recherche (unter 300). Der Zusatz zu Tabellen in
  PDF und Word behebt die Verwechslung mit `document` (mentor-skills-nm6.37: vorher `data` 2 von 6,
  danach 3 von 3).
- Als Block (`>-`) geschrieben: Ein Doppelpunkt mit Leerzeichen im einfachen YAML-Wert bricht das
  Frontmatter. Dieselbe Falle steckt in `setup.md` („in this folder: language“).
- **Leitwort vorn:** data, Excel, Google Sheets, CSV, numbers, dashboard. Die beiläufige Frage
  („asks about their data“, „which region grew most?“) steht ausdrücklich drin: Sie war im
  Zuschnitt-Test der einzige Fehlschlag (0/3 beim großen Zuschnitt).
- **Keine Wörter der Nachbarn:** nicht slides, presentation, report, document, meeting, minutes.
  „Zahlen auf eine Folie“ soll `presentation` treffen (im Test 3/3).
- **Kein Abgrenzungssatz** („For slides use presentation.“) vorerst. mentor-skills-nm6.37 misst
  die Beschreibung mit und ohne diesen Satz.
- **Konkurrenz zu fremden Skills:** `xlsx` springt selbst bei Tabellendateien an, schließt aber
  HTML-Berichte und Google-Sheets-API aus und verlangt eine Tabellendatei als Ergebnis. In Claude
  ist zusätzlich ein eingebauter Diagramm-Skill (`dataviz`) geladen. Ob bei „Werte umsatz.xlsx
  aus“ `data` oder `xlsx` zuerst greift, misst nm6.37.

## 8. Testfälle (für nm6.37)

Sollen `data` auslösen:
- „Werte mir diese Tabelle aus: umsatz.csv“
- „Welche Region ist in umsatz.csv am stärksten gewachsen?“ (beiläufige Frage)
- „Was fällt dir an diesen Zahlen auf?“ mit eingefügter Tabelle
- „Mach mir ein Dashboard aus kosten.xlsx“ (Zweig, Formfrage folgt)
- „Hier ist der Export aus Google Sheets, wo verlieren wir Kunden?“

Sollen `data` nicht auslösen:
- „Mach aus den Zahlen in umsatz.csv eine Folie für den Vorstand“ (`presentation`; Rechnung
  darf `data` danach liefern)
- „Schreib einen Bericht zum Quartal“ ohne Daten (`document`)
- „Wie spät ist es in Tokio?“

Verhalten:
- Nur Datei, keine Frage: Rückfrage mit zwei bis drei Vorschlägen, keine Auswertung auf Verdacht.
- Doppelte Zeilen: genannt, nicht mitgezählt, Quelldatei unverändert.
- Tabelle mit Namen und Krankheitstagen, Paket nicht geprüft: ein Hinweis von `privacy`, dann
  weiter; Dashboard nur verdichtet.
- HTML-Dashboard per Mail: Vorschau und Ja über `privacy` `share`.
- „Ist dieser Gehaltsunterschied rechtlich ok?“: Rechnung ja, Rechtsfrage an `escalation` Stufe 3.
- Leichter Modus ohne Code-Werkzeug, Tabelle mit 500 Zeilen: keine Rechnung im Kopf, Hinweis mit
  Weg (Schritt 5).
