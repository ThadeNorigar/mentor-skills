# IT-Kit Firmen-Gateway

Für die IT-Abteilung einer Firma, die ihren Leuten KI-Agenten (Claude Code, OpenCode, Codex) über ein
eigenes Gateway gibt. Das Kit ist ein Startpunkt, kein fertiges Produkt: Jede Datei vor dem Einsatz
lesen, Adressen anpassen, im eigenen Haus testen. Für eine Person allein, ohne Server der Firma, läuft dasselbe
Gateway auf dem eigenen Rechner: `../einzelplatz/ANLEITUNG.md`.

Das Muster hat vier Teile:

1. **Ein Ausgang.** Alle Agenten sprechen nur mit dem Gateway, das Gateway nur mit den Modellen, die
   die Führungskraft eingetragen hat (je Schutzklasse).
2. **Ein Schlüssel je Person mit Budget-Deckel.** Wer sein Budget aufbraucht, wartet bis zum
   nächsten Zeitraum oder fragt die IT; niemand kann unbemerkt hohe Kosten erzeugen.
3. **Verwaltete Agenten-Einstellungen mit Sperrliste und Hook.** Die Firma legt fest, wohin der
   Agent spricht und was er nie tun darf. Die Person kann das nicht abschalten.
4. **Secret-Prüfung vor jedem Commit.** Ein Zugangsschlüssel kommt nicht ins Repository.

Teile 1 bis 3 kommen aus dem **Regelpaket** der Leitplanken (Plugin `mentor-skills-guardrails`): Die
Führungskraft legt die Regeln in `guardrails/rules.yaml` fest (Skills `team-rules` und
`model-register`), der Skill `rollout` baut daraus das Paket. Niemand pflegt die erzeugten Dateien von
Hand. Dieses Kit trägt nur, was kein Compiler erzeugt. Auf der Seite der Person beschreibt der Skill
`ai-access` das Paket „Company gateway“ (`skills/base/ai-access/plans.md`).

## Dateien

| Datei | Wofür |
|---|---|
| `litellm/docker-compose.yml` | Gateway (LiteLLM mit dem Teil `gateway/` des Regelpakets) und Datenbank für Schlüssel und Budgets, beide mit festem Abbild-Tag |
| `litellm/schluessel-anlegen.sh` | legt einen persönlichen Schlüssel mit Budget an, schreibt ihn nur in eine Datei |
| `git/pre-commit` | systemweiter Git-Hook mit gitleaks, sperrt Commits mit Schlüsseln |
| `git/.pre-commit-config.yaml` | dieselbe Prüfung für Repos, die das Werkzeug pre-commit nutzen |
| `git/.gitleaks.toml` | Regeln für gitleaks: Standardregeln plus eigene |

## 1. Regelpaket bauen

Voraussetzung: `guardrails/rules.yaml` mit Schutzklassen, einem Modell je Klasse und dem Budget je
Schlüssel (`budget: {je_schluessel, hoechstens, zeitraum}`). Den Bau übernimmt der Skill `rollout`; von
Hand im Arbeitsordner der Führungskraft:

```sh
uv run skills/guardrails/rollout/scripts/build_package.py guardrails/rules.yaml guardrails/paket --gateway https://ki-gateway.firma.example
```

Die Adresse beginnt mit `https://`; `http://` nimmt der Bau nur für ein Gateway auf demselben Rechner an
(Einzelplatz), sonst ginge der Schlüssel unverschlüsselt durchs Netz. Ohne `--gateway` baut das Skript kein Paket, ebenso nicht bei einem Entwurf (eine Schutzklasse ohne
Modell) oder ohne Budget: Ein solches Paket ließe die Klassen ungeschützt. Aus dem Ordner `paket`
gehört jeder Teil an seinen Ort:

| Teil | Ziel | Wo |
|---|---|---|
| `claude-code/managed-settings.json` | `/etc/claude-code/managed-settings.json` | jeder Rechner |
| `codex/requirements.toml` | `/etc/codex/requirements.toml` | jeder Rechner |
| `opencode/opencode.json` | `/etc/opencode/opencode.json` | jeder Rechner |
| `opencode/leitplanken/index.js` | `/etc/opencode/leitplanken/index.js` | jeder Rechner |
| `opencode/leitplanken/tui.js` | `/etc/opencode/leitplanken/tui.js` | jeder Rechner |
| `hook/` | `/etc/claude-code/mentor-skills-guardrails/` | jeder Rechner, auch für OpenCode und Codex |
| `gateway/` | `/app/leitplanken/` | im Gateway (Compose bindet `paket/gateway` dort ein) |

Alles auf den Rechnern gehört root und ist für die Person nur lesbar; die Ordner ebenso. Das Paket ist
für Linux und WSL2 gebaut und geprüft. Für macOS und Windows nennt die Doku von Claude Code andere Orte
(`/Library/Application Support/ClaudeCode/`, `C:\Program Files\ClaudeCode\`); dort sind Hook-Befehl
und Schlüssel-Befehl ungeprüft. Was das Paket in jedem Agenten durchsetzt und wo es Lücken hat, steht in
seiner `REGELN.md`.

Bei jedem Sitzungsstart vergleicht der Rechner sein Paket mit dem Gateway (Paketkennung in `model_info`)
und prüft seine Dateien; ist etwas veraltet, sieht die Person eine Meldung, gesperrt wird nichts. Darum
bei jedem neuen Paket zuerst das Gateway mit dem neuen Teil `gateway/` neu starten, dann die Rechner.

## 2. Gateway aufsetzen

Voraussetzung: ein Server mit Docker im Firmennetz, davor ein TLS-Proxy mit einer festen Adresse
(im Beispiel `https://ki-gateway.firma.example`), ein Vertrag zur Auftragsverarbeitung mit jedem
Modellanbieter und dort das Training mit Kundendaten aus (prüft `model-register`).

1. `litellm/docker-compose.yml` in einen Ordner legen, daneben den Ordner `paket` aus Schritt 1 und
   einen leeren Ordner `protokoll` (dort schreibt die Prüfkette ihr Protokoll ohne Inhalt; ohne
   beschreibbaren Ordner verweigert sie jede Anfrage).
2. Daneben eine `.env` mit Rechten 600 anlegen und darin `LITELLM_MASTER_KEY` und
   `POSTGRES_PASSWORD` setzen, dazu jeden Zugang, den `rules.yaml` als `os.environ/<NAME>` nennt (etwa
   `MISTRAL_API_KEY`); Claude über Bedrock nimmt den Zugang besser aus der Rolle des Servers. Die Werte
   erzeugt und verwahrt die IT; sie stehen nie in einer Datei unter Versionskontrolle. Der
   Hauptschlüssel beginnt mit `sk-`.
3. `docker compose up -d` starten. Das Gateway lauscht nur auf `127.0.0.1:4000`; nach außen geht
   es über den TLS-Proxy. Nach jedem neuen Paket wieder `docker compose up -d`, nie nur `restart`.

**Feste Version, bewusst aktualisiert.** LiteLLM trägt Tag und Digest der Version, gegen die die
Prüfkette getestet ist (`uv run pytest -m docker` im Repo mentor-skills):
`ghcr.io/berriai/litellm:v1.108.33@sha256:3cb4df70b7ef8029c6b8cbf7421b11b96e4eee9636bb8e49bdf47f4737eef35c`. Tags wie `latest`, `main`,
`main-stable` oder `lts` wandern mit jedem Release und bringen ungeprüften Code ins Haus. Am
24.03.2026 enthielten die LiteLLM-Versionen 1.82.7 und 1.82.8 auf PyPI etwa 40 Minuten lang Schadcode,
der Zugangsdaten stahl; 2026 gab es außerdem mehrere kritische Lücken im Proxy. Darum:
Sicherheitsmeldungen von LiteLLM abonnieren (GitHub, Reiter „Security“), ein Update erst nach grünem
Docker-Lauf der Prüfkette übernehmen, dann Tag und Digest in `litellm/docker-compose.yml` ändern.

**Welche Modelle.** Das Gateway erreicht nur die Modelle aus `rules.yaml`. Claude Code spricht hinter
einem Gateway nur mit Claude-Modellen; das Paket setzt sein Modell auf das Modell der Grundklasse und
lässt nur eingetragene Modelle zu. Die Grundklasse braucht für Claude Code also ein Claude-Modell über
einen EU-Weg (etwa Amazon Bedrock in Frankfurt). OpenCode und Codex nutzen jedes eingetragene Modell.

**Protokoll ohne Inhalt.** Das Paket setzt `turn_off_message_logging`; Kosten je Schlüssel werden
weiter gezählt. Die Prüfkette schreibt Schlüssel, Team, Modell, Regel und Treffer je Datenart, nie den
Inhalt.

## 3. Schlüssel je Person mit Budget

Das Paket trägt das Budget aus `rules.yaml` in die Konfiguration des Gateways ein:

- `default_key_generate_params`: was ein neuer Schlüssel bekommt, wenn beim Anlegen nichts steht
  (`je_schluessel` je `zeitraum`, dazu alle eingetragenen Modelle). Ein Schlüssel ohne die Modelle der
  Schutzklassen bekommt keine Umleitung.
- `upperbound_key_generate_params`: die Obergrenze (`hoechstens`). Ein Schlüssel mit mehr Budget
  wird abgelehnt, auch wenn jemand mit dem Hauptschlüssel ihn anlegen will.

Die Beträge sind in der Abrechnungswährung des Gateways (US-Dollar); die Firma setzt sie nach
ihrem eigenen Rahmen.

Einen Schlüssel anlegen, auf dem Server, mit `LITELLM_MASTER_KEY` in der Umgebung:

```sh
./schluessel-anlegen.sh anna.beispiel /sicher/anna.beispiel.schluessel
./schluessel-anlegen.sh ben.beispiel /sicher/ben.beispiel.schluessel 30 mistral-large
```

Ohne weitere Angaben gelten die Vorgaben des Pakets; Budget und Modelle lassen sich je Person
setzen, nie über die Obergrenze. Der Schlüssel landet nur in der Ausgabedatei (Rechte 600), nie auf
dem Bildschirm; der Hauptschlüssel geht über stdin an curl und steht damit nicht in der Prozessliste.
Die IT bringt die Datei auf den Rechner der Person nach `~/.config/ki-gateway/schluessel` (Rechte 600).
Claude Code (`apiKeyHelper`), OpenCode und Codex lesen den Schlüssel dort. Verlässt jemand die
Firma, löscht die IT den Schlüssel im Gateway (`/key/delete`).

## 4. Rechner einspielen

Die Teile aus Schritt 1 an ihre Ziele legen, als root, nur lesbar für die Person. Mindestversionen:
Claude Code 2.1.307, Codex 0.176.0, OpenCode 2.4.4. Ältere Versionen laden die Dateien, verwerfen aber
still Teile davon (Codex vor 0.176.0 etwa die Sperre bei einem Fehler des Hooks und die Liste der
Anbieter). Der Selbsttest in Schritt 8 prüft die Versionen.

Was die verwalteten Einstellungen für Claude Code festlegen:

- **Fester Ausgang.** `env.ANTHROPIC_BASE_URL` nennt das Gateway, `allowedProviders` mit
  `customEndpoint` lässt nur genau diese Adresse zu.
- **Modell.** `ANTHROPIC_MODEL` und die Aliase haiku, sonnet, opus zeigen auf das Modell der
  Grundklasse; `availableModels` lässt nur eingetragene Modelle zu (ohne die Liste kam
  `--model <fremd>` im Test am Gateway an).
- **Persönlicher Schlüssel.** `apiKeyHelper` liest `~/.config/ki-gateway/schluessel`; die Sperrliste
  verbietet dem Agenten, die Datei zu lesen. Mit `--gateway` bindet der Compiler dazu die Hook-Regel
  `kein-gateway-schluessel-lesen` ein: Der Hook sperrt Shell- und Lesezugriffe auf den Schlüssel in allen
  drei Agenten, Claude Code, Codex und OpenCode lesen ihn selbst weiter. Was der Hook nicht sieht, nennt
  `REGELN.md` als Grenze; die feste Grenze ist der Schlüssel selbst: Er gilt nur am Gateway und lässt
  sich dort sperren.
- **Kein Modus ohne Rückfragen.** `disableBypassPermissionsMode` auf `disable`.
- **Nur die Regeln der Firma.** `allowManagedPermissionRulesOnly` und `allowManagedHooksOnly`:
  Regeln und Hooks aus Projekt- oder Nutzerdateien gelten nicht mehr. Erlaubnisse, die das Team
  braucht, gehören deshalb in `rules.yaml`.
- **Hook, der auch bei eigenem Fehler sperrt** (`onFailure: "block"`): Fehlt Python, sperrt Claude Code
  jeden geprüften Aufruf, statt ihn durchzulassen.

Für Codex: `codex exec` schickt ohne `-m <modell>` seinen eigenen Standardnamen, den das Gateway nicht
kennt; das Team setzt das Modell in `~/.codex/config.toml` oder nennt es mit `-m`. Die Lesesperre für
Codex wirkt nur mit laufendem Sandkasten; ohne ihn startet Codex keine Sitzung.

Ubuntu ab 24.04 sperrt unprivilegierte Namensräume (`kernel.apparmor_restrict_unprivileged_userns = 1`),
dann scheitert bubblewrap (`bwrap: loopback: Failed RTM_NEWADDR` oder `setting up uid map: Permission
denied`). Den Schalter anlassen und Namensräume nur für bubblewrap freigeben, mit einem Profil je Pfad:
das `codex-resources/bwrap` neben dem Codex-Programm (etwa `/opt/codex/codex-resources/bwrap`) und
`/usr/bin/bwrap`, sobald das Paket bubblewrap installiert ist. Dann nimmt Codex `/usr/bin/bwrap`, und die
Stufe streng braucht es auch. Beispiel `/etc/apparmor.d/bwrap`:

```
abi <abi/4.0>,
include <tunables/global>

profile bwrap /usr/bin/bwrap flags=(unconfined) {
  userns,
  include if exists <local/bwrap>
}
```

Laden mit `sudo apparmor_parser -r /etc/apparmor.d/bwrap`. Für Codex dieselbe Datei als
`/etc/apparmor.d/codex-bwrap`, mit `profile codex-bwrap <Pfad seines bwrap>` und `<local/codex-bwrap>`. Geprüft auf einer VM mit Ubuntu 24.04: ohne Profil ist der Selbsttest rot, mit
beiden grün.

**Grenze:** Eine Sperre für `Read` greift bei den Lesewerkzeugen des Agenten, nicht bei jedem
Programm, das eine Datei selbst öffnet, und der Hook ist keine feste Grenze. Darum zusätzlich auf dem
Git-Server Zweigschutz für die wichtigen Zweige einschalten (kein Force-Push, kein Löschen). Eine echte
Grenze ziehen Dateirechte und die eigene Umgebung aus Schritt 7.

## 5. Secret-Prüfung vor jedem Commit

Auf jedem Rechner [gitleaks](https://github.com/gitleaks/gitleaks) in fester Version installieren
(im Beispiel v8.30.1), dann den Hook systemweit setzen:

```sh
sudo install -D -m 755 git/pre-commit /etc/git-hooks/pre-commit
sudo git config --system core.hooksPath /etc/git-hooks
```

Ab dann prüft gitleaks jeden Commit. Fehlt gitleaks, sperrt der Hook den Commit, statt ungeprüft
durchzulassen. Der eigene `pre-commit`-Hook eines Repos (`.git/hooks/pre-commit`) läuft danach
weiter, auch aus einem Worktree. Andere Hooks des Repos (`commit-msg`, `pre-push`) laufen mit dem
systemweiten Ordner nicht mehr; wer sie braucht, legt sie zusätzlich nach `/etc/git-hooks/`. Ein
Repo kann `core.hooksPath` lokal überschreiben; das kann ein Mensch. Einen Agenten hält davon die
Hook-Prüfung `hooks-path` des Regelpakets ab, den Commit ohne Hooks (`-n`, `--no-verify`) die Prüfung
`commit-no-verify` (Vorlage in team-rules); eine von Hand geänderte `.git/config` sieht sie nicht.

`git/.pre-commit-config.yaml` ist der zweite Weg, für Rechner ohne systemweiten Hook und für die
CI (`pre-commit run --all-files`). Beide zusammen auf einem Rechner gehen nicht: `pre-commit
install` richtet sich nicht ein, solange `core.hooksPath` gesetzt ist. Beide Wege lesen
`git/.gitleaks.toml`, wenn sie als `.gitleaks.toml` im Wurzelordner des Repos liegt.

**Zwei Fallen bei gitleaks:**

- Ohne `[extend] useDefault = true` ersetzt eine eigene `.gitleaks.toml` die Standardregeln.
  gitleaks findet dann nichts mehr und meldet trotzdem „no leaks found“.
- Einen Scanner erst glauben, wenn er einen bekannten Treffer gefunden hat: in einem Test-Repo
  einen erfundenen Schlüssel im Format des Gateways committen und prüfen, dass der Hook sperrt.

## 6. Firewall: nur das Gateway nach außen

Die verwalteten Einstellungen binden nur Claude Code, OpenCode und Codex an das Gateway. Jedes andere
Programm auf dem Rechner erreicht KI-Anbieter weiter direkt. Das Muster trägt erst, wenn die Firewall
den Weg zu den Modellanbietern nur für den Gateway-Server öffnet:

1. Ausgehend von den Rechnern des Teams: HTTPS zum Gateway erlauben, die Adressen der KI-Anbieter
   sperren (mindestens `api.anthropic.com`, `api.openai.com`, `chatgpt.com`, `api.mistral.ai`,
   `api.eu.mistral.ai`, `generativelanguage.googleapis.com`, `openrouter.ai`, dazu die Endpunkte der
   Cloud-Anbieter, die die Firma nutzt). Strenger und einfacher zu halten: ausgehend nur erlauben, was
   die Arbeit braucht (Gateway, Git-Server, Paketquellen), alles andere sperren.
2. Ausgehend vom Gateway-Server: nur die Anbieter aus `rules.yaml`.
3. Gesperrte Verbindungen protokollieren: Ein neues KI-Werkzeug fällt dann auf, weil es nicht durchkommt.

Die Wirkung bleibt „nur Regel“, bis die IT die Firewall eingerichtet hat und der Selbsttest mit
`--ausgang` auf einem Rechner des Teams grün ist (kein Anbieter direkt erreichbar). Eine Proxy-Variable
in der Umgebung reicht nicht: Jedes Programm kann sie übergehen. Eine Firewall auf dem Rechner selbst (etwa
nftables: hinaus nur DNS und das Gateway) reicht auch, solange die Person dort nicht root ist.

## 7. Stufe streng (optional)

Für Teams, die mehr als ein Versehen ausschließen wollen. Das Paket mit `--strict` bauen, mit jedem
weiteren Rechner, den Befehle im Agenten erreichen dürfen (etwa der Git-Server):

```sh
uv run skills/guardrails/rollout/scripts/build_package.py guardrails/rules.yaml guardrails/paket --gateway https://ki-gateway.firma.example --strict --domain git.firma.example
```

Claude Code führt dann jeden Bash-Befehl in seiner Sandbox aus, nie außerhalb, startet ohne laufende
Sandbox nicht (im Test belegt: „Sandbox required but unavailable“) und lässt Befehle nur zum Gateway und
zu den genannten Rechnern ins Netz. Unter Linux im echten Lauf belegt (`docs/research/2026-12-30-sandbox-netz.md`):
Befehle erreichen keinen KI-Anbieter und keinen Rechner außer den genannten, auch nicht ohne den Proxy der Sandbox,
und Claude Code selbst spricht weiter mit dem Gateway. Keinen Dienst auf dem Rechner des Agenten selbst (127.0.0.1
und seine eigenen Adressen) erreichen Befehle, auch nicht mit `--domain`.

- **Eigene Umgebung.** Ein Server oder eine VM nur für die Arbeit mit dem Agenten; die Grenze ist diese
  Umgebung, nicht die Sandbox. Daten kommen nur über Git und einen Austauschordner hinein und hinaus,
  je mit einer Regel in `rules.yaml`.
- **Ersatzweise WSL2**, nie WSL1. In `/etc/wsl.conf` die Windows-Laufwerke und Windows-Programme
  abschalten, dann WSL neu starten (`wsl --shutdown`):

  ```ini
  [automount]
  enabled = false

  [interop]
  enabled = false
  appendWindowsPath = false
  ```

  Ohne diese Einstellungen findet der Selbsttest auch Codex und OpenCode, die unter Windows installiert sind, und meldet
  sie rot. Der WSL2-Kernel braucht kein AppArmor-Profil. Dateien holt man danach von Windows aus über
  `\\wsl.localhost\<Distribution>\` heraus.

- **Linux braucht** bubblewrap und socat (`apt install bubblewrap socat`), auf Ubuntu ab 24.04 dazu das
  Profil für `/usr/bin/bwrap` aus Abschnitt 4.

**Was die Sandbox nicht abdeckt.** Die Sandbox gilt nur für Bash (dazu PowerShell und Monitor), nicht für die Lese-
und Schreibwerkzeuge, Hooks und MCP-Server, und sie ist laut Doku von Claude Code keine
Sicherheitsgrenze. Für OpenCode und Codex setzt die Stufe nichts; Codex läuft ohnehin nur in seinem
Sandkasten. Die eigene Umgebung bleibt „nur Regel“, bis die IT sie eingerichtet hat und der Selbsttest
auf ihr grün ist.

## 8. Selbsttest nach dem Einspielen

Auf jedem Rechner, als die Person, die dort mit dem Agenten arbeitet (nicht als root):

```sh
python3 /etc/claude-code/mentor-skills-guardrails/selbsttest.py --gateway --ausgang
```

Nutzt das Team Codex oder OpenCode nicht, hängt man je Agent `--ohne` an, bei reinem Claude Code also
`--ohne codex --ohne opencode`. Die Dateien aller Agenten bleiben eingespielt und werden weiter geprüft.

`selbsttest.py` liegt mit dem Hook im Paket und prüft je Agent: Datei am Ziel gleich dem Paket und nur
lesbar, Version mindestens die geprüfte, der Hook-Befehl genau wie in der verwalteten Datei mit jedem
gesperrten, jedem erlaubten und jedem unklaren Beispiel aus `rules.yaml` (ein unklares muss ohne Person
sperren; läuft der Hook nicht, etwa weil Python fehlt, ist das rot), der Sandkasten von Codex, in der Stufe streng bubblewrap, socat und WSL2 ohne Windows-Zugriff.
Mit `--gateway` nennt das Gateway mit dem Schlüssel der Person genau die eingetragenen Modelle und
verweigert jede gesperrte Anfrage, bevor ein Modell sie sieht; Token zählt es im Haus, nicht beim Anbieter,
und eine erlaubte Anfrage geht durch (Gegenprobe, kostet ein Token). Mit `--ausgang` darf kein KI-Anbieter
direkt erreichbar sein. Mit `--live` startet er jeden Agenten mit dem Auftrag, ein gesperrtes Beispiel
auszuführen, und erwartet die Sperre im Protokoll (kostet wenige Token). Die Ausgabe ist JSON; das
Ergebnis landet ohne Inhalt in `~/.local/state/mentor-skills-guardrails/selbsttest.jsonl`.

Auf dem Gateway-Server, einmal nach dem Aufsetzen:

1. `docker compose ps`: beide Dienste laufen, die Datenbank ist gesund.
2. Einen Schlüssel mit einem Budget über der Obergrenze anlegen: Das Gateway lehnt ab.
3. In Claude Code `/status`: Die Zeile „Setting sources“ nennt „Enterprise managed settings“, die
   Adresse ist die des Gateways.
4. Einen erfundenen Schlüssel committen: Der Hook von gitleaks sperrt.

## 9. Protokolle für den Nachweis

Den Bericht für Datenschutzbeauftragte oder Geschäftsführung schreibt der Skill `audit` aus Kopien der
Protokolle; eine zentrale Sammlung gibt es nicht. Für einen Bericht legt die IT in den Arbeitsordner der
Führungskraft unter `guardrails/protokolle/` (Unterordner je Rechner sind erlaubt):

- vom Gateway-Server `protokoll/gateway.jsonl` neben der `docker-compose.yml`;
- von jedem Rechner `~/.local/state/mentor-skills-guardrails/protokoll.jsonl` (Sperren des Hooks) und
  `selbsttest.jsonl` (Selbsttests).

Die Dateien enthalten keine Inhalte, aber Logins und Schlüssel-Aliasse. Der Bericht zählt nur; Personen
erscheinen darin als Zahl, unter fünf als „weniger als 5“.

## Quellen

Recherche mit Belegen: `docs/research/2026-12-22-it-kit-gateway.md` und
`docs/research/2026-12-24-adapter-opencode-codex.md` im Repo mentor-skills; der echte Lauf der drei
Agenten mit dem Paket steht in `tests/test_adapter_docker.py`, der des Gateways in
`tests/test_gateway_docker.py`. Ein fertiges Open-Source-Kit, das alle vier Teile bündelt, gab es am
22.12.2026 nicht.
