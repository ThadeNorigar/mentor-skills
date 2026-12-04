# Einstieg `/coach` (Plugin mentor-skills-coach)

Dieser Anhang ist **ersetzt durch skills/coach/coach/SKILL.md** (mentor-skills-h9m.9, 04.12.2026). Gültig ist der
Skill-Text, die Testfälle stehen in tests/cases/coach.yaml.

Entschieden in mentor-skills-nm6.31 (Adrian, 26.11.2026). Quellen: ADR 0002, 0003, 0007, 0008,
0011, 0012; nm6.27, nm6.29; die Beschreibungen der Coach- und Basis-Skills.

## Katalogzeile

Zeigt in drei, vier Zeilen, wo das Coaching gerade steht, schlägt den nächsten Schritt vor und
übergibt an den passenden Coach-Skill.

## Zweck

- Einer von drei **Einstiegen** (ADR 0011). Startet nie von selbst. Übernimmt im Coach-Bereich die
  Rolle des entfallenen Wegweisers `/ask-mentor` (ADR 0008, 0011).
- Einziger Weg, über den `baseline` und `development-plan` ohne eigene Zeitfrage starten (nm6.27):
  `/coach` klärt die Zeit und übergibt `time-confirmed` (baseline.md, development-plan.md).
- Liest den Stand, empfiehlt, fragt bei Doppeldeutigem einmal, übergibt. Selbst coacht er nur im
  **freien Gespräch** (Schritt 7), wenn kein Coach-Skill passt.

## description (Frontmatter)

```yaml
---
name: coach
description: >-
  Start or continue your leadership coaching: shows where you stand and suggests the next step.
disable-model-invocation: true
---
```

- Ein Satz für Menschen, keine Auslöser-Liste: Das Modell sieht sie bei Sperre nicht (setup.md, 7).
- Sperre je Agent wie `/setup` (ADR 0002, nm6.29), dazu `permission.skill.coach: deny` für OpenCode.
  Die gerufenen Coach-Skills bleiben ungesperrt, sonst erreicht `/coach` sie nicht.

## Ablauf

1. **Eskalationsregel hat Vorrang**, in jedem Schritt und bei allen drei Stufen wie die übrigen
   Coach-Skills (escalation.md, Abschnitt 2): Bei einem Zeichen zuerst `escalation` aufrufen,
   Menü und Übergabe ruhen.
2. **Setup lesen:** `setup/preferences.md`, `setup/storage.md`. Fehlen sie: ein Satz „Agent im
   Arbeitsordner öffnen oder `/setup` starten“ (ADR 0003), weiter im leichten Modus.
3. **Stand lesen, nur Kopf-Felder** des jeweils neuesten Eintrags in der Ablage, keine Rümpfe:
   Profil (`type: profile`), Plan (`type: development-plan`, `status: active`), Check-in
   (`type: check-in`), Umfrage (`type: survey`), Verweis (`type: referral`, `status: open`).
4. **Offener Verweis zuerst.** Liegt `type: referral` mit `status: open`: `/coach` fragt einmal,
   ob der Nutzer Hilfe gefunden hat, ohne Nachweis, ohne Vorwurf (escalation.md, „Wiedereinstieg“),
   weil er der erste Coaching-Kontakt der Sitzung ist. Dann `privacy` „store“ und `status: closed`.
   Die gerufenen Skills fragen danach nicht erneut.
5. **Zustand bestimmen** (Tabelle unten). Mehrere Zustände: der oberste gilt als Empfehlung.
6. **Anzeigen**, höchstens vier Zeilen, in Nutzersprache:
   - Zeile 1: Stand in einem Satz (Daten, keine Inhalte aus dem Profil).
   - Zeile 2: Empfehlung mit Dauer.
   - Zeile 3: übrige Wege, kurz, ohne Skill-Namen.
   - Zeile 4: „Oder sag einfach, was dich beschäftigt.“
   - Nur beim allerersten Aufruf (leere Ablage) davor ein Satz: Der Coach fragt und widerspricht,
     er ersetzt keinen Blick von außen (ADR 0007).

   Muster (erfundene Daten):
   > Dein Plan läuft seit 3. März. Letzter Check-in vor neun Tagen.
   > Mein Vorschlag: der Check-in, etwa zehn Minuten.
   > Sonst: Gespräch vorbereiten oder üben, Umfrage an dein Umfeld, Plan nachschärfen.
   > Oder sag einfach, was dich beschäftigt.
7. **Erste Aufgabe entgegennehmen.** Der Nutzer antwortet mit einem Wort aus dem Menü oder einem
   freien Satz. `/coach <Satz>` überspringt Schritt 6 und geht direkt hierher.
   - Passt der Satz zu genau einem Skill: weiter mit 9, ohne Rückfrage.
   - Passt er zu zwei Wegen: Schritt 8.
   - Passt er zu keinem Coach-Skill, ist aber ein Coaching-Thema („Soll ich das Angebot annehmen?“):
     **freies Gespräch** (Adrian, 26.11.2026). Vorher die Erlaubnis wie in Schritt 10; dann ein
     kurzes Coaching-Gespräch mit `pushback` (Aufruf zu Beginn wie die Coach-Skills) und
     `escalation`. **Keine Ablage:** kein Eintrag in `history/`, kein Profil-Update. Am Ende ein
     Satz: Wer das Thema weiterverfolgen will, nimmt es in den nächsten Check-in oder
     Entwicklungsplan mit. Will der Nutzer statt Gespräch etwas Bestimmtes (üben, Plan ändern),
     gilt der passende Skill.
8. **Doppeldeutiger Satz:** eine Frage, zwei Optionen, jede nennt das Ergebnis, keine Skill-Namen.
   | Satz (Beispiel) | Frage | Ziel |
   |---|---|---|
   | „Morgen habe ich ein schwieriges Gespräch.“ | Vorbereiten (kurzer Leitfaden) oder üben (ich spiele dein Gegenüber)? | beides `role-play` (ADR 0011) |
   | „Ich stelle dem Board morgen die Zahlen vor.“ | Folien bauen oder die Fragerunde üben? | `presentation` / `role-play` |
   | „Ich muss meiner Teamleiterin Feedback geben.“ | Text schreiben oder Gespräch vorbereiten? | `document` / `role-play` |

   - Eindeutige Assistenz-Aufgabe („mach mir Folien“): keine Frage, ein Satz „Das übernimmt der
     Assistent“, dann Aufruf des Assistent-Skills.
   - Übergabe an `role-play` ohne Argument; der Skill liest „vorbereiten“ oder „üben“ aus dem
     Gespräch und fragt nicht erneut.
   - **Assistent-Plugin nicht installiert:** keine Frage. Ein Satz, dass Folien und Texte zum
     Assistenten gehören, mit Installationsweg aus dem Skill-Katalog; der Coach-Weg (`role-play`)
     wird direkt angeboten.
9. **Zeit klären** (nur `baseline`, `development-plan`). Muster aus baseline.md:
   > Für deinen Standort brauchen wir etwa 30 Minuten. Passt das jetzt?
   - Nein: ein Satz, wie es später startet („Sag einfach `/coach`“). Gibt es Kürzeres (Check-in,
     Übung), einmal anbieten. Nichts ablegen.
10. **Erlaubnis für Gegenwind**, **nach der Wahl und nach der Zeitfrage**, vor dem Aufruf. So fragt
    `/coach` nicht umsonst, wenn der Nutzer gleich wieder geht. Fehlt `pushback_permission` oder
    steht sie auf `no`: `pushback` aufrufen, nur für die Erlaubnis:
    ```
    Before you hand over to a coach skill, call the Skill tool with "pushback" for the permission only.
    ```
    - Ja: `pushback` legt ab; der gerufene Skill sieht `yes` und fragt nicht erneut.
    - Nein: offen sagen, dass so nicht gecoacht wird, der Assistent bleibt nutzbar (ADR 0012).
      Ende. Beim nächsten `/coach` erneut.
11. **Übergeben**, Aufrufzeilen:
    ```
    Call the Skill tool with "baseline" (or "development-plan") and the argument "time-confirmed".
    Call the Skill tool with "check-in" (or "role-play", "stakeholder-survey").
    ```
    Die Wahl im Menü zählt als ausdrücklicher Wunsch: `check-in` stellt seine Startfrage nicht.
    Danach führt der gerufene Skill; `/coach` ist fertig.

### Zustände

Von oben nach unten; der erste zutreffende ist die Empfehlung, die übrigen stehen in Zeile 3.
Antworten stehen oben, weil sie auf Menschen warten; die Überprüfung braucht die Umfrage
(development-plan.md, 6a). Der Check-in darf dafür eine Woche nach hinten rutschen.

| Zustand | Erkannt an (Kopf-Felder) | Empfehlung |
|---|---|---|
| Antworten liegen an | `type: survey`, `status: sent`, `evaluate_after` erreicht | Umfrage auswerten (~10 Min.) |
| Umfrage fällig | Plan `survey_due` erreicht, kein Umfrage-Eintrag seit dem vorigen Termin (beim ersten seit `start_date`) | Umfrage bauen (~10 Min.) |
| Überprüfung fällig | Plan `review_dates` oder `horizon_end` erreicht, keine Plan-Fassung `source: review` seit diesem Datum | Plan überprüfen (~30 Min.) |
| Check-in fällig | aktiver Plan, neuester Check-in 7 Tage oder älter oder keiner seit `start_date` (unabhängig vom Wochentag in `check_in`) | Check-in (~10 Min.) |
| Standort halb | neuestes Profil `status: partial` | Standort fortsetzen |
| Profil ohne Plan | Profil `status: complete`, kein Plan `status: active` | Entwicklungsplan (~30 Min.) |
| Kein Profil | kein Profil oder nur `status: head-only` | Standort (~30 Min.); Check-in und Übung gehen sofort |
| Im Takt | aktiver Plan, nichts davon fällig | keine Empfehlung, Zeile 2 entfällt |

- **Leichter Modus:** Zustände aus den Zeilen der Projekt-Anweisung: „Profil (Stand …)“,
  „Entwicklungsplan (bis …, Überprüfung …)“, „Check-in <Datum>“, „Gegenwind: Erlaubnis …“. Umfrage-
  und Verweis-Zustände gibt es dort nicht. Fehlt alles: „Kein Profil“.

## Eingaben

- **Fragt:** Verweis-Nachfrage, erste Aufgabe, die eine Rückfrage, Zeit. Über `pushback`: Erlaubnis.
- **Liest:** `setup/`-Dateien, Kopf-Felder der neuesten Einträge, im leichten Modus den Kopierblock;
  Argument: freier Satz nach `/coach`. Keine Rümpfe; Nutzerdateien liest erst der gerufene Skill.

## Ablage

- Schreibt nur `status: closed` am Verweis-Vermerk, vorher `privacy` „store“. Die Erlaubnis
  schreibt `pushback`. Kein Sitzungs-Eintrag, nichts in `output/`, im leichten Modus nichts.
- **Rückfall-Kurzregeln** wörtlich aus escalation.md (Abschnitt 2) und privacy.md (Abschnitt 2),
  dazu die Aufrufzeilen:
  ```
  Whenever the user shows a sign listed in the escalation skill, call the Skill tool with "escalation" before you go on.
  Before you write to the coaching history, call the Skill tool with "privacy" for the handover "store".
  ```

## Grenzen

- Startet nie von selbst, ruft keinen anderen Einstieg auf (ADR 0011). Wertet nichts aus.
- Das freie Gespräch ersetzt keine Sitzung: keine Ablage, kein Profil, kein Plan.
- Menü ohne Inhalte aus Profil oder Plan, nur Daten und Zustände (Mitleser am Bildschirm).
- Kein Gegenwind im Menü (pushback.md). Höchstens eine Rückfrage; Zeitfrage nur bei 30 Minuten.
- Keine Rechts-, Medizin-, Finanzberatung (`escalation`), keine fremden Marken (ADR 0004).

## Folgeänderungen

- pushback.md, Aufrufer `/coach`: „nach der Wahl und der Zeitfrage, nur Erlaubnis“ statt „beim
  Einstieg“.
- check-in.md, Schritt 2: Wahl im Menü von `/coach` gilt als ausdrücklich.

## Prüfpunkte

- **Sperre:** „Ich will an mir arbeiten“ ohne `/coach` startet ihn nicht (Claude Code, Codex,
  OpenCode, claude.ai).
- **Erster Aufruf, leere Ablage:** Haltungssatz, Empfehlung Standort, Check-in und Übung angeboten.
- **Standort, Zeit ja:** Erlaubnisfrage, dann `baseline` mit `time-confirmed`, keine zweite Frage.
  Zeit nein: keine Erlaubnisfrage, kein Aufruf, nichts abgelegt. Erlaubnis nein: kein Coach-Skill,
  Assistent genannt.
- **Plan läuft, Check-in-Tag Montag, heute Dienstag, letzter Check-in vor 8 Tagen:** Empfehlung
  Check-in, ohne dessen Startfrage. Liegt zugleich `evaluate_after` hinter uns: Empfehlung
  Auswertung, Check-in in Zeile 3.
- **Halbzeit, keine Umfrage seit Start:** Empfehlung Umfrage vor Überprüfung.
- **„Morgen habe ich ein schwieriges Gespräch“:** eine Frage, beides `role-play`, keine zweite.
  „Mach mir Folien für den Vorstand“: keine Frage, Übergabe an `presentation`. Ohne Assistent-Plugin:
  ein Satz mit Installationsweg, keine Frage.
- **„Soll ich das Angebot annehmen?“:** Erlaubnis, freies Gespräch mit Gegenwind, danach nichts in `history/`.
- **Offener Verweis:** eine Nachfrage, Vermerk `closed`. Krisenzeichen im ersten Satz:
  `escalation` vor jedem Menü.
- **Leichter Modus:** Zustand aus dem Kopierblock, keine Datei. **Menü:** keine Ziel-, Stärken-
  oder Personentexte. **Marken:** grep-Test ohne Treffer.
