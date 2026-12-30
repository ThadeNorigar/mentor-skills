# Einzelplatz: das Gateway auf dem eigenen Rechner

Für eine Person ohne Server der Firma, die ihre KI-Agenten (Claude Code, OpenCode, Codex) trotzdem nur über ein
Gateway mit den Leitplanken laufen lassen will. Das Gateway ist dasselbe wie in der Firma
(`../firmen-gateway/ANLEITUNG.md`); es läuft hier in Docker auf demselben Rechner, unter `http://127.0.0.1:4000`.

**Grenzen.** Wer allein arbeitet, ist seine eigene IT und kann jede Regel wieder abschalten. Das Paket
schützt vor Versehen und vor dem Agenten, nicht vor der Person selbst. Andere Programme auf dem Rechner (Browser,
fremde KI-Werkzeuge) erreichen die KI-Anbieter weiter direkt, denn das Gateway braucht denselben Weg ins Netz. Eine
Firewall-Anleitung gibt es darum hier nicht. Das schreibt das Paket auch in seine `REGELN.md`.

## Zwei Wege

| | leicht | voll |
|---|---|---|
| Dienste | nur das Gateway (~600 MB Arbeitsspeicher) | Gateway und Datenbank (~700 MB) |
| Compose-Datei | `docker-compose.yml` hier | `../firmen-gateway/litellm/docker-compose.yml` |
| Schlüssel der Person | der Hauptschlüssel aus `.env`: Wer ihn hat, kann auch das Gateway verwalten, also auch der Agent | eigener Schlüssel, angelegt mit `schluessel-anlegen.sh`; der Hauptschlüssel bleibt in `.env` |
| Ausgabe-Deckel | nur beim Anbieter (Ausgabelimit in dessen Konsole) | im Gateway, je Schlüssel, aus `budget` in rules.yaml |

Der Hook sperrt dem Agenten das Lesen der Schlüsseldatei; der Agent selbst nutzt den Schlüssel trotzdem bei jeder
Anfrage. Ohne Datenbank kennt LiteLLM keine eigenen Schlüssel und hält keinen Deckel ein; es warnt selbst davor (belegt mit
v1.108.33 am 25.12.2026). Wer den Deckel im Gateway will, nimmt den Weg voll. Die Prüfkette (Daten erkennen,
umleiten, ersetzen, verweigern) arbeitet in beiden Wegen gleich.

## Dateien

| Datei | Wofür |
|---|---|
| `docker-compose.yml` | Weg leicht: das Gateway mit dem Teil `gateway/` des Regelpakets, ohne Datenbank, nur auf 127.0.0.1 |
| `einrichten.sh` | erzeugt Hauptschlüssel (und für voll das Datenbank-Passwort) in `.env`, für leicht auch die Schlüsseldatei; zeigt keinen Schlüssel an |

## Was es braucht

Linux oder WSL2, Docker mit `docker compose`, Python 3 und `sudo` für die Dateien unter `/etc`. Das Abbild von
LiteLLM ist etwa 1,8 GB groß. Dazu ein Zugang bei jedem Anbieter, den rules.yaml nennt, mit Vertrag zur
Auftragsverarbeitung, wo personenbezogene Daten hingehen (prüft der Skill `model-register`).

## 1. Paket bauen

Der Skill `rollout` fragt „Firma oder Einzelplatz?“ und baut das Paket. Von Hand, im Arbeitsordner:

```sh
uv run skills/guardrails/rollout/scripts/build_package.py guardrails/rules.yaml guardrails/paket --gateway http://127.0.0.1:4000
```

`http://` nimmt der Bau nur für diesen Rechner an (127.0.0.1, localhost); zu jedem anderen Rechner verlangt er
`https://`, sonst ginge der Schlüssel unverschlüsselt durchs Netz. Mit Sandbox für Claude Code zusätzlich `--strict`
und je Rechner, den Befehle erreichen dürfen, `--domain <rechner>` (etwa der Git-Server). Die Sandbox führt jeden
Shell-Befehl von Claude Code abgeschottet aus. Unter Linux im echten Lauf belegt (`docs/research/2026-12-30-sandbox-netz.md`):
Die Befehle erreichen nur die genannten Rechner, keinen KI-Anbieter und keinen Dienst auf diesem Rechner, auch nicht
das Gateway; Claude Code selbst spricht weiter mit dem Gateway. Ein Dienst, den Befehle brauchen (etwa eine Datenbank),
darf darum nicht auf diesem Rechner laufen. Linux braucht dafür bubblewrap und socat, Ubuntu ab 24.04 dazu das AppArmor-Profil
aus `../firmen-gateway/ANLEITUNG.md`, Abschnitt 4.

## 2. Gateway einrichten und starten

Einen Ordner anlegen, etwa `~/ki-gateway`, und hineinlegen: den Ordner `paket` aus Schritt 1 und `einrichten.sh`.

**Weg leicht:** dazu `docker-compose.yml` von hier.

```sh
./einrichten.sh leicht
```

**Weg voll:** dazu `../firmen-gateway/litellm/docker-compose.yml` und `../firmen-gateway/litellm/schluessel-anlegen.sh`.

```sh
./einrichten.sh voll
```

Dann in `.env` mit einem Editor je Anbieter eine Zeile `<NAME>=<Zugang aus der Konsole des Anbieters>` ergänzen,
mit dem Namen, den rules.yaml als `os.environ/<NAME>` nennt. In der Konsole jedes Anbieters ein Ausgabelimit setzen;
im Weg leicht ist das der einzige Deckel. Dann starten:

```sh
docker compose up -d
```

Im Weg voll danach den eigenen Schlüssel mit Deckel anlegen; er landet nur in der Datei:

```sh
install -d -m 700 ~/.config/ki-gateway; set -a; . ./.env; set +a; ./schluessel-anlegen.sh ich ~/.config/ki-gateway/schluessel
```

Das Gateway startet mit Docker nach jedem Neustart des Rechners wieder (`restart: unless-stopped`). Läuft es nicht,
antwortet keinem Agenten ein Modell; beim Start des Agenten steht dann: „Das Gateway auf diesem Rechner läuft
nicht“. Abhilfe im Ordner des Gateways: `docker compose up -d`. Ist Port 4000 belegt, in `.env` `GATEWAY_PORT`
setzen (Weg leicht) und das Paket mit derselben Adresse bauen.

## 3. Paket einspielen

Wie in der Firma, mit `sudo`; die Liste der Teile und Ziele nennt der Skill `rollout`
(`skills/guardrails/rollout/install.md`). Die Dateien gehören root und sind für die Person nur lesbar. Das hält den
Agenten davon ab, sie zu ändern; die Person selbst kann es mit `sudo` weiter.

## 4. Selbsttest

Als die Person, nicht als root:

```sh
python3 /etc/claude-code/mentor-skills-guardrails/selbsttest.py --gateway
```

Wer Codex oder OpenCode nicht nutzt, hängt je Agent `--ohne` an (`--ohne codex --ohne opencode`).

Er prüft die Dateien, die Sperren des Hooks und mit dem Schlüssel der Person das Gateway: die eingetragenen Modelle,
das Verweigern vor dem Modell, eine erlaubte Anfrage (kostet ein Token) und den Deckel des Schlüssels. Im Weg leicht
bleibt der Deckel offen („beim Anbieter setzen“), nicht rot. `--ausgang` braucht es hier nicht: Der Rechner muss die
Anbieter erreichen, die Prüfung bliebe offen.

## 5. Neues Paket

Paket neu bauen, im Ordner des Gateways `docker compose up -d`, dann die Teile neu einspielen. Beim nächsten Start
vergleicht jeder Agent sein Paket mit dem Gateway und meldet, wenn etwas nicht passt.
