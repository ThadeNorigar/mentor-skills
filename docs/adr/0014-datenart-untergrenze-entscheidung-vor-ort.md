# 0014 Datenart als Untergrenze, entscheiden müssen DSB oder GF vor Ort

**Status:** angenommen, 13.12.2026 (Adrian), Epic mentor-skills-8jf. Ergänzt ADR 0013: Dessen
Zuordnung der Fragen zu Paketen gilt weiter, bekommt aber eine Untergrenze vorgeschaltet.

## Kontext

Die Paketberatung (ADR 0013) fragt, wer die Gespräche verarbeiten darf, und lässt den Nutzer
wählen: nur europäische Firmen, ein Rechenzentrum in Europa, oder ein Vertrag reicht. Die
Recherche vom 13.12.2026 (`docs/research/2026-12-13-mail-skillset-firma.md`, Abschnitt 3) zeigt:
Ob ein EU-Modell nötig ist, hängt an der **Art der Daten**, nicht an der Vorliebe. Bei
Gesundheits- und Sozialdaten, Berufsgeheimnissen, Kundenklauseln und Verschlusssachen reicht
„ein Vertrag reicht“ oft nicht. Ob es reicht, ist eine Rechtsfrage. Ein Skill kann sie nicht
entscheiden, und ein Nutzer ohne Technik-Hintergrund versteht die Gründe nicht von selbst.

Dazu kommt: Viele Firmen haben Microsoft 365 und Azure schon. Große Mistral-Modelle laufen dort in
der EU-Datenzone (eigene Einrichtung am 13.12.2026, `docs/research/2026-12-13-mistral-wege.md`).

## Entscheidung

- **Frage nach der Datenart** in `ai-access`, vor der Frage, wer verarbeiten darf. Sie hebt nur
  die Mindeststufe an; die Wahl darüber bleibt beim Nutzer.
  - Normale Geschäftsdaten: keine Untergrenze.
  - Gesundheits- oder Sozialdaten, Berufsgeheimnis (Ärzte, Anwälte, Steuerberater): Der Skill
    **erklärt** die Stufen und setzt **selbst keine**. Er sagt: Das entscheidet der
    Datenschutzbeauftragte vor Ort. Der Nutzer antwortet danach mit dessen Entscheidung.
  - Vertrag mit Kunden, der US-Anbieter ausschließt: Untergrenze „nur europäische Firmen“.
  - Verschlusssachen oder Netze ohne Internet: Kein Paket aus der Liste passt; Verweis an die IT.
- **Wer entscheidet, sagt jeder Skill an jeder Datenschutz-Stelle:** der Datenschutzbeauftragte
  (DSB) oder die Geschäftsführung (GF) vor Ort, nicht der Skill und nicht das Modell. Die Regel
  steht an der Stelle, an der entschieden wird (Paketwahl, Weitergabe, Zugriff auf Daten Dritter),
  als gemeinsamer Baustein in `skills/base/`, nicht als Kopie in jedem Skill.
- **Hintergrund für Nicht-Techniker:** Zu jeder solchen Stelle höchstens drei kurze Sätze in
  Alltagssprache, warum es darauf ankommt. Paragrafen nur in Klammern, wenn der Nutzer nachfragt
  oder für den DSB. Beispiel: „Ein Rechenzentrum in Frankfurt schützt nicht vor US-Behörden,
  wenn eine US-Firma es betreibt.“
- **Neues Paket „OpenCode + Azure Foundry (Data Zone EU)“**, nur über die freigegebene Firmen-KI
  (Regel aus ADR 0013: neue Pakete nur dort).

## Folgen

- `advice.md` bekommt eine fünfte Frage und eine Untergrenze vor der Zuordnungstabelle.
- Rechtsfragen bleiben bei `escalation`; die Erklärung der Stufen ist keine Rechtsberatung, die
  Entscheidung liegt vor Ort.
- `plans.md` trägt ein Paket mehr.
- Testfälle für die vier Datenarten und für die Nennung von DSB oder GF.
