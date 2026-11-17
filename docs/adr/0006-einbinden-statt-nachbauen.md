# 0006 Office, Mail, Daten und Medien einbinden statt nachbauen

**Status:** angenommen, 17.11.2026 (Adrian: „über Infos zu allen notwendigen Skillsets verfügen
und helfen können, diese zu installieren“)

## Kontext

Für Dokumente und Assistenz gibt es freie Skills: `anthropics/skills` (pptx, docx, xlsx, pdf,
brand-guidelines; Apache 2.0, bei pptx geprüft), `anthropics/knowledge-work-plugins`
(Apache 2.0), `davekilleen/dex` (MIT). Recherche:
`docs/research/2026-11-17-ablage-bibliothek-office-assistent.md`.

## Entscheidung

- Eigenbau nur, wo es nichts gibt: Coaching-Kern, Setup, Wegweiser, Skill-Katalog,
  Datenschutz-Baustein, KI-Zugang-Anleitung.
- Ein Basis-Skill **Skill-Katalog** kennt die Fremd-Skills, empfiehlt passende und führt durch
  die Installation je Agent.
- Assistenz-Skills sind dünne Hüllen: Sie lesen `office.md`/`vorlagen.md` und rufen den
  eingebundenen Skill.

## Folgen

- Lizenzen von docx, xlsx, pdf einzeln prüfen, bevor sie empfohlen werden.
- Der Katalog muss gepflegt werden (Versionen, Lizenzänderungen).
