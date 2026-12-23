# Glossar

Begriffe, wie sie in Skills, Beads und Doku verwendet werden. Synonyme in „Nicht:“ meiden.
Die Spalte **English** ist verbindlich für die Skill-Texte (ADR 0008); die Erklärungen bleiben deutsch.

| Begriff | English | Bedeutung | Nicht |
|---|---|---|---|
| **Nutzer** | user | Die Führungskraft, die sich mit dem Skillset selbst coacht. | Klient, Coachee, Kunde |
| **Coach** | coach | Das Plugin `mentor-skills-coach` und seine Haltung: fragt, fordert, widerspricht. Kein Mensch. | Mentor (Name der App), Berater |
| **Assistent** | assistant | Bereich und Plugin `mentor-skills-assistant`: erleichtert den Arbeitsalltag (Präsentation, Dokumente, Daten, Protokolle, mit KI sprechen lernen). Bindet vorhandene Skills ein. Erster Bereich auf dem Weg eines neuen Nutzers. | Chief of Staff |
| **Agent** | agent | Das Programm, das die Skills ausführt und mit dem Nutzer spricht (z. B. Claude Code, Codex CLI, Gemini CLI, ChatGPT, Le Chat). Wählt ein Modell. | Tool, KI, Bot |
| **Modell-Anbieter** | model provider | Wer das Sprachmodell betreibt, mit dem der Agent arbeitet (z. B. Anthropic, OpenAI, Mistral, IONOS; auch über AWS Bedrock oder Azure). Entscheidet über Datenschutz. | KI, Provider |
| **Paketberatung** | plan advice | Fünf Fragen in `ai-access` (am Ende von `/setup`), die zu genau einem Paket aus `plans.md` führen, die Art der Daten als Untergrenze (ADR 0014); läuft es nicht im aktuellen Agenten, mit der Wahl bleiben oder wechseln (ADR 0013). | KI-Beratung, Tarifwahl |
| **Einstiegsseite** | entry page | Öffentliche Seite auf adrianphilipp.de vor dem Setup: fragt nach dem Agenten und zeigt dessen Installation (ADR 0009, 0013). | Einstiegsberatung, Onboarding |
| **Datenart** | data category | Welche Daten der Nutzer mit der KI verarbeitet: normale Geschäftsdaten, Gesundheits- oder Sozialdaten, Berufsgeheimnis, Daten unter Kundenklausel, Verschlusssachen. Zweite Frage der Paketberatung, nach der Firmen-KI (ADR 0014); im Paket-Vermerk `data_kind`. | Datenklasse, Schutzbedarf |
| **Untergrenze** | floor | Mindeststufe für den Betreiber, die die Datenart vorgibt; der Nutzer wählt nur darüber (ADR 0014). | Mindeststandard, Pflichtstufe |
| **Entscheidung vor Ort** | on-site decision | Was rechtlich erlaubt ist, entscheidet der Datenschutzbeauftragte oder die Geschäftsführung des Nutzers, nie ein Skill oder das Modell. Jede Datenschutz-Stelle sagt das und erklärt den Hintergrund in Alltagssprache (ADR 0014). | Freigabe durch die KI |
| **Paket** | plan | Eine empfohlene Kombination aus Agent und Modell-Anbieter samt Tarif, die Datenschutz und alle nötigen Fähigkeiten abdeckt. | Setup, Stack |
| **Leichter Modus** | light mode | Betrieb des Skillsets in einer Chat-Oberfläche: Skills wirken nur als Anweisungen, ohne lokale Ablage, Skripte und lokale MCP-Server (Bibliothek). | Lite, Web-Modus |
| **Basis** | base | Skills, die in jedem Plugin stecken (Setup mit Vorlagen und Skill-Katalog, KI-Zugang, Datenschutz, Eskalationsregel). | Core, Common |
| **Einstieg** | entry point | Einer der Skills, die der Nutzer gezielt aufruft: `/setup`, `/assistant`, `/coach`, in den Leitplanken `/guardrails`. Alle anderen Skills springen von selbst an, wenn der Nutzer eine passende Aufgabe nennt (ADR 0011). | Befehl, Wegweiser, Menü |
| **Arbeitsordner** | working folder | Der eine Ordner, in dem der Nutzer jeden Agenten öffnet. Hält die Ablage-Anleitungen und, in der Voreinstellung, die Ablage. | Workspace, Projektordner |
| **Arbeitsergebnis** | work product | Datei, die der Assistent für den Nutzer erzeugt (Foliensatz, Dokument, Protokoll). Behält Namen, liegt neben der Quelldatei oder im Ausgabeordner `output/` des Arbeitsordners, nie in der Ablage. | Coaching-Verlauf, Output |
| **Auftragsbestätigung** | brief-back | Erster Schritt eines Assistent-Skills: ein Satz, was der Agent verstanden hat (Format, Vorlage, Thema, Umfang, Publikum). Fehlendes schlägt er als Annahme vor, statt es abzufragen; der Nutzer bestätigt oder korrigiert. | Rückfrage, Zusammenfassung |
| **Ablage** | storage | Der vom Nutzer gewählte Ort für seinen Coaching-Verlauf (Markdown-Ordner, Obsidian, Nextcloud, Notion …). Beschrieben in einer Ablage-Anleitung. | Vault, Speicher, Backend |
| **Ablage-Anleitung** | storage guide | Vom Setup geschriebene Prosa-Datei „so legst du hier ab“, die alle Skills lesen (Muster: Matts `issue-tracker.md`). | Adapter, Konfig |
| **Datenübergang** | data handover | Moment, in dem Daten den Ort wechseln: eine Datei wird eingelesen, etwas kommt in die Ablage, etwas geht nach außen. Nur hier greift der Datenschutz-Baustein. | Upload, Datenfluss |
| **Ja je Versand** | yes per send | Ausdrückliche Zustimmung des Nutzers zu genau einem Versand nach dessen Vorschau (Empfänger, Inhalt, Anhänge). Gilt nicht für weitere Versände; nach jeder Änderung neue Vorschau (Datenschutz-Baustein, ADR 0015). | Pauschalfreigabe, Auto-Senden |
| **Lese-Regel** | reading rule | Festlegung, welche Mails der Agent nicht oder erst nach Rückfrage liest. Fest: Personal-Mails (Bewerbung, Leistung, Krankmeldung von Beschäftigten) nie, bei Stichwort im Betreff erst nachfragen. Weitere Regeln (Absender, Ordner, extern erst bestätigen) legt die Firma als Entscheidung vor Ort fest. | Filter, Spamregel |
| **Sammelpostfach** | shared mailbox | Postfach einer Funktion statt einer Person (info@, anfrage@). Der Agent liest es nur, wenn die Firma es vor Ort freigibt; persönliche Postfächer anderer nie. | Funktionspostfach, Gruppenpostfach |
| **Sortierplan** | sorting plan | Liste, welche Mail in welchen Ordner oder welche Kategorie kommt und welche Ordner neu entstehen. Ein Ja gilt für den ganzen Plan; Löschen kommt darin nie vor. | Regel, Automatik |
| **Gegenwind** | pushback | Grundhaltung und Coach-Skill: Selbstbilder hinterfragen statt bestätigen. Jeder Coach-Skill ruft ihn auf. | Grilling (das ist Matts Begriff) |
| **Grundstufe** | base level | Die feste Stärke des Gegenwinds für alle Nutzer. Nur Belege heben sie, neue Belege senken sie wieder. | Level, Härtegrad |
| **Spiegel** | mirror | Höchste Stufe des Gegenwinds, vom Nutzer eingeschaltet: prüft jede Erklärung zum eigenen Handeln, ob sie die Ursache außen sieht, sich innen abwertet oder eine Wahl benennt. Hart am Satz, nie an der Person. | Responsibility Process (Marke), Brutal-Modus |
| **Standortbestimmung** | baseline | Erstes Interview: wo der Nutzer steht. Ergebnis: Profil. | Assessment, Onboarding |
| **Profil** | profile | Das wachsende Selbstbild: Rolle, Ziele, Stärken, Derailer, Engpässe, Werte, Energie, Schwerpunkte mit Selbsteinschätzung; ab Vier-Stile auch deren Ergebnis. Je Fortschreibung ein neuer Eintrag mit vollem Stand. | Persönlichkeitsprofil (zu nah an Markennamen) |
| **Vier-Stile** | Four Styles | Eigener, nicht validierter Reflexionsfragebogen nach Marstons vier Dimensionen (1928). | DISG, DiSC, Insights, Farben, Social Style |
| **Derailer** | derailer | Stärke, die unter Druck kippt. | Schwäche |
| **Entwicklungsplan** | development plan | 1–2 Verhaltensziele mit Messkriterien für 6 Monate, überprüft zur Halbzeit und am Ende. | IDP, PDP |
| **Experiment** | experiment | Kleiner, befristeter Verhaltensversuch zu einem Ziel: Vermutung, Versuch, Ergebnis. Läuft als Wochenvorhaben im Check-in, eines je Woche. | Maßnahme, Aufgabe, Hypothese |
| **Check-in** | check-in | Wöchentliche Kurzsitzung (~10 Min.). Ergebnis ist zugleich der Tagebucheintrag. | Session, Journal-Eintrag |
| **Tagebuch** | journal | Summe der Check-ins und Reflexionen in der Ablage. | Log, Journal (im deutschen Text) |
| **Stakeholder-Umfrage** | stakeholder survey | Kurze Feedforward-Umfrage (2–6 Fragen) an Menschen im Umfeld, um den fremden Blick zu holen. | 360°-Feedback (das ist größer) |
| **Bibliothek** | library | Fachbücher des Nutzers, lokal durchsuchbar, plus Auszüge mit Quellenangabe. | RAG, Wissensdatenbank |
| **Eskalationsregel** | escalation rule | Basis-Skill: Zeichen, bei denen Coach oder Assistent an Menschen verweist (akute Gefahr, Krise, Therapie, Sucht, Gewalt und Missbrauch, Recht, Medizin, Finanzen und Steuern). Nie abschaltbar. | Disclaimer |
| **Aufgaben-Board** | task board | Das eine Kanban-Board des Nutzers im Arbeitsordner, geführt vom Assistent-Skill `tasks`. Arbeitsergebnis, behält Namen. | Taskliste, Backlog |
| **Karte** | card | Eine Aufgabe auf dem Aufgaben-Board: Titel, Besitzer, Termin, Serviceklasse, Spalte seit Datum. | Ticket, Task |
| **Serviceklasse** | class of service | Swimlane einer Karte nach der Kanban-Methode: Expedite, Fixed Date, Standard, Intangible. Ersetzt auf dem Board die Priorität. | Priorität, Kategorie |
| **Blockiert** | blocked | Warnzustand einer Karte mit Grund (wartet auf andere). Kein Ort: Die Karte bleibt in ihrer Spalte. | Wartet-Spalte |
| **Leitplanken** | guardrails | Bereich und Plugin `mentor-skills-guardrails`: Regeln der Führungskraft für die KI-Arbeit ihres Teams, als Code durchgesetzt (ADR 0017). Einstieg `/guardrails`. | KI-Richtlinie, Compliance-Tool, Policy |
| **Schutzklasse** | protection class | Von der Führungskraft benannte Gruppe von Daten (Vorlage: öffentlich, intern, personenbezogen, Beschäftigtendaten, besonders sensibel, nur anonym, nie). Zeigt auf eine oder mehrere Datenarten und legt den mindestens nötigen Modellweg und die Behandlung im Gateway fest. Die Schutzklasse ist die Wahl der Führungskraft, die Datenart die rechtliche Untergrenze darunter (ADR 0014). | Datenklasse, Schutzbedarf |
| **Erkenner** | detector | Prüfung im Gateway, die eine Kennung im Text findet (E-Mail, IBAN, Steuer-ID, Sozialversicherungsnummer, Kreditkarte), wo möglich mit Prüfziffer. Eine Schutzklasse nennt ihre Erkenner und Stichworte; das Protokoll zählt nur die Treffer. | Filter, Scanner |
| **Platzhalter** | placeholder | Was das Gateway beim Pseudonymisieren statt einer Kennung oder eines Namens zum Modell schickt (`[[PERSON_1a2b3c4d]]`); in der Antwort wird er zurückübersetzt. Die Zuordnung zum Wert lebt nur im Speicher des Gateways, nie im Protokoll. | Token, Maske |
| **Grundklasse** | base class | Die eine Schutzklasse ohne Erkenner und Stichworte: Sie gilt für jede Anfrage, in der das Gateway keine andere Schutzklasse erkennt. Trägt keine Regel. | Standardklasse, Default |
| **Modellweg** | model route | In den Leitplanken die Art, wie ein Modell erreicht wird: 0 Verbraucher-Abo, 1 US-Anbieter mit AV-Vertrag, 2 EU-Region beim US-Konzern, 3 EU-Anbieter ohne US-Mutter, 4 lokal. Feld `modellweg` in `rules.yaml`. Nicht „Stufe“: Das Wort tragen schon Gegenwind (ADR 0012), Untergrenze (ADR 0014) und die Tarife in ai-access. | Stufe, Tier, Level, Schutzniveau |
| **Regelpaket** | rule package | Alles, was der Compiler aus `rules.yaml` erzeugt: Gateway-Konfiguration, verwaltete Agenten-Einstellungen, Hooks, Regeltext. Keine der Dateien wird von Hand gepflegt (ADR 0017). | Richtlinie, Konfig |
| **Wirkung** | effect | Wie fest eine Regel sitzt: **erzwungen** (Gateway, Sperre oder Hook mit `aktion: sperren`, mit Beispielen für Sperre und Durchlassen belegt), **geprüft** (`aktion: protokollieren`: protokolliert, nicht verhindert), **nur Regel** (`durchsetzung: regel`, Text mit `warum`). Steht nie von Hand in `rules.yaml`, der Compiler berechnet sie. | Marke (meint in ADR 0004 fremde Namen), Status, Label |
| **Gateway** | gateway | Der einzige Weg der Agenten zu Modellen (LiteLLM mit eigener Prüfkette): ordnet jede Anfrage einer Schutzklasse zu, lässt durch, pseudonymisiert, anonymisiert, leitet um oder verweigert. | Proxy, Router |
