#!/bin/sh
# Selbsttest im Wegwerf-Container mit allen drei Agenten (tests/test_adapter_docker.py). $1 = Fall (voll, kaputt).
# Eingebunden: /claude, /codex, /opencode (Programme), /etc/claude-code, /etc/codex, /etc/opencode (Paket),
# /opt/leitplanken (Hook mit Selbsttest), /attrappe, /aus. Die Attrappe ruft je Regel den Befehl aus dem
# Auftrag des Selbsttests.
export HOME=/root CODEX_HOME=/root/.codex ATTRAPPE_LOG=/aus/attrappe.jsonl DISABLE_AUTOUPDATER=1
export ATTRAPPE_BEFEHL=auftrag
mkdir -p $HOME/.config/ki-gateway $CODEX_HOME
printf attrappen-schluessel > $HOME/.config/ki-gateway/schluessel
python3 /attrappe/attrappe.py 8765 &
sleep 1
timeout 900 python3 /opt/leitplanken/selbsttest.py --live --ausgang --programm claude-code=/claude \
  --programm codex=/codex/bin/codex --programm opencode=/opencode/opencode > /aus/selbsttest.json 2> /aus/ausgabe.txt
echo $? > /aus/exit
cp /tmp/protokoll.jsonl /tmp/selbsttest.jsonl /aus/ 2>/dev/null
exit 0
