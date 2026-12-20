# Recherche: Zuschnitt der Skills bei Selbststart, klein oder groß?

Stand 21.11.2026, Ticket mentor-skills-nm6.24. Webquellen von Hilfsagenten gelesen, Zitate
wörtlich aus deren Bericht. Matts Repo lokal ausgewertet
(`~/.claude/plugins/cache/claude-plugins-official/mattpocock-skills/1.3.1/`). Eigener Test in
Claude Code 2.1.319, Modell `claude-opus-5-5`.

## Ergebnis vorab

- **Klein schneiden: ein selbststartender Skill je Aufgabe**, mit klar getrennten Beschreibungen.
  Zusammenlegen nur, wo zwei Aufgaben dasselbe Leitwort teilen und sich sonst die Auslösung
  wegnehmen (Daten und Dashboard). Confidence 75 %.
- Die Zahl der Skills ist bei diesem Umfang (unter 15 selbststartende) kein Problem. Das Risiko
  sind **ähnliche Beschreibungen**, nicht die Menge. Confidence 80 %.
- Was immer gelten muss (Eskalationsregel, Datenschutz-Prüfung, Gegenwind), darf **nicht am
  Selbststart hängen**. Es gehört in den Text jedes betroffenen Skills oder wird von ihm
  ausdrücklich aufgerufen. Confidence 85 %.
- **Belastbare Messungen der Trefferquote gibt es kaum.** Anthropic, OpenAI und OpenCode
  veröffentlichen keine. Es gibt einen Herstellerbericht (Vercel) und Forschungspapiere mit
  anderen Modellen und viel größeren Skill-Sammlungen.

## Was die Quellen sagen

### Anthropic

| Aussage | Quelle |
|---|---|
| „start with narrow, workflow-specific Skills rather than broad, multipurpose ones.“ | [Enterprise-Doku](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/enterprise) |
| „Merge narrow Skills into a broader one only when the consolidated Skill's evaluations confirm equivalent performance“ | ebd. |
| Häufiger Fehler: „New Skill's description is too broad, stealing triggers from existing Skills“ | ebd. |
| „limit the number of Skills loaded simultaneously to maintain reliable recall accuracy“, Schwelle selbst messen, keine Zahl genannt | ebd. |
| Test je Skill: „3–5 representative queries“, auch Fälle, in denen er nicht anspringen soll | ebd. |
| `description` höchstens 1.024 Zeichen, `name` 64; Metadaten etwa 100 Tokens je Skill, Rumpf unter 5.000 Tokens | [Überblick](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview) |
| „The `description` is what Claude matches your request against“ | ebd. |
| Dritte Person, „what the Skill does and when to use it“, Rumpf unter 500 Zeilen | [Best Practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices) |
| „For Skills with multiple domains, organize content by domain“ (Unterdateien je Fachgebiet) | ebd. |
| Claude Code kürzt `description` plus `when_to_use` auf 1.536 Zeichen; die Skill-Liste hat ein Budget von 1 % des Kontextfensters; bei zu vielen Skills fallen Beschreibungen weg, „starting with the skills you invoke least“ | [Claude-Code-Doku](https://code.claude.com/docs/en/skills) |
| Getrennte Dateien **innerhalb** eines Skills für Inhalte, die sich ausschließen; keine Aussage zu Skill je Aufgabe oder je Bereich | [Engineering-Blog, 16.10.2025](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills) |
| Claude neigt dazu, Skills zu selten zu ziehen („undertrigger“), Beschreibungen sollen „pushy“ sein; einfache Ein-Schritt-Aufgaben lösen oft nichts aus | [skill-creator](https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/SKILL.md) |
| „As your skill count grows, description precision becomes critical.“ Einzige Zahl: Auslösung bei 5 von 6 öffentlichen Skills verbessert | [Blog, 03.03.2026](https://claude.com/blog/improving-skill-creator-test-measure-and-refine-agent-skills) |
| API: höchstens 20 Skills je Anfrage | [Skills-Guide](https://platform.claude.com/docs/en/build-with-claude/skills-guide) |

Widerspruch in Anthropics eigener Doku: Der Überblick verspricht „many Skills without context
penalty“, die Enterprise-Seite warnt vor sinkender Trefferquote. Die Enterprise-Seite ist für
die Zuschnittfrage die genauere.

### agentskills.io (der Standard)

- „Skills scoped too narrowly force multiple skills to load for a single task … Skills scoped
  too broadly become hard to activate precisely.“ Ein Skill ist „a coherent unit of work that
  composes well with other skills.“ ([Best Practices](https://agentskills.io/skill-creation/best-practices.md))
- Beschreibungen: „Use imperative phrasing“, „Err on the side of being pushy“, kurz genug, dass
  sie den Kontext über viele Skills nicht aufbläht. Testverfahren: etwa 20 Anfragen (8 bis 10
  sollen auslösen, 8 bis 10 nicht), je dreimal. ([Optimizing descriptions](https://agentskills.io/skill-creation/optimizing-descriptions.md))
- Je Skill etwa 50 bis 100 Tokens im Katalog. ([Client-Implementierung](https://agentskills.io/client-implementation/adding-skills-support.md))
- Keine Obergrenze für die Anzahl genannt.

### OpenAI Codex

Quelle: [Build skills](https://learn.chatgpt.com/docs/build-skills) (Weiterleitung von
`developers.openai.com/codex/skills`). Das Abrufwerkzeug fasst zusammen; die Zitate sind
annähernd wörtlich, vor wörtlicher Übernahme gegenlesen.

- „Keep each skill focused on one job.“ „Front-load the key use case and trigger words.“
- Budget der Skill-Liste: standardmäßig 2 % des Kontextfensters, über `skills.max_context_tokens`
  bis 10.000 Tokens. Bei zu vielen Skills kürzt Codex zuerst Beschreibungen und lässt dann
  Skills mit Warnung weg.
- `allow_implicit_invocation` in `agents/openai.yaml`, Standard `true` (passt zu nm6.3).

### OpenCode

Quelle: [Skills-Doku](https://opencode.ai/docs/skills), jetzt als „V2“.

- Die Liste enthält nur ID, Name und Beschreibung; der Rumpf kommt über das `skill`-Werkzeug.
- Keine Längengrenze, keine Aussage zum Zuschnitt.
- Neu in der Doku: `opencode/autoinvoke: false` blendet einen Skill aus der Liste für das Modell
  aus, und ein `permissions`-Eintrag mit Aktion `skill` und `deny`. Den Schlüssel
  `permission.skill`, den nm6.3 in OpenCode 1.19.6 gemessen hat, fand der Hilfsagent in der
  aktuellen Doku nicht. Ob sich die Konfiguration geändert hat, ist ungeprüft (Confidence 50 %);
  das betrifft ADR 0002, nicht den Zuschnitt.

### Matt Pocock (mattpocock/skills 1.3.1)

- Plugin-Manifest: 27 Skills, davon **16 vom Nutzer aufgerufen** und **11 vom Modell gezogen**
  (gezählt über `disable-model-invocation: true` in den `SKILL.md`).
- Seine Modell-Skills sind klein und je eine Disziplin: `tdd`, `diagnosing-bugs`, `code-review`,
  `pr`, `research`, `grilling`. Beschreibungen 29 bis 421 Zeichen.
- Nutzer-Skills sind oft nur Hüllen um Modell-Skills: `grill-me` besteht aus einer Zeile
  „Call the Skill tool with "grilling".“
- Regel zum Aufteilen: „split off a model-invoked skill when you have a distinct leading word
  that should trigger it on its own … or another skill must reach it.“ Jede neue Beschreibung
  kostet dauerhaft Kontext, „so that independent reach has to be worth it.“
  (`skills/productivity/writing-for-agents/SKILL-MECHANICS.md`)
- Beschreibung: „Front-load the leading word“, „One trigger per branch“, Synonyme zu einem
  Zweig zusammenfassen. (`writing-for-agents/SKILL.md`)
- Abhängigkeiten zwischen Skills als ausdrücklicher Werkzeugaufruf („Call the Skill tool with
  …“), das treffe besser als ein `/name` im Fließtext. (`.agents/invocation.md`)
- Ein Router-Skill (`ask-matt`) für den Nutzer, wenn es zu viele Befehle zum Merken werden. Das
  entspricht `/assistent` und `/coach` aus ADR 0011.

## Messungen zur Trefferquote

| Messung | Ergebnis | Einordnung |
|---|---|---|
| [Vercel, Jan. 2026](https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals) | „In 56% of eval cases, the skill was never invoked.“ Bestehensquote: Skill allein 53 %, Skill plus ausdrückliche Anweisung 79 %, Doku-Index in AGENTS.md 100 % | Herstellerbericht, Testzahl und Modell nicht genannt; Wissen, das das Modell nicht vermisst |
| [Li, arXiv 2601.04748](https://arxiv.org/abs/2601.04748) | Auswahl stabil bis zu einer kritischen Größe, dann steiler Abfall; „semantic confusability among similar skills, rather than library size alone, plays a central role“ | Forschung, große Sammlungen |
| [Song und Wei, arXiv 2605.24050](https://arxiv.org/abs/2605.24050) | bis 21 % schlechter von wenigen Skills auf 202; Ursache Fehlwahl ähnlicher Skills, nicht die Kontextlänge | Forschung |
| Weitere Zahlen (SkillBrowser, eine Übersichtsarbeit) | nur aus Suchausschnitten, nicht gelesen | nicht übernommen |

Keiner dieser Werte passt direkt: andere Modelle, viel mehr Skills, Englisch. Für unser
Skillset (unter 15 selbststartende Skills, deutsche Anfragen) gibt es keine veröffentlichte
Messung. Confidence, dass ich eine übersehen habe: 25 %.

## Eigener Test

Wegwerf-Ordner `/tmp/zuschnitt-test`, Claude Code 2.1.319 headless (`claude -p`,
`--setting-sources project`), Modell `claude-opus-5-5`. Neben den Probe-Skills waren die
eingebauten Skills geladen, darunter `slides` und `dataviz` als Konkurrenz.

- **Klein:** fünf Skills (`data-analysis`, `presentation`, `meeting-minutes`, `role-play`,
  `check-in`).
- **Groß:** zwei Skills (`assistant` mit Zweigen Daten, Präsentation, Protokoll; `coach` mit
  Rollenspiel und Check-in). Der Rumpf sollte nur den gewählten Zweig nennen.
- Acht deutsche Anfragen, je dreimal.

| Anfrage | Klein | Groß |
|---|---|---|
| „Werte mir diese Tabelle aus: umsatz.csv“ | 3/3 | 3/3 |
| Folien für den Vorstand | 3/3 | 3/3 |
| Transkript wird Protokoll | 3/3 | 3/3 |
| Schwieriges Gespräch üben | 3/3 | 3/3 |
| Wochenrückblick | 3/3 | 3/3 |
| „Welche Region ist in umsatz.csv am stärksten gewachsen?“ | 3/3 | **0/3** (4. Lauf ebenfalls 0) |
| Uhrzeit Tokio (soll nichts auslösen) | 0/3 | 0/3 |
| Zahlen aus umsatz.csv auf eine Folie | 3/3 `presentation` | 3/3 `assistant/presentation` |

Gesamt: klein 21 von 21, groß 18 von 21. Fehlstarts 0 in beiden. Die Zweigwahl im großen Skill
war in 18 von 18 Fällen richtig.

Lesart: Groß verliert bei der **beiläufigen Frage**, wo der Nutzer keine Aufgabe nennt, sondern
nur eine Frage zu Daten stellt. Die breite Beschreibung trägt den Auslöser „asks a question
about data“ nicht mehr scharf genug, und das Modell antwortet selbst. Das passt zu skill-creator
(„undertrigger“) und Vercel. Der Test ist klein (ein Modell, ein Agent, drei Läufe), er zeigt
eine Richtung, keinen Beweis. Confidence, dass sich die Richtung in Codex und OpenCode
wiederholt: 60 %.

## Empfehlung für mentor-skills

### Zuschnitt

| Skill | Art | Begründung |
|---|---|---|
| `/setup`, `/assistent`, `/coach` | vom Nutzer aufgerufen | Einstiege nach ADR 0011, Router wie `ask-matt` |
| `/vorlagen`, `/skill-katalog` | **in `/setup`** | springen nie von selbst an, eigene Beschreibung kostet nur Kontext |
| `/ki-zugang` | vom Nutzer aufgerufen | einmalige Prüfung nach Einrichtung |
| `/daten` **mit `/dashboard` als Zweig** | selbststartend | gleiches Leitwort (Daten), getrennte Beschreibungen würden sich die Auslösung wegnehmen (Enterprise-Doku: „stealing triggers“); Dashboard ist eine Ausgabeform, die `/daten` erfragt |
| `/praesentation` | selbststartend | eigenes Leitwort (Folien, Vortrag) |
| `/dokument` | selbststartend | eigenes Leitwort (Bericht, Brief, Memo) |
| `/protokoll` | selbststartend | eigenes Leitwort (Transkript, Aufnahme, Meeting) |
| `/ki-sprechen` | selbststartend | eigenes Leitwort; Beschreibung eng halten, sonst greift er bei jeder Frage |
| `/rollenspiel` | selbststartend | eigenes Leitwort (üben, Gespräch) |
| `/check-in` | selbststartend | eigenes Leitwort (Woche, Rückblick) |
| `/experimente` | **Zweig von `/check-in`** | der Check-in setzt ohnehin jede Woche ein Vorhaben, beide Beschreibungen würden sich überschneiden |
| `/stakeholder-umfrage` | selbststartend | eigenes Leitwort (Feedback einholen, Umfrage) |
| `/standort`, `/entwicklungsplan` | vom Nutzer oder über `/coach` | Abläufe von 30 Minuten startet man bewusst; Selbststart mitten im Gespräch wäre störend (Confidence 65 %) |
| `selbstbild` | **kein eigener Skill in V1** | Teil von `/standort` und `/check-in` (Profil fortschreiben als Schritt am Ende) |
| `datenschutz`, `gegenwind`, Eskalationsregel | vom Modell gezogene Grundbausteine, **ausdrücklich aufgerufen** | jeder Assistent-Skill ruft `datenschutz` als ersten Schritt auf, jeder Coach-Skill ruft `gegenwind` und die Eskalationsregel auf („Call the Skill tool with …“, Muster von Matt). Nicht auf die Beschreibung verlassen: 56 % ausgebliebene Aufrufe bei Vercel. Die Eskalationsregel zusätzlich in zwei Sätzen in jedem Coach-Skill, weil ein ausgebliebener Aufruf dort Schaden anrichtet |

Damit hat V1 etwa 9 selbststartende Skills. Bei rund 250 Zeichen je Beschreibung sind das
etwa 2.300 Zeichen, deutlich unter dem Listenbudget von Claude Code (1 % des Kontexts) und
Codex (2 %). Andere installierte Plugins (Office-Skills, die wir einbinden) teilen sich dieses
Budget; das ist ein Grund mehr, Selbststart-Beschreibungen kurz zu halten.

### Beschreibungen

- **Englisch** (ADR 0008), dritte Person oder Imperativ, **erst was, dann wann**: „Analyse a
  table … Use when the user hands over data or asks a question about it.“ (Anthropic Best
  Practices, agentskills.io)
- **Leitwort vorn**, das der Nutzer selbst sagt (Tabelle, Folien, Protokoll, üben). (Matt,
  Codex: „Front-load the key use case and trigger words.“)
- **Ein Auslöser je Zweig**, die beiläufige Frage ausdrücklich nennen („or asks a question
  about them“). Sie war im Test der einzige Fehlschlag.
- **Grenzen zum Nachbarn** benennen, wo sich Aufgaben berühren: Folie aus Zahlen gehört zu
  `/praesentation`, die Rechnung dahinter zu `/daten`. Ziel: keine zwei Beschreibungen mit
  demselben Leitwort.
- Unter 300 Zeichen. Die harte Grenze (1.024) ist kein Ziel.
- Englische Beschreibungen reichen für deutsche Anfragen: im Test 21 von 21 Treffern (kleiner
  Zuschnitt). Ob zusätzliche deutsche Auslösewörter helfen, ist nicht gemessen.

### Prüfen

- Je Skill 3 bis 5 Anfragen, die auslösen sollen, und 2 bis 3, die es nicht sollen, je dreimal,
  in Claude Code, Codex und OpenCode (Anthropic Enterprise-Doku, agentskills.io).
- Das Testgerüst aus `/tmp/zuschnitt-test/run.py` taugt als Vorlage für Claude Code.
- Zusammenlegen erst, wenn der größere Skill im selben Test gleich gut abschneidet (Anthropic
  Enterprise-Doku).

## Offen

- Verhalten von Codex und OpenCode beim Zuschnitt ist nicht gemessen, nur für Claude Code.
- OpenCode-Abschaltfeld: Doku nennt jetzt `opencode/autoinvoke: false`; Abgleich mit nm6.3
  steht aus.
- Anthropics PDF „Complete Guide to Building Skills for Claude“ wurde nicht gelesen.
