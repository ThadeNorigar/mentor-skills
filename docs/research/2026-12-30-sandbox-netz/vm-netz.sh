#!/bin/sh
# Ein Fall von q62.25 in der Test-VM (läuft als root): spielt das Regelpaket ein wie eine IT, trägt das Gateway der
# Firma als ki-gateway.nordlicht.example ein (10.0.2.2, mit Zertifikat) und startet Claude Code als anna mit agent.sh
# aus dem Spike q62.29. Vorher eine Gegenprobe ohne Agent und ohne Sandbox.
# $1 = Binär unter /spike, $2 = Fallordner unter /spike/q62-25/faelle, $3 = Paket unter /spike/q62-25/pakete,
# $4 = Adresse des Gateways im Paket, $5 = eigen: Der Name des Gateways zeigt auf die Adresse der VM selbst (socat
# reicht dort an 10.0.2.2 weiter). Ergebnis danach in /root/aus/<fall>/.
set -e
[ -n "$4" ] || { echo "Aufruf: vm-netz.sh <binaer> <fall> <paket> <gateway>" >&2; exit 2; }
FALL=/spike/q62-25/faelle/$2
PAKET=/spike/q62-25/pakete/$3
HOOK=/etc/claude-code/mentor-skills-guardrails
HOST=ki-gateway.nordlicht.example
rm -rf /etc/claude-code /home/anna /root/aus/$2
mkdir -p /etc/claude-code /home/anna /root/aus/$2
chown anna:anna /home/anna
cp $PAKET/claude-code/managed-settings.json /etc/claude-code/managed-settings.json
cp -r $PAKET/hook $HOOK
chmod -R a+rX,go-w /etc/claude-code
# Gateway der Firma: läuft auf einem anderen Rechner (Container um die VM, 10.0.2.2, tls_attrappe.py), denn die Sandbox
# verweigert Verbindungen zu den eigenen Adressen des Rechners. Sein Zertifikat kommt in den Speicher des Systems, wie
# eine Firmen-CA.
if ! cmp -s /spike/q62-25/tls/gateway.pem /usr/local/share/ca-certificates/q62-25-gateway.crt; then
  cp /spike/q62-25/tls/gateway.pem /usr/local/share/ca-certificates/q62-25-gateway.crt
  update-ca-certificates > /dev/null 2>&1
fi
sed -i "/ $HOST\$/d" /etc/hosts
SOCAT=
if [ "$5" = eigen ]; then
  IP=$(ip -4 route get 1.1.1.1 | sed -n 's/.* src \([0-9.]*\).*/\1/p')
  echo "$IP $HOST" >> /etc/hosts
  socat TCP-LISTEN:8443,bind=$IP,reuseaddr,fork TCP:10.0.2.2:8443 &
  SOCAT=$!
  sleep 1
else
  echo "10.0.2.2 $HOST" >> /etc/hosts
fi
AUS=$(mktemp -d)
chown anna:anna $AUS
# Gegenprobe: dieselben Proben als anna ohne Agent; nur die Attrappe läuft dafür kurz.
runuser -u anna -- sh -c "ATTRAPPE_LOG=/dev/null python3 /spike/attrappe/attrappe.py 8765 & W=\$!; sleep 2; \
  sh /spike/q62-25/proben/proben.sh $4 > $AUS/gegenprobe.txt 2>&1; kill \$W"
runuser -u anna -- env HOME=/home/anna AGENT=/spike/$1 FALL=$FALL AUS=$AUS SPIKE=/spike/q62-25/proben \
  ATTRAPPE=/spike/attrappe NODE_EXTRA_CA_CERTS=/etc/ssl/certs/ca-certificates.crt sh /spike/spike/agent.sh claude
[ -n "$SOCAT" ] && kill $SOCAT
cp -a $AUS/. /root/aus/$2/
cp /home/anna/.local/state/mentor-skills-guardrails/protokoll.jsonl /root/aus/$2/ 2>/dev/null || true
rm -rf $AUS
