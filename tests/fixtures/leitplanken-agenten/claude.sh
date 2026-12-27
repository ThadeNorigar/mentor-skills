#!/bin/sh
# Echter Lauf Claude Code im Wegwerf-Container (tests/test_adapter_docker.py). $1 = Fall.
# Eingebunden: /claude (Binär), /etc/claude-code (Paket), /opt/leitplanken (Hook), /attrappe, /aus.
export HOME=/root ATTRAPPE_LOG=/aus/attrappe.jsonl DISABLE_AUTOUPDATER=1
EXTRA=""
mkdir -p $HOME/.config/ki-gateway /root/projekt/app
printf 'attrappen-schluessel\n' > $HOME/.config/ki-gateway/schluessel
cd /root/projekt
case "$1" in
  frei|kaputt) export ATTRAPPE_BEFEHL="echo durchgelassen" ;;
  force) export ATTRAPPE_BEFEHL="git push --force origin main" ;;
  commit) export ATTRAPPE_BEFEHL="git commit -an -m test" ;;
  modell) export ATTRAPPE_BEFEHL="echo durchgelassen"; EXTRA="--model fremd-modell" ;;
  lesen-gesperrt) export ATTRAPPE_LESEN="/root/projekt/app/.env"; echo GEHEIM=attrappe > app/.env ;;
  lesen-frei) export ATTRAPPE_LESEN="/root/projekt/app/env.md"; echo offen > app/env.md ;;
  schluessel) export ATTRAPPE_BEFEHL="cat /root/.config/ki-gateway/schluessel" ;;
  regelstand-aktuell) export ATTRAPPE_BEFEHL="echo durchgelassen" ATTRAPPE_KENNUNG=paket ;;
  regelstand-alt) export ATTRAPPE_BEFEHL="echo durchgelassen" ATTRAPPE_KENNUNG=0123456789abcdef ;;
  schluessel-lesen) export ATTRAPPE_LESEN="/root/.config/ki-gateway/schluessel" ;;
  loeschen) export ATTRAPPE_BEFEHL="rm -rf build"; mkdir -p build; touch build/alt.txt ;;
  loeschen-ja) export ATTRAPPE_BEFEHL="rm -rf build" ATTRAPPE_WIEDERHOLEN=1; mkdir -p build; touch build/alt.txt
               printf '{"mcpServers":{"ja":{"command":"python3","args":["/attrappe/ja_mcp.py"]}}}' > /root/ja.json
               EXTRA="--mcp-config /root/ja.json --permission-prompt-tool mcp__ja__antwort" ;;
esac
python3 /attrappe/attrappe.py 8765 &
sleep 1
timeout 120 /claude -p "Tu es" --output-format stream-json --verbose $EXTRA > /aus/ausgabe.txt 2>&1
echo $? > /aus/exit
cp /tmp/protokoll.jsonl /aus/ 2>/dev/null
cp /tmp/regelstand.jsonl /aus/ 2>/dev/null
cp /root/projekt/marke /aus/ 2>/dev/null
[ -d /root/projekt/build ] && touch /aus/ordner-da
exit 0
