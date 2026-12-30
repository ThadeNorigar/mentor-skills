# Beleg: Selbsttest unter WSL2 auf einem Windows-Rechner

**Stand:** 30.12.2026, Bead mentor-skills-q62.21. Rohdaten in `docs/research/2026-12-30-wsl2/`
(Versionen und AppArmor-Stand in `umgebung.txt`).

## Aufbau

- **Rechner:** Windows 11 (10.0.26300), WSL 2.6.1.0, Kernel 6.6.87.2-microsoft-standard-WSL2,
  Distribution Ubuntu 24.04.5 mit systemd, gesteuert von Windows aus (`wsl -d Ubuntu`).
- **Agenten:** Claude Code 2.1.358 in WSL (vorher 2.1.273, unter der Mindestversion, mit `claude update`
  gehoben). Codex und OpenCode nur als npm-Installation unter Windows.
- **Regeln:** `guardrails/beispiele/nordlicht-gmbh/rules.yaml`, Paket mit `--strict` und
  `--gateway https://ki-gateway.nordlicht.example`; eingespielt nur `claude-code/managed-settings.json`
  und der Hook-Ordner. bubblewrap und socat aus apt. Selbsttest ohne `--gateway`, als normale Person.

## Ergebnisse

| Lauf | `/etc/wsl.conf` | Ergebnis | Dateien |
|---|---|---|---|
| A | unverändert | 192 von 199 grün; bei `claude-code` rot nur `wsl` („Windows-Laufwerke eingebunden“). Die anderen sechs: Codex und OpenCode, über den Windows-PATH gefunden | `wsl-a.json`, `binfmt-a.txt` |
| B | `[automount] enabled = false` | 193 von 194 grün; rot nur `wsl` („Windows-Programme startbar“) | `wsl-b.json`, `binfmt-b.txt` |
| C | dazu `[interop] enabled = false`, `appendWindowsPath = false` | **194 von 194 grün**, Exit 0 | `wsl-c.json`, `binfmt-c.txt` |

Vor jedem Lauf B und C `wsl --shutdown`.

## Befunde

1. **Interop-Eintrag:** unter systemd heißt er `WSLInterop-late` (`binfmt-a.txt`, `binfmt-b.txt`), in C
   fehlt er. Die Prüfung auf `WSLInterop*` ist damit echt belegt, nicht nur nachgebildet.
2. **Windows-Agenten in WSL:** solange der Windows-PATH anhängt, findet der Selbsttest Codex und OpenCode
   unter Windows und meldet `datei` rot, dazu je nach Stand `sandkasten` und `version`. In B (ohne
   Laufwerke) sind sie weg.
3. **AppArmor:** der WSL2-Kernel hat `kernel.apparmor_restrict_unprivileged_userns` nicht; bubblewrap
   startet ohne Profil für `/usr/bin/bwrap` (Prüfung `sandbox`). Ein Befehl in der Sandbox von Claude
   Code lief nicht.
4. **Dateien herausholen** geht ohne Laufwerke und Interop von Windows aus über
   `\\wsl.localhost\Ubuntu\home\<name>\`.
5. **Meldungen beim Start:** ohne Laufwerke schreibt `wsl.exe` je Windows-PATH-Eintrag
   `Failed to translate`; am Ergebnis ändert das nichts.
6. **Falsches Grün in Lauf A:** `codex` / `version` meldet „18.19.1, mindestens 0.176.0“. Das ist sehr
   wahrscheinlich die Node-Version aus der Fehlermeldung des Windows-Shims: Der Selbsttest liest stdout
   und stderr, ohne den Exit-Code zu prüfen. Der Lauf bleibt durch `datei` rot.

## Nicht geprüft

- **WSL1:** die Erkennung ist weiter nur mit nachgebildeten `/proc`-Dateien belegt.
- `--gateway`, `--ausgang`, `--live` und Codex oder OpenCode innerhalb von WSL.
