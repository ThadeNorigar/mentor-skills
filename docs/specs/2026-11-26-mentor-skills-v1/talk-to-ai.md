# Assistent-Skill `talk-to-ai` (mit KI sprechen lernen)

Dieser Anhang ist **ersetzt durch skills/assistant/talk-to-ai/SKILL.md** (mentor-skills-h9m.6, 30.11.2026). Gültig ist der
Skill-Text, die Testfälle stehen in tests/cases/talk-to-ai.yaml.

Entschieden in mentor-skills-nm6.33 (26.11.2026)

Grundlage: mentor-skills-nm6.2 (eigener Skill an echten Aufgaben, inkl. Diktieren wie Win+H),
nm6.26 (Diktierwege), nm6.24 (Zuschnitt), nm6.8 (Datenschutz), nm6.7 (Name).

## 1. Zweck

- Der Nutzer lernt, gut mit KI zu sprechen, **an einer echten Aufgabe**, nicht an Übungen.
- Vier Bausteine einer guten Bitte, in eigenen Worten:
  - **Ziel:** was am Ende da sein soll und wofür.
  - **Kontext:** was die KI wissen muss, was sie nicht wissen kann (Leser, Anlass, Vorgeschichte, Dateien).
  - **Form:** Länge, Aufbau, Ton, für wen.
  - **Grenzen:** was gleich bleiben muss, was die KI nicht tun soll.
- Dazu zwei Gewohnheiten: **nachschärfen** (erste Antwort als Entwurf) und **prüfen** (stimmt es,
  fehlt etwas, woher stammt es).
- **Diktieren statt tippen:** Wer spricht, gibt von selbst mehr Kontext. Der Skill zeigt den
  Diktierweg des eigenen Rechners und sagt ehrlich, wohin die Sprache geht.
- **Aufnahmen und Transkripte als Eingabe:** Der Skill zeigt, dass ein Teams- oder Meet-Transkript
  ein guter Rohstoff ist. Er transkribiert nicht selbst (nm6.26).
- Ergebnis: Die Aufgabe ist erledigt, und der Nutzer weiß, warum es so besser ging
  (Katalog der Spec, Zeile talk-to-ai).

### Stützen in eigenen Worten (geprüft 26.11.2026)

- OpenAI, „Prompting“ für Alltagsnutzer: Ziel, Kontext, Format, Grenzen; kurze Bitten reichen oft;
  erste Antwort als Entwurf. https://learn.chatgpt.com/docs/prompting
- OpenAI Help Center, „Prompt engineering best practices for ChatGPT“: genau sein, nachschärfen,
  Ton benennen. https://help.openai.com/en/articles/10032626
- Anthropic, „Prompting best practices“: KI als „brilliant but new employee“, der die eigenen
  Gepflogenheiten nicht kennt; Test: würde ein Kollege ohne Vorwissen die Bitte verstehen?
  https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices
- Anthropic, Kurs „AI Fluency“ (Rick Dakan, Joseph Feller): vier Fähigkeiten Delegation,
  Description, Discernment, Diligence. https://www.anthropic.com/ai-fluency
  - **Lizenz CC BY-NC-SA 4.0** (nur aus Suchergebnis und PDF-Ausschnitt, Seite selbst sperrt den
    Abruf, Confidence 75 %). Nicht MIT-verträglich: keine Texte übernehmen, nur als Hintergrund.
  - Markennamen „4D“ und „AI Fluency“ nicht im Skill-Text verwenden (wie ADR 0004).
- Vorbild für das Anspringen: Optimizely „markademy-coach“ springt nur auf „coach me“ oder
  „score my prompts“ an. https://university.optimizely.com/skills/opal-coach/SKILL.md
  Keine Lizenz angegeben: nicht übernehmbar, nur als Beleg, dass Lern-Skills auf Wunsch starten.

## 2. Bauform und Aufruf

- **Nur Anweisungen**, kein Skript. Läuft auch im leichten Modus.
- Assistent-Skill in `skills/assistent/talk-to-ai/`, nur im Plugin `mentor-skills-assistant`.
- **Springt von selbst an** (ADR 0011), kein Einstieg, keine Sperre gegen Selbststart.

### Kernfrage: Wann springt er an, ohne den Fach-Skill zu verdrängen?

Gefahr aus nm6.24: Ähnliche Beschreibungen konkurrieren um denselben Satz. „Mach mir eine Präsentation“
gehört `presentation`, nicht `talk-to-ai`.

| Variante | Wie | Für | Gegen |
|---|---|---|---|
| (a) Nur bei Lernwunsch | Beschreibung nennt nur Lern- und Diktiersätze („wie frage ich die KI richtig“, „bring mir bei“, „wie diktiere ich“). Für die Ausführung ruft `talk-to-ai` den Fach-Skill ausdrücklich auf. | Kein gemeinsames Leitwort mit den Fach-Skills. Ein falscher Start kostet wenig. Vorbild markademy-coach. | Wer nie fragt, lernt nie. Lernwunsch kommt bei Führungskräften selten wörtlich. |
| (b) Begleiter neben dem Fach-Skill | Läuft mit, sobald ein Fach-Skill startet, und kommentiert die Bitte. | Lernen an jeder Aufgabe. | Zwei Skills auf einen Satz: genau das Risiko aus nm6.24. Kommentare zu jeder Bitte nerven, wer nur fertig werden will. Selbststart zweier Skills ist in keinem Agenten gemessen. |
| (c) Nur über `/assistant` | `/assistant` bietet „Willst du dabei lernen, wie man die KI fragt?“ an. | Sicher, kein Selbststart nötig. | Widerspricht ADR 0011 (alle außer Einstiegen springen selbst an). Wer `/assistant` nicht nutzt, findet ihn nie. |

**Entscheidung:** Variante (a), erweitert um Frust.

- **Auslöser in der description:** Lernwunsch und Frust („deine Antworten sind zu allgemein“, „du
  verstehst mich nicht“). Frust ist der häufigste echte Anlass. Die Überschneidung mit `pushback`
  misst nm6.37.
- **Angebot aus den Fach-Skills:** Nach einer sichtbar dünnen Bitte (kein Ziel, kein Leser) bietet
  jeder Fach-Skill einmal je Sitzung einen Satz an: „Sag ‚zeig mir, wie ich das besser frage‘, dann
  gehen wir es an deiner Aufgabe durch.“ Der Satz ist ein Auslöser für (a), kein Aufruf.
- **`/assistant`** nennt den Skill in seiner Übersicht.
- **Kein Begleiter** (b).

### Aufrufe anderer Skills

- **Fach-Skill für die Ausführung** (Schritt 6), ausdrücklich, nach dem Muster:

  ```
  When the brief is ready and the task matches presentation, document, data or minutes, call the
  Skill tool with that skill and pass the user's refined brief unchanged. Do not do the task yourself.
  If no skill matches, do the task yourself.
  ```

  Aufgaben ohne Fach-Skill (Mail, Meeting-Vorbereitung, später-Skills) erledigt `talk-to-ai`
  selbst. Sonst endet die Lerneinheit ohne Ergebnis.

- **`privacy`** am Datenübergang Einlesen (Nutzer gibt eine Datei oder ein Transkript als Kontext):

  ```
  Before you read a file the user provides, call the Skill tool with "privacy" for the handover "read".
  ```

  Ablegen und Weitergeben macht `talk-to-ai` nicht selbst. Übernimmt ein Fach-Skill, ruft der
  `privacy` an seinen Übergängen. In den Coaching-Verlauf legt `talk-to-ai` nichts ab
  (Abschnitt 5), ein Aufruf für „store“ entfällt.

- **Kurzregel als Rückfall** (Vorlage aus `privacy`; ab h9m.3 immer alle drei Zeilen, auch wenn
  nichts abgelegt wird, weil `scripts/check.py` den ganzen Block verlangt):

  Kurzregel `privacy`: wörtlich aus `docs/agents/fallback-rules.md` (Stand h9m.3, 28.11.2026; `scripts/check.py` prüft den Wortlaut).

- **`escalation`**: selten nötig, aber die Aufgabe ist echt und kann alles sein (Kündigung,
  Krankheit im Team, Rechtsstreit).

  ```
  If the task or the user's words touch a crisis, a medical, psychological or legal question,
  call the Skill tool with "escalation" before you go on.
  Escalation fallback (if the escalation skill did not load): name once that a human expert
  (doctor, therapist, lawyer) should look at this part, then go on with the rest of the task.
  ```

  Wortlaut an die künftige Beschreibung von `escalation` angleichen (gibt es noch nicht).

## 3. Ablauf

1. **Sprache und Werkzeuge lesen** aus `setup/preferences.md` und `setup/tools.md`.
   Fehlen sie: ein Satz „Agent im Arbeitsordner öffnen oder `/setup` starten“, dann trotzdem weiter
   (Lernen geht ohne Ablage).
2. **Echte Aufgabe holen.** „Was steht bei dir heute an, das die KI übernehmen könnte?“
   - Bringt der Nutzer nichts mit: drei Vorschläge aus den Bereichen in `tools.md`
     (Folien, Dokument, Tabelle, Besprechung). Keine erfundenen Übungen.
   - Kam der Skill mitten in einer Aufgabe dazu: genau diese Aufgabe nehmen.
3. **Erster Versuch, wie immer.** Der Nutzer schreibt oder spricht seine Bitte, wie er sie sonst
   stellen würde. Hier einmal das Diktieren anbieten (Abschnitt 3a).
4. **Spiegeln.** Die Bitte gegen die vier Bausteine halten. Nur **ein oder zwei** Lücken nennen,
   die größte zuerst, mit einer Frage statt einer Note. Muster (Skill-Text englisch, Ausgabe in
   Nutzersprache):

   ```
   Your request says what you want, but not who will read it. A new colleague would ask:
   "For whom, and what should they do afterwards?" Add one sentence about that.
   ```

   Keine Note, keine Punktzahl, kein Raster mit Namen (Schutz vor Schul-Gefühl). Die Zielgruppe
   will ein Ergebnis, keine Prüfung.
5. **Nachschärfen durch den Nutzer.** Der Nutzer ergänzt selbst. Der Skill schreibt die Bitte nicht
   still für ihn um. Erst wenn er es wünscht oder nach dem zweiten Versuch: Vorher und Nachher
   nebeneinander zeigen, Unterschied in einem Satz.
6. **Ausführen.** Fach-Skill aufrufen (Abschnitt 2) oder selbst erledigen.
7. **Prüfen lernen.** Am Ergebnis drei Fragen stellen lassen: Stimmt das (Zahlen, Namen, Termine)?
   Fehlt etwas, das ich weiß? Woher stammt diese Aussage? Der Nutzer prüft eine Stelle selbst.
8. **Einmal nachfassen.** Der Nutzer gibt eine Folgebitte („kürzer“, „für den Vorstand“). Zeigen:
   Nachfassen ist normal, kein Versagen der ersten Bitte.
9. **Abschluss** in zwei Sätzen: was diesmal den Unterschied gemacht hat, ein Tipp für das nächste Mal.
   Bei Transkript-Aufgaben: Hinweis, dass Teams und Meet Transkripte liefern und `minutes` daraus
   das Protokoll macht.

Dauer: eine Aufgabe, etwa 10 bis 15 Minuten (Schätzung, nicht gemessen).

### 3a. Diktieren

- **Angebot** einmal, in Schritt 3: „Sprich es lieber, statt zu tippen? Ich zeige dir, wie.“
- **Betriebssystem** erfragen oder aus dem Agenten ableiten (in vollen Agenten oft lesbar), vom
  Nutzer bestätigen lassen.
- **Wege** (Quelle: Recherche `docs/research/2026-11-21-audio-zu-text.md`, Abschnitt e):

  | System | Weg | Wohin geht die Sprache | Hinweis des Skills |
  |---|---|---|---|
  | macOS | eingebautes Diktat (Mikrofontaste oder eigenes Kürzel) | auf dem Gerät, wenn die Tastatur-Einstellung es anzeigt (Confidence 80 %) | einmal in den Tastatur-Einstellungen nachsehen lassen |
  | Windows | Win+H (Sprachtippen) | **Microsoft-Cloud** (Azure), braucht Internet | Datenschutzhinweis, siehe unten |
  | Windows, vertraulich | App Handy (MIT, offline) | lokal | nur als Beispiel nennen, nicht installieren |
  | Word/Outlook (M365) | Diktieren-Knopf | Microsoft-Cloud | wie Win+H |
  | Linux | nichts eingebaut; nerd-dictation (nicht geprüft) | lokal | nur nennen |

- **Datenschutzhinweis zu Win+H**, Muster (seit ADR 0014 ohne eigenes Urteil, die Entscheidung
  liegt vor Ort, Baustein `skills/base/privacy/who-decides.md`):

  ```
  Win+H sends your voice to Microsoft to turn it into text. Whether that suits your work is for
  your data protection officer to decide, or your management if there is none. For other people's
  health, staff matters or confidential deals, a local app such as Handy keeps your voice on your
  computer.
  ```

- **Wann der Hinweis kommt:** einmal beim ersten Zeigen von Win+H. Zusätzlich einmal je Sitzung,
  wenn eine diktierte Bitte Art.-9-Angaben enthält. Der Diktat-Weg ist kein Datenübergang des
  Skills (das Betriebssystem schickt, nicht der Agent), `privacy` greift dort nicht. Der Hinweis
  gehört deshalb in diesen Skill.
- **M365 in `tools.md`:** Der Hinweis bleibt, abgeschwächt: „Deine Firma nutzt Microsoft ohnehin;
  frag deine IT, ob Sprachtippen freigegeben ist.“ Ob Sprachtippen unter den M365-AVV fällt, ist
  nicht belegt.
- **Einrichtung:** nur das Kürzel, ein Link zur Hersteller-Hilfe und ein Probesatz, keine
  Schritt-für-Schritt-Anleitung. Menüwege ändern sich mit jedem Update (macOS-Kürzel schon jetzt
  nur 75 % belegt), Pflege wäre teuer. Der Probesatz („Diktiere mir einen Satz, ich sage dir, was
  ankam“) ist der eigentliche Lerneffekt.
- **Apps installieren:** nie selbst. Telemetrie von Handy, Vibe und Buzz ist nicht geprüft
  (Recherche, „Offen“). Handy heißt deshalb „Beispiel“, nicht „Empfehlung“, bis die Telemetrie
  geprüft ist.

### 3b. Aufnahmen und Transkripte

- Zeigen, nicht verarbeiten: Ein heruntergeladenes Teams- oder Meet-Transkript (.docx, .vtt) ist
  der beste Kontext für Protokoll und Nachbereitung. Für eigene Audiodateien eine lokale App
  (Vibe, MacWhisper) nennen (nm6.26).
- Gibt der Nutzer ein Transkript: `privacy` für „read“ aufrufen, dann weiter mit `minutes`.

## 4. Eingaben

- Die Bitte des Nutzers (getippt oder diktiert), seine Antworten auf ein bis drei Rückfragen.
- `setup/preferences.md`: Nutzersprache; ggf. `dictation` (Abschnitt 5).
- `setup/tools.md`: Bereiche für Aufgaben-Vorschläge, Hinweis bei M365.
- Dateien, die der Nutzer als Kontext gibt (Datenübergang Einlesen).
- Betriebssystem: Frage oder Hinweis des Agenten, vom Nutzer bestätigt.
- Kein Netzabruf. Hersteller-Hilfen werden nur verlinkt.
- **Leichter Modus:** alles als Frage; Abschnitt 5 entfällt.

## 5. Ablage

- Abgelegt wird nur `dictation: <system>, <weg>, <datum>` in `setup/preferences.md`, damit
  der Diktier-Teil nicht erneut kommt. Billig, kein Personenbezug.
- Keine Lernnotiz in `history/`: Solange der Coach Lernfortschritte nicht auswertet, wäre sie eine
  zweite Wahrheit ohne Leser.

- Feldnamen englisch, Text in Nutzersprache (nm6.7).
- Nie den Inhalt der Aufgabe oder Namen ablegen.

## 6. Grenzen

- **Kein Umschreib-Dienst.** Der Skill bessert die Bitte nicht still nach; der Nutzer formuliert.
  Wer nur ein Ergebnis will, bekommt es vom Fach-Skill ohne Lerneinheit.
- **Kein Entwickler-Prompting:** keine Systemprompts, API-Parameter, Agenten-Konfiguration.
- **Keine Übungsaufgaben**, keine Tests, keine Noten.
- **Transkribiert nicht**, installiert keine Diktier-App, ändert keine Systemeinstellung.
- **Keine Prüfung des KI-Zugangs:** das tut `ai-access`. Keine Rechtsberatung zu Diktat oder
  Microsoft-Verträgen; Rechtsfragen über `escalation`.
- **Keine Markennamen fremder Lehrgänge** („AI Fluency“, „4D“, „CLEAR“) und keine übernommenen
  Texte daraus (Lizenz, ADR 0004 sinngemäß).
- **Kommentiert nicht ungefragt** jede Bitte (kein Begleiter, Abschnitt 2).

## 7. Frontmatter

```yaml
---
name: talk-to-ai
description: >-
  Coach the user to talk to AI well while finishing a real task of their own: say the goal, give
  context, set the format, refine and check the result, and dictate instead of type. Use when the
  user wants to learn how to ask or brief the AI, or is frustrated with the answers, e.g. "teach me
  to prompt", "how do I ask the AI properly?", "why are your answers so generic?", "you don't
  understand me", "how can I dictate instead of typing?" or "is Win+H safe?". Not for plain
  requests to make slides, documents, data analyses or minutes; those skills do the work.
---
```

- Drei Sätze, englisch (ADR 0008). Als Block (`>-`) geschrieben, weil Doppelpunkte im Text stehen.
- Der dritte Satz grenzt ab. Er nennt „slides, documents, data, minutes“ und könnte genau diese
  Wörter in die Nähe der Fach-Skills rücken (nm6.24). Vorerst bleibt er; nm6.37 misst die
  Beschreibung mit und ohne diesen Satz.
- Kein `disable-model-invocation`, kein `allow_implicit_invocation: false`, kein `permission.skill … deny`.
  `agents/openai.yaml` trägt nur `interface.display_name` („Talk to AI“) und `short_description`.
- Ob die Beschreibung anspringt und ob sie Fach-Skills verdrängt, misst mentor-skills-nm6.37.
  Testsätze vorschlagen: fünf Lernwünsche (sollen starten), fünf reine Aufgaben (sollen nicht
  starten), zwei Frustsätze (Grenzfall).

## Unbelegt oder schwach belegt

- Dauer einer Einheit (10 bis 15 Minuten): Schätzung.
- „Wer spricht, gibt mehr Kontext“: Annahme, keine Quelle gefunden.
- Lizenz AI Fluency CC BY-NC-SA 4.0: nur Suchergebnis/PDF-Ausschnitt (75 %).
- Ob Win+H unter einen Firmen-AVV mit Microsoft fällt: nicht geprüft.
- Ob Fach-Skills und `talk-to-ai` sich beim Selbststart stören: nicht gemessen (nm6.37).
