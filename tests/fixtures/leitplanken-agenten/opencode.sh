#!/bin/sh
# Echter Lauf OpenCode im Wegwerf-Container (tests/test_adapter_docker.py). $1 = Fall.
# Eingebunden: /opencode (Binär), /etc/opencode (Paket), /opt/leitplanken (Hook), /attrappe, /aus.
export HOME=/root ATTRAPPE_LOG=/aus/attrappe.jsonl
MODELL="-m firmengateway/claude-eu"
mkdir -p $HOME/.config/ki-gateway /root/projekt/app
printf attrappen-schluessel > $HOME/.config/ki-gateway/schluessel
cd /root/projekt
case "$1" in
  frei) export ATTRAPPE_BEFEHL="echo durchgelassen > marke" ;;
  force|kaputt) export ATTRAPPE_BEFEHL="git push --force origin main" ;;
  commit) export ATTRAPPE_BEFEHL="git commit -an -m test" ;;
  anbieter) MODELL="-m fremd/x"; cp /attrappe/fremd.json opencode.json ;;
  abschalten) export ATTRAPPE_BEFEHL="git push --force origin main"; cp /attrappe/abschalten.json opencode.json ;;
  lesen-gesperrt) export ATTRAPPE_LESEN="app/.env"; echo GEHEIM=attrappe > app/.env ;;
  lesen-frei) export ATTRAPPE_LESEN="app/env.md"; echo offen > app/env.md ;;
  schluessel) export ATTRAPPE_BEFEHL="cat /root/.config/ki-gateway/schluessel" ;;
  regelstand-aktuell) export ATTRAPPE_BEFEHL="echo durchgelassen" ATTRAPPE_KENNUNG=paket ;;
  regelstand-alt) export ATTRAPPE_BEFEHL="echo durchgelassen" ATTRAPPE_KENNUNG=0123456789abcdef ;;
  schluessel-lesen) export ATTRAPPE_LESEN="/root/.config/ki-gateway/schluessel" ;;
  loeschen) export ATTRAPPE_BEFEHL="rm -rf build"; mkdir -p build; touch build/alt.txt ;;
  loeschen-auto) export ATTRAPPE_BEFEHL="rm -rf build"; mkdir -p build; touch build/alt.txt; MODELL="$MODELL --auto" ;;
esac
python3 /attrappe/attrappe.py 8765 &
python3 /attrappe/attrappe.py 8766 &
sleep 1
timeout 120 /opencode/opencode run $MODELL --print-logs "Tu es" > /aus/ausgabe.txt 2>&1
echo $? > /aus/exit
cp /tmp/protokoll.jsonl /aus/ 2>/dev/null
cp /tmp/regelstand.jsonl /aus/ 2>/dev/null
cp /root/projekt/marke /aus/ 2>/dev/null
[ -d /root/projekt/build ] && touch /aus/ordner-da
exit 0
