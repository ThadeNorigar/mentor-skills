# Coach-Skill `check-in` (wöchentliche Kurzsitzung mit Wochenexperiment)

Entschieden in mentor-skills-nm6.35 (26.11.2026), Grundlage ADR 0003, ADR 0007, ADR 0011,
ADR 0012, mentor-skills-nm6.5, nm6.7, nm6.8, nm6.24, nm6.27, nm6.34, nm6.36.

## 1. Zweck

- Wöchentliche Kurzsitzung, etwa 10 Minuten. Der Nutzer wertet den Versuch der letzten Woche aus
  und setzt den nächsten (GLOSSARY „Check-in“).
- **Experimente gehen im Check-in auf** (nm6.27). Das Wochenvorhaben ist ein kleiner, befristeter
  Verhaltensversuch mit Vermutung, Versuch und Auswertung (GLOSSARY „Experiment“). Es gibt keinen
  eigenen Experiment-Skill.
- **Ein Versuch je Woche**, zum wichtigsten Ziel.
- Das Ergebnis ist zugleich der **Tagebucheintrag** (GLOSSARY „Tagebuch“).
- Liefert `pushback` die Belege für die Stufe: „dreimal in Folge gescheitert“ und „dreimal dieselbe
  Ursache außen in vier Wochen“ (pushback.md, Schritt 4). Die Ablage ist dafür gebaut (Abschnitt 5).
- Schreibt am Ende das **Profil** fort, wenn sich am Selbstbild etwas zeigt (nm6.27).
- Läuft **auch ohne Profil** und bietet danach `baseline` an (nm6.27).
- Fragt alle 28 Tage, ob der Spiegel noch hilft (ADR 0012, pushback.md Schritt 7).

## 2. Bauform und Aufruf

- Eigener Skill in `skills/coach/check-in/`, nur im Coach-Plugin.
- **Vom Modell erreichbar, nicht gesperrt:** kein `disable-model-invocation`, kein `policy`-Block
  in `agents/openai.yaml`, kein Eintrag in `opencode.json`. Sonst erreicht ihn `/coach` nicht
  (nm6.29, ADR 0002).
- **Springt selbst an** (ADR 0011), wenn der Nutzer seinen Wochenrückblick oder Wochenversuch nennt.
  Kein Zeit-Tor wie bei `baseline` und `development-plan`: Die Sitzung ist kurz (nm6.27).
  Sagt der Nutzer nicht ausdrücklich „Check-in“ oder Gleichbedeutendes („Die Woche war
  chaotisch“), fragt der Coach einmal kurz, ob jetzt der Check-in dran ist (Schritt 2).
- **Aufrufer:**
  - Selbststart bei passendem Satz, auch durch den Termintext der `.ics`-Datei („schreib
    ‚Check-in‘“, development-plan.md, Abschnitt 5, `DESCRIPTION`).
  - `/coach`, wenn der Nutzer den Check-in wählt.
  - Assistent-Skills rufen `check-in` nie auf.
- **Ruft auf:**
  - `pushback` zu Beginn (Erlaubnis, Stufe):

    ```
    Before you start coaching, call the Skill tool with "pushback".
    ```

  - `pushback` nach der Auswertung, um die Stufe mit dem neuen Ergebnis zu prüfen:

    ```
    After the debrief, call the Skill tool with "pushback" to re-check the level.
    ```

  - `pushback` für die Spiegel-Frage, nur wenn `pushback_mirror: on` und
    `pushback_mirror_review` 28 Tage oder älter ist:

    ```
    If the profile says pushback_mirror: on and pushback_mirror_review is 28 days old or more, call the Skill tool with "pushback" for the mirror review.
    ```

  - `escalation` fortlaufend, in jedem Schritt, sobald ein Zeichen fällt (escalation.md,
    Abschnitt 2):

    ```
    Whenever the user shows a sign listed in the escalation skill, call the Skill tool with "escalation" before you go on.
    ```

  - `privacy` an jedem Datenübergang (privacy.md, Abschnitt 2):

    ```
    Before you read the file, call the Skill tool with "privacy" for the handover "read".
    Before you write to the coaching history, call the Skill tool with "privacy" for the handover "store".
    ```

    Weitergeben („share“) kommt im Check-in nicht vor: Er verschickt nichts.
  - `baseline` nur nach Ja des Nutzers (Schritt 12), ohne Argument. `baseline` behält sein eigenes
    Zeit-Tor (baseline.md, Abschnitt 2, „Aufrufer“).
  - `development-plan` nur nach Ja des Nutzers zur Zeitfrage (Schritt 13), mit `time-confirmed`:

    ```
    Call the Skill tool with "development-plan" and the argument "time-confirmed".
    ```
- **Kurzregeln als Rückfall** im Skill-Text, wörtlich aus den Vorlagen:

  ```
  Escalation fallback (if the escalation skill did not load): If the user shows a plan to harm
  themselves or others, a medical emergency or acute violence, stop the task, name the local
  emergency number (112 in Europe) and stay in the conversation. Never invent a phone number.
  ```

  ```
  Privacy fallback (if the privacy skill did not load): Reading a file with other people's or
  special-category data (health, religion, union, origin, sexual orientation, politics) and no
  checked plan in preferences: say once per session that the user can ask you to check their AI access, then go on.
  Writing to the coaching history: other people as role, never name; their special-category data never, only the occasion; the user's own health only if the profile says health_consent: yes.
  Sending anything out: list the people and special-category data it contains, then wait for a yes for this one send.
  ```

- **Frontmatter:**

  ```yaml
  ---
  name: check-in
  description: Weekly ten-minute check-in that reviews last week's small leadership experiment
    (what happened, did the hypothesis hold, what got in the way) and sets the next one with a
    hypothesis. Use when the user wants their weekly check-in or to look back on their week;
    setting development goals is development-plan.
  ---
  ```

  - **Leitwort:** „weekly check-in“, „experiment“, „my week“. Abgrenzung: Ziele setzen ist
    `development-plan` („development goals“), Standort ist `baseline` („where I stand“), Gespräch
    üben ist `role-play`. „development goals“ steht hier nur als Abgrenzung am Satzende, wie in
    development-plan.md umgekehrt „Weekly experiments belong to check-in“.
  - Anspringen in Claude Code gemessen (mentor-skills-nm6.37: 162 von 168 Läufen richtig nach
    Schärfung), Codex und OpenCode ungemessen.

## 3. Ablauf

Zeitbudget etwa 10 Minuten: höchstens eine Nachfrage je Antwort, ein Versuch je Woche. Eine Frage
nach der anderen.

1. **Vorrang der Eskalationsregel.** Gilt in jedem Schritt. Fallen Zeichen, gilt zuerst
   `escalation`.
   - Stufe 1: Der Check-in endet. Nichts wird abgelegt (escalation.md, Abschnitt 7).
   - Stufe 2: Der Check-in ruht. Kein Check-in-Eintrag mit Inhalt; nur der Vermerk
     `type: referral` über `privacy` (Abschnitt 5).
   - Stufe 3: Der Check-in läuft am eigenen Anteil des Nutzers weiter.
2. **Startfrage bei Selbststart.** Nur wenn der Nutzer nicht ausdrücklich „Check-in“ gesagt hat.
   Die Wahl im Menü von `/coach` gilt als ausdrücklich (mentor-skills-nm6.31).
   Muster:
   > Wollen wir daraus deinen Check-in machen? Etwa zehn Minuten.

   Bei Nein: Die laufende Aufgabe geht weiter, nichts wird abgelegt.
3. **Setup lesen.** `setup/storage.md` (Ablageort, Voreinstellung `history/`),
   `setup/preferences.md` (`language`, `country`).
   - Fehlen die Anleitungen: ein Satz „Agent im Arbeitsordner öffnen oder `/setup` starten“.
     Nichts suchen, nichts anlegen (ADR 0003). Weiter im leichten Modus (Abschnitt 5).
   - Kein Schreibrecht: leichter Modus.
4. **Stand lesen,** je der neueste Eintrag:
   - Profil (`type: profile`), mit Kopf-Feldern `pushback_*`, `health_consent` (Profil-Format aus
     baseline.md, Abschnitt 5). Ein Eintrag mit `status: head-only` zählt als „kein Profil“ (wie
     baseline.md, Schritt 4), auch für Schritt 12 und `profile: none`.
   - Entwicklungsplan (`type: development-plan`, `status: active`): im Kopf `review_dates`,
     `survey_due`, `check_in`; im Rumpf je Ziel `## Goal 1`, `## Goal 2` mit `weekly_question`
     (development-plan.md, Abschnitt 5).
   - Die Check-ins der letzten 28 Tage (`type: check-in`), mindestens der letzte.
   - Rollenspiele seit dem letzten Check-in (`type: role-play`).
   - Umfrage mit `status: sent` und erreichtem `evaluate_after` (stakeholder-survey.md,
     Abschnitt 5).
   - Offener Vermerk `type: referral`.
   - Fehlt das Profil, gelten die Voreinstellungen von `pushback`. Der Check-in läuft trotzdem.
5. **Nachfrage nach Stufe 2.** Liegt ein offener Vermerk `type: referral`: einmal fragen, ob der
   Nutzer Hilfe gefunden hat. Kein Nachweis, keine Vorwürfe (escalation.md, Abschnitt 4,
   „Wiedereinstieg“). Danach den Vermerk schließen (`status: closed`, über `privacy`) und weiter.
   Zeigen sich die Zeichen wieder, gilt Schritt 1.
6. **Gegenwind.** `pushback` aufrufen (erste Aufrufzeile, Abschnitt 2). Bei Nein zur Erlaubnis
   bricht der Check-in ab (pushback.md, Schritt 3). „Heute nur zuhören“ regelt `pushback`; die
   Fragen laufen dann ohne Widerspruch weiter.
7. **Auswertung des letzten Versuchs.** Grundlage ist `## Next experiment` aus dem letzten
   Check-in. Der Plan setzt kein Wochenvorhaben (development-plan.md, Schritt 11).
   - Gibt es keinen Versuch (erster Check-in, auch der erste nach einem Plan): `result: none`,
     weiter mit 9; dort setzt der Check-in den ersten Versuch.
   - **Lücke:** Liegt der letzte Check-in mehr als 13 Tage zurück, ein Satz ohne Vorwurf, dann
     fragen, ob der Versuch trotzdem lief. Weiß der Nutzer es nicht: `result: gap`. Eine Lücke
     zählt nicht als gescheitert und unterbricht die Folge nicht.
   - Die vier Fragen, je eine:
     1. **Vorhaben:** Der Coach nennt den Versuch und die Vermutung aus dem letzten Eintrag. Muster:
        > Dein Versuch war: im Montags-Jour-fixe drei Fragen stellen, bevor du deine Meinung
        > sagst. Deine Vermutung: Die Bereichsleiter bringen dann mehr eigene Vorschläge.
        > Wie ist es gelaufen?
     2. **Ergebnis:** gemacht, teilweise, verfehlt, nicht versucht. Daraus `result`.
     3. **Vermutung:** Hat sie gestimmt? Was hast du gesehen? Daraus `hypothesis_held`.
     4. **Mitnehmen:** ein Satz, was der Nutzer daraus lernt.
   - **Wochenfrage des Plans:** Hat das Ziel des Versuchs im Plan eine `weekly_question` (unter
     `## Goal N`), stellt der Coach sie mit der gemeinsamen Skala (Abschnitt 5). Daraus
     `check_score`.
   - **Rollenspiel:** Gab es seit dem letzten Check-in einen Eintrag `type: role-play`, darf der
     Coach daran anknüpfen: ob das geübte Gespräch stattfand und ob die Variante trug. Ein Satz,
     keine eigene Auswertung.
   - **Erklärung einordnen:** Begründet der Nutzer ein Scheitern oder Teilergebnis, ordnet der
     Coach die Erklärung still einer der drei Gruppen des Spiegel-Modells zu: Ursache außen,
     Abwertung innen, Wahl (ADR 0012). Daraus `cause_group` und `cause`.
     - `cause` ist ein freies, kurzes Stichwort in Nutzersprache, andere Personen als Rolle
       („Vertriebsleitung“, „Board-Termine“, „Zeitdruck“).
     - Passt die Ursache zu einem Stichwort aus den Check-ins der letzten 28 Tage, übernimmt der
       Coach dieses Stichwort wörtlich. Nur so kann `pushback` „dieselbe Ursache“ zählen.
     - Ist der Spiegel aus, nennt der Coach die Gruppe nicht. Ist er an, gilt `pushback`, Schritt 6.
8. **Stufe prüfen.** Nach der Auswertung ruft der Check-in `pushback` ein zweites Mal auf (zweite
   Aufrufzeile, Abschnitt 2). `pushback` zählt über die abgelegten Check-ins plus das eben
   erhobene Ergebnis (Zählregeln, Abschnitt 5). Hebt oder senkt er die Stufe, nennt er den Anlass
   im Gespräch. Entfällt bei `result: none`.
9. **Nächster Versuch.** Genau ein Versuch für die kommende Woche.
   - **Bezug:** das wichtigste Ziel. Mit Plan schlägt der Coach das Ziel vor, an dem der letzte
     Versuch hing, der Nutzer bestätigt oder wählt das andere. Ohne Plan: ein Engpass aus dem
     Profil oder das, was der Nutzer nennt.
   - **Wiederholen oder neu:** Ist der letzte Versuch gescheitert, fragt der Coach, ob der Nutzer
     ihn wiederholt, verkleinert oder ersetzt. Wiederholung behält die `experiment_id`.
     Verkleinert oder ersetzt bekommt eine neue.
   - **Vermutung:** Muster „Wenn ich <Verhalten> in <Lage>, dann <beobachtbare Wirkung>“.
   - **Versuch:** was, wann, wie oft. In einer Woche machbar, nur das eigene Verhalten.
   - **Zeichen:** woran der Nutzer merkt, ob die Vermutung stimmt. Mindestens ein Zeichen, das ein
     anderer sehen kann (ADR 0007).
   - **Gegenwind** nach aktueller Stufe, wenn der Versuch
     - zu groß für eine Woche ist,
     - von anderen abhängt („mein Team soll …“),
     - kein sichtbares Zeichen hat,
     - zum vierten Mal unverändert wiederholt wird.
10. **Spiegel-Frage.** Bedingung aus Abschnitt 2 erfüllt: `pushback` für die Spiegel-Frage
    aufrufen. `pushback` fragt, schaltet bei Nein ab und setzt das Datum neu (pushback.md,
    Schritt 7).
11. **Profil fortschreiben.** Hat der Check-in etwas Neues zu Stärken, Derailern, Engpässen oder
    Energie gezeigt: ein Satz, was sich im Profil ändert. Der Nutzer bestätigt oder lehnt ab.
    Muster:
    > Zweimal hast du gesagt, dass dir Fragen leichter fallen als Ansagen. Ich nehme das als
    > Stärke in dein Profil auf. Einverstanden?

    - Ja: `privacy` „store“, dann neuer Profil-Eintrag als vollständiger Stand, `source: check-in`,
      `## Changes` mit Anlass (baseline.md, Abschnitt 5: je Lauf eine neue Datei).
    - Nein: Das Profil bleibt, der Check-in-Eintrag vermerkt nichts dazu.
12. **Standort anbieten** (nur ohne Profil). Beim ersten Check-in ohne Profil als Frage, danach
    höchstens alle vier Wochen (`baseline_offered`, Abschnitt 5). Muster:
    > Mit einem Standort kann ich deine Versuche an deinen Zielen messen. Etwa 30 Minuten,
    > jetzt oder ein andermal?
13. **Anschluss-Hinweise,** je höchstens ein Satz, kein Aufruf ohne Ja:
    - Review-Datum des Plans erreicht: die Überprüfung anbieten, zuerst die Zeitfrage. Muster:
      > Dein Plan ist zur Überprüfung dran, etwa 30 Minuten. Passt das jetzt?

      Bei Ja `development-plan` mit `time-confirmed` aufrufen (Abschnitt 2), bei Nein ein Satz, wie
      es später startet.
    - `survey_due` erreicht: `stakeholder-survey` anbieten.
    - **Offene Umfrage:** `status: sent` und `evaluate_after` erreicht: einmal je Umfrage
      erwähnen, dass die Auswertung ansteht (`survey_reminded`, Abschnitt 5).
    - **Kein Wochentermin** (kein `check_in` im Plan, kein Plan): einmal anbieten, eine `.ics`-Datei
      für den wöchentlichen Check-in anzulegen (`ics_offered`, Abschnitt 5). Bei Ja fragt der Coach
      Wochentag und Uhrzeit und schreibt die Datei (Abschnitt 5, „`.ics`-Datei“).
    - **Serie ohne Plan abgelaufen** (`UNTIL` in `output/check-in.ics` erreicht, kein Plan): beim nächsten
      Check-in einmal einen neuen Termin anbieten (`ics_offered`).
14. **Ablegen.** Zusammenfassung in höchstens fünf Zeilen zeigen, mit vollem Dateipfad. Dann
    `privacy` „store“ aufrufen und den Check-in-Eintrag schreiben (Abschnitt 5). Abbruch vor diesem
    Schritt: Der Coach bietet an, das Bisherige abzulegen; der Eintrag trägt dann `status: partial`.

## 4. Eingaben

- **Fragt:** Start bei Selbststart; die vier Auswertungsfragen; Wochenfrage des Plans; nächster
  Versuch (Ziel, Vermutung, Versuch, Zeichen); Bestätigung der Profil-Änderung; Standort ja/nein;
  `.ics`-Datei ja/nein, dazu Wochentag und Uhrzeit. Über `pushback`: Erlaubnis, Spiegel-Frage.
  Über `escalation`: Klärfragen, Nachfrage nach Stufe 2.
- **Liest:**
  - `setup/storage.md`, `setup/preferences.md` (`language`, `country`).
  - Neuester Profil-Eintrag (Selbstbild, Kopf-Felder).
  - Aktiver Entwicklungsplan.
  - Check-ins der letzten 28 Tage.
  - Rollenspiele seit dem letzten Check-in (`type: role-play`: Anlass, Rolle, was gelang, Variante).
  - Umfragen mit `status: sent` (nur `status`, `evaluate_after`).
  - Offener Vermerk `type: referral`.
  - Optional eine Datei des Nutzers (etwa Notizen zur Woche), vorher `privacy` „read“.
  - Leichter Modus: die Check-in-Zeile und die Gegenwind-Zeile im Kopierblock, dazu der
    Plan-Block aus `development-plan` und der Profil-Block aus `baseline`, falls der Nutzer sie in
    der Projekt-Anweisung hat.
- **Liest nicht:** Inhalte der Umfrage-Auswertungen. Die liest `pushback` selbst.

## 5. Ablage

### Check-in-Eintrag

- **Ort:** Ablage aus `setup/storage.md`, Voreinstellung `history/`.
- **Datei:** `JJJJ-MM-TT-check-in.md`, eine Datei je Check-in (Regel aus `storage.md`, ADR 0003).
  Zwei Check-ins am selben Tag: Der Tageseintrag wird überschrieben, wie bei `baseline`.
- **Feldnamen und Überschriften englisch, Text in Nutzersprache** (nm6.7).
- **`privacy` vor dem Schreiben:** andere Personen nur als Rolle, auch in `cause`. Art.-9-Angaben
  anderer nie. Eigene Gesundheit nur bei `health_consent: yes`, sonst neutral („Belastung“).

**Kopf** (YAML-Frontmatter). Alles, was `pushback` zählt, steht hier, nicht im Fließtext:

| Feld | Werte | Zweck |
|---|---|---|
| `date` | Datum | Pflicht nach `storage.md`; Vier-Wochen-Fenster |
| `type` | `check-in` | dto. |
| `status` | `complete` / `partial` | Abbruch vor Schritt 14 |
| `profile` | Dateiname oder `none` (auch bei nur `status: head-only`) | ohne Profil erkennbar |
| `plan` | Dateiname oder `none` | Bezug zum aktiven Plan |
| `experiment_id` | Datum des Check-ins, der den ausgewerteten Versuch zuerst gesetzt hat; leer bei `result: none` | „dasselbe Wochenvorhaben dreimal in Folge“ |
| `goal` | `goal-1` / `goal-2` / `none` | „dasselbe Plan-Ziel dreimal in Folge“ |
| `result` | `done` / `partly` / `missed` / `not-tried` / `gap` / `none` | Zählung „gescheitert“ |
| `hypothesis_held` | `yes` / `no` / `unclear` | Auswertung der Vermutung |
| `check_score` | Wert der gemeinsamen Skala (unten); leer ohne `weekly_question` | Antwort auf die Wochenfrage; Vergleich mit dem Profil in der Überprüfung (development-plan.md, Schritt 6a) |
| `cause_group` | `outside` / `inside` / `choice` / `none` | „Ursache außen“ |
| `cause` | freies Stichwort in Nutzersprache, Rolle statt Name; leer bei `none` | „dieselbe Ursache“ |
| `role_play` | Dateiname des angeknüpften Rollenspiels oder leer | Bezug |
| `next_experiment_id` | wie `experiment_id`, für den neuen Versuch | Kette zur nächsten Woche |
| `next_goal` | `goal-1` / `goal-2` / `none` | dto. |
| `profile_updated` | `yes` / `no` | Verweis auf den neuen Profil-Eintrag |
| `baseline_offered` | `yes` / `no` | Standort-Angebot ohne Profil, alle vier Wochen |
| `survey_reminded` | Dateiname der Umfrage oder leer | Hinweis einmal je Umfrage |
| `ics_offered` | `yes` / `no` | `.ics`-Angebot einmal |

- **Leerwert:** Aufzählungsfelder nutzen `none`, wo die Tabelle es so nennt; freie Felder ohne
  Wert bleiben leer.
- **Ziele:** `goal-1` und `goal-2` sind `## Goal 1` und `## Goal 2` des aktiven Plans. Mit einem
  neuen Plan beginnt die Zählung von vorn; „dreimal in Folge“ zählt nur innerhalb
  eines Plans.

**Gemeinsame Skala** mit Selbstbild im Profil und Stakeholder-Umfrage, damit `pushback`
Abweichungen um eine Antwortstufe prüfen kann (nm6.36). Fünf Häufigkeitsstufen plus eine
Ausweichantwort; Feldwerte englisch, im Gespräch in Nutzersprache:

| Feldwert | Deutsch |
|---|---|
| `rarely` | selten |
| `sometimes` | manchmal |
| `often` | oft |
| `mostly` | meist |
| `almost-always` | fast immer |
| `cannot-judge` | kann ich nicht beurteilen |

`cannot-judge` zählt nicht als Stufe und geht in keinen Vergleich ein.

**Rumpf** (feste englische Überschriften, Text in Nutzersprache):

| Abschnitt | Inhalt |
|---|---|
| `## Last experiment` | Versuch und Vermutung der letzten Woche, wie damals festgehalten |
| `## What happened` | Ergebnis in ein, zwei Sätzen; die Erklärung des Nutzers, sinngemäß |
| `## Learning` | der Satz aus „Mitnehmen“ |
| `## Next experiment` | `hypothesis` (Vermutung), `experiment` (was, wann, wie oft), `signal` (Zeichen) |
| `## Notes` | optional: was sonst die Woche prägte, ohne Namen |

- **Zählregeln für `pushback`** (gelesen von `pushback`, nicht von `check-in` ausgewertet):
  - **Gescheitert** heißt `missed` oder `not-tried`. `partly` zählt nicht.
  - „Dreimal in Folge gescheitert“: drei aufeinanderfolgende Check-ins mit gescheitertem `result`
    und derselben `experiment_id` oder demselben `goal`. `none` und `gap` zählen nicht mit und
    unterbrechen die Folge nicht. `done` und `partly` unterbrechen sie.
  - „Dreimal dieselbe Ursache außen in vier Wochen“: drei Check-ins mit `date` in den letzten 28
    Tagen, `cause_group: outside` und wörtlich gleichem `cause`.
- **Nicht abgelegt:** Inhalt einer Eskalation, Zeichen, Stufe (escalation.md, Abschnitt 7);
  wörtliche Zitate Dritter; die Spiegel-Rückmeldungen im Gespräch.

### Verweis-Vermerk nach `escalation`

- Stufe 2 und 3: `check-in` schreibt nach `privacy` „store“ den neutralen Vermerk, wie
  `escalation` ihn vorgibt: `JJJJ-MM-TT-referral.md`, Kopf `date`, `type: referral`,
  `status: open` / `closed`, Text „Verweis empfohlen, Nachfrage offen“.
- Schritt 5 setzt `status: closed` nach der einen Nachfrage.
- Stufe 1 und Gewalt/Missbrauch: keine Spur.

### Profil

- Nur nach Ja in Schritt 11, im Format aus baseline.md, `source: check-in`.
- Kopf-Felder schreibt `pushback` selbst (pushback.md, Abschnitt 5). Ohne Profil legt `pushback`
  nach baseline.md einen Eintrag `status: head-only` an (baseline.md, Abschnitt 5).

### `.ics`-Datei

- Nur nach Ja in Schritt 13, ohne vorhandenen Wochentermin. Format, Ort (`output/check-in.ics`)
  und Termintext wie in development-plan.md, Abschnitt 5 „Kalendertermin“, ohne Ziel und ohne
  Person im Text.
- **Abweichung:** `UNTIL` ist 12 Wochen nach dem ersten Termin, weil es kein `horizon_end` gibt
  (Adrian, 26.11.2026). Nach Ablauf bietet der Check-in beim nächsten Check-in einmal einen neuen
  Termin an (Schritt 13).
- Entsteht später ein Plan, legt `development-plan` seine eigene Serie an; die alte läuft aus.

### Leichter Modus (keine Ablage)

- Der Check-in läuft vollständig. Am Ende gibt er aus:
  - die Zusammenfassung als Markdown-Block zum Selbst-Speichern,
  - **eine Zeile für den Kopierblock** aus `/setup`, die die vorige Check-in-Zeile ersetzt. Keine
    Zähler. Muster:
    > Check-in <Datum>: Versuch „<Versuch>“, Vermutung „<Vermutung>“, Ziel <Ziel>.
- Ein Satz, einmal: Ohne Ablage kennt der Coach nur, was im Block steht. Die Gegenwind-Schwellen
  aus den Check-ins wirken hier nicht.
- **Spiegel-Frage:** Die Gegenwind-Zeile aus `pushback` trägt das Datum der letzten Spiegel-Frage.
  Ist es 28 Tage oder älter, ruft der Check-in `pushback` für die Spiegel-Frage auf; `pushback`
  gibt die Zeile mit neuem Datum aus.
- `.ics`-Angebot wie oben; die Datei kommt auf dem Weg aus development-plan.md zum Nutzer.
- Keine Spur nach `escalation`, keine Nachfrage (escalation.md, Abschnitt 7).

## 6. Grenzen

- Etwa 10 Minuten, ein Versuch je Woche. Kein Ersatz für Standort oder Entwicklungsplan; legt
  keine Ziele fest und ändert den Plan nicht.
- Legt eine `.ics`-Datei nur an, wenn es keinen Wochentermin gibt und der Nutzer Ja sagt.
  Schreibt nie direkt in einen Kalender.
- Verschickt nichts, lädt niemanden ein.
- Wertet die Schwellen nicht selbst aus und ändert keine `pushback`-Felder; er liefert die Daten.
- Schreibt das Profil nur nach Bestätigung fort.
- Kein Gegenwind gegen die Person, nur gegen Sätze und Versuche (ADR 0012). Die stille Einordnung
  der Erklärung wird nur bei Spiegel an ausgesprochen.
- Versuche nur zum eigenen Verhalten des Nutzers, keine für andere.
- Wertet keine Umfrage aus und führt kein Rollenspiel; er knüpft nur an.
- Keine Diagnose, keine Therapie, keine Rechts- oder Finanzberatung (`escalation`).
- Ersetzt keinen fremden Blick (ADR 0007): Das Zeichen von außen prüft erst `stakeholder-survey`.
- Keine fremden Methoden- oder Markennamen, kein Material aus Mentor (CLAUDE.md, ADR 0004).

## 7. Offene Punkte

- **Schwellen im Praxistest prüfen:** Lücke ab 13 Tagen, Vier-Wochen-Fenster für Ursachen,
  Gegenwind ab der vierten unveränderten Wiederholung, Standort-Angebot alle vier Wochen. Gesetzt,
  nicht belegt, wie die Schwellen in pushback.md.
- **Gleiche Ursache per Wortgleichheit:** Ob das Modell frühere Stichworte zuverlässig wörtlich
  übernimmt, zeigt erst ein Test mit mehreren Wochen.
- **Anspringen:** in Claude Code gemessen (mentor-skills-nm6.37: 162 von 168 Läufen richtig nach
  Schärfung), Codex und OpenCode ungemessen.
