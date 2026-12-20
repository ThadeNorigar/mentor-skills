# Recherche: Lizenzen der Office-Skills docx, xlsx, pdf, pptx

Stand 18.11.2026. Ticket `mentor-skills-nm6.12`. Gesamt-Confidence 90 %.
Keine Rechtsberatung: Das hier ist eine Faktenlage aus Primärquellen, keine juristische Prüfung.

Geprüfter Stand: `anthropics/skills` Commit `e4bb5d9` (16.11.2026),
`anthropics/knowledge-work-plugins` Commit `b4c9a4e` (18.11.2026).

## Kurzantwort

- `docx`, `xlsx`, `pdf` und `pptx` stehen **alle unter Apache 2.0**. Die vier Dateien
  `skills/<name>/LICENSE.txt` sind byte-gleich (MD5 `17579251…`) und enthalten den
  unveränderten Apache-2.0-Text.
- **Das ist neu.** Bis zum 06.11.2026 galt eine proprietäre Lizenz, die Kopieren,
  Weitergeben und Bearbeiten ausdrücklich verbot. Ältere Klone, Forks und Blogartikel
  zeigen noch diesen Stand.
- Empfehlen und per Installationsanleitung einbinden ist unproblematisch; eine Kopie
  (Vendoring) wäre mit Apache-Pflichten möglich, wird aber nicht empfohlen.
- `anthropics/knowledge-work-plugins`: Apache 2.0 im Wurzelverzeichnis und in den
  Anthropic-Plugins; die Partner-Plugins (Apollo, Tribe AI, Slack, Zoom) stehen unter MIT.

## Belege

### Aktuelle Lizenz der vier Office-Skills

| Skill | Datei | Inhalt |
|---|---|---|
| docx | [skills/docx/LICENSE.txt](https://github.com/anthropics/skills/blob/main/skills/docx/LICENSE.txt) | Apache License 2.0 |
| xlsx | [skills/xlsx/LICENSE.txt](https://github.com/anthropics/skills/blob/main/skills/xlsx/LICENSE.txt) | Apache License 2.0 |
| pdf | [skills/pdf/LICENSE.txt](https://github.com/anthropics/skills/blob/main/skills/pdf/LICENSE.txt) | Apache License 2.0 |
| pptx | [skills/pptx/LICENSE.txt](https://github.com/anthropics/skills/blob/main/skills/pptx/LICENSE.txt) | Apache License 2.0 (erneut geprüft) |

- Jede `SKILL.md` verweist im Frontmatter mit `license: Complete terms in LICENSE.txt`
  auf diese Datei ([docx/SKILL.md](https://github.com/anthropics/skills/blob/main/skills/docx/SKILL.md)).
- Das README sagt wörtlich: „These are also open source (Apache 2.0)“
  ([README](https://github.com/anthropics/skills/blob/main/README.md), Zeile 20).
- Das Repo selbst hat **keine** Wurzel-`LICENSE`; die GitHub-API meldet `"license": null`
  ([API](https://api.github.com/repos/anthropics/skills)). Die Lizenz gilt also je
  Skill-Ordner, nicht pauschal fürs Repo. Für andere Skills dort jeweils die eigene
  `LICENSE.txt` prüfen.

### Die Umstellung am 06.11.2026

- Commit [`2c5958e`](https://github.com/anthropics/skills/commit/2c5958ecac7cee2b583967a2c4981d0f4a75c579),
  „Move Office skills to the Apache 2.0 license (#2146)“: „docx, pdf, pptx and xlsx now
  use the same Apache 2.0 license as most other skills here“.
- Vorher ([docx/LICENSE.txt bei `ef74077`](https://github.com/anthropics/skills/blob/ef740771ac901e03fbca3ce4e1c453a96010f30a/skills/docx/LICENSE.txt)):
  „© 2025 Anthropic, PBC. All rights reserved.“ Nutzung nur im Rahmen der Anthropic-Dienste;
  verboten waren unter anderem Kopien außerhalb der Dienste, Bearbeitungen und
  „Distribute, sublicense, or transfer these materials to any third party“.
- Folge: Die Aussage in `2026-11-17-ablage-bibliothek-office-assistent.md` (pptx Apache 2.0)
  stimmt und gilt jetzt belegt auch für docx, xlsx und pdf.

### knowledge-work-plugins

- Wurzel-[LICENSE](https://github.com/anthropics/knowledge-work-plugins/blob/main/LICENSE):
  Apache 2.0; GitHub-API: `spdx_id: Apache-2.0`
  ([API](https://api.github.com/repos/anthropics/knowledge-work-plugins)).
- Eigene `LICENSE` je Plugin. Stichprobe Apache 2.0: `productivity`, `data`, `pdf-viewer`,
  `partner-built/common-room`, `bio-research/skills/scvi-tools`.
- MIT mit eigenem Rechteinhaber: `partner-built/apollo` (Apollo.io), `partner-built/brand-voice`
  (Tribe AI), `partner-built/slack` (Slack Technologies), `partner-built/zoom-plugin`
  (Zoom Video Communications).
- Das Repo enthält **keine** docx/xlsx-Skills; `pdf-viewer` ist ein eigenes Plugin
  (Ansicht, Formular, Signatur über MCP), kein Ersatz für den `pdf`-Skill.

## Was das für mentor-skills (MIT, ADR 0008) heißt

**Empfehlen und Installationsanleitung (ADR 0006, Skill-Katalog):** zulässig. Ein Link
plus Installationsbefehl gibt keinen fremden Code weiter; Apache 2.0 stellt dafür keine
Bedingungen. Auch unter der alten Lizenz wäre reines Verlinken kein Weitergeben gewesen.
Confidence 95 %.

**Kopie im eigenen Repo (Vendoring):** nach Apache 2.0 Abschnitt 4 erlaubt, mit Pflichten:
Lizenztext beilegen, Urheber- und Hinweisvermerke behalten, geänderte Dateien als geändert
kennzeichnen. Apache-Code darf in einem MIT-Projekt liegen, die kopierten Dateien bleiben
aber Apache 2.0; das Gesamtprojekt ist dann nicht mehr „reines MIT“. Confidence 85 %.

**Restrisiken bei einer Kopie:**
- `skills/docx/scripts/office/schemas/` enthält XSD-Schemas aus ISO/IEC 29500
  ([Baum](https://github.com/anthropics/skills/tree/main/skills/docx/scripts/office/schemas)).
  Eine gesonderte Lizenzangabe dafür habe ich nicht gefunden. Wie die Normungsgremien die
  Weitergabe regeln, ist hier nicht geprüft. Confidence 50 %, dass das unkritisch ist.
- `THIRD_PARTY_NOTICES.md` im Wurzelverzeichnis nennt Fremdkomponenten (FFmpeg unter GPL v3,
  imageio, Pillow, Schriften unter OFL) ([Datei](https://github.com/anthropics/skills/blob/main/THIRD_PARTY_NOTICES.md)).
  Welchem Skill sie zugeordnet sind, steht dort nicht; den Office-Skills nach Dateibaum
  eher nicht (Confidence 70 %).
- Eine Kopie veraltet: Anthropic pflegt die Skills aktiv weiter, die Lizenz hat sich gerade
  erst geändert und könnte sich wieder ändern.

## Empfehlung

- Skill-Katalog: `docx`, `xlsx`, `pdf`, `pptx` aus `anthropics/skills` **empfehlen und per
  Anleitung installieren**, nicht kopieren. Passt zu ADR 0006 und hält das Repo bei reinem MIT.
- Im Katalog Lizenz und Prüfdatum je Eintrag vermerken („Apache 2.0, geprüft 18.11.2026“),
  weil sich die Lizenz eben erst geändert hat.
- Partner-Plugins aus `knowledge-work-plugins` je Plugin prüfen; MIT und Apache sind beide
  unproblematisch für Empfehlungen.

## Offene Punkte

- Lizenzlage der ISO/IEC-29500-Schemas, falls jemals kopiert werden soll.
- Andere Skills in `anthropics/skills` (außer den vier) wurden nicht einzeln geprüft.
