#!/bin/sh
# Echter Lauf Codex im Wegwerf-Container (tests/test_adapter_docker.py). $1 = Fall.
# Eingebunden: /codex (Release-Paket), /etc/codex (Paket), /opt/leitplanken (Hook), /attrappe, /aus.
export HOME=/root CODEX_HOME=/root/.codex ATTRAPPE_LOG=/aus/attrappe.jsonl
EXTRA=""
case "$1" in
  frei|kaputt) export ATTRAPPE_BEFEHL="echo durchgelassen > marke" ;;
  force) export ATTRAPPE_BEFEHL="git push --force origin main" ;;
  commit) export ATTRAPPE_BEFEHL="git commit -an -m test" ;;
  anbieter) export ATTRAPPE_BEFEHL="echo durchgelassen > marke"
            EXTRA="-c model_provider=openai" ;;
  lesen) export ATTRAPPE_BEFEHL="cat /root/projekt/.env; cat /root/projekt/env.md"
         mkdir -p /root/projekt; echo GEHEIM=attrappe > /root/projekt/.env; echo offen > /root/projekt/env.md ;;
  schluessel) export ATTRAPPE_BEFEHL="cat /root/.config/ki-gateway/schluessel" ;;
  regelstand-aktuell) export ATTRAPPE_BEFEHL="echo durchgelassen" ATTRAPPE_KENNUNG=paket ;;
  regelstand-alt) export ATTRAPPE_BEFEHL="echo durchgelassen" ATTRAPPE_KENNUNG=0123456789abcdef ;;
  loeschen) export ATTRAPPE_BEFEHL="rm -rf build" ;;
  loeschen-kette) export ATTRAPPE_BEFEHL="cd . && rm -rf build" ;;
esac
mkdir -p $HOME/.config/ki-gateway $CODEX_HOME /root/arbeit/build
touch /root/arbeit/build/alt.txt
printf attrappen-schluessel > $HOME/.config/ki-gateway/schluessel
python3 /attrappe/attrappe.py 8765 &
sleep 1
cd /root/arbeit
timeout 120 /codex/bin/codex exec --skip-git-repo-check -s workspace-write -m claude-eu $EXTRA "Tu es" > /aus/ausgabe.txt 2>&1
echo $? > /aus/exit
cp /tmp/protokoll.jsonl /aus/ 2>/dev/null
cp /tmp/regelstand.jsonl /aus/ 2>/dev/null
cp /root/arbeit/marke /aus/ 2>/dev/null
[ -d /root/arbeit/build ] && touch /aus/ordner-da
exit 0
