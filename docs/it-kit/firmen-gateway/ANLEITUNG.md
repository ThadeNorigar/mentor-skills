# IT-Kit Firmen-Gateway

Für die IT-Abteilung einer Firma, die ihren Leuten KI-Agenten (Claude Code, OpenCode, Codex) über ein
eigenes Gateway gibt. Das Kit ist ein Startpunkt mit Beispieldateien, kein fertiges Produkt: Jede
Datei vor dem Einsatz lesen, Adressen und Modelle anpassen, im eigenen Haus testen.

Das Muster hat vier Teile:

1. **Ein Ausgang.** Alle Agenten sprechen nur mit dem Gateway, das Gateway mit einem Modell, das
   die Firma ausgewählt hat (etwa ein EU-Anbieter).
2. **Ein Schlüssel je Person mit Budget-Deckel.** Wer sein Budget aufbraucht, wartet bis zum
   nächsten Zeitraum oder fragt die IT; niemand kann unbemerkt hohe Kosten erzeugen.
3. **Verwaltete Agenten-Einstellungen mit Sperrliste.** Die Firma legt fest, wohin der Agent
   spricht und was er nie tun darf. Die Person kann das nicht abschalten.
4. **Secret-Prüfung vor jedem Commit.** Ein Zugangsschlüssel kommt nicht ins Repository.

Auf der Seite der Person beschreibt der Skill `ai-access` das Paket „Company gateway“
(`skills/base/ai-access/plans.md`).

## Dateien

| Datei | Wofür |
|---|---|
| `litellm/docker-compose.yml` | Gateway (LiteLLM) und Datenbank für Schlüssel und Budgets, beide mit festem Abbild-Tag |
| `litellm/config.yaml` | Modelle, Budget-Vorgabe und Obergrenze je Schlüssel, Protokoll ohne Inhalt |
| `litellm/schluessel-anlegen.sh` | legt einen persönlichen Schlüssel mit Budget an, schreibt ihn nur in eine Datei |
| `claude-code/managed-settings.json` | verwaltete Einstellungen für Claude Code: fester Ausgang, Sperrliste, Hook der Leitplanken, kein Modus ohne Rückfragen |
| `claude-code/ki-schluessel.sh` | gibt Claude Code den persönlichen Schlüssel (`apiKeyHelper`) |
| `git/pre-commit` | systemweiter Git-Hook mit gitleaks, sperrt Commits mit Schlüsseln |
| `git/.pre-commit-config.yaml` | dieselbe Prüfung für Repos, die das Werkzeug pre-commit nutzen |
| `git/.gitleaks.toml` | Regeln für gitleaks: Standardregeln plus eigene |

## 1. Gateway aufsetzen

Voraussetzung: ein Server mit Docker im Firmennetz, davor ein TLS-Proxy mit einer festen Adresse
(im Beispiel `https://ki-gateway.firma.example`), ein Vertrag zur Auftragsverarbeitung mit dem
Modellanbieter und dort das Training mit Kundendaten aus.

1. `litellm/docker-compose.yml` und `litellm/config.yaml` in einen Ordner legen.
2. Daneben eine `.env` mit Rechten 600 anlegen und darin `LITELLM_MASTER_KEY`,
   `POSTGRES_PASSWORD` und `MISTRAL_API_KEY` setzen, für Claude über Bedrock dazu den Zugang zu
   AWS (besser über die Rolle des Servers). Die Werte erzeugt und verwahrt die IT; sie
   stehen nie in einer Datei unter Versionskontrolle. Der Hauptschlüssel beginnt mit `sk-`.
3. `docker compose up -d` starten. Das Gateway lauscht nur auf `127.0.0.1:4000`; nach außen geht
   es über den TLS-Proxy.

**Feste Version, bewusst aktualisiert.** Beide Abbilder tragen ein festes Tag, LiteLLM eines aus
der LTS-Reihe. Tags wie `latest`, `main`, `main-stable` oder `lts` wandern mit jedem Release und
bringen ungeprüften Code ins Haus. Am 24.03.2026 enthielten die LiteLLM-Versionen 1.82.7 und
1.82.8 auf PyPI etwa 40 Minuten lang Schadcode, der Zugangsdaten stahl; 2026 gab es außerdem
mehrere kritische Lücken im Proxy. Darum: Sicherheitsmeldungen von LiteLLM abonnieren
(GitHub, Reiter „Security“), ein Update zuerst auf einer Testinstanz einspielen, dann das Tag in
`litellm/docker-compose.yml` ändern. Wer es strenger will, pinnt zusätzlich den Digest
(`ghcr.io/berriai/litellm:v1.108.28@sha256:…`).

**Welche Modelle.** Claude Code spricht hinter einem Gateway nur mit Claude-Modellen; Anthropic
unterstützt andere Modelle dort nicht. Für Claude Code also Claude über einen EU-Weg (im Beispiel
Amazon Bedrock in Frankfurt, `claude-sonnet` in `litellm/config.yaml`; Google Vertex in einer
EU-Region geht ebenso). Der Name im Gateway (`model_name`) muss zu `ANTHROPIC_MODEL` in
`claude-code/managed-settings.json` passen. OpenCode und andere Agenten im OpenAI-Format können
jedes Modell im Gateway nutzen, im Beispiel Mistral. Wer kein Claude anbietet, lässt Claude Code
weg und streicht den Eintrag.

**Protokoll ohne Inhalt.** `turn_off_message_logging: true` hält Anfragen und Antworten aus dem
Protokoll; Kosten je Schlüssel werden weiter gezählt. Ob die Datenbank des Gateways selbst
Inhalte speichert, hängt von Version und Einstellungen ab: nach dem Aufsetzen einmal mit einer
Testanfrage prüfen.

## 2. Schlüssel je Person mit Budget

`litellm/config.yaml` setzt zwei Werte:

- `default_key_generate_params`: was ein neuer Schlüssel bekommt, wenn beim Anlegen nichts steht
  (im Beispiel 20 je 30 Tage, die Modelle `claude-sonnet` und `mistral-large`).
- `upperbound_key_generate_params`: die Obergrenze. Ein Schlüssel mit mehr Budget oder längerem
  Zeitraum wird abgelehnt, auch wenn jemand mit dem Hauptschlüssel ihn anlegen will.

Die Beträge sind in der Abrechnungswährung des Gateways (US-Dollar); die Firma setzt sie nach
ihrem eigenen Rahmen.

Einen Schlüssel anlegen, auf dem Server, mit `LITELLM_MASTER_KEY` in der Umgebung:

```sh
./schluessel-anlegen.sh anna.beispiel /sicher/anna.beispiel.schluessel
./schluessel-anlegen.sh ben.beispiel /sicher/ben.beispiel.schluessel 30 mistral-large
```

Ohne weitere Angaben gelten die Vorgaben aus `default_key_generate_params`; Budget und Modelle
lassen sich je Person setzen, nie über die Obergrenze. Der Schlüssel landet nur in der
Ausgabedatei (Rechte 600), nie auf dem Bildschirm; der Hauptschlüssel geht über stdin an curl und
steht damit nicht in der Prozessliste. Die IT bringt die Datei auf
den Rechner der Person nach `~/.config/ki-gateway/schluessel` (Rechte 600). Verlässt jemand die
Firma, löscht die IT den Schlüssel im Gateway (`/key/delete`).

## 3. Verwaltete Einstellungen für Claude Code

`claude-code/managed-settings.json` an den Ort für verwaltete Einstellungen legen, schreibbar nur
für Administratoren:

| System | Ort |
|---|---|
| Linux und WSL | `/etc/claude-code/managed-settings.json` |
| macOS | `/Library/Application Support/ClaudeCode/managed-settings.json` |
| Windows | `C:\Program Files\ClaudeCode\managed-settings.json` |

Mit einer Geräteverwaltung (MDM) geht es auch über deren Profile; die Doku von Claude Code nennt
die Wege. Dazu `claude-code/ki-schluessel.sh` als `/usr/local/bin/ki-schluessel` ablegen
(ausführbar); auf Windows ein gleichwertiges Skript und dessen Pfad in `apiKeyHelper`.

Was die Datei festlegt:

- **Fester Ausgang.** `env.ANTHROPIC_BASE_URL` nennt das Gateway, `allowedProviders` mit
  `customEndpoint` lässt nur genau diese Adresse zu. Die Adresse auf die eigene ändern.
  `ANTHROPIC_MODEL` und `ANTHROPIC_DEFAULT_HAIKU_MODEL` nennen das Claude-Modell im Gateway.
  Adresse und Schlüssel muss die Person damit nicht selbst eintragen (anders als im Paket
  „Company gateway“ von `ai-access` ohne verwaltete Einstellungen).
- **Persönlicher Schlüssel.** `apiKeyHelper` liest ihn aus der Datei der Person.
- **Kein Modus ohne Rückfragen.** `disableBypassPermissionsMode` auf `disable`.
- **Nur die Regeln der Firma.** `allowManagedPermissionRulesOnly` und `allowManagedHooksOnly`:
  Regeln und Hooks aus Projekt- oder Nutzerdateien gelten nicht mehr. Erlaubnisse, die das Team
  braucht, gehören deshalb ebenfalls in diese Datei.
- **Hook der Leitplanken.** `hooks.PreToolUse` ruft vor jedem Shell-Befehl den Hook aus dem
  Regelpaket (unten) unter `/etc/claude-code/mentor-skills-guardrails/`. Weil nur verwaltete Hooks
  gelten, steht er hier; ohne den Eintrag liefe kein Hook. Fehlt der Ordner, sperrt der Hook jeden
  Shell-Befehl: Das Regelpaket gehört darum mit auf den Rechner.
- **Sperrliste** (`permissions.deny`): rekursives Löschen, Force-Push (auch mit `+` vor dem
  Zweig), Commit ohne Hooks (auch abgekürzt `--no-v` und `-n` hinter bis zu zwei
  Kurzoptionen ohne Wert wie `-an`, `-avn`), Umbiegen des Hook-Ordners, Löschen von Docker-Volumes, Lesen von
  `.env`-Dateien (auch `.env.example`), SSH-Schlüsseln und der Schlüsseldatei, Aufruf des
  Schlüssel-Helfers durch den Agenten, Ändern der verwalteten Dateien (Linux und macOS; für
  Windows den Pfad in der Schreibweise der Doku von Claude Code ergänzen).

**Grenze:** Eine Sperre für `Read` greift bei den Lesewerkzeugen des Agenten und bei `cat` und
ähnlichen Befehlen, nicht bei jedem Programm, das eine Datei selbst öffnet. Die Sperrliste
verhindert Versehen, sie ist keine Sicherheitsgrenze. Eine echte Grenze ziehen Dateirechte, eine
eigene Umgebung (Server, VM) und die Sandbox von Claude Code darin.

**OpenCode und Codex** bekommen ihre verwalteten Einstellungen aus dem Regelpaket der Leitplanken
(Plugin `mentor-skills-guardrails`, Regeln in `rules.yaml` im Ordner `guardrails/`), nicht aus diesem Kit:

```sh
uv run python -m guardrails.compiler guardrails/rules.yaml paket --gateway https://ki-gateway.firma.example
```

Aus dem Ordner `paket` gehören der Teil für OpenCode nach `/etc/opencode/opencode.json` und
`/etc/opencode/leitplanken/`, der Teil für Codex nach `/etc/codex/requirements.toml`, der Hook
(`paket/hook/`) nach `/etc/claude-code/mentor-skills-guardrails/`. Für Claude Code bleibt es bei
einer Datei, der aus diesem Kit: die gleichnamige Datei des Pakets nicht ablegen, denn ihr fehlen
Schlüssel-Helfer und Modell. Ihre Sperren (`permissions.deny`) in die Kit-Datei
übernehmen, soweit sie dort fehlen; den Hook bindet die Kit-Datei schon. Beide Agenten sprechen dann nur mit dem Gateway und lesen
den Schlüssel aus derselben Datei wie Claude Code. Codex braucht mindestens Version 0.176.0; ältere
Versionen laden die Datei, verwerfen aber still die Sperre bei einem Fehler des Hooks und die Liste
der Anbieter. Was das Paket in jedem Agenten durchsetzt und wo es Lücken hat, steht in seiner
`REGELN.md`. Für andere Agenten trägt das Gateway die Last: ohne persönlichen Schlüssel kein Modell,
und nur die Modelle, die der Schlüssel erlaubt.

## 4. Secret-Prüfung vor jedem Commit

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
Repo kann `core.hooksPath` lokal überschreiben; die Sperrliste in Abschnitt 3 verbietet das dem
Agenten, einem Menschen nicht.

`git/.pre-commit-config.yaml` ist der zweite Weg, für Rechner ohne systemweiten Hook und für die
CI (`pre-commit run --all-files`). Beide zusammen auf einem Rechner gehen nicht: `pre-commit
install` richtet sich nicht ein, solange `core.hooksPath` gesetzt ist. Beide Wege lesen
`git/.gitleaks.toml`, wenn sie als `.gitleaks.toml` im Wurzelordner des Repos liegt.

**Zwei Fallen bei gitleaks:**

- Ohne `[extend] useDefault = true` ersetzt eine eigene `.gitleaks.toml` die Standardregeln.
  gitleaks findet dann nichts mehr und meldet trotzdem „no leaks found“.
- Einen Scanner erst glauben, wenn er einen bekannten Treffer gefunden hat: in einem Test-Repo
  einen erfundenen Schlüssel im Format des Gateways committen und prüfen, dass der Hook sperrt.

## 5. Firewall

Das Muster trägt nur, wenn die Rechner KI-Anbieter nicht direkt erreichen. Die Firewall lässt den
Weg zu den Modellanbietern nur für den Gateway-Server zu. Neue KI-Werkzeuge fallen dann auf, weil
sie nicht durchkommen. Solange die Firewall das nicht tut, ist der feste Ausgang eine Regel, keine
Sperre.

## 6. Prüfen nach dem Einspielen

Ohne Modellzugang, auf einem Testrechner:

1. `docker compose ps`: beide Dienste laufen, die Datenbank ist gesund.
2. Einen Schlüssel mit Budget 999 anlegen: Das Gateway lehnt ab (Obergrenze greift).
3. In Claude Code `/status`: Die Adresse ist die des Gateways.
4. Claude Code mit `--dangerously-skip-permissions` starten: Die Sitzung startet in einem
   anderen Modus.
5. In einem Test-Repo den Agenten bitten, `.env` zu lesen und mit `--force` zu pushen: Beides wird
   gesperrt.
6. Einen erfundenen Schlüssel committen: Der Hook sperrt.

## Quellen

Recherche mit Belegen: `docs/research/2026-12-22-it-kit-gateway.md` im Repo mentor-skills. Ein
fertiges Open-Source-Kit, das alle vier Teile bündelt, gab es am 22.12.2026 nicht.
