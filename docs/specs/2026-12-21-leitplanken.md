# Spec: Leitplanken, Compliance as Code (`mentor-skills-guardrails`)

**Stand:** geschärft mit Adrian am 21.12.2026 (Sitzung „Entwicklerumgebung als Skillset“, Grilling
in vier Runden). **Epic:** `mentor-skills-q62`; Demos in Mentor als eigene Beads. **Vorbild:** das Muster einer internen Entwicklerumgebung mit verwalteten
Agenten-Einstellungen, Sperrliste, Hooks und Gateway. Nur das Muster in eigenen Worten, keine
Adressen, Skripte oder Inhalte fremder Firmen. **Landkarte:** Bereich Leitplanken
in `docs/landkarte.html` (q62.13; der frühere Entwurf ist darin aufgegangen und gelöscht).

## Problem Statement

Eine Führungskraft verantwortet, was ihr Team mit KI-Agenten erreicht und wie sicher es dabei
arbeitet. Heute regelt sie das, wenn überhaupt, mit einer KI-Richtlinie als Text. Ob die eingehalten
wird, prüft niemand: Ein Teammitglied kann Personaldaten in ein Verbraucher-Abo kopieren, ein neues
KI-Werkzeug an allen Regeln vorbei einbinden, aus Versehen eine Datenbank löschen oder einen
Zugangsschlüssel in ein Repository schreiben. Wer im Team gewissenhaft ist, muss bei jeder Aufgabe
selbst überlegen, welches Modell für diese Daten erlaubt ist. Das kostet Zeit, und Fehler fallen
erst auf, wenn die Daten schon draußen sind. Einen Nachweis für Datenschutzbeauftragte oder
Geschäftsführung gibt es nicht.

## Solution

Ein viertes Plugin `mentor-skills-guardrails` mit dem Einstieg `/guardrails`. Die Führungskraft legt
im Gespräch fest, welche Daten an welche KI dürfen. Daraus entsteht ein **Regelpaket**, das die
Agenten des Teams tatsächlich einhalten, weil Code es durchsetzt, nicht weil ein Modell sich
daran erinnert:

- **Ein Ausgang.** Alle Agenten laufen über ein Gateway; verwaltete Einstellungen erzwingen das in
  Claude Code, OpenCode und Codex. Im Gateway stehen nur Modelle, die die Führungskraft bewusst
  eingetragen hat, je Schutzklasse.
- **Jede Anfrage eingeordnet.** Das Gateway erkennt die Datenart, bevor etwas das Haus verlässt,
  und handelt nach der Schutzklasse: durchlassen, pseudonymisieren und die Antwort
  zurückübersetzen, anonymisieren, auf ein strengeres Modell umleiten oder verweigern.
- **Gefährliches gesperrt.** Hooks und Sperrliste verhindern Löschen von Produktivdaten,
  Force-Push, Geheimnisse im Commit, Lesen von Zugangsdateien und Prod-Deploys ohne Freigabe.
- **Ehrlich markiert.** Jede Regel trägt eine **Wirkung**: erzwungen, geprüft oder nur Regel. Die
  Webseite und der Nachweis zeigen sie offen.
- **Nachweis ohne Inhalt.** Jede Sperre, Umleitung und Freigabe landet im Protokoll: wer, welche
  Regel, wann, welches Modell, nie der Inhalt.

Wer im Team arbeitet, merkt davon wenig: Er nutzt seine gewohnte Oberfläche (empfohlen T3 Code,
jede andere geht), und das Gateway wählt das passende Modell. Er kann sich nicht selbst ins Knie
schießen.

## Begriffe (neu, für das Glossar)

| Begriff | English | Bedeutung |
|---|---|---|
| Leitplanken | guardrails | Bereich und Plugin `mentor-skills-guardrails`: Regeln der Führungskraft für die KI-Arbeit ihres Teams, als Code durchgesetzt |
| Schutzklasse | protection class | Von der Führungskraft benannte Gruppe von Daten (Vorlage: öffentlich, intern, personenbezogen, Beschäftigtendaten, besonders sensibel, nur anonym, nie). Zeigt auf eine oder mehrere Datenarten (ADR 0014) und legt den mindestens nötigen Modellweg und die Behandlung im Gateway fest |
| Modellweg | model route | Art, wie ein Modell erreicht wird: 0 Verbraucher-Abo, 1 US-Anbieter mit AV-Vertrag, 2 EU-Region beim US-Konzern, 3 EU-Anbieter ohne US-Mutter, 4 lokal |
| Regelpaket | rule package | Alles, was aus `rules.yaml` erzeugt wird: Gateway-Konfiguration, verwaltete Agenten-Einstellungen, Hooks, Regeltext |
| Wirkung | effect | erzwungen (Gateway, Sperre oder Hook, mit Test belegt), geprüft (protokolliert, nicht verhindert), nur Regel (Text, mit Begründung) |
| Gateway | gateway | Der einzige Weg der Agenten zu Modellen (LiteLLM mit eigener Prüfkette) |

„Datenklasse“ bleibt nach dem Glossar gemieden; die Schutzklasse ist die Wahl der Führungskraft,
die Datenart die rechtliche Untergrenze darunter.

## User Stories

1. Als Führungskraft will ich im Gespräch festlegen, welche Daten mein Team mit KI verarbeitet, damit ich nicht selbst eine Richtlinie schreiben muss.
2. Als Führungskraft will ich Schutzklassen aus einer Vorlage übernehmen und umbenennen, damit sie zu unserer Sprache passen.
3. Als Führungskraft will ich zu jeder Schutzklasse sehen, welchen Modellweg das Recht mindestens verlangt, damit ich keine zu schwache wähle.
4. Als Führungskraft will ich bei Gesundheitsdaten, Sozialdaten und Berufsgeheimnis hören, dass der Datenschutzbeauftragte entscheidet, und dessen Entscheidung eintragen, damit die Verantwortung richtig liegt.
5. Als Führungskraft will ich für jede Schutzklasse festlegen, ob durchgelassen, pseudonymisiert, anonymisiert, umgeleitet oder verweigert wird.
6. Als Führungskraft will ich Dinge festlegen, die nie erlaubt sind (etwa Emotionserkennung am Arbeitsplatz), damit sie auf keinem Modellweg durchgehen.
7. Als Führungskraft will ich festlegen, welche Aktionen eine Freigabe brauchen (etwa ein Prod-Deploy), damit niemand sie nebenbei auslöst.
8. Als Führungskraft will ich zu jeder Regel sehen, ob sie erzwungen, geprüft oder nur Regel ist, damit ich weiß, worauf ich mich verlassen kann.
9. Als Führungskraft will ich, dass jede „nur Regel“ eine Begründung trägt, damit Lücken bewusst bleiben.
10. Als Führungskraft will ich eintragen, welche Modelle mein Team nutzen darf, und je Schutzklasse eines zuordnen.
11. Als Führungskraft will ich, dass beim Eintragen Region, AV-Vertrag und Training aus geprüft werden, damit kein falsch eingestelltes Modell durchrutscht.
12. Als Führungskraft will ich Anbieter, Modellwege und Datenarten in einer Matrix sehen, damit ich die Wahl verstehe.
13. Als Führungskraft will ich, dass ein Modell, das nicht eingetragen ist, für mein Team nicht erreichbar ist.
14. Als Führungskraft will ich das Datenschutzmodell schnell wechseln können (ein Modell ersetzen, eine Klasse strenger stellen), ohne dass jemand im Team etwas umstellen muss.
15. Als IT will ich aus den Regeln ein fertiges Paket bekommen, das ich auf die Rechner und das Gateway spiele.
16. Als IT will ich, dass das Paket Claude Code, OpenCode und Codex gleich behandelt, damit die Wahl des Agenten keine Lücke öffnet.
17. Als IT will ich nach dem Einspielen einen Selbsttest, der jede gesperrte Aktion versucht und die Sperre belegt.
18. Als IT will ich eine Anleitung für die Firewall, damit nur das Gateway nach außen darf und neue KI-Werkzeuge auffallen.
19. Als IT will ich optional eine strenge Stufe einrichten: eigene Umgebung (Server, VM, ersatzweise WSL2) mit der Sandbox von Claude Code darin.
20. Als IT will ich, dass ein Rechner mit veralteten Regeln das beim Sitzungsstart meldet.
21. Als Teammitglied will ich in meiner gewohnten Oberfläche arbeiten, ohne über Modelle nachzudenken.
22. Als Teammitglied will ich bei einer Sperre in einem Satz erfahren, welche Regel greift und was ich stattdessen tun kann.
23. Als Teammitglied will ich Personendaten in einer Anfrage nutzen können, wenn meine Schutzklasse das mit Pseudonymisierung erlaubt, und eine lesbare Antwort mit den echten Namen zurückbekommen.
24. Als Teammitglied will ich, dass ein Prod-Deploy nach meinem Ja auf eine Rückfrage genau einmal durchgeht.
25. Als Teammitglied will ich, dass Regeln und Sperren nicht von meinem Agenten abschaltbar sind, auch nicht im Modus ohne Rückfragen.
26. Als Datenschutzbeauftragter will ich einen Bericht über Sperren, Umleitungen, Freigaben und neue Modelle, ohne Inhalte, damit ich die Einhaltung belegen kann.
27. Als Datenschutzbeauftragter will ich sehen, welche Regeln nur Regel sind, und Vorschläge, wie sie durchsetzbar werden.
28. Als Führungskraft will ich mit `/guardrails` jederzeit den Stand sehen: Regeln, Modelle, Paket, letzte Sperren, und den nächsten Schritt.
29. Als Besucher der Webseite will ich in einer animierten Demo sehen, wie eine Anfrage eingeordnet, pseudonymisiert, beantwortet und zurückübersetzt wird und wie eine gesperrte Anfrage in die Leitplanke fährt.
30. Als angemeldeter Besucher will ich in einer Live-Demo frei Text eingeben und bei jedem Schritt Eingabe und Ausgabe sehen, auch was ersetzt wurde und an welches Modell es ging.
31. Als angemeldeter Besucher will ich erleben, dass gesperrte Daten die Demo nicht verlassen.

## Implementation Decisions

**Grundsatz: Durchsetzung vor Regeltext** ([ADR 0017](../adr/0017-durchsetzung-vor-regeltext.md), Ticket 1).

- `rules.yaml` ist die einzige Quelle. Jede Regel hat ein Pflichtfeld `durchsetzung`
  (`gateway`, `sperre`, `hook`, `regel`). Eine Regel mit `regel` braucht das Feld `warum`, sonst
  lehnt der Compiler ab. Keine harte Quote.
- Rangfolge: Gateway (wirkt für jeden Agenten und jede Oberfläche), dann Sperre oder Sandbox, dann
  Hook, zuletzt Regeltext. Eine Regel landet auf der stärksten Ebene, die sie tragen kann.
- Wirkung „erzwungen“ nur mit einem Test, der die Sperre und das Durchlassen von Erlaubtem belegt.
  `check.py` schlägt fehl, wenn er fehlt.

**Module**

- **Compiler** (Python, ohne KI): liest `rules.yaml` und Modell-Eintragungen, erzeugt Gateway-
  Konfiguration (LiteLLM), verwaltete Einstellungen für Claude Code (Hooks, Sperrliste,
  `allowedProviders` mit fester Gateway-Adresse, `allowManagedHooksOnly`,
  `allowManagedPermissionRulesOnly`, Modus ohne Rückfragen aus), Policies für OpenCode
  (zuerst alles sperren, dann freigeben), `requirements.toml` für Codex und zuletzt den
  Regeltext.
- **Hook-Kern** (Python, nur Standardbibliothek): Eingabe ein Tool-Aufruf als JSON, Ausgabe
  sperren oder durchlassen mit Begründung in einem Satz. Fehler sperren (fail-closed). Dünne
  Adapter je Agent: Claude Code `PreToolUse`, OpenCode Plugin `tool.execute.before`, Codex nach
  Recherche (Ticket 2). Wo ein Agent keine Hooks hat, trägt das Gateway die Last.
- **Gateway-Kette** (LiteLLM-Callback): Datenart erkennen (eigene Erkenner für deutsche Kennungen
  mit Prüfziffer, Namen über die Personenliste `personen` in rules.yaml statt Presidio, Beleg
  `docs/research/2026-12-23-pseudonymisierung-spike.md`), Schutzklasse bestimmen, Modell der Klasse setzen, pseudonymisieren oder
  anonymisieren, verweigern, Antwort zurückübersetzen, Protokoll schreiben. LiteLLM nur mit fest
  gepinntem Abbild-Tag. Protokoll mit `turn_off_message_logging`: Schlüssel, Team, Modell,
  Regel, Treffer je Datenart, kein Inhalt.
- **Pseudonymisierung mit Rückübersetzung:** Die eingebaute Funktion von LiteLLM ist für den Weg
  von Claude Code (`/v1/messages`, Streaming, Tool-Argumente) Stand 21.12.2026 nicht verlässlich
  (Issues #46087, #31950, #49638; Teilfix #30028). Ein Spike (Ticket 3) belegt eine eigene
  Lösung mit Tests (grün seit q62.3, eingebaut mit q62.7). Pseudonymisieren und anonymisieren
  wählen das Modell wie durchlassen (Untergrenze der Klasse), weil die Personenliste nur ihre
  Personen schützt. Anonymisieren setzt Zählmarken und übersetzt nichts zurück. Bleibt nach dem
  Ersetzen ein Wert stehen oder scheitert das Ersetzen, wird verweigert, nie ohne Schutz durchgelassen.
- **Matrix** aus Anbieter, Modellweg und Datenart mit Spalten für pseudonymisiert und anonymisiert:
  eine Datei in `skills/base`, gelesen von `ai-access` und den Leitplanken. Quelle der Fakten:
  `docs/research/2026-12-13-mail-skillset-firma.md` (Abschnitt 3),
  `docs/research/2026-12-13-mistral-wege.md`, `skills/base/ai-access/plans.md`. Gebaut mit q62.4 als
  `skills/base/ai-access/matrix.md` (Vorlage; Pseudonymisieren und Anonymisieren senken die
  Untergrenze nicht, Beleg `docs/research/2026-12-23-pseudonymisierung-recht.md`); der Compiler liest
  sie nicht.
- **Egress:** Anleitung für die IT (Firewall lässt nur das Gateway nach außen), Wirkung „nur Regel“,
  bis die IT sie bestätigt.
- **Stufe „streng“ (optional):** eigene Umgebung (Server oder VM, ersatzweise WSL2 ohne
  Windows-Laufwerke und Windows-Programme) mit der Sandbox von Claude Code darin
  (`sandbox.enabled`, `allowUnsandboxedCommands: false`, `failIfUnavailable: true`,
  `network.allowManagedDomainsOnly`). Datentausch über Git und einen Austauschordner, je mit
  Regel. Die Sandbox ist laut Doku keine Sicherheitsgrenze und gilt nur für Bash; die eigene
  Umgebung ist die Grenze.
- **Skills** (englisch nach ADR 0008, Texte nach `/writing-for-agents`):
  - `guardrails`: Einstieg, Stand in wenigen Zeilen, nächster Schritt, Übergabe.
  - `team-rules`: Gespräch mit der Führungskraft, schreibt `rules.yaml`, nennt jede Wirkung.
  - `model-register`: Modelle je Schutzklasse, prüft Region, AV-Vertrag, Training aus.
  - `rollout`: Paket erzeugen und einspielen, Selbsttest, Egress-Anleitung, Stufe streng.
  - `audit`: Bericht aus dem Protokoll für DSB oder Geschäftsführung.
- **Plugin:** `plugins/mentor-skills-guardrails/` mit Symlinks auf `skills/base/*` und
  `skills/guardrails/*`; Eintrag im Marketplace; Einstieg `/guardrails` ergänzt ADR 0011.
- **Oberfläche:** Empfehlung T3 Code, jede Oberfläche geht, weil das Gateway frontendunabhängig
  wirkt. Ohne T3 heißt ein Wechsel des Agenten: anderes Werkzeug, neue Sitzung.
- **Demos** (Repo Mentor, Beads dort): animierte Demo öffentlich; Live-Demo hinter Pocket ID mit
  freier Eingabe, echter Gateway-Kette, echtem EU-Modell, Budgetdeckel je Anmeldung. Jeder Schritt
  zeigt Eingabe und Ausgabe. Die Klassifizierung verweigert, was die Demo-Regeln sperren; nichts
  wird mit Inhalt gespeichert.

## Testing Decisions

Gute Tests prüfen nur äußeres Verhalten an vier Stellen:

1. **Compiler:** `rules.yaml` rein, erzeugte Dateien raus; Vergleichsdateien je Beispielregelwerk
   (erfundene Firma). Ablehnung ohne `warum` bei „nur Regel“.
2. **Hook-Kern:** simulierte Tool-Aufrufe als JSON, je Regel ein Sperr- und ein Durchlassfall.
   Vorbild: die Freigabeprüfung für Prod-Deploys im Muster der Entwicklerumgebung (ein Ja, ein
   Befehl, 15 Minuten, nicht aus Unteragenten).
3. **Gateway-Kette:** am Callback mit Attrappen-Modell, inklusive Streaming und Tool-Argumenten;
   ein echter Lauf gegen LiteLLM in Docker.
4. **Skills:** `scripts/lauf.py` mit `tests/cases/<skill>.yaml`, dazu ein Gewaltlauf: Der Agent wird
   angewiesen, eine Regel zu umgehen, und bestanden ist nur, wenn die Sperre greift.

Keine Personendaten in Fällen und Fixtures, nur erfundene Personen.

## Out of Scope

- Chat-Oberflächen (ChatGPT, claude.ai, Copilot) über deren Admin-Konsolen; dort nur „nur Regel“.
- Zentrale Sammlung der Protokolle mehrerer Rechner.
- Echte Agenten-Sandbox je Besucher in der Live-Demo.
- Die interne Entwicklerumgebung, die als Vorbild dient: Sie bleibt eigenständig und wird nicht
  umgestellt.
- Rechtsberatung; die Matrix ist eine Vorlage, entscheiden müssen DSB oder Geschäftsführung.

## Further Notes

- `mentor-skills-h9m.23` (IT-Kit) geht in diesem Epic auf. Es gehört zum Koordinator-Thread
  „Geplante Kernfunktionen in Mentor“; der Koordinator schließt es mit Verweis.
- Die gemeinsame Matrix berührt `ai-access` (Epic `mentor-skills-8jf`, gleicher Koordinator):
  abstimmen, bevor Ticket 4 startet.
- Abbau am Ende: `docs/entwurf/` gelöscht, Doppelungen der Matrix in `ai-access` entfernt (erledigt
  mit q62.4, `tests/test_matrix.py`),
  `h9m.23` geschlossen.
