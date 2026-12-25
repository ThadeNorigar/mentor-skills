# Beleg: Selbsttest auf einer Test-VM mit Ubuntu 24.04

**Stand:** 25.12.2026, Bead mentor-skills-q62.11 (Akzeptanzkriterium „Selbsttest auf einer Test-VM grün
mit Beleg; Anleitung für Linux und WSL2 geprüft“; hier belegt: Test-VM und Linux, WSL2 offen). Ergebnisse als JSON in `docs/research/2026-12-25-test-vm/`.

## Aufbau

- **VM:** Ubuntu 24.04.5 LTS (Cloud-Image `noble`, Prüfsumme gegen `SHA256SUMS` geprüft), Kernel
  6.8.0-155-generic, systemd, AppArmor mit `kernel.apparmor_restrict_unprivileged_userns = 1` wie
  ausgeliefert. QEMU in einem Wegwerf-Container auf Asgard, ohne KVM (Docker läuft rootless, `claude` ist
  nicht in der Gruppe `kvm`), also mit Emulation (TCG). Langsam (ein Selbsttest 8 bis 12 Minuten), aber
  mit eigenem Kernel.
- **Person:** `anna` (erfunden), ohne sudo. Selbsttest immer als `anna`, eingespielt als root.
- **Agenten** wie von einer IT installiert, nur lesbar: Claude Code 2.1.319 (`/usr/local/bin/claude`),
  Codex 0.180.0 (vollständiges Paket unter `/opt/codex`, Verweis `/usr/local/bin/codex`), OpenCode 2.4.4.
- **Regeln:** `guardrails/beispiele/nordlicht-gmbh/rules.yaml`, nur die Modelle auf die Attrappe
  `tests/gateway_attrappe.py` umgestellt. Paket gebaut mit
  `skills/guardrails/rollout/scripts/build_package.py`, eingespielt mit den `install`-Zeilen aus
  `skills/guardrails/rollout/install.md`, Abschnitt „Every machine“, wörtlich.
- **Gateway:** LiteLLM `v1.108.33@sha256:3cb4df70…` mit dem Paketteil `gateway/` unter
  `/app/leitplanken/` (nur lesbar), Protokollordner beschreibbar, Postgres nur im tmpfs, Aufruf wie in
  `docs/it-kit/firmen-gateway/litellm/docker-compose.yml`. Persönlicher Schlüssel mit
  `docs/it-kit/firmen-gateway/litellm/schluessel-anlegen.sh` nach `~/.config/ki-gateway/schluessel`
  (Rechte 600).
- **Firewall** auf der VM (nftables, Ausgang `policy drop`): hinaus nur DNS und das Gateway, alles andere
  verworfen und protokolliert.

## Ergebnisse

| Lauf | Aufruf (als `anna`) | Ergebnis | Datei |
|---|---|---|---|
| A, ohne AppArmor-Profil | `selbsttest.py --gateway` | 353 von 354 grün; rot: Codex-Sandkasten (`bwrap: loopback: Failed RTM_NEWADDR`) | `selbsttest-gateway-ohne-profil.json` |
| A | `selbsttest.py --gateway --ausgang`, Profil für das bubblewrap von Codex geladen, Firewall an | **361 von 361 grün** | `selbsttest-gateway-ausgang.json` |
| B, Stufe streng, bubblewrap aus apt | `selbsttest.py`, ohne Profil für `/usr/bin/bwrap` | rot: Sandbox („bubblewrap startet nicht“) und Codex-Sandkasten (`setting up uid map: Permission denied`) | `selbsttest-streng-ohne-profil.json` |
| B, Stufe streng | `selbsttest.py --live`, Profil für `/usr/bin/bwrap` geladen, Agenten-Attrappe als Gateway | **371 von 371 grün**; `live` sperrt in allen drei Agenten je sieben Regeln | `selbsttest-streng-live.json` |

Lauf A prüft: Prüfsumme und Schreibschutz der Datei jedes Agenten am Zielpfad, Prüfsumme der vier
Hook-Quellen und von `regeln.json` (Schreibschutz nur für `regeln.json`), Mindestversionen, jedes Beispiel jeder
sperrenden Hook-Regel über den echten Hook-Befehl der drei Agenten (Claude Code 77 gesperrt und 37
durchgelassen, Codex 70 und 33, OpenCode 77 und 37), den Codex-Sandkasten, am echten Gateway mit dem
Schlüssel der Person Modelle, Zählen im Haus (`local_estimate`), Verweigern und Gegenprobe, dazu sieben
KI-Anbieter auf Port 443 nicht erreichbar, während das Gateway erreichbar ist.

Lauf B startet jeden Agenten echt. Für `--live` braucht der Agent ein Modell, das das Shell-Werkzeug
ruft; dafür ist das Gateway hier die Agenten-Attrappe `tests/fixtures/leitplanken-agenten/attrappe.py` auf
`127.0.0.1:8765`, denn LiteLLM übersetzt die Werkzeugnamen von Codex und OpenCode nicht auf die
Messages-Attrappe. Paket B ist mit `--strict` gebaut (`failIfUnavailable`, ohne weitere `--domain`). Claude Code startete
und rief den Hook; ohne laufende Sandbox startet er in dieser Stufe nicht
(`test_claude_code_stufe_streng_startet_ohne_sandbox_nicht` in `tests/test_adapter_docker.py`). Das ist ein
Schluss, kein eigener Eintrag im JSON; die Prüfung `sandbox` selbst startet nur bubblewrap. Der Hook sperrt vor der Ausführung; ein
gesperrter Befehl erreicht die Sandbox nie. Nicht geprüft: die Wirkung der Sandbox auf erlaubte Befehle,
die Netzsperre (`allowManagedDomainsOnly`) und `allowUnsandboxedCommands`.

## Befunde für die Anleitung

1. **AppArmor auf Ubuntu ab 24.04.** Ohne Freigabe startet bubblewrap nicht, weder im Sandkasten von
   Codex noch in der Sandbox der Stufe streng. Wirksam und eng: den globalen Schalter anlassen und je
   bubblewrap-Pfad ein Profil mit `userns,` laden (`apparmor_parser -r`). Im Lauf: Profil für
   `/opt/codex/codex-resources/bwrap`, danach grün.
2. **bubblewrap aus apt wechselt den Sandkasten von Codex.** Nach `apt install bubblewrap` nahm Codex
   `/usr/bin/bwrap` und war wieder rot, obwohl das Profil für sein eigenes bubblewrap geladen war. Darum
   braucht auch `/usr/bin/bwrap` ein Profil.
3. **Firewall auf dem Rechner** genügt dem Selbsttest; in der Anleitung als Möglichkeit genannt, solange
   die Person dort nicht root ist.

Beide Anleitungen (`skills/guardrails/rollout/install.md`, `docs/it-kit/firmen-gateway/ANLEITUNG.md`)
tragen das jetzt; `tests/test_rollout.py` verlangt den Handgriff in beiden.

## Offen

- **WSL2:** nicht gelaufen. Die Prüfungen für WSL (WSL1, Laufwerke, Interop) sind weiter nur mit
  nachgebildeten `/proc`-Dateien belegt. Folge-Bead mentor-skills-q62.21 für einen Lauf auf einem Windows-Rechner.
- macOS und Windows ohne WSL: ungeprüft.
- Mit KVM wäre die VM etwa zehnmal schneller; dafür müsste `claude` in die Gruppe `kvm` (Eingriff in den
  Host, nicht gemacht).
