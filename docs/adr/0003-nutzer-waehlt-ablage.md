# 0003 Der Nutzer wählt die Ablage beim Setup

**Status:** angenommen, 17.11.2026 (Adrian); geändert 22.11.2026 (Adrian, mentor-skills-nm6.4)

**Namen (25.11.2026, mentor-skills-nm6.7):** Die Arbeitsnamen unten sind ersetzt: Arbeitsordner
`mentor/`, Anleitungen in `setup/` (`storage.md`, `tools.md`, `templates.md`, `preferences.md`),
Verlauf in `history/`, Vorlagen-Dateien in `templates/`. Feldnamen in Ablage-Dateien englisch
(`date`, `type`), der Text in der Sprache des Nutzers.

## Kontext

Matts Setup-Skill fragt einmal ab, wo Issues getrackt werden, und schreibt das nach
`docs/agents/issue-tracker.md`; alle Skills lesen nur diese Datei. Adrian will dasselbe
für den Coaching-Verlauf. Recherchen: `docs/research/2026-11-17-ablage-bibliothek-office-assistent.md`,
`docs/research/2026-11-22-ablagen-coaching-verlauf.md` (Branch `research/ablagen-coaching-verlauf`).

Der Nutzer arbeitet oft mit mehreren Agenten, und Desktop-Apps wie Claude Desktop oder
OpenWork lesen meist nur den Ordner, in dem sie geöffnet sind.

## Entscheidung

- **Arbeitsordner:** Alles liegt in einem Ordner (Arbeitsname `Mentor/`), in dem der Nutzer
  jeden Agenten öffnet. Die Ablage-Anleitungen liegen dort in einem **sichtbaren** Unterordner
  (Arbeitsname `einstellungen/`). Jeder Agent liest dieselben Dateien, keine Kopie je Agent.
- `/setup` schreibt in Version 1 vier Dateien als Prosa:
  - `ablage.md`: Coaching-Verlauf (Profil, Tagebuch, Entwicklungsplan, Umfrage-Auswertung)
  - `werkzeuge.md`: ersetzt `office.md`; Dokumente und Folien, Tabellen, Notizen, Besprechungen,
    Cloud-Freigabe (die fünf Setup-Fragen aus mentor-skills-nm6.25)
  - `vorlagen.md`: CI-Folien, Briefe, Mail-Bausteine
  - `einstellungen.md`: Nutzersprache (ADR 0008) und Paket-Vermerk von `/ai-access`
  - `bibliothek.md` entsteht erst mit der Bibliothek (nach Version 1).
- **Fehlt die Anleitung** im aktuellen Ordner, sagt der Skill in einem Satz, dass der Agent im
  Arbeitsordner geöffnet oder `/setup` gestartet werden soll. Er sucht nicht auf der Platte und
  legt nichts neu an.
- **Leichter Modus:** `/setup` gibt einen kurzen Block (Sprache, Werkzeuge) aus, den der Nutzer in
  die Projekt-Anweisungen des Chats kopiert. Eine Ablage gibt es dort nicht.
- **Voreinstellung der Ablage:** Markdown-Ordner im Arbeitsordner (Arbeitsname `verlauf/`), eine
  Datei je Eintrag, Datum und Art als Kopfzeilen. So durchsuchen alle Agenten den Verlauf mit
  ihrer eingebauten Volltextsuche.
- **Mitgelieferte Vorlagen:** Markdown-Ordner, Obsidian, Nextcloud (alle im Kern ein
  Markdown-Ordner). Frei nach Beschreibung: Outline, Git/GitHub, Joplin, Anytype, Notion und
  alles andere. Mit Begründung abraten, aber nicht verbieten: Confluence, Google Docs, OneNote,
  Apple Notizen, Logseq.
- **Excel und CSV nie für den Coaching-Verlauf**, nur für Daten (Fließtext passt nicht in Zellen).
- **Datenlage bei jeder Wahl:** `/setup` nennt zu jeder gewählten Ablage, wo die Daten liegen und
  bei welchem Anbieter (der Hinweis kommt aus dem Datenschutz-Baustein, mentor-skills-nm6.8).
- Skills enthalten keinen Code je Ablageort, nur den Verweis auf die Anleitung.

## Folgen

- Outline verliert seine Vorlage gegenüber dem Stand vom 17.11.2026: Die Cloud-Version speichert
  laut Vertrag in den USA, nur selbst gehostet ist sie gut. Nextcloud kommt als EU-Cloud dazu.
- Liegt der Arbeitsordner in OneDrive oder iCloud, liegt auch der Verlauf in der Cloud. Die
  Vorlage für den Markdown-Ordner nennt das und rät zu „immer auf dem Gerät behalten“.
- Wer den Agenten außerhalb des Arbeitsordners startet, muss ihn neu öffnen.
- Die endgültigen (englischen) Datei- und Ordnernamen legt mentor-skills-nm6.7 fest.
- Semantische Suche im Verlauf (nach Bedeutung statt Wort) ist nicht Teil von Version 1.
