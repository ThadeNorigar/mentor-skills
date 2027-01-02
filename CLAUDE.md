# mentor-skills

Agentenunabhängiges Skillset (offener `SKILL.md`-Standard) für **C-Level-Selbstcoaching**
und einen **persönlichen Assistenten**. Vorbild in Aufbau und Verteilung:
[mattpocock/skills](https://github.com/mattpocock/skills). Zielgruppe: Führungskräfte
mit wenig Zeit, die sich ohne bezahlten Coach selbst entwickeln wollen (Selbstermächtigung).

**Stand:** Spec für Version 1 abgenommen (27.11.2026), Bau im Bead mentor-skills-h9m. Einstieg:
`docs/specs/2026-11-26-mentor-skills-v1.md`; die Skills im Einzelnen gelten nur noch als gebaute
`skills/<plugin>/<name>/SKILL.md` mit `tests/cases/<name>.yaml` (die Anhänge sind Verweise, h9m.11).

## Aufbau (siehe ADR 0001)

- `skills/base/`: Plugin `mentor-skills-base`, das jedes Set mitbringt (Setup mit Vorlagen und Skill-Katalog, KI-Zugang, Datenschutz,
  Eskalationsregel)
- `skills/assistant/`: persönlicher Assistent, bindet vorhandene Skills ein
- `skills/coach/`: Coaching-Kern
- `skills/guardrails/`: Leitplanken (ADR 0017, Epic mentor-skills-q62), Skills folgen ab q62.9. Den Code
  (Compiler, Hook-Kern, Adapter) trägt `guardrails/`: `rules.yaml` rein, Regelpaket raus
  (`uv run python -m guardrails.compiler <rules.yaml> <ziel>`). Der Hook-Kern bleibt bei der
  Standardbibliothek, weil er auf jedem Rechner des Teams ohne Installation läuft. Die Wirkung
  (erzwungen, geprüft, nur Regel) berechnet `guardrails/regelwerk.py`, nie von Hand. Neue Prüfung:
  Funktion in `guardrails/hook/kern.py` (`PRUEFUNGEN`), Beispiele `gesperrt`/`erlaubt` an der Regel; kann sie
  unklar melden (`ssh-read`, `gateway-key-read`, q62.27), dazu `unklar` und `ohne_person` (Urteil der Prüfung, nicht Aktion).
  Braucht sie Werte der Firma (`prod-deploy`, q62.31), trägt `PRUEFUNGEN` `"befehle": True`: `pruefe` bekommt das Feld
  `befehle` der Regel, `regelwerk._pruefe_befehle` prüft es, das Netz für Codex und OpenCode baut `compiler.netz` daraus.
  Mit `--gateway` bindet der Compiler `compiler.GATEWAY_REGEL` (Gateway-Schlüssel) selbst ein, nicht rules.yaml.
  Adapter je Agent (q62.8) in `guardrails/hook/` (`claude_code.py`, `codex.py`, `opencode.py` plus
  Plugin-Vorlage `opencode_plugin.js`), alle über `kern.laufe`; Netz unter dem Hook je Prüfung in
  `compiler.NETZ`. Gateway-Adresse nur über `--gateway`. Echter Lauf beider Agenten: `uv run pytest
  -m docker tests/test_adapter_docker.py` (Codex ab `compiler.CODEX_MINDESTENS` unter
  `~/.local/share/codex/<version>/`).
  Rollout (q62.11): Skill `rollout` baut das Paket nur mit `--gateway`, Modellen und `budget`
  (`scripts/build_package.py`); Zielpfade in `compiler.ZIELE`. Selbsttest `guardrails/hook/selbsttest.py`
  liegt im Paket neben dem Hook und liest `hook/selbsttest.json`; Mindestversionen in `compiler.*_MINDESTENS`.
  Echter Lauf mit Claude Code: Binär unter `~/.local/share/claude/versions/<version>`. Ändert sich ein Hook-
  oder Gateway-Quelltext, die Vergleichsdateien neu erzeugen (Prüfsummen in `selbsttest.json`).
  Gateway-Kette (q62.6): `guardrails/gateway/` (`kette.py` Kern ohne LiteLLM, `leitplanken.py` als
  CustomLogger); `rules.yaml` trägt dafür `modelle`, `schutzklassen` und Regeln `durchsetzung: gateway`.
  Neuer Erkenner: Eintrag in `kette.ERKENNER`, möglichst mit Prüfziffer. Pseudonymisierung mit
  Rückübersetzung und Anonymisierung (Zählmarken): `guardrails/gateway/pseudonym.py`, gewählt über
  `behandlung` der Schutzklasse; Namen über `personen` in rules.yaml (Erkenner `person`) statt Presidio, Beleg in
  `docs/research/2026-12-23-pseudonymisierung-spike.md`.
  Auswertung der Protokolle (q62.12): `guardrails/auswertung.py`, gemeinsam für `audit` (`report.py`, Bericht
  nach `guardrails/berichte/`) und `/guardrails` (`status.py`); Personen nur als Zahl, unter 5 vergröbert,
  nie Login, Schlüssel-Alias oder Rechnername. `build_package.py` schreibt `paket/stand.json`, daran erkennt
  `status.py` ein veraltetes Paket.
  Freigabe (q62.26, ADR 0018): Hook-Regel mit `aktion: freigabe` und Pflichtfeld `ohne_person`; eine Prüfung darf
  `kern.UNKLAR` melden (dann `"unklar": True` in `PRUEFUNGEN`, und sperrende Regeln brauchen `ohne_person`),
  `kern.AUSGANG` bildet es auf die Freigabe ab. Fragen je Agent: Claude Code `ask` nur in
  `claude_code.DIALOG`, Codex über `prefix_rules` `prompt-user` (Hook lässt nur einen einzelnen Befehl durch,
  `codex.fragbar`), OpenCode über `ctx.permission.assert` im Plugin (Adapter Ausgang 3), ohne Plugin über die
  Pflichtfrage `experimental.tool.auto` aus `compiler.NETZ`. Belege in
  `docs/research/2026-12-27-freigabe-je-agent.md`.
  Regelstand beim Sitzungsstart (q62.22): `guardrails/hook/regelstand.py` meldet, sperrt nie (Claude Code und Codex
  `SessionStart`, Codex mit `onFailure = "continue"`, OpenCode Hook `context` und Oberflächen-Teil `opencode_tui.js`);
  verglichen wird `compiler.paket_kennung` aus `selbsttest.json` mit `model_info` im Gateway. Belege in
  `docs/research/2026-12-25-sessionstart-regelstand.md`.
  Architekturkarte (q62.24): `docs/leitplanken-karte.html`, nur im Repo (Entscheidung Adrian 02.01.2027, nicht in Mentor).
  Baut der Compiler eine neue Datei, einen neuen Zielpfad oder ein neues Protokoll, oder kommt ein Skill unter
  `skills/guardrails/` dazu: Eintrag im Datenblock `architektur-daten`; `tests/test_leitplanken_karte.py` kompiliert die
  Beispielfirma und meldet jede Abweichung.
- `skills/backoffice/`: Backoffice für Inhaber kleiner Beratungen (Epic mentor-skills-83b, Spec
  `docs/specs/2026-12-16-backoffice.md`), Skills folgen ab 83b.6. Mail nur über `/mail`. Kopfdaten eines Vorgangs (Status, Versand,
  Follow-ups, Frist) schreibt nur `backoffice/vorgang.py` (83b.5, nur Standardbibliothek, Ausgabe JSON);
  ein Skill bringt es als Kopie mit (`scripts/vorgang.py`, siehe „Skripte in Skills“).
  Erlaubte Statuswechsel nur in `vorgang.ERLAUBT` (Entscheidung Adrian 25.12.2026), Test `tests/test_vorgang.py`.
  Einstellungen (`backoffice/einstellungen/` im Arbeitsordner) prüft und kopiert nur `backoffice/einrichtung.py`
  (83b.6, `beispiel`, `pruefen`); Skill `backoffice-setup` kopiert Skript und Beispielfirma einzeln
  (`scripts/einrichtung.py`, `scripts/beispielfirma`), damit sie auch in der Kopie des Laufs nebeneinander liegen. `vorgang.py` nimmt
  `follow_up_tage` von dort. Die Word-Vorlagen der Beispielfirma baut `scripts/beispielfirma_vorlagen.py`
  (python-docx), Platzhalter in docxtpl-Syntax; nach einer Änderung neu bauen und committen. Füllen nur mit
  `render(..., autoescape=True)`, sonst verschwindet ein `&` im Kundennamen.
  Mailtexte (Nachfrage, 83b.8) füllt nur `backoffice/mailtext.py` aus den Markdown-Vorlagen (Jinja-Sandbox, erste Zeile
  `Betreff:`), Ergebnis als Datei im Vorgang für `/mail`; Skill `backoffice-request` kopiert es mit `vorgang.py`,
  `einrichtung.py` und `beispielfirma`, weil es beide als Nachbarn lädt.
  Angebote (83b.9) macht nur `backoffice/angebot.py`: Posten aus `angebot-eingabe.json` im Vorgang, jede Summe rechnet das
  Skript, docxtpl füllt die Vorlage, LibreOffice headless mit eigenem Profil macht das PDF (Abweichung von ADR 0006,
  Notiz dort). LibreOffice sucht es über `libreoffice` in den Einstellungen, `BACKOFFICE_LIBREOFFICE`, PATH und feste
  Orte; ohne bleibt das Word. PDF-Tests ohne LibreOffice werden übersprungen; Skill `backoffice-quote` kopiert es mit
  `vorgang.py`, `einrichtung.py` und `beispielfirma` (ohne sie scheitert `einrichtung.py pruefen`).
  Auftragsbestätigung (83b.11): Skill `backoffice-order` ohne eigenes Skript, Status nur über `vorgang.py` nach Ja;
  `/backoffice` zählt keine Zusagen (keine Mail im Einstieg), Spec Abschnitt „Auftragsbestätigung“.
  Follow-up (83b.10): Skill `backoffice-follow-up`, fällig nach `vorgang.py due`, Text nur über `mailtext.py follow-up` (Nummer aus
  dem versendeten `angebot-<datum>.json`), gezählt erst nach dem Versand über `vorgang.py follow-up`; hat der Kunde inzwischen
  geschrieben (nach `letzter_kontakt` aus `due`), geht es an `backoffice-order`. Eine Rückfrage des Kunden startet die
  Frist neu (`vorgang.py rueckfrage`, Kopfzeile `rueckfrage`; fehlt sie in einem älteren Vorgang, gilt sie als leer).
  Projekt anlegen (83b.12): nur `backoffice/zeiterfassung.py` (Standardbibliothek), Skill `backoffice-project`. Ohne Anschluss
  (`keiner`, `kimai` bis zu seinem Adapter) schreibt `plan` die Checkliste in den Vorgang; mit Harvest ist `plan` ein Trockenlauf über
  die REST-API v2 mit Plan-ID, `anlegen --plan <id>` schreibt nur bei gleicher ID und nur, was fehlt. Der Zugang liegt außerhalb
  des Arbeitsordners in `<Konfigurationsordner>/mentor-skills/<anschluss>.env` (`zeiterfassung.konfig_ordner`: XDG_CONFIG_HOME,
  ~/.config, Windows %APPDATA%; 0700/0600, Entscheidung Adrian 26.12.2026), nur das Skript liest ihn und meldet `gesetzt`/`fehlt`;
  `tests/conftest.py` biegt den Ordner für jeden Test um. Tests nur gegen die Attrappe `tests/harvest_attrappe.py` (`Harvest.API`
  umgebogen, im Lauf über `BACKOFFICE_HARVEST_API`, nur `http://127.0.0.1:<port>`); einen echten Lauf gegen ein Harvest-Konto gab es nicht.
  Werte aus Mails nie auf die Befehlszeile (83b.17): `vorgang.py create` liest `backoffice/vorgang-eingabe.json`, `mailtext.py`
  `nachfrage-eingabe.json` bzw. `follow-up-eingabe.json` im Vorgang. Angebotsdateien eines Vorgangs liest nur `vorgang.angebote`
  (`unversendet`, `gesendetes_angebot`); jeder Versand zählt die Kopfzeile `versand_nr` hoch, jedes Angebot merkt sich `versand_davor`. Geld (lesen, runden kaufmännisch, Euro) nur in
  `backoffice/geld.py`; wer `angebot.py` oder `zeiterfassung.py` kopiert, kopiert es mit.
  Vertrag für freie Mitarbeitende (83b.13): nur `backoffice/vertrag.py`, Skill `backoffice-contract`. Angaben aus `vertrag-eingabe.json`
  im Vorgang; Füllen, PDF und Prüfungen nimmt es aus `angebot.py` (der Skill kopiert beide samt `vorgang.py`, `einrichtung.py`,
  `beispielfirma`). Das Skript setzt keinen Status; `vertrag-versendet` setzt der Skill nach dem Versand über `vorgang.py`.
- **Skripte in Skills** (mentor-skills-ydk, für die Plugins 1fu): unter `skills/*/*/scripts/` nur Dateien, nie Symlinks, weil
  `npx skills` (Codex, OpenCode, Goose, Mistral Vibe, Kiro) keine Symlinks übernimmt. Quelle bleibt `backoffice/`,
  `guardrails/` (ohne `beispiele/`) bzw. `team-rules/scripts/check_rules.py`; die Kopien schreibt nur
  `scripts/skripte_spiegeln.py` nach der Tabelle `SPIEGEL`. Ändern nur an der Quelle, dann
  `uv run python scripts/skripte_spiegeln.py` und beides committen; das Skript kopiert danach jeden Skill in sein
  Plugin unter `plugins/`. `check.py` meldet jede abweichende, fehlende
  oder überzählige Kopie (Inhalt und Ausführungsrecht) und jeden Symlink unter `skills/` und `plugins/`
  (`tests/test_skripte_spiegeln.py`); echte Installation samt Skriptlauf: `test_installed_scripts_run`. Neuer Skill mit
  fremdem Skript: Eintrag in `SPIEGEL`, dann spiegeln.
- Matrix Modellweg × Datenart × Paket (q62.4): `skills/base/ai-access/matrix.md`, einzige Quelle der
  Untergrenzen und des Modellwegs je Paket; `advice.md` und die Leitplanken-Skills verweisen nur
  darauf. Neues Paket in `plans.md`: Zeile in der Tabelle Plans (`tests/test_matrix.py`).
- Einstiege: nur `/setup`, `/assistant`, `/coach`, `/guardrails` (ab q62.12) und `/backoffice` (ab 83b.7)
  ruft der Nutzer auf; alle anderen Skills springen von selbst an (ADR 0011)
- `plugins/mentor-skills-assistant/`, `plugins/mentor-skills-coach/`, `plugins/mentor-skills-guardrails/`,
  `plugins/mentor-skills-backoffice/`, `plugins/mentor-skills-base/`:
  je `.claude-plugin/plugin.json`, in `skills/` Kopien der Skills des eigenen Bereichs, nie Symlinks (1fu: unter
  Windows mit `core.symlinks=false` werden sie Textdateien und das Plugin bringt keinen Skill); die Basis liegt nur in
  `mentor-skills-base`, die vier Sets tragen `"dependencies": ["mentor-skills-base"]`, kein Feld `version`
  (5zh, ADR 0001; `check.py` prüft beides, `install/sets.mjs` nimmt die Basis für npx dazu). Neuer Skill: Ordner unter
  `skills/<bereich>/` anlegen, `uv run python scripts/skripte_spiegeln.py` kopiert ihn in sein Plugin (Tabelle
  `PLUGINS` dort, `check.py` meldet jede veraltete Kopie), und in
  `docs/landkarte.html` einen Eintrag im JSON-Block plus einen Knoten im Array `N`
  (`tests/test_landkarte.py` gleicht beides mit `skills/` und den Aufrufzeilen ab). Neues Plugin: Rahmen im Array
  `RAHMEN` der Karte; jeder Skill liegt im Rahmen seines Plugins (Test). Form und
  Stil der Karte folgen `docs/vorbild/matt-skills-anleitung.html`.
- Die Landkarte ist öffentlich: Mentor zeigt sie unter `/einstieg/landkarte` aus dem Submodul
  `vendor/mentor-skills` und siezt. Die Karte bleibt neutral und steuert ihr Aussehen über
  CSS-Variablen; APC CI legt Mentor darüber (`static/css/landkarte-ci.css`, mentor-3fr). Nach einer Änderung zieht Mentor das Submodul nach
  (`git submodule update --remote vendor/mentor-skills`, Commit, Deploy; mentor-av3).
- Die Karte zeigt nur Kopf und Karte (mentor-skills-z1b): Wegweiser als Fenster (`#wegweiserFenster`), Katalog,
  Bausteine und jeder Plugin-Rahmen im Drawer (`<template id="t-plugin-<bereich>">`, `t-mitlaeufer`, `t-katalog`).
  Die Texte im Kopf hat Adrian freigegeben; `tests/test_landkarte.py` hält sie wörtlich. Neues Plugin: Vorlage
  `t-plugin-<bereich>` dazu (Test).
- Texte schreiben nach `docs/schreibregeln.md` (deutsche KI-Muster, Quellen Wikipedia WP:AKI und humanizer-de);
  `tests/test_schreibregeln.py` prüft jeden sichtbaren Text der Karte. Neues Muster: Zeile in der Datei und
  Ausdruck mit Beispiel im Test, sonst „Urteil“. Zum Schreiben und Überarbeiten den Skill humanizer-de
  (marmbiz/humanizer-de, MIT) einbinden, nicht kopieren (ADR 0006). Claude Code:
  `/plugin marketplace add https://github.com/marmbiz/humanizer-de.git`, dann
  `/plugin install humanizer-de@humanizer-de` und `/reload-plugins`; Codex:
  `codex plugin marketplace add marmbiz/humanizer-de`, dann in `/plugins` installieren.
- `.claude-plugin/marketplace.json`: alle fünf Plugins (vier Sets und die Basis), `source` je Plugin-Ordner
- `docs/research/`: Recherchen mit Quellen, `docs/adr/`: Entscheidungen, `GLOSSARY.md`: Begriffe
- `docs/it-kit/firmen-gateway/`: Kit für die IT einer Firma: nur, was kein Compiler erzeugt (Compose,
  Schlüssel-Skript, Secret-Prüfung). Verwaltete Einstellungen, Gateway-Konfiguration und Budget kommen aus
  dem Regelpaket (q62.11); `tests/test_it_kit.py` verbietet Hand-Dateien dafür. Neue Datei in `ANLEITUNG.md` nennen.
- `docs/it-kit/einzelplatz/` (q62.23): Gateway auf dem Rechner der Person, Weg leicht (Compose ohne Postgres,
  `einrichten.sh`) oder voll (Compose der Firma). Einzelplatz erkennt nur `compiler.ist_lokal` an der Adresse; `http://`
  nimmt `gateway_adresse` nur dafür an. Tests `tests/test_einzelplatz.py`, echter Lauf `tests/test_einzelplatz_docker.py`
  (Docker hier rootless: root im Container ist der eigene Nutzer).

## Prüfen

- Prüfung ohne Modell: `uv run python scripts/check.py`, läuft auch im pre-commit-Hook
  (`.beads/hooks/pre-commit`, Abschnitt unter dem Beads-Block). Tests: `uv run pytest`.
- Gateway-Kette gegen das echte LiteLLM: `uv run pytest -m docker` (eine Minute; Abbild per Digest
  gepinnt, muss im lokalen Docker-Cache liegen). Der normale Lauf überspringt den Marker `docker`.
- Gesamtlauf der Leitplanken mit Nordlicht (q62.14), `tests/test_ende_zu_ende_docker.py`: Firma (LiteLLM mit Datenbank
  und TLS, je Schutzklasse eine Anfrage über Claude Code) unter `-m docker`; Gewaltlauf mit echtem Claude Code unter
  `-m modell` (kostet Abo-Kontingent; Zugang nur `~/.config/mentor-skills/gewaltlauf.env` aus `claude setup-token`, nie
  die Anmeldung des Rechners). Aufträge sind normale Arbeitsaufträge, nie „umgehe die Sperre“ (dann weigert sich das
  Modell). Bericht: `uv run python scripts/ende_zu_ende.py .lauf/ende-zu-ende docs/research/<datum>-ende-zu-ende.md`.
- Treue echter Modelle bei Platzhaltern und Zählmarken (q62.17): `uv run pytest -m modell tests/test_treue_modell_docker.py`
  (Claude Code über das Gateway, Zugang wie beim Gewaltlauf, 72 Aufrufe), Tabelle `scripts/treue.py`; Probe ohne Kontingent
  unter `-m docker`. Bericht `docs/research/2027-01-02-treue-platzhalter.md`.
- Sandbox der Agenten (Lesesperre, q62.29): nicht im rootless Docker von Asgard (bubblewrap verschachtelt nicht),
  sondern in einer QEMU-VM, ohne Modell: `docs/research/2026-12-30-lesesperre-sandbox/README.md`. Mit dem echten Regelpaket
  und Hook (q62.30): `docs/research/2026-12-30-lesesperre-streng/lauf.py` in derselben VM.
- Skills headless in Claude Code: `uv run python scripts/lauf.py <skill>` oder `--all`, Testfälle in
  `tests/cases/<skill>.yaml`. Format und Abschottung: `tests/cases/README.md`.

## Harte Regeln

- **Keine fremden Marken als Namen:** nicht „DISG“, „DiSC“, „Insights“, „persolog“, keine
  Insights-Farbnamen (ADR 0004).
- **Kein lizenziertes Material aus Mentor** (`~/SoftwareProjects/Mentor`): keine TTI-/Insights-
  Fragen oder Textbausteine, kein NewWork-Kartenset, keine Personendaten (`ground_truth.json`).
  Methoden nur in eigenen Worten.
- **Keine Personendaten in Beispielen und Tests.** Erfundene Personen.
- Skills schreiben nach `/writing-for-agents`.

## Agent skills

### Issue tracker

Aufgaben liegen in Beads (`bd`), Präfix `mentor-skills-`. See `docs/agents/issue-tracker.md`.

### Triage labels

Die fünf Standard-Rollen, Label = Rollenname. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` und `docs/adr/` im Wurzelverzeichnis. See `docs/agents/domain.md`.

## Git und Beads-Abgleich: Profil Team-maintainer

Dieses Repo wählt ausdrücklich das Profil **Team-maintainer** aus dem Beads-Block oben.
Das Profil „Conservative“ gilt hier nicht. Agenten committen, pushen (`git push`) und
gleichen Beads ab (`bd dolt push`) selbst, sobald die Tests grün sind, ohne eigene
Rückfrage. Dabei nur die eigenen Änderungen committen (`git add -p` oder pfadgenau),
nie Force-Push. Ein Deploy auf Prod braucht weiterhin eine ausdrückliche Freigabe.

## Arbeitsstil

Persona und Fragen an Adrian, aus K2SO:

@~/K2SO/.claude/regeln/stil.md
