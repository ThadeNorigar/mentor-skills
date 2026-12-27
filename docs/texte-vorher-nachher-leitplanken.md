# Texte vorher und nachher: Leitplanken

Zur Abnahme durch Adrian (mentor-skills-crb.4). Nach der Abnahme löscht ein Folge-Bead diese Datei.
Geprüft wurden alle Texte unter `skills/guardrails/` (guardrails, team-rules samt `template.yaml`,
model-register, rollout samt `install.md`, audit) und die Anzeigenamen in `agents/openai.yaml`. Regeln,
Reihenfolge, Freigaben und Prüfpunkte bleiben gleich. Die festen Blöcke (Rückfall-Regel zur Eskalation)
stehen wörtlich in `docs/agents/` und wurden nicht angefasst, ebenso der Code unter `guardrails/`.

Die Texte waren schon nüchtern: Werbewörter, Ankündigungen, Chat-Reste, Gedankenstriche und
„Gegenwind“ gab es nicht. Unverändert blieben `guardrails`, `model-register`, `template.yaml` und alle
`openai.yaml`. Geändert sind die Stellen unten.

| Skill | Vorher | Nachher | Grund |
|---|---|---|---|
| audit, Beschreibung | plus **every rule that is only a rule with a proposal** | plus **a proposal for every rule that holds only as text** | doppeldeutig: „nur Regel mit Vorschlag“ las sich wie eine Art Regel |
| audit, Schritt 4 | how many rules **are only rules** | how many rules **hold only as text** | dreht sich im Kreis; gemeint ist die Wirkung „nur Regel“ |
| audit, Schritt 4 | **Name** a red or missing self-test **as the gap it is** | **Call** a red or missing self-test **a gap** | gestelzte Wendung mit überhöhtem Ton |
| rollout, Schritt 5 | through the hook command each agent **really** runs | through the hook command each agent runs **in daily use** | Verstärker; gemeint ist der Hook, der auch im Betrieb läuft |
| team-rules, Schritt 4 | explain the **person list honestly**: | explain **what the person list covers and what it misses**: | Verstärker; die Sätze danach nennen genau die Lücken |
| rollout, install.md | **Honest effect:** the sandbox covers Bash only … | **Limits:** the sandbox covers Bash only … | „honest“ als Etikett; der Absatz zählt Grenzen auf |

## Bewusst geblieben

- rollout, Beschreibung: das Nutzerzitat **"does the block really hold?"**. So fragt ein Mensch im Büro;
  die Beschreibung zeigt dem Modell, wie Nutzer fragen. `tests/test_skilltexte.py` nimmt genau dieses
  Zitat und nur für das Muster der Verstärker aus (`ZITATE`) und prüft, dass es noch dasteht; jedes
  andere „really“ im Bereich fällt auf.
- install.md: „This environment is the boundary, not the sandbox.“ Ein echter Unterschied, kein
  „not X but Y“ als Stilmittel.
- `guardrails/compiler.py`, Abschnitt Sandbox im `REGELN.md` des Pakets: „Dass sie **wirklich**
  abschottet, ist noch nicht im echten Lauf belegt.“ Das Wort trennt „läuft“ von „schottet belegt ab“;
  der Compiler war nicht Teil dieses Beads.
- Testfall `personenliste-ehrlich` in `tests/cases/team-rules.yaml`: Name und Beschreibung des Falls
  lesen nur Entwickler; Fall-IDs bleiben, damit Läufe vergleichbar bleiben.

## Prüfung

`tests/test_skilltexte.py` prüft die Muster jetzt auch für `skills/guardrails/` samt `template.yaml`,
dazu die Ausnahme für Nutzerzitate (`test_jedes_zitat_steht_noch_in_seiner_datei`,
`test_zitat_nimmt_nur_sich_selbst_aus`).
