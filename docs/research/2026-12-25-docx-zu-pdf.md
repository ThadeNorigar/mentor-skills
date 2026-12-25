# Recherche: Von der Word-Vorlage zum PDF, je Agent und Rechner

Stand 25.12.2026. Ticket `mentor-skills-83b.3`, Epic `mentor-skills-83b` (Backoffice,
Spec `docs/specs/2026-12-16-backoffice.md`, Abschnitt Dokumente). Gesamt-Confidence 80 %.
Quellen: Herstellerdoku, Repos (per `gh api`), dazu ein eigener Probelauf auf Linux.

## Entscheidung

**Vorlage füllen mit `docxtpl`, PDF mit LibreOffice im Headless-Modus, sonst nichts.**

- Ein Skript des Backoffice-Plugins füllt die Word-Vorlage (Jinja-Platzhalter in Word) mit
  `docxtpl` und ruft danach `soffice --headless --convert-to pdf`, je Lauf mit eigenem Profil
  (`-env:UserInstallation=file:///<tmp>`).
- Derselbe Weg gilt für alle Word-Vorlagen der Spec: Angebot und Vertrag für freie
  Mitarbeitende.
- LibreOffice kommt ohne Admin-Rechte auf den Rechner: Windows über LibreOffice Portable,
  macOS als `.app` nach `~/Applications`, Linux über das AppImage (oder Flatpak `--user`,
  wenn Flatpak schon da ist). Ein schon installiertes LibreOffice wird genommen.
- Der `docx`-Skill aus `anthropics/skills` bleibt eingebunden (ADR 0006) für das, was er
  kann: Vorlage anlegen und ändern, Ergebnis als Bild prüfen. Platzhalter füllt er nicht.
  **Abstand zu ADR 0006, offen benannt:** Das Backoffice-Skript ruft für Füllen und PDF nicht
  den Skill, sondern `docxtpl` und `soffice` selbst. Das bleibt im Sinn der ADR („Eigenbau nur,
  wo es nichts gibt“): `docxtpl` ist eine fertige Bibliothek, und der Skill hat keinen
  Füll-Weg. Adrian bestätigt das bei der Umsetzung (`mentor-skills-83b.9`).
- **Nicht** gebaut werden: Word als zweiter Weg, Gotenberg, pandoc. Gründe unten.

### Prüfung gegen die Kriterien vom Bead (Adrian, 25.12.2026)

| Kriterium | LibreOffice + docxtpl | Beleg |
|---|---|---|
| Open Source oder gut gepflegt | beides: MPL 2.0, Release 26.8.4, letzter Push auf den Spiegel `LibreOffice/core` am 25.12.2026; docxtpl LGPL-2.1, 0.20.2 (11/2025), letzter Push 07.07.2026 | [L1], [L2], [L11], [T1], [T3] |
| Keine Admin-Rechte nötig | Windows Portable, macOS `.app`, Linux AppImage; AppImage auf Linux ohne Root geprüft (Server, fehlende Desktop-Bibliotheken ohne Root nachgeholt) | [L3], [L5], Probelauf |
| Kein US-Clouddienst als Pflicht (ADR 0010) | läuft vollständig lokal, kein Konto, kein Netz | Probelauf |
| Windows, macOS, Linux | alle drei; macOS und Windows nicht selbst geprüft | [L3], [L5] |

Word über COM besteht das dritte Kriterium und das erste nur, wenn man Word selbst als gut
gepflegt zählt (proprietär; der Python-Wrapper docx2pdf hat seit 12/2021 kein Release). Es
fällt beim vierten durch (kein Linux) und setzt eine gekaufte Word-Lizenz voraus. Als zweiter Weg verdoppelt es die
Fehlerfälle, ohne einen Rechner zu erschließen, den LibreOffice nicht schon erreicht.
Confidence für die Entscheidung: 85 %.

## Probelauf (Linux, 25.12.2026)

Auf Asgard (Ubuntu 26.04, ohne Desktop) als normaler Benutzer, ohne `sudo`:

1. `uv venv` mit `docxtpl 0.20.2`, `python-docx 1.2.0`.
2. Vorlage mit python-docx angelegt: Kopfzeile, Fußzeile mit Platzhalter, Überschrift,
   Tabelle mit `{%tr for p in posten %}`, Schrift Calibri.
3. `DocxTemplate(...).render({...})` füllt Nummer, Kunde, Datum, zwei Posten, Summe.
4. Offizielles AppImage (`LibreOffice-fresh.basic-x86_64.AppImage` von LibreItalia,
   verlinkt auf libreoffice.org, LibreOffice 26.2, 296 MB), entpackt mit `--appimage-extract`.
5. `soffice --headless -env:UserInstallation=file://<tmp>/lo-profil --convert-to pdf
   --outdir <tmp> angebot.docx`: PDF in 1,0 s, eine Seite, alle Platzhalter ersetzt,
   Umlaute und Euro-Zeichen korrekt, Kopfzeile, Tabelle und Fußzeile erhalten (gelesen mit
   pypdf, als Bild gerendert und angesehen).
6. Eingebettete Schriften: `Carlito`, `Carlito-Bold`. Auf dem Rechner ist weder Calibri noch
   Carlito installiert (`fc-list`: 0 Treffer); das AppImage bringt Carlito und Caladea in
   `share/fonts/truetype/` selbst mit. Metrisch gleich zu Calibri und Cambria, also keine
   verschobenen Zeilenumbrüche.

**Befund:** Das AppImage braucht Systembibliotheken, die jeder Linux-Desktop hat, ein Server
ohne Desktop aber nicht (hier fehlten `libcairo`, `libcups`, `libXinerama` u. a.). Nachgeholt
ohne Root per `apt download` und `LD_LIBRARY_PATH`. Für das Backoffice zählt der Rechner der
Beraterin mit Desktop; auf einem Server ist das Paket der Distribution der Weg (dort mit Root).
Den Desktop-Fall selbst habe ich nicht geprüft; dass die fehlenden Bibliotheken dort zur
Grundausstattung gehören, ist eine Einschätzung. Confidence 85 %.

Versionen: Das AppImage „fresh“ lag am Probetag noch bei 26.2, LibreOffice Portable zuletzt
gemeldet bei 26.2.4, das Release und Flathub bei 26.8.4.

## Die Wege im Vergleich

| Weg | Lizenz | Pflege | Windows ohne Admin | macOS ohne Admin | Linux ohne Admin | Cloud nötig | Layout-Treue |
|---|---|---|---|---|---|---|---|
| **docxtpl + LibreOffice headless** | LGPL-2.1 / MPL 2.0 | aktiv | ja, Portable | ja (75 %), `.app` | ja, AppImage (Probelauf auf Server) | nein | hoch, Schriften beachten |
| Word über COM / JXA (docx2pdf) | MIT, Word proprietär | docx2pdf zuletzt 12/2021 | nur mit Word | nur mit Word | nein | nein | am höchsten |
| Gotenberg (Docker) | MIT | sehr aktiv | Docker Desktop je Benutzer, WSL2 offen | Docker Desktop | nein, Podman braucht einmal Root | nein | wie LibreOffice |
| pandoc + PDF-Engine | GPL-2.0 | aktiv | ja | ja | ja | nein | niedrig |
| ONLYOFFICE Desktop / DocumentBuilder | AGPL-3.0 | aktiv | nicht portabel / offen | offen | offen | nein | hoch, keine dokumentierte Kommandozeile |
| docx4j + FOP (Java) | Apache 2.0 | aktiv | ja | ja | ja | nein | mittel (70 %) |
| Aspose.Words | proprietär, kostenpflichtig | aktiv | ja | ja | ja | nein | hoch |
| Microsoft Graph `?format=pdf` | Dienst | – | – | – | – | **ja**, OneDrive/SharePoint | sehr hoch |
| unoconv | GPL-2.0 | **archiviert** 2017 | – | – | – | nein | – |

### Warum die anderen nicht

- **Word (COM, JXA, docx2pdf):** Windows: `Word.Application`, `SaveAs2` mit
  `wdFormatPDF = 17` [W1]. macOS: docx2pdf über `osascript` und JXA; Linux:
  `NotImplementedError` [W2]. docx2pdf hat seit 0.1.8 (11.12.2021) kein Release [W2].
  Nur für Rechner mit gekauftem Word, kein Linux. Eine spätere Option „Word, wenn vorhanden“
  bleibt möglich, ist für v1 aber nicht nötig.
- **Gotenberg:** MIT, v9.16.0 vom 17.12.2026, „A Docker-based API for PDF“, nutzt intern
  selbst LibreOffice [G1]. Braucht Docker: Docker Desktop lässt sich unter Windows je Benutzer
  ohne Admin installieren [G2]; ob WSL2 vorher einmal mit Admin aktiviert werden muss, sagt
  die Seite nicht (offen). Rootless Podman auf Linux verlangt einmal Root für
  `/etc/subuid` und `/etc/subgid` [G3]. Ein Container um dasselbe LibreOffice bringt also
  nur zusätzliche Voraussetzungen. Sinnvoll erst bei einem gemeinsamen Server für ein Team.
- **pandoc:** braucht eine PDF-Engine (Standard `pdflatex`) und erhält laut Handbuch „the
  structural elements of a document, but not formatting details such as margin size“ [P1].
  Briefkopf, Kopf- und Fußzeile der Vorlage gingen verloren.
- **ONLYOFFICE:** AGPL-3.0; für Windows keine offizielle portable Ausgabe, der Konverter
  `x2t` hat keine offizielle Kommandozeilen-Doku [O1]. DocumentBuilder ist ein SDK, Installation
  ohne Admin nicht geprüft.
- **docx4j + FOP:** Apache 2.0, braucht nur Java, bildet das Word-Layout aber nur näherungsweise
  ab (Einschätzung 70 %) [D1]. Java ist eine zweite Laufzeit neben Python.
- **Aspose.Words:** kostenpflichtig [A1]. **Microsoft Graph:** Datei muss in OneDrive oder
  SharePoint liegen, US-Cloud, scheidet nach ADR 0010 als Pflicht aus [M1].
- **unoserver / unoconv:** unoconv ist archiviert und verweist auf unoserver [U1]; unoserver
  (MIT, 3.7) ist unter Windows und macOS „as of yet untested“ [U2]. Ein Daemon lohnt sich erst
  bei vielen Umwandlungen; ein Angebot pro Vorgang braucht ihn nicht.

## LibreOffice ohne Admin, je Rechner

| Rechner | Weg | Pfad zu `soffice` (Vorschlag für die Suche im Skript) | Beleg | Confidence |
|---|---|---|---|---|
| Windows | **LibreOffice Portable** von PortableApps.com, „with permission and assistance from The Document Foundation“; neueste gefundene Meldung 26.2.4 vom 09.07.2026 | `<Ordner>\LibreOfficePortable\App\libreoffice\program\soffice.exe` | [L3], [L6] | 80 % Weg, 65 % Pfad |
| Windows | `msiexec /a <msi> TARGETDIR=...` (administrative Installation in einen Benutzerordner) | `<TARGETDIR>\program\soffice.exe` | nur Bugtracker, teils widersprüchlich [L7] | 50 %, nicht empfehlen |
| Windows | normale Installation, falls schon vorhanden | `%ProgramFiles%\LibreOffice\program\soffice.exe` | [L8] | 85 % |
| macOS | DMG öffnen, `LibreOffice.app` nach `~/Applications` ziehen; die DMG ist seit 6.3 notarisiert | `~/Applications/LibreOffice.app/Contents/MacOS/soffice` oder `/Applications/...` | [L9]; ohne Admin nicht offiziell belegt | 75 % |
| Linux | **AppImage** (LibreItalia, Basic/Standard/Full), Datei herunterladen, ausführbar machen | Pfad zur `.AppImage`-Datei | [L5], Probelauf | 85 % (Desktop vorausgesetzt, siehe Probelauf) |
| Linux | Flatpak `flatpak install --user flathub org.libreoffice.LibreOffice` (26.8.4.1, TDF verifiziert), nur wenn Flatpak schon installiert ist (unter Ubuntu nicht Standard; Flatpak selbst nachzuinstallieren braucht Root) | `flatpak run --command=soffice org.libreoffice.LibreOffice` | [L4] | 75 % (Dateizugriff aus dem Flatpak heraus nicht geprüft) |
| Linux | Paket der Distribution, **nur wenn schon installiert** (Installieren braucht Root) | `soffice` im `PATH` | – | 90 % |

Vorschlag für `mentor-skills-83b.9`, nicht beschlossen: Das Skript sucht in dieser Reihenfolge: Pfad aus der Konfiguration des Nutzers, `soffice`
bzw. `libreoffice` im `PATH`, die festen Orte aus der Tabelle. Findet es nichts, sagt es,
wie man LibreOffice ohne Admin-Rechte holt, und erzeugt nur die `.docx`.

## Fallstricke, die das Skript abfangen muss

1. **Eigenes Profil je Lauf.** Läuft LibreOffice schon mit dem Standardprofil, übernimmt die
   offene Instanz den Aufruf und es entsteht kein PDF (85 %). `-env:UserInstallation` mit einem
   temporären Ordner verhindert das; die offizielle Doku nennt die Option und dass LibreOffice
   Schreibrechte auf das Profil braucht [L8]. Der `docx`-Skill macht es genauso [S2].
2. **Schriften.** Calibri und Cambria gibt es nur mit Office. LibreOffice bringt die metrisch
   gleichen Carlito (OFL) und Caladea (Apache 2.0) mit, auch auf Windows und macOS (80 %) [L10];
   im Probelauf eingebettet. Eine Hausschrift der Vorlage muss auf dem Rechner installiert sein,
   sonst ersetzt LibreOffice sie und Umbrüche verschieben sich. Das Skript prüft die
   eingebetteten Schriften des PDFs (pypdf) und warnt bei Ersatz (Vorschlag).
3. **Platzhalter in einem Run.** Word zerteilt Text beim Tippen in mehrere Runs; ein
   zerschnittener `{{ platzhalter }}` wird nicht ersetzt [T2]. Vorlagen der Beispielfirma
   werden mit Prüfung ausgeliefert (jeder Platzhalter gefunden); für eigene Vorlagen meldet das
   Skript nicht ersetzte `{{`.
4. **Zeitbedarf.** Erster Start mit neuem Profil im Probelauf 1,0 s; bei einem Angebot pro
   Vorgang unkritisch.
5. **Linux ohne Desktop:** siehe Befund im Probelauf.

## Je Agent

Das Backoffice arbeitet auf dem Vorgangsordner auf dem Rechner (Spec, Abschnitt „Vorgang als
Ordner im Arbeitsordner“).
Das Skript läuft dort, wo der Agent Skripte ausführt:

| Agent | Wo läuft das Skript | Was nötig ist | Confidence |
|---|---|---|---|
| Claude Code, Codex CLI, OpenCode | auf dem Rechner des Nutzers | Python mit `docxtpl`, LibreOffice nach der Tabelle oben | 90 % (Skriptausführung belegt in `2026-11-19-agenten-matrix.md`) |
| Goose | auf dem Rechner des Nutzers | wie oben | 75 % (in der Agenten-Matrix nicht geführt; `2026-11-21-werkzeuge-setup.md` belegt nur Skills und MCP) |
| Mistral Vibe CLI | auf dem Rechner des Nutzers | wie oben | 70 % (Skriptausführung aus Skills nicht beschrieben, aber `bash`-Tool vorhanden, Agenten-Matrix) |
| Claude Desktop/Cowork | Cowork in einer VM mit freigegebenem Ordner | ob LibreOffice in der VM liegt, ist nicht geprüft; das Sandbox-Shim in `soffice.py` [S2] spricht dafür, dass Anthropic es in Sandboxen betreibt | 55 % |
| Chat-Oberflächen (claude.ai, Vibe Work) | Sandbox ohne Zugriff auf den Vorgangsordner | für das Backoffice nicht vorgesehen | 85 % |

Der Weg ist für alle lokalen Agenten derselbe, weil er nur Python und eine ausführbare Datei
braucht, keine Fähigkeit eines bestimmten Agenten (ADR 0010, Folge „Skills dürfen nichts
voraussetzen, was nur US-Agenten können“).

## Was der docx-Skill dazu beiträgt

Gelesen: `anthropics/skills` Commit `719bc4d` (22.12.2026) [S1].

- PDF entsteht dort mit `python scripts/office/soffice.py --headless --convert-to pdf
  output.docx`, nur zur Sichtprüfung; danach `pdftoppm` zu Bildern.
- `soffice.py` setzt `SAL_USE_VCLPLUGIN=svp`, ein temporäres `UserInstallation`, kappt externe
  Verweise in den `.rels` und baut in Sandboxen ohne `AF_UNIX`-Socket einen `LD_PRELOAD`-Shim
  per `gcc` [S2]. Das Shim ist für die lokalen Rechner der Nutzer nicht nötig und braucht einen
  C-Compiler; das Backoffice ruft `soffice` deshalb selbst und übernimmt nur die zwei
  einfachen Regeln (eigenes Profil, kein Nachladen externer Verweise).
- Abhängigkeiten laut Skill: docx-js (npm), pandoc, LibreOffice, Poppler. Platzhalter füllen
  kennt er nicht, nur Suchen/Ersetzen im XML mit `merge_runs.py` [S1]. Der Weg Vorlage → PDF
  im Backoffice braucht davon nur LibreOffice; docx-js, pandoc und Poppler braucht nur, wer
  Vorlagen mit dem Skill anlegt. Ob sie auf Windows und macOS ohne Admin laufen, ist hier
  nicht geprüft.
- Der Skill `pdf` macht kein PDF aus docx [S3].

Lizenz: alle Office-Skills Apache 2.0 (`2026-11-18-lizenzen-office-skills.md`). `docxtpl`
(LGPL-2.1) wird als Abhängigkeit installiert, nicht ins Repo kopiert; das MIT-Repo bleibt
rein (ADR 0008). Confidence 85 %.

## Offen

- Windows und macOS ohne Admin-Rechte nicht selbst geprüft: Portable-Pfad, Gatekeeper beim
  Start aus `~/Applications`. Gehört als Akzeptanzkriterium an das Umsetzungs-Bead
  (`mentor-skills-83b.9`), mit einem echten Rechner ohne Admin.
- Ob LibreOffice Portable schon als 26.8 erschienen ist (PortableApps.com antwortete mit 403).
- Dateizugriff aus dem Flatpak auf den Vorgangsordner.
- Ob LibreOffice in der VM von Claude Cowork liegt (55 %).
- Den docx-Skill nur für Vorlagen, Füllen und PDF selbst (Abstand zu ADR 0006, siehe
  Entscheidung): von Adrian am 25.12.2026 bestätigt, als Notiz an ADR 0006; umgesetzt in
  `backoffice/angebot.py` (`mentor-skills-83b.9`). Der Probelauf auf Windows und macOS ist ein eigenes
  Bead (`mentor-skills-83b.15`).

## Quellen

- [S1] https://github.com/anthropics/skills/blob/719bc4d770751e89b8937629f83a2f87bcdef070/skills/docx/SKILL.md
- [S2] https://github.com/anthropics/skills/blob/719bc4d770751e89b8937629f83a2f87bcdef070/skills/docx/scripts/office/soffice.py
- [S3] https://github.com/anthropics/skills/blob/719bc4d770751e89b8937629f83a2f87bcdef070/skills/pdf/SKILL.md
- [L1] https://www.libreoffice.org/about-us/licenses/
- [L2] https://www.libreoffice.org/download/download-libreoffice/
- [L3] https://www.libreoffice.org/download/portable-versions/
- [L4] https://flathub.org/apps/org.libreoffice.LibreOffice
- [L5] https://www.libreoffice.org/download/appimage/
- [L6] https://portableapps.com/node/82247
- [L7] https://www.libreoffice.org/bugzilla/show_bug.cgi?id=155408, https://www.libreoffice.org/bugzilla/show_bug.cgi?id=103817
- [L8] https://help.libreoffice.org/latest/en-US/text/shared/guide/start_parameters.html
- [L9] https://bugs.libreoffice.org/show_bug.cgi?id=126409
- [L11] https://github.com/LibreOffice/core (`gh api`: `pushed_at` 2026-12-25)
- [L10] https://bugs.launchpad.net/ubuntu/+source/fonts-crosextra-carlito/+bug/1276252, https://fonts.google.com/specimen/Carlito/about
- [T1] https://pypi.org/project/docxtpl/
- [T2] https://docxtpl.readthedocs.io/en/latest/
- [T3] https://github.com/elapouya/python-docx-template (`gh api`: `pushed_at` 2026-07-07)
- [W1] https://learn.microsoft.com/en-us/office/vba/api/word.saveas2, https://learn.microsoft.com/en-us/office/vba/api/word.wdsaveformat
- [W2] https://github.com/AlJohri/docx2pdf, https://pypi.org/project/docx2pdf/
- [G1] https://github.com/gotenberg/gotenberg
- [G2] https://docs.docker.com/desktop/setup/install/windows-permission-requirements/
- [G3] https://github.com/containers/podman/blob/main/docs/tutorials/rootless_tutorial.md
- [P1] https://pandoc.org/MANUAL.html
- [O1] https://github.com/ONLYOFFICE/DesktopEditors, https://community.onlyoffice.com/t/is-there-a-way-to-run-onlyoffice-as-a-portable-application-for-windows/3981
- [D1] https://github.com/plutext/docx4j
- [A1] https://products.aspose.com/words/python-net/
- [M1] https://learn.microsoft.com/en-us/graph/api/driveitem-get-content-format
- [U1] https://github.com/unoconv/unoconv
- [U2] https://github.com/unoconv/unoserver
