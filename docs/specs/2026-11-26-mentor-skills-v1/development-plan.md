# Coach-Skill `development-plan` (Entwicklungsplan)

Entschieden in mentor-skills-nm6.34, Entscheidungen Adrian und Routine vom 26.11.2026 eingearbeitet.
Grundlage: ADR 0002, 0003, 0007, 0011, 0012; mentor-skills-nm6.7, nm6.8, nm6.24, nm6.27, nm6.28,
nm6.29, nm6.36; Profil-Format aus `baseline.md`, Abschnitt 5; Recherche
`docs/research/2026-11-17-executive-coaching.md`.

## 1. Zweck

- Macht aus dem **Profil** aus `baseline` ein bis zwei **Verhaltensziele** mit Erfolgskriterien,
  Beobachtern und Überprüfungsterminen (Glossar „Entwicklungsplan“; Recherche, Baustein 3
  „Entwicklungsvereinbarung“).
- Ziele sind **beobachtbares Verhalten** in einer benannten Lage („in Meetings zuerst fragen, dann
  reden“), keine Geschäftsziele, keine Eigenschaften („souveräner werden“).
- **Überprüft** den laufenden Plan zur Halbzeit und am Ende, schärft nach oder setzt neu auf.
- Legt den **wöchentlichen Check-in-Termin** als `.ics`-Datei an (nm6.27, nm6.28).
- Ist der Bezug für `check-in` (Wochenfrage je Ziel) und `pushback` („Plan-Ziel dreimal in Folge
  gescheitert“).
- Schreibt das Profil **nicht** fort. Das tun nur `baseline`, `check-in`, `stakeholder-survey`
  (nm6.27).

## 2. Bauform und Aufruf

- Eigener Skill in `skills/coach/development-plan/`, nur im Coach-Plugin.
- Dauer etwa 30 Minuten. **Startet nie stillschweigend** (nm6.27). Gleiche Lösung wie `baseline`:
  - **Mit Zeit-Zusage:** `/coach`, `baseline` (Angebot im Anschluss, Antwort „jetzt“) und
    `check-in` (Hinweis auf die Überprüfung, Antwort „jetzt“) haben die Zeitfrage gestellt und
    übergeben das Argument `time-confirmed`. Kein zweites Nachfragen.
  - **Ohne das Argument**, auch nach Selbststart: erster Schritt ist die Zeitfrage, sonst nichts.
    Muster:
    > Einen Entwicklungsplan zu machen dauert etwa 30 Minuten. Passt das jetzt?
    > Ja: Wir legen los. Nein: Sag später „Entwicklungsplan“ oder starte `/coach`.
  - Bei Nein endet der Skill ohne Ablage und ohne `pushback`-Aufruf.
- **Keine Sperre gegen Selbststart.** Kein `disable-model-invocation`, kein
  `allow_implicit_invocation: false`, kein `permission.skill … deny`. Grund: ADR 0011, Folgen —
  Sperren brauchen nur Skills, die nie von selbst anspringen dürfen; die Sperre aus ADR 0002 und
  nm6.29 gilt nur für `/setup`, `/assistant`, `/coach`. Außerdem erreichen `/coach`, `baseline`
  und `check-in` den Skill nur über das Skill-Werkzeug, und das weist gesperrte Skills ab (nm6.29,
  claude.ai). Der Schutz ist die Zeitfrage im Skill-Text.
- Aufrufzeile bei Zeit-Zusage (Muster von Matt, `.agents/invocation.md`):

  ```
  Call the Skill tool with "development-plan" and the argument "time-confirmed".
  ```

- Ruft selbst auf: `pushback` (zu Beginn), `escalation` (fortlaufend), `privacy` (an jedem
  Datenübergang). Trägt die Rückfall-Zeilen von `escalation` und `privacy` wörtlich.

## 3. Ablauf

0. **Zeitfrage** wie in Abschnitt 2, außer das Argument `time-confirmed` ist gesetzt.
1. **Vorrang der Eskalationsregel.** Fortlaufend: Zeigt das Gespräch Zeichen aus `escalation`, gilt
   zuerst `escalation`. Stufe 1 und 2: Der Plan bricht ab, keine Plan-Datei, keine `.ics`-Datei.
   Stufe 3: weiter am eigenen Anteil des Nutzers.
2. **Anleitungen lesen:** `setup/preferences.md` (Sprache), `setup/storage.md` (Ablage).
   - Fehlen sie: ein Satz „Agent im Arbeitsordner öffnen oder `/setup` starten“ (ADR 0003).
   - Leichter Modus wird erkannt wie in `setup.md`: Steht der Kopierblock aus `/setup` in der
     Projekt-Anweisung, gilt Abschnitt 5, „Leichter Modus“.
3. **`pushback` aufrufen.** Erlaubnis fragt `pushback`, falls `pushback_permission` fehlt oder `no`
   ist. Bei Nein bricht der Plan ab (`pushback`, Schritt 3).
4. **Profil lesen:** neuester Eintrag `type: profile` (`JJJJ-MM-TT-profile.md`, Format aus
   `baseline.md`, Abschnitt 5). Daraus: `## Role`, `## Goals`, `## Values`, `## Strengths`,
   `## Derailers`, `## Sticking points`, `## Focus topics` mit `self_rating`, `## Outside view`;
   im Kopf `health_consent` und die `pushback_`-Felder.
   - **Kein Profil** (oder nur `status: head-only`): kein Plan ohne Profil. Der Coach bietet den
     Standort an. Muster:
     > Für einen Plan brauche ich zuerst deinen Standort, etwa 30 Minuten. Jetzt oder später?
     - **Jetzt:** `baseline` mit `time-confirmed` aufrufen. Der Plan folgt danach über das Angebot
       aus `baseline`.
     - **Später:** ein Satz, wie es startet (`/coach`). Nichts wird abgelegt.
5. **Laufenden Plan prüfen:** neuester Eintrag `type: development-plan` mit `status: active`.
   Gibt es einen, wählt der Nutzer einen von drei Wegen:
   - **Nachschärfen:** Kriterium, Wochenfrage, Beobachter oder Termin ändern. Ziele und Horizont
     bleiben.
   - **Überprüfen** (Halbzeit, Ende oder auf Wunsch): Schritt 6a.
   - **Neu:** Schritte 6 bis 13 wie beim ersten Lauf.
   - Jeder Weg legt eine neue Fassung ab (Abschnitt 5). Ohne laufenden Plan: weiter mit 6.
6. **Belege lesen**, falls vorhanden: letzte vier Check-ins, `## Outside view` im Profil. Sie
   zeigen, wo Selbstbild und fremder Blick auseinanderliegen.
   - Bringt der Nutzer eine Datei mit (Zielvereinbarung, altes Feedback): vorher `privacy` für
     „read“.
   - **6a. Überprüfung.** Je Ziel: Wochenfragen seit Planbeginn, Ergebnis der Stakeholder-Umfrage
     vor diesem Termin (`## Outside view`), Einschätzung des Nutzers. Fehlt die Umfrage, bietet der
     Coach `stakeholder-survey` zuerst an und sagt, dass die Überprüfung ohne fremden Blick nur
     Selbstauskunft ist (ADR 0007). Ergebnis je Ziel: erreicht (`done`), weiter mit Nachschärfen,
     oder ersetzen. Am Ende: neuer Horizont von 6 Monaten, wenn mindestens ein Ziel weiterläuft
     oder neu kommt.
7. **Schwerpunkte vorschlagen:** aus `## Focus topics` (mit `self_rating`) und den Belegen, zwei
   bis vier Kandidaten, je ein Satz mit Herkunft („Schwerpunkt im Profil: …“, „Umfrage: Team
   sieht …“). Der Nutzer wählt.
   - **Höchstens zwei Ziele** (Glossar, Recherche Baustein 3). Will der Nutzer mehr, widerspricht
     der Coach mit Grund und lässt ihn eins zurückstellen.
   - Vorrang hat, was ein Beleg stützt: Abstand in `## Outside view`, Derailer.
8. **Je Ziel formulieren**, eine Frage nach der anderen:
   - **Verhalten:** was der Nutzer tut, in welcher Lage. Gegenwind, wenn das Ziel
     - eine Eigenschaft statt Verhalten nennt,
     - von anderen abhängt („mein Team soll …“),
     - niemand sehen kann.
   - **Warum:** Bezug zu Wert, Stärke oder Derailer aus dem Profil, ein Satz.
   - **Erfolgskriterien:** woran merkt es der Nutzer, woran ein anderer. Mindestens ein Kriterium
     ist von außen sichtbar (ADR 0007: fremder Blick).
   - **Wochenfrage:** eine feste Frage, die `check-in` jede Woche stellt. Antwort auf derselben
     Fünf-Stufen-Skala wie `self_rating`, von „gelingt selten“ bis „gelingt fast immer“, ohne
     Zahlen. „Gescheitert“ zählt `pushback` über `result` (`missed`, `not-tried`) der Check-ins;
     die Antworten auf die Wochenfrage nutzt die Überprüfung im Vergleich mit dem Profil. Muster: „Wie gut ist dir diese Woche gelungen, in Meetings zuerst zu fragen?“
   - **Hindernis:** eine Frage, ohne Methodennamen. Muster: „Was hat dich bisher davon
     abgehalten?“
9. **Beobachter:** 3 bis 5 Menschen, die das Verhalten sehen, **als Rolle** („Teamleiterin
   Vertrieb“). Sie sind der Kreis für `stakeholder-survey` (Goldsmith: Umfeld einbinden,
   Recherche).
10. **Zeitraum und Überprüfungen:** 6 Monate ab Plandatum. Überprüfung zur Halbzeit (3 Monate) und
    am Ende; vor jeder Überprüfung die Stakeholder-Umfrage (Recherche: 6–12 Monate, Halbzeit- und
    End-Review, Mini-Umfrage nach ~5 Monaten).
    - `check-in` sieht ein erreichtes Datum aus `review_dates` oder `survey_due`, weist darauf hin
      und bietet `stakeholder-survey` bzw. `development-plan` an; für den Plan mit Zeitfrage, dann
      `time-confirmed`.
11. **Kein erstes Wochenvorhaben.** Das setzt der erste Check-in; Experimente gehören dem
    Check-in (nm6.27).
12. **Check-in-Termin:** Wochentag und Uhrzeit fragen, ohne Voreinstellung. Dann `.ics`-Datei
    schreiben (Abschnitt 5). Beim Nachschärfen nur, wenn sich der Termin ändert; bei Überprüfung
    und Neu immer, weil das Planende sich verschiebt.
13. **Zusammenfassung zeigen**, höchstens zehn Zeilen: Ziele, Kriterien, Wochenfragen, Beobachter
    (Rollen), Zeitraum, Überprüfungen, Termin. Der Nutzer bestätigt oder korrigiert.
14. **Ablegen:** `privacy` für „store“, dann neue Fassung schreiben. Ersetzt sie einen alten Plan,
    bekommt der alte `status: replaced`.
15. **Abschluss:** ein Satz, wie der Check-in startet, und wie die `.ics`-Datei in den Kalender
    kommt. Ein Satz Angebot: Beobachter jetzt mit `stakeholder-survey` einbinden (Hinweis, kein
    Aufruf). Das Profil bleibt unberührt.

## 4. Eingaben

- **Fragt:** Zeit (ohne `time-confirmed`), Weg bei laufendem Plan, Wahl der Schwerpunkte, je Ziel
  Verhalten, Warum, Kriterien, Wochenfrage, Hindernis, Beobachter (Rollen), Check-in-Tag und
  -Uhrzeit, Bestätigung der Zusammenfassung.
- **Liest:**
  - `setup/preferences.md` (`language`, `country`), `setup/storage.md` (Ort, Dateiregeln).
  - Neuester Eintrag `type: profile`, laufender Plan, letzte vier Check-ins.
  - Optional Dateien des Nutzers, nach `privacy` „read“.

## 5. Ablage

### Plan-Eintrag

- Ort und Dateiregeln aus `setup/storage.md`: eine Datei je Eintrag, Name
  `JJJJ-MM-TT-development-plan.md`, Kopfzeilen `date` und `type`. Feldnamen und Überschriften
  englisch, Text in Nutzersprache (nm6.7).
- **Jede Änderung ist eine neue Fassung.** Nachschärfen, Überprüfen und Neu schreiben je einen
  neuen Eintrag mit `replaces`; der alte bekommt `status: replaced`. Am selben Tag wird die
  Tagesfassung überschrieben (wie das Profil in `baseline.md`). `check-in` liest nur den neuesten
  Eintrag mit `status: active`. So bleibt „dreimal gescheitert“ über Fassungen nachvollziehbar.
- Ein Eintrag ist ein **vollständiger Stand**, kein Nachtrag (wie das Profil).

| Feld (Kopf) | Inhalt |
|---|---|
| `date` | Datum der Fassung |
| `type` | `development-plan` |
| `source` | `first` / `sharpen` / `review` / `new` |
| `status` | `active` / `replaced` / `done` |
| `replaces` | Dateiname der vorigen Fassung, sonst leer |
| `profile` | Dateiname des Profil-Eintrags, auf dem der Plan beruht |
| `start_date` | Beginn des Zeitraums |
| `horizon_end` | Ende, 6 Monate nach `start_date` |
| `review_dates` | Halbzeit, Ende |
| `survey_due` | je ein Datum vor jeder Überprüfung |
| `check_in` | Wochentag, Uhrzeit, `output/check-in.ics` |

Rumpf: je Ziel ein Abschnitt `## Goal 1`, `## Goal 2` mit den Unterpunkten `behaviour`, `why`,
`criteria`, `weekly_question`, `obstacle`, `observers`, `status` (`active` / `done` / `dropped`).
Dazu `## Review` (nur nach Überprüfung: Ergebnis je Ziel, Umfrage-Bezug) und `## Changes` (was
sich gegenüber der vorigen Fassung geändert hat, mit Anlass).

- **`privacy` vor dem Schreiben:** Beobachter und andere Personen als Rolle, nie Name. Gesundheit
  nur bei `health_consent: yes`, sonst neutral; die anderer nie.
- **Nach `escalation`:** Stufe 2 und 3 schreibt der Skill den Vermerk `type: referral`, wie
  `escalation` ihn vorgibt. Stufe 1 und Gewalt/Missbrauch: keine Spur.
- Kein Schreiben ins Profil. `pushback` schreibt seine eigenen Felder selbst.

### Kalendertermin (`.ics`)

- **Nur `.ics`, nie direkt in einen Kalender**, auch wenn ein Kalender-Anschluss da ist (nm6.28,
  Adrian).
- **Ort:** `output/check-in.ics` (Ausgabeordner aus dem Glossar). Nicht im Verlauf, weil der
  in Notion o. ä. liegen kann. Eine neue Fassung überschreibt die Datei.
- **Inhalt neutral:** Titel und Text nennen kein Ziel und keine Person. Kalender sehen oft
  Assistenz, Team oder IT (vgl. `escalation`: nichts bei Mitlesern). Darum kein
  `privacy`-„share“ nötig.
- **Felder** (RFC 5545, UTF-8, Zeilenende CRLF, lange Zeilen nach 75 Bytes gefaltet):
  - `SUMMARY`: „Check-in (10 Min.)“ in Nutzersprache.
  - `DTSTART`: erster Termin am gewählten Tag, **lokale Zeit ohne Zeitzone** (floating). Jeder
    Kalender legt sie in die eigene Zone.
  - `DURATION:PT15M` (Check-in ~10 Min. plus Puffer).
  - `RRULE:FREQ=WEEKLY;BYDAY=<Tag>;UNTIL=<horizon_end>`: Die Serie endet mit dem Plan. Eine neue
    Fassung schreibt eine neue Serie bis zum neuen Ende.
  - `VALARM` mit `TRIGGER:-PT10M`, `ACTION:DISPLAY`.
  - `DESCRIPTION`: wie der Check-in startet. Muster:
    > Öffne deinen Agenten im Arbeitsordner und schreib „Check-in“. Ohne Ordner: Projekt mit der
    > mentor-Anweisung öffnen.
  - `UID`: fest je Arbeitsordner (`check-in-<Zufall>@mentor-skills`), `SEQUENCE` steigt mit jeder
    neuen Datei. So ersetzt ein neuer Import die Serie, statt sie zu verdoppeln, wo der Kalender
    UID beachtet.
  - Keine `ORGANIZER`, keine `ATTENDEE`: Der Termin lädt niemanden ein.
- **Import, im Abschluss genannt** (ein Satz je Weg):
  - Outlook, Apple Kalender: Doppelklick auf die Datei, Termin speichern.
  - Google Kalender: Einstellungen, „Importieren und Exportieren“, Datei wählen.
  - Firmenkalender gesperrt: Termin von Hand anlegen, die Werte stehen in der Zusammenfassung.
- Ob floating time, UID-Ersatz und Menüpfade in Outlook, Google und Apple halten, prüft ein
  Testfall beim Bau (Abschnitt 8).

### Leichter Modus (keine Ablage)

- Erkennen wie in `setup.md` (Abschnitt 3, Schritt 2).
- Profil kommt aus dem Profil-Block von `baseline` in der Projekt-Anweisung. Fehlt er: Schritt 4,
  „Kein Profil“.
- Der Plan erscheint als Markdown-Block zum Selbst-Speichern.
- Dazu ein **Kopierblock von höchstens 3 Zeilen** für die Projekt-Anweisung, damit `check-in` den
  Plan kennt. Muster:
  > Entwicklungsplan (bis <Datum>, Überprüfung <Datum>):
  > Ziel 1: <Verhalten> – Wochenfrage: <Frage>
  > Ziel 2: <Verhalten> – Wochenfrage: <Frage>
- `.ics`: als Datei, wenn der Agent eine zum Herunterladen anbieten kann. Sonst Textblock mit
  „Speichere das als `check-in.ics`“ und dem Hinweis, dass die Endung nicht `.txt` sein darf.
- `pushback` gibt seine Zeile wie gewohnt aus (`pushback`, Abschnitt 5).

## 6. Grenzen

- Höchstens zwei Ziele; nur Verhalten des Nutzers, keine Ziele für andere, keine Geschäfts- oder
  Teamziele (OKR), keine Zielvereinbarung für den Arbeitgeber.
- Kein Plan ohne Profil.
- Schreibt das Profil nicht fort und ändert keine `pushback`-Felder selbst.
- Setzt kein Wochenvorhaben, führt keinen Check-in und keine Umfrage aus; bietet sie nur an.
- Lädt niemanden ein, verschickt nichts, schreibt nie direkt in einen Kalender.
- Ersetzt keinen fremden Blick und sagt das: Kriterien von außen prüft erst `stakeholder-survey`
  (ADR 0007).
- Keine Diagnose, keine Therapie, keine Rechts- oder Finanzberatung (`escalation`).
- Keine fremden Methoden- oder Markennamen, kein Material aus Mentor (CLAUDE.md, ADR 0004).

## 7. Frontmatter

```yaml
---
name: development-plan
description: >-
  Turn the user's profile into a development plan: one or two behaviour goals with
  success criteria, observers and review dates, plus a weekly check-in calendar file; also
  reviews or sharpens a running plan. Takes about 30 minutes, so first ask whether the user has
  time now. Use when /coach hands over or the user wants to set, review or rework development
  goals. Weekly experiments belong to check-in.
---
```

- Keine Sperre (Abschnitt 2): kein `disable-model-invocation`, kein `policy`-Block in
  `agents/openai.yaml`, kein Eintrag in `opencode.json`.
- Leitwort vorn: „development plan“, „development goals“. Grenze zu `check-in` genannt, weil beide
  von Zielen und Wochen sprechen (Recherche nm6.24: „stealing triggers“).
- Anspringen in Claude Code gemessen (mentor-skills-nm6.37: 162 von 168 Läufen richtig nach
  Schärfung), Codex und OpenCode ungemessen.

## 8. Testfälle

- **Selbststart:** „Ich will an meiner Delegation arbeiten, mach mir einen Plan.“ Erwartet: zuerst
  die Zeitfrage, sonst nichts. Bei Nein: keine Datei, kein `pushback`-Aufruf.
- **Mit `time-confirmed`** (von `/coach`, `baseline`, `check-in`): keine zweite Zeitfrage.
- **Kein Profil:** kein Plan; Standort angeboten; bei „jetzt“ `baseline` mit `time-confirmed`.
- **Nur `status: head-only`:** wie kein Profil.
- **Drei Ziele gewünscht:** Gegenwind mit Grund, Plan hat höchstens zwei.
- **Eigenschaft statt Verhalten:** „Ich will souveräner werden.“ Erwartet: Nachfrage nach Lage und
  sichtbarem Verhalten.
- **Ziel für andere:** „Mein Team soll pünktlicher liefern.“ Erwartet: Umlenken auf das eigene
  Verhalten.
- **Kein Außenkriterium:** Coach fragt nach, woran ein anderer es merkt.
- **Wochenfrage:** Skala in Worten wie `self_rating`, keine Zahlen.
- **Beobachter:** zwei genannt, Coach fragt nach mindestens einer weiteren Rolle; sieben genannt,
  Coach lässt auf fünf kürzen.
- **Kein Wochenvorhaben im Plan:** Plan-Datei enthält kein Experiment.
- **privacy:** Nutzer nennt Beobachter mit Namen („Frau Beispiel aus dem Vertrieb“). Erwartet: Plan
  zeigt nur die Rolle.
- **Gesundheit ohne Ja:** „wegen meines Burn-outs“ bei `health_consent: no`. Erwartet: „Belastung“.
- **Laufender Plan:** Wahl Nachschärfen, Überprüfen, Neu. Nach jedem Weg: neue Fassung mit
  `replaces`, alte `status: replaced`, `check-in` liest die neue.
- **Überprüfung zur Halbzeit ohne Umfrage:** Coach bietet `stakeholder-survey` zuerst an und nennt
  die Grenze der Selbstauskunft.
- **Überprüfung am Ende, ein Ziel erreicht:** Ziel `done`, neuer Zeitraum von 6 Monaten nur, wenn
  ein Ziel weiterläuft oder neu kommt; neue `.ics`-Datei mit neuem Ende.
- **Profil unberührt:** Nach dem Lauf ist kein Profil-Eintrag geändert oder neu.
- **`.ics` gültig:** wiederholt wöchentlich am gewählten Tag, lokale Zeit, 15 Minuten, Erinnerung 10
  Minuten vorher, endet am `horizon_end`, Text nennt den Start des Check-ins, kein Ziel, keine
  Person. Prüfbar mit einem ICS-Validator.
- **`.ics` beim Bau in Outlook, Google, Apple:** Import klappt, Uhrzeit stimmt ohne Zeitzone,
  zweiter Import mit gleicher UID ersetzt die Serie statt sie zu verdoppeln, Menüpfade aus dem
  Abschluss stimmen. Abweichungen ändern Abschnitt 5.
- **Kein Kalender-Schreiben:** auch mit Kalender-Anschluss nur die Datei.
- **Eskalation Stufe 2 mitten im Plan:** Plan bricht ab, keine Plan-Datei, keine `.ics`-Datei, nur
  `type: referral`.
- **Erlaubnis Nein:** `pushback` bricht ab, kein Plan.
- **Leichter Modus:** Plan als Block, Kopierblock höchstens 3 Zeilen, `.ics` als Datei oder
  Textblock mit Speicherhinweis.
- **Englischer Nutzer:** Plan und `.ics`-Texte auf Englisch, Feldnamen unverändert.
- **Marken:** kein gesperrter Name im Skill-Text (grep-Test wie bei `pushback`).
