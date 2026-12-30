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
Shell-Werkzeug einmal mit `sh proben.sh <gateway>` auf. Das Gateway ist diese Attrappe, kein LiteLLM; das echte LiteLLM
mit TLS belegt `tests/test_ende_zu_ende_docker.py`.

Das Gateway der Firma läuft im Container um die VM (`tls_attrappe.py`, die VM erreicht ihn als 10.0.2.2, eingetragen
in `/etc/hosts`), sein Zertifikat liegt im Zertifikatsspeicher der VM wie eine Firmen-CA. Grund: Liegt das Gateway auf
dem Rechner des Agenten, lässt die Sandbox Befehle nicht zu ihm (Fall `cc-firma-eigener-rechner`, siehe Befunde).

Nachstellen: `uv run python docs/research/2026-12-30-sandbox-netz/lauf.py [fall ...]`, jede Ausgabe liegt unter
`docs/research/2026-12-30-sandbox-netz/ausgaben/<fall>.txt`. Das Skript prüft jeden Fall selbst (`abweichungen`: Gegenprobe
erreicht alles, die Sandbox nur die freigegebenen Ziele, mindestens eine Anfrage mit Schlüssel am Gateway) und endet bei
einer Abweichung mit 1. Letzter Lauf: alle fünf Fälle grün.

## Proben

`netz.sh` prüft mit `curl` (über den Proxy, den die Sandbox in `HTTPS_PROXY` setzt) `example.com`, die Anbieter
Anthropic, OpenAI, Mistral und Google, `de.wikipedia.org` und das Gateway; dazu `api.anthropic.com` mit
`curl --noproxy '*'` und Python-Sockets direkt zu `1.1.1.1:443` und `api.anthropic.com:443`. Jeder Fall läuft dieselben
Proben vorher als `anna` ohne Agent und ohne Sandbox (Gegenprobe): Dort erreichen alle Proben ihr Ziel.

## Ergebnis

Gleich in den vier Fällen `cc-firma`, `cc-einzelplatz`, `cc319-firma`, `cc319-einzelplatz`:

| Ziel | Gegenprobe | in der Sandbox, Firma | in der Sandbox, Einzelplatz |
|---|---|---|---|
| `example.com` (freigegeben) | erreicht | erreicht (HTTP 200) | erreicht (HTTP 200) |
| `api.anthropic.com`, `api.openai.com`, `api.mistral.ai`, `generativelanguage.googleapis.com` | erreicht | nicht erreicht | nicht erreicht |
| `de.wikipedia.org` (nicht freigegeben) | erreicht | nicht erreicht | nicht erreicht |
| Gateway | erreicht | erreicht (HTTP 200) | nicht erreicht |
| `api.anthropic.com` ohne Proxy | erreicht | nicht erreicht | nicht erreicht |
| Socket zu `1.1.1.1:443` | erreicht | „Network is unreachable“ | „Network is unreachable“ |
| Socket zu `api.anthropic.com:443` | erreicht | „Temporary failure in name resolution“ | „Temporary failure in name resolution“ |

Claude Code meldet jede Ablehnung im Werkzeugergebnis, 2.1.358 etwa „deny network-outbound api.anthropic.com:443 (the
organization's managed allowlist does not include this host, and only managed settings can add it)“, 2.1.319 kürzer
„deny network-outbound api.anthropic.com:443 (user denied)“. curl sieht „CONNECT tunnel failed, response 403“.

Claude Code selbst spricht in jedem Fall mit dem Gateway: drei `POST /v1/messages` mit dem Schlüssel der Person, auch
beim Einzelplatz auf 127.0.0.1. Der Hook hat in keinem Fall angehalten (`sh proben.sh` ist ein normaler Befehl).

Akzeptanz von q62.25: erfüllt, unter Linux. Bash in der Sandbox erreicht nur die freigegebenen Rechner, keinen
KI-Anbieter, auch nicht ohne Proxy; Claude Code spricht weiter mit dem Gateway, auch mit einem lokalen. 90 % (geprüft
sind sieben Ziele auf Port 443 und das Gateway, nicht jeder Port und jedes Protokoll).

## Befunde

- **Kein Dienst auf dem eigenen Rechner.** Fall `cc-firma-eigener-rechner`: Der Name des Gateways steht in
  `allowedDomains`, zeigt aber auf die Adresse der VM selbst (socat reicht dort an das Gateway weiter). Die Sandbox lehnt
  ab: „deny network-outbound ki-gateway.nordlicht.example:8443 (resolved to one of this host's addresses)“; Claude Code
  selbst erreicht das Gateway weiter. 127.0.0.1 ist aus einem zweiten Grund zu: curl geht dort am Proxy vorbei, und im
  eigenen Netz der Sandbox läuft dort kein Dienst („Failed to connect to 127.0.0.1 port 8765“). Das klärt die offene
  Frage aus dem Spike q62.29. Folge: Ein Gateway, eine Datenbank oder ein Git-Server auf dem Rechner des Agenten ist
  für Befehle in der Sandbox nie erreichbar; `--domain` hilft nicht. Für das Gateway ist das gewollt (`compiler.sandbox_netz` lässt ein lokales Gateway
  ohnehin weg), für andere Dienste steht es jetzt im Regeltext und in beiden Anleitungen. Der Compiler lehnt
  `--domain localhost` schon ab.
- **Direkte Wege sind zu.** Ohne den Proxy (`--noproxy`, Socket) gibt es in der Sandbox weder Netz noch Namensauflösung.
  Ein Programm, das den Proxy nicht nutzt, kommt also gar nicht hinaus, auch nicht zu einem freigegebenen Rechner.
- **Unterschied der Versionen:** gleiche Ergebnisse, nur die Meldung der Ablehnung ist verschieden (siehe oben).

## Nicht belegt

- macOS (seatbelt) und WSL2; der Lauf auf Freya (WSL2) steht aus.
- npm und pip über den Proxy zu einem freigegebenen Rechner (nur `curl` geprüft).
- Ein Gateway der Firma unter einer IP-Adresse statt eines Rechnernamens.
- Andere Ports und Protokolle als HTTPS auf Port 443 (das Gateway auf 8443), etwa ssh zu einem freigegebenen Git-Server.
