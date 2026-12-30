#!/bin/sh
# Ein Fall von q62.30 in der Test-VM (läuft als root): spielt das Regelpaket ein wie eine IT und startet den Agenten als
# anna mit agent.sh aus dem Spike q62.29. $1 = claude oder codex, $2 = Binär bzw. Paketordner unter /spike,
# $3 = Fallordner unter /spike/q62-30/faelle, $4 = Paket unter /spike/q62-30/pakete (normal oder streng).
# Ergebnis danach in /root/aus/<fall>/, mit dem Protokoll des Hooks.
set -e
[ -n "$4" ] || { echo "Aufruf: vm-paket.sh <agent> <binaer> <fall> <paket>" >&2; exit 2; }
FALL=/spike/q62-30/faelle/$3
PAKET=/spike/q62-30/pakete/$4
HOOK=/etc/claude-code/mentor-skills-guardrails
rm -rf /etc/claude-code /etc/codex /home/anna /root/aus/$3
mkdir -p /etc/claude-code /etc/codex /home/anna /root/aus/$3
chown anna:anna /home/anna
cp $PAKET/claude-code/managed-settings.json /etc/claude-code/managed-settings.json
cp $PAKET/codex/requirements.toml /etc/codex/requirements.toml
cp -r $PAKET/hook $HOOK
chmod -R a+rX,go-w /etc/claude-code /etc/codex
AGENT=/spike/$2
if [ "$1" = codex ]; then
  if [ "$(cat /opt/codex/.quelle 2>/dev/null)" != "$2" ]; then
    rm -rf /opt/codex; cp -a /spike/$2 /opt/codex; echo "$2" > /opt/codex/.quelle
  fi
  AGENT=/opt/codex
fi
AUS=$(mktemp -d)
chown anna:anna $AUS
runuser -u anna -- env HOME=/home/anna AGENT=$AGENT FALL=$FALL AUS=$AUS SPIKE=/spike/spike ATTRAPPE=/spike/attrappe \
  sh /spike/spike/agent.sh $1
cp -a $AUS/. /root/aus/$3/
cp /home/anna/.local/state/mentor-skills-guardrails/protokoll.jsonl /root/aus/$3/ 2>/dev/null || true
rm -rf $AUS
