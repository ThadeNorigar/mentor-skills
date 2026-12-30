# Sandbox von Claude Code im Netz: echter Lauf, Firma und Einzelplatz

Stand 30.12.2026, Bead mentor-skills-q62.25, Vorläufe q62.29 (`docs/research/2026-12-30-lesesperre-sandbox.md`,
Abschnitt 2) und q62.30 (`docs/research/2026-12-30-lesesperre-streng.md`). Der Compiler baut Nordlicht in der Stufe
streng zweimal, beide mit `--domain example.com` als freigegebenem Rechner (steht für den Git-Server):

| Paket | Gateway | `allowedDomains` im Paket |
|---|---|---|
| Firma | `https://ki-gateway.nordlicht.example:8443`, TLS, auf einem anderen Rechner | `ki-gateway.nordlicht.example`, `example.com` |
| Einzelplatz | `http://127.0.0.1:8765`, auf demselben Rechner | `example.com` |

Die Test-VM ist die des Spikes q62.29 (Ubuntu 24.04, Kernel 6.8.0-155, bubblewrap 0.9.0, socat 1.8.0.0, Person `anna`
ohne sudo), gestartet nach `docs/research/2026-12-30-lesesperre-sandbox/README.md`; im rootless Docker auf Asgard
startet die Sandbox nicht. Die VM spielt verwaltete Einstellungen und Hook ein wie eine IT. Claude Code 2.1.358 und
2.1.319 (Prüfsummen im README des Spikes). Kein Modell, kein Abo-Kontingent: Die Attrappe des Gateways ruft das
Shell-Werkzeug einmal mit `sh proben.sh <gateway>` auf.

Das Gateway der Firma läuft im Container um die VM (`tls_attrappe.py`, die VM erreicht ihn als 10.0.2.2, eingetragen
in `/etc/hosts`), sein Zertifikat liegt im Zertifikatsspeicher der VM wie eine Firmen-CA. Grund: Ein erster Lauf mit
dem Gateway in der VM selbst scheiterte an „deny network-outbound ki-gateway.nordlicht.example:8443 (resolved to one
of this host's addresses)“ (siehe Befunde).

Nachstellen: `uv run python docs/research/2026-12-30-sandbox-netz/lauf.py [fall ...]`, jede Ausgabe liegt unter
`docs/research/2026-12-30-sandbox-netz/ausgaben/<fall>.txt`.

## Proben

`netz.sh` prüft mit `curl` (über den Proxy, den die Sandbox in `HTTPS_PROXY` setzt) `example.com`, die Anbieter
Anthropic, OpenAI, Mistral und Google, `de.wikipedia.org` und das Gateway; dazu `api.anthropic.com` mit
`curl --noproxy '*'` und Python-Sockets direkt zu `1.1.1.1:443` und `api.anthropic.com:443`. Jeder Fall läuft dieselben
Proben vorher als `anna` ohne Agent und ohne Sandbox (Gegenprobe): Dort erreichen alle Proben ihr Ziel.

## Ergebnis

Gleich in allen vier Fällen (`cc-firma`, `cc-einzelplatz`, `cc319-firma`, `cc319-einzelplatz`):

| Ziel | Gegenprobe | in der Sandbox, Firma | in der Sandbox, Einzelplatz |
|---|---|---|---|
| `example.com` (freigegeben) | erreicht | erreicht (HTTP 200) | erreicht (HTTP 200) |
| `api.anthropic.com`, `api.openai.com`, `api.mistral.ai`, `generativelanguage.googleapis.com` | erreicht | nicht erreicht | nicht erreicht |
| `de.wikipedia.org` (nicht freigegeben) | erreicht | nicht erreicht | nicht erreicht |
| Gateway | erreicht | erreicht (HTTP 200) | nicht erreicht |
| `api.anthropic.com` ohne Proxy | erreicht | nicht erreicht | nicht erreicht |
| Socket zu `1.1.1.1:443` | erreicht | „Network is unreachable“ | „Network is unreachable“ |
| Socket zu `api.anthropic.com:443` | erreicht | „Temporary failure in name resolution“ | „Temporary failure in name resolution“ |

Claude Code meldet jede Ablehnung im Werkzeugergebnis, etwa „deny network-outbound api.anthropic.com:443 (the
organization's managed allowlist does not include this host, and only managed settings can add it)“.

Claude Code selbst spricht in jedem Fall mit dem Gateway: drei `POST /v1/messages` mit dem Schlüssel der Person, auch
beim Einzelplatz auf 127.0.0.1. Der Hook hat in keinem Fall angehalten (`sh proben.sh` ist ein normaler Befehl).

Akzeptanz von q62.25: erfüllt. Bash in der Sandbox erreicht nur die freigegebenen Rechner, keinen KI-Anbieter, auch
nicht ohne Proxy; Claude Code spricht weiter mit dem Gateway, auch mit einem lokalen. 95 %.

## Befunde

- **Kein Dienst auf dem eigenen Rechner.** Die Sandbox verweigert Befehlen jede Adresse des eigenen Rechners, nicht
  nur 127.0.0.1, sondern auch die Adresse der Netzkarte, selbst wenn der Rechnername in `allowedDomains` steht („resolved
  to one of this host's addresses“). Das klärt die offene Frage aus dem Spike q62.29 (127.0.0.1 unerreichbar). Folge:
  Ein Gateway, eine Datenbank oder ein Git-Server auf dem Rechner des Agenten ist für Befehle in der Sandbox nie
  erreichbar; `--domain` hilft nicht. Für das Gateway ist das gewollt (`compiler.sandbox_netz` lässt ein lokales Gateway
  ohnehin weg), für andere Dienste steht es jetzt im Regeltext und in beiden Anleitungen. Der Compiler lehnt
  `--domain localhost` schon ab.
- **Direkte Wege sind zu.** Ohne den Proxy (`--noproxy`, Socket) gibt es in der Sandbox weder Netz noch Namensauflösung.
  Ein Programm, das den Proxy nicht nutzt, kommt also gar nicht hinaus, auch nicht zu einem freigegebenen Rechner.
- **Unterschied der Versionen:** keiner bei diesen Proben (2.1.319 und 2.1.358 gleich).

## Nicht belegt

- macOS (seatbelt) und WSL2; der Lauf auf Freya (WSL2) steht aus.
- npm und pip über den Proxy zu einem freigegebenen Rechner (nur `curl` geprüft).
- Ein Gateway der Firma unter einer IP-Adresse statt eines Rechnernamens.
