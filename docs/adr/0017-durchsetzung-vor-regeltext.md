# 0017 Durchsetzung vor Regeltext: Leitplanken entstehen aus einer Quelle als Code

**Status:** angenommen, 21.12.2026 (Adrian, Grilling in der Sitzung „Entwicklerumgebung als
Skillset“), Epic mentor-skills-q62, Ticket mentor-skills-q62.1. Spec:
[`docs/specs/2026-12-21-leitplanken.md`](../specs/2026-12-21-leitplanken.md).

## Kontext

Führungskräfte regeln die KI-Arbeit ihres Teams heute, wenn überhaupt, mit einer Richtlinie als
Text. Ob sie eingehalten wird, prüft niemand: Ein Modell vergisst eine Anweisung im Kontext, ein
Teammitglied kopiert Beschäftigtendaten in ein Verbraucher-Abo, ein Agent im Modus ohne Rückfragen
löscht eine Datenbank. Ein Text beweist nichts, weder dem Team noch dem Datenschutzbeauftragten.

Die Leitplanken (Plugin `mentor-skills-guardrails`) sollen das ändern: Was die Führungskraft
festlegt, setzen Gateway, verwaltete Agenten-Einstellungen und Hooks durch. Dafür braucht es einen
Grundsatz, wo eine Regel landet und wann sie als durchgesetzt gelten darf.

## Entscheidung

- **Eine Quelle.** `rules.yaml` ist die einzige Quelle des Regelpakets. Ein Compiler ohne KI
  erzeugt daraus Gateway-Konfiguration, verwaltete Einstellungen der Agenten (Claude Code,
  OpenCode, Codex), Hooks und **zuletzt** den Regeltext. Niemand pflegt
  eine der erzeugten Dateien von Hand.
- **Rangfolge der Ebenen.** Eine Regel landet auf der stärksten Ebene, die sie tragen kann:
  1. **Gateway**: wirkt für jeden Agenten und jede Oberfläche, weil alle Anfragen dort durchgehen.
  2. **Sperre oder Sandbox**: verwaltete Einstellungen, die der Agent selbst nicht abschalten kann.
     Die Sandbox von Claude Code gilt nur für Bash und ist keine Sicherheitsgrenze; in der
     optionalen Stufe „streng“ ist die eigene Umgebung die Grenze.
  3. **Hook**: prüft einen Tool-Aufruf vor der Ausführung, sperrt im Fehlerfall (fail-closed).
  4. **Regel**: Text, den das Modell befolgen soll. Nur, wo keine Ebene darüber greift.
- **Pflichtfeld `durchsetzung`** an jeder Regel: `gateway`, `sperre`, `hook` oder `regel`.
- **Erzwungen nur mit Test.** Die Wirkung „erzwungen“ trägt eine Regel nur, wenn ein Test die Sperre
  **und** das Durchlassen von Erlaubtem belegt. `check.py` schlägt fehl, wenn der Test fehlt.
- **Nur Regel nur mit Begründung.** Eine Regel mit `durchsetzung: regel` braucht das Feld `warum`
  (warum keine stärkere Ebene greift); ohne lehnt der Compiler ab. Eine Quote für den Anteil an
  „nur Regel“ gibt es nicht: Die Lücke soll bewusst sein, nicht verboten.
- **Ehrliche Wirkung.** Jede Regel trägt nach außen eine Wirkung: **erzwungen**, **geprüft**
  (protokolliert, nicht verhindert) oder **nur Regel**. Webseite und Nachweis zeigen
  sie offen. Niemand schreibt sie von Hand; der Compiler berechnet sie aus den Feldern
  (Ticket q62.5, Adrian 22.12.2026): Hook- und Gateway-Regeln tragen `aktion: sperren` oder
  `aktion: protokollieren`. Sperren auf `hook`, `sperre` oder `gateway` heißt erzwungen und
  verlangt `beispiele` mit `gesperrt` und `erlaubt`; protokollieren heißt geprüft; `regel`
  heißt nur Regel. Der Begriff hieß zuerst „Marke“ und wurde umbenannt, weil Marke in
  ADR 0004 die geschützten fremden Namen meint.

## Erwogene Optionen

- **Richtlinie als Text, vom Modell befolgt:** schnell geschrieben, aber nicht belegbar und im
  Modus ohne Rückfragen wirkungslos. Verworfen.
- **Mindestquote erzwungener Regeln:** drängt dazu, Regeln zu streichen oder
  zu zerlegen, statt Lücken zu benennen. Verworfen zugunsten der Begründungspflicht.
- **Getrennte Pflege je Agent** (eigene Hook-Skripte, eigene Einstellungen): jede Änderung an
  mehreren Stellen, Abweichungen fallen erst im Ernstfall auf. Verworfen zugunsten einer Quelle.

## Folgen

- Der Compiler braucht Vergleichsdateien je Beispielregelwerk (erfundene Firma) und einen Test für
  die Ablehnung ohne `warum` (Ticket q62.5).
- `check.py` bekommt eine Prüfung: jede erzwungene Regel hat einen Sperr- und einen Durchlasstest.
- Wo ein Agent keine Hooks hat, trägt das Gateway die Last; die Recherche q62.2 klärt Codex und
  OpenCode.
- Chat-Oberflächen (ChatGPT, claude.ai, Copilot) erreicht keine Ebene über dem Text; dort gilt
  „nur Regel“ mit Begründung.
- Der Einstieg `/guardrails` ergänzt ADR 0011. Das Plugin `mentor-skills-guardrails` kommt zu den
  zwei Plugins aus ADR 0001 hinzu; Gerüst, Marketplace und die Projekt-`CLAUDE.md` zieht
  Ticket q62.5 nach.

## Nachtrag 24.12.2026 (q62.20): Regeln, die der Compiler selbst einbindet

Was erst durch eine Option des Compilers entsteht, sichert der Compiler auch selbst ab. Mit `--gateway`
legt er den Schlüssel der Person unter `~/.config/ki-gateway` als einzigen Zugang fest und bindet dazu die
Hook-Regel `kein-gateway-schluessel-lesen` ein (`compiler.GATEWAY_REGEL`). rules.yaml bleibt die Quelle
dessen, was die Führungskraft festlegt; diese Regel kann sie weder vergessen noch abschwächen (eine
eigene Regel derselben Prüfung ersetzt sie nur, wenn sie ebenfalls sperrt). Sie gilt sonst wie jede
Regel: Beispiele für Sperre und Durchlassen, Wirkung vom Compiler berechnet, im Regeltext mit Herkunft
und Grenze, im Selbsttest versucht.

## Nachtrag 27.12.2026 (q62.26): Aktion `freigabe`

Hook-Regeln kennen neben `sperren` und `protokollieren` die Aktion `freigabe` (ADR 0018, Spec Story 7 und 24). Der Hook
hält den Aufruf an, bis die Person Ja sagt; die Freigabe gilt nur für diesen einen Aufruf. Kann niemand Ja sagen, sperrt er, und
die Meldung nennt den Weg ohne Frage aus dem Pflichtfeld `ohne_person`. Die Wirkung bleibt „erzwungen“: Ohne Freigabe läuft
nichts. Bei einer Freigabe sind die Beispiele `gesperrt` die Aufrufe, die der Hook anhält. Wie jeder Agent fragt, steht in
[`docs/research/2026-12-27-freigabe-je-agent.md`](../research/2026-12-27-freigabe-je-agent.md).
