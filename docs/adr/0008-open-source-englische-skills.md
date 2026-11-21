# 0008 Open Source unter MIT, Skills auf Englisch, Wegweiser `/ask-mentor`

**Status:** angenommen, 18.11.2026 (Adrian). Der Teil zum Wegweiser `/ask-mentor` ist ersetzt durch ADR 0011.

## Kontext

Die Frage nach dem Geschäftsmodell (verschenken oder Produkt) war zweimal offen geblieben.
Von ihr hängen Lizenz, Repo-Sichtbarkeit, die Übernahme fremder Leitplanken (magnus919) und
der Name des Wegweisers ab. Ein offenes Projekt erreicht auch Leute, die kein Deutsch sprechen.

## Entscheidung

- **Open Source zum Verschenken**, Lizenz MIT, wie mattpocock/skills. Fremde Skills unter MIT
  oder Apache 2.0 dürfen einfließen, mit Herkunftsangabe.
- **Skills auf Englisch** (Anweisungen in `SKILL.md`). `/setup` fragt die Sprache des Nutzers
  ab, der Coach spricht mit ihm in dieser Sprache.
- Der Wegweiser heißt **`/ask-mentor`**, nicht `/ask-adrian`: neutral, passt zum Repo-Namen.

## Folgen

- Englische Skill-Namen und englische Fassungen der Glossarbegriffe sind festzulegen
  (Wayfinder-Ticket). Repo-Doku (ADRs, Recherchen, Glossar-Erklärungen) bleibt vorerst deutsch.
- Verwechslungsgefahr `/ask-mentor` mit der App „Mentor“ ist bewusst in Kauf genommen.
- Das Repo liegt derzeit privat auf GitHub; öffentlich schalten gehört zur Veröffentlichung,
  nicht zur Spec.
