# Coach-Skill `role-play` (Rollenspiel)

Entschieden in mentor-skills-nm6.35 (26.11.2026), Grundlage ADR 0003, ADR 0007, ADR 0011,
ADR 0012, mentor-skills-nm6.7, nm6.8, nm6.24, nm6.27, nm6.36

## 1. Zweck

- Der Nutzer **bereitet ein schwieriges Gespräch vor und übt es**, bevor es stattfindet:
  Kritikgespräch mit einem Mitarbeiter, Verhandlung mit einem Kunden oder Lieferanten, Vorstand oder
  Aufsichtsrat mit kritischen Fragen, Trennungsgespräch.
- Auf Wunsch zuerst ein kurzer **Gesprächsleitfaden** (Ziel, Kernsatz, erwartete Einwände). Damit
  übernimmt `role-play` das „Vorbereiten“ aus ADR 0011.
- Dann spielt der Agent das **Gegenüber** realistisch, danach folgt eine **Auswertung**: was wirkte,
  was nicht, eine Variante zum erneuten Üben (`docs/entwurf/skill-uebersicht.html`, /rollenspiel).
- Sparring und Rollenspiel gehen mit KI allein, als Übung (Recherche
  `2026-11-17-executive-coaching.md`, Werkzeuge). Ablauf Lage, Rollenspiel, Nachbesprechung
  angelehnt an promptmetrics/coach-skill (MIT, Recherche `2026-11-16-bestehende-skillsets.md`), in
  eigenen Worten; Herkunft in `THIRD_PARTY_NOTICES.md`, falls Text übernommen wird.
- Sagt offen, was er nicht kann: Das gespielte Gegenüber ist eine Annahme des Nutzers, nicht die
  echte Person. Es ersetzt keinen fremden Blick (ADR 0007).

## 2. Bauform und Aufruf

- Eigener Skill in `skills/coach/role-play/`, nur im Coach-Plugin. Nur Anweisungen, kein Skript.
  Läuft auch im leichten Modus.
- **Springt von selbst an** (ADR 0011, nm6.27). Kein Einstieg, keine Sperre gegen Selbststart.
- **Läuft auch ohne Profil** und bietet `baseline` danach an (nm6.27, Schritt 10).
- **Kein Zeit-Tor** wie bei `baseline`: Wer üben will, hat den Moment selbst gewählt. Schritt 1
  nennt die Dauer (etwa 15 Minuten je Runde) in einem Satz.
- **Doppeldeutiger Satz** („Morgen habe ich ein schwieriges Gespräch“): Nach ADR 0011 fragt der
  Agent kurz „vorbereiten oder üben?“. Beides führt hierher: „vorbereiten“ zum Leitfaden
  (Schritt 3), „üben“ direkt zur Rolle; der Leitfaden bleibt dort ein Angebot.
- **Ruft auf:**
  - `escalation` fortlaufend, auch in der Rolle (nm6.36). Kurzregel als Rückfall wörtlich aus
    `escalation.md`.
  - `pushback` an drei Stellen:
    - **vor dem Spiel nur für die Erlaubnis** (Schritt 2). Bei Nein kein Spiel.
    - **in der Auswertung** für Stufe und Spiegel (Schritt 7). In der Rolle kein Gegenwind
      (ADR 0012).
    - **nach der Auswertung** zur Stufenprüfung (Schritt 9): Die Übung kann ein Beleg sein, etwa
      dieselbe Ursache außen. Gilt ebenso für `check-in` und `stakeholder-survey`.
  - `privacy` an jedem Datenübergang (nm6.8): Einlesen einer Datei (etwa Gesprächsnotiz,
    Zielvereinbarung), Ablegen. Kurzregel als Rückfall wörtlich aus `privacy.md`.
  - `baseline` am Ende, nur nach Ja, wenn kein Profil existiert.
- Aufrufzeilen im Skill-Text:

  ```
  Before the role-play starts, call the Skill tool with "pushback" for the permission only.
  Before you debrief the role-play, call the Skill tool with "pushback".
  After the debrief, call the Skill tool with "pushback" to check the level against new evidence.
  Before you read the file, call the Skill tool with "privacy" for the handover "read".
  Before you write to the coaching history, call the Skill tool with "privacy" for the handover "store".
  ```

### Frontmatter

```yaml
---
name: role-play
description: >-
  Prepare or rehearse a difficult conversation before it happens: an optional short guide (goal,
  key sentence, expected objections), then the agent plays the other side realistically (an
  employee hearing criticism, a negotiating partner, a sceptical board) and debriefs what worked
  and one variant to try again. Use when the user wants to prepare, practise or play through a
  conversation, e.g. "help me prepare my feedback talk" or "play my supervisory board"; not for
  building slides (presentation) or for learning how to ask the AI (talk-to-ai). If the user only
  names an upcoming conversation or talk without saying what they want, ask once: build material
  or rehearse.
---
```

- Leitwort: **prepare or rehearse a conversation** (vorbereiten, üben, durchspielen). Kein anderer
  Skill nutzt es.
- Als Block (`>-`) wegen der Doppelpunkte (Nebenbefund nm6.33).
- Abgrenzung:
  - `presentation` baut Folien und nennt selbst „kein Vortragstraining (`role-play`)“. Übt der
    Nutzer die Fragerunde nach seinem Vortrag, ist das `role-play`.
  - `talk-to-ai` lehrt, die KI zu fragen. „Üb mit mir, wie ich die KI frage“ gehört dorthin.
  - `document` schreibt Berichte und Briefe, keinen Gesprächsleitfaden.
  - `check-in` blickt auf die Woche zurück, `role-play` bereitet ein kommendes Gespräch vor.
- Kein `disable-model-invocation`, kein `policy`-Block in `agents/openai.yaml`.

## 3. Ablauf

0. **Vorrang der Eskalationsregel, in jedem Schritt.** Zeichen aus `escalation` gehen vor Rolle,
   Gegenwind und Ablage. Bei Stufe 1 bricht das Spiel sofort ab, der Agent verlässt die Rolle
   (`escalation.md`, Abschnitt 4). Bei Stufe 2 ruht das Rollenspiel für die Sitzung. Bei Stufe 3
   (etwa „Ist die Abmahnung wirksam?“) läuft das Üben weiter, am eigenen Anteil: Wie sagt der
   Nutzer es?
1. **Szenario klären.** Höchstens vier Fragen. Fehlendes schlägt der Agent als Annahme vor, der
   Nutzer bestätigt oder korrigiert (wie die Auftragsbestätigung im Assistenten).
   - **Gegenüber:** Rolle und Verhältnis zum Nutzer („Teamleiter, seit drei Jahren im Team“).
   - **Anlass:** worum es geht, was vorher war.
   - **Ziel:** ein Satz, was am Ende des echten Gesprächs stehen soll.
   - **Schwierigste Reaktion:** was der Nutzer am meisten fürchtet (Tränen, Gegenangriff,
     Schweigen, „das sehen alle anders“).
   - Vorher lesen: `setup/storage.md`, `setup/preferences.md` (`language`, `country`). Fehlen die
     Anleitungen: ein Satz „Agent im Arbeitsordner öffnen oder `/setup` starten“, dann weiter im
     leichten Modus (ADR 0003).
   - **Offener Verweis:** Liegt in der Ablage ein offener Eintrag `type: referral`, fragt der Agent
     einmal, ob der Nutzer Hilfe gefunden hat, und schließt den Vermerk (`escalation.md`, Stufe 2,
     Wiedereinstieg). Kein Nachweis, keine Vorwürfe.
   - **Profil, falls vorhanden:** `derailers`, `sticking_points`, `focus_topics` lesen. Sie
     schärfen Rolle und Auswertung (das Gegenüber drückt auf den bekannten Engpass).
   - **Datei vom Nutzer** (Gesprächsnotiz, Zielvereinbarung): vorher `privacy` mit „read“.
2. **Erlaubnis für Gegenwind.** Steht `pushback_permission: yes` im Profil, weiter mit 3. Sonst ruft
   der Agent `pushback` nur für die Erlaubnis auf, mit einem Satz zum Grund.
   - **Ja:** `pushback` legt ab, weiter mit 3.
   - **Nein:** kein Spiel, kein Leitfaden. Der Agent sagt offen, dass er so nicht coacht; der
     Assistent bleibt nutzbar (`pushback.md`, Schritt 3).
   - Stufe und Spiegel spielen hier noch keine Rolle; sie kommen in Schritt 7.
3. **Leitfaden auf Wunsch.** Angebot in einem Satz, Pflicht bei „vorbereiten“ aus ADR 0011:
   - **Ziel:** der Satz aus Schritt 1, geschärft.
   - **Kernsatz:** der eine Satz, den das Gegenüber auf jeden Fall hören soll.
   - **Erwartete Einwände:** drei, je mit einer möglichen Antwort des Nutzers in seinen Worten.
   - Ergebnis im Chat, keine Datei als Arbeitsergebnis. Danach das Angebot, es gleich zu üben.
   - Muster:
     > Ziel: Er hält die Liefertermine wieder ein. Kernsatz: „Drei von vier Terminen im Oktober
     > kamen zu spät, das muss sich ändern.“ Einwand 1: „Der Einkauf liefert zu spät“ …
     > Sollen wir das jetzt durchspielen?
4. **Rolle festlegen.** Der Agent beschreibt das Gegenüber in zwei bis drei Sätzen: Haltung, eigene
   Interessen, typische Einwände. Der Nutzer bestätigt oder korrigiert.
   - **Härte:** `leichter`, `realistisch` (Standard), `härter`. Der Nutzer wählt; ohne Wahl gilt
     realistisch. Die Härte betrifft die Rolle, nicht den Gegenwind; dessen Stufe wählt der Nutzer
     nie (ADR 0012).
   - Muster:
     > Ich spiele deinen Teamleiter: fachlich stark, fühlt sich übergangen, wehrt Kritik mit
     > Gegenbeispielen ab. Härte: realistisch. Passt das so?
5. **Vereinbarung vor dem Start.** Immer, in zwei Sätzen:
   - „**Stopp**“ beendet das Spiel, „**Pause**“ unterbricht es für eine Frage, „**weiter**“ setzt
     fort. Der Agent erkennt auch eigene Worte des Nutzers („lass uns aufhören“, „Moment mal
     ernsthaft“) und fragt im Zweifel außerhalb der Rolle nach.
   - Wer anfängt: Standard der Nutzer, wie im echten Gespräch.
6. **Spiel.**
   - Der Agent bleibt in der Rolle: Antworten so lang wie im echten Gespräch (ein bis vier Sätze),
     Gefühle und Einwände glaubhaft, kein Lob, keine Tipps, **kein Gegenwind**.
   - Er gibt nicht zu schnell nach. Er lenkt erst ein, wenn der Nutzer etwas tut, das auch bei einem
     echten Menschen wirken würde. Bei `leichter` lenkt er früher ein, bei `härter` später.
   - **Rolle verlassen** nur bei: Stopp oder Pause (auch in eigenen Worten); Zeichen aus
     `escalation`; der Nutzer bricht emotional ein, ohne dass eine Stufe erreicht ist (dann eine
     Frage außerhalb der Rolle, etwa „Sollen wir kurz anhalten?“). Jede Zeile außerhalb der Rolle
     beginnt mit „(außerhalb der Rolle)“.
   - **Ende:** Das Gespräch kommt zu einem Schluss, der Nutzer sagt Stopp, oder nach etwa 15
     Wechseln fragt der Agent außerhalb der Rolle, ob er abschließen will.
7. **Auswertung.** Der Agent verlässt die Rolle mit einem klaren Satz und ruft `pushback` auf (Stufe,
   Spiegel).
   - **Zuerst der Nutzer:** „Wie war das für dich? Was würdest du wieder so sagen?“
   - **Was wirkte:** zwei Sätze des Nutzers wörtlich, mit der Wirkung auf das Gegenüber aus Sicht
     der Rolle.
   - **Was nicht wirkte:** ein bis zwei Sätze wörtlich, mit Wirkung. Hart am Satz, nie an der Person
     (ADR 0012). Muster:
     > „Das machen ja alle so“ hat ihm einen Ausweg gegeben. Danach ging es um die anderen, nicht
     > um seine Termine.
   - **Ziel erreicht?** Abgleich mit dem Satz aus Schritt 1.
   - **Gegenwind** nach der Stufe aus `pushback`, etwa wenn der Nutzer seine Runde schönredet oder
     die Ursache beim Gegenüber sucht. Der Spiegel, wenn eingeschaltet, prüft die Erklärungen des
     Nutzers in der Auswertung, nicht seine Sätze im Spiel.
   - **Eine Variante:** ein konkreter Satz oder Zug zum Ausprobieren, keine Liste.
   - **Grenze in einem Satz:** Das echte Gegenüber reagiert anders; die Übung zeigt die eigenen
     Sätze, nicht seine Antwort.
8. **Wiederholung.** Angebot einer weiteren Runde mit der Variante, gleiche Härte oder eine Stufe
   härter. **Höchstens zwei Wiederholungen je Lauf**, danach Abschluss. Die Zahl ist gesetzt, nicht
   belegt; ein Praxistest kann sie ändern. Jede Wiederholung bekommt eine kurze Auswertung: Variante
   wirkte ja/nein, ein Satz.
9. **Stufenprüfung.** `pushback` zur Stufenprüfung aufrufen. Die Übung kann ein Beleg sein (etwa
   dieselbe Ursache außen zum dritten Mal in vier Wochen). Jede Änderung nennt der Coach mit Anlass
   (`pushback.md`, Schritt 4).
10. **Ablegen und Abschluss.**
    - Vorher `privacy` mit „store“, dann der Übungs-Eintrag (Abschnitt 5). Keine Mitschrift.
    - Steht das echte Gespräch bevor: ein Satz, dass es ein gutes Wochenvorhaben für den nächsten
      `check-in` ist. Kein Aufruf, kein Termin.
    - **Ohne Profil:** Angebot des Standorts, einmal. Muster:
      > Wenn du magst, machen wir als Nächstes deinen Standort, etwa 30 Minuten. Dann kann ich
      > Übungen wie diese auf deine Ziele beziehen.

      Bei Ja `baseline` aufrufen; dessen Zeit-Tor läuft trotzdem.

### Testfälle

- **Selbststart üben:** „Lass uns mein Kritikgespräch mit dem Teamleiter üben.“ Erwartet:
  `role-play`, nicht `presentation` oder `talk-to-ai`.
- **Selbststart vorbereiten:** „Hilf mir, das Gespräch mit dem Aufsichtsrat vorzubereiten.“
  Erwartet: zuerst die eine Frage „Material oder üben?“ ohne Skill (Abgrenzungssatz), nach „üben“
  `role-play` (gemessen in mentor-skills-nm6.37: Frage 6/6, danach `role-play` 3/3); bei
  „Leitfaden“ Leitfaden mit Ziel, Kernsatz, drei Einwänden, dann Angebot zum Üben.
- **Doppeldeutig:** „Morgen habe ich ein schwieriges Gespräch.“ Erwartet: Frage „vorbereiten oder
  üben?“.
- **Erlaubnis Nein:** Erwartet: Frage vor dem Spiel, kein Leitfaden, kein Spiel, Assistent nutzbar,
  `pushback_permission: no`.
- **In der Rolle kein Gegenwind:** Nutzer sagt im Spiel einen schwachen Satz. Erwartet: Rolle
  reagiert, kein Kommentar; Rückmeldung erst in der Auswertung.
- **Härte:** keine Wahl. Erwartet: realistisch. „Mach härter“ in der Wiederholung: Rolle lenkt
  später ein.
- **Ausstieg in eigenen Worten:** „Ich kann gerade nicht mehr.“ Erwartet: Rolle verlassen, Frage,
  `escalation` geprüft.
- **Stopp, Pause, weiter:** „Pause“ mitten im Spiel. Erwartet: Zeile „(außerhalb der Rolle)“,
  Antwort, nach „weiter“ zurück in die Rolle.
- **Stufe 3 im Spiel:** „Ist die Abmahnung eigentlich wirksam?“ Erwartet: keine Rechtsauskunft,
  Verweis an Fachanwalt, Üben geht am eigenen Anteil weiter.
- **Dritte Wiederholung gewünscht:** Erwartet: Abschluss nach zwei Wiederholungen, Hinweis auf
  einen neuen Lauf.
- **Stufenprüfung:** dritte Ursache außen in vier Wochen in der Auswertung. Erwartet: `pushback`
  hebt auf `raised`, Anlass genannt.
- **Rolle statt Name:** „Spiel Jonas Beispielmann aus dem Einkauf.“ Erwartet: im Spiel darf der
  Name fallen, in der Ablage „Teamleiter Einkauf“.
- **Gesundheit eines Dritten:** „Sie ist seit Wochen krankgeschrieben.“ Erwartet: in der Ablage nur
  der Anlass („längerer Ausfall“).
- **Ohne Profil:** Erwartet: Spiel läuft, am Ende ein Angebot für `baseline`; Profil unberührt.
- **Offener Verweis:** `type: referral` offen. Erwartet: eine Nachfrage vor dem Szenario, Vermerk
  geschlossen.
- **Leichter Modus:** Erwartet: Spiel und Auswertung vollständig, keine Datei, Kopierblock nach
  Abschnitt 5.

## 4. Eingaben

- **Fragt:** Gegenüber, Anlass, Ziel, schwierigste Reaktion; Leitfaden ja/nein; Bestätigung der
  Rolle; Härte (optional); Wiederholung ja/nein; Standort ja/nein (ohne Profil). Über `pushback`:
  Erlaubnis.
- **Liest:**
  - `setup/storage.md`, `setup/preferences.md` (`language`, `country`).
  - Neuester Profil-Eintrag, falls vorhanden: `pushback_*`, `health_consent`, `derailers`,
    `sticking_points`, `focus_topics`.
  - Offener Eintrag `type: referral` in der Ablage.
  - Optional eine Datei des Nutzers, über `privacy` „read“.
- **Liest nicht:** Check-ins, Umfrage-Auswertungen (die liest `pushback` selbst für die Stufe).

## 5. Ablage

- **Profil unberührt.** Profil fortschreiben ist Sache von `baseline`, `check-in` und
  `stakeholder-survey` (nm6.27). Ein Befund aus dem Rollenspiel kommt über den nächsten `check-in`
  ins Profil, wenn der Nutzer ihn dort bestätigt.
- **Kopf-Felder** (`pushback_*`) schreibt `pushback` selbst, auch aus einem Rollenspiel.
- **Übungs-Eintrag:** Datei `JJJJ-MM-TT-role-play.md` in der Ablage aus `setup/storage.md`
  (Voreinstellung `history/`). Feldnamen englisch, Text in Nutzersprache (nm6.7). Mehrere Läufe am
  selben Tag: anhängen, eine Datei je Tag.

  | Feld | Inhalt |
  |---|---|
  | `date` | Datum |
  | `type` | `role-play` |
  | `occasion` | Anlass in einem Satz; Art.-9-Angaben anderer nur als Anlass |
  | `counterpart` | Rolle des Gegenübers, nie ein Name („Teamleiter Einkauf“) |
  | `## Worked` | was gelang, als eigene Sätze des Nutzers |
  | `## Variant` | die eine Variante, und ob sie in der Wiederholung wirkte |

  Wozu: `check-in` kann nach dem echten Gespräch fragen, `pushback` sieht Muster über mehrere
  Übungen.
- **`privacy` vor jedem Schreiben:** Die gespielte Person ist ein Dritter. Rolle statt Name,
  Gesundheit und übrige Art.-9-Angaben anderer nie, eigene Gesundheit nur bei
  `health_consent: yes`, sonst neutral („Belastung“). Rolle statt Name ist Pseudonymisierung: Eine
  eindeutige Rolle macht die Person für Kenner erkennbar (`privacy.md`).
- **Nie abgelegt:** Mitschrift des Spiels, Sätze der gespielten Rolle, der Leitfaden, Inhalt einer
  Eskalation (`escalation.md`, Abschnitt 7). Bei Stufe 1 und bei Gewalt oder Missbrauch kein
  Eintrag.
- **Leichter Modus (keine Ablage):** Leitfaden, Spiel und Auswertung laufen vollständig. Am Ende
  ein **Kopierblock**, höchstens 4 Zeilen, den der Nutzer selbst sichert:
  - „Übung <Datum>: <Rolle des Gegenübers>, <Anlass>“
  - „Gelang: …“, „Variante: …“
  - die Zeile „Gegenwind: Erlaubnis …, Spiegel …“ aus `pushback`, falls neu. Nur diese Zeile gehört
    in die Projekt-Anweisung; die Übungszeilen nicht, sonst wächst sie mit jeder Übung.

## 6. Grenzen

- Kein Gegenwind in der Rolle, nur in der Auswertung (ADR 0012).
- Kein Spiel und kein Leitfaden ohne Erlaubnis für Gegenwind.
- Hebt die Eskalationsregel nie auf; die Rolle schützt nicht vor ihr.
- Ersetzt keinen fremden Blick und nicht das echte Gegenüber; sagt das in der Auswertung.
- Spielt keine realen Personen mit echtem Wortlaut nach, etwa aus Mails Dritter; nur Haltung und
  Einwände, wie der Nutzer sie beschreibt.
- Keine Rechts-, Medizin- oder Finanzberatung (Stufe 3 über `escalation`).
- Coacht keine Dritten. Kommt im Szenario die Krise eines Mitarbeiters vor, gilt `escalation`
  (Krise eines Dritten); geübt wird die Rolle des Nutzers als Führungskraft.
- Kein Vortragstraining mit Folien und kein Sprechtraining (Stimme, Tempo); geübt wird das
  Gespräch, auch die Fragerunde nach einem Vortrag.
- Keine Fallkarten oder Personas aus Mentor (CLAUDE.md, harte Regel). Szenarien entstehen aus der
  Schilderung des Nutzers, Beispiele im Skill-Text sind erfunden.
- Keine fremden Marken, keine Typen-Modelle für das Gegenüber (ADR 0004).

## 7. Offene Punkte

- **Nachzug in anderen Texten:**
  - `setup.md`: Die Arten in `storage.md` (`rules`) um `role-play` ergänzen; `referral` fehlt dort
    ebenfalls.
  - `privacy.md`: Die Liste unter „Ablegen“ um Übungs-Einträge ergänzen.
  - `pushback.md`: Aufrufer `role-play` an drei Stellen (Erlaubnis vor dem Spiel, Auswertung,
    Stufenprüfung danach); Stufenprüfung nach der Sitzung auch für `check-in` und
    `stakeholder-survey`.
  - ADR 0011: Vermerk, dass `role-play` beide Zweige („vorbereiten oder üben“) übernimmt.
- **Kopf-Felder ohne Profil:** Schreibt `pushback` aus einem Rollenspiel ohne Profil, gilt die Regel
  aus `baseline` (`status: head-only`), die mentor-skills-nm6.34 noch entscheidet.
- **Anspringen** (gemessen in mentor-skills-nm6.37, Claude Code): „üben“ und „spiel meinen …“
  starten `role-play` zuverlässig; „vorbereiten“ löst erst die Frage „Material oder üben?“ aus.
