# Entwurf: Skill-Katalog (Arbeitsstand 17.11.2026)

Nicht entschieden, sondern Ausgangsmaterial für `/wayfinder`. Namen sind Arbeitstitel.
„bauen“ = Eigenbau, „einbinden“ = vorhandener Skill/MCP wird über den Skill-Katalog installiert.

## Basis (in beiden Plugins)

| Skill | Art | Was | Herkunft |
|---|---|---|---|
| `/ask-mentor` | Nutzer | Wegweiser: welcher Skill, welche Reihenfolge (Gegenstück zu `ask-matt`) | bauen |
| `/setup` | Nutzer | Ablage, Office-Werkzeug, Vorlagen, Bibliothek, Sprache abfragen; Ablage-Anleitungen schreiben (ADR 0003) | bauen |
| `/vorlagen` | Nutzer | Vorlagen aufnehmen und sauber ablegen, in `vorlagen.md` vermerken | bauen |
| `/skill-katalog` | Nutzer | Fremd-Skills kennen, empfehlen, Installation je Agent führen (ADR 0006) | bauen + gepflegte Liste |
| `datenschutz` | Modell | DSGVO-Check vor Verarbeitung: Personendaten? darf das an dieses Modell? | bauen |
| `/anonymisieren` | Nutzer | Platzhalter rein, nach der Verarbeitung zurück | einbinden (Kandidat Microsoft Presidio, Deutsch prüfen) |

## Coach

| Skill | Art | Was | Matt-Vorbild |
|---|---|---|---|
| `gegenwind` | Modell | Selbstbilder hinterfragen (ADR 0007) | `grilling` |
| `/standort` | Nutzer | Interview zur Standortbestimmung → Profil | `grill-with-docs` |
| `/vier-stile` | Nutzer | Eigener Fragebogen nach Marston (ADR 0004) | – |
| `selbstbild` | Modell | Profil pflegen: Werte, Stärken, Derailer; Entscheidungsjournal mit Pre-Mortem | `domain-modeling` (Glossar/ADR) |
| `/entwicklungsplan` | Nutzer | Gespräch → 1–2 Verhaltensziele, Messkriterien, Review-Termine | `to-spec` |
| `/experimente` | Nutzer | Plan → kleine Verhaltensversuche | `to-tickets` |
| `/check-in` | Nutzer | Wöchentlich ~10 Min.: Vorhaben, Versuch, Ergebnis = Tagebucheintrag | `implement` + `tdd` |
| `/review` | Nutzer | Halbzeit/Quartal: gegen Werte und gegen Plan | `code-review` (zwei Achsen) |
| `/retro` | Nutzer | Rückblick, passt Rhythmus und Fragen an | `retro` |
| `/stakeholder-umfrage` | Nutzer | Feedforward-Umfrage an andere | `to-questionnaire` |
| `/rollenspiel` | Nutzer | Schwieriges Gespräch vorher üben | `prototype` |
| `/muster` | Nutzer | Wiederkehrendes Scheitern, Immunity to Change | `diagnosing-bugs` |
| `/umbruch` | Nutzer | Neue Rolle, Nachfolge, erste 90 Tage | `wayfinder` |
| `/eingang` | Nutzer | Lose Gedanken und Feedback einsortieren | `triage` |
| `/energie-audit` | Nutzer | Lebensrad, Energie, Werte, quartalsweise | `improve-codebase-architecture` |
| `/bibliothek` | Nutzer | Fachbücher durchsuchen, Auszüge mit Quelle (ADR 0005) | `research` |
| `/lernimpuls` | Nutzer | Methode beibringen, auf Basis der Mentor-Impulse in eigenen Worten | `teach` |
| `/report` | Nutzer | Logbuch und Quartalsbericht, Format laut `office.md` | `pr` |
| `/uebergabe` | Nutzer | Stand verdichten, für nächste Sitzung oder menschlichen Coach | `handoff` |
| Eskalationsregel | Modell | Wann an Menschen verweisen | – |

Hauptstrecke (Annahme): `/setup` → `/standort` → `/entwicklungsplan` → `/experimente` →
Schleife `/check-in` (wöchentlich), `/review` (Quartal), `/retro`.
Auffahrten: Gespräch steht an → `/rollenspiel`; Scheitern trotz Vorsatz → `/muster`;
großer Umbruch → `/umbruch`.

Vorschlag Version 1 (8): `/setup`, `/ask-mentor`, `gegenwind`, `/standort`,
`/entwicklungsplan`, `/check-in`, `/rollenspiel`, `/stakeholder-umfrage`.

## Assistent

| Skill | Was | Herkunft |
|---|---|---|
| `/ki-zugang` | Schritt für Schritt zu einem DSGVO-tauglichen KI-API-Schlüssel: AWS Bedrock, Azure AI Foundry, Mistral, IONOS, STACKIT; EU-Region, AVV | bauen, Muster Matts `wizard` |
| `/mail` | Mails formulieren, Vorlage und Tonfall | einbinden (`knowledge-work-plugins`) |
| `/daten` | Daten analysieren, Diagramme | einbinden (`xlsx`, `data`) |
| `/praesentation`, `/dokument` | Folien und Dokumente nach Vorlage | einbinden (`pptx`, `docx`, Google, LibreOffice) |
| `/bild`, `/stimme`, `/video` | Medien erzeugen, lokal oder Cloud mit DSGVO-Hinweis | einbinden, Anbieter offen |
| `/meeting` | Vor- und Nachbereitung | einbinden (`productivity` oder Dex) |

## Darstellung

Adrian will den Entwurf als **interaktive Landkarte** wie
`docs/vorbild/matt-skills-anleitung.html` (Wegweiser, Landkarte, Phasengrenzen, Kontext, Katalog),
lokal als HTML unter `docs/`. Entsteht nach `/to-spec`.

**Form entschieden (19.11.2026, Ticket mentor-skills-nm6.1):** Streckennetz mit Wegweiser als
Einstieg. Oben „Was steht an?“ mit dem empfohlenen Weg je Lage, darunter der U-Bahn-Plan:
Hauptstrecke `/setup` bis `/retro`, Schleifen für Woche und Quartal, Auffahrten für Anlässe,
Werkzeuge bei Bedarf, Basis- und Assistent-Linie; Modell-Skills als „fährt überall mit“.
Prototyp auf dem Wegwerf-Branch `prototype/landkarte` (`docs/entwurf/prototyp-landkarte.html`).
