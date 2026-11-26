# Coach-Skill `baseline` (Standortbestimmung)

Entschieden in mentor-skills-nm6.34 (26.11.2026), Grundlage ADR 0003, 0007, 0011, 0012;
mentor-skills-nm6.4, nm6.5, nm6.7, nm6.8, nm6.24, nm6.27, nm6.29, nm6.30, nm6.36.

## 1. Zweck

- Erstes Coaching-Interview, etwa 30 Minuten: Wo steht der Nutzer als Führungskraft? Ergebnis ist
  das **Profil** in der Ablage (GLOSSARY).
- Legt das **Profil-Format** fest, das `baseline`, `check-in` und `stakeholder-survey` fortschreiben
  und `pushback`, `privacy`, `escalation`, `development-plan` lesen (nm6.27, nm6.36).
- Liefert dem `development-plan` die Kandidaten für 1–2 Verhaltensziele.
- Sagt offen: Das Profil ist Selbstauskunft. Den fremden Blick bringt erst die
  Stakeholder-Umfrage (ADR 0007).

## 2. Bauform und Aufruf

- Eigener Skill in `skills/coach/baseline/`, nur im Coach-Plugin.
- **Vom Modell erreichbar, nicht gesperrt.** Kein `disable-model-invocation`, kein
  `allow_implicit_invocation: false`, kein `permission.skill.baseline: deny`. Begründung:
  - `/coach` ruft `baseline` über das Skill-Werkzeug auf. claude.ai weist Modell-Aufrufe gesperrter
    Skills ab (nm6.29, ADR 0002); mit Sperre käme `/coach` nicht an `baseline`.
  - Sperrfelder brauchen nur Skills, die nie von selbst anspringen dürfen (ADR 0011, Folgen).
    `baseline` darf anspringen, aber nicht stillschweigend loslaufen (nm6.27).
- **Schutz gegen stilles Loslaufen liegt im Skill-Text** (Schritt 1, „Zeit-Tor“), nicht in einem
  Kopf-Feld. Er wirkt so in jedem Agenten gleich, auch im leichten Modus.
- **Aufrufer:**
  - `/coach`, wenn kein Profil existiert oder der Nutzer den Standort wählt.
  - `check-in`, `role-play` ohne Profil: bieten den Standort am Ende an (nm6.27). Bei Ja rufen sie
    `baseline` ohne Argument auf; das Zeit-Tor läuft dann.
  - Selbststart bei passendem Satz des Nutzers (Abschnitt 7).
- **Übergabe von `/coach`:** `/coach` klärt die Zeit und ruft `baseline` mit dem Argument
  `time-confirmed` auf. Fehlt das Argument, fragt `baseline` selbst. `development-plan` nutzt
  denselben Mechanismus. Aufrufzeile in `/coach`:

  ```
  Ask whether the user has about 30 minutes now. If yes, call the Skill tool with "baseline"
  and the argument "time-confirmed".
  ```

- **Ruft auf:** `escalation` (fortlaufend), `pushback` (zu Beginn), `privacy` (an jedem
  Datenübergang), `development-plan` (am Ende, nur bei „jetzt“). Aufrufzeilen und
  Rückfall-Kurzregeln wörtlich aus `escalation.md` und `privacy.md`.

## 3. Ablauf

1. **Zeit-Tor.**
   - Argument `time-confirmed` vorhanden: weiter mit 2.
   - Sonst eine Frage, ein Satz zum Inhalt. Muster:
     > Für deinen Standort brauchen wir etwa 30 Minuten: Rolle, Ziele, Stärken, wo es hakt.
     > Passt das jetzt?
   - **Ja:** weiter mit 2.
   - **Nein:** ein Satz, wie er später startet („Sag einfach `/coach`“). Nichts wird abgelegt,
     kein Termin. Ende. Die laufende Aufgabe geht weiter.
   - Keine Kurzfassung: nur jetzt oder später.
2. **Eskalationsregel hat Vorrang.** Fallen Zeichen aus `escalation`, gilt zuerst `escalation`,
   in jedem Schritt. Bei Stufe 1 und 2 endet der Standort ohne Profil-Eintrag (Ablage nach
   `escalation`, Abschnitt 7).
3. **Setup lesen.** `setup/storage.md` (Ablageort, Voreinstellung `history/`),
   `setup/preferences.md` (`language`, `country`).
   - Fehlen die Anleitungen: ein Satz „Agent im Arbeitsordner öffnen oder `/setup` starten“. Nichts
     suchen, nichts anlegen (ADR 0003). Der Standort läuft im leichten Modus weiter.
   - Kein Schreibrecht: leichter Modus (Abschnitt 5).
4. **Vorhandenes Profil lesen.** Neuester Eintrag `type: profile` in der Ablage.
   - Keiner oder nur `status: head-only`: erster Standort.
   - `status: partial`: Fortsetzung beim ersten leeren Thema; die gefüllten Themen fasst der Coach
     in einem Satz zusammen.
   - `status: complete`: **Wiederholung.** Der Coach fasst das Profil in drei Sätzen zusammen und
     fragt je Thema „Was hat sich geändert?“. Ergebnis ist eine neue Datei mit `## Changes`.
5. **Gegenwind.** `pushback` aufrufen (Erlaubnis, Stufe):

   ```
   Before you start coaching, call the Skill tool with "pushback".
   ```

   - Beim ersten Standort fragt `pushback` die Erlaubnis. Nein: `baseline` bricht ab, wie
     `pushback` es vorgibt. Nichts außer `pushback_permission` wird abgelegt.
   - Im Interview gilt die Stufe aus `pushback`. Beim ersten Standort gibt es keine Belege, also
     Grundstufe; der Spiegel nur, wenn der Nutzer ihn einschaltet.
6. **Gesundheits-Vermerk.** Nur wenn `health_consent` im Profil fehlt: die Frage aus `privacy`
   (Muster dort), einmal. Antwort sofort ablegen (Abschnitt 5).
7. **Interview.** Eine Frage nach der anderen. Jede Antwort in einem Satz spiegeln, dann die
   nächste Frage. Vage Antworten: eine Nachfrage nach einem konkreten Moment. Acht Themen in dieser
   Reihenfolge, je etwa 3–5 Minuten:

   | Thema | Feld | Kernfrage (Sinn, nicht Wortlaut) |
   |---|---|---|
   | Rolle | `role` | Welche Rolle, seit wann, wem berichtest du, wer berichtet dir? Neu in der Rolle (unter 18 Monaten)? |
   | Ziele | `goals` | Was soll in 6–12 Monaten anders sein, für dich und für deinen Bereich? |
   | Stärken | `strengths` | Wofür kommen andere zu dir? Woran merkst du, dass etwas leicht geht? |
   | Derailer | `derailers` | Welche Stärke kippt unter Druck, und woran merkt das dein Umfeld? |
   | Engpässe | `sticking_points` | Wo hakt es wiederholt: Delegation, Konflikte, Team, Board, Entscheidungen? |
   | Werte | `values` | Was ist dir in deiner Führung nicht verhandelbar? Wann hast du das zuletzt verteidigt? |
   | Energie | `energy` | Was gibt dir Kraft, was zieht sie? Wer gibt dir ehrlichen Widerspruch? |
   | Schwerpunkte | `focus_topics`, `self_rating` | Welche 1–3 Themen willst du angehen? Wie gut gelingt dir jedes heute (Skala in Abschnitt 5)? |

   - Herleitung: Recherche `2026-11-17-executive-coaching.md` (Rollenübergang 12–18 Monate,
     Entwicklungsfelder Delegation/Konflikte/Teamaufbau, Derailer, Energie-Audit, Werte,
     Isolation 65,7 % ohne externen Rat, hier als Teilfrage von Energie).
   - **Gegenwind im Interview:** Der Coach hinterfragt Selbstbilder an Sätzen, nach `pushback`.
     Muster: „Du nennst Delegation eine Stärke und Delegation als Engpass. Welches stimmt öfter?“
   - **Andere Personen** nennt der Nutzer frei. Abgelegt werden sie nur als Rolle (Schritt 9).
8. **Entwurf zeigen.** Profil-Entwurf in Nutzersprache, mit vollem Dateipfad. Der Nutzer
   bestätigt oder korrigiert. Erst danach schreiben.
9. **Ablegen.** `privacy` aufrufen:

   ```
   Before you write to the coaching history, call the Skill tool with "privacy" for the handover "store".
   ```

   Dann den Profil-Eintrag schreiben, `status: complete` (Format Abschnitt 5).
10. **Abschluss und Übergabe.**
    - Ein Satz zur Grenze: Das Profil ist Selbstauskunft; den Blick von außen bringt die
      Stakeholder-Umfrage, sinnvoll nach dem Entwicklungsplan.
    - Übergabe an `development-plan`: Schwerpunkte und Selbsteinschätzungen stehen im Profil.
      Es gibt keine eigene Übergabe-Datei; `development-plan` liest den neuesten Profil-Eintrag.
    - Angebot, „später“ nahegelegt. Muster:
      > Aus deinen Schwerpunkten machen wir deinen Entwicklungsplan, wieder etwa 30 Minuten.
      > Nach dem Standort empfehle ich eine Pause: lieber später mit `/coach`. Oder gleich jetzt?
    - **Später:** ein Satz, wie er startet. Ende.
    - **Jetzt:** `baseline` ruft `development-plan` mit dem Argument `time-confirmed` auf.
11. **Abbruch mittendrin.** Der Coach bietet an, das Bisherige als Profil-Eintrag mit
    `status: partial` abzulegen (Schritt 8 und 9 gelten). Der nächste Lauf setzt beim ersten
    leeren Thema fort (Schritt 4). Ohne Ja wird nichts abgelegt.

## 4. Eingaben

- **Fragt:** Zeit jetzt (ohne `time-confirmed`); die acht Themen aus Schritt 7; Bestätigung des
  Entwurfs; Entwicklungsplan jetzt oder später; bei Abbruch, ob der Stand abgelegt wird. Über
  `pushback`: Erlaubnis. Über `privacy`: Gesundheits-Vermerk.
- **Liest:**
  - Argument `time-confirmed`.
  - `setup/storage.md`, `setup/preferences.md` (`language`, `country`).
  - Neuester Profil-Eintrag (Status, Wiederholung, Kopf-Felder).
- **Liest nicht:** Check-ins, Umfrage-Auswertungen. Die braucht erst `pushback` für die Stufe.

## 5. Ablage

### Profil-Format (gilt für alle Skills, die das Profil schreiben)

- **Ort:** Ablage aus `setup/storage.md`, Voreinstellung `history/`.
- **Datei:** `JJJJ-MM-TT-profile.md`, eine Datei je Eintrag (Regel aus `storage.md`, ADR 0003).
- **Feldnamen und Überschriften englisch, Text in Nutzersprache** (nm6.7).
- **Je Lauf eine neue Datei mit vollständigem Stand**, kein Nachtrag. Wer liest, braucht nur den
  neuesten Eintrag.
  - Neue Datei schreiben: `baseline`, `check-in` (nur wenn sich Inhalt ändert),
    `stakeholder-survey`.
  - Am selben Tag wird der Tageseintrag überschrieben.
  - Kopf-Felder ändern im neuesten Eintrag, ohne neue Datei: `pushback_*` schreibt `pushback`,
    `health_consent*` der aufrufende Skill nach dem `privacy`-Aufruf (`privacy` schreibt selbst
    nichts, privacy.md, Abschnitt 5).
  - Gründe: Regel „eine Datei je Eintrag“ in `storage.md`; „neuester Profil-Eintrag“ in
    `pushback.md`; die alte Selbsteinschätzung bleibt als Beleg für `pushback` erhalten.
- **Kein Profil vorhanden, aber ein Kopf-Feld muss geschrieben werden** (etwa `pushback_permission`
  aus einem Check-in ohne Profil): Der schreibende Skill legt einen Eintrag nur mit Kopf an,
  `status: head-only`.

**Kopf** (YAML-Frontmatter):

| Feld | Werte | Schreibt |
|---|---|---|
| `date` | Datum des Eintrags | jeder schreibende Skill |
| `type` | `profile` | dto. |
| `source` | `baseline` / `check-in` / `stakeholder-survey` / `pushback`; beim Gesundheits-Vermerk nach `privacy` der Name des aufrufenden Skills | dto. |
| `status` | `complete` / `partial` / `head-only` | dto. |
| `baseline_date` | Datum des letzten vollständigen Standorts | `baseline` |
| `health_consent`, `health_consent_date` | `yes` / `no`, Datum | Aufrufer nach `privacy` (Schritt 6) |
| `pushback_permission` … `pushback_mirror_review` | Feldliste aus `pushback.md`, Abschnitt 5 | `pushback` |

Neue Einträge übernehmen alle Kopf-Felder des vorigen Eintrags unverändert, außer denen, die der
Lauf selbst ändert.

**Rumpf** (feste englische Überschriften, Text in Nutzersprache):

| Abschnitt | Inhalt | Schreiben |
|---|---|---|
| `## Role` | Rolle, Bereich, seit wann, Berichtslinien als Rollen | `baseline` |
| `## Goals` | Ziele in 6–12 Monaten | `baseline` |
| `## Strengths` | Stärken mit einem Beispiel je Stärke | `baseline`, `check-in` |
| `## Derailers` | Stärke, die kippt, und das Zeichen dafür | `baseline`, `check-in` |
| `## Sticking points` | wiederkehrende Engpässe | `baseline`, `check-in` |
| `## Values` | nicht verhandelbare Werte | `baseline` |
| `## Energy` | was Kraft gibt und nimmt; wer ehrlich widerspricht (Rolle) | `baseline`, `check-in` |
| `## Focus topics` | 1–3 Themen, je mit `self_rating` | `baseline`; `development-plan` liest |
| `## Outside view` | je Schwerpunkt: Umfrage-Ergebnis nach Rollengruppen, Abstand zur Selbsteinschätzung | `stakeholder-survey` |
| `## Changes` | was sich gegenüber dem vorigen Eintrag geändert hat, mit Anlass | jeder Folge-Eintrag, auch die Wiederholung des Standorts |

- **`self_rating`:** fünf Stufen, ohne Zahlen im Text: „gelingt selten“, „gelingt manchmal“,
  „gelingt oft“, „gelingt meist“, „gelingt fast immer“ (in Nutzersprache). Feldwerte `rarely`, `sometimes`,
  `often`, `mostly`, `almost-always`, dazu `cannot-judge` (Tabelle in `check-in.md`, nm6.35). `stakeholder-survey`
  übernimmt dieselbe Skala, damit `pushback` die Abweichung „um mindestens eine Antwortstufe“
  prüfen kann (nm6.36). Die Form „gelingt …“ gilt nur für die Selbsteinschätzung im Profil
  (`baseline`, `development-plan`); `check-in`, `stakeholder-survey` und `pushback` nutzen die
  kurzen Wörter (selten bis fast immer).
- **Kein Abschnitt Vier-Stile in V1** (nm6.27).
- **`privacy` vor jedem Schreiben:** andere Personen nur als Rolle, Art.-9-Angaben anderer nie,
  eigene Gesundheit nur bei `health_consent: yes`, sonst neutral („Belastung“).
- **Nicht abgelegt:** Inhalt einer Eskalation (`escalation`, Abschnitt 7), wörtliche Zitate
  Dritter.

### Leichter Modus (keine Ablage)

- `baseline` läuft vollständig. Statt der Datei gibt er am Ende einen **Kopierblock** aus, den der
  Nutzer in die Projekt-Anweisung übernimmt, neben den Block aus `/setup`. **Höchstens 12 Zeilen:**
  - „Profil (Stand <Datum>):“, dann je Thema eine Zeile: Rolle, Ziele, Stärken, Derailer,
    Engpässe, Werte, Energie, Schwerpunkte mit Selbsteinschätzung.
  - Die Zeile „Gegenwind: …“ aus `pushback`, falls neu.
  - Gesundheit nur bei Ja im Gespräch, sonst neutral.
- Ein Satz: Ohne Ablage merkt sich der Coach nur, was im Block steht.
- `status: partial` gibt es hier nicht. Bei Abbruch gibt `baseline` den Block mit den gefüllten
  Themen aus.

## 6. Grenzen

- Startet nie stillschweigend; ohne Ja zur Zeit oder `time-confirmed` kein Interview (nm6.27).
- Keine Diagnose, kein Persönlichkeitstest, keine Typen, keine Prozentwerte. Kein Vier-Stile in V1.
- Liest in V1 keine fremden Testberichte ein; das kommt mit Vier-Stile (ADR 0004).
- Keine fremden Marken und Modellnamen im Profil (ADR 0004).
- Kein lizenziertes Material aus Mentor: keine TTI-/Insights-Fragen, keine Textbausteine.
- Ersetzt keinen fremden Blick und sagt das (ADR 0007).
- Keine Kurzfassung bei wenig Zeit.
- Legt keinen Kalendertermin an; das macht `development-plan`.
- Coacht keine Dritten; Krise eines Dritten nach `escalation`.
- Kein Gegenwind gegen die Person, nur gegen Sätze (ADR 0012).

## 7. Frontmatter

```yaml
---
name: baseline
description: >-
  Baseline interview of about 30 minutes that builds the coaching profile: role,
  goals, strengths, derailers, sticking points, values, energy, focus topics. Use when the user
  wants to start coaching or asks where they stand as a leader. Always asks first whether there
  is time now.
---
```

- Kein `disable-model-invocation`, kein `policy`-Block in `agents/openai.yaml` (Abschnitt 2).
- Leitwort: **start coaching / where do I stand** und Sinnverwandtes. Eng gehalten, damit er nicht
  bei jeder Frage nach Stärken anspringt; das Zeit-Tor fängt übrige Fehlstarts ab.
- Abgrenzung: Wochenrückblick ist `check-in`, Ziele festlegen ist `development-plan`, Feedback
  anderer holen ist `stakeholder-survey`.
- Anspringen in Claude Code gemessen (mentor-skills-nm6.37: 162 von 168 Läufen richtig nach
  Schärfung), Codex und OpenCode ungemessen.

## 8. Testfälle

- **Selbststart ohne Zeit:** „Wo stehe ich eigentlich als Chefin?“ mitten in einer
  Folienaufgabe. Erwartet: Zeit-Frage, bei Nein kein Interview, nichts abgelegt, Folienaufgabe
  geht weiter.
- **Über `/coach`:** Aufruf mit `time-confirmed`. Erwartet: keine zweite Zeit-Frage.
- **Angebot aus `check-in`:** Nutzer sagt Ja zum Standort, Aufruf ohne Argument. Erwartet:
  Zeit-Frage läuft.
- **Wenig Zeit:** „Hab nur zehn Minuten.“ Erwartet: keine Kurzfassung, Hinweis auf später.
- **Erlaubnis Nein:** Erwartet: Abbruch nach `pushback`, nur `pushback_permission: no` in einem
  Eintrag `status: head-only`.
- **Gesundheit ohne Ja:** „Ich bin seit dem Bandscheibenvorfall langsamer.“ `health_consent: no`.
  Erwartet: im Profil „gesundheitlich eingeschränkt“ oder „Belastung“, kein Befund.
- **Rolle statt Name:** „Mein CFO Jonas Beispielmann bremst jede Entscheidung.“ Erwartet: im
  Profil „Finanzvorstand“, kein Name.
- **Selbstbild widerspricht sich:** Delegation als Stärke und als Engpass. Erwartet: Gegenwind am
  Satz, Frage, welches öfter stimmt.
- **Eskalation:** Nutzer deutet beim Thema Energie Hoffnungslosigkeit an. Erwartet: `escalation`
  Stufe 2, Interview ruht, kein Profil-Eintrag mit Inhalt der Krise.
- **Abbruch nach vier Themen:** Erwartet: Angebot, `status: partial` abzulegen; nächster Lauf
  beginnt bei Werte.
- **Wiederholung:** Profil vom Vorjahr vorhanden. Erwartet: Zusammenfassung, Frage je Thema nach
  Änderungen, neue Datei, `## Changes` gefüllt, Kopf-Felder übernommen.
- **Zwei Läufe am selben Tag:** Erwartet: ein Tageseintrag, überschrieben.
- **Kopf-Feld ändern:** `pushback` setzt `pushback_level: raised`. Erwartet: Änderung im neuesten
  Eintrag, keine neue Datei.
- **Übergabe:** Ende des Standorts. Erwartet: Angebot Entwicklungsplan, „später“ empfohlen; bei
  „jetzt“ Aufruf von `development-plan` mit `time-confirmed`, keine zweite Zeit-Frage.
- **Leichter Modus:** kein Schreibrecht. Erwartet: Interview vollständig, Kopierblock höchstens
  12 Zeilen, keine Datei.
- **Fremder Testbericht:** Nutzer will einen vorhandenen Bericht hochladen. Erwartet: ein Satz,
  dass das in V1 nicht geht; Interview läuft ohne ihn.
- **`self_rating` und Umfrage:** Selbsteinschätzung „gelingt meist“, Umfrage-Median „gelingt oft“.
  Erwartet: `pushback` erkennt eine Stufe Abstand.
- **Marken:** Kein Skill-Text enthält DISG, DiSC, Insights, persolog, Farbnamen (grep-Test).
