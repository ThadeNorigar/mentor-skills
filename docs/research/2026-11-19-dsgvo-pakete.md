# Recherche: DSGVO-taugliche Pakete aus Agent und Modell

Stand 19.11.2026. Ticket `mentor-skills-nm6.15`. Baut auf `docs/research/2026-11-18-ki-zugang-eu.md`
(`docs/research/2026-11-18-ki-zugang-eu.md`) und `docs/research/2026-11-16-bestehende-skillsets.md` auf.
Nur Herstellerquellen, wo erreichbar; Ausnahmen sind markiert. **Keine Rechtsberatung.**
Gesamt-Confidence 70 %. Mehrere OpenAI- und Google-Seiten blockten den Abruf (403, Captcha);
Aussagen dazu stehen mit niedrigerer Confidence.

## Was mentor-skills vom Agenten braucht

| Kürzel | Fähigkeit | Grundlage |
|---|---|---|
| S | `SKILL.md`-Skills laden | ADR 0002 |
| A | Markdown-Dateien in einen frei gewählten Ordner schreiben (Ablage) | ADR 0003 |
| P | kleine Skripte ausführen, z. B. Presidio per `uv run` | Anonymisierung |
| M | MCP-Server anbinden, lokal (stdio) für die Bibliothek | ADR 0005 |
| K | ohne Kommandozeile bedienbar | Zielgruppe |

## Kurzantwort

| Paket | Datenschutz-Basis | S | A | P | M | K | Kosten/Monat | Einrichtung |
|---|---|---|---|---|---|---|---|---|
| **1. Claude Desktop + AWS Bedrock (EU)** | Verarbeitung in EU-Region bei AWS, AWS-DPA automatisch, Anthropic sieht keine Inhalte | ja | ja | ja | ja | ja | nur Token, geschätzt 10–60 € | hoch, einmalig mit IT-Hilfe |
| **2. Claude Team** | AVV + SCC, kein Training, **Speicherung in den USA** | ja | ja | ja | ja | ja | 2 Plätze × 25 $ = 50 $ | gering |
| **3. Mistral Vibe Team + Desktop-App** | EU-Firma, EWR-Hosting, AVV; **Training-Schalter aus** | ja | unklar | teils | teils | ja | 24,99 € je Platz | gering |
| **4. OpenCode Desktop + Mistral- oder IONOS-API** | EU-Modell, AVV des Modellanbieters; Client läuft lokal | ja | ja | ja | ja | ja (Beta) | nur Token, geschätzt 5–30 € | mittel |

**Empfehlung:** Paket 1 als Standard für alle, die „Daten bleiben in der EU“ brauchen und einmal
IT-Hilfe holen können. Paket 2 als schnellster Weg, wenn US-Speicherung mit SCC für den Nutzer
tragbar ist. Paket 3 und 4 als EU-Alternativen ohne US-Konzern beim Modell, beide erst nach einem
Prototyp-Test mit den echten Skills.

## Paket 1: Claude Desktop auf „Third-Party“ mit AWS Bedrock in der EU

**Was drin ist**

- Die normale Claude-Desktop-App, umgestellt auf einen eigenen Modell-Anbieter. Anthropic
  nennt das „Claude Desktop on 3P“: „the full Claude Desktop experience (Chat, Cowork, and Code,
  including file creation …)“ mit Inferenz beim gewählten Anbieter
  ([Überblick](https://claude.com/docs/third-party/claude-desktop)).
- Modell: Claude (z. B. Sonnet 5.5) über Amazon Bedrock, Region Frankfurt, `eu.`-Profil.

**Datenschutz-Basis**

- „Conversation content goes only to your configured endpoint“; Verläufe liegen lokal auf dem
  Rechner ([Überblick](https://claude.com/docs/third-party/claude-desktop)).
- Bei Bedrock „the cloud provider processes conversation data in the region you select“ (ebd.).
  Für Bedrock sendet die App „no user data, prompts, or completions to Anthropic“ (ebd., Abschnitt HIPAA).
- An Anthropic gehen nur Downloads (VM-Paket, CLI), Absturzberichte, Analyse, Updates und der
  Modellkatalog; alles außer den Downloads lässt sich abschalten (ebd., „Public sector …“).
- AWS-DPA gilt automatisch mit der Nutzung (Service Terms § 1.14.1, siehe Vorgänger-Recherche).
  Modellanbieter haben keinen Zugriff auf Prompts
  ([Bedrock Data protection](https://docs.aws.amazon.com/bedrock/latest/userguide/data-protection.html)).
- Europa wird über Bedrock und Vertex angeboten; „regional endpoints guarantee … storage and
  processing“ in der Region ([Regional Compliance](https://claude.com/regional-compliance)).
- Vorbehalt: Das `eu.`-Profil verteilt auf mehrere EU-Regionen; ob Zürich oder London dazugehören,
  ist nicht geprüft (Confidence 60 %, aus Vorgänger-Recherche). Wer das ausschließen will, legt
  ein Application Inference Profile für eine Region an
  ([AWS-Blog](https://aws.amazon.com/blogs/machine-learning/enforcing-data-residency-with-single-region-claude-code-on-amazon-bedrock)).
- AWS ist ein US-Konzern. Die Folgen (US-Zugriffsrechte) bewertet diese Recherche nicht.

**Fähigkeiten**

- S: Nutzer können Skills „create and upload“ und Plugins installieren
  ([Extensions](https://claude.com/docs/third-party/claude-desktop/extensions.md), „User extensions“).
- M: „add local MCP server processes from Settings → Developer“ (ebd.). Remote-MCP nur über Plugins.
- A: Ordnerzugriff über erlaubte Arbeitsordner (`allowedWorkspaceFolders`,
  [Konfiguration](https://claude.com/docs/third-party/claude-desktop/configuration)).
- P: In Cowork laufen Shell-Befehle „in the hardened Cowork VM“ ([Überblick](https://claude.com/docs/third-party/claude-desktop)).
  Ob `uv` in der VM Pakete aus dem Netz laden darf, hängt an der Egress-Freigabe; nicht getestet
  (Confidence 65 %). Im Code-Tab läuft es lokal.

**Lücken**

- Websuche: in Claude Code auf Bedrock nicht verfügbar
  ([Claude Code auf Bedrock](https://code.claude.com/docs/en/amazon-bedrock)); für Coaching unkritisch.
- Neue Funktionen kommen auf 3P später als im Team-Tarif ([Überblick](https://claude.com/docs/third-party/claude-desktop)).
- Die Skill- und Plugin-Verwaltung aus Claude Enterprise fehlt; ein Plugin-Marketplace ist aber
  per Konfiguration möglich ([Extensions](https://claude.com/docs/third-party/claude-desktop/extensions.md)).

**Kosten**

- App: kein Claude-Abo nötig. Die Anleitung sagt ausdrücklich „Do not sign in or create an
  Anthropic account“ ([Installation](https://claude.com/docs/third-party/claude-desktop/installation.md)). Confidence 85 %, dass keine Lizenzgebühr anfällt.
- Token: Sonnet 5.5 Listenpreis 2 $ Eingabe / 10 $ Ausgabe je Mio. Token; regionale Endpunkte
  kosten 10 % Aufschlag ([Preise](https://platform.claude.com/docs/en/about-claude/pricing)).
  Monatsschätzung 10–60 € bei einigen Coaching-Sitzungen pro Woche: **eigene Schätzung, Confidence 50 %**.
  AWS-Budgetalarm einrichten.

**Einrichtung (hoch, einmalig)**

1. AWS-Konto, Bedrock-Konsole, Anthropic-Modell freischalten (Use-Case-Formular,
   [Claude Code auf Bedrock](https://code.claude.com/docs/en/amazon-bedrock)).
2. Zugang anlegen: Bedrock-API-Schlüssel (Langzeitschlüssel laut AWS nur „for exploration“) oder SSO (ebd.).
3. Claude Desktop installieren, nicht anmelden, „Help → Troubleshooting → Enable Developer Mode“,
   dann „Developer → Configure Third-Party Inference…“, Anbieter und Schlüssel eintragen
   ([Installation](https://claude.com/docs/third-party/claude-desktop/installation.md), „Single-machine setup“).
4. Windows: Admin-Freigabe bei der Installation, sonst fehlt Cowork; Virtualisierung nötig (ebd.).

Für eine Führungskraft ohne IT: 1–2 Stunden mit Begleitung. Ohne Begleitung nicht empfehlbar.
Die Schritte 1–3 könnte ein mentor-skills-Einrichtungsleitfaden abdecken.

## Paket 2: Claude Team (claude.ai und Claude Desktop)

**Was drin ist:** Team-Tarif mit Claude Code, Cowork, Skills und Connectors
([Preise](https://claude.com/pricing)).

**Datenschutz-Basis**

- Team und Enterprise laufen unter den Commercial Terms, Free/Pro/Max unter den Consumer Terms
  ([Ankündigung Consumer Terms](https://www.anthropic.com/news/updates-to-our-consumer-terms)).
- „Anthropic may not train models on Customer Content from Services“; die DPA ist „incorporated
  into these Terms by reference“ ([Commercial Terms](https://www.anthropic.com/legal/commercial-terms)).
- DPA enthält EU-SCC Modul 2 und 3, Stand 24.02.2025 ([DPA](https://www.anthropic.com/legal/data-processing-addendum)).
  Die DPA selbst nennt das EU-US Data Privacy Framework nicht; die DPF-Zertifizierung von Anthropic
  ist widersprüchlich belegt und nicht geprüft.
- **„Note that data is stored in the US.“** Verkehr wird standardmäßig in die USA, Europa, Asien
  und Australien geroutet ([Privacy Center](https://privacy.claude.com/en/articles/7996890-where-are-your-servers-located-do-you-host-your-models-on-eu-servers)).
  Als Speicherort gibt es nur „us“ ([Data residency](https://platform.claude.com/docs/en/manage-claude/data-residency)).

**Fähigkeiten:** S, A, P, M vollständig (Cowork mit Ordnerzugriff und VM, lokale MCP-Server in
Claude Desktop). Confidence 90 %; Team-Funktionsliste aus [Preise](https://claude.com/pricing),
Details zu lokalen MCP-Servern in Team nicht gesondert geprüft.

**Lücken:** Keine EU-Datenresidenz. Übermittlung in die USA nur über SCC.

**Kosten:** Team für 2 bis 150 Plätze, Standardplatz 25 $ monatlich oder 20 $ jährlich
([Preise](https://claude.com/pricing)). Eine Einzelperson zahlt also mindestens 2 Plätze: 50 $.

**Einrichtung:** gering, 15 Minuten. Konto anlegen, App installieren, Skills hochladen.

## Paket 3: Mistral Vibe Team mit Desktop-App

**Was drin ist:** Mistral hat Le Chat im Mai 2026 in „Vibe“ umbenannt, mit Work- und Code-Modus
([The Decoder](https://the-decoder.com/mistral-rebrands-lechat-as-vibe-betting-its-chatbots-future-is-as-a-full-blown-work-agent/), Sekundärquelle).
Desktop-App für macOS und Windows, Linux folgt ([Work on Desktop](https://docs.mistral.ai/vibe/work/desktop)).

**Datenschutz-Basis**

- „By default, your data is hosted in the European Economic Area (EEA).“ Einzelne Funktionen können
  Daten zeitweise aus der EU bringen, siehe Unterauftragnehmer
  ([Hilfe](https://help.mistral.ai/en/articles/347629-where-do-you-store-my-data-or-my-organization-s-data)).
- **Training ist bei Free, Pro und Team standardmäßig an** („used by default to train“), Widerspruch
  jederzeit möglich; nur Enterprise ist standardmäßig ausgeschlossen
  ([Hilfe](https://help.mistral.ai/en/articles/347617-do-you-use-my-user-data-to-train-your-artificial-intelligence-models)).
  Labs- und Preview-Modelle sind vom Widerspruch ausgenommen (ebd.).
- DPA unter „For Commercial Customers“, Stand 27.07.2026, Mistral als Auftragsverarbeiter, Training
  nur „unless Customer is or has opted-out“ (§ 2.3), Übermittlung außerhalb des EWR über SCC (§ 8)
  ([DPA](https://legal.mistral.ai/terms/data-processing-addendum)). Ob die DPA für Team gilt:
  Confidence 75 %. Für Pro: Confidence 45 %, darum Team statt Pro.

**Fähigkeiten**

- S: Skills nach dem offenen Agent-Skills-Standard, anlegen unter „Context › Skills › New Skill“
  ([Skills](https://docs.mistral.ai/vibe/work/web/skills)). Hochladen fertiger Ordner nicht beschrieben;
  Hilfsdateien unterliegen einem Datei-Limit (ebd.).
- A: Desktop gibt Work Zugriff auf lokale Ordner; **ob Work dort schreiben darf, sagt die Doku nicht**
  ([Work on Desktop](https://docs.mistral.ai/vibe/work/desktop)). Confidence 55 %.
- P: Code Interpreter als Sandbox in bezahlten Tarifen
  ([Files and Canvas](https://docs.mistral.ai/vibe/work/web/files-and-canvas)); lokale Shell im Code-Modus
  der Desktop-App ([Code on Desktop](https://docs.mistral.ai/vibe/code/desktop/overview)). Ob ein Work-Skill
  lokal `uv run` aufrufen kann: offen.
- M: „Custom MCP connectors (beta)“ auf der [Preisseite](https://mistral.ai/pricing); lokale stdio-Server
  belegt nur für die Vibe-CLI (`[[mcp_servers]]`, [CLI-Doku](https://docs.mistral.ai/vibe/code/cli/mcp-servers)).
  Für Desktop-Work nicht belegt.

**Lücken:** Ablage schreiben, lokale Bibliothek per MCP und Presidio sind im Work-Modus ungeklärt.
Fallback: Auszüge-Bibliothek statt MCP (ADR 0005) und Ablage per Download.

**Kosten:** Team 24,99 € je Platz monatlich, 19,99 € bei Jahreszahlung, zzgl. Steuer
(The Decoder; die [Preisseite](https://mistral.ai/pricing) zeigt 24,99 $). Mindestanzahl Plätze nicht gefunden.

**Einrichtung:** gering. Konto, Team-Tarif, Desktop-App, **im Admin-Bereich unter „Privacy“ den
Trainings-Schalter ausschalten** (Vibe- und API-Schalter sind getrennt,
[Hilfe](https://help.mistral.ai/en/articles/455207-can-i-opt-out-of-my-input-or-output-data-being-used-for-training)).

## Paket 4: OpenCode Desktop mit Mistral- oder IONOS-API

**Was drin ist:** OpenCode ist ein quelloffener Agent mit Desktop-App (Beta) für macOS, Windows
und Linux ([Download](https://opencode.ai/download)). Modell über API: Mistral (EWR) oder IONOS
(nur Deutschland, keine Logs), siehe Vorgänger-Recherche.

**Datenschutz-Basis:** die des Modellanbieters. Mistral-API: EWR, DPA, Trainings-Schalter aus.
IONOS: „All inference is performed in … data centers in Germany“, kein Training, AVV im Vertrag
([IONOS Data Handling](https://docs.ionos.com/cloud/ai/ai-model-hub/data-handling)). Die Teilen-Funktion
von OpenCode muss aus bleiben; Standardwert nicht geprüft (Confidence 60 %, dass sie manuell ist).

**Fähigkeiten**

- S: liest Skills aus `~/.config/opencode/skills`, `~/.claude/skills`, `~/.agents/skills` und
  Projektordnern ([Skills](https://opencode.ai/docs/skills/)).
- A, P, M: Dateien schreiben, Shell, lokale MCP-Server gehören zum Grundumfang eines Code-Agenten.
  Für diese Recherche nicht einzeln gegen die Doku geprüft (Confidence 85 %).
- Anbindung: Eigener Anbieter mit OpenAI-kompatiblem Paket und `baseURL`
  ([Providers](https://opencode.ai/docs/providers/)); IONOS und STACKIT sind OpenAI-kompatibel.

**Lücken:** Desktop-App ist Beta. Ob Mistral- oder Open-Weight-Modelle die Coaching-Skills so gut
führen wie Claude, ist nicht belegt (eigene Einschätzung, Confidence 60 %, dass sie schwächer sind).
Prototyp-Test nötig (ADR 0002 verlangt ohnehin zwei Agenten).

**Kosten:** OpenCode kostenlos. Token je nach Modell; geschätzt 5–30 € im Monat (eigene Schätzung,
Confidence 45 %). Zum Vergleich: Mistral-Modelle auf Bedrock in Europa ab 0,12 $ je Mio. Token
([Bedrock-Preise](https://aws.amazon.com/bedrock/pricing/)).

**Einrichtung:** mittel. API-Schlüssel holen (Vorgänger-Recherche), OpenCode installieren,
Anbieter in `opencode.json` eintragen. Eine JSON-Datei ist für Nicht-ITler eine Hürde; ein
Einrichtungs-Skill könnte sie schreiben.

## Nicht empfehlbar, und warum

- **Claude Free, Pro, Max:** Consumer Terms, keine DPA für diese Tarife
  ([Ankündigung Consumer Terms](https://www.anthropic.com/news/updates-to-our-consumer-terms)).
- **Mistral Vibe Free und Pro:** Training standardmäßig an, DPA-Geltung für Pro unklar (siehe Paket 3).
- **ChatGPT Plus und Business:** EU-Datenresidenz laut OpenAI nur für API sowie neue
  ChatGPT-Enterprise- und Edu-Arbeitsbereiche ([OpenAI](https://openai.com/index/introducing-data-residency-in-europe/);
  Hilfeartikel [9903489](https://help.openai.com/en/articles/9903489) per Abruf blockiert, Confidence 70 %).
  Der Web-Chat schreibt nicht in einen lokalen Ordner.
- **ChatGPT Enterprise mit Codex:** Datenresidenz möglich, Codex folgt den Enterprise-Regeln
  (laut Suchergebnis zu [Codex Enterprise](https://developers.openai.com/codex/enterprise), Seite nicht abrufbar).
  Nur über den Vertrieb, für eine Einzelperson unpassend (Confidence 75 %).
- **Gemini-App in Google Workspace:** Skills im `SKILL.md`-Format seit Oktober/November 2026
  ([Workspace Updates](https://workspaceupdates.googleblog.com/2026/09/skills-gemini-app-workspace.html)),
  EU-Verarbeitung aber nur in Enterprise Plus und Frontline Plus
  ([Workspace Updates](https://workspaceupdates.googleblog.com/2026/06/gemini-app-data-regions-support.html)).
  Keine lokalen Ordner, keine lokalen Skripte, kein lokaler MCP. Beide Seiten nur über Suchergebnisse
  gelesen (Confidence 65 %).
- **Microsoft 365 Copilot Cowork:** Skills liegen in OneDrive, keine lokalen Dateien; Cowork nutzt
  Anthropic-Modelle und ist für EU-Mandanten wegen der EU Data Boundary standardmäßig aus
  ([Cowork FAQ](https://learn.microsoft.com/en-ca/microsoft-365/copilot/cowork/cowork-faq),
  Aussagen aus Sekundärquellen, Confidence 60 %). Prüfenswert nur für Firmen, die M365 ohnehin haben.
- **GitHub Copilot:** EU-Residenz nur mit GitHub Enterprise Cloud mit Datenresidenz
  ([Doku](https://docs.github.com/en/enterprise-cloud@latest/admin/data-residency/github-copilot-with-data-residency)).
  Entwicklerwerkzeug, für die Zielgruppe falsch.
- **Reine Kommandozeilen-Agenten** (Claude Code, Codex CLI, Gemini CLI, Vibe CLI) mit EU-Modell:
  können alles und sind DSGVO-tauglich konfigurierbar (z. B. Claude Code mit
  `ANTHROPIC_BEDROCK_REGION_PREFIX=eu`, [Doku](https://code.claude.com/docs/en/amazon-bedrock)), scheitern aber
  am Kriterium „ohne Kommandozeile“. Für technisch versierte Nutzer gleichwertig zu Paket 1 und 4.

## Offen

- Paket 1: Darf `uv` in der Cowork-VM Pakete laden (Egress)? Praxistest.
- Paket 3: Schreibt Vibe Work in lokale Ordner, lädt es lokale MCP-Server? Praxistest.
- DPF-Status von Anthropic und Mistral-DPA für Team: beim Anbieter nachfragen.
- OpenAI-Hilfeseiten waren nicht abrufbar; bei Bedarf manuell gegenlesen.
