# 0005 Bibliothek: lokale Volltextsuche als Standard

**Status:** angenommen, 17.11.2026 (Adrian), gegen die Empfehlung „Auszüge + optional Suche“

## Kontext

Der Coach soll mit Fachbüchern des Nutzers arbeiten. NotebookLM hat nur in der Enterprise-
Version eine API. Recherche: `docs/research/2026-11-17-ablage-bibliothek-office-assistent.md`.

## Entscheidung

- Standard: ganze Bücher (PDF/EPUB/DOCX) in eine **lokale** Suche, eingebunden als MCP-Server
  (Kandidat `shinpr/mcp-local-rag`, LanceDB, ohne Cloud). Kein Eigenbau.
- Zusätzlich Auszüge mit Quellenangabe als Markdown, damit der Coach zitieren kann und Agenten
  ohne MCP nicht leer ausgehen.

## Folgen

- Rechtliche Grauzone (Confidence 60 %): § 53 UrhG (Privatkopie) greift bei beruflicher Nutzung
  wohl nicht; § 44b (Text- und Data-Mining) ist bei wörtlicher Ausgabe strittig; Kopierschutz
  entfernen ist verboten (§ 95a). Das Setup weist einmal darauf hin: nur eigene, gekaufte Bücher
  ohne Kopierschutz, nicht weitergeben.
- Agenten ohne MCP-Unterstützung fallen auf die Auszüge zurück.
