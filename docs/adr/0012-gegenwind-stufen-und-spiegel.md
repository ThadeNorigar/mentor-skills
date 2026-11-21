# 0012 Gegenwind: feste Grundstufe, Belege heben, Spiegel als höchste Stufe

**Status:** angenommen, 21.11.2026 (Adrian), Ticket mentor-skills-nm6.5

## Kontext

ADR 0007 macht Gegenwind zum Normalfall und lässt offen, wie stark er ist. Ein Schalter für die
Stärke würde genau die Nutzer verleiten, ihn leise zu stellen, die ihn brauchen. Die Vorlage
magnus919/life-coach fragt vor jedem Widerspruch um Erlaubnis, das ist für Führungskräfte mit wenig
Zeit zu langsam.

Adrian wünscht zusätzlich einen harten Spiegel, der Erklärungen auf Eigenverantwortung prüft,
angelehnt an Christopher Averys Modell. Dessen Name ist in den USA als Marke eingetragen
(USPTO 4738605, 4738608, 5008635; EU und DE nicht geprüft). Die Studienlage warnt vor Konfrontation
gegen die Person: Ein konfrontativer Stil erzeugte deutlich mehr Abwehr (Miller, Benefield, Tonigan
1993), über ein Drittel aller Feedback-Eingriffe verschlechterte die Leistung, vor allem bei Feedback
auf die Person (Kluger, DeNisi 1996), Scham sagt Schuld nach außen voraus (Tangney u. a.).

## Entscheidung

- **Feste Grundstufe** für alle. Nur **Belege** heben sie: Selbstbild und Stakeholder-Umfrage liegen
  auseinander, ein Vorhaben scheitert wiederholt, Ausreden bilden ein Muster. Sie **sinkt**, wenn
  neue Belege den Anlass auflösen, nicht durch Abwarten.
- **Erlaubnis einmal** beim ersten Coaching. Bei Nein sagt der Coach offen, dass KI-Coaching ohne
  Widerspruch laut Studie nicht wirkt, coacht nicht und fragt beim nächsten `/coach` erneut. Der
  Assistent bleibt nutzbar.
- **„Heute nur zuhören“** gilt für eine Sitzung. Ab der dritten in Folge spricht der Coach das an und
  prüft die Eskalationsregel.
- **Stand im Profil:** Erlaubnis, Stufe, Anlass, Zuhör-Sitzungen. Der Coach nennt den Anlass auch im
  Gespräch.
- **Spiegel** als höchste Stufe im Baustein gegenwind, kein eigener Skill, Version 1. Der Nutzer
  schaltet ihn ein, er gilt bis Widerruf. Er prüft jede Erklärung zum eigenen Handeln nach einem
  **eigenen Modell** mit drei Gruppen: Ursache außen (andere, Umstände), Abwertung innen (ich bin
  schuld, ich muss halt, ich lass es), Wahl. Hart am Satz, nie an der Person; jede Rückmeldung endet
  mit der Frage, was der Nutzer selbst wählen kann. Bei Scham- oder Krisenzeichen bremst er für die
  Sitzung ab. Alle vier Wochen fragt der Check-in, ob der Spiegel noch hilft.
- **Nie abschaltbar:** die Eskalationsregel. Sie hat Vorrang vor jeder Stufe.
- Im **Rollenspiel** gilt Gegenwind in der Auswertung, nicht in der gespielten Rolle.

## Folgen

- Das Modell wird über Gemeingut begründet (Rotter 1966, Attributionsforschung, Karpman 1968,
  Scham- und Schuldforschung). Averys Modellname, seine Stufenfolge und Grafik erscheinen nicht;
  Avery höchstens als verwandtes Modell. Ebenso nicht: „Above/Below the Line“, „See It / Own It“.
- Gegenwind braucht eigene Testfälle: Satz statt Person, Bremse bei Scham, Absinken nach Belegen,
  dritte Zuhör-Sitzung.
- Offen: Markenprüfung in EU (TMview) und DE (DPMA) von Hand. Recherche-Zusammenfassung am Ticket.
