# Recherche: Deutsche KI-Plattformen mit Abo pro Nutzer als Paket?

Stand 19.11.2026. Ticket `mentor-skills-nm6.20`. Baut auf `2026-11-19-dsgvo-pakete.md`
(`docs/research/2026-11-19-dsgvo-pakete.md`), `2026-11-18-ki-zugang-eu.md` (`docs/research/2026-11-18-ki-zugang-eu.md`),
`2026-11-19-kosten-pakete.md` (`docs/research/2026-11-19-kosten-pakete.md`) und `2026-11-19-desktop-oberflaechen.md`
(`docs/research/2026-11-19-desktop-oberflaechen.md`) auf. Alle Quellen am 19.11.2026 abgerufen; „Suche" heißt: nur als
Suchergebnis gesehen, nicht geöffnet. Die Seiten wurden über ein Abruf-Werkzeug gelesen, das sie
zusammenfasst; Zitate sind darum nahezu, aber nicht garantiert wörtlich. **Keine Rechtsberatung.**
Gesamt-Confidence 70 %.

## Kurzantwort

- **Zwei Anbieter laden unsere Skills direkt:** **meinGPT** („The format is the open Agent Skills
  standard") und **Langdock** (Import „in SKILL.md format or packaged as a .zip"). Beide führen
  Skript-Dateien in einer Sandbox aus und binden Remote-MCP-Server an. Sonst niemand gefunden.
- **Beide schließen Verbraucher aus.** Selbständige und Firmen dürfen buchen, eine angestellte
  Führungskraft, die privat für sich coacht, nicht. Das ist die größte Hürde, keine technische.
- **Was fehlt:** Ablage in einem lokalen Ordner und lokale MCP-Server (Bibliothek). Ablage geht nur
  per Download oder über eine Cloud-Anbindung.
- **Telekom, Aleph Alpha, mittwald, neuroflash, IONOS GPT:** kein Kandidat. Konzernprodukt, reine
  API, Marketing-Werkzeug oder Chat ohne Assistenten.
- **Empfehlung:** Kein fünftes Paket in der jetzigen Definition („alle nötigen Fähigkeiten").
  **Langdock** (vor meinGPT) als **leichter Modus mit Skills** und als Antwort auf die
  Einstiegsfrage „freigegebene Firmen-KI". Hochstufen zum fünften Paket nur, wenn ein Prototyp-Test
  Ablage über eine Cloud-Anbindung und Presidio in der Sandbox bestätigt. Confidence 70 %.

**Begriff „leichter Modus":** Im Glossar auf `main` noch nicht definiert. Hier verwendet als: die
Skills laufen als Anweisungen in einem Chat-Assistenten, ohne lokale Ablage, ohne lokale Skripte und
ohne lokalen MCP. Der Nutzer speichert Ergebnisse selbst. Sollte ins Glossar.

## Was mentor-skills braucht (aus `docs/research/2026-11-19-dsgvo-pakete.md`)

S = `SKILL.md` laden, A = Ablage in frei gewähltem Ordner schreiben, P = Skripte ausführen
(Presidio per `uv run`), M = MCP, lokal für die Bibliothek, K = ohne Kommandozeile bedienbar.

## Vergleichstabelle

Preise netto je Nutzer und Monat. Legende: ja / teils / nein / ? (nicht belegt).

| Anbieter | S | A | P | M | K | Modelle, Region | Training aus | AVV | Preis 1 Person | Verbraucher? | API aus Abo |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Langdock** | **ja**, ZIP | teils (Download, Integrationen ?) | ja, Sandbox | teils: Remote ja, lokal nein | ja (Web, Desktop, Mobil) | GPT, Claude, Gemini, Mistral; Azure EU, einige Modelle nicht EU | ja (AGB § 9.2) | automatisch (§ 16) | **29 €** monatl., 23,20 € jährl., ab 1 Platz | **nein**, nur B2B | nein: API extra nach Verbrauch, OpenAI-kompatibel |
| **meinGPT** (SelectCode) | **ja**, Standard ausdrücklich | teils (Download) | ja, Sandbox Frankfurt, ohne Internet | teils: Remote ja, lokal nur Beta-Zusatz ab 225 € | ja (Web) | OpenAI, Anthropic, Google; mit AVV 2.0 alle in EU | ja | AVV 2.0 | **18 €** + Modellbudget (z. B. 9 €) ≈ **27 €**, Jahresvertrag | **nein**, nur § 14 BGB | **ja**: OpenAI-kompatibel, zahlt aus Modellbudget |
| Logicc | nein ? | teils | ? | ? | ja (Web) | gespeichert DE, verarbeitet EU | ? | ? | 29,90 € | nein (Suche) | ja, auch für Claude Desktop, +15 % |
| nuwacom | „Skills", Format ? | ? | ? | ? | ja | Azure Europa | ? | ja (Suche) | 25 € jährl. | ? | ? |
| nele.ai | nein | teils (Export) | nein ? | nein ? | ja (Web) | GPT (Azure EU), Claude (EU), Mistral; auch US-Varianten | ja | Vorlage, Kunde schließt ab | Guthaben ab 10 €, keine Platzgebühr | **nein** | Schlüssel ja, Format ? |
| neuroflash | nein | nein | nein | nur als Server | ja | Server DE | ja | ? | 42 € jährl. | ja | nur eigene Dienste |
| Telekom Business GPT | nein | nein | nein | nein | mittel | GPT auf Azure | ? | ? | **650 €** Paket + 1.700 € Einrichtung | nur Geschäftskunden | ja, OpenAI-API im Paket |
| IONOS GPT | nein | nein | nein | nein | ja | EU-Rechenzentren | ja | ? | UK 5 £; DE ? | ? („Unternehmen, Selbstständige") | nein |
| Aleph Alpha / PhariaAI | nein | – | – | – | Selbstbetrieb | eigene Installation | – | – | auf Anfrage | nein | – |
| mittwald AI Hosting | nein | – | – | – | nein (Open WebUI selbst betreiben) | offene Modelle | ja | ? | ? | ? | ist nur API |
| *Vergleich: Mistral Vibe Team* | ja | unklar | teils | teils | ja | Mistral, EWR | **Schalter nötig** | DPA | 24,99 € | Pro ja, Team ? | Plan-Schlüssel |

Le Chat/Vibe-Werte aus `docs/research/2026-11-19-dsgvo-pakete.md` und `docs/research/2026-11-19-desktop-oberflaechen.md`, hier nicht neu geprüft.

## Langdock

1. **Skills:** „Yes, if they're in SKILL.md format or packaged as a .zip." ZIP bis 25 MB, entpackt
   20 MB, 30 aktive Skills je Nutzer, Admins erzwingen bis 8 für alle [LD1]. Preisseite listet
   „Custom agents, skills and integrations" schon im kleinsten Tarif Core [LD2]. Confidence 90 %.
   **Übrig bliebe:** alle Coaching-Skills als Anweisungen; Ablage nur als Download oder über eine
   Integration; Bibliothek nur als Auszüge (ADR 0005 Fallback). Geschätzt 70 % des Skillsets
   (eigene Schätzung, Confidence 55 %).
2. **Skripte, Ablage, MCP:** „Scripts do not run on their own. When the Skill is in use, Langdock can
   run them in a sandbox." Wo die Sandbox läuft: nicht angegeben [LD1]. Datenanalyse erzeugt „Excel,
   CSV, Word, PDF, JSON, and text files" [LD3]. Remote-MCP mit OAuth laut Doku [LD4, Suche];
   lokaler MCP nicht gefunden. Ob Presidio mit deutschem spaCy-Modell in der Sandbox installierbar
   ist: offen (Confidence 40 %).
3. **Modelle, Region, AVV, Training:** GPT, Claude, Gemini, Mistral [LD2]. „Hosted via Microsoft
   Azure on servers inside the EU", für „most models (configurable)" [LD5]: Nicht-EU-Modelle
   muss der Admin abschalten. AVV „is automatically concluded" (§ 16), „Langdock does not use
   Customer Content to develop, train or improve AI Models" (§ 9.2) [LD6]. Confidence 85 %.
4. **Preis:** Core 29,00 € monatlich, 23,20 € jährlich, „All prices exclude VAT", Staffel ab Platz 1,
   7 Tage Test ohne Kreditkarte [LD2]. **Nur Unternehmen:** „directed exclusively at business
   customers and not at consumers" (§ 1.2) [LD6]. Confidence 90 %.
5. **Bedienung:** Web, Desktop (Mac, Windows), Mobil [Suche, 80 %]. Agenten-Editor ohne Code.
   Für Führungskräfte gut, nachdem jemand den Arbeitsbereich einmal eingerichtet hat.
6. **API:** eigenes Produkt, „API pricing applies only to the API product" [LD2]; OpenAI-kompatibler
   EU-Endpunkt [LD7]. In OpenWork technisch nutzbar, kostet aber zusätzlich nach Verbrauch.

## meinGPT (SelectCode GmbH)

1. **Skills:** „The format is the open Agent Skills standard", Ordner mit `SKILL.md`, `scripts/`,
   `references/`, `assets/`. Upload als ZIP; Grenzen 10 MB ZIP, 200 Dateien, `SKILL.md` 64 KB,
   bis 50 Skill-Beschreibungen je Antwort [MG1]. Skills laufen nur in Assistenten. Confidence 95 %.
   Übrig bliebe dasselbe wie bei Langdock, rund 70 %.
2. **Skripte, Ablage, MCP:** Skripte brauchen die Code-Sandbox, sonst nur Anweisungen;
   `requirements.txt` wird automatisch installiert [MG1]. Sandbox: „Frankfurt, Germany (Unikraft
   Cloud)", Python und JavaScript, 1 GB RAM, höchstens 5 Minuten je Befehl, „No outbound internet
   access", Dateien kommen als Download zurück [MG2]. Ab welchem Tarif: nicht angegeben. 1 GB RAM
   ist für Presidio mit großem spaCy-Modell knapp (eigene Einschätzung, Confidence 50 %).
   Remote-MCP unter „Settings → Connectors"; lokale MCP-Server nur über Outpost, „Private Beta",
   ab 225 € [MG3][MG4].
3. **Modelle, Region, AVV, Training:** „With DPA 2.0, all AI models run in the EU"; Plattform
   „primarily in Germany, with a German provider (Hetzner)"; „MeinGPT does not use your prompts,
   uploaded documents … to train AI models" [MG5]. Welche Modellhersteller genau: Unterauftragnehmer-
   liste, nicht geöffnet (Suche: OpenAI, Anthropic, Google, 70 %).
4. **Preis:** 18 € je Nutzer (1–50) bei Jahreszahlung, „enthalten bereits 10 % Jahresrabatt"; FAQ
   nennt 20 €. „Die Lizenz enthält keine Modellkosten", Budget z. B. 9 € je Nutzer, „1 Credit
   entspricht 0,01 €"; Regler ab 1 Nutzer [MG4]. AGB: „ausschließlich an Unternehmer im Sinne von
   § 14 BGB", Verbraucher „ausgeschlossen"; Standardlaufzeit ein Jahr, drei Monate Kündigungsfrist,
   Testlizenz bis 7 Tage [MG6]. Eine Einzelperson zahlt also rund 27 € im Monat bei einem Jahr
   Bindung (Confidence 75 %).
5. **Bedienung:** Web-App mit Assistenten-Editor; Desktop- oder Mobil-App nicht gefunden.
6. **API:** persönlicher Schlüssel, OpenAI-kompatibel unter `app.meingpt.com/api/openai/v1`, auch
   für Coding-Agenten [MG7]. Läuft gegen das Modellbudget, also aus dem Abo (Confidence 70 %).
   **Damit einziger Kandidat, der Abo und OpenWork verbindet.**

## Weitere Kandidaten, kurz

- **Logicc (Hamburg):** Business 29,90 €, „Gespeichert in Deutschland, verarbeitet in der EU",
  7 Tage Test [LG1]; nur Geschäftskunden [LG2, Suche]. Skills, MCP, Sandbox im Chat nicht gefunden.
  Bemerkenswert: Der Logicc-API-Schlüssel funktioniert in **Claude Desktop und Cowork** über
  `api.logicc.cloud/anthropic`, mit „Logicc-Aufschlag von 15 Prozent" [LG3]. Das wäre ein Paket 1
  ohne AWS-Konto, aber **wo die Claude-Modelle laufen, sagt die Seite nicht**. Eigenes Ticket wert.
- **nuwacom:** Business 25 € bei Jahreszahlung, Azure Europa [NW1]; „Skills" erwähnt, Format nicht
  belegt. AVV v5 [NW2, Suche].
- **nele.ai (GAL Digital):** Assistenten mit Wissen, kein `SKILL.md`, kein Code, kein MCP gefunden.
  Keine Platzgebühr, Guthaben ab 10 € [NE1]. „Verbrauchern ist die Inanspruchnahme und die Nutzung
  von nele.ai untersagt" (Ziff. 3.2), Training „grundsätzlich nicht" (Ziff. 4.4) [NE2].
- **neuroflash:** heute Marketing-Werkzeug mit „Digital Twins", keine allgemeine Chat-Plattform;
  42 € jährlich, Server in Deutschland, Verbraucher erlaubt [NF1][NF2]. Passt fachlich nicht.
- **Telekom:** Business GPT Paket M „650,00" monatlich, 12 Monate, Einrichtung „1.700,00", nur
  GPT auf Azure, nur Dokumenten-Upload, OpenAI-API im Paket [TK1]. Magenta AI für Privatkunden ist
  Perplexity [Suche]. T-Systems AI SmartChat und LLM Hub: Konzernprodukte, LLM Hub ab 1.000 €
  Mindestumsatz [TK2][TK3].
- **Aleph Alpha / PhariaAI:** Selbstinstallation (Helm-Chart), kein Abo; Übernahme durch Cohere
  läuft [AA1; Übernahme nur Suche, 75 %].
- **mittwald:** nur OpenAI-kompatible API zu einem Hosting-Vertrag, offene Modelle, Open WebUI
  zum Selbstbetrieb [MW1][MW2]. Inhalt wird nicht gespeichert [MW3].
- **IONOS GPT:** einziger Chat für Einzelne: UK „£5 per month excl. VAT", Daten „never used for AI
  training" [IO1]; in Deutschland fester Tarif ohne Chatlimit, Preis nicht gefunden [IO2]. Keine
  eigenen Assistenten, kein Code, keine API gefunden. Höchstens einfacher Chat.
- **innoGPT:** wirbt mit MCP, Code Interpreter und API, „(most) AI models are hosted in Europe" [IG1];
  keine Preisseite, Skills nicht gefunden. Bei Bedarf nachprüfen.
- **CompanyGPT (innFactory, 506.ai):** Festpreise ab 14.990 € bzw. Pauschale für 50 Nutzer, für
  Einzelne ungeeignet [CG1].

## Bewertung

**Warum kein volles fünftes Paket:** Ein Paket soll „alle nötigen Fähigkeiten" abdecken (Glossar).
Langdock und meinGPT fehlen A (lokaler Ordner) und M lokal (Bibliothek). Dazu schließen beide
Verbraucher aus; ein Teil der Zielgruppe darf sie gar nicht buchen. Confidence 75 %.

**Warum trotzdem wertvoll:**

- Die Skills laufen ohne Umbau, im Browser, ohne Installation, mit EU-Hosting, AVV und
  Trainingsausschluss. Das ist der einfachste Weg aller bisher geprüften Pakete.
- Für die Einstiegsfrage „freigegebene Firmen-KI" (ADR 0009): Hat die Firma Langdock oder meinGPT,
  ist das der richtige Weg, ohne neues Konto.
- Preislich liegen beide bei 23–29 € für eine Person, also unter Claude Team und Vibe Team (je 46 €
  wegen zwei Plätzen, `docs/research/2026-11-19-kosten-pakete.md`). Mindestplätze: keine.

**Langdock vor meinGPT:** monatlich kündbar statt ein Jahr Bindung mit drei Monaten Frist, Desktop-
und Mobil-App, Modellnutzung im Platzpreis (Confidence 65 %, Fair-Use-Grenzen nicht geprüft).
meinGPT punktet mit dem ausdrücklichen Standard, deutscher Sandbox und API aus dem Abo.

**Empfehlung (Confidence 70 %):**

1. **Leichter Modus mit Skills:** Langdock Core, Alternative meinGPT. Nur für Selbständige und
   Firmenkunden. Die Ablage-Anleitung braucht eine Variante „Download" bzw. „Cloud-Anbindung"
   (ADR 0003), die Bibliothek die Auszüge-Variante (ADR 0005).
2. **Prototyp-Test in den 7-Tage-Tests:** Skillset als ZIP laden, Check-in durchspielen, Presidio
   per Sandbox, Ablage über eine Notion- oder OneDrive-Anbindung. Besteht Langdock, wird es das
   **fünfte Paket „ohne Installation, nur für Selbständige und Firmen"**.
3. **Für Verbraucher** bleibt kein deutscher Abo-Anbieter mit Skills. Weiter Paket 1–4.
4. **Eigenes Ticket:** Logicc als Claude-Gateway für Claude Desktop (Region klären). Wäre Paket 1
   ohne AWS.

## Offen

- Fair-Use-Grenzen im Langdock-Platzpreis; ab welchem meinGPT-Tarif die Sandbox gilt.
- Wo die Langdock-Sandbox läuft; ob Presidio mit deutschem Modell in 1 GB RAM bzw. ohne Internet läuft.
- Ablage über Cloud-Anbindung (Notion, OneDrive) aus einem Skill heraus: nur im Test klärbar.
- IONOS-GPT-Preis in Deutschland und Verbraucherklausel.
- Gilt eine angestellte Führungskraft, die über die Firma bucht, als Unternehmer? Bei Firmenbuchung
  ja (Firma ist Vertragspartner); privat nein. Keine Rechtsberatung.

## Quellen (abgerufen 19.11.2026)

- [LD1] Langdock Skills-FAQ: https://docs.langdock.com/en/using-langdock/guides/skills/faq
- [LD2] Langdock Preise: https://www.langdock.com/pricing
- [LD3] Langdock Datenanalyse: https://docs.langdock.com/en/using-langdock/chat/tools/data-analysis
- [LD4] Langdock MCP: https://docs.langdock.com/resources/integrations/mcp (Suche)
- [LD5] Langdock Sicherheit: https://langdock.com/security
- [LD6] Langdock AGB: https://langdock.com/terms
- [LD7] Langdock Completion API: https://docs.langdock.com/en/developer/completion-api/completion-overview
- [MG1] meinGPT Skills: https://meingpt.com/en/docs/platform/skills
- [MG2] meinGPT Code-Sandbox: https://meingpt.com/en/docs/platform/code-sandbox
- [MG3] meinGPT eigene MCP-Server: https://meingpt.com/en/docs/integrations/custom-mcp-server
- [MG4] meinGPT Preise: https://meingpt.com/preise
- [MG5] meinGPT Datensicherheit: https://meingpt.com/en/docs/privacy-security/faq-data-security
- [MG6] meinGPT AGB: https://meingpt.com/agb
- [MG7] meinGPT OpenAI-kompatible Clients: https://meingpt.com/en/docs/integrations/openai-compatible-clients
- [LG1] Logicc Preise: https://www.logicc.com/preise
- [LG2] Logicc AGB: https://www.logicc.com/fr-fr/legal/agb (Suche)
- [LG3] Logicc API in Claude Desktop: https://help.logicc.com/docs/api/claude-desktop-und-claude-code-mit-der-logicc-api
- [NW1] nuwacom Preise: https://nuwacom.com/en/pricing
- [NW2] nuwacom AVV v5: https://nuwacom.ai/wp-content/uploads/2026/01/DE_20251027-Nuwacom-Online-Data-Processing-Agreement-v5.pdf (Suche)
- [NE1] nele.ai Preise: https://www.nele.ai/preise
- [NE2] nele.ai Nutzungsbedingungen: https://www.nele.ai/de/nutzungsbedingungen ; Modelle: https://www.nele.ai/de/ki-modelle
- [NF1] neuroflash Preise: https://neuroflash.com/pricing/
- [NF2] neuroflash AGB: https://neuroflash.com/terms/
- [TK1] Telekom Leistungsbeschreibung Business GPT M & L, Stand 31.08.2026: https://www.telekom.de/agb/downloads/56509.pdf
- [TK2] T-Systems AI SmartChat Flyer 01/2026: https://www.t-systems.com/resource/blob/1132850/8ae28a850f32e8341cf504b63556f64a/DL-Flyer-AI-SmartChat-DE-01-2026.pdf
- [TK3] T-Systems LLM Hub Tarife: https://docs.llmhub.t-systems.net/de/v1-2-0/plans/
- [AA1] Aleph Alpha PhariaAI Doku: https://docs.aleph-alpha.com/phariaai-home/latest/index.html
- [MW1] mittwald AI Hosting: https://developer.mittwald.de/docs/v2/platform/aihosting/introduction/
- [MW2] mittwald Open WebUI: https://developer.mittwald.de/docs/v2/platform/aihosting/examples/openwebui/
- [MW3] mittwald Datenschutz: https://developer.mittwald.de/docs/v2/platform/aihosting/access-and-usage/data-protection/
- [IO1] IONOS GPT UK: https://www.ionos.co.uk/momentum/ionos-gpt
- [IO2] IONOS Digitalguide „Was kostet KI": https://www.ionos.de/digitalguide/e-mail/e-mail-technik/was-kostet-ki/
- [IG1] innoGPT: https://www.innogpt.de/en
- [CG1] innFactory KI-Plattform: https://innfactory.ai/de/leistungen/ki-plattform/
