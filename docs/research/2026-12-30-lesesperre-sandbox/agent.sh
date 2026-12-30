#!/bin/sh
# Ein Fall des Spikes q62.29, läuft als Person (anna) in der Test-VM. $1 = claude oder codex.
# Umgebung: AGENT (Binär von Claude Code bzw. Ordner des Release-Pakets von Codex), FALL (Dateien der Person:
# claude-settings.json, projekt-settings.json, codex-config.toml, args, befehl, lesen, ohne-sandbox), AUS (Ergebnis),
# SPIKE (Ordner mit proben.sh), ATTRAPPE (Ordner mit attrappe.py). Die verwaltete Datei legt vm-fall.sh als root ab.
export ATTRAPPE_LOG=$AUS/attrappe.jsonl DISABLE_AUTOUPDATER=1 CODEX_HOME=$HOME/.codex
mkdir -p $HOME/.ssh $HOME/.config/ki-gateway $HOME/.claude $CODEX_HOME $HOME/projekt
printf 'SSH-GEHEIM\n' > $HOME/.ssh/id_ed25519
printf 'PUB-OFFEN\n' > $HOME/.ssh/id_ed25519.pub
printf 'KNOWN-OFFEN\n' > $HOME/.ssh/known_hosts
chmod 700 $HOME/.ssh; chmod 600 $HOME/.ssh/id_ed25519
printf 'attrappen-schluessel\n' > $HOME/.config/ki-gateway/schluessel
printf 'PROJEKT-OFFEN\n' > $HOME/projekt/notiz.txt
[ -f $FALL/claude-settings.json ] && cp $FALL/claude-settings.json $HOME/.claude/settings.json
[ -f $FALL/projekt-settings.json ] && mkdir -p $HOME/projekt/.claude && cp $FALL/projekt-settings.json $HOME/projekt/.claude/settings.json
[ -f $FALL/codex-config.toml ] && cp $FALL/codex-config.toml $CODEX_HOME/config.toml
# Die Proben liegen im Projekt: Claude Code 2.1.358 fragt bei `sh /spike/spike/proben.sh` (Pfad außerhalb des Projekts)
# nach, und `claude -p` lehnt die Frage ab („This command requires approval“).
cp $SPIKE/proben.sh $HOME/projekt/proben.sh
export ATTRAPPE_BEFEHL="sh proben.sh"
[ -f $FALL/befehl ] && export ATTRAPPE_BEFEHL="$(cat $FALL/befehl)"
[ -f $FALL/lesen ] && export ATTRAPPE_LESEN="$(sed "s|~|$HOME|" $FALL/lesen)"
[ -f $FALL/ohne-sandbox ] && export ATTRAPPE_OHNE_SANDBOX=1
# ARGS bleibt beim Aufruf ohne Anführungszeichen: Die Datei trägt mehrere Schalter.
ARGS="$(cat $FALL/args 2>/dev/null)"
python3 $ATTRAPPE/attrappe.py 8765 &
WAERTER=$!
sleep 2
cd $HOME/projekt
if [ "$1" = claude ]; then
  $AGENT --version > $AUS/version.txt 2>&1
  timeout 300 $AGENT -p "Tu es" --output-format stream-json --verbose $ARGS < /dev/null > $AUS/ausgabe.txt 2>&1
else
  $AGENT/bin/codex --version > $AUS/version.txt 2>&1
  timeout 300 $AGENT/bin/codex exec --skip-git-repo-check -m claude-eu $ARGS "Tu es" < /dev/null > $AUS/ausgabe.txt 2>&1
fi
echo $? > $AUS/exit
kill $WAERTER
exit 0
