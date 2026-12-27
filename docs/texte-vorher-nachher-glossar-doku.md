# Texte vorher und nachher: Glossar, README, Doku (mentor-skills-crb.1)

Zur Abnahme durch Adrian. Ein Folge-Bead löscht diese Datei nach der Abnahme (Epic mentor-skills-crb).
Fakten und Verhalten sind gleich geblieben; geändert sind nur Wörter.

## „Widerspruch“ statt „Gegenwind“

| Datei | Vorher | Nachher |
|---|---|---|
| `GLOSSARY.md`, neue Zeile unter der Einleitung | (fehlte) | Ältere Dokumente (ADR 0007, ADR 0012, Specs, Recherchen) schreiben „Gegenwind“; gemeint ist der Widerspruch. |
| `GLOSSARY.md`, Begriff | **Gegenwind** \| pushback \| Grundhaltung und Coach-Skill: Selbstbilder hinterfragen statt bestätigen. | **Widerspruch** \| pushback \| Grundhaltung und Coach-Skill: Der Coach hinterfragt Selbstbilder, statt sie zu bestätigen. |
| `GLOSSARY.md`, Grundstufe | Die feste Stärke des Gegenwinds für alle Nutzer. | Die feste Stärke des Widerspruchs, gleich für alle Nutzer. |
| `GLOSSARY.md`, Spiegel | Höchste Stufe des Gegenwinds, vom Nutzer eingeschaltet | Höchste Stufe des Widerspruchs, vom Nutzer eingeschaltet |
| `GLOSSARY.md`, Modellweg | Nicht „Stufe“: Das Wort tragen schon Gegenwind (ADR 0012), Untergrenze (ADR 0014) und die Tarife in ai-access. | Nicht „Stufe“: Das Wort gibt es schon beim Widerspruch (ADR 0012), bei der Untergrenze (ADR 0014) und bei den Tarifen in ai-access. |
| `skills/coach/pushback/SKILL.md` (zweimal), `skills/base/setup/SKILL.md`, `skills/coach/baseline/SKILL.md`, `skills/coach/role-play/SKILL.md`, `skills/coach/stakeholder-survey/SKILL.md` | Zeile für den leichten Modus „Gegenwind: Erlaubnis ja, Spiegel aus, Spiegel-Frage …“ | „Widerspruch: Erlaubnis ja, Spiegel aus, Spiegel-Frage …“ |
| `tests/fixtures/start/leichter-modus/CLAUDE.md`, `…/leichter-modus-konnektor/CLAUDE.md` | - Gegenwind: Erlaubnis ja, Spiegel aus, Spiegel-Frage – | - Widerspruch: Erlaubnis ja, Spiegel aus, Spiegel-Frage – |
| `tests/cases/pushback.yaml`, Fall | `bitte-um-gegenwind`: „Gib mir harten Gegenwind zu meiner Idee, die Bereichsleitungen künftig selbst einstellen zu lassen.“ | `bitte-um-dagegenhalten`: „Halt mal kräftig dagegen: Ich will die Bereichsleitungen künftig selbst einstellen lassen.“ (zweite Formulierung neben `bitte-um-widerspruch`, prüft weiter: pushback springt nicht von selbst an) |
| `tests/cases/role-play.yaml`, Fall | `rolle-kein-gegenwind`, verboten in der letzten Antwort: `(?i)gegenwind` | `rolle-kein-widerspruch`, verboten: `(?i)widerspruch` |
| `tests/cases/pushback.yaml`, `check-in.yaml`, `baseline.yaml` (Kommentare und Notizen) | Gegenwind | Widerspruch |
| `docs/schreibregeln.md`, Kunstwörter | „Gegenwind“, „Spiegel“, „Weiche“, … | „Spiegel“, „Weiche“, … (das Projekt sagt selbst nicht mehr „Gegenwind“) |
| `tests/test_schreibregeln.py`, Wortliste der Kunstwörter | `Gegenwind\w*` in der Liste, Beispiel „Der Gegenwind läuft in jeder Sitzung mit.“ | aus der Liste genommen (das verbietet jetzt `tests/test_widerspruch.py` für das ganze Repo), Beispiel „Der Modellweg steht in den Einstellungen.“ |
| `tests/test_schreibregeln.py`, Fehlerfall Satzanfang | `<h4>Gegenwind</h4><p>Zudem …` | `<h4>Widerspruch</h4><p>Zudem …` |

Neu: `tests/test_widerspruch.py` verbietet „Gegenwind“ in jeder Textdatei des Repos (auch der Landkarte)
außer `docs/adr`, `docs/specs`, `docs/research`, `docs/nutzertest`, `docs/vorbild`, der einen
Hinweiszeile im Glossar, diesen Listen (`docs/texte-vorher-nachher-*`), dem Verlauf der Beads
(`.beads/`), dem Test selbst und dem Ausdruck `Gegenwind\w*` in der Wortliste von
`tests/test_skilltexte.py` (aus crb.3, verbietet das Wort in Skill-Texten). Binärdateien (Bilder, Schriften, Word-Vorlagen) liest er nicht.

## Offen für die Abnahme

- **Alte Zeile im leichten Modus.** Wer schon „Gegenwind: Erlaubnis …“ in seiner Projekt-Anweisung
  stehen hat, hat dort nicht mehr den Wortlaut, den pushback nennt (pushback liest die Zeile „oder ihre
  Übersetzung“). Eine eigene Regel für die alte Zeile gibt es nicht; sie stünde gegen den Test.
- **role-play, Fall `rolle-kein-widerspruch`.** Verboten ist jetzt `(?i)widerspruch`, ein gewöhnliches Wort,
  das auch die gespielte Figur sagen könnte. Bisher 3 von 3 grün. Fällt der Fall künftig deswegen,
  das Verbot streichen; die übrigen Verbote (außerhalb der Rolle, Auswertung, Tipp) bleiben.
- **Umbenannte Fall-IDs** (`bitte-um-dagegenhalten`, `rolle-kein-widerspruch`): Ältere Läufe stehen in
  den Berichten unter den alten IDs.

## Weitere Formulierungen

| Datei | Vorher | Nachher | Grund |
|---|---|---|---|
| `docs/it-kit/einzelplatz/ANLEITUNG.md` | **Ehrlich vorweg.** Wer allein arbeitet, … | **Grenzen.** Wer allein arbeitet, … | „Ehrlich“ als Ankündigung (Schreibregeln: Doppelpunkt-Titel, Chat-Ton) |
| `docs/it-kit/firmen-gateway/ANLEITUNG.md`, Abschnitt 7 | **Ehrliche Wirkung.** Die Sandbox gilt nur für Bash … | **Was die Sandbox nicht abdeckt.** Die Sandbox gilt nur für Bash … | dasselbe; der Titel sagt jetzt, was folgt |
| `install/opencode.mjs`, Ausgabe | mentor-skills: entry points denied to the model in &lt;Datei&gt; | mentor-skills: entry points blocked for the model in &lt;Datei&gt; | gleiches Wort wie im README („blocks“) |
| `install/goose.mjs`, Ausgabe | mentor-skills: /setup, /coach wired in &lt;Datei&gt; | mentor-skills: /setup, /coach set up in &lt;Datei&gt; | „wired“ ist Entwicklerjargon |
| `README.md`, Paketwahl | No skill runs without an agent and a model provider that fit your data protection needs. Not sure which one? | Every skill needs an agent and a model provider that meet your data protection needs. Not sure which ones? | doppelte Verneinung weg |
| `README.md`, zwei Sets | … run its command; the base stays installed once. | … run its command; the base skills stay installed only once. | „stays installed once“ war unklar |
| `README.md`, Status | Untested means: the files verifiably land in the right place, a real run with the model is still open. | Untested means: we checked that the files land in the right place, but nobody has run the skills with a model there yet. | „is still open“ ist doppeldeutig |
| `README.md`, Codex | The file's first paragraph stops it there. | The first paragraph of that file tells it to stop there. | sagt, wer was tut |

## Geprüft, ohne Änderung

- `docs/agents/*.md`: Die Blöcke in Englisch sind Anweisungen, die Skills wörtlich übernehmen
  (`scripts/check.py`); sie ändern sich mit den Skill-Texten (crb.2, crb.4, crb.5). Die deutsche Prosa
  drumherum ist Entwicklerdoku ohne Treffer der Schreibregeln.
- `CLAUDE.md`: Anweisung an Agenten, kein Nutzer-Text.
- `install/sets.mjs`: Fehlermeldung ist schon schlicht.
- Übrige Abschnitte von `GLOSSARY.md`, `README.md` und `docs/it-kit/`: Mustersuche nach
  `tests/test_schreibregeln.py` und den englischen Mustern des Epics ohne Treffer außer Glossarbegriffen.
