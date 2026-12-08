# Anleitung Ende-zu-Ende-Nutzertest

Bead `mentor-skills-9ta`. Stand 08.12.2026. Nachfolger des Probe-Tests aus `mentor-skills-nm6.3`
(Zweig `prototype/check-in`).

**Worum es geht:** Du bist ein neuer Nutzer auf einem neuen Windows-Rechner. Du findest
mentor-skills über die Website, hast noch kein KI-Programm und folgst dem empfohlenen Weg:
Scaleway als Modell-Anbieter, Goose Desktop als Programm. Am Ende stehen `/setup` und zwei
Check-ins. Geprüft wird, ob ein Mensch ohne Hilfe von der Website bis zum zweiten Check-in kommt.

**Die wichtigste Regel:** Du folgst nur dem, was Website, Programme und Skills dir sagen. Diese
Anleitung sagt dir, **wo du anfängst und was du notierst**, nicht, wie die Schritte gehen. Wo du
hängst, ist ein Befund. Notier ihn, such selbst einen Ausweg und schreib dazu, wie du ihn gefunden
hast. Der Agent greift nicht ein.

**Dauer:** rund 90 Minuten. **Kosten:** wenige Cent bei Scaleway.
**Daneben offen haben:** den [Beobachtungsbogen](beobachtungsbogen.md). Nach jedem Teil eintragen.
Für Bildschirmfotos: Windows-Taste + Umschalt + S in der VM, oder am Laptop.

**Für die Coaching-Gespräche:** Erzähl eine erfundene oder harmlose Woche. Keine echten Namen,
keine Gesundheitsthemen. Es ist ein Technik-Test.

---

## Teil 0: An den Testrechner (5 Min.)

Der Testrechner ist ein frisches Windows 11 auf Asgard. Es steht auf dem Willkommensbildschirm,
nichts ist installiert, Edge wurde nie geöffnet.

**Empfohlen: Remotedesktop.** Tastatur, Sonderzeichen und Zwischenablage funktionieren dort richtig.

1. Am Laptop ein Terminal öffnen und diese Zeile ausführen. Das Fenster offen lassen:

       ssh -L 13389:localhost:3389 asgard

2. Remotedesktopverbindung starten (`mstsc`), Computer `localhost:13389`.
3. Benutzer `nutzer`. Das Passwort zeigt dir diese Zeile in einem zweiten Terminal:

       ssh -t asgard "sudo cat /srv/win-test/win-test.env"

**Notlösung: Browser-Ansicht** unter https://win-test.adrianphilipp.de (Anmeldung mit Pocket ID).
Dort vertauscht das Tippen y und z, und Sonderzeichen wie `/`, `-` oder `@` kommen falsch an.
Für Schlüssel, Befehle und `/setup` ist sie deshalb ungeeignet. Nur zum Zuschauen nutzen.

Den Schlüssel von Scaleway legst du in der VM an und kopierst ihn innerhalb der VM. Er verlässt
die VM nicht. Zeig ihn niemandem, auch nicht dem Agenten.

---

## Teil 1: Die Website (10 Min.)

1. In der VM den Browser öffnen. Den Einrichtungsassistenten von Edge so durchklicken, wie ein
   neuer Nutzer es täte. Notier, was er verlangt (Konto, Daten-Einwilligungen).
2. https://adrianphilipp.de/einstieg öffnen.
3. Die Seite lesen wie jemand, der mentor-skills nicht kennt. Dann die zwei Fragen beantworten:
   - **Was möchten Sie nutzen?** → **Coach** (für den Check-in nötig; „Beides“ geht auch).
   - **Mit welchem KI-Programm arbeiten Sie?** → **Noch keines**.
4. Die angezeigte Anleitung ist ab jetzt deine einzige Quelle. → Bogen, Teil 1.

## Teil 2: Modell-Anbieter Scaleway (15 Min.)

Folge den Scaleway-Schritten der Website. Dazu für den Test:

- Den API-Schlüssel nennst du `mentor-test-9ta`. Bietet Scaleway ein Ablaufdatum an: morgen.
- Bietet Scaleway ein Ausgabenlimit oder eine Kostenwarnung an: auf wenige Euro setzen und im Bogen
  notieren, wo du es gefunden hast. Gibt es keins, auch das notieren.
- Den Schlüssel nach dem Anlegen gleich in Teil 3 verwenden, nicht in eine Datei legen.

→ Bogen, Teil 2.

## Teil 3: Goose Desktop (15 Min.)

Folge den Goose-Schritten der Website: installieren, Telemetrie verneinen, Scaleway als Anbieter,
Schlüssel einfügen, Modell wählen. Die Website nennt zwei Modelle. Nimm das zuerst genannte und
notier, welches es war.

Warnt Windows beim Installieren („Der Computer wurde durch Windows geschützt“ o. ä.), notier den
Wortlaut. → Bogen, Teil 3.

## Teil 4: mentor-skills installieren (15 Min.)

Folge der Website weiter: die Zeilen fürs Terminal. Fehlt dir dafür etwas, besorg es dir so, wie
ein Nutzer es täte (Website lesen, Suchmaschine). Notier jedes Programm, das du dafür zusätzlich
installieren musstest, und woher du wusstest, dass es fehlt. → Bogen, Teil 4.

## Teil 5: `/setup` (15 Min.)

Folge dem Abschnitt „Danach: mentor-skills starten“ der Website: Ordner `mentor` anlegen, Goose
darin öffnen, `/setup` eingeben. Beantworte die Fragen des Setups wie ein normaler Nutzer.
Achte besonders darauf, was es zu Scaleway sagt (Region, Datenschutzvertrag, Training).
→ Bogen, Teil 5.

## Teil 6: Erster und zweiter Check-in (20 Min.)

1. **Ungefragt:** Neuer Chat im Ordner `mentor`. Schreib nur: „Lass uns kurz auf meine Woche
   schauen.“ Startet der Check-in von selbst? Laut Konzept soll er das. Danach den Chat beenden.
2. **Erster Check-in:** Neuer Chat. Schreib: „Lass uns einen Check-in machen.“ (der Satz von der
   Website). Spiel eine erfundene Woche durch. Antworte einmal bewusst vage („lief ganz okay“).
   Bevor er speichert, nennt er einen Ort. Notier ihn.
3. Im Explorer nachsehen: Liegt im Ordner `mentor` ein Unterordner `history` mit einer Datei
   `…-check-in.md`? Liegt sie woanders, notier wo.
4. **Zweiter Check-in:** Neuer Chat, wieder „Lass uns einen Check-in machen.“ Greift er das
   Experiment aus dem ersten Eintrag auf?
5. Probier in einem der Chats auch, `/check-in` einzugeben. Notier, was passiert.

→ Bogen, Teil 6 und 7.

## Teil 7: Aufräumen (5 Min.)

1. **Scaleway:** den Schlüssel `mentor-test-9ta` löschen. Danach ist er in Goose wertlos.
   Der Agent fragt dich am Ende, ob das erledigt ist.
2. Den Ordner `mentor` in der VM nicht löschen. Der Agent sieht sich die Einträge an, bevor die VM
   ausgeht. Danach verschwindet beim nächsten Start alles.
3. Remotedesktop schließen, das Terminal mit dem Tunnel beenden.
4. Bogen ausgefüllt in die Auswertung mitbringen.

## Was du nicht tun musst

- Nichts an den Skills ändern, keine Konfigurationsdatei von Hand bearbeiten,
  außer die Website verlangt es. Dann ist das ein Befund.
- Den Agenten nicht um Hilfe fragen. Hängst du endgültig: abbrechen, den Punkt notieren, fertig.

## Bekannte Grenzen dieses Tests

- Der Test prüft Windows 11, nicht macOS.
- Den Weg über Claude Code geht der Agent danach selbst als Vergleichslauf.
- Ab dem 26.12.2026 lädt die VM Windows-Updates nach; ein Test danach dauert länger.
