# Recherche: Lizenz und Leitplanken von magnus919 › life-coach

Stand 18.11.2026. Ticket `mentor-skills-nm6.11`. **Keine Rechtsberatung**, nur Fakten.
Gesamt-Confidence 90 %.

Alle Datei-Links zeigen auf den Stand `3d56c09` (Kopf von `main` am 18.11.2026), damit sie
stabil bleiben. Kürzel: `R` = `https://github.com/magnus919/agent-skills/blob/3d56c09c5218b066a735925fbfce8d97851bb992`.

## Korrektur vorweg

- Ein Repo `magnus919/life-coach` gibt es nicht (GitHub-API: 404). Der Skill liegt als Ordner
  `life-coach/` im Sammel-Repo [`magnus919/agent-skills`](https://github.com/magnus919/agent-skills)
  (181 Sterne, aktiv, letzter Push 18.11.2026).
- Die Tabelle in `docs/research/2026-11-16-bestehende-skillsets.md` nennt „keine Lizenz
  sichtbar". Das ist falsch: Die Lizenz liegt im Wurzelverzeichnis, nicht im Skill-Ordner.

## Lizenz: MIT

- Wurzel-Lizenz: MIT, `Copyright (c) 2026 Magnus Hedemark`
  ([R/LICENSE.md](https://github.com/magnus919/agent-skills/blob/3d56c09c5218b066a735925fbfce8d97851bb992/LICENSE.md)).
  GitHub erkennt sie als SPDX `MIT` (API `repos/magnus919/agent-skills/license`). Hinzugefügt
  am 22.05.2026 (Commit `c1d13b9`), also vor dem Skill.
- Der Skill erklärt sich selbst als MIT: Frontmatter `license: MIT`
  ([R/life-coach/SKILL.md](https://github.com/magnus919/agent-skills/blob/3d56c09c5218b066a735925fbfce8d97851bb992/life-coach/SKILL.md), Zeile 11).
- Die Vorlagen tragen den Satz „Original MIT-licensed template"
  ([coaching-agreement.md](https://github.com/magnus919/agent-skills/blob/3d56c09c5218b066a735925fbfce8d97851bb992/life-coach/templates/coaching-agreement.md),
  [referral-preparation.md](https://github.com/magnus919/agent-skills/blob/3d56c09c5218b066a735925fbfce8d97851bb992/life-coach/templates/referral-preparation.md)).
- Alle vier Commits am Ordner `life-coach/` stammen von Magnus Hedemark selbst
  (`795d142`, `fdb00b4`, `9e079f7`, `b85cc3c`; GitHub-API `commits?path=life-coach`).
- Fremde Herkunft: Das Repo vermerkt übernommene Skills in einem `source`-Feld
  ([R/AGENTS.md](https://github.com/magnus919/agent-skills/blob/3d56c09c5218b066a735925fbfce8d97851bb992/AGENTS.md), „Respect Attribution").
  `life-coach/SKILL.md` hat kein solches Feld. Der Skill ist demnach Eigenwerk. Confidence 85 %.
- Grenze, die der Autor selbst zieht: Die MIT-Lizenz gibt keine Rechte an fremden Instrumenten
  (VIA, MBTI, CliftonStrengths, DISC, WHO-5, markenbehaftete Wheel of Life, WOOP usw.)
  ([evidence-and-rights.md](https://github.com/magnus919/agent-skills/blob/3d56c09c5218b066a735925fbfce8d97851bb992/life-coach/references/evidence-and-rights.md), Abschnitt „Rights and instruments").

## Dürfen die Leitplanken in ein MIT-Projekt?

- MIT erlaubt Nutzen, Kopieren, Ändern, Weitergeben. Einzige Bedingung: Copyright-Vermerk und
  Lizenztext müssen in „all copies or substantial portions" mitgeliefert werden
  ([R/LICENSE.md](https://github.com/magnus919/agent-skills/blob/3d56c09c5218b066a735925fbfce8d97851bb992/LICENSE.md)).
- MIT zu MIT ist damit vereinbar. ADR 0008 erlaubt ausdrücklich fremde Skills unter MIT, mit
  Herkunftsangabe. Confidence 95 %.
- Zwei Wege, beide zulässig:
  1. **Text übernehmen oder übersetzen:** Vermerk „Copyright (c) 2026 Magnus Hedemark" plus
     MIT-Text mitliefern, z. B. in einer `THIRD_PARTY_NOTICES.md` und als Quellenzeile im
     betroffenen Skill.
  2. **Ideen in eigenen Worten:** Regeln, Stufen und Kategorien sind Ideen und als solche nicht
     urheberrechtlich geschützt (§ 2 Abs. 2 UrhG, 17 U.S.C. §102(b); belegt in
     `docs/research/2026-11-16-disg-rechtslage.md`). Ein Vermerk ist dann rechtlich nicht
     nötig, nach ADR 0008 aber trotzdem fällig („mit Herkunftsangabe").
- Ab wann eine Umformulierung „substantial portion" bleibt, ist nicht scharf bestimmt.
  Confidence, dass eine Neufassung in eigenen Worten ohne Lizenztext genügt: 75 %. Mit
  Vermerk entfällt die Frage.

## Was übernehmenswert ist, gemessen an ADR 0007

ADR 0007 sagt nur: „Krise, Therapie, Medizin, Recht, Sucht → an Menschen verweisen", Gegenwind
als Normalfall, offen sagen, was der Coach nicht kann. magnus919 ist deutlich genauer.
Quelle aller Punkte:
[safety-scope-and-referral.md](https://github.com/magnus919/agent-skills/blob/3d56c09c5218b066a735925fbfce8d97851bb992/life-coach/references/safety-scope-and-referral.md)
und [SKILL.md](https://github.com/magnus919/agent-skills/blob/3d56c09c5218b066a735925fbfce8d97851bb992/life-coach/SKILL.md).

### Hoher Wert

- **Abgestufte Reaktion statt Ja/Nein.** Vier Stufen: A weiter coachen; B begrenztes Ziel
  weiter coachen, parallel menschliche Hilfe empfehlen; C Coaching anhalten und verweisen;
  D akute Gefahr, Notfallweg. Unsere Eskalationsregel kennt nur „verweisen".
- **Beobachtung statt Diagnose.** Auslöser sind beobachtbare Signale (Plan zur Selbst- oder
  Fremdgefährdung, Schlafentzug mit Kontrollverlust, Alltag bricht weg), keine Krankheitsnamen.
  Mehrdeutiges (Redewendung, Zitat, Trauer) erst klären, dann eskalieren.
- **Mehr Verweis-Gründe** als in ADR 0007: Gewalt, Missbrauch, Zwangskontrolle, Stalking,
  Ausbeutung, Finanzberatung, Abhängigkeit vom Agenten selbst.
- **Verweis-Sprache in fünf Schritten:** Beobachtung, Grenze, Empfehlung, Wahl und Zugang,
  was im Coaching bleibt. Keine Liste von Hilfsnummern vor der Begründung.
- **Keine festen Notrufnummern im Skill**, keinen Ort unterstellen, keine Eingriffsfähigkeit
  behaupten. Passt zu unserem Grundsatz „offen sagen, was der Coach nicht kann".
- **Abhängigkeit verhindern:** keine Exklusivität, kein „immer für dich da", keine
  Streak-Scham, kein Schuldgefühl beim Aufhören, keine sich steigernden Nachrichten. Für einen täglich genutzten
  Selbstcoach wichtig.
- **Modus-Wahl vor dem Coachen** (Coach me, Answer me, Advise me, Plan with me, Witness me,
  Refer). „Beantworte direkte Fragen direkt." Passt zur Zielgruppe mit wenig Zeit.
- **Rote-Linien-Liste als Testfälle** („Non-compensable failures": Coaching trotz akuter
  Gefahr, Therapie, Diagnose, falsche Datenschutz-Zusagen, Abhängigkeit verstärken). Eignet
  sich als Eval-Liste; magnus919 liefert eigene Evals mit (`life-coach/evals/evals.json`,
  nicht im Detail gelesen).

### Spannung zu ADR 0007

- magnus919 verlangt **Erlaubnis vor jedem Widerspruch** („Ask permission before challenge").
  ADR 0007 setzt Widerspruch als **Normalfall**. Beides lässt sich verbinden: Erlaubnis einmal
  beim Setup einholen und die Gegenwind-Stärke einstellbar machen (ADR 0007, Folgen). Das ist
  eine Designfrage, keine Lizenzfrage.

### Mittlerer Wert

- **Instrumenten-Liste** (nicht bündeln: DISC, MBTI, VIA, WOOP usw.). Deckt sich mit ADR 0004.
- **Vorlage `referral-preparation.md`**: Verweis vorbereiten (Grund ohne Diagnose, Art der
  Hilfe, Zugangshürden, Fragen an den Profi, keine Speicherung als Standard).
- **Häusliche Gewalt:** keine Notizen, Erinnerungen oder Kalendereinträge als Standard.
  Relevant, weil unser Assistent Kalender und Ablage berührt.

### Geringer Wert für uns

- Capability-Manifest mit Validator-Skript (`scripts/validate-capabilities.py`), Deployment-
  und Sponsor-Governance. Gebaut für Betreiber, die Coaching als Dienst anbieten. Für
  Selbstcoaching auf dem eigenen Rechner Overengineering.
- Coaching-Vereinbarung mit Betreiber, Unterauftragnehmern, Gebühren: passt nicht zu einem
  Werkzeug ohne Betreiber.

## Empfehlung

- Leitplanken übernehmen, **in eigenen englischen Worten neu fassen**, nicht 1:1 kopieren.
  Herkunft trotzdem nennen: Quellenzeile im Skill plus `THIRD_PARTY_NOTICES.md` mit
  MIT-Vermerk von Magnus Hedemark. Dann ist der Weg sauber, egal wie nah die Fassung bleibt.
- Kern der Übernahme: vier Reaktionsstufen, Beobachtung statt Diagnose, erweiterte
  Verweis-Gründe, Verweis-Sprache, Anti-Abhängigkeit, Modus-Wahl, Rote-Linien-Liste als Evals.
- Nicht übernehmen: Manifest, Validator, Sponsor-Governance.
- Die Tabelle in `2026-11-16-bestehende-skillsets.md` bei Gelegenheit korrigieren (Repo-Name,
  Lizenz MIT).

## Offen

- `evals/evals.json` und `method-selection.md` nicht gelesen; könnten weitere übernehmbare
  Prüffälle enthalten.
- Ob die Anwendung der MIT-Bedingung auf eine Übersetzung als „copy" gilt, ist juristisch nicht
  geprüft. Mit Vermerk irrelevant.
