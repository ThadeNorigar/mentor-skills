# 0013 Paketberatung im Skillset, Website zeigt nur noch die Installation

**Status:** angenommen, 06.12.2026 (Adrian), Bead mentor-skills-h9m.22. Teils ergänzt durch ADR 0014
(Datenart als Untergrenze vor der Zuordnung, Entscheidung vor Ort durch DSB oder GF). Ersetzt den Teil von
ADR 0009 zur Paketwahl (vier Fragen, Kosten, Einrichtung je Paket). Ort der Website und
öffentliche Seite aus ADR 0009 bleiben.

## Kontext

Nach ADR 0009 führte eine öffentliche Einstiegsberatung auf adrianphilipp.de mit vier Fragen zu
genau einem Paket, bevor der Nutzer einen Agenten hatte. `ai-access` durfte deshalb nichts
empfehlen, nur prüfen. Adrian hat am 06.12.2026 entschieden: Die Seite fragt nur noch nach dem
Agenten und zeigt dessen Installation (Mentor-Bead mentor-7av). Wer noch keinen Agenten hat, bekommt
dort weiter eine Empfehlung (Goose mit Scaleway, ADR 0010). Die Beratung zu Anbieter, Region,
Datenschutzvertrag und Bezahlung braucht einen neuen Ort.

## Entscheidung

- **`ai-access` berät.** Es stellt die vier Fragen (freigegebene Firmen-KI, wer verarbeiten darf,
  Einrichtungshilfe, Bezahlung) und empfiehlt genau ein Paket aus `plans.md`. `/setup` ruft das
  am Ende auf; der Nutzer kann es auch selbst anstoßen („Welche KI passt zu mir?“).
- **Zuordnung:** Firmen-KI geht vor, sonst gilt Adrians Zuordnung vom 02.12.2026 (Vorlage
  `einstieg_beratung.py` im Mentor-Repo), unverändert. Neue Pakete kommen nur über die Firmen-KI
  hinzu, nicht über die Fragen 2 bis 4.
- **Bleiben oder wechseln:** Läuft das empfohlene Paket nicht im Agenten, in dem der Nutzer gerade
  sitzt, nennt `ai-access` zusätzlich das unabhängigste Paket, das dort läuft, und fragt: bleiben
  oder wechseln? Die Gründe stehen als Stichpunkte, jeder gestützt auf `plans.md`.
- **Einrichtung je Paket** steht in `plans.md`, in eigenen Worten mit Verweis auf die Doku des
  Anbieters. `ai-access` führt hindurch, trägt aber keine Schlüssel ein.
- **Kosten nur als Faustregel**, ohne Beträge (veralten zu schnell für ein offenes Skillset).
- **Neue Pakete:** Firmen-Gateway (eigenes Gateway der Firma vor einem Modell), Kiro Enterprise
  (Profil Frankfurt) und Langdock, aus den Recherchen vom 19.11.2026. Ein Einrichtungs-Kit für die
  IT (Sperrliste, Secret-Schutz, Budget) ist ein eigener Bead.

## Folgen

- `ai-access` verliert die Regel „keine Empfehlung von Werkzeugen, Kosten oder Paketen“.
- Kein Verweis mehr auf die Einstiegsberatung als Ort der Paketwahl, in Skills, README und Glossar.
- Wer nach der Empfehlung den Agenten wechselt, installiert das Skillset dort neu (README) und
  ruft dort `/setup`, Bereich KI-Zugang, erneut auf.
- `plans.md` trägt mehr Pflege: Einrichtungsschritte und drei Pakete, deren Belege vom 19.11.2026
  stammen (Confidence 70 bis 75 %).
