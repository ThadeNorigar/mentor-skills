# Lauf des Spikes q62.29 nachstellen

Belege für `docs/research/2026-12-30-lesesperre-sandbox.md`. Kein Modell, kein Abo-Kontingent: Die Attrappe des
Gateways (`tests/fixtures/leitplanken-agenten/attrappe.py`) ruft das Shell-Werkzeug einmal mit `sh proben.sh` auf,
das Werkzeugergebnis steht in `ausgaben/<fall>.txt`.

| Datei | Zweck |
|---|---|
| `proben.sh` | 14 Proben: Schlüssel lesen über cat, find mit xargs, eval, python, sh -c; offene Dateien, Projekt, Netz |
| `agent.sh` | ein Fall als Person `anna` in der VM: Heimordner mit erfundenen Schlüsseln, Attrappe, Agent |
| `vm-fall.sh` | spielt die verwaltete Datei als root ein und startet `agent.sh` |
| `lauf.py` | Tabelle `FAELLE`, schreibt die Fälle in den geteilten Ordner, holt die Ergebnisse |
| `vm/` | QEMU-Abbild, cloud-init und Startskript der Test-VM |

## Warum eine VM

Im rootless Docker auf Asgard startet die Sandbox von Claude Code nicht, auch nicht mit `--privileged` und
`enableWeakerNestedSandbox`: „apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted;
caller must provide CAP_SYS_ADMIN): Permission denied“. Der Kernel von Asgard sperrt verschachtelte Namensräume
(`kernel.apparmor_restrict_unprivileged_userns = 1`). Die VM hat einen eigenen Kernel, dieselbe Sperre wie
ausgeliefert und ein AppArmor-Profil für bubblewrap, wie es eine IT einspielen würde
(`docs/research/2026-12-25-test-vm-selbsttest.md`).

## Ablauf

Versionen und SHA-256:

| Teil | Version | SHA-256 |
|---|---|---|
| Ubuntu 24.04 Cloud-Image | `release-20261213`, gegen `SHA256SUMS` geprüft | `ce8aacfc51dca2628edf87901336f21d0443bb9961d8523e727f33d76c2c77e2` |
| QEMU im Abbild `vm/Dockerfile` | 1:10.0.13+ds-0+deb13u1 | Grundabbild per Digest |
| Claude Code | 2.1.319 | `dabafec82ca1319fa43d8be36a10fc61b1d11821cb98ad5df04ad95e199b8eed` |
| Claude Code | 2.1.358, gegen `manifest.json` geprüft | `b4867406bbf4053e627d466a46dde08b509962e4f0cd240deefc08ed440617d5` |
| Codex `bin/codex` | 0.180.0 (Release-Paket) | `046cfe6da4cb02263537141873d63f8a7b457062aabc4a47d99a08c37ccec51b` |
| Codex `codex-resources/bwrap` | 0.180.0 | `91a245ea678a7ae642f383a22576c3c476d0d6d3e2321a553f3ed8d4d487ed74` |
| In der VM (apt, `dpkg-query`) | bubblewrap 0.9.0-1ubuntu0.3, socat 1.8.0.0-4ubuntu0.1, python3 3.12.3-0ubuntu2.1, apparmor 4.0.1really4.0.1-0ubuntu0.24.04.9, Kernel 6.8.0-155-generic | |

1. Cache anlegen: `~/.cache/mentor-spike-vm/` mit `noble.img`, Schlüsselpaar `spike-key` (ssh-keygen, nur für die
   VM) und dem geteilten Ordner `teilen/` mit `claude-2.1.319`, `claude-2.1.358` und `codex-0.180.0/`.
2. Abbild bauen: `docker build -t mentor-spike-qemu:q62.29 docs/research/2026-12-30-lesesperre-sandbox/vm`
3. VM starten (Wegwerf-Container, SSH nur auf 127.0.0.1:2222):
   `docker run -d --name mentor-spike-vm -p 127.0.0.1:2222:2222 -v ~/.cache/mentor-spike-vm:/vm -v ~/.cache/mentor-spike-vm/teilen:/spike:ro -v "$PWD/docs/research/2026-12-30-lesesperre-sandbox/vm:/vmcfg:ro" mentor-spike-qemu:q62.29 sh /vmcfg/starten.sh`
4. Warten, bis `/root/bereit` in der VM liegt (cloud-init, ohne KVM etwa 10 Minuten).
5. Fälle laufen lassen: `uv run python docs/research/2026-12-30-lesesperre-sandbox/lauf.py [fall ...]`
   (alle Fälle etwa 30 Minuten).
6. Aufräumen: `docker rm -f mentor-spike-vm`, `docker rmi mentor-spike-qemu:q62.29`, Cache-Ordner löschen.
