# Recherche: Anbindung der Zeiterfassung (Harvest, dann Clockify, Toggl Track, Kimai)

Stand 25.12.2026. Bead `mentor-skills-83b.2`, Epic `mentor-skills-83b` (Backoffice), Spec
`docs/specs/2026-12-16-backoffice.md`, Abschnitt „Zeiterfassung“. Zwei Hilfsagenten, nur
Primärquellen: Anbieter-Doku, Hilfeartikel, Datenschutz- und AVV-Seiten, Quelltext der
MCP-Repos (flach geklont und gelesen, nichts ausgeführt), OpenAPI-Spezifikation von Clockify,
Quelltext von Kimai (`main`, 2.78.0). Kein Aufruf gegen eine API, kein Konto angelegt.
Prozentzahlen sind die Konfidenz der Aussage.

## Kurzantwort

- **Empfehlung: eigenes Skript über die Harvest-REST-API v2**, hinter einem generischen Schnitt
  „Projekt anlegen“. Kein MCP-Server, weder der offizielle noch einer aus der Community.
- Harvest hat seit Juni 2026 einen **offiziellen MCP-Server** (`https://api.harvestapp.com/mcp`,
  gehostet, OAuth). Er kann Kunden und Projekte anlegen und Personen und Aufgaben zuweisen, ist
  aber proprietär, hat keinen Nur-lesen-Modus und belegt nicht, dass ein Budget beim Anlegen
  mitgeht (60 %, dass es fehlt oder nur teilweise geht).
- **Kein Community-Server deckt die vier Schritte** (Kunde, Projekt mit Budget, Personen,
  Aufgaben) mit Lizenz ab: taiste legt keine Kunden an, ianaleck weist keine Personen zu,
  mikkokam hat keine Lizenz.
- Die REST-API reicht für alles: Kunde, Projekt mit Stunden- oder Geldbudget, Zeitraum,
  Personen, Aufgaben (90 %). Idempotenz gibt es nirgends; das Skript sucht vor jedem Anlegen
  selbst.
- **Harvest verarbeitet Daten in den USA** (Google Cloud, Standardvertragsklauseln; Betreiber
  Bending Spoons, Mailand), ohne EU-Region (80 %). Toggl Track hat ebenfalls keine EU-Region,
  Clockify nur teilweise. **Nur Kimai hält alles in der EU** (selbst gehostet oder Kimai Cloud
  bei Hetzner). Nach ADR 0010 sollte der zweite Anschluss Kimai sein.

## Entscheidungskriterien (Adrian, 25.12.2026)

Festgelegt am Bead: Open Source oder gut gepflegt, keine Admin-Rechte nötig, kein
US-Clouddienst als Pflicht (ADR 0010), nutzbar auf Windows, macOS und Linux.

Lesart, auf der die Tabelle beruht:

- **Keine Admin-Rechte** heißt: keine Administratorrechte auf dem Rechner. In Harvest selbst
  braucht der Token-Inhaber für jeden Weg dieselbe Rolle (Administrator oder Manager mit
  Einzelrechten, siehe REST-API unten); das ist eine Rolle im Dienst, die der Inhaber der
  Firma ohnehin hat, und kein Unterschied zwischen den Wegen.
- **Kein US-Clouddienst als Pflicht**: Harvest selbst verarbeitet in den USA und verletzt das
  Kriterium, wenn das Skillset Harvest vorschreibt. Das tut es nicht: Harvest ist ein wählbarer
  Anschluss, weil die auslösende Kundenanfrage ihn nutzt; ohne Anschluss bleibt die Checkliste,
  und der Schnitt nimmt Kimai (EU) als gleichwertigen Anschluss auf. Verglichen wird deshalb, ob
  ein Weg **über Harvest hinaus** einen weiteren Dienst erzwingt. Wer Harvest wählt, bekommt den
  US-Datenort offen genannt (ADR 0010, „Preis an Unabhängigkeit offen benannt“).

| Kriterium | Offizieller Harvest-MCP | Bester Community-Server (taiste) | Eigenes Skript über REST v2 |
|---|---|---|---|
| Open Source oder gut gepflegt | gepflegt (Harvest selbst), **proprietär** | MIT, 37 Sterne, letzter Commit 23.07.2026, kein Release | Open Source im Skillset, gepflegt mit ihm |
| Kann alle vier Schritte | Kunde, Projekt, Personen, Aufgaben ja; **Budget beim Anlegen nicht belegt** | **kein Kunde anlegen** | ja (90 %) |
| Keine Admin-Rechte auf dem Rechner (Harvest-Rolle bei allen gleich) | ja, nichts zu installieren | ja, Python mit `uv` im Benutzerkonto | ja, `uv` ist für das Backoffice ohnehin Pflicht (Spec) |
| Kein US-Dienst über Harvest hinaus als Pflicht | Datenweg nur zu Harvest; Umgang mit Daten am MCP nicht beschrieben (85 %) | lokal, direkt zu `api.harvestapp.com` | lokal, direkt zu `api.harvestapp.com` |
| Windows, macOS, Linux | ja | ja (80 %, nicht getestet) | ja, Standardbibliothek oder `httpx` |
| Agent-unabhängig | nur Agenten mit HTTP-MCP und OAuth | jeder stdio-MCP-Client | jeder Agent mit Shell (wie alle Backoffice-Skripte) |
| Freigabe vor dem Schreiben | nur über die Rolle in Harvest, kein Nur-lesen | `HARVEST_READ_ONLY` | Skript schreibt erst nach dem Ja im Gespräch, Trockenlauf zeigt jeden Aufruf |
| Prüfbar in den Skill-Tests | nein, braucht ein echtes Konto | nur mit Mock-Server | ja, HTTP gegen Attrappe wie die übrigen Skripte |
| Später Clockify, Toggl, Kimai | je Anbieter ein anderer Server, verschiedene Güte | – | je Anbieter ein Adapter hinter demselben Schnitt |

## Begründung der Empfehlung

1. **Der Schritt ist deterministisch.** Kunde suchen oder anlegen, Projekt anlegen, Personen und
   Aufgaben zuweisen: Das ist eine feste Folge von Aufrufen (Rechte prüfen, Kunden, Personen und Aufgaben laden, dann nur Fehlendes anlegen; unter 20 je Lauf). Die Spec teilt solche
   Schritte zwischen Skript und Nutzer („Anschluss oder Nutzer“); ein MCP-Server ließe das Modell
   die Folge selbst zusammenstellen, mit 39 Werkzeugen zur Auswahl, darunter Rechnungsentwürfe und
   Ausgaben.
2. **Der offizielle Server erfüllt „Open Source oder gut gepflegt“** nur in der zweiten Hälfte
   und lässt das Budget offen, eine Kernangabe der Spec. Er bindet außerdem an Agenten mit
   OAuth für entfernte MCP-Server; das Backoffice setzt sonst nur Shell und `uv` voraus.
3. **Keine Community-Lösung ist vollständig.** Ein Server, der eins von vier Dingen nicht kann,
   bräuchte ohnehin ein Skript daneben.
4. **Der generische Schnitt verlangt einen eigenen Baustein.** Für die drei anderen gibt es
   keinen offenen, offiziellen MCP-Server, der Projekte anlegt: Toggl hat einen offiziellen,
   gehosteten, der es kann, aber ohne genannte Lizenz und Repo (80 %); für Clockify fand sich
   keiner, der Projekte anlegt (70 %); für Kimai nur den Community-Server `glazperle/kimai_mcp`
   (MIT, kann es). Je Anbieter wäre es ein anderer Server anderer Güte. Ein Skript mit Adaptern trägt alle vier
   gleich.
5. **ADR 0010.** Das Skillset schreibt Harvest nicht vor; es ist der erste Anschluss, weil die
   Kundenanfrage ihn nutzt. Ohne Anschluss bleibt die Checkliste (Spec). Weil Harvest, Toggl
   Track und (für Profile) Clockify in den USA verarbeiten, steht in der Einrichtung beim Wählen
   der offene Hinweis wie bei den Paketen, und **Kimai ist der empfohlene zweite Anschluss**.

Konfidenz für die Empfehlung insgesamt: 85 %. Kippen würde sie, wenn der offizielle Server ein
Budget beim Anlegen nachweislich annimmt und das Backoffice ohnehin nur in Agenten mit
OAuth-MCP laufen soll; dann wäre er der schlankere Weg für Harvest allein.

## Harvest: MCP-Server im Vergleich

| Kandidat | Lizenz | Pflege | Laufzeit, Auth | Datenweg | Kunde | Projekt mit Budget | Personen | Aufgaben | Nur-lesen |
|---|---|---|---|---|---|---|---|---|---|
| **Offiziell** `api.harvestapp.com/mcp` | proprietär | Hilfeartikel vom 01.06.2026, geändert 14.12.2026 | gehostet, OAuth | Harvest | ja | Projekt ja, Budget nicht belegt | ja | ja | nein |
| taiste/harvest-mcp-server | MIT | 37 Sterne, 9 Mitwirkende, 23.07.2026 | Python ≥ 3.11, PAT | lokal → API | **nein** | ja | ja | ja | ja |
| ianaleck/harvest-mcp-server | MIT | 8 Sterne, v0.1.9 vom 09.07.2026 | Node ≥ 18, npx, PAT | lokal → API | ja | ja | **nein** | ja | nein |
| mikkokam/harvest-cowork-mcp | **keine Lizenz** | 4 Sterne, 1 Person, 28.02.2026 | Node, .mcpb, PAT | lokal → API | ja | ja | ja | nur lesen | nein |
| m2avc/harvest-mcp | MIT | 0 Sterne, 16.12.2026 | bindet den offiziellen ein, dazu stdio | offiziell + lokal | über offiziell | über offiziell | über offiziell | über offiziell | nein |
| southleft, iiinigence | MIT | wenig | Node | eigener Server bzw. lokal | nein | nein | nein | nein | – |

Belege:

- Offizieller Server, Adresse, OAuth, Einrichtung in Claude Code, Cursor, ChatGPT, Liste der
  schreibenden Fähigkeiten, „nur was die Harvest-Rolle erlaubt“: [Hilfeartikel Harvest MCP](https://support.getharvest.com/hc/en-us/articles/46293697226381-Harvest-MCP) (95 %),
  [Produktseite](https://www.getharvest.com/features/harvest-mcp) (90 %),
  [Claude-Verzeichnis, 39 Werkzeuge](https://claude.com/marketplace/connectors/harvest-mcp) (85 %).
- Werkzeugnamen des offiziellen Servers (`create_client`, `create_project`,
  `assign_user_to_project`, `add_task_to_project` …) nur aus einer Drittquelle:
  [m2avc README](https://github.com/m2avc/harvest-mcp/blob/main/README.md) (75 %); Anlegen von
  Projekten dort „partial“: [Gap-Matrix](https://github.com/m2avc/harvest-mcp/blob/main/docs/API_V2_GAP_MATRIX.md) (60 %).
- taiste: 34 Werkzeuge im Code, kein `create_client`, 17 von 17 Schreibaufrufen hinter
  `HARVEST_READ_ONLY` ([Repo](https://github.com/taiste/harvest-mcp-server), 90 bis 95 %).
- ianaleck: 55 Werkzeuge, `create_project` mit `budget`, `budget_by`, `cost_budget`, keine
  `user_assignments` im Code ([Repo](https://github.com/ianaleck/harvest-mcp-server), 90 %).
- mikkokam: keine LICENSE-Datei ([Repo](https://github.com/mikkokam/harvest-cowork-mcp), 90 %).
- Telemetrie: In den geklonten Community-Quellen keine der gängigen Bibliotheken (Posthog,
  Sentry, Segment, Mixpanel, Amplitude), 85 %.
- Nicht eigens durchsucht: Smithery, Glama, mcp.so, Docker-Hub-Katalog; die Websuche nannte dort
  nur dieselben Server.

## Harvest REST API v2: was das Skript braucht

- **Auth** (95 %, [Überblick](https://help.getharvest.com/api-v2/introduction/overview/general/)):
  `Authorization: Bearer <Personal Access Token>`, `Harvest-Account-Id: <ID>`, `User-Agent`
  mit App und Kontakt ist Pflicht (sonst 400). Token und Account-ID liegen nie im Repo und, seit
  der Entscheidung von Adrian am 26.12.2026 (mentor-skills-83b.17), auch nicht im Arbeitsordner, den
  der Ordner-Client synchronisiert: im Konfigurationsordner des Nutzers (`~/.config` bzw.
  `XDG_CONFIG_HOME`, Windows `%APPDATA%`), Datei `mentor-skills/harvest.env`, nur für den Eigentümer.
- **Grenzen**: 100 Anfragen je 15 Sekunden, 429 mit `Retry-After`. Ein Lauf braucht unter 20.
- **Paginierung** über `links.next`, `per_page` bis 2000 ([Paginierung](https://help.getharvest.com/api-v2/introduction/overview/pagination/), 90 %).
- **Kunde**: `POST /v2/clients`, Pflicht nur `name`. `GET /v2/clients` hat **keinen
  Namensfilter**: alle laden, lokal vergleichen ([Clients](https://help.getharvest.com/api-v2/clients-api/clients/clients/), 90 %).
- **Projekt**: `POST /v2/projects`, Pflicht `client_id`, `name`, `is_billable`, `bill_by`
  (`Project`, `Tasks`, `People`, `none`), `budget_by` (`project`, `project_cost`, `task`,
  `task_fees`, `person`, `none`). Optional `code`, `budget` (Stunden), `cost_budget` (Geld),
  `budget_is_monthly`, `hourly_rate`, `is_fixed_fee`, `fee`, `starts_on`, `ends_on`, `notes`
  ([Projects](https://help.getharvest.com/api-v2/projects-api/projects/projects/), 90 %).
  Eine Budgetart je Projekt.
- **Personen**: `POST /v2/projects/{id}/user_assignments`, Pflicht `user_id`, optional
  `hourly_rate`, `budget`, `is_project_manager`. Die ID kommt aus `GET /v2/users`, ohne
  dokumentierten E-Mail-Filter ([User Assignments](https://help.getharvest.com/api-v2/projects-api/projects/user-assignments/), 90 %).
- **Aufgaben**: global über `POST /v2/tasks`, dann `POST /v2/projects/{id}/task_assignments`
  mit `task_id` ([Task Assignments](https://help.getharvest.com/api-v2/projects-api/projects/task-assignments/), 85 bis 90 %).
- **Rechte des Token-Inhabers** (90 %): Administrator oder Manager mit Einzelrechten (Kunden
  anlegen, Projekte verwalten, Teammitglieder zugewiesen). Ein **Geldbudget** braucht zusätzlich
  das Recht auf Stundensätze, sonst 403. Das Skript prüft die Rolle vorab über `/v2/users/me`
  und meldet fehlende Rechte vor dem ersten Schreibaufruf.
- **Idempotenz**: keine dokumentiert; ob ein doppelter Projektname abgewiesen wird, ist offen
  (40 %). Abgleich über `code` (Vorgangsnummer) oder Name im Skript.
- **Fehler**: Statuscodes 403, 404, 422, 429; Aufbau des 422-Bodys nicht dokumentiert.

## Harvest als Dienst

- Betreiber Bending Spoons S.p.A., Mailand; Datenschutzerklärung vom 11.10.2026
  ([Privacy](https://www.getharvest.com/privacy), 90 %).
- Hosting Google Cloud (Kubernetes, mehrere Zonen), Region nicht genannt
  ([Security](https://www.getharvest.com/security), 85 %); Unterauftragnehmer AWS, Google Cloud,
  Elastic Cloud, Mailgun, Anthropic ([Subprocessors](https://www.getharvest.com/privacy-policy/subprocessors), 85 %).
- AVV Teil der Bedingungen, Verarbeitung „in the United States“, Standardvertragsklauseln
  (Modul 2), Stand 15.04.2026 ([DPA](https://www.getharvest.com/-data-processing-agreement), 85 %).
  Keine EU-Region (80 %).

## Generischer Schnitt „Projekt anlegen“

Begriffe in allen vier Werkzeugen (Quellen: [Clockify-Doku mit OpenAPI](https://docs.clockify.me/),
[Toggl Track API v9](https://engineering.toggl.com/docs/track/),
[Kimai REST-API](https://www.kimai.org/documentation/rest-api.html) und Quelltext
[kimai/kimai](https://github.com/kimai/kimai); 80 bis 90 % je Zeile):

| Begriff | Harvest | Clockify | Toggl Track | Kimai | Wo es hakt |
|---|---|---|---|---|---|
| Kunde | `clients` (`name`) | `clients` (`name`, Filter `name`) | `clients` (`name`, Filter `name`) | `customers` (`name`, `country`, `currency`, `timezone` Pflicht) | Kimai braucht Land, Währung, Zeitzone; Harvest sucht nicht nach Namen |
| Projekt | `name`, `client_id`, `is_billable`, `bill_by`, `budget_by` | `name` | `name` | `name`, `customer` | Harvest erzwingt Abrechnungsart beim Anlegen |
| Projektnummer | `code` | fehlt | `external_reference` | `number`, `orderNumber` | Clockify nur im Namen oder in `note` |
| Budget Stunden | `budget` | `timeEstimate` (ISO-Dauer) per PATCH | `estimated_hours` (ganze Stunden, Premium) | `timeBudget` (Text) | vier Formate |
| Budget Geld | `cost_budget` (eigenes Recht) | `budgetEstimate` (Ganzzahl, Einheit offen) | `fixed_fee` (Premium) | `budget` | Harvest nur eine Budgetart |
| Monatsbudget | `budget_is_monthly` | `resetOption: MONTHLY` | `recurring` (anderes Konzept) | `budgetType: month` | Toggl weicht ab |
| Zeitraum | `starts_on`, `ends_on` | **fehlt** | `start_date`, `end_date` | `start`, `end` | Clockify ohne Zeitraum |
| Mitarbeitende | `user_assignments` | `memberships` (Suche per `email`) | `project_users` | **nur über Teams** | Kimai: ohne Team sehen alle das Projekt |
| Satz je Person | `user_assignments.hourly_rate` | `memberships[].hourlyRate` | `project_users.rate` | `projects/{id}/rates` | abbildbar |
| Aufgaben | global, dann zuweisen | am Projekt | Premium, nicht geprüft | `activities` | verschieden |
| Idempotenz | keine | keine, genaue Namenssuche | keine | keine | Skript sucht selbst |
| Grenzen | 100 je 15 s | 20/s, Free 30/h | 240 bis 600/h, 402 | eigene Installation | Toggl Free knapp |
| Datenort | USA | EU ab Pro, Profile außerhalb | USA (Iowa), keine EU-Region für Track | eigene oder Hetzner (DE) | nur Kimai ganz in der EU |

Daraus der Vorschlag für den Schnitt (Bau in `mentor-skills-83b.12`):

- **Eingabe** aus dem Vorgang: Kunde (Name; Land, Währung, Zeitzone aus der Einrichtung, für
  Kimai), Projektname, Vorgangsnummer, Budget (Stunden oder Geld, nicht beides; monatlich ja
  oder nein), Zeitraum, Stundensatz, Mitarbeitende (E-Mail), Aufgaben (Namen).
- **Ablauf**: Trockenlauf zeigt je Anbieter die geplanten Aufrufe; erst nach dem Ja im Gespräch
  schreibt das Skript. Vorher Rechteprüfung, Kunde und Projekt suchen (Vorgangsnummer, sonst
  Name), nur Fehlendes anlegen; ein zweiter Lauf ändert nichts.
- **Was ein Anbieter nicht kann** (Clockify-Zeitraum, Toggl-Budget ohne Premium, Kimai-Personen
  ohne Team) meldet das Skript als Zeile für die Checkliste, statt still zu verwerfen.
- **Ohne Anschluss** dieselbe Eingabe als Checkliste (Spec).

## Offen, vor dem Bau zu klären

- Probelauf gegen ein Harvest-Testkonto: Aufbau des 422-Bodys, Verhalten bei
  doppeltem Projektnamen und doppelter Zuweisung.
- Ob `GET /v2/users` einen undokumentierten E-Mail-Filter hat; sonst alle laden (Kleinbetrieb:
  wenige Personen).
- Für spätere Anschlüsse: Einheit von `amount` bei Clockify (Cent?, 55 %), Rolle zum Anlegen bei
  Clockify, Aufgaben bei Toggl, ab welcher Version Kimai den Bearer-Token nimmt.
