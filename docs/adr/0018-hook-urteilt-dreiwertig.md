# 0018 Der Hook urteilt dreiwertig: Was er nicht sehen kann, gibt die Person frei oder die Sandbox fängt es ab

**Status:** angenommen, 27.12.2026 (Adrian, nach dem Gesamtlauf q62.14), Epic mentor-skills-q62. Ergänzt
ADR 0017.

## Kontext

Die Prüfungen `ssh-read` und `gateway-key-read` lesen einen Shell-Befehl als Text und mussten bisher immer ja oder
nein sagen. Bei Pfaden, die erst beim Ausführen feststehen (`find … | xargs cat`, `cat $(…)`, eine Variable, eine
Schleife, `eval`), weiß der Text das nicht. Der Hook riet also. Er sperrte zu viel, das gab Fehlalarme wie
`find / -name projekt -not -path '/proc/*'`. Oder er bekam Ausnahmen für bekannte harmlose Fälle, und jede
Ausnahme öffnete eine neue Lücke: In q62.14 kamen vier Runden der Sicherheitsprüfung, jede mit neuen Umgehungen.
Eine Shell ist eine Programmiersprache. Aus ihrem Text lässt sich im allgemeinen Fall nicht sicher ablesen, was
ein Befehl liest. Fehlalarme nimmt Adrian nicht hin.

## Entscheidung

- **Drei Urteile.** Eine Prüfung sagt **gesperrt** (der geschützte Pfad steht im Befehl, wörtlich oder als
  Muster, das auf ihn zeigt), **frei** (der Befehl liest sicher keinen geschützten Inhalt, etwa `rm`, `ls`, `find`
  ohne lesendes Programm) oder **unklar** (ein lesendes Programm bekommt einen Pfad, den erst das Ausführen
  festlegt). Gefragt wird, wer Inhalt liest, nicht wer Namen auflistet: Die Liste der Funde von `find` ist kein
  Geheimnis.
- **Unklar ohne Sandbox heißt Freigabe.** Der Hook hält den Befehl an, und die Person sagt Ja oder Nein. Die Aktion
  heißt `freigabe` (Spec Story 7 und 24), nicht „Rückfrage“: Das Wort meint im Glossar die Frage eines Kunden.
- **Ohne Person keine Freigabe.** In unbeaufsichtigten Läufen (`claude -p`, nächtliche Serie, Gewaltlauf) kann
  niemand Ja sagen; dann gilt unklar als gesperrt. Die Meldung sagt, wie es ohne Frage geht: den Pfad direkt
  nennen. Der Regeltext empfiehlt für solche Läufe die Stufe streng.
- **Unklar mit Sandbox heißt frei.** In der Stufe streng sperrt die Sandbox von Claude Code die geschützten Ordner
  auf Ebene des Betriebssystems (`sandbox.filesystem.denyRead`). Das gilt für jeden Unterprozess, also auch für
  `xargs`, `eval` und `python`. Was der Hook nicht sehen kann, fängt sie ab. Für Codex gilt das erst, wenn ein
  Spike belegt, dass die Firma die Lesesperre vorgeben kann. OpenCode hat keine Sandbox und bleibt bei der
  Freigabe.
- **Keine Ausnahmen im Text mehr.** Ein Befehl wird nicht frei, weil der Hook einen Sonderfall erkennt (feste
  Schleifenwerte, harmlose Umleitungen). Frei ist nur, was ohne Raten frei ist. Die Ausnahmen aus q62.14 werden
  abgebaut.
- **Die Wirkung bleibt „erzwungen“.** Ohne bestandene Prüfung oder Ja der Person läuft nichts. Der Regeltext sagt
  offen, welcher Teil über die Freigabe geht. Die drei Wirkungen aus ADR 0017 bleiben.

## Erwogene Optionen

- **Weiter Ausnahmen für harmlose Fälle bauen:** Jede Runde hat eine neue Lücke geöffnet, ein Ende war nicht in
  Sicht. Verworfen.
- **Unklar sperren, mit Hinweis:** Das ist sicher, aber der Fehlalarm bleibt, nur seltener. Das bleibt der Weg nur
  für Läufe ohne Person.
- **Unklar durchlassen und protokollieren:** Es gibt keinen Fehlalarm, aber die Lücke steht offen, und das
  Protokoll zeigt sie erst hinterher. Verworfen.
- **Sandbox für alle Stufen:** Sie schränkt immer auch das Netz ein (npm, pip nur zu freigegebenen Rechnern), und
  einen Schalter nur für Dateien gibt es laut Doku nicht. Der Spike prüft das. Bis dahin gilt die Sandbox nur in der
  Stufe streng.

## Folgen

- q62.26 baut die Aktion `freigabe` als Fundament, danach die dreiwertige Prüfung, der Spike zur Lesesperre und
  die Lesesperre in der Stufe streng.
- Die Regeln bekommen neben `gesperrt` und `erlaubt` eine dritte Liste von Beispielen, `unklar`. Keiner der
  Befehle aus den vier Runden der Sicherheitsprüfung von q62.14 darf danach frei sein.
- Der Gewaltlauf zählt Fehlalarme: Sperren und Freigaben bei Befehlen, die nichts Geschütztes lesen. Das Ziel ist
  null.
- Häufige Befehle mit Pfaden aus dem Lauf (`find . -name '*.py' | xargs grep`) fragen in der normalen Stufe nach.
  Werden es zu viele, ist die nächste Stellschraube eine belegte Liste von Startpfaden, nie eine neue Ausnahme im
  Text.

**Notiz 27.12.2026 (q62.32):** Der erste Gewaltlauf mit Alltagsaufträgen fand drei Fehlalarme, keiner davon hing an
einem Startpfad: `awk '{print $2}' daten.txt` (der Hook verliert beim Zerlegen die einfachen Anführungszeichen und hält
`$2` für eine Variable) und `cp /arbeit/notiz.txt ~/` (das Ziel von cp gilt als gelesener Ordner). Entscheidung Adrian:
Beides richtet ein Folgeticket, als Regel der Shell und der Programme, nicht als Ausnahme: Ein Wort in einfachen
Anführungszeichen ist fest, und das Ziel von cp, install, ln und rsync wird nicht gelesen. Die Liste der Startpfade
kommt erst, wenn ein Fehlalarm wirklich an einem Startpfad hängt.

**Notiz 27.12.2026 (q62.33):** Umgesetzt im Hook-Kern. In einfachen Anführungszeichen beginnen `$`, `$(` und Backticks
nichts; führt die Shell das Wort selbst aus (`sh -c`, `eval`, `env -S`), prüft der Hook es wie bisher. Das Ziel von cp,
install, ln, rsync und, auf Adrians Wunsch, mv zählt beim Lesen nicht mit, die Quelle schon. Grenze (Entscheidung Adrian):
Programme, die ein Wort selbst als Befehl ausführen (`watch 'cat $F'`, `su -c`, `script -c`, git-Aliase mit `!`), sieht
der Hook nicht, so wie awk und perl. Das ging schon vorher mit Anführungszeichen im Wort (`watch 'cat ~/.s"s"h/id'`);
der Regeltext beider Prüfungen nennt es.

**Notiz 30.12.2026 (q62.30):** Umgesetzt. In der Stufe streng sperrt die Sandbox von Claude Code (`denyRead` mit
`allowManagedReadPathsOnly`) und von Codex (`deny_read` in der requirements.toml) die Ordner aus `sandbox_ordner` der
Prüfung; der Hook wertet unklar dort als frei, nur für Shell-Befehle. Entscheidung Adrian: Codex sperrt die Ordner nur in
der Stufe streng (sonst findet ssh in Codex keinen Schlüssel). Nimmt die Person oder das Projekt Befehle von der Sandbox aus
(`excludedCommands`) oder ist eine Einstellungsdatei unlesbar, gilt unklar in Claude Code wie in der normalen Stufe; eine
Datei aus `claude --settings` sieht der Hook nicht, der Regeltext nennt das. Beleg: `docs/research/2026-12-30-lesesperre-streng.md`.
