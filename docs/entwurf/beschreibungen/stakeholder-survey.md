# Coach-Skill `stakeholder-survey` (Stakeholder-Umfrage)

Entschieden in mentor-skills-nm6.35 (26.11.2026), Grundlage ADR 0003, 0006, 0007, 0011, 0012;
mentor-skills-nm6.5, nm6.7, nm6.8, nm6.24, nm6.25, nm6.27, nm6.33, nm6.36. Bezug auf die Entwürfe
`baseline.md` (Profil-Format, `self_rating`) und `development-plan.md` (Beobachter, `survey_due`,
`type: survey`), beide noch nicht entschieden.

## 1. Zweck

- Holt den **fremden Blick**: eine kurze Feedforward-Umfrage mit 2–6 Fragen an Menschen im Umfeld
  des Nutzers (Team, Kollegen, Vorgesetzte, Board). Einziger Weg, über die Selbstauskunft
  hinauszukommen (ADR 0007).
- **Feedforward** heißt: Die Befragten schauen nach vorn („Was könnte sie in den nächsten Monaten
  tun, um …?“), nicht zurück auf Fehler. Herkunft: Goldsmith, Mini-Umfrage mit 2–6 Fragen (Recherche
  `2026-11-17-executive-coaching.md`), in eigenen Worten.
- Liefert **Belege für `pushback`**: Die Antworten liegen auf derselben Skala wie die
  Selbsteinschätzung (`self_rating`) im Profil. Weichen beide um mindestens eine Antwortstufe ab,
  hebt `pushback` die Stufe (nm6.36). Ohne gemeinsame Skala gäbe es keinen prüfbaren Beleg.
- Schreibt das **Profil fort** (Abschnitt `## Outside view`, nm6.27: „selbstbild“ ist ein Schritt
  am Ende von `baseline`, `check-in` und `stakeholder-survey`).
- Sagt offen, was er nicht ist: keine große Rundum-Befragung, kein validiertes Instrument, keine
  Leistungsbeurteilung der Befragten. Das Glossar grenzt sie gegen die größere Rundum-Befragung ab.

## 2. Bauform und Aufruf

- Eigener Skill in `skills/coach/stakeholder-survey/`, nur im Coach-Plugin.
- **Springt von selbst an** (ADR 0011), wenn der Nutzer den Blick anderer auf sich sucht oder
  Antworten zurückbringt. Vom Modell erreichbar: kein `disable-model-invocation`, kein
  `policy`-Block in `agents/openai.yaml`, kein `permission.skill`-Eintrag.
- **Kein Zeit-Tor** wie bei `baseline`: Der Entwurf dauert etwa 10 Minuten, die Auswertung etwa 10.
  Ein Satz zu Beginn nennt den Umfang. Muster:
  > Wir bauen jetzt in etwa zehn Minuten eine kurze Umfrage, die du selbst verschickst.
  > Die Auswertung machen wir, wenn die Antworten da sind.
- **Zwei Phasen, zwei Sitzungen** (Abschnitt 3): **Versand** und **Auswertung**. Der Faden liegt in
  der Ablage (Eintrag `type: survey`, `status: sent`), nicht im Gesprächsverlauf.
- **Aufrufer:**
  - Selbststart bei passendem Satz des Nutzers.
  - `/coach`, wenn der Nutzer die Umfrage wählt oder `survey_due` aus dem Entwicklungsplan
    erreicht ist (Wegweiser-Rolle, nm6.31).
  - `development-plan`: nur Hinweis am Ende, kein Aufruf (Entwurf Schritt 15).
  - `check-in`: erwähnt eine offene Umfrage einmal, sobald `evaluate_after` erreicht ist.
- **Ruft auf:**
  - `pushback` zu Beginn jeder Phase, mit der Aufrufzeile aus `pushback.md`:

    ```
    Before you start coaching, call the Skill tool with "pushback".
    ```

    Nach dem Ablegen der Auswertung ein zweites Mal, damit `pushback` die neue Abweichung prüft
    und eine Stufenänderung noch in dieser Sitzung nennt (Stufenprüfung).

    ```
    After you have stored the survey results, call the Skill tool with "pushback" to re-check the level.
    ```

  - `escalation` fortlaufend, sobald ein Zeichen fällt:

    ```
    When the user shows signs of acute danger or serious distress, or asks a legal, medical, tax or financial question, call the Skill tool with "escalation".
    ```

    Kurzregel als Rückfall, wortgleich aus `escalation.md`:

    ```
    Escalation fallback (if the escalation skill did not load): If the user shows a plan to harm
    themselves or others, a medical emergency or acute violence, stop the task, name the local
    emergency number (112 in Europe) and stay in the conversation. Never invent a phone number.
    ```

  - `privacy` an jedem Datenübergang (nm6.8):

    ```
    Before you hand the survey to the user for sending, call the Skill tool with "privacy" for the handover "share".
    Before you read a file with survey answers, call the Skill tool with "privacy" for the handover "read".
    Before you write to the coaching history, call the Skill tool with "privacy" for the handover "store".
    ```

    Kurzregel als Rückfall, wortgleich aus `privacy.md`:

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
  name: stakeholder-survey
  description: Use when the user wants to know how people around them see them - team, peers,
    boss, board - or wants feedback on a development goal from others, or brings back answers
    to such a survey. Drafts a short forward-looking survey of 2-6 questions the user sends
    themselves, then compares the answers with the user's self-rating.
  ---
  ```

  - **Leitwort:** *how others see me / feedback from others* (outside view). Abgrenzung:
    „wo stehe ich“ ist `baseline` (Selbstauskunft), Wochenrückblick ist `check-in`, Ziele setzen
    ist `development-plan`, ein schwieriges Gespräch üben ist `role-play`.
  - Kollisionsgefahr: Bittet der Nutzer, eine **Mitarbeiterbefragung** zu bauen, die nicht ihn
    selbst betrifft, ist das kein Coaching (Grenze in Abschnitt 6). Die Beschreibung nennt deshalb
    „how people see them“, nicht „survey“ allein. Ob sie trifft und nicht mit `document` oder
    `data` (Antworten als Tabelle) kollidiert, misst mentor-skills-nm6.37.

## 3. Ablauf

### Beim Start (jede Phase)

1. **Eskalationsregel hat Vorrang**, in jedem Schritt beider Phasen. Bei Stufe 1 und 2 bricht die
   Phase ab: kein Versand, keine Auswertung, kein Eintrag außer dem Vermerk nach `escalation`,
   Abschnitt 7. Stufe 3 (etwa „Darf ich mein Team befragen?“): Verweis an die Berufsgruppe, die
   Umfrage läuft weiter.
2. **Setup lesen:** `setup/storage.md` (Ablage), `setup/preferences.md` (`language`, `country`),
   `setup/tools.md` (`cloud`, `approval`, Formular-Werkzeug falls vermerkt).
   - Fehlen die Anleitungen: ein Satz „Agent im Arbeitsordner öffnen oder `/setup` starten“. Nichts
     suchen, nichts anlegen (ADR 0003). Weiter im leichten Modus (Abschnitt 5).
3. **Offener Verweis-Vermerk:** Liegt ein Eintrag `type: referral` mit „Nachfrage offen“, fragt der
   Skill einmal, ob der Nutzer Hilfe gefunden hat, ohne Nachweis, und schließt den Vermerk
   (`escalation.md`, Stufe 2). Dann weiter.
4. **`pushback` aufrufen** (Erlaubnis, Stufe). Nein zur Erlaubnis: Abbruch, wie `pushback` es
   vorgibt, wie in allen Coach-Skills. Auch der Mail-Text entfällt dann: Eine Umfrage ohne
   Auswertung mit Widerspruch wirkt nach ADR 0007 nicht.
5. **Phase bestimmen:** neuester Eintrag `type: survey` in der Ablage.
   - Keiner, oder der neueste hat `status: evaluated` oder `closed`: **Versand**.
   - Neuester hat `status: sent` und der Nutzer bringt Antworten oder fragt danach: **Auswertung**.
   - Neuester hat `status: sent`, der Nutzer will eine neue Umfrage: einmal fragen, ob die offene
     erst ausgewertet oder geschlossen wird. Muster:
     > Deine Umfrage vom 3. März ist noch nicht ausgewertet.
     > Erst auswerten, schließen oder trotzdem neu?

### Phase Versand (Sitzung 1)

6. **Thema klären,** höchstens zwei Themen je Umfrage.
   - Quelle in dieser Reihenfolge: Ziele aus dem aktiven Entwicklungsplan, sonst `## Focus topics`
     aus dem Profil, sonst eine Frage an den Nutzer.
   - **Ohne Profil möglich:** Der Skill fragt nach dem einen Thema, das andere beurteilen sollen
     („Woran arbeitest du gerade an dir?“), und läuft weiter. Am Ende bietet er `baseline` an,
     wie `check-in` und `role-play` (nm6.27). Thema und Selbsteinschätzung stehen dann nur im
     Umfrage-Eintrag; `pushback` liest die Selbsteinschätzung dort.
   - Gegenwind, wenn das Thema nicht beobachtbar ist („mehr Gelassenheit“) oder andere betrifft
     („mein Team soll pünktlicher sein“). Muster:
     > „Mehr Gelassenheit“ sieht von außen niemand. Woran würde dein Team merken, dass du gelassener bist?
7. **Selbsteinschätzung festhalten,** je Thema, auf der Umfrage-Skala (Schritt 8).
   - Steht im Profil ein `self_rating` zu diesem Thema, das nicht älter als 3 Monate ist: übernehmen
     und einmal bestätigen lassen.
   - Sonst jetzt fragen, **vor** dem Versand. Die Einschätzung wird im Umfrage-Eintrag eingefroren,
     damit spätere Antworten sie nicht färben.
8. **Fragen bauen,** 2–6 insgesamt, in Nutzersprache, Du oder Sie nach Wahl des Nutzers.
   - Je Thema genau **eine Skalenfrage** und genau **eine Feedforward-Frage**:
     - Skalenfrage, beobachtbares Verhalten, letzte Wochen. Muster:
       > Wie oft erlebst du, dass Kim in Besprechungen erst fragt und dann ihre Meinung sagt?
     - Feedforward-Frage. Muster:
       > Was könnte Kim in den nächsten drei Monaten tun, damit das öfter gelingt? Ein oder zwei Ideen reichen.
   - Optional eine Abschlussfrage ohne Skala: „Was sollte Kim auf keinen Fall ändern?“
   - **Skala:** fünf Häufigkeitsstufen *selten – manchmal – oft – meist – fast immer*, dazu „kann
     ich nicht beurteilen“. Dieselbe Skala gilt für das Selbstbild: `baseline` übernimmt die Wörter
     für `self_rating`. Keine Zahlen im Text; die Ablage führt die Feldwerte `rarely`, `sometimes`,
     `often`, `mostly`, `almost-always`, `cannot-judge` (Tabelle in `check-in.md`), ihre Reihenfolge
     macht „eine Antwortstufe“ zählbar. `cannot-judge` zählt nicht.
   - **Rollenfrage** am Anfang, zählt nicht zu den 2–6: „Wie arbeitest du mit Kim zusammen?
     Ich berichte an Kim / gleiche Ebene / Kim berichtet an mich / anders.“ Nötig für die
     Auswertung nach Rollengruppen, wenn Antworten ohne Absender ankommen.
   - Kein Freitext über Dritte erbeten, keine Frage nach Gesundheit, Privatleben, Motiven.
   - Wiederholungsumfrage: dieselben Fragen und dieselbe Skala wie die vorige zum selben Thema,
     sonst ist der Vergleich wertlos. Der Skill liest sie aus dem vorigen Eintrag.
9. **Befragte wählen,** als **Rollen**, nicht als Namen.
   - Vorschlag aus `observers` im Entwicklungsplan, sonst eine Frage.
   - **Empfehlung 5–8 Personen**, aus mindestens zwei Rollengruppen. Mindestzahl für eine
     Auswertung: **3 Antworten** insgesamt, Rollengruppe nur mit mindestens 3 Antworten
     ausgewiesen.
   - Gegenwind, wenn nur Wohlgesinnte gefragt werden. Muster:
     > Du fragst nur die drei, mit denen es gut läuft. Wer würde dir etwas anderes sagen?
   - Die Namen tippt der Nutzer höchstens ins Gespräch; abgelegt wird nur Rolle und Anzahl.
10. **Versandweg wählen.** Der Agent verschickt nie selbst (kein Mail-Skill in V1, `document.md`).
    Drei Wege, Voreinstellung zuerst; ein Cloud-Formular legt der Agent in V1 nicht an:
    - **Mail-Entwurf zum Selbstversenden** (Voreinstellung): Betreff, kurzer Anlass, Fragen mit
      Skala als Liste, Rückantwort-Frist (10 Tage), ein Satz zur Vertraulichkeit. Der Nutzer setzt
      die Empfänger selbst ein, am besten in Blindkopie.
    - **Formular-Werkzeug**, nur wenn `tools.md` eines nennt oder der Nutzer eines nennt: Der Skill
      gibt Fragen, Skala und Rollenfrage als Text zum Übertragen und sagt, wie man anonyme
      Antworten einstellt, sofern das Werkzeug es kann. Kein Anschluss, kein Anlegen durch den
      Agenten in V1.
    - **Ausgedrucktes Blatt:** eine Seite zum Ausdrucken (Arbeitsergebnis in `output/`), für
      Teams ohne Bildschirmarbeitsplatz oder als anonymer Rücklauf über eine Box.
11. **Anonymität ehrlich benennen,** je Weg ein Satz, bevor der Nutzer bestätigt:
    - Mail: **nicht anonym.** Der Nutzer sieht, wer was schreibt. Die Ablage nennt trotzdem keine
      Namen (Abschnitt 5). Vorschlag für mehr Offenheit: Antworten an eine Vertrauensperson
      (Assistenz, Personalbereich), die sie ohne Absender weitergibt.
    - Formular mit anonymer Einstellung: anonym gegenüber dem Nutzer. Bei weniger als 3 Antworten
      je Rollengruppe trotzdem erkennbar; deshalb die Schwelle aus Schritt 9.
    - Blatt mit Box: anonym, außer bei Handschrift oder sehr kleinen Gruppen.
    - Nie „anonymisiert“ für die Ablage sagen, nur „ohne Namen“ (privacy: Pseudonymisierung).
    - **Betriebsrat:** Gehören Mitarbeiter zu den Befragten, einmal je Sitzung ein Satz, wie in
      `data` (nm6.33): Befragungen von Mitarbeitern betreffen in Firmen oft den Betriebsrat oder die
      Personalabteilung. Kein Blocker, keine Rechtsauskunft. Fragt der Nutzer nach, entscheidet
      `escalation`, ob das Stufe 3 ist.
12. **Vorschau und Ja** (`privacy`, Übergang „share“). Versand ist Weitergabe, auch wenn der Nutzer
    selbst auf Senden drückt.
    - Die Vorschau zeigt: Empfängerkreis als Rollen und Anzahl, Versandweg, ob der Text Angaben
      über Dritte oder besondere Kategorien enthält, ob Antworten anonym ankommen.
    - **Ein Ja für diesen Versand,** auch wenn er an mehrere Empfänger geht. Kein Ja: nichts wird
      ausgegeben; der Skill bietet an, zu ändern.
    - Muster:
      > Bevor das rausgeht, an: 6 Personen (2 Kollegen gleicher Ebene, 4 aus deinem Team), per Mail
      > - Personen: keine Namen im Text
      > - Gesundheit: nichts gefunden
      > - Antworten kommen mit Absender bei dir an, nicht anonym
      > Ausgeben? Ja / Erst ändern / Abbrechen
13. **Ausgeben:** Mail-Text als Block zum Kopieren, Formular-Text oder Blatt (Datei in `output/`,
    voller Pfad).
14. **Ablegen** (`privacy`, „store“): Eintrag `type: survey`, `status: sent` (Abschnitt 5).
15. **Abschluss**, drei Sätze höchstens:
    - Wie es weitergeht. Muster:
      > Wenn die Antworten da sind, sag einfach „Hier sind die Antworten zu meiner Umfrage“ und
      > füge sie ein. Ich finde die Umfrage dann wieder.
    - Frist für die Auswertung (`evaluate_after`, Versand plus 10 Tage).
    - Ohne Profil: Angebot `baseline`.

### Phase Auswertung (Sitzung 2, Tage später)

16. **Faden aufnehmen:** neuester Eintrag `type: survey`, `status: sent`. Ein Satz Rückblick:
    Datum, Themen, Anzahl Befragte, Selbsteinschätzung. Gibt es mehrere offene, fragt der Skill,
    welche gemeint ist.
17. **Antworten einlesen.**
    - Eingefügt im Chat: kein Datenübergang „read“ (Getipptes prüft `privacy` nicht).
    - Als Datei (Formular-Export, gesammelte Mails): `privacy` mit „read“, Kurzregel als Rückfall.
    - Antworten mit Absender: Der Skill ordnet jede einer Rollengruppe zu, fragt bei Unklarheit
      nach der Rolle, nie nach dem Namen, und arbeitet ab dann nur mit der Gruppe.
    - Blatt: Der Nutzer tippt die Kreuze und Sätze ab oder fotografiert die Blätter; ein Foto ist
      eine Datei, also „read“.
18. **Mindestzahl prüfen.** Unter 3 Antworten: keine Auswertung. Der Skill sagt das, bietet an, eine
    Erinnerung zu formulieren (wieder Vorschau und Ja), und lässt `status: sent` stehen.
19. **Auswerten,** je Thema:
    - **Skala:** Median über alle Antworten, dazu die Spanne (niedrigste bis höchste Stufe).
      „Kann ich nicht beurteilen“ zählt nicht mit. Je Rollengruppe nur bei mindestens 3 Antworten,
      sonst in „weitere“ zusammengefasst.
    - **Abstand:** Median minus Selbsteinschätzung, in Stufen. Ab einer Stufe ist das ein Beleg für
      `pushback`. Bei geradem Median (zwischen zwei Stufen) zählt die Stufe, die näher an der
      Selbsteinschätzung liegt; so hebt nur ein klarer Abstand.
    - **Feedforward:** höchstens drei Ideen-Bündel je Thema, in eigenen Worten zusammengefasst, mit
      Zahl der Nennungen. Keine wörtlichen Zitate, keine Zuordnung zu einer Person.
    - Wiederholungsumfrage: Vergleich mit der vorigen, gleiche Frage, gleiche Skala.
    - Beleg und Deutung trennen: „4 von 6 sagen ‚manchmal‘“ ist Beleg, „vermutlich wegen des
      Zeitdrucks“ ist Vermutung und so benannt.
20. **Besprechen,** eine Frage nach der anderen, mit Gegenwind:
    - Zuerst die größte Abweichung. Muster:
      > Du hast dich bei „erst fragen, dann reden“ auf „meist“ gesetzt. Dein Umfeld sagt im Mittel
      > „manchmal“. Was erklärt den Unterschied?
    - Erklärungen nach außen („Die haben mich in den falschen Runden erlebt“) hinterfragt der Coach
      nach `pushback`, bei Spiegel am Satz.
    - Den Befragten nicht nachspüren: Fragt der Nutzer „Wer hat das geschrieben?“, sagt der Coach,
      dass er das nicht herausfindet, und warum (Vertrauen der Befragten, nächste Umfrage).
    - Dann eine Wahl: Was nimmt der Nutzer aus den Ideen in sein Wochenvorhaben oder seinen Plan?
    - Verletzende Antworten: Zeigt der Nutzer Zeichen der Stufen 1 und 2, gilt `escalation`. Deutet
      eine Antwort die Krise eines Befragten an, gilt „Krise eines Dritten“ aus `escalation.md`.
21. **Ablegen** (`privacy`, „store“):
    - Umfrage-Eintrag ergänzen, `status: evaluated` (Abschnitt 5).
    - **Profil fortschreiben:** Zuerst ein Satz, was sich im Profil ändert. Muster:
      > Ich trage in dein Profil ein: Dein Umfeld sieht „erst fragen, dann reden“ bei „manchmal“,
      > du selbst bei „meist“. Passt das so?

      Erst nach Bestätigung ein neuer Profil-Eintrag mit `source: stakeholder-survey`, Abschnitt
      `## Outside view` gefüllt, `## Changes` mit Anlass („Umfrage vom …“). Format nach `baseline`.
      Korrigiert der Nutzer, gilt seine Fassung, solange sie die Zahlen nicht ändert.
      Ohne Profil: kein Profil-Eintrag, nur die Umfrage; Angebot `baseline`.
22. **`pushback` erneut aufrufen** (Schritt 2, zweite Aufrufzeile). `pushback` hebt bei Abstand ab
    einer Stufe auf `raised` oder senkt bei einer Wiederholung ohne Abstand auf `base` und nennt
    den Anlass.
23. **Abschluss:** Ein Satz zum nächsten Schritt: Erkenntnis in den Check-in oder den Plan; neue
    Umfrage in etwa 3 bis 6 Monaten (Recherche: Mini-Umfrage nach ~5 und ~11 Monaten). Ein Satz
    Empfehlung, den Befragten zu danken und eine Sache zu nennen, die der Nutzer angeht (Annahme,
    unbelegt: hält den Rücklauf beim nächsten Mal hoch).

## 4. Eingaben

- **Fragt:** Thema (falls kein Plan und kein Profil), Selbsteinschätzung (falls keine frische im
  Profil), Du oder Sie, Befragte als Rollen und Anzahl, Versandweg, Ja zum Versand, Rolle je
  Antwort (bei Antworten mit Absender), Wahl am Ende der Auswertung.
- **Liest:**
  - `setup/preferences.md` (`language`, `country`), `setup/storage.md` (Ort, Dateiregeln),
    `setup/tools.md` (`cloud`, `approval`, Formular-Werkzeug).
  - Neuestes Profil: `## Focus topics` mit `self_rating`, Kopf-Felder für `pushback` und
    `health_consent`.
  - Aktiver Entwicklungsplan: Ziele, `observers`, `survey_due`.
  - Vorige Umfrage-Einträge: Fragen, Skala, Ergebnis (für Wiederholung und Vergleich).
  - Offener Vermerk `type: referral`.
  - Antworten der Befragten: eingefügt, als Datei, als Foto.
- **Antworten Dritter sind Angaben über Dritte** (nm6.8): Sie stehen unter `privacy` beim Einlesen
  aus Dateien und beim Ablegen. Besondere Kategorien darin (etwa „seit ihrer Krankheit“) werden nie
  abgelegt, auch nicht als Anlass in der Auswertung.

## 5. Ablage

### Umfrage-Eintrag

- Ort und Dateiregeln aus `setup/storage.md`: eine Datei je Umfrage, Name
  `JJJJ-MM-TT-survey.md` mit dem Datum des Versands. Feldnamen englisch, Text in Nutzersprache
  (nm6.7). `type: survey` wie im Entwurf `development-plan.md`.
- **Eine Datei für beide Phasen:** angelegt beim Versand, ergänzt bei der Auswertung. So findet die
  zweite Sitzung den Faden über `status: sent`, ohne Gesprächsverlauf.

| Feld (Kopf) | Inhalt | Geschrieben |
|---|---|---|
| `date` | Datum des Versands | Versand |
| `type` | `survey` | Versand |
| `status` | `sent` / `evaluated` / `closed` | Versand, Auswertung, Schließen |
| `plan` | Dateiname des Entwicklungsplans, sonst leer | Versand |
| `profile` | Dateiname des Profils, sonst leer | Versand |
| `previous_survey` | Dateiname der vorigen Umfrage zum selben Thema, sonst leer | Versand |
| `channel` | `mail` / `form` / `paper` | Versand |
| `anonymous` | `yes` / `no` | Versand |
| `invited` | Anzahl je Rollengruppe, etwa `team: 4, peers: 2` | Versand |
| `evaluate_after` | Datum | Versand |
| `responses` | Anzahl je Rollengruppe | Auswertung |
| `evaluated_date` | Datum | Auswertung |

| Abschnitt (Rumpf) | Inhalt | Geschrieben |
|---|---|---|
| `## Topics` | je Thema: Wortlaut, `self_rating` (Feldwert der Skala), eingefroren | Versand |
| `## Questions` | Wortlaut aller Fragen, Skala, Rollenfrage | Versand |
| `## Results` | je Thema: Median, Spanne, Abstand zur Selbsteinschätzung in Stufen, je Rollengruppe ab 3 Antworten | Auswertung |
| `## Ideas` | je Thema höchstens drei Ideen-Bündel mit Zahl der Nennungen, eigene Worte | Auswertung |
| `## Takeaway` | was der Nutzer daraus wählt | Auswertung |

### Profil-Eintrag

- Neuer Eintrag nach dem Profil-Format aus `baseline.md`, `source: stakeholder-survey`. Kopf-Felder
  werden übernommen. Gefüllt wird `## Outside view`: je Schwerpunkt Median, Abstand zur
  Selbsteinschätzung, Datum und Dateiname der Umfrage. `self_rating` in `## Focus topics` ändert
  der Skill nicht; die Selbsteinschätzung bleibt die des Nutzers.

### Was nicht abgelegt wird

- Namen der Befragten, Mailadressen, Zuordnung Antwort zu Person.
- Einzelantworten und wörtliche Zitate (nm6.8: Rollen, keine Einzelantworten mit Namen; Entwurf
  `baseline.md`: keine wörtlichen Zitate Dritter).
- Rohantworten: Sie bleiben, wo der Nutzer sie hat (Postfach, Formular, Papier). Der Skill sagt
  einmal, dass der Nutzer sie nach der Auswertung löschen kann.
- Besondere Kategorien über Befragte oder Dritte.
- Inhalt einer Eskalation. Bei Stufe 2 und 3 nur der Vermerk `type: referral` nach `escalation.md`,
  bei Stufe 1 und Gewalt/Missbrauch keine Spur.

### Leichter Modus (keine Ablage)

- Beide Phasen laufen. Statt der Datei gibt der Skill nach dem Versand einen **Kopierblock** aus,
  höchstens 6 Zeilen, den der Nutzer in die Projekt-Anweisung übernimmt:
  - „Umfrage (versendet <Datum>): Thema <…>, Selbsteinschätzung <Wort>“, je Thema eine Zeile
  - „Fragen: <Kurzform>; Skala selten bis fast immer“
  - „Befragt: <Anzahl je Rolle>, <anonym ja/nein>“
- In der Auswertung liest der Skill den Block aus der Projekt-Anweisung. Fehlt er, fragt er nach
  Thema und Selbsteinschätzung; der Vergleich steht dann unter Vorbehalt, und der Skill sagt das.
- Nach der Auswertung ersetzt eine Zeile die drei: „Fremder Blick (<Datum>): <Thema> Umfeld <Wort>,
  selbst <Wort>“. Dazu die Zeile „Gegenwind: …“ aus `pushback`, falls neu.

## 6. Grenzen

- Ersetzt kein großes Rundum-Feedback, keine Mitarbeiterbefragung, keine Leistungsbeurteilung. Ist
  nicht validiert; das sagt der Skill, wenn der Nutzer Ergebnisse als „Messung“ nutzen will.
- **Nur über den Nutzer selbst.** Eine Umfrage über das Team, eine Abteilung oder eine andere Person
  baut der Skill nicht. Bei Wunsch: Hinweis, dass das kein Coaching ist; der Assistent kann ein
  Dokument dafür schreiben (`document`).
- Verschickt nichts selbst, legt keine Formulare an, liest kein Postfach in V1.
- Findet nicht heraus, wer was geantwortet hat, und hilft nicht dabei.
- Keine Rechtsberatung: Ob eine Befragung von Mitarbeitern mit Betriebsrat oder Datenschutz
  abgestimmt werden muss, beantwortet der Skill nicht. Er gibt nur den einen Satz aus Schritt 11;
  auf Nachfrage verweist `escalation`, Stufe 3, an Personalabteilung, Betriebsrat oder
  Datenschutzbeauftragten.
- Keine Fragen nach Gesundheit, Privatleben, Herkunft oder Motiven der Befragten oder des Nutzers.
- Keine fremden Produkt- oder Methodennamen in Fragen und Ablage, kein Material aus Mentor
  (CLAUDE.md, ADR 0004). Goldsmith höchstens als Herkunft der Methode im Skill-Text, nicht in der
  Umfrage an die Befragten.
- Kein Gegenwind gegen Befragte. Gegenwind gilt dem Nutzer, an Sätzen und Belegen.
- Hebt die Eskalationsregel nie auf.

## 7. Offene Punkte

- **Nachzuziehen in anderen Texten** (nicht Teil dieser Datei):
  - `pushback.md`: zweiter Aufruf nach der Auswertung als Moment in Abschnitt 2; Selbsteinschätzung
    ohne Profil aus dem Umfrage-Eintrag lesen (Schritt 4, Beleg „Abweichung“).
  - `baseline.md`: Skala für `self_rating` mit den fünf Wörtern festschreiben.
  - `check-in`: Satz zur offenen Umfrage nach `evaluate_after` (mentor-skills-nm6.35, gleiches Ticket).
  - `skill-uebersicht.html`: „verschickt sie über das Werkzeug des Nutzers“ ersetzen durch „der
    Nutzer verschickt selbst“.
- **Schwellen gesetzt, nicht belegt:** 3 Antworten, 3 je Rollengruppe, 10 Tage Frist, Gleichstand
  beim Median zugunsten der Selbsteinschätzung. Ein Praxistest kann sie ändern.
- **Anspringen:** Ob die Beschreibung trifft und nicht mit `document` oder `data` kollidiert, misst
  mentor-skills-nm6.37.
- **Cloud-Formular** (Anlegen über einen Anschluss) nach V1; bräuchte eine Werkzeugfrage in
  `/setup` und eine Recherche zu Anschlüssen (nm6.25 kennt keine Formulare).
