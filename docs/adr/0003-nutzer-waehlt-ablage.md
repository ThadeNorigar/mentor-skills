# 0003 Der Nutzer wählt die Ablage beim Setup

**Status:** angenommen, 17.11.2026 (Adrian)

## Kontext

Matts Setup-Skill fragt einmal ab, wo Issues getrackt werden, und schreibt das nach
`docs/agents/issue-tracker.md`; alle Skills lesen nur diese Datei. Adrian will dasselbe
für den Coaching-Verlauf. Recherche: `docs/research/2026-11-17-ablage-bibliothek-office-assistent.md`.

## Entscheidung

- `/setup` fragt vier Bereiche ab und schreibt je eine **Ablage-Anleitung** als Prosa:
  `ablage.md` (Coaching-Verlauf), `bibliothek.md` (Fachbücher), `office.md`
  (PowerPoint/LibreOffice/Google/Markdown-Folien), `vorlagen.md` (CI-Folien, Briefe, Mail-Bausteine).
- Mitgelieferte Vorlagen für: lokaler Markdown-Ordner (Voreinstellung), Obsidian, Outline.
  Alles andere (Notion, Confluence, OneDrive, Google) schreibt das Setup frei nach Beschreibung.
- Skills enthalten keinen Code je Ablageort, nur den Verweis auf die Anleitung.

## Folgen

- Wo die Ablage-Anleitungen selbst liegen (im Ablageort? im Agenten-Konfigordner?), ist offen
  und eine Wayfinder-Frage.
- Cloud-Ablagen bekommen im Setup einen Datenschutzhinweis.
