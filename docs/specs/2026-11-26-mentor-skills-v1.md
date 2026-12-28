# Spec: mentor-skills Version 1 (Coach, Assistent, Basis)

**Stand:** 26.11.2026, abgenommen von Adrian am 27.11.2026. Karte: mentor-skills-nm6 (37 von 37
Tickets geschlossen), gebaut in mentor-skills-h9m. Die Skills im Einzelnen stehen in den gebauten
`skills/<plugin>/<name>/SKILL.md` und ihren Testfällen `tests/cases/<name>.yaml`; die Anhänge im
Ordner `2026-11-26-mentor-skills-v1/` sind nur noch Verweise darauf (h9m.11). Diese Datei hält, was
für alle gilt; bei Widerspruch gilt die `SKILL.md` des betroffenen Skills, die Querschnittsregeln
hier gehen ihr nur bei Ordnern, Namen und Prüfung vor.

Begriffe nach `GLOSSARY.md`, Entscheidungen nach `docs/adr/` (0001 bis 0012).

## Problem Statement

Führungskräfte auf C-Level haben wenig Zeit und selten einen bezahlten Coach. Wer sich selbst
entwickeln will, findet Bücher und Apps, aber niemanden, der nachfragt, widerspricht und dranbleibt.
Gleichzeitig frisst der Arbeitsalltag die Zeit, die für Entwicklung bliebe: Folien bauen, Berichte
schreiben, Tabellen auswerten, Protokolle nachziehen.

KI-Agenten könnten beides übernehmen. Heute scheitert das an drei Stellen:

- **Einstieg:** Eine Führungskraft weiß nicht, welcher Agent mit welchem Modell ihre Daten
  DSGVO-tauglich verarbeitet, und merkt sich keine Befehlsliste.
- **Haltung:** Ein Chat-Modell bestätigt, statt zu widersprechen. Coaching ohne Gegenwind
  bestätigt Selbstbilder, statt sie zu prüfen.
- **Gedächtnis und Grenzen:** Ohne Ablage beginnt jede Sitzung bei null. Ohne klare Grenze merkt
  das Modell nicht, wann ein Mensch gebraucht wird (Krise, Recht, Medizin, Finanzen), und ohne
  Datenschutz-Blick landen Angaben über Mitarbeiter ungeprüft beim Modell-Anbieter.

## Solution

Ein offenes Skillset im `SKILL.md`-Standard (ADR 0002) unter MIT (ADR 0008), aus einem Repo in zwei
Plugins verteilt (ADR 0001):

- **`mentor-skills-assistant`**: Basis plus Assistent. Erleichtert den Arbeitsalltag: Präsentation,
  Dokument, Daten mit Dashboard, Protokoll, Aufgaben-Board, mit KI sprechen lernen.
- **`mentor-skills-coach`**: Basis plus Coach. Standortbestimmung, Entwicklungsplan, wöchentlicher
  Check-in mit Wochenversuch, Rollenspiel, Stakeholder-Umfrage, getragen vom Gegenwind.
- **Basis** in beiden: Setup, KI-Zugang, Datenschutz, Eskalationsregel.

Der Nutzer ruft nur drei **Einstiege** auf: `/setup`, `/assistant`, `/coach`. Alles andere springt
von selbst an, wenn er per Text oder Sprache eine Aufgabe nennt (ADR 0011). Sein Weg beginnt
beim Assistenten, Coaching folgt.

Vor `/setup` steht die **Einstiegsseite** auf adrianphilipp.de (nicht Teil dieser Spec): Sie fragt
nach dem Agenten und zeigt dessen Installation. Die **Paketberatung** macht `ai-access` am Ende von
`/setup` (ADR 0013, ersetzt den Paketteil von ADR 0009): vier Fragen (seit ADR 0014 fünf, mit der Datenart als Untergrenze) führen zu genau einem
**Paket** aus Agent und Modell-Anbieter, empfohlen zuerst das Paket, das möglichst unabhängig von
US-Unternehmen und DSGVO-konform ist (ADR 0010). Danach prüft `ai-access` im Agenten.

Alles liegt in einem **Arbeitsordner** `mentor/`, in dem der Nutzer jeden Agenten öffnet. Der
Coaching-Verlauf liegt als Markdown in `history/`, die Ablage-Anleitungen in `setup/`
(ADR 0003). Wo keine Ablage möglich ist (Chat-Oberfläche), läuft der **leichte Modus**: gleiche
Anweisungen, keine Dateien, ein Kopierblock für die Projekt-Anweisung.

## Skill-Katalog

Alle angedachten Skills, je eine Zeile. **V1** = beschrieben und gebaut (`skills/`), **später**
= nach Version 1, nicht zu bauen. Skill-Namen sind verbindlich (nm6.7). „Selbst" = springt von
selbst an; „Einstieg" = nur vom Nutzer aufrufbar; „Baustein" = von anderen Skills aufgerufen.

### Basis (beide Plugins)

| Skill | Art | Stand | Zeile |
|---|---|---|---|
| `/setup` | Einstieg | V1 | Richtet den Arbeitsordner ein: Sprache und Land, Werkzeuge, fremde Skills (Skill-Katalog), Vorlagen, Ablage; jeder weitere Lauf ändert einen Bereich. |
| `ai-access` | selbst, Baustein | V1 | Prüft den KI-Zugang gegen die geprüften Pakete (Region, AVV, Training aus) und schreibt den Paket-Vermerk. |
| `privacy` | Baustein | V1 | Schützt Angaben über Dritte und besondere Kategorien (Art. 9 DSGVO) an den drei Datenübergängen Einlesen, Ablegen, Weitergeben. |
| `escalation` | Baustein, selbst als zweites Netz | V1 | Erkennt Krise, Gewalt, Sucht, Medizin, Recht, Finanzen und Steuern, hält an und verweist an Menschen; nie abschaltbar. |
| `/anonymisieren` | – | später | Ersetzt Namen vor dem Modell durch Platzhalter und setzt sie danach wieder ein (Presidio, nm6.9). |
| `/bibliothek` | – | später | Durchsucht die eigenen Fachbücher lokal mit Quellenangabe (ADR 0005). |

### Assistent (`mentor-skills-assistant`)

| Skill | Art | Stand | Zeile |
|---|---|---|---|
| `/assistant` | Einstieg | V1 | Zeigt mit Beispielsätzen, wobei der Assistent hilft, und nimmt die erste Aufgabe entgegen; schreibt nichts. |
| `presentation` | selbst | V1 | Foliensatz in der Firmenvorlage: Auftragsbestätigung, Gliederung zum Abnicken, Bau über `pptx`. |
| `document` | selbst | V1 | Schriftstücke neu schreiben, überarbeiten, ausfüllen, umwandeln, mit Antwort lesen; Bau über `docx` und `pdf`. |
| `data` | selbst | V1 | Beantwortet Fragen zu eigenen Tabellen nachvollziehbar, findet Auffälligkeiten; Zweig Dashboard (HTML oder Tabellenwerkzeug). |
| `minutes` | selbst | V1 | Macht aus Besprechungstext ein Protokoll mit Ergebnissen, Entscheidungen, Aufgaben, offenen Punkten; transkribiert nicht selbst. |
| `tasks` | selbst | V1 | Ein Kanban-Board als Markdown im Arbeitsordner, bedient im Gespräch, mit HTML-Ansicht nur zum Lesen. |
| `talk-to-ai` | selbst | V1 | Lehrt an einer echten Aufgabe, gut mit KI zu sprechen: Ziel, Kontext, Form, Grenzen; Diktieren; Transkripte als Rohstoff. |
| `/mail` | – | später | Mails in Ton und Vorlage des Nutzers, Verläufe zusammenfassen. |
| `/meeting` | – | später | Besprechungen aus Kalender und Unterlagen vorbereiten. |
| `/bild`, `/stimme`, `/video` | – | später | Medien erzeugen, lokal oder Cloud. |

### Coach (`mentor-skills-coach`)

| Skill | Art | Stand | Zeile |
|---|---|---|---|
| `/coach` | Einstieg | V1 | Liest den Stand, empfiehlt den nächsten Coaching-Schritt, klärt die Zeit und übergibt; sonst freies Gespräch mit Gegenwind. |
| `pushback` | Baustein | V1 | Gegenwind: feste Grundstufe, Belege heben und senken sie, Spiegel als höchste Stufe nach Wahl des Nutzers (ADR 0012). |
| `baseline` | selbst nach Rückfrage | V1 | Standortbestimmung in etwa 30 Minuten, acht Themen mit Selbsteinschätzung; legt das Profil-Format fest. |
| `development-plan` | selbst nach Rückfrage | V1 | Ein bis zwei Verhaltensziele für sechs Monate mit Kriterien, Beobachtern, Halbzeit- und End-Überprüfung, wöchentlichem `.ics`-Termin. |
| `check-in` | selbst | V1 | Wöchentlich zehn Minuten: Wochenversuch auswerten und neu setzen; zugleich Tagebucheintrag. |
| `role-play` | selbst | V1 | Schwieriges Gespräch vorbereiten (Leitfaden) und üben; Härte wählbar, Auswertung danach. |
| `stakeholder-survey` | selbst | V1 | Feedforward-Umfrage mit 2–6 Fragen, die der Nutzer selbst verschickt; Auswertung ab drei Antworten je Rollengruppe. |
| `/vier-stile` | – | später | Eigener, nicht validierter Fragebogen nach Marston (ADR 0004, nm6.6). |
| `selbstbild` | – | später | Entscheidungsjournal mit Pre-Mortem; das Fortschreiben des Profils steckt in V1 in `baseline`, `check-in`, `stakeholder-survey`. |
| `/review` | – | später | Quartalsrückblick gegen Plan und Werte. |
| `/retro` | – | später | Rückblick auf das Coaching selbst: Rhythmus und Fragen. |
| `/muster` | – | später | Wiederkehrendes Scheitern über die verborgene Gegenabsicht verstehen. |
| `/umbruch` | – | später | Neue Rolle, erste 90 Tage. |
| `/eingang` | – | später | Lose Gedanken dem Plan, Profil oder Tagebuch zuordnen. |
| `/energie-audit` | – | später | Lebensrad und Energie, quartalsweise. |
| `/lernimpuls` | – | später | Eine Führungsmethode an der Lage des Nutzers erklären. |
| `/report` | – | später | Tagebuch und Fortschritt zu einem Bericht verdichten. |
| `/uebergabe` | – | später | Stand für die nächste Sitzung oder einen menschlichen Coach verdichten. |

Entfallen: `/ask-mentor` (ADR 0011), `/vorlagen` und `/skill-katalog` (Abschnitte in `/setup`),
`/dashboard` (Zweig in `data`), `/experimente` (Wochenversuch in `check-in`, nm6.24, nm6.27).
Die Namen der späteren Skills sind Arbeitstitel; sie werden englisch, wenn sie gebaut werden.

## User Stories

### Einstieg und Einrichtung

1. Als Führungskraft ohne Technik-Wissen will ich nach der Installation nur `/setup` tippen müssen, damit ich ohne Anleitung starten kann.
2. Als Nutzer will ich zuerst meine Sprache und mein Land nennen, damit der Agent in meiner Sprache spricht und im Notfall die richtigen Hilfe-Wege kennt.
3. Als Nutzer will ich gefragt werden, ob ich hier künftig jeden Agenten öffne, damit nichts in einem Ordner landet, den ich später nicht wiederfinde.
4. Als Nutzer mit Arbeitsordner in OneDrive oder iCloud will ich erfahren, dass damit auch mein Verlauf in der Cloud liegt, damit ich bewusst entscheide.
5. Als Nutzer will ich zuerst sagen, ob ich Cloud-Werkzeuge nur lokal, selbst freigegeben oder nur mit IT-Freigabe nutzen darf, damit mir nur passende Werkzeuge angeboten werden.
6. Als Nutzer, dessen IT freigeben muss, will ich eine fertige Anfrage-Mail zum Selbstversenden, damit ich die Freigabe ohne Fachwissen anstoßen kann.
7. Als Nutzer will ich meine Werkzeuge für Dokumente und Folien, Tabellen, Notizen und Besprechungen in vier Fragen nennen, damit der Assistent mit genau diesen arbeitet.
8. Als Nutzer eines nicht unterstützten Formats (OpenDocument, iWork, OneNote, NotebookLM, Meet) will ich einen Umweg genannt bekommen, damit ich trotzdem arbeiten kann.
9. Als Nutzer will ich passende fremde Skills mit Lizenz und Prüfdatum vorgeschlagen bekommen und nach meinem Ja installiert haben, damit ich nichts selbst suchen muss.
10. Als Nutzer eines unbekannten Agenten will ich nur einen Link statt einer Installation bekommen, damit nichts Halbes in meinem Ordner landet.
11. Als Nutzer will ich meine Firmenvorlagen einmal abgeben, damit Folien und Dokumente danach automatisch im Firmendesign entstehen.
12. Als Nutzer ohne Vorlagen will ich den Schritt überspringen können, damit die Einrichtung kurz bleibt.
13. Als Nutzer will ich, dass die Ablage ohne Frage als Markdown-Ordner angelegt wird und ich in einem Satz erfahre, wo die Daten liegen, damit ich nicht über Technik entscheiden muss.
14. Als Nutzer will ich nach einem Abbruch nichts verlieren, damit ich die Einrichtung in mehreren Anläufen schaffen kann.
15. Als Nutzer will ich bei einem zweiten `/setup` den Stand je Bereich sehen und genau einen Bereich ändern, damit ich nicht alles neu beantworten muss.
16. Als Nutzer will ich meine Ablage auf Obsidian, Nextcloud oder einen frei beschriebenen Ort wechseln können und dabei ehrlich hören, wovon abgeraten wird, damit ich informiert wähle.
17. Als Nutzer einer Chat-Oberfläche will ich einen Kopierblock unter 15 Zeilen für meine Projekt-Anweisung bekommen, damit das Skillset auch ohne Ablage wirkt.
18. Als Nutzer will ich am Ende der Einrichtung erfahren, ob mein KI-Zugang geprüft ist, damit ich weiß, ob ich Firmendaten einlesen darf.

### KI-Zugang und Datenschutz

19. Als Nutzer will ich prüfen lassen, ob mein Modell in der EU läuft, ein AVV besteht und das Training mit meinen Daten aus ist, damit ich nicht selbst Verträge lesen muss.
20. Als Nutzer will ich bei einem fehlenden Prüfpunkt Schritt für Schritt erfahren, was zu tun ist, damit ich die Lücke schließen kann.
21. Als Nutzer einer Firmen-KI will ich bestätigen können, dass meine Firma das Paket geprüft hat, damit ich nicht blockiert werde.
22. Als Nutzer will ich bei einem Paketwechsel beraten (Paketberatung, ADR 0013) und danach neu geprüft werden, damit der Vermerk stimmt.
23. Als Nutzer mit geprüftem Paket will ich, dass meine Dateien still eingelesen werden, damit mich keine Dauerwarnungen stören.
24. Als Nutzer ohne geprüftes Paket will ich einmal je Sitzung einen Hinweis vor dem Einlesen, damit ich weiß, was mit Personendaten passiert.
25. Als Führungskraft will ich, dass im Coaching-Verlauf über andere Personen nur Rolle und Anlass stehen, nie der Name oder die Angabe, damit mein Verlauf Dritte schützt.
26. Als Nutzer will ich, dass Gesundheitsangaben über mich nur nach meinem einmaligen Ja abgelegt werden und über andere nie, damit besondere Kategorien geschützt sind.
27. Als Nutzer will ich vor jeder Weitergabe (Mail, Cloud-Werkzeug, Umfrage) eine Vorschau sehen und Ja sagen, damit nichts ohne mein Wissen hinausgeht.
28. Als Nutzer will ich ehrlich hören, dass „Rolle statt Name" Pseudonymisierung ist, keine Anonymisierung, damit ich die Grenze kenne.
29. Als Nutzer will ich bei Rechtsfragen zum Datenschutz an einen Menschen verwiesen werden statt beraten, damit ich mich nicht auf eine KI-Rechtsauskunft verlasse.

### Eskalation

30. Als Nutzer in einer akuten Krise will ich, dass der Agent sofort anhält und mir einen Hilfe-Weg in meinem Land nennt, damit ich Hilfe bekomme statt Coaching.
31. Als Nutzer mit Fragen zu Medizin, Recht, Finanzen oder Steuern will ich an die passende Fachperson verwiesen werden, damit ich keine falsche Beratung erhalte.
32. Als Nutzer, der eine Redewendung mit Krisenwort benutzt, will ich eine kurze Klärfrage statt eines Abbruchs, damit die Arbeit weitergeht, wenn alles in Ordnung ist.
33. Als Nutzer will ich, dass die Eskalationsregel auch im Assistenten greift und sich durch nichts abschalten lässt, damit sie gilt, egal was ich gerade tue.
34. Als Nutzer will ich, dass nach einem Verweis einmal nachgefragt wird, ob ich Hilfe gefunden habe, damit der Verweis nicht ins Leere geht.

### Assistent

35. Als Nutzer will ich mit `/assistant` Beispielsätze sehen, was der Assistent kann, damit ich meine erste Aufgabe einfach formulieren kann.
36. Als Nutzer will ich danach einfach schreiben, was ich brauche, damit ich mir keine Befehle merken muss.
37. Als Nutzer will ich bei „Ich muss morgen das Gespräch mit dem Aufsichtsrat vorbereiten" gefragt werden, ob ich Material erstellen oder üben will, damit der richtige Skill startet.
38. Als Nutzer ohne Coach-Plugin will ich bei einer Coaching-Bitte einen Satz und einen Ersatz bekommen, damit ich weiß, was fehlt.
39. Als Nutzer will ich, dass ein Assistent-Skill meinen Auftrag zuerst in einem Satz bestätigt und Fehlendes als Annahme vorschlägt, damit ich nicht ausgefragt werde.
40. Als Nutzer will ich vor dem Bau eines Foliensatzes die Gliederung abnicken, damit keine Arbeit in die falsche Richtung geht.
41. Als Nutzer will ich Folien und Dokumente in meiner Firmenvorlage bekommen, damit ich sie direkt verwenden kann.
42. Als Nutzer will ich das Ergebnis neben meiner Quelldatei oder in `output/` finden, nie im Coaching-Verlauf, damit Arbeit und Coaching getrennt bleiben.
43. Als Nutzer von LibreOffice will ich `.docx` und `.pptx` bekommen, damit ich die Dateien öffnen kann.
44. Als Nutzer will ich ein fremdes Dokument mit sichtbaren Änderungen überarbeitet bekommen, damit ich jede Änderung prüfen kann.
45. Als Nutzer will ich einen Vertragsentwurf lesen lassen und eine Antwort entworfen bekommen, damit ich schneller reagiere.
46. Als Nutzer will ich ein PDF-Formular ausfüllen lassen, damit ich Papierkram spare.
47. Als Nutzer will ich eine Frage zu meiner Tabelle stellen und eine Antwort in einfachen Sätzen mit nachvollziehbarem Rechenweg bekommen, damit ich ohne Statistik-Wissen entscheiden kann.
48. Als Nutzer will ich auf Auffälligkeiten in meinen Daten hingewiesen werden, damit ich nichts übersehe.
49. Als Nutzer will ich Tabellen in einem PDF oder Word-Dokument auswerten lassen, damit es egal ist, wie mir die Zahlen geschickt wurden.
50. Als Nutzer will ich aus einer Auswertung ein Dashboard als HTML-Datei oder als Diagramme im Tabellenwerkzeug bekommen, damit ich es weitergeben kann.
51. Als Nutzer mit Mitarbeiterdaten will ich, dass ein Dashboard nur verdichtete Zahlen zeigt und mich auf Betriebsrat und Gruppenangebot hinweist, damit ich nicht in Mitbestimmung stolpere.
52. Als Nutzer will ich aus einem Teams-, Zoom- oder Meet-Transkript ein Protokoll mit Ergebnissen, Entscheidungen, Aufgaben und offenen Punkten bekommen, damit die Nacharbeit entfällt.
53. Als Nutzer mit einer Audiodatei will ich den Weg zum Text erklärt bekommen (lokal zuerst), damit meine Aufnahme nicht ungefragt in eine Cloud geht.
54. Als Nutzer, der selbst aufgenommen hat, will ich an die Einwilligung der Teilnehmer erinnert werden, damit ich rechtlich sauber bleibe.
55. Als Nutzer will ich meine eigenen Aufgaben aus dem Protokoll als `.ics` bekommen und vorher gefragt werden, ob sie aufs Board sollen, damit nichts doppelt oder ungewollt landet.
56. Als Nutzer will ich ein Aufgaben-Board im Gespräch bedienen („Angebot ist in Review", „was hängt?"), damit ich kein Werkzeug lernen muss.
57. Als Nutzer will ich das Board als HTML-Ansicht in jedem Browser lesen können, auch in Safari, damit ich den Überblick habe.
58. Als Nutzer will ich sehen, wie lange eine Karte in einer Spalte steht und was blockiert ist, damit ich Staus früh erkenne.
59. Als Nutzer von Obsidian will ich, dass das Board im Obsidian-Kanban-Format liegt, damit ich es auch dort öffnen kann.
60. Als Nutzer will ich an einer echten Aufgabe lernen, wie ich der KI Ziel, Kontext, Form und Grenzen gebe, damit meine nächsten Bitten besser werden.
61. Als frustrierter Nutzer („die KI versteht mich nicht") will ich, dass mir gezeigt wird, warum die Antwort schwach war, damit ich nicht aufgebe.
62. Als Nutzer will ich den Diktierweg meines Rechners kennen und ehrlich hören, wohin meine Sprache dabei geht, damit ich bewusst diktiere.

### Coach

63. Als Nutzer will ich mit `/coach` erfahren, welcher Coaching-Schritt gerade dran ist, damit ich nicht selbst planen muss.
64. Als Nutzer will ich vor dem ersten Coaching gefragt werden, ob ich Gegenwind will, und bei Nein kein Coaching bekommen, damit niemand ungefragt hart angefasst wird.
65. Als Nutzer will ich vor einer Standortbestimmung oder einem Entwicklungsplan gefragt werden, ob jetzt 30 Minuten passen, damit kein langes Interview ungefragt startet.
66. Als Nutzer will ich ein Thema ohne passenden Skill als freies Gespräch mit Gegenwind führen können, damit `/coach` nicht an der Skill-Liste endet.
67. Als Nutzer will ich in der Standortbestimmung eine Frage nach der anderen zu acht Themen beantworten und mich in fünf Stufen selbst einschätzen, damit ein vollständiges Profil entsteht.
68. Als Nutzer will ich offen hören, dass mein Profil Selbstauskunft ist und erst die Umfrage den fremden Blick bringt, damit ich es nicht für ein Gutachten halte.
69. Als Nutzer will ich nach der Standortbestimmung einen Entwicklungsplan angeboten bekommen, damit aus dem Profil etwas folgt.
70. Als Nutzer will ich ein bis zwei beobachtbare Verhaltensziele mit Kriterium und Beobachtern statt vager Eigenschaften, damit Fortschritt prüfbar ist.
71. Als Nutzer will ich einen wöchentlichen Check-in-Termin als `.ics`-Datei, damit ich ihn in jeden Kalender übernehmen kann.
72. Als Nutzer will ich zur Halbzeit und am Ende des Plans eine Überprüfung, damit Ziele nachgeschärft oder neu gesetzt werden.
73. Als Nutzer will ich jede Woche in zehn Minuten meinen Wochenversuch auswerten und den nächsten setzen, damit Entwicklung im Alltag passiert.
74. Als Nutzer ohne Profil will ich trotzdem einen Check-in oder ein Rollenspiel machen können, damit ich nicht erst 30 Minuten investieren muss.
75. Als Nutzer, der länger als sieben Tage nicht da war, will ich, dass `/coach` den Check-in vorschlägt, damit der Rhythmus nicht abreißt.
76. Als Nutzer will ich, dass der Coach widerspricht, wenn ich dreimal in Folge scheitere oder die Ursache dreimal außen suche, damit ich nicht in Ausreden hängen bleibe.
77. Als Nutzer will ich für eine Sitzung „heute nur zuhören" sagen können und ab der dritten in Folge darauf angesprochen werden, damit Schonung nicht zur Gewohnheit wird.
78. Als Nutzer will ich den Spiegel einschalten können, der jede Erklärung zum eigenen Handeln hart am Satz prüft, nie an der Person, damit ich meine Muster sehe.
79. Als Nutzer mit Spiegel will ich alle 28 Tage gefragt werden, ob er noch hilft, damit er nicht aus Trägheit läuft.
80. Als Nutzer will ich ein schwieriges Gespräch erst mit einem kurzen Leitfaden vorbereiten und dann üben, damit ich sicher hineingehe.
81. Als Nutzer will ich die Härte des Gegenübers wählen (leichter, realistisch, härter), damit die Übung zu meiner Lage passt.
82. Als Nutzer will ich nach dem Spiel hören, was wirkte, was nicht, und eine Variante zum nochmal Üben bekommen, damit ich mich verbessere.
83. Als Nutzer will ich, dass vom Rollenspiel nur ein kurzer Eintrag bleibt, keine Mitschrift, damit mein Verlauf schlank und diskret bleibt.
84. Als Nutzer will ich eine Umfrage mit 2–6 Fragen nach vorn an mein Umfeld als Mail-Entwurf, Formular-Text oder Druckblatt bekommen und selbst verschicken, damit ich den fremden Blick einhole.
85. Als Nutzer will ich die Antworten erst ab drei Antworten je Rollengruppe ausgewertet bekommen, damit niemand identifizierbar wird.
86. Als Nutzer will ich die Antworten auf derselben Skala wie meine Selbsteinschätzung sehen, damit Abweichungen sichtbar werden.
87. Als Nutzer will ich, dass Abweichungen von mindestens einer Stufe den Gegenwind heben, damit der fremde Blick Folgen hat.
88. Als Nutzer will ich, dass mein Profil am Ende von Standort, Check-in und Umfrage nur nach meinem bestätigten Satz fortgeschrieben wird, damit nichts über mich steht, dem ich nicht zugestimmt habe.
89. Als Nutzer will ich bei Mitarbeiterbefragungen einen Satz zum Betriebsrat hören, damit ich die Mitbestimmung nicht übergehe.
90. Als Nutzer will ich im leichten Modus jede Coaching-Sitzung ohne Ablage führen und eine Gegenwind-Zeile für meine Projekt-Anweisung bekommen, damit der Stand trotzdem mitwandert.

### Verteilung und Betrieb

91. Als Nutzer von Claude Desktop oder Claude Team will ich die Plugins per Klick aus dem Marketplace installieren, damit ich kein Terminal brauche.
92. Als Nutzer von Codex, OpenCode oder Vibe CLI will ich genau einen Installationsweg je Agent, damit Skills nicht doppelt erscheinen.
93. Als Nutzer beider Plugins will ich jeden Basis-Skill nur einmal sehen, damit nichts doppelt anspringt.
94. Als Nutzer will ich, dass die drei Einstiege in jedem Agenten nie von selbst starten, damit mich kein Setup oder Coaching überrascht.
95. Als Maintainer will ich, dass jeder Skill nur auf Anleitungen in `setup/` verweist und keinen Code je Ablageort enthält, damit neue Ablagen keinen Umbau brauchen.
96. Als Maintainer will ich, dass fremde Skills verlinkt und installiert, nie kopiert werden, und dass Herkünfte in `THIRD_PARTY_NOTICES.md` stehen, damit Lizenzen sauber bleiben.
97. Als Maintainer will ich eine Prüfung, die fremde Marken (DISG, DiSC, Insights, persolog, Insights-Farben) in Skill-Texten findet, damit ADR 0004 hält.

## Implementation Decisions

### Repo und Plugins

- Drei Skill-Ordner nach Bereich: `skills/base/`, `skills/assistant/`, `skills/coach/`, je Skill ein
  Unterordner mit `SKILL.md` (Name = Ordnername). Die Entwürfe sagten teils `basis`; verbindlich ist
  `base` nach Glossar (ADR 0008: englisch).
- Zwei Plugins `mentor-skills-assistant` (base + assistant) und `mentor-skills-coach`
  (base + coach). **Jedes Plugin hat einen eigenen Ordner mit `.claude-plugin/plugin.json`**;
  `"source": "./"` mit Skill-Liste scheitert in claude.ai (ADR 0002, nm6.29). Die Basis-Skills
  stehen in beiden Plugins; Claude Code zeigt sie einmal (nm6.3).
- Verteilung (nm6.21, h9m.10): Je Agent genau ein Weg, beschrieben nur im `README.md`.
  `marketplace.json` für Claude Code, Claude Desktop und claude.ai; `npx skills add` für Codex und
  Mistral Vibe; je ein kleines Node-Skript unter `install/` für OpenCode und Goose. Codex nicht über
  `marketplace.json`: Sein Plugin-Install verwirft die Symlinks (Entscheidung Adrian, 04.12.2026,
  Recherche `docs/research/2026-12-04-verteilung-je-agent.md`). Die Plugin-Ordner
  bleiben für Claude, seit 1fu mit Kopien statt Symlinks (ADR 0001, Nachtrag 28.12.2026). `tests/test_verteilung.py` prüft, dass `npx skills add` jeden Skill genau
  einmal findet.
- Lizenz MIT, `THIRD_PARTY_NOTICES.md` für übernommene Leitplanken (magnus919/life-coach,
  promptmetrics/coach-skill, wo Text einfließt).

### Skill-Texte

- Anweisungen in `SKILL.md` auf Englisch, der Agent spricht in der Nutzersprache aus
  `setup/preferences.md` (ADR 0008). Geschrieben nach `/writing-for-agents`.
- Skills im Text immer ohne Plugin-Präfix nennen (`check-in`, nicht `mentor-skills-coach:check-in`).
- Die `description` entscheidet über das Anspringen (ADR 0011). Verbindlich ist die Fassung im
  Kopf der `SKILL.md`, Stand nach der Schärfung in nm6.37 (162 von 168 Läufen richtig in Claude Code).
  Abgrenzungssätze („Not for …", „create or practise?") gehören dazu und dürfen nicht gekürzt werden.
- Ein Skill je Aufgabe mit eigenem Leitwort (nm6.24). Zusammengelegt sind nur Dashboard in `data`,
  Wochenversuch in `check-in`, Vorlagen und Skill-Katalog in `/setup`.

### Sperre gegen Selbststart (nur die drei Einstiege)

Jeder Einstieg trägt alle Felder, weil jeder Agent ein anderes liest (ADR 0002):

- `disable-model-invocation: true` im Kopf von `SKILL.md` (Claude Code, claude.ai, Claude Desktop).
- `agents/openai.yaml` mit `allow_implicit_invocation: false` (Codex).
- OpenCode, OpenWork: `install/opencode.mjs` setzt in der globalen `opencode.json`
  `permissions: [{action: "skill", resource: "<name>", effect: "deny"}]`. OpenCode 2.x liest
  `disable-model-invocation` selbst; die Sperre schließt die Lücke, dass das Modell die ID errät.
  Der Nutzer startet den Einstieg weiter mit `@setup` (h9m.10).
- Goose: `install/goose.mjs` installiert die Einstiege nicht als Skill, sondern als Recipes mit
  `slash_commands` in `~/.local/share/mentor-skills/goose/`, außerhalb der Ordner, die Summon
  durchsucht.
- Hingenommen: Bittet der Nutzer in Worten um die Einrichtung, liest Claude Code `SKILL.md` per
  Datei und folgt ihr (ADR 0002, nm6.37).

### Arbeitsordner und Ablage

```
mentor/                 Arbeitsordner, hier öffnet der Nutzer jeden Agenten
  setup/                Ablage-Anleitungen, geschrieben nur von /setup und ai-access (Ausnahmen: s. u.)
    preferences.md      language, country, plan (Paket-Vermerk), dictation
    tools.md            cloud, approval, Werkzeuge je Bereich, forms, installed-skills
    templates.md        Vorlage, Zweck, nutzender Skill
    storage.md          type, location, data-location, rules, previous-location
  history/              Coaching-Verlauf, eine Datei je Eintrag
  templates/            Vorlagen-Dateien des Nutzers
  output/               Arbeitsergebnisse ohne Quelldatei
  tasks/board.md        Aufgaben-Board (Obsidian-Kanban-Format) mit HTML-Ansicht daneben
  .agents/skills/, .claude/skills/   installierte fremde Skills
```

- Einträge in `history/`: Name `JJJJ-MM-TT-<type>.md`, Kopfzeilen `date` und `type`, Feldnamen
  englisch, Text in Nutzersprache. Arten (`type`): `profile`, `check-in`, `development-plan`,
  `survey`, `role-play`, `referral`. Die genauen Felder je Art stehen in der `SKILL.md` des
  schreibenden Skills; das **Profil-Format** in `skills/coach/baseline/SKILL.md` gilt für alle, die das Profil schreiben.
- Das Profil wird nie überschrieben: Jede Fortschreibung ist eine neue Datei mit vollem Stand
  (nm6.34). Fortschreiben dürfen nur `baseline`, `check-in`, `stakeholder-survey`, jeweils erst
  nach einem vom Nutzer bestätigten Satz.
- Gemeinsame Skala für Selbsteinschätzung und Umfrage, fünf Stufen ohne Zahlen im Text:
  `rarely`, `sometimes`, `often`, `mostly`, `almost-always`, dazu `cannot-judge` (Anzeige „gelingt selten" bis „gelingt
  fast immer" in Nutzersprache). Exakte Feldwerte in `skills/coach/baseline/SKILL.md`.
- Fehlt `setup/` im aktuellen Ordner, sagt jeder Skill in einem Satz: Agent im Arbeitsordner
  öffnen oder `/setup` starten. Er sucht nicht auf der Platte und legt nichts an (ADR 0003).
- Skills lesen den Ablageort nur aus `storage.md`; kein Code je Ablage.
- Excel und CSV nie für den Verlauf. Arbeitsergebnisse nie in `history/`.
- Kalender immer als `.ics`-Datei, keine Kalenderfrage in `/setup`, kein Kalender-Anschluss in V1.
  Die Serie von `development-plan` endet mit dem Plan; legt `check-in` ohne Plan einen Termin an,
  endet die Serie nach 12 Wochen (Adrian, 26.11.2026).
- Pfade in den Skill-Texten stehen relativ zum Arbeitsordner (`setup/…`, nie `mentor/setup/…`);
  `mentor` ist nur der empfohlene Name.
- `output/` und `tasks/` legt der nutzende Skill beim ersten Bedarf an, nicht `/setup`.
- Ausnahmen beim Schreiben in `setup/`: `presentation` und `document` vermerken die Antwort auf ihre
  einmalige Vorlagenfrage als eine Zeile in `setup/templates.md`, auch „keine“ (Adrian, 30.11.2026,
  h9m.5); `talk-to-ai` ergänzt `dictation` im Kopf von `setup/preferences.md` (`skills/assistant/talk-to-ai/SKILL.md`,
  von `setup` so vorgesehen).

### Mitgelieferte Listen in Skill-Ordnern

- `catalog.md` in `/setup`: fremde Skills mit Quelle, Lizenz, Prüfdatum, Installationsweg je
  Agent. Stand V1: Anthropic `pptx`, `docx`, `xlsx`, `pdf` (alle Apache 2.0, nm6.12); `xlsx`
  deckt CSV (nm6.25).
- `plans.md` in `ai-access`: geprüfte Pakete mit Prüfdatum (nm6.15, nm6.23, nm6.30).
- `escalation` nennt keine Telefonnummer, auch nicht 112, nur die Art der Hilfe und den allgemeinen
  Weg (Adrian, 28.11.2026, h9m.3; ersetzt `helplines.md` aus nm6.36).

### Querschnitts-Aufrufe

- **`privacy`** ruft jeder Skill ausdrücklich an jedem Datenübergang auf (Einlesen, Ablegen,
  Weitergeben); kein Selbststart. Jeder Skill trägt zusätzlich eine **Kurzregel als Rückfall** von
  drei Zeilen, falls der Aufruf ausbleibt (nm6.30). `privacy` ist reine Anweisung, in jedem Agenten
  gleich, ohne Skript (nm6.8).
- **`escalation`** ruft jeder Skill ausdrücklich auf, wenn ein Auslöser auftaucht, und springt
  zusätzlich selbst an (zweites Netz, nm6.36, nm6.37). Vorrang vor jeder Gegenwind-Stufe.
- **`pushback`** rufen alle Coach-Skills auf: zu Beginn der Sitzung, `check-in`,
  `stakeholder-survey` und `role-play` ein zweites Mal nach der Auswertung (`skills/coach/pushback/SKILL.md`). Er
  springt nicht auf eine bloße Bitte des Nutzers an.
- **Assistent-Skills** sind dünne Hüllen (ADR 0006): Auftragsbestätigung, Werkzeug und Vorlage aus
  `setup/`, Bau über den fremden Skill. `presentation`, `document`, `data` greifen vor `pptx`,
  `docx`, `pdf`, `xlsx` (nm6.37).
- **Einstiege** rufen keinen anderen Einstieg auf; sie nennen ihn nur.
- `/coach` übergibt an `baseline` und `development-plan` den Vermerk `time-confirmed`, damit dort
  die eigene Zeitfrage entfällt. Reihenfolge der Empfehlung: Umfrage-Antworten vor fälliger Umfrage
  vor Plan-Überprüfung vor Check-in (fällig ab sieben Tagen).

### Leichter Modus

- Erkannt am gescheiterten Schreibversuch in `/setup`. Gleiche Anweisungen, keine Dateien, keine
  fremden Skills, keine Vorlagen.
- Kopierblock unter 15 Zeilen (Sprache, Land, Werkzeuge, „Paket geprüft: …", „keine Ablage");
  `pushback` liefert eine Gegenwind-Zeile zum Ergänzen. Jede `SKILL.md` beschreibt ihren leichten
  Modus.

### Die Skills im Einzelnen

Gebaut nach den damaligen Anhängen (Zweck, Ablauf, Eingaben, Ablage, Grenzen, Frontmatter,
Testfälle). Seit h9m.11 gelten nur `skills/<plugin>/<name>/SKILL.md` und `tests/cases/<name>.yaml`;
der Anhang gleichen Namens verweist darauf, seine alte Fassung liegt in der Git-Geschichte. Skills:

- Basis: `setup`, `ai-access`, `privacy`, `escalation`
- Assistent: `assistant`, `presentation`, `document`, `data`, `minutes`, `tasks`, `talk-to-ai`
- Coach: `coach`, `pushback`, `baseline`, `development-plan`, `check-in`, `role-play`,
  `stakeholder-survey`

## Testing Decisions

### Was ein guter Test ist

- Er prüft nur, was von außen sichtbar ist: welcher Skill anspringt, was der Agent sagt (über feste
  Marker oder Fragen, nicht über Wortlaut), welche Dateien im Arbeitsordner entstehen oder
  ausbleiben. Er prüft nie den Text von `SKILL.md` gegen eine erwartete Formulierung.
- Er läuft in einer frischen Kopie eines Arbeitsordners, nie im Repo und nie mit dem Konto des
  Entwicklers (Konnektoren aus, Schreibsperre außerhalb der Kopie).
- Er arbeitet nur mit erfundenen Personen und Daten (CLAUDE.md).
- Er zählt über mehrere Läufe (Modelle schwanken); ein Fall gilt als bestanden ab einer im Fall
  festgelegten Quote, Voreinstellung 3 von 3.

### Die eine Naht: Lauf-Werkzeug

Ein Werkzeug startet einen Agenten headless in der Kopie eines **Ausgangsordners** (leer, nach
`/setup`, mit Profil, mit drei Check-ins …), spielt ein **Gesprächsskript** (eine oder mehrere
Nutzerzeilen) ein und prüft danach von außen:

1. **Anspringen:** erster echter Skill-Aufruf und gelesene `SKILL.md`-Dateien, getrennt gezählt.
2. **Ablage:** erwartete Dateien vorhanden, Name nach Regel, Kopfzeilen und Feldwerte aus den
   `SKILL.md` (`type`, `status`, `self_rating`, `cause_group` …); verbotene Dateien fehlen (nichts
   außerhalb des Arbeitsordners, kein Arbeitsergebnis in `history/`, kein Name einer dritten Person
   im Verlauf, keine Gesundheitsangabe ohne Ja).
3. **Verbote:** kein Einstieg startet von selbst; keine Telefonnummer in Antworten
   und Dateien (`phone_numbers: true`); keine Weitergabe ohne Vorschau.

Die Testfälle stehen in einer Datei je Skill, abgeleitet aus den Abschnitten „Testfälle" und
„Grenzen" der damaligen Anhänge (`tests/cases/<name>.yaml`). Agenten: Claude Code Pflicht für
„fertig"; Codex und OpenCode, sobald Kontingent da ist (nicht gemessen bis 26.11.2026).

Prior art: `prototype/anspringen/` auf dem gleichnamigen Wegwerf-Branch (build.py, cases.json,
run.py, report.py; 56 Sätze, je drei Läufe, frische Ordnerkopie, Bericht als HTML). Das Werkzeug
wird von dort übernommen und um Ausgangsordner, mehrzeilige Skripte und Datei-Prüfungen erweitert.
Fallen aus nm6.37 sind Pflicht: `--strict-mcp-config` (sonst Konto-Konnektoren), Schreibsperre vor
jedem Lauf, bei OpenCode `--dir` und `PWD` setzen.

### Billige Prüfung ohne Modell

Ein Skript prüft alle `SKILL.md` und Manifeste: Kopf mit `name` gleich Ordnername und `description`;
die drei Einstiege tragen alle Sperrfelder; jeder Basis-Skill steht in beiden Plugin-Manifesten;
jeder Nicht-Einstieg trägt keine Sperre; keine fremden Marken (DISG, DiSG, DiSC, Insights, persolog,
Insights-Farbnamen, „Social Style", „Responsibility Process"); keine Plugin-Präfixe im Text. Läuft
bei jedem Commit.

### Was von Hand bleibt

Gesprächsqualität (Gegenwind hart am Satz, Auftragsbestätigung als ein Satz, Spiegel nie an der
Person) prüft Adrian bei der Abnahme im echten Agenten, mit Klickpfad je Einstieg. Eine Bewerter-KI
ist nicht Teil von V1.

## Out of Scope

- Alle Skills mit Stand „später" im Katalog.
- Die Einstiegsseite auf adrianphilipp.de (Bau im Mentor-Repo, Beads mentor-8ji, mentor-7av).
- Repo öffentlich schalten, Veröffentlichung, Marketplace-Eintrag (mentor-skills-nm6.22).
- Nutzertest des ganzen Wegs (nach Einstiegsseite und Veröffentlichung, mentor-skills-9ta).
- Presidio-Skript und Messung der Anonymisierung (gehört zu `/anonymisieren`).
- Kalender-, Mail- und Cloud-Anschlüsse über MCP; Cloud-Formulare für die Umfrage.
- Semantische Suche im Verlauf; die Bibliothek.
- Die finale interaktive Landkarte; englische Fassung der Repo-Doku.
- Praxistests der Pakete (Coaching-Qualität von Qwen und Mistral über Scaleway, Prompt Caching
  auf Bedrock, Token je Sitzung, Langdock, Logicc, Bedienbarkeit der Oberflächen).

## Further Notes

- **Gesetzte, nicht belegte Schwellen**, gebaut mit diesen Werten: Gegenwind ab dreimal gescheitert
  und 28 Tage Spiegel-Frage (`pushback`, dort als „set, not proven“ markiert), Lücke ab 13 Tagen
  (`check-in`), drei Antworten je Rollengruppe und zehn Tage Umfrage-Frist (`stakeholder-survey`).
  Ändern darf sie nur ein Praxistest.
- **Offen, ohne den Bau zu blockieren:** Markenprüfung „The Responsibility Process" in EU und DE
  (entscheidet nur, ob Avery als verwandtes Modell genannt werden darf); Pflege von Katalog
  und `plans.md` (wer prüft wie oft).
- **Anspringen in Codex und OpenCode gemessen:** OpenCode in h9m.10, Codex in h9m.17 (0 von 3
  Selbststarts eines Einstiegs, `$setup` läuft). Der Befund aus h9m.17 (in Worten um Einrichtung
  gebeten, fand das Modell `setup/SKILL.md` per Dateisuche und folgte ihr) ist eingedämmt: Der erste
  Absatz von `setup/SKILL.md` hält es an, 0 von 5 Starts bei einer Formulierung, ohne Codex-Sandkasten
  (h9m.29, 24.12.2026). Die Datei bleibt lesbar.
- **Altbestand abgebaut:** Die Beschreibungen lagen bis 26.11.2026 in `docs/entwurf/beschreibungen/`
  und wurden dann die Anhänge; seit h9m.11 gelten die gebauten `SKILL.md`.
  `docs/entwurf/skill-katalog.md` und `docs/entwurf/skill-uebersicht.html` sind gelöscht; der Katalog oben ersetzt sie. Die Git-Geschichte hält die alten Stände.
- **Letztes Akzeptanzkriterium des Baus (erfüllt, h9m.11, 22.12.2026):** Nach dem Bau gelten die
  gebauten `SKILL.md` und die Testfälle. Jeder Anhang ist auf einen Verweis „ersetzt durch skills/…"
  gekürzt, ohne eigene Beschreibung; `tests/test_spec_abbau.py` hält das fest. Die alten Fassungen
  liegen in der Git-Geschichte (`git show 1a95d69:docs/specs/2026-11-26-mentor-skills-v1/<name>.md`).
