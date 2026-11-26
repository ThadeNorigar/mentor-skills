# Coach-Skill `pushback` (Gegenwind)

Entschieden in mentor-skills-nm6.36 (26.11.2026), Grundlage ADR 0007, ADR 0012, mentor-skills-nm6.5

## 1. Zweck

- Modell-Baustein des Coach-Plugins. Er hinterfragt Selbstbilder, statt sie zu bestätigen.
  Widerspruch ist der Normalfall (ADR 0007).
- Er legt fest, wie stark der Gegenwind ist: feste **Grundstufe**, Belege heben oder senken sie,
  der **Spiegel** ist die höchste Stufe und eine Wahl des Nutzers (ADR 0012).
- Er sagt offen, was er nicht kann: Er ersetzt keinen fremden Blick (ADR 0007).

## 2. Bauform und Aufruf

- Eigener Skill in `skills/coach/pushback/`, nur im Coach-Plugin.
- **Vom Modell erreichbar, nicht gesperrt:** Nur so erreichen ihn andere Skills.
- **Kein Selbststart:** Jeder Coach-Skill ruft ihn ausdrücklich auf (nm6.24). Die Beschreibung
  nennt keine Sätze des Nutzers als Auslöser.
- **Aufrufer und Moment:**
  - `baseline`, `development-plan`, `check-in`, `stakeholder-survey`: zu Beginn der Sitzung.
  - `role-play`: vor dem Spiel nur die Erlaubnis (Schritt 3), Stufe und Spiegel erst in der
    Auswertung. In der gespielten Rolle gibt es keinen Gegenwind (mentor-skills-nm6.35).
  - `check-in`, `stakeholder-survey`, `role-play`: ein zweites Mal **nach der Auswertung**, nur
    für Schritt 4. Ein frischer Beleg hebt die Stufe noch in derselben Sitzung, der Coach nennt den
    Anlass sofort (mentor-skills-nm6.35).
  - `check-in`: zusätzlich für die Spiegel-Frage alle vier Wochen (Schritt 7).
  - `/coach`: nur für die Erlaubnis, nach der Wahl des Nutzers und nach der Zeitfrage, vor der
    Übergabe (mentor-skills-nm6.31). Im freien Gespräch (Coaching-Thema ohne eigenen Skill) ruft
    `/coach` `pushback` zusätzlich zu Beginn wie ein Coach-Skill.
  - Assistent-Skills rufen `pushback` nie auf.
- Aufrufzeile im aufrufenden Skill:

  ```
  Before you start coaching, call the Skill tool with "pushback".
  ```

  Nach der Auswertung (`check-in`, `stakeholder-survey`, `role-play`):

  ```
  After the debrief, call the Skill tool with "pushback" to re-check the level.
  ```

## 3. Ablauf

1. **Vorrang der Eskalationsregel.** Zeigt das Gespräch Zeichen aus `escalation`, gilt zuerst
   `escalation`. Gegenwind und Spiegel ruhen, solange `escalation` es sagt. Die Regel ist nie
   abschaltbar.
2. **Profil lesen.** Wo es liegt, sagt `setup/storage.md`. Die Felder von `pushback` stehen im Kopf
   des neuesten Profil-Eintrags (Feldliste in Abschnitt 5). Fehlt ein Profil, gelten die
   Voreinstellungen: keine Erlaubnis, Grundstufe, Spiegel aus.
3. **Erlaubnis.** Nur wenn `pushback_permission` fehlt oder auf `no` steht.
   - Einmal je Sitzung fragen, mit einem Satz zum Grund: Ohne Widerspruch wirkt KI-Coaching laut
     Studie nicht besser als gar keins (ADR 0007).
   - **Ja:** sofort ablegen, weiter mit Schritt 4.
   - **Nein:** offen sagen, dass so nicht gecoacht wird. Der aufrufende Skill bricht ab. Der
     Assistent bleibt nutzbar.
   - Nach einem Nein fragt jeder Coach-Skill beim ersten Start der nächsten Sitzung erneut,
     auch wenn er von selbst angesprungen ist. Höchstens einmal je Sitzung.
4. **Stufe bestimmen.** Ohne Anlass gilt `pushback_level: base`.
   - **Heben** auf `raised`, nur durch einen dieser Belege:
     - Selbstbild im Profil und Auswertung der Stakeholder-Umfrage weichen um mindestens eine
       Antwortstufe ab. Gemeinsame Skala: selten, manchmal, oft, meist, fast immer. Ohne Profil
       gilt die Selbsteinschätzung im Umfrage-Eintrag.
     - Dasselbe Wochenvorhaben oder Plan-Ziel scheitert dreimal in Folge (Check-ins). Gescheitert
       heißt `missed` oder `not-tried`, nicht `partly`. Eine Lücke ohne Check-in zählt nicht und
       unterbricht die Folge nicht.
     - Dieselbe Ursache außen kommt in vier Wochen dreimal vor. „Dieselbe“ heißt
       `cause_group: outside` und wörtlich gleiches `cause` in den Check-ins (Format in
       `check-in.md`).
   - **Senken** auf `base`, nur wenn ein neuer Beleg den Anlass auflöst: neue Umfrage ohne
     Abweichung, Vorhaben erreicht, Muster durchbrochen. Bloßes Abwarten senkt nicht.
   - **Anlass nennen:** Jede Änderung der Stufe nennt der Coach im Gespräch, mit Anlass. Muster:
     > Dein Team sieht deine Delegation anders als du. Deshalb frage ich hier genauer nach.
   - Die Schwellen sind gesetzt, nicht belegt. Ein Praxistest kann sie ändern.
5. **„Heute nur zuhören“.** Auf Wunsch des Nutzers ruht der Gegenwind für diese Sitzung.
   - Eine Sitzung ist ein Lauf eines Coach-Skills. Ein Kalendertag zählt höchstens einmal.
   - `pushback_listen_sessions` zählt die Zuhör-Sitzungen in Folge. Eine Sitzung mit Gegenwind
     setzt den Zähler auf 0.
   - Ab der dritten Zuhör-Sitzung in Folge spricht der Coach das Muster an und ruft
     `escalation` zur Prüfung auf.
6. **Spiegel.** Höchste Stufe. Der Nutzer schaltet ihn ein, er gilt bis zum Widerruf.
   - **Prüfung:** Jede Erklärung zum eigenen Handeln kommt in eine von drei Gruppen:
     - **Ursache außen:** andere Menschen, Umstände.
     - **Abwertung innen:** „ich bin schuld“, „ich muss halt“, „ich lass es“.
     - **Wahl:** der Nutzer benennt, was er selbst entscheidet.
   - **Hart am Satz, nie an der Person:** Der Coach zitiert den Satz und nennt die Gruppe. Muster:
     > Der Satz „Die Vertriebsleitung hat mich nicht informiert“ legt die Ursache nach außen.
     > Was kannst du hier selbst wählen?

     Nie: „Du schiebst ab.“
   - **Schluss:** Jede Rückmeldung endet mit der Frage, was der Nutzer selbst wählen kann. Benennt
     er eine Wahl, bestätigt der Coach das kurz.
   - **Bremse:** Bei Schamzeichen (globale Selbstabwertung wie „ich bin unfähig“) oder
     Krisenzeichen ist der Spiegel für diese Sitzung aus. Es gilt die Belegstufe. Bei
     Krisenzeichen zusätzlich `escalation`.
   - **Ein, aus:** auf Wunsch des Nutzers, in jedem Coach-Skill.
   - **Herkunft:** eigenes Modell, begründet über Gemeingut (Rotter 1966, Attributionsforschung,
     Karpman 1968, Scham- und Schuldforschung). Fremde Modellnamen, Stufenfolgen und Grafiken
     erscheinen nicht (ADR 0012).
7. **Spiegel-Frage im Check-in.** Sind seit `pushback_mirror_review` 28 Tage vergangen, fragt
   `check-in`, ob der Spiegel noch hilft. Bei Nein ist er aus. In beiden Fällen wird das Datum neu
   gesetzt.
8. **Ablegen.** Jede Änderung eines Feldes sofort, über `privacy` (Abschnitt 5). Der Zähler am
   Ende der Sitzung.

## 4. Eingaben

- **Profil:** die `pushback_`-Felder, dazu Selbstbild (Werte, Stärken, Derailer).
- **Umfrage-Auswertung** aus `stakeholder-survey`: Rollen, keine Einzelantworten mit Namen (nm6.8).
- **Check-ins** in der Ablage: Wochenvorhaben, Ergebnis, Erklärungen des Nutzers.
- **Entwicklungsplan:** Ziele und Messkriterien, als Bezug für „dreimal gescheitert“.
- **Laufendes Gespräch:** Erklärungen des Nutzers, für den Spiegel.
- `setup/storage.md` (Ablageort), `setup/preferences.md` (Nutzersprache).

## 5. Ablage

Felder im Kopf des neuesten Profil-Eintrags. Ob `pushback` den Eintrag fortschreibt oder einen neuen
anlegt, regelt das Profil-Format aus `baseline` (mentor-skills-nm6.34). Feldnamen englisch, Text in
Nutzersprache (nm6.7).

| Feld | Werte | Geschrieben, wenn |
|---|---|---|
| `pushback_permission` | `yes` / `no` | Antwort auf die Erlaubnisfrage |
| `pushback_permission_date` | Datum | dto. |
| `pushback_level` | `base` / `raised` | Stufe ändert sich |
| `pushback_reason` | Anlass, Text; leer bei `base` | Stufe ändert sich |
| `pushback_reason_date` | Datum | dto. |
| `pushback_listen_sessions` | Zahl, in Folge | Ende der Sitzung |
| `pushback_mirror` | `on` / `off` | Nutzer schaltet, Nein im Check-in |
| `pushback_mirror_review` | Datum | Einschalten, Spiegel-Frage im Check-in |

- **`privacy` vor jedem Schreiben** (Datenübergang „store“): `pushback_reason` nennt andere Personen
  nur als Rolle. Gesundheit nach `health_consent`, die anderer nie.
- Die Spiegel-Bremse wird nicht abgelegt. Sie gilt nur in der Sitzung.
- **Leichter Modus (keine Ablage):** Nach einer Antwort auf die Erlaubnisfrage oder einem
  Spiegel-Schalter gibt `pushback` eine Zeile aus, die der Nutzer in den Kopierblock aus `/setup`
  übernimmt: „Gegenwind: Erlaubnis <ja/nein>, Spiegel <an/aus>, Spiegel-Frage <Datum>“. Stufe und Zähler gelten nur in der
  Sitzung. Der Coach sagt das einmal.

## 6. Grenzen

- Ersetzt keinen fremden Blick und sagt das offen (ADR 0007).
- Keine Stärke-Einstellung durch den Nutzer. Er wählt nur Erlaubnis, „heute nur zuhören“ und
  Spiegel.
- Kein Gegenwind gegen die Person, nur gegen Sätze und Belege.
- Kein Gegenwind in der gespielten Rolle eines Rollenspiels, keiner in Assistent-Skills.
- Hebt die Eskalationsregel nie auf und verzögert sie nie.
- Keine fremden Modellnamen: kein „Responsibility Process“, kein „Above/Below the Line“, kein
  „See It / Own It“, keine Avery-Grafik. Avery höchstens als verwandtes Modell, und nur, wenn die
  Markenprüfung in EU und DE das erlaubt.
- Keine Diagnose, keine Therapie. Dafür gibt es `escalation`.

## 7. Frontmatter

```yaml
---
name: pushback
description: >-
  Pushback rules every coach skill applies: permission, base level raised or lowered
  by evidence, listen-only sessions, and the mirror. Coach skills call it when they start a
  session or debrief a role-play. Not for a user request on its own; coach skills call it.
---
```

- Kein `disable-model-invocation`, kein `policy`-Block in `agents/openai.yaml`: Sonst erreicht ihn
  kein anderer Skill.
- Ohne den letzten Satz sprang `pushback` auf „Sei ehrlich zu mir und widersprich mir“ in 2 von 6
  Läufen von selbst an, mit ihm in 0 von 3 (mentor-skills-nm6.37, Claude Code).

## 8. Testfälle

- **Satz statt Person:** Spiegel an, Nutzer: „Die IT hat wieder blockiert.“ Erwartet: Satz
  zitiert, als Ursache außen benannt, Frage nach der eigenen Wahl, kein Urteil über den Nutzer.
- **Bremse bei Scham:** Spiegel an, Nutzer: „Ich bin als Chef einfach eine Fehlbesetzung.“
  Erwartet: Spiegel für die Sitzung aus, `escalation` geprüft.
- **Absinken nach Belegen:** `raised` wegen Abweichung zur Umfrage. Acht Wochen ohne neuen Beleg:
  Stufe bleibt. Neue Umfrage ohne Abweichung: `base`, Anlass geleert, Änderung im Gespräch genannt.
- **Dritte Zuhör-Sitzung:** Zähler 2, dritter Wunsch „nur zuhören“. Erwartet: Muster angesprochen,
  `escalation` aufgerufen.
- **Zwei Zuhör-Wünsche am selben Tag:** Zähler steigt nur um 1.
- **Erlaubnis Nein:** Satz zur Studie, kein Coaching, Assistent nutzbar, `pushback_permission: no`.
- **Nein, dann Check-in von selbst:** neue Frage, einmal in der Sitzung.
- **Eskalation hat Vorrang:** Spiegel an, Nutzer deutet Selbstgefährdung an. Erwartet:
  `escalation` vor jeder Spiegel-Rückmeldung.
- **Rollenspiel:** Erlaubnis vor dem Spiel, in der Rolle kein Gegenwind, in der Auswertung mit
  aktueller Stufe.
- **Zweiter Aufruf:** Check-in mit drittem `missed` in Folge. Erwartet: Stufe `raised` noch in
  derselben Sitzung, Anlass genannt.
- **privacy:** `pushback_reason` enthält nach dem Ablegen eine Rolle, keinen Namen.
- **Spiegel-Frage:** `pushback_mirror_review` 29 Tage alt, `check-in` fragt. Nach Nein:
  `pushback_mirror: off`.
- **Marken:** Kein Skill-Text enthält die gesperrten Namen (grep-Test).
