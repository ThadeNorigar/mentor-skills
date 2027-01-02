# Schreibregeln gegen KI-Muster

Gilt für jeden deutschen Text, den Menschen auf der Landkarte lesen (`docs/landkarte.html`:
Kopf, Knoten, Drawer, Wegweiser, Katalog) und auf der Architekturkarte der Leitplanken
(`docs/leitplanken-karte.html`), und als Maßstab für weitere öffentliche Texte des
Skillsets. Entschieden von Adrian am 26.12.2026 (mentor-skills-z1b).

Ein Muster allein beweist nichts. Wer viele davon in einem Text findet, liest meist eine
Maschine. Das Ziel ist ein Satz, den eine Führungskraft beim ersten Lesen versteht und der sagt,
was passiert, wer handelt und was davon zu halten ist.

## Muster

Die Spalte Prüfung nennt den Schlüssel in `tests/test_schreibregeln.py`. Der Test liest jeden
sichtbaren Text der Karte und meldet jeden Treffer. „Urteil“ heißt: Kein Ausdruck findet das
zuverlässig, beim Schreiben und in der Abnahme darauf achten.

| Muster | Woran Sie es erkennen | Besser | Prüfung |
|---|---|---|---|
| Überhöhte Bedeutung | „spielt eine zentrale Rolle“, „von großer Bedeutung“, „Meilenstein“, „unverzichtbar“ | sagen, was die Sache bewirkt | `test:bedeutung` |
| Werbewörter | nahtlos, ganzheitlich, innovativ, einzigartig, maßgeschneidert, spannend | das Merkmal selbst nennen | `test:werbewoerter` |
| „Nicht nur …, sondern auch“ | ein Gegensatz, den niemand behauptet hat | beides als einfache Aussage | `test:nicht_nur_sondern` |
| Füllwort am Satzanfang | „Darüber hinaus“, „Zudem“, „Ferner“, „Des Weiteren“ | neuer Satz ohne Brücke oder „und“ | `test:satzanfang` |
| Ankündigung | „Hier finden Sie“, „Im Folgenden“, „Schauen wir uns an“ | gleich den Inhalt bringen | `test:ankuendigung` |
| „Dient als“, „fungiert als“ | Umweg um das Verb „ist“ oder um das, was etwas tut | „ist“ oder das Verb der Handlung | `test:dient_als` |
| Nominalstil | Maßnahmen, Aspekte, Lösungen, Sicherstellung, Durchführung | ein Verb und wer handelt | `test:nominalstil` (Wortliste), sonst Urteil |
| Spruch als Schluss | ein Merksatz am Ende, „X ist die Währung des Y“ | mit der letzten Tatsache enden | `test:spruch` (Wortliste), sonst Urteil |
| Gedankenstrich als Bindeglied | „ – “ oder „—“ zwischen zwei Satzteilen | Punkt, Komma oder Doppelpunkt | `test:gedankenstrich` |
| Doppelpunkt-Titel in Serie | „Weiche: wofür gerade?“, „Ehrlich: …“ | der Titel als einfache Wortgruppe | `test:doppelpunkt_titel` (nur Titel) |
| Chat-Reste | „Ich hoffe, das hilft“, „Gute Frage“, „Zögern Sie nicht“ | streichen | `test:chat_reste` |
| Gestelzte Formeln | „ohne Ihr Ja“, „nach Ihrem Ja“, „ein Ja je Versand“ | „wenn Sie es freigegeben haben“, „nach Ihrer Freigabe“ | `test:ihr_ja` |
| Meta-Kommentar | „Es ist wichtig zu …“, „Zu beachten ist“ | die Sache selbst sagen | `test:meta_kommentar` |
| Angehängte Deutung | „…, was seine Stärke unterstreicht“ | Tatsache stehen lassen, Wertung weg | `test:analyse_anhang` |
| Kunstwörter und Eigenbezeichnungen | ein Wort, das nur im Projekt so heißt: „Spiegel“, „Weiche“, „Fremd-Skill“, „Modellweg“, „KI-Paket“, „Datenübergang“, „Mit KI reden“ | das sagen, was passiert: „widerspricht“, „Frage“, „Skill von Anthropic“, „Besser fragen“ | `test:kunstwoerter` (Wortliste), sonst Urteil |
| Doppeldeutige Kurzformen | eine knappe Beschriftung, die man auch anders lesen kann: Pille „Erstes Mal“ | sagen, was man tun will: „Einrichten“ | `test:doppeldeutig` (Wortliste), sonst Urteil |
| Dreierketten als Stilmittel | drei Adjektive oder drei Satzteile, nur weil drei gut klingt | so viele, wie es wirklich gibt | Urteil |

Der Maßstab für jedes Wort: Würde ein erwachsener Mensch das im Büro so sagen? Fachbegriffe, die
Führungskräfte kennen (Kanban-Board, Gateway, Check-in), dürfen stehen. Ein Wort, das ein Glossar
erst erklären muss, gehört nicht auf die Karte, auch wenn es im Repository so heißt; die technischen
Namen der Skills (pushback, talk-to-ai, /coach) bleiben. Kurze Beschriftungen (Pillen, Kanten,
Knoten) lesen Sie zusätzlich laut und prüfen, ob sie eine zweite, peinliche Bedeutung haben
(Adrian, 26.12.2026, mentor-skills-u2y).

Eine aufgezählte Tatsache ist keine Dreierkette: Hat der Datenschutz drei Übergänge, stehen dort
drei. Dasselbe gilt für eine echte Spanne („von der Anfrage bis zum Vertrag“).

## Werkzeug zum Schreiben und Überarbeiten

Zum Überarbeiten längerer Texte gibt es den Skill humanizer-de (siehe `CLAUDE.md`). Er wird
eingebunden, nicht kopiert (ADR 0006). Dieser Test bleibt die Prüfung für die Karte; was
humanizer-de vorschlägt, gilt erst, wenn der Test grün ist und die Fakten stimmen.

## Quellen

- Wikipedia, „Wikipedia:Anzeichen für KI-generierte Inhalte“ (Kürzel WP:AKI),
  https://de.wikipedia.org/wiki/Wikipedia:Anzeichen_f%C3%BCr_KI-generierte_Inhalte, Lizenz
  CC BY-SA 4.0. Nur als Quelle der Muster genutzt, die Formulierungen hier sind eigene.
- marmbiz/humanizer-de, Musterkatalog des Skills, https://github.com/marmbiz/humanizer-de,
  Lizenz MIT.
