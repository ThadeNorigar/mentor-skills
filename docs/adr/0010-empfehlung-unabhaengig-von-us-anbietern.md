# 0010 Empfehlung: möglichst unabhängig von US-Unternehmen, Wahl beim Nutzer

**Status:** angenommen, 19.11.2026 (Adrian). Die Empfehlung gibt seit ADR 0013 `ai-access` (Paketberatung), nicht mehr die Einstiegsberatung; die Regel selbst gilt unverändert.

## Kontext

Die Einstiegsberatung (ADR 0009) führt zu genau einem Paket. Bisher stand Paket 1 (Claude Desktop
mit Bedrock Frankfurt) als Standard vorn. Das ist DSGVO-tauglich, hängt aber an zwei
US-Unternehmen (Anthropic, Amazon). Daten in Frankfurt schützen nicht vor dem Zugriff nach US-Recht
(CLOUD Act), solange der Betreiber ein US-Unternehmen ist.

## Entscheidung

- Das Skillset schreibt keinen Anbieter vor. Der Nutzer wählt sein Paket am Anfang selbst.
- Die Einstiegsberatung **empfiehlt** zuerst das Paket, das möglichst unabhängig von
  US-Unternehmen und zugleich DSGVO-konform ist. Die anderen Pakete bleiben wählbar, mit ihrem
  Preis an Unabhängigkeit offen benannt.
- „Unabhängig“ gilt für jeden Teil des Pakets: Modell-Anbieter, Rechenzentrum, Agent (Hersteller,
  Telemetrie, Anmeldung) und Abrechnung.

## Folgen

- Die Reihenfolge der Pakete in ADR 0009 und `docs/research/2026-11-19-dsgvo-pakete.md` ändert sich. Welches Paket
  die Empfehlung ist, klärt das Wayfinder-Ticket „Souveränes Paket“.
- Die vier Fragen der Einstiegsberatung bekommen ein Kriterium dazu oder ändern Frage 2
  („Daten nur in der EU oder AVV reicht“): EU-Rechenzentrum allein reicht für die Empfehlung nicht.
- Skills dürfen nichts voraussetzen, was nur US-Agenten können. Das prüft die Bauform (nm6.3)
  in einem Agenten ohne US-Bindung mit.
