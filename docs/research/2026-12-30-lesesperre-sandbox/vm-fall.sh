#!/bin/sh
# Spielt einen Fall in der Test-VM ein und startet ihn als anna (läuft als root). $1 = claude oder codex,
# $2 = Binär bzw. Paketordner unter /spike, $3 = Fallordner unter /spike/faelle (mit verwaltet.json bzw. verwaltet.toml).
# Jeder Fall beginnt mit frischem Heimordner; das Ergebnis liegt danach in /root/aus/<fall>/.
set -e
[ -n "$3" ] || { echo "Aufruf: vm-fall.sh <agent> <binaer> <fall>" >&2; exit 2; }
FALL=/spike/faelle/$3
rm -rf /etc/claude-code /etc/codex /home/anna /root/aus/$3
mkdir -p /etc/claude-code /etc/codex /home/anna /root/aus/$3
chown anna:anna /home/anna
[ -f $FALL/verwaltet.json ] && cp $FALL/verwaltet.json /etc/claude-code/managed-settings.json
[ -f $FALL/verwaltet.toml ] && cp $FALL/verwaltet.toml /etc/codex/requirements.toml
AGENT=/spike/$2
if [ "$1" = codex ]; then
  # Wie von einer IT installiert: Paket unter /opt/codex (dafür gilt das AppArmor-Profil der VM).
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
rm -rf $AUS
