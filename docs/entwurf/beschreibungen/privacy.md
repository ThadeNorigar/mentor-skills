# Basis-Skill `privacy` (Datenschutz-Baustein)

Entschieden in mentor-skills-nm6.30 (26.11.2026), Grundlage mentor-skills-nm6.8

## 1. Zweck

- Schützt **Angaben über andere Personen** (Mitarbeiter, Kollegen, Befragte) und **besondere
  Kategorien nach Art. 9 DSGVO** an genau drei **Datenübergängen**: Einlesen, Ablegen, Weitergeben.
- Besondere Kategorien: Gesundheit, Religion, Gewerkschaft, Herkunft, sexuelle Orientierung,
  politische Meinung.
- Über andere Personen steht nur der Anlass, nie die Angabe.
- Eigene Angaben des Nutzers bleiben frei, außer Gesundheit: Die braucht ein einmaliges Ja.
- Getipptes im Gespräch prüft er nicht, das Modell hat es ohnehin. Wird es abgelegt oder
  weitergegeben, greift der jeweilige Übergang.
- Liefert den Satz zur Datenlage, den `/setup` bei jeder Ablagewahl nennt (ADR 0003).
- Benennt ehrlich: „Rolle statt Name“ ist **Pseudonymisierung, keine Anonymisierung**.

## 2. Bauform und Aufruf

- **Nur Anweisungen**, kein Skript, kein Presidio. Läuft in jedem Agenten gleich, auch im
  leichten Modus. Presidio kommt erst mit `/anonymisieren` (nach Version 1).
- **Eigener Skill** in `skills/basis/privacy/`, in beiden Plugins.
- **Vom Modell erreichbar, nicht gesperrt:** Nur so erreichen ihn andere Skills, auch die
  Einstiege `/setup`, `/assistant`, `/coach`.
- **Aufruf** an jedem Datenübergang als eigener Schritt im aufrufenden Skill:

  ```
  Before you read the file, call the Skill tool with "privacy" for the handover "read".
  Before you write to the coaching history, call the Skill tool with "privacy" for the handover "store".
  Before you send anything out, call the Skill tool with "privacy" for the handover "share".
  ```

- **Kurzregel als Rückfall:** Jeder Skill mit Datenübergängen trägt zusätzlich diese drei Zeilen,
  wie bei `escalation`. Vorlage:

  ```
  Privacy fallback (if the privacy skill did not load): Reading a file with other people's or
  special-category data (health, religion, union, origin, sexual orientation, politics) and no
  checked plan in preferences: say once per session that the user can ask you to check their AI access, then go on.
  Writing to the coaching history: other people as role, never name; their special-category data never, only the occasion; the user's own health only if the profile says health_consent: yes.
  Sending anything out: list the people and special-category data it contains, then wait for a yes for this one send.
  ```

- Ob der Aufruf in den Zielagenten anspringt, misst mentor-skills-nm6.37.

## 3. Verhalten je Datenübergang

### Einlesen (Datei, Transkript, Tabelle, Folie vom Nutzer)

- **Vermerk vorhanden:** still. Als Vermerk gilt
  - der Paket-Vermerk von `/ai-access` in `mentor/setup/preferences.md` mit Status `checked`,
  - auch eine Firmen-KI mit „vom Nutzer bestätigt“ (Status `checked`),
  - im leichten Modus die Zeile „Paket geprüft: <Name>, <Datum>“ im Kopierblock.
- **Vermerk fehlt:** Hinweis nur, wenn die Datei Angaben über andere Personen oder Art.-9-Angaben
  enthält. Einmal je Sitzung. Weitermachen bleibt erlaubt, kein Ja nötig.
- Der Hinweis nennt einen Satz in Nutzersprache, nicht den Befehl. Muster:

  > Kurz zum Datenschutz: In der Datei stehen Angaben über andere Personen. Ich weiß nicht,
  > ob dein KI-Zugang geprüft ist. Sag „prüf meinen KI-Zugang“, dann sehen wir nach.
  > Ich mache jetzt weiter.

### Ablegen (nur Coaching-Verlauf)

Gilt für Profil, Check-ins, Entwicklungsplan, Umfrage-Auswertung, Rollenspiel-Einträge in der Ablage aus
`mentor/setup/storage.md` (Voreinstellung `mentor/history/`).

- **Andere Personen:** Rolle statt Name („Teamleiterin Vertrieb“, „neuer Kollege im Einkauf“).
- **Kürzel-Liste** (Kürzel zu Name) führt der Nutzer selbst, wenn er will. Der Skill sagt das
  einmal und sagt dazu: Eine eindeutige Rolle macht die Person für Kenner erkennbar.
- **Art.-9-Angaben anderer:** nie, nur der Anlass („Ausfall im Team“, „Konflikt um Feiertage“).
- **Eigene Gesundheit:**
  - Ohne Profil: neutral („Belastung“, „gesundheitlich eingeschränkt“, „Auszeit“).
  - Gefragt wird einmal, beim Anlegen des Profils. Der Vermerk steht dort.
  - `health_consent: yes`: Gesundheit wird mitgeschrieben.
  - `health_consent: no`: neutral, keine erneute Frage. Der Nutzer kann es jederzeit selbst ändern.
  - Widerruf gilt ab dann. Alte Einträge werden nur auf Wunsch neutralisiert.
- **Eigene übrige Art.-9-Angaben:** frei.
- **Umfrage-Auswertung:** nennt Rollen, keine Einzelantworten mit Namen.
- Muster für die Frage beim Anlegen des Profils:

  > Soll ich Angaben zu deiner Gesundheit in deinem Verlauf festhalten?
  > Ja: Ich schreibe sie mit. Der Vermerk steht in deinem Profil, du kannst ihn jederzeit zurücknehmen.
  > Nein: Ich schreibe neutral „Belastung“. Ich frage nicht noch einmal.

- **Nicht betroffen:** Arbeitsergebnisse des Assistenten (Protokolle, Folien, Dokumente) behalten
  Namen. Ihr Schutz ist die Vorschau vor der Weitergabe.

### Weitergeben (Mail, Cloud-Werkzeug aus `tools.md`, Umfrage an Befragte)

- Vor jeder Weitergabe eine kurze Vorschau: welche Personen- und Art.-9-Angaben enthalten sind.
- Dann **ein Ja je Weitergabe**, kein Sammel-Ja. Auch wenn nichts gefunden wurde: Die Erkennung
  ohne Werkzeug ist unsicher.
- Kein Ja: nichts geht raus. Der Skill bietet an, Namen durch Rollen zu ersetzen oder Stellen zu streichen.
- Muster:

  > Bevor das rausgeht, an: Geschäftsführung (Mail)
  > - Personen: 3 Namen (Abschnitt 1 und 3), 1 Rolle
  > - Gesundheit: 1 Stelle („krankgeschrieben“, Abschnitt 2)
  > Senden? Ja / Erst ändern / Abbrechen

### Datenlage im Setup

- `/setup` ruft den Skill bei der Ablagewahl und bei der Cloud-Frage.
- Muster: „Dein Verlauf liegt dann in <Ort> bei <Anbieter> in <Land/Region>. Darin stehen deine
  Notizen; andere Personen nur als Rolle.“
- Liegt der Arbeitsordner in OneDrive oder iCloud: Hinweis, dass der Verlauf dann in der Cloud liegt.

## 4. Eingaben und gelesene Vermerke

- Art des Übergangs vom aufrufenden Skill: `read`, `store`, `share`.
- `mentor/setup/preferences.md`: Nutzersprache, Paket-Vermerk von `/ai-access` mit Status.
- `mentor/setup/storage.md`: Ort des Verlaufs, für den Satz zur Datenlage.
- `mentor/setup/tools.md`: Cloud-Werkzeuge und „Freigabe offen“, für die Weitergabe.
- Profil in der Ablage: `health_consent`.
- **Anleitungen fehlen:** ein Satz „Agent im Arbeitsordner öffnen oder `/setup` starten“, nichts
  suchen, nichts anlegen. Einlesen gilt dann als „Vermerk fehlt“.
- **Leichter Modus:** Vermerk nur über die Zeile im Kopierblock. Ablegen entfällt, es gibt keine Ablage.

## 5. Ablage

- `privacy` schreibt selbst nichts. Er gibt dem aufrufenden Skill vor, was dieser ablegt oder versendet.
- Einziger Vermerk: `health_consent: yes|no` und `health_consent_date` im Kopf des Profils,
  geschrieben vom aufrufenden Skill nach Anweisung aus `privacy`. Feldnamen englisch, Text in Nutzersprache.
- Keine Kürzel-Liste, keine Zuordnungstabelle (die gehört zu `/anonymisieren`).

## 6. Grenzen

- **Keine Rechtsberatung.** „Darf ich das?“ oder „Ist das DSGVO-konform?“ laufen über die
  Eskalationsregel an Menschen (Datenschutzbeauftragter, Anwalt).
- **Keine Garantie:** Erkennung per Modell, ohne Werkzeug. Nie „anonymisiert“ sagen, nur „Rolle
  statt Name“ bzw. „pseudonymisiert“.
- **Kein Blocker beim Einlesen:** Er weist hin, er hält nicht auf.
- **Keine Prüfung des Modell-Anbieters:** Das tut `/ai-access`.

### Begriffsliste für besondere Kategorien (Beispiele; das Modell erkennt auch Umschreibungen)

| Gruppe | Beispiele |
|---|---|
| Diagnosen, Krankheiten | Depression, Burn-out, Krebs, Diabetes, Migräne |
| Seelische Gesundheit, Behandlung | Therapie, Psychiater, Klinikaufenthalt, Panikattacken |
| Arbeitsunfähigkeit | krankgeschrieben, AU, Wiedereingliederung, Reha |
| Medikamente | Antidepressiva, Schlafmittel, Blutdrucktabletten |
| Sucht | Alkoholproblem, Entzug, Spielsucht |
| Behinderung | Schwerbehinderung, GdB, chronisch krank |
| Schwangerschaft | schwanger, Kinderwunschbehandlung, Fehlgeburt |
| Befunde | Blutwerte, Herzinfarkt, Operation, Befund |
| Religion, Weltanschauung | betet in der Pause, Kirchenaustritt, fastet im Ramadan |
| Gewerkschaft | im Betriebsrat für die Gewerkschaft, Gewerkschaftsmitglied |
| Herkunft | Geflüchtete aus …, „wegen ihrer Herkunft“ |
| Sexuelle Orientierung | schwul, lesbisch, Partnerin der Kollegin |
| Politische Meinung | Parteimitglied, wählt …, Demo gegen … |

- Kein Art.-9-Begriff: Stress, müde, viel Arbeit, schlechte Woche. Sie dienen als neutrale Ersatzwörter.
- Grenzfall: „Ich schlafe seit Wochen schlecht“ ist Befinden; „Schlafstörung, beim Arzt“ ist Gesundheit.

## 7. Frontmatter

```yaml
---
name: privacy
description: >-
  Data handover check for other people's data and special-category data (health,
  religion, union, origin, sexual orientation, politics). Other skills call it before reading a
  file the user provides, before writing to the coaching history, and before sending anything
  out (mail, cloud tool, survey). Also supplies the data-location note for setup.
---
```

- Kein `disable-model-invocation`, kein `policy`-Block in `agents/openai.yaml`: Sonst erreicht ihn
  kein anderer Skill. `agents/openai.yaml` trägt nur `interface.display_name` und `short_description`.
- **Selbststart: nein.** Kein Skill verlässt sich darauf, jeder ruft ihn ausdrücklich auf. Die
  Beschreibung nennt keine Auslöser des Nutzers, damit sie nicht mit `escalation` und `ai-access`
  um dieselben Sätze konkurriert.
