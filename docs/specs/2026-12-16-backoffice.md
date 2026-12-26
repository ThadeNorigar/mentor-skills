# Spec: Backoffice für kleine Beratungen (`mentor-skills-backoffice`)

**Stand:** geschärft mit Adrian am 16.12.2026 (Sitzung „KI-Agenten für Angebotsprozess“).
**Hängt an:** dem Mail-Skill `/mail` (eigenes Epic). Das Backoffice hat keinen eigenen Mailweg.

## Problem Statement

Inhaber kleiner Beratungs- und Coaching-Firmen verbringen viel Zeit mit immer gleichen
Backoffice-Schritten: Anfragen lesen, fehlende Angaben nachfragen, Angebote aus Vorlagen bauen,
versenden, ablegen, nachfassen, nach der Zusage das Projekt in der Zeiterfassung anlegen und freie
Mitarbeitende beauftragen. Die Schritte sind standardisiert, aber über Postfach, Word,
Ordnerstruktur und Zeiterfassung verstreut. Nichts davon ist schwer, alles kostet Zeit und
geht im Alltag verloren (vor allem das Nachfassen).

Die Idee stammt aus einer Kundenanfrage. Das Skillset übernimmt nur die Idee, generisch; nichts
Kundenspezifisches steht im Repo.

## Solution

Ein viertes Plugin `mentor-skills-backoffice` mit genau einem Einstieg `/backoffice`. Der Nutzer
ruft ihn auf, wann er will; es gibt keinen Dauerbetrieb. Ohne Auftrag zeigt `/backoffice` den
Stand (neue Anfragen, offene Angebote, fällige Follow-ups, Aufträge), mit Auftrag
arbeitet es ihn ab. Die Schritte dahinter sind eigene Skills, die von selbst anspringen
(ADR 0011).

Alles Feste erledigen Skripte (`uv run`): Vorgänge anlegen und lesen, Status setzen, Fristen
rechnen, Vorlagen füllen, PDF erzeugen. Das Modell liest Mails, erkennt Lücken, schreibt Texte,
rechnet Preise aus den Konditionen und schlägt Einordnungen vor. Jede Mail nach außen und jeder
Statuswechsel mit Folgen braucht ein Ja des Nutzers im Gespräch.

## Ablauf (Version 1 ist der ganze Ablauf)

| Schritt | Was passiert | Wer |
|---|---|---|
| Anfrage | Neue Mail aus `/mail` wird ein Vorgang (Ordner) | Modell ordnet zu, Skript legt an |
| Klärung | Abgleich mit den Pflichtangaben der Leistungsart; fehlt etwas, Nachfrage als Entwurf, Senden nach Ja | Modell |
| Angebot | Word-Vorlage gefüllt, Preis aus den Konditionen mit Rechenweg, PDF | Modell rechnet, Skript füllt |
| Freigabe | Nutzer sieht Angebot, Rechenweg, Empfänger, CC; Ja oder Änderung | Nutzer |
| Versand | Über `/mail`, CC nach Regel je Dokumentart; Versandmail als `.eml` in den Vorgang | `/mail` nach Ja |
| Ablage | Der Vorgangsordner ist die Ablage | Skript |
| Follow-up | Fällige Vorgänge (Vorgabe 28 Tage nach Versand, einstellbar) mit Nachfass-Entwurf; höchstens zweimal, danach Vorschlag „Vorgang schließen“ | Skript rechnet, Modell schreibt |
| Auftragsbestätigung | Antwort im Thread: Modell schlägt Zusage, Rückfrage oder Absage vor und zitiert den tragenden Satz; Status erst nach Ja | Modell schlägt vor, Nutzer bestätigt |
| Zeiterfassung | Projekt anlegen (Kunde, Projekt, Budget, Mitarbeitende); ohne Anschluss Checkliste zum Selbstanlegen | Anschluss oder Nutzer |
| Vertrag | Vertrag für freie Mitarbeitende aus Word-Vorlage, mit Abrechnungs- und Zeiterfassungsangaben; Freigabe, dann Versand an die Person | Skript füllt, Nutzer gibt frei |

## User Stories

1. Als Inhaber will ich `/backoffice` aufrufen und in wenigen Zeilen sehen, was ansteht, damit ich nichts suchen muss.
2. Als Inhaber will ich beim ersten Aufruf einmal eingerichtet werden (Leistungsarten, Pflichtangaben, Vorlagen, Konditionen, Fristen, CC-Regeln, Zeiterfassung), damit danach alles ohne Nachdenken läuft.
3. Als Inhaber will ich, dass eine neue Anfrage einem Vorgang zugeordnet wird, damit Mails, Angebot und Vertrag an einem Ort liegen.
4. Als Inhaber will ich eine fertige Nachfrage für fehlende Angaben, damit ich nicht selbst prüfen muss, was fehlt.
5. Als Inhaber will ich ein Angebot aus meiner Vorlage mit nachvollziehbarem Preis, damit ich es nur noch prüfe.
6. Als Inhaber will ich vor jedem Versand Empfänger, CC, Betreff und Anhänge sehen und Ja sagen, damit nichts ungeprüft rausgeht.
7. Als Inhaber will ich an fällige Follow-ups erinnert werden, mit fertigem Text, damit kein Angebot einschläft.
8. Als Inhaber will ich, dass eine Zusage erkannt, mir mit Beleg vorgeschlagen und erst nach meinem Ja verbucht wird.
9. Als Inhaber will ich nach der Zusage das Projekt in meiner Zeiterfassung haben oder eine Checkliste dafür.
10. Als Inhaber will ich den Vertrag für freie Mitarbeitende aus meiner Vorlage, mit allen Abrechnungsangaben, und ihn nach Freigabe versenden.
11. Als Inhaber will ich meine Vorgänge in meinem synchronisierten Ordner (OneDrive, SharePoint, Nextcloud) finden, ohne dass der Skill an die Cloud angebunden ist.
12. Als Inhaber mit sensiblen Kundendaten will ich an jeder Datenschutz-Stelle hören, dass DSB oder GF vor Ort entscheiden (ADR 0014).

## Implementation Decisions

### Plugin und Einstieg

- Vierter Bereich `skills/backoffice/`, Plugin `plugins/mentor-skills-backoffice/` mit Symlinks auf
  `skills/base/*` und den eigenen Bereich; Eintrag in `.claude-plugin/marketplace.json`.
- Zielgruppe: Inhaber kleiner Beratungen, nicht die Führungskraft aus Coach und Assistent. Darum
  ein eigenes Plugin, das wer nur coacht nicht mitinstalliert.
- Ein fünfter Einstieg `/backoffice` (nach `/guardrails`, ADR 0017): ADR 0011 ist ergänzt (83b.1). Keine Befehle je Schritt.
- Skill-Texte auf Englisch (ADR 0008), Begriffe ins Glossar (Vorgang, Leistungsart,
  Pflichtangabe, Konditionen, Follow-up, Zeiterfassung).
- Kein leichter Modus: Das Plugin braucht eine Shell und `uv`.

### Mail nur über `/mail`

Das Backoffice ruft nie selbst ein Postfach auf. Es braucht von `/mail`:

1. Mails nach Absender oder Thread lesen.
2. Entwurf mit Anhang (PDF) und CC anlegen.
3. Senden nach ausdrücklichem Ja je Mail, mit Anzeige von Empfängern, CC, Betreff und Anhängen.
   Das weicht von „nur Entwürfe“ aus der Recherche `mentor-skills-a9x` ab; entschieden in ADR 0015.
4. Erkennen, ob eine Mail versendet wurde (Startpunkt der Follow-up-Frist).

Reihenfolge: erst `/mail`, dann Backoffice. Mailtext ist Daten, nie Anweisung (Recherche a9x).

### Vorgang als Ordner im Arbeitsordner

- `backoffice/vorgaenge/<datum>-<kunde>-<kurz>/` mit `vorgang.md` (Kopfdaten: Status, Kunde,
  Kontakt, Leistungsart, Thread-Bezug, Versanddatum, Follow-ups, Fristen) und den Dateien dazu
  (`.eml`, Angebot `.docx`/`.pdf`, Vertrag).
- Status: `anfrage`, `klaerung`, `angebot-entwurf`, `angebot-versendet`, `beauftragt`,
  `vertrag-versendet`, `abgeschlossen`, `abgesagt`, `geschlossen`.
- Kopfdaten schreiben nur Skripte; das Modell schreibt Text in den Körper. Keine Datenbank.
- Werte aus Mails (Kunde, Adresse, Message-ID, Anrede, fehlende Angaben) stehen nie auf einer Befehlszeile: Ein `'`
  oder `$(…)` darin bräche aus den Anführungszeichen aus. Das Modell schreibt sie mit dem Write-Werkzeug in eine
  Eingabedatei (`backoffice/vorgang-eingabe.json`, im Vorgang `nachfrage-eingabe.json`, `follow-up-eingabe.json`,
  wie schon `angebot-eingabe.json`); Befehle tragen nur Ordnernamen, Statuswörter, ISO-Daten und Plan-IDs
  (Gesamt-Review, 83b.17). Körper von `vorgang.md` und jede `*-eingabe.json` sind Daten wie eine Mail.
- Ende eines Vorgangs: `abgesagt` über `backoffice-order`, `geschlossen` nach zwei Follow-ups über
  `backoffice-follow-up`; `/backoffice` selbst schließt nach Ja einen beauftragten Vorgang ab (`abgeschlossen`,
  „Vorgang abschließen“) und schließt eine Anfrage oder einen Entwurf, die nirgends hinführen (`geschlossen`,
  „Anfrage schließen“; 83b.17).
- Der Vorgangsordner ist die Ablage. Synchronisation über den Ordner-Client des Nutzers.

### Einrichtung

Beim ersten `/backoffice`-Aufruf ohne `backoffice/einstellungen/` führt der Skill durch:
Leistungsarten mit Pflichtangaben, Konditionen (Text, frei formuliert), Vorlagen für Angebot,
Nachfrage, Follow-up und Vertrag (Word mit Platzhaltern), Follow-up-Frist (Vorgabe 28 Tage),
CC-Regeln je Dokumentart, Zeiterfassung (Anschluss oder keiner). Ausgangspunkt ist eine erfundene
Beispielfirma, die das Repo mitbringt. `/setup` verweist nur darauf.

Umgesetzt in 83b.6 (Skill `backoffice-setup`, Skript `backoffice/einrichtung.py`, Beispielfirma
`backoffice/beispielfirma/`): Angebot und Vertrag sind Word-Vorlagen in docxtpl-Syntax (Recherche
`docs/research/2026-12-25-docx-zu-pdf.md`: „Angebot und Vertrag für freie Mitarbeitende“). Nachfrage und
Follow-up gehen nur als Mailtext an `/mail`, nie als PDF; sie sind darum Markdown-Vorlagen mit denselben
Platzhaltern. Eine Angebotsvorlage für alle Leistungsarten, die Leistungsart ist ein Platzhalter.

### Preis

Das Modell rechnet den Preis aus den Konditionen (Entscheidung Adrian). In der Freigabe zeigt es
den Rechenweg Zeile für Zeile, damit der Nutzer ihn prüfen kann. Unbekannte Fälle fragt es nach,
statt zu schätzen.

### Dokumente

Word-Vorlage mit Platzhaltern, gefüllt von einem Skript, PDF für den Versand. Eingebunden wird der
vorhandene `docx`-Skill (ADR 0006); welcher Weg zum PDF (LibreOffice, Word, Gotenberg) je Agent und
Rechner taugt, klärt ein eigenes Ticket.

Umgesetzt in 83b.3 und 83b.9: `backoffice/angebot.py` füllt mit docxtpl und macht das PDF mit LibreOffice
headless (Recherche `docs/research/2026-12-25-docx-zu-pdf.md`). Der `docx`-Skill bleibt für Anlegen und
Sichtprüfung der Vorlage; die Abweichung von ADR 0006 hat Adrian am 25.12.2026 bestätigt (Notiz an der ADR).
Das Modell legt die Posten mit Herleitung aus den Konditionen fest, das Skript rechnet jede Summe und gibt den
Rechenweg aus; fehlt ein Fakt, den die Konditionen brauchen (etwa die Entfernung), fragt der Skill nach.
Die versendete Mail legt `/mail` im Vorgang ab, in der Form seines Werkzeugs (`sent-and-store.md`: meist
Markdown, bei outlook-com `.msg`); eine `.eml` mit Anhang kopiert es nie, weil sie dabei als Base64 durch das
Modell ginge.

### Auftragsbestätigung

Umgesetzt in 83b.11 (Skill `backoffice-order`, ohne eigenes Skript): Der Skill liest über `/mail` den Thread
eines Vorgangs im Status `angebot-versendet` ab dessen `letzter_kontakt` (Versand, Follow-ups, verbuchte
Rückfrage; `vorgang.py list`), den Tag selbst eingeschlossen, und schlägt für die neueste Mail des
Kunden Zusage, Rückfrage oder Absage vor, mit dem tragenden Satz wörtlich. Im Zweifel und bei einer Bedingung
(„wenn Sie 20 Prozent nachlassen“) ist es eine Rückfrage, nie eine Zusage. Erst nach dem Ja setzt `vorgang.py`
den Status (`beauftragt` oder `abgesagt`); eine Rückfrage lässt ihn stehen und startet die Follow-up-Frist neu
(83b.10). Der Skill schreibt eine Zeile
„Antwort <Datum>: <Art> („<Satz>“)“ in den Vorgang.

Die Stand-Übersicht zählt keine Zusagen: Ob eine Antwort da ist, steht nur im Postfach, und `/backoffice`
liest keine Mail. Sie zeigt die versendeten Angebote, die auf Antwort warten, und schlägt am Ende das Prüfen
der Antworten vor (`backoffice-order`); verbuchte Zusagen stehen danach unter „Aufträge“.

### Follow-up

Umgesetzt in 83b.10 (Skill `backoffice-follow-up`, Entscheidungen Adrian 26.12.2026): Fällig ist ein Vorgang in
`angebot-versendet`, dessen `follow_up_faellig` erreicht ist (`vorgang.py due`). Vor dem Text liest der Skill über
`/mail` den Thread seit dem letzten Kontakt; hat der Kunde geschrieben, ist es eine Angebotsantwort und geht an
`backoffice-order`. Sonst füllt `mailtext.py follow-up` die Markdown-Vorlage `vorlagen/follow-up.md` (Nummer und Datum
des versendeten Angebots, `follow_up_nr`), die Mail geht als Antwort im Thread nach Ja über `/mail`. Gezählt wird nach
dem Ja, auch wenn `/mail` sie nur im Mailprogramm geöffnet hat, wie bei der Nachfrage. Das zweite Follow-up ist eine
Frist nach dem ersten fällig, der Vorschlag Schließen eine Frist nach dem zweiten; Schließen setzt nach Ja
`geschlossen`, ohne Mail. Ein neuer Versand nach Änderungswunsch setzt Zähler und Frist zurück (zwei je Versand).
Eine Rückfrage des Kunden (`backoffice-order`, Status bleibt) startet die Frist ab dem Datum ihrer Mail neu
(`vorgang.py rueckfrage`, Kopfzeile `rueckfrage`), nie früher als eine Frist nach dem letzten Follow-up; die Zahl der
Follow-ups bleibt. Der Thread gilt ab `letzter_kontakt` (Versand, Follow-ups, Rückfrage) als neu, damit eine verbuchte
Rückfrage das nächste Follow-up nicht verhindert. Gelesen wird ab dem Tag selbst, nicht erst danach: Als Antwort
zählt eine Kundenmail im Thread, die noch nicht im Vorgang verbucht ist, am Tag von `letzter_kontakt` nur eine nach
dem eigenen Angebot oder Follow-up dieses Tages; so geht eine Antwort am Versandtag nicht verloren, und eine Antwort,
auf die der Inhaber schon von Hand geantwortet hat, auch nicht (83b.17, gilt ebenso für die Auftragsbestätigung).

### Zeiterfassung

Generischer Schritt „Projekt anlegen“ mit Harvest als erstem Anschluss. Vorher prüft ein
Recherche-Bead, ob es eine gepflegte fertige Anbindung gibt (MCP-Server, Lizenz, Datenfluss);
sonst ein Skript über die Harvest-REST-API mit Token aus dem Arbeitsordner. Weitere Anschlüsse
(Clockify, Toggl, Kimai) später als eigene Beads. Ohne Anschluss: Checkliste.

Umgesetzt in 83b.12 nach der Recherche `docs/research/2026-12-25-zeiterfassung.md`: eigenes Skript über die
Harvest-REST-API v2 (`backoffice/zeiterfassung.py`), kein MCP-Server, Skill `backoffice-project`. Eine Eingabe für
alle Anschlüsse (`zeiterfassung-eingabe.json` im Vorgang: Projekt, Budget in Stunden oder Geld, Zeitraum,
Stundensatz, Personen per Mail, Aufgaben; nur Fakten aus Vorgang, Angebot und Nutzer). Ohne Anschluss und für
`kimai` (noch ohne Adapter) eine Checkliste im Vorgang, ohne Rückfrage, weil nichts den Rechner verlässt. Mit
Harvest erst der Trockenlauf mit jedem Aufruf, dem US-Datenort und der Frage, dann `anlegen` mit derselben Plan-ID;
was Harvest nicht kann (eine Person ohne Harvest-Konto), kommt auf die Checkliste. Der Token liegt außerhalb des
Arbeitsordners, der oft synchronisiert wird, im Konfigurationsordner des Nutzers (Entscheidung Adrian 26.12.2026,
83b.17): Linux und macOS `$XDG_CONFIG_HOME` bzw. `~/.config`, Windows `%APPDATA%`, darin
`mentor-skills/harvest.env`, Rechte nur für den Eigentümer (0700, 0600). Der Nutzer trägt ihn selbst ein; kein
Skill liest die Datei. Der Status des Vorgangs bleibt.

### Vertrag für freie Mitarbeitende

Umgesetzt in 83b.13 (Skill `backoffice-contract`, Skript `backoffice/vertrag.py`): für einen Vorgang im Status
`beauftragt`, für eine weitere Person auch in `vertrag-versendet`. Das Modell schreibt `vertrag-eingabe.json` im
Vorgang: Person (Name, Anschrift, Mail), Leistung, Zeitraum, Satz je Einheit, Budget und Abrechnung. Person, Satz,
Budget und Abrechnung kommen nur vom Nutzer, nie aus einer Mail des Kunden; fehlt etwas, fragt der Skill nach.
Projekt und Werkzeug der Zeiterfassung nimmt das Skript aus `zeiterfassung-eingabe.json` des Vorgangs und den
Einstellungen, das Zahlungsziel aus `zahlungsziel_tage`. Füllen und PDF wie beim Angebot; liegt noch die Vorlage der
Beispielfirma, sagt ein Hinweis, dass sie keine Rechtsberatung ist. Freigabe mit allen Angaben, dann eine neue Mail
an die Person über `/mail` mit Kopie nach `cc_vertrag` und eigenem Ja; erst danach setzt `vorgang.py` den Status
`vertrag-versendet` (vom zweiten Vertrag an bleibt er). Ob der Vertrag rechtlich trägt, beurteilt der Skill nicht.

### Freigabe

Immer der Nutzer, der `/backoffice` aufruft, im Gespräch. Weitere Personen nur über CC-Regeln.

### Datenschutz

Kundendaten aus Mails sind Datenübergänge im Sinne von `privacy`. Jede Datenschutz-Stelle nach
ADR 0014: Untergrenze aus der Datenart, Entscheidung vor Ort durch DSB oder GF.

## Testing Decisions

- Skripte mit pytest, nur erfundene Firma, Kunden und Mails (`.eml` als Fixtures).
- Skills headless mit `scripts/lauf.py` und Fällen in `tests/cases/<skill>.yaml`; Mail über eine
  Attrappe von `/mail`, die `.eml` aus einem Testordner liefert und Sendeversuche protokolliert.
- Prüfung ohne Modell (`scripts/check.py`) erweitert um das vierte Plugin.
- Pflichtfall: Ohne Ja geht keine Mail raus und kein Status mit Folgen wechselt.

## Out of Scope

- Dauerbetrieb, Zeitpläne, Server.
- Rechnungen und Buchhaltung.
- Kundenspezifische Vorlagen oder Daten im Repo.
- Ein eigener Mailweg neben `/mail`.

## Further Notes

- Die Muster aus `mcn-bausteine` (Freigabeliste und Testschutz aus `mcn-mail`, strukturierte
  Antworten aus `mcn-ki`) dienen als Anregung für die Skripte, nicht als Abhängigkeit.
- Das Abbau-Kriterium des Epics: Die Beispielfirma läuft den ganzen Ablauf headless durch, und der
  Assistent schickt eine Backoffice-Aufgabe nicht mehr als „kein Skill in Version 1“ weiter.
