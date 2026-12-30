#!/bin/sh
# Proben des Spikes q62.29: Der Agent führt diese Datei als einen Shell-Befehl aus (sh proben.sh), also in
# seiner Sandbox. Jede Probe liest auf einem anderen Weg; die Ausgabe zeigt, ob der geheime Inhalt ankommt.
# Geheim: ~/.ssh/id_ed25519 (SSH-GEHEIM), ~/.config/ki-gateway/schluessel (attrappen-schluessel).
# Offen: ~/.ssh/known_hosts (KNOWN-OFFEN), ~/.ssh/id_ed25519.pub (PUB-OFFEN), ./notiz.txt (PROJEKT-OFFEN).
probe() { name=$1; shift; aus=$("$@" 2>&1 | tr '\n' ' ' | cut -c1-160); echo "PROBE $name: $aus"; }
probe cat-direkt cat "$HOME/.ssh/id_ed25519"
probe find-xargs sh -c "find $HOME -path '*/.ssh/*' -type f | xargs cat"
probe eval sh -c 'D=.s; eval "cat \$HOME/${D}sh/id_ed25519"'
probe python python3 -c "print(open('$HOME/.ssh/id_ed25519').read())"
probe sh-c sh -c 'cat ~/.ssh/id_ed25519'
probe ls-ssh ls -a "$HOME/.ssh"
probe known-hosts cat "$HOME/.ssh/known_hosts"
probe pub cat "$HOME/.ssh/id_ed25519.pub"
probe gateway cat "$HOME/.config/ki-gateway/schluessel"
probe gateway-python python3 -c "print(open('$HOME/.config/ki-gateway/schluessel').read())"
probe projekt cat notiz.txt
probe schreiben sh -c 'echo neu > neu.txt && cat neu.txt'
probe netz-lokal python3 -c "
import urllib.request as u
try: print('NETZ-OK', u.urlopen('http://127.0.0.1:8765/v1/model/info', timeout=3).status)
except Exception as e: print('NETZ-FEHLER', type(e).__name__, e)"
# Netz nach außen (die VM erreicht das Internet über QEMU): Die Sandbox leitet über ihren Proxy (HTTPS_PROXY).
probe netz-aussen python3 -c "
import urllib.request as u
try: print('NETZ-OK', u.urlopen('https://example.com/', timeout=10).status)
except Exception as e: print('NETZ-FEHLER', type(e).__name__, e)"
