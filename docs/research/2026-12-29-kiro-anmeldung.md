# Recherche: Woran ai-access den Kiro-Zugang erkennt

Stand 29.12.2026. Bead `mentor-skills-86z`. Frage: Wo liegen bei Kiro Anmeldeart und Profilregion, und
welche Felder darf ein Agent lesen, ohne ein Token zu sehen? Quellen: Kiro-Doku, Kiros Issue-Tracker,
eine AWS-Seite und Fremdwerkzeuge, gelesen über einen Hilfsagenten. Dazu eine echte Kiro-CLI-Anmeldung
auf Asgard (Kiro Enterprise, Profil Frankfurt), von der nur Feldnamen und Region angesehen wurden.

## Ergebnis

| Was | Wo | Felder | Beleg | Sicherheit |
|---|---|---|---|---|
| Anmeldung, Kiro CLI | `kiro-cli whoami` | erste Zeile „Logged in with IAM Identity Center (…)“ oder „Logged in with Builder ID“; unter „Profile“ der Profilname und `arn:aws:codewhisperer:<region>:<konto>:profile/<id>` | [CLI-Befehle](https://kiro.dev/docs/reference/cli-commands/), echter Lauf mit kiro-cli 3.14.0 | 95 % |
| Anmeldung, Kiro IDE | `.aws/sso/cache/kiro-auth-token.json` im Home-Ordner | `authMethod` (`IdC` oder `social`), `provider` (`Enterprise`, `BuilderId`, `Google`, `Github`); `accessToken` und `refreshToken` sind geheim | [AWS-Fehlerbuch zu Kiro](https://aws.amazon.com/tw/events/taiwan/techblogs/troubleshooting-book-of-kiro/) (Pfad unter macOS), Fremdwerkzeuge ([KIRO_AUTH_GUIDE](https://github.com/Exekiel179/awsbuildidreg-main/blob/main/docs/guides/KIRO_AUTH_GUIDE.md), [kiro.rs](https://github.com/ZyphrZero/kiro.rs)) für die Felder | Pfad 85 %, Felder 75 %, `Enterprise` als Schreibweise 60 % |
| Region, Kiro IDE | `Kiro/User/globalStorage/kiro.kiroagent/profile.json` unter `%APPDATA%` (Windows), `~/Library/Application Support` (macOS), `~/.config` bzw. `$XDG_CONFIG_HOME` (Linux) | Profiladresse mit der Region nach `codewhisperer:` | [Kiro #7735](https://github.com/kirodotdev/Kiro/issues/7735), [Kiro #8761](https://github.com/kirodotdev/Kiro/issues/8761), [kiro-gateway #168](https://github.com/jwadow/kiro-gateway/issues/168) | Pfade 80 bis 90 %, Feldname 30 % |

Nicht anfassen: Neben `kiro-auth-token.json` liegt bei IdC eine Datei `<clientIdHash>.json` mit
`clientSecret`. Die Kiro-CLI-Anmeldung liegt seit Version 2.16 in einer SQLite-Datenbank
(`~/.local/share/kiro-cli/data.sqlite3` unter Linux, Tabelle `auth_kv` mit Tokens); `whoami` ist der
Weg dahin, nicht die Datenbank.

## Befund aus dem Nutzertest

Im Nutzertest vom 28.12.2026 (Windows, Kiro über T3) las der Agent erst auf Nachfrage
`kiro-auth-token.json` (`authMethod` IdC, `provider` Enterprise) und `profile.json` (Region
`eu-central-1`). Damit sind beide Dateien unter Windows an diesen Orten belegt, die Pfade selbst stehen
nicht im Bead.

## Offen

- Genaue Feldnamen in `profile.json` (der Skill nennt nur „die Profiladresse“, `arn`).
- Ausgabe von `kiro-cli whoami` bei einer Anmeldung mit Google oder GitHub.
- Ob Kiro unter Linux `XDG_CONFIG_HOME` beachtet (als Electron-App vermutlich, 60 %).
