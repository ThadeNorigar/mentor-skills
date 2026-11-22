# Glossar

Begriffe, wie sie in Skills, Beads und Doku verwendet werden. Synonyme in „Nicht:“ meiden.

| Begriff | Bedeutung | Nicht |
|---|---|---|
| **Nutzer** | Die Führungskraft, die sich mit dem Skillset selbst coacht. | Klient, Coachee, Kunde |
| **Coach** | Das Plugin `mentor-skills-coach` und seine Haltung: fragt, fordert, widerspricht. Kein Mensch. | Mentor (Name der App), Berater |
| **Assistent** | Bereich und Plugin `mentor-skills-assistent`: erleichtert den Arbeitsalltag (Präsentation, Dokumente, Daten, Protokolle, mit KI sprechen lernen). Bindet vorhandene Skills ein. Erster Bereich auf dem Weg eines neuen Nutzers. | Chief of Staff |
| **Agent** | Das Programm, das die Skills ausführt und mit dem Nutzer spricht (z. B. Claude Code, Codex CLI, Gemini CLI, ChatGPT, Le Chat). Wählt ein Modell. | Tool, KI, Bot |
| **Modell-Anbieter** | Wer das Sprachmodell betreibt, mit dem der Agent arbeitet (z. B. Anthropic, OpenAI, Mistral, IONOS; auch über AWS Bedrock oder Azure). Entscheidet über Datenschutz. | KI, Provider |
| **Einstiegsberatung** | Öffentliche Seite vor dem Setup, die mit vier Fragen zu genau einem Paket führt und es einrichten hilft (ADR 0009). | KI-Beratung, Onboarding |
| **Paket** | Eine empfohlene Kombination aus Agent und Modell-Anbieter samt Tarif, die Datenschutz und alle nötigen Fähigkeiten abdeckt. | Setup, Stack |
| **Leichter Modus** | Betrieb des Skillsets in einer Chat-Oberfläche: Skills wirken nur als Anweisungen, ohne lokale Ablage, Skripte und lokale MCP-Server (Bibliothek). | Lite, Web-Modus |
| **Basis** | Skills, die in beiden Plugins stecken (Setup mit Vorlagen und Skill-Katalog, KI-Zugang, Datenschutz). | Core, Common |
| **Einstieg** | Einer der drei Skills, die der Nutzer gezielt aufruft: `/setup`, `/assistent`, `/coach`. Alle anderen Skills springen von selbst an, wenn der Nutzer eine passende Aufgabe nennt (ADR 0011). | Befehl, Wegweiser, Menü |
| **Arbeitsordner** | Der eine Ordner, in dem der Nutzer jeden Agenten öffnet. Hält die Ablage-Anleitungen und, in der Voreinstellung, die Ablage. | Workspace, Projektordner |
| **Ablage** | Der vom Nutzer gewählte Ort für seinen Coaching-Verlauf (Markdown-Ordner, Obsidian, Nextcloud, Notion …). Beschrieben in einer Ablage-Anleitung. | Vault, Speicher, Backend |
| **Ablage-Anleitung** | Vom Setup geschriebene Prosa-Datei „so legst du hier ab“, die alle Skills lesen (Muster: Matts `issue-tracker.md`). | Adapter, Konfig |
| **Datenübergang** | Moment, in dem Daten den Ort wechseln: eine Datei wird eingelesen, etwas kommt in die Ablage, etwas geht nach außen. Nur hier greift der Datenschutz-Baustein. | Upload, Datenfluss |
| **Gegenwind** | Grundhaltung und Modell-Skill: Selbstbilder hinterfragen statt bestätigen. | Grilling (das ist Matts Begriff) |
| **Grundstufe** | Die feste Stärke des Gegenwinds für alle Nutzer. Nur Belege heben sie, neue Belege senken sie wieder. | Level, Härtegrad |
| **Spiegel** | Höchste Stufe des Gegenwinds, vom Nutzer eingeschaltet: prüft jede Erklärung zum eigenen Handeln, ob sie die Ursache außen sieht, sich innen abwertet oder eine Wahl benennt. Hart am Satz, nie an der Person. | Responsibility Process (Marke), Brutal-Modus |
| **Standortbestimmung** | Erstes Interview: wo der Nutzer steht. Ergebnis: Profil. | Assessment, Onboarding |
| **Profil** | Das wachsende Selbstbild: Werte, Stärken, Vier-Stile-Ergebnis, Derailer. | Persönlichkeitsprofil (zu nah an Markennamen) |
| **Vier-Stile** | Eigener, nicht validierter Reflexionsfragebogen nach Marstons vier Dimensionen (1928). | DISG, DiSC, Insights, Farben |
| **Derailer** | Stärke, die unter Druck kippt. | Schwäche |
| **Entwicklungsplan** | 1–2 Verhaltensziele mit Messkriterien und Review-Terminen. | IDP, PDP |
| **Experiment** | Kleiner, befristeter Verhaltensversuch zu einem Ziel: Hypothese, Versuch, Ergebnis. | Maßnahme, Aufgabe |
| **Check-in** | Wöchentliche Kurzsitzung (~10 Min.). Ergebnis ist zugleich der Tagebucheintrag. | Session, Journal-Eintrag |
| **Tagebuch** | Summe der Check-ins und Reflexionen in der Ablage. | Log, Journal |
| **Stakeholder-Umfrage** | Kurze Feedforward-Umfrage (2–6 Fragen) an Menschen im Umfeld, um den fremden Blick zu holen. | 360°-Feedback (das ist größer) |
| **Bibliothek** | Fachbücher des Nutzers, lokal durchsuchbar, plus Auszüge mit Quellenangabe. | RAG, Wissensdatenbank |
| **Eskalationsregel** | Auslöser, bei denen der Coach an Menschen verweist (Therapie, Krise, Recht, Medizin). | Disclaimer |
