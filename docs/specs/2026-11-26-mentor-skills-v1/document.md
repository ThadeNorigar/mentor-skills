# Skill `document` (Plugin mentor-skills-assistant)

Dieser Anhang ist **ersetzt durch skills/assistant/document/SKILL.md** (mentor-skills-h9m.5, 30.11.2026). Gültig ist der
Skill-Text, die Testfälle stehen in tests/cases/document.yaml.

Beschreibung für Version 1, entschieden im Grilling mit Adrian am 26.11.2026 (Ticket
„Beschreibung von presentation und document“, mentor-skills-nm6.32). Quellen: ADR 0002, 0003,
0006, 0008, 0011; Beads nm6.2, nm6.7, nm6.8, nm6.12, nm6.14, nm6.24, nm6.25, nm6.28.

## Katalogzeile

Schreibt, überarbeitet, füllt aus, wandelt um oder liest mit Antwort: Brief, Memo, Bericht,
Konzept, Formular, als Word, PDF oder für Google Docs.

## Zweck

Ein Dokument ist hier ein **Schriftstück, das jemand liest**: Brief, Memo, Bericht, Konzept,
Stellungnahme. Der Skill deckt ab:

- **Neu schreiben** aus Stichpunkten, Mail-Verlauf oder Notizen, in der Firmenvorlage.
- **Überarbeiten** (kürzen, Ton ändern, kommentieren); fremde Dokumente mit sichtbaren Änderungen.
- **Ausfüllen** einer Vorlage oder eines PDF-Formulars.
- **Umwandeln** zwischen docx und PDF.
- **Lesen mit Antwort:** „Was will dieser Vertragsentwurf von mir, und was antworte ich?“ Reines
  Lesen ohne Ergebnis braucht den Skill nicht.

Dünne Hülle (ADR 0006): Der Skill bestätigt den Auftrag, wählt Werkzeug und Vorlage und ruft die
Bausteine auf. Die Dateiarbeit machen `docx` und `pdf`.

## description (Frontmatter)

```yaml
description: >-
  Use when the user wants a written document drafted, revised, filled in or converted:
  a letter, memo, report, concept paper, statement or form, as a Word, PDF or Google
  Docs file. Also use when the user hands over a written document to read and wants
  an answer or assessment from it. Restates the brief first, uses the company template.
  Not for slides (presentation), questions about tables or numbers, even inside a PDF
  (data), or notes from a
  meeting recording or transcript (minutes). If the user only names an upcoming
  conversation without saying what they want, ask once: write it down or rehearse
  (role-play); without role-play installed, offer a written conversation guide.
```

Leitwort: **Schriftstück** (written document). Die description zielt auf den Anlass; `docx` und
`pdf` ruft dieser Skill für die Datei auf. Ob er vor `docx`/`pdf` greift und nicht mit `data`
kollidiert (PDF voller Tabellen), prüft mentor-skills-nm6.37.

## Ablauf

1. **Anleitungen lesen:** `setup/tools.md` (Dokumente und Folien, Cloud-Freigabe),
   `templates.md`, `preferences.md`. Fehlen sie, ein Satz: Agent im Arbeitsordner öffnen oder
   `/setup` starten (ADR 0003); weiterarbeiten.
2. **Eingabedatei einlesen:** zuerst `privacy` (Datenübergang Einlesen; still bei geprüftem
   Paket, sonst ein Hinweis je Sitzung, nm6.8). Pages-Dateien: um Export nach .docx bitten.
3. **Auftragsbestätigung:** ein Satz, was der Agent verstanden hat, z. B. „Ich überarbeite den
   Vertragsentwurf mit sichtbaren Änderungen und schreibe dir eine Antwort an die Gegenseite,
   eine Seite, sachlicher Ton.“ Fehlendes (Empfänger, Zweck, Länge) als Annahme vorschlagen,
   nicht abfragen. Der Nutzer bestätigt oder korrigiert.
4. **Vorlage:** Firmenvorlage aus `templates.md` / `templates/` (Briefbogen,
   Berichtsformat). Ist `templates.md` leer, einmal fragen, Antwort vermerken, auch „keine“. Ohne
   Vorlage wählt `docx` das Aussehen selbst.
5. **Gliederung bestätigen** bei allem über einer Seite. Entfällt bei kurzem Brief oder Memo, bei
   fertigem Text und bei „direkt bauen“.
6. **Bauen:**
   - Word (.docx): `docx`. Überarbeitung eines fremden Dokuments mit Änderungsverfolgung, eigene
     Entwürfe ohne; die Auftragsbestätigung nennt es.
   - PDF: `pdf` zum Lesen, Ausfüllen, Zusammenführen, OCR. Neue PDFs entstehen als .docx und
     werden umgewandelt.
   - LibreOffice Writer: immer .docx, Writer öffnet sie; kein .odt.
   - Fehlt `docx` oder `pdf`: Installationsweg aus dem Skill-Katalog anbieten, nach Ja installiert
     der Agent. Lehnt der Nutzer ab: Text im Chat zum Einfügen.
7. **Ergebnis prüfen und zeigen:** Seitenbild ansehen, dann Pfad und in höchstens drei Sätzen,
   was drinsteht und was offen ist (Platzhalter, fehlende Zahlen).
8. **Cloud-Werkzeug (Google Docs, Word Online):**
   - Zuerst immer die .docx-Datei zum Hochladen.
   - Vermerkt `tools.md` den Cloud-Anschluss als freigegeben und eingerichtet, bietet der Skill
     an, direkt hineinzuschreiben; vorher `privacy` mit Vorschau und Ja (Weitergeben).
   - Steht dort „Freigabe offen“ oder „IT muss freigeben“, hilft der Skill bei der Freigabe:
     Verweis auf die Anfrage-Mail aus `/setup`, bei Bedarf neu erzeugt.
9. **Weitergeben** (Mail-Anhang, Cloud-Ordner, Freigabelink): vorher `privacy`, Vorschau der
   Personen- und Gesundheitsangaben, ein Ja je Weitergabe.
10. **Rechtliche Wirkung** (Kündigung, Abmahnung, Vertrag, Widerspruch): Text schreiben,
    `escalation` aufrufen, für die Prüfung an Fachleute verweisen. Keine Rechtsberatung.

**Leichter Modus** (nm6.14): Werkzeug und Sprache aus der Projekt-Anweisung. Bringt die
Chat-Oberfläche Datei-Skills mit, entsteht ein Download, sonst Text im Chat. Vorlagen lädt der
Nutzer je Gespräch hoch. `privacy` läuft gleich (nur Anweisungen).

## Eingaben

- Auftrag in eigenen Worten, getippt oder diktiert.
- Optional: Quelldatei (.docx, .pdf, .odt, Google-Docs-Export, Mail-Text), Stichpunkte,
  Beispieltext für den Ton.
- Aus `setup/`: Werkzeug, Cloud-Freigabe, Firmenvorlage, Sprache, Paket-Vermerk.

## Ablage

- Arbeitsergebnis (Glossar): neben der Quelldatei, ohne Quelle in `output/`. Behält
  Namen; Schutz ist die Vorschau vor der Weitergabe (nm6.8).
- **Nichts nach `history/`**: Dokumente sind kein Coaching-Verlauf.
- Bearbeitete Dateien bekommen einen neuen Namen (`<name>-v2.docx`), das Original bleibt.

## Grenzen

- Keine Folien (`presentation`), keine Tabellen- oder Zahlenauswertung (`data`), kein Protokoll
  aus Aufnahme oder Transkript (`minutes`). Keine Mail als eigener Skill in V1, kein Versand.
- Keine Rechtsberatung, keine Unterschrift, nichts im Namen des Nutzers.
- Keine Pseudonymisierung (`/anonymisieren` nach V1).
- Kein eigener Code für Dateiformate; kein .odt, kein Pages.
- Sucht keine Dateien auf der Platte, die der Nutzer nicht nennt.

## Fremde Skills

Aus github.com/anthropics/skills, Apache 2.0 (seit 06.11.2026, nm6.12), geprüft am 26.11.2026.
Verlinken und installieren, nicht kopieren.

| Skill | Stand | Kann | Braucht |
|---|---|---|---|
| `docx` | e4bb5d9, 16.11.2026 | Erstellen (docx-js), Lesen (pandoc), Bearbeiten im XML, Änderungsverfolgung, Kommentare, Seitenbild | npm `docx`, pandoc, LibreOffice, Poppler |
| `pdf` | 1780c5e, 14.11.2026 | Lesen, Tabellen auslesen, Zusammenführen, Teilen, Erstellen, Formulare, OCR | pypdf, pdfplumber, reportlab, qpdf; OCR pytesseract |

Cloud (nm6.25): Google Workspace MCP (offiziell, Developer Preview), Microsoft Work IQ
(Admin-Freigabe). Beide nur, wenn `tools.md` sie als freigegeben führt.

**Eigener Beitrag:** Auftragsbestätigung, Gliederung, Werkzeug und Vorlage aus den Anleitungen,
Cloud-Weg mit Freigabehilfe, Rückfall ohne Skill, Aufrufe von `privacy` und `escalation`, Ablage
und Kurzbericht. **Nicht nachgebaut:** XML-Bearbeitung, Änderungsverfolgung, Formulare, OCR,
Umwandlung.
