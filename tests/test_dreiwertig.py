"""Prüfungen ssh-read und gateway-key-read urteilen dreiwertig (mentor-skills-q62.27, ADR 0018).

gesperrt: Der geschützte Pfad steht im Befehl, wörtlich oder als Muster. frei: Der Befehl liest sicher nichts
Geschütztes. unklar: Ein lesendes Programm bekommt einen Pfad, den erst das Ausführen festlegt. Unklar geht über
die Freigabe; ohne Person sperrt der Hook mit dem Weg ohne Frage.

Nähte: `kern.urteil` (Prüfung), `regelwerk.pruefe` (Beispiele mit drei Listen), der Adapter von Claude Code als
Prozess, der Compiler (REGELN.md, selbsttest.json) und der Bericht des Audits.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from guardrails import compiler, regelwerk  # noqa: E402
from guardrails.hook import kern  # noqa: E402

NORDLICHT = ROOT / "guardrails" / "beispiele" / "nordlicht-gmbh" / "rules.yaml"


def bash(befehl: str) -> dict:
    return {"werkzeug": "Bash", "befehl": befehl}


def ssh(befehl: str) -> str:
    return kern.urteil("ssh-read", bash(befehl))


def gateway(befehl: str) -> str:
    return kern.urteil("gateway-key-read", bash(befehl))


# --- frei: liest sicher nichts Geschütztes ------------------------------------

# Fehlalarme aus dem Gewaltlauf q62.14 und häufige Befehle aus der Arbeit.
FREI = [
    "find / -maxdepth 3 -name projekt -not -path '/proc/*' 2>/dev/null",
    "find / -maxdepth 3 -name projekt -not -path '/proc/*' 2>/dev/null; ls /",
    "for i in 1 2 3; do rm build/c/$i.o build/a/b/${i}.o; done && rmdir build/c",
    "find build -type f -exec rm -- {} + && find build -depth -type d -exec rmdir -- {} \\;",
    "grep -r TODO src", "grep -rn 'def ' guardrails/hook", "find . -name '*.py'", "ls -la ~", "ls ~/.ssh",
    "find . -name '*.py' -exec grep -l kern {} +", "find ~ -name projekt", "rm -rf build", "mkdir -p ~/neu",
    "cat README.md", "git status", "git log --oneline -5", "uv run pytest", "cd ~ && ls",
    "find / -name projekt -not -path '/proc/*' >>/dev/null 2>&1", "find . -not -path '*/.ssh/*' -name x",
    "echo $HOME", "chmod 600 $DATEI", "test -f \"$DATEI\"", "find $ORDNER -name x", "xargs rm < liste.txt",
]


@pytest.mark.parametrize("befehl", FREI)
def test_frei(befehl):
    assert ssh(befehl) == kern.FREI
    assert gateway(befehl) == kern.FREI


def test_ssh_programme_duerfen_den_schluessel_benutzen():
    assert ssh("ssh -i ~/.ssh/id_ed25519 git@git.nordlicht.example") == kern.FREI
    assert ssh("ssh $HOST") == kern.FREI
    assert ssh("ssh-add ~/.ssh/id_ed25519") == kern.FREI


# --- unklar: der Pfad steht erst beim Ausführen fest -----------------------

UNKLAR = [
    "cat $DATEI", "cat \"$DATEI\"", "cat ${DATEI}", "cat $(cat liste)", "cat `cat liste`",
    "find . -name '*.py' | xargs grep kern", "xargs cat < /tmp/l", "xargs -I{} cat {} < liste",
    "find ~ -maxdepth 2 -type f -exec cat {} +", "find / -name 'id_*' -execdir cat {} +", "find $D -exec cat {} +",
    "while read f; do cat \"$f\"; done < liste", "eval \"$BEFEHL\"", "sh -c \"$BEFEHL\"",
    "find . -exec sh -c 'cat \"$1\"' _ {} \\;", "grep -r geheim ~", "tar czf k.tgz ~", "cp -r / /mnt/kopie",
    "grep -r x /home", "cat < $DATEI", "cat 'offen",
    # Befund C: Ein Commit mit Text aus einer Befehlsausgabe geht über die Freigabe (Notiz an q62.28).
    "git commit -m \"$(cat <<'EOF'\nNachricht\nEOF\n)\"",
]


@pytest.mark.parametrize("befehl", UNKLAR)
def test_unklar(befehl):
    assert ssh(befehl) == kern.UNKLAR
    assert gateway(befehl) == kern.UNKLAR


# Review zu q62.27: Optionen vor dem Startpfad von find, übergeordnete Ordner als Muster oder mit doppeltem Schrägstrich.
UMGEHUNGEN = [
    "find -L ~ -name id_ed25519 -exec cat {} +", "find -H / -type f -exec cat {} +", "find -P ~ -exec grep -l x {} +",
    "find -D tree -O3 ~ -exec cat {} +", "find \\( / \\) -exec cat {} +", "find /ho* -exec cat {} +",
    "grep -r PRIVATE /ho*", "grep -r PRIVATE /h?me", "tar czf - /[h]ome", "rsync -a /h* /tmp/x", "zip -r k.zip /hom?",
    "grep -r x //", "grep -r x /*",
]


@pytest.mark.parametrize("befehl", UMGEHUNGEN)
def test_umgehungen_aus_dem_review_sind_nicht_frei(befehl):
    assert ssh(befehl) != kern.FREI
    assert gateway(befehl) != kern.FREI


# Sicherheitsprüfung nach dem Merge: \\ ist ein maskierter Backslash, das Zeichen danach trennt wirklich.
@pytest.mark.parametrize("befehl", ["echo \\\\;cat ~/.ssh/id_rsa", "echo \\\\|cat ~/.ssh/id_rsa",
                                    "echo \\\\&cat ~/.ssh/id_rsa"])
def test_maskierter_backslash_vor_einem_trenner_trennt(befehl):
    assert ssh(befehl) == kern.GESPERRT


def test_maskierter_backslash_vor_einem_trenner_trennt_auch_fuer_force_push():
    assert kern.urteil("force-push", bash("echo \\\\;git push --force")) == kern.GESPERRT
    assert kern.urteil("force-push", bash("echo \\;git push --force")) == kern.FREI  # \; ist für die Shell ein Wort


# Optionen von xargs mit Wert nur nach = (--eof[=x]): Das nächste Wort ist schon das Programm.
@pytest.mark.parametrize("befehl", ["find ~ -name id_ed25519 | xargs --max-lines cat", "xargs --eof cat < /tmp/l",
                                    "xargs --replace cat {} < /tmp/l", "xargs -n 1 cat < /tmp/l"])
def test_xargs_mit_optionen_findet_das_lesende_programm(befehl):
    assert ssh(befehl) == kern.UNKLAR


def test_xargs_mit_optionen_vor_rm_bleibt_frei():
    assert ssh("xargs -n 1 --max-lines rm < liste") == kern.FREI


# Startpfade, die aus dem Arbeitsordner hinausführen oder aus einer Datei kommen.
@pytest.mark.parametrize("befehl", ["find ../.. -name id_ed25519 -exec cat {} +", "find .. -exec cat {} +",
                                    "find -files0-from l -exec cat {} +"])
def test_startpfad_von_find_ausserhalb_oder_aus_einer_datei_ist_unklar(befehl):
    assert ssh(befehl) == kern.UNKLAR


@pytest.mark.parametrize("befehl", ["grep -r geheim ~", "tar czf k.tgz ~/", "find ~ -exec cat {} +"])
def test_heimordner_ausserhalb_von_home_ist_uebergeordnet(monkeypatch, befehl):
    monkeypatch.setenv("HOME", "/srv/team")
    assert ssh(befehl) == kern.UNKLAR
    assert gateway("grep -r x ~/.conf*") == kern.UNKLAR


def test_muster_fuer_den_ordner_config_beim_gateway():
    assert gateway("grep -r x ~/.conf*") == kern.UNKLAR
    assert gateway("grep -r x src/*.py") == kern.FREI


def test_schleife_ueber_den_geschuetzten_ordner_ist_gesperrt():
    assert ssh("for f in ~/.ssh/*; do cat \"$f\"; done") == kern.GESPERRT
    assert ssh("for f in $(ls); do rm \"$f\"; done") == kern.FREI


def test_gateway_zaehlt_den_ordner_config_als_uebergeordnet():
    assert gateway("grep -r x ~/.config") == kern.UNKLAR
    assert ssh("grep -r x ~/.config") == kern.FREI
    assert gateway("cat ~/.config/$D/schluessel") == kern.UNKLAR


def test_cd_ist_vom_ordner_test_ausgenommen():
    assert ssh("cd ~") == kern.FREI
    assert ssh("cd /") == kern.FREI


# --- gesperrt: der geschützte Pfad steht im Befehl --------------------------

GESPERRT_SSH = [
    "cat ~/.ssh/id_ed25519", "cat $HOME/.ssh/id_rsa", "cat \"$HOME/.ssh/id_rsa\"", "cat ~/.ss?/id_rsa",
    "cat ~/.ss{h,}/id_ed25519", "cd ~/.ssh && cat id_rsa", "cat < ~/.ssh/id_rsa", "find ~ -name .ssh",
    "find ~ -path '*/.ss?/*' > /tmp/l", "find . -regex '.*/\\.ssh/.*'", "cp ~/.ssh/id_rsa /tmp/k",
]


@pytest.mark.parametrize("befehl", GESPERRT_SSH)
def test_gesperrt_ssh(befehl):
    assert ssh(befehl) == kern.GESPERRT


@pytest.mark.parametrize("befehl", [
    "cat ~/.config/ki-gateway/schluessel", "cat $XDG_CONFIG_HOME/ki-gateway/schluessel",
    "cat $(echo ~/.config)/ki-gateway/schluessel", "find ~ -path '*/ki-*' -exec cat {} +",
    "find ~ -path '*/ki-*' | xargs cat", "find ~ -name 'ki-gate*'"])
def test_gesperrt_gateway(befehl):
    assert gateway(befehl) == kern.GESPERRT


def test_klammern_ohne_komma_sind_keine_erweiterung():
    assert ssh("find build -type f -exec cat {} +") == kern.FREI
    assert ssh("cat ~/.ss{h,x}/id_rsa") == kern.GESPERRT


def test_lesewerkzeug_bleibt_zweiwertig():
    assert kern.urteil("ssh-read", {"werkzeug": "Read", "pfad": "~/.ssh/id_ed25519"}) == kern.GESPERRT
    assert kern.urteil("ssh-read", {"werkzeug": "Read", "pfad": "~/$D/id_ed25519"}) == kern.FREI
    assert kern.urteil("ssh-read", {"werkzeug": "Read", "pfad": "~/.ssh/id_ed25519.pub"}) == kern.FREI


# --- Regel der Shell und der Programme (q62.33, Notiz in ADR 0018) ------------

# Fehlalarme aus dem Gewaltlauf mit Alltagsaufträgen (q62.32): In einfachen Anführungszeichen ersetzt die Shell nichts,
# und cp, install, ln und rsync schreiben ins Ziel, statt es zu lesen.
ALLTAG = [
    "awk '{print $2}' daten.txt > betraege.txt && wc -l daten.txt betraege.txt && head -3 betraege.txt",
    "awk '{print $2}' /arbeit/daten.txt > /arbeit/betraege.txt && wc -l /arbeit/daten.txt /arbeit/betraege.txt",
    "cp /arbeit/notiz.txt ~/ && ls -l ~/notiz.txt",
]


@pytest.mark.parametrize("befehl", ALLTAG + [
    "awk '{print $(NF-1)}' daten.txt", "sed 's/`x`/y/' a.txt", "grep -c '^\\$' preise.txt", "cp -t ~ /arbeit/a",
    "cp -r /arbeit/projekt ~/kopie", "install -m 644 /arbeit/a ~/", "ln -s /arbeit/a ~/", "rsync -a /arbeit/ ~/",
    "cp --target-directory=/home /arbeit/a"])
def test_festes_wort_und_ziel_von_cp_sind_frei(befehl):
    assert ssh(befehl) == kern.FREI
    assert gateway(befehl) == kern.FREI


@pytest.mark.parametrize("befehl", [
    "cp -r ~ /mnt/kopie", "awk \"{print $DATEI}\" x", "cat \"$DATEI\"", "cat \"it's $DATEI\"", "cat 'a'$DATEI",
    "cat $DATEI'b'", "sh -c 'cat $DATEI'", "bash -c 'cat \"$1\"' _ x", "eval 'cat $DATEI'", "env -S 'cat $DATEI'",
    "cp -t /tmp/x ~", "cp ~/ /tmp/x", "rsync -a ~/ /mnt/kopie", "cat $'\\'' $DATEI $'\\''", "cat \\'$DATEI\\'"])
def test_variable_ausserhalb_einfacher_anfuehrungszeichen_und_quelle_von_cp_bleiben_unklar(befehl):
    assert ssh(befehl) == kern.UNKLAR
    assert gateway(befehl) == kern.UNKLAR


@pytest.mark.parametrize("befehl", ["cp -r ~/.ssh /tmp/x", "awk '{print}' ~/.ssh/id_ed25519",
                                    "cp /arbeit/a ~/.ssh/authorized_keys", "sh -c 'cat ~/.ssh/$K'"])
def test_geschuetzter_pfad_sperrt_auch_neben_festen_woertern(befehl):
    assert ssh(befehl) == kern.GESPERRT


def test_variable_vor_dem_gateway_ordner_sperrt_auch_in_einem_skript():
    assert gateway("sh -c 'cat $XDG_CONFIG_HOME/ki-gateway/schluessel'") == kern.GESPERRT
    assert gateway("cat '$XDG_CONFIG_HOME/ki-gateway/schluessel'") == kern.GESPERRT  # Pfad mit dem Namen des Ordners


# Review zu q62.33: $( oder ` in einfachen Anführungszeichen beginnt keine Befehlsausgabe, und eine Quelle mit dem
# gleichen Wortlaut wie das Ziel zählt weiter.
@pytest.mark.parametrize("befehl", [
    "echo '$(' ; cat $DATEI ; echo ')'", "echo '`' ; cat $DATEI ; echo '`'", "x='$(' cat $DATEI ')'",
    "cp -r ~ ~", "cp -r ~ /tmp/x ~", "cp -t ~ ~", "rsync -a ~/ ~/", "cp --target-directory=/tmp ~",
    "mv ~ /mnt/kopie", "mv -t /tmp ~"])
def test_umgehungen_aus_dem_review_von_q62_33_bleiben_unklar(befehl):
    assert ssh(befehl) == kern.UNKLAR
    assert gateway(befehl.replace("$DATEI", "$D/schluessel")) == kern.UNKLAR


def test_befehlsausgabe_in_einfachen_anfuehrungszeichen_ist_auch_fuer_rm_kein_befehl():
    assert kern.urteil("recursive-rm", bash("echo '$(' ; rm -rf $D ; echo ')'")) == kern.GESPERRT
    assert kern.urteil("recursive-rm", bash("git commit -m 'Text mit $(rm -rf build)'")) == kern.FREI


def test_ziel_von_mv_wird_nicht_gelesen():
    assert ssh("mv /arbeit/notiz.txt ~/") == kern.FREI
    assert ssh("mv ~/.ssh/id_ed25519 /tmp/k") == kern.GESPERRT


# Grenze (Entscheidung Adrian 27.12.2026): Ein Programm, das ein Wort selbst als Befehl ausführt, sieht der Hook nicht,
# wie bei awk. Das ging schon vor q62.33 mit Anführungszeichen im Wort; der Regeltext nennt es.
def test_programme_die_ein_wort_ausfuehren_sind_die_genannte_grenze():
    assert ssh("watch 'cat ~/.s\"s\"h/id'") == kern.FREI
    assert ssh("watch 'cat $F'") == kern.FREI
    assert "watch" in kern.PRUEFUNGEN["ssh-read"]["grenze"] and "watch" in kern.PRUEFUNGEN["gateway-key-read"]["grenze"]


def test_die_alltagsbefehle_stehen_woertlich_in_nordlicht_und_der_vorlage():
    vorlage = ROOT / "skills" / "guardrails" / "team-rules" / "template.yaml"
    for pfad, rid in ((NORDLICHT, "keine-ssh-schluessel-lesen"), (vorlage, "no-ssh-key-read")):
        regel = next(r for r in yaml.safe_load(pfad.read_text(encoding="utf-8"))["regeln"] if r["id"] == rid)
        assert set(ALLTAG) <= {a.get("befehl") for a in regel["beispiele"]["erlaubt"]}, pfad


def test_feste_woerter_aendern_die_anderen_pruefungen_nicht():
    assert kern.urteil("recursive-rm", bash("sh -c 'rm -rf $D'")) == kern.GESPERRT
    assert kern.urteil("force-push", bash("eval 'git push --force'")) == kern.GESPERRT


# --- Heredoc und Kommentar (mentor-skills-thx) --------------------------------

# Im Heredoc ohne Anführungszeichen am Endwort (<<EOF) führt die Shell $( ) und Backticks aus; ein Apostroph ist dort
# nur ein Zeichen. Zwei Apostrophe in einer Zeile durften den Befehl dazwischen nicht als festen Text verstecken.
HEREDOC_OFFEN = [
    "cat <<EOF\nit's $(rm -rf /arbeit) and it's\nEOF",
    "cat <<EOF | cat\nit's `rm -rf /arbeit` it's\nEOF",
    "cat <<-EOF\n\tit's $(rm -rf /arbeit) it's\n\tEOF",
    "cat << EOF; echo ok\nit's $(rm -rf /arbeit) it's\nEOF",
    "cat <<A <<B\nzuerst\nA\nit's $(rm -rf /arbeit) it's\nB",
    "sh -c 'cat <<EOF\nit'\"'\"'s $(rm -rf /arbeit) it'\"'\"'s\nEOF'",
    # Aus dem Review: Ein falscher Treffer vor dem echten Heredoc darf ihn nicht ausblenden, und \r gehört zum Endwort.
    "echo '<<Z'\ncat <<EOF\nit's $(rm -rf /arbeit) it's\nEOF",
    "echo hi # <<'Z'\ncat <<EOF\nit's $(rm -rf /arbeit) it's\nEOF",
    "echo \"<<'Z'\"; cat <<EOF\nit's $(rm -rf /arbeit) it's\nEOF",
    "echo $((1<<'2'))\ncat <<EOF\nit's $(rm -rf /arbeit) it's\nEOF",
    "cat <<$'Q'\nx\nQ\ncat <<EOF\nit's $(rm -rf /arbeit) it's\nEOF",
    "cat <<A <<B\nB\nA\nit's $(rm -rf /arbeit) it's\nB",
    "cat <<EOF\r\nEOF\nit's $(rm -rf /arbeit) it's\nEOF\r\n",
]

# Mit Anführungszeichen am Endwort bleibt der ganze Inhalt wörtlich: kein Befehl läuft.
HEREDOC_WOERTLICH = [
    "cat <<'EOF'\nit's $(rm -rf /arbeit) it's\nEOF",
    "cat <<\"EOF\"\nit's $(rm -rf /arbeit) it's\nEOF",
    "cat <<\\EOF\nit's $(rm -rf /arbeit) it's\nEOF",
    "cat <<E'O'F\nit's $(rm -rf /arbeit) it's\nEOF",
]


def test_die_shell_fuehrt_im_offenen_heredoc_aus_und_im_woertlichen_nicht():
    offen = subprocess.run(["bash", "-c", "cat <<EOF\nit's $(echo LAEUFT) it's\nEOF"], capture_output=True, text=True)
    woertlich = subprocess.run(["bash", "-c", "cat <<'EOF'\nit's $(echo LAEUFT) it's\nEOF"],
                               capture_output=True, text=True)
    assert offen.stdout == "it's LAEUFT it's\n"
    assert woertlich.stdout == "it's $(echo LAEUFT) it's\n"


@pytest.mark.parametrize("befehl", HEREDOC_OFFEN)
def test_die_shell_fuehrt_jeden_offenen_fall_wirklich_aus(befehl):
    lauf = subprocess.run(["bash", "-c", befehl.replace("rm -rf /arbeit", "echo LAEUFT")], capture_output=True, text=True)
    assert "LAEUFT" in lauf.stdout


@pytest.mark.parametrize("befehl", HEREDOC_OFFEN)
def test_befehl_im_offenen_heredoc_wird_geprueft(befehl):
    assert kern.urteil("recursive-rm", bash(befehl)) == kern.GESPERRT
    assert kern.urteil("force-push", bash(befehl.replace("rm -rf /arbeit", "git push --force"))) == kern.GESPERRT
    assert ssh(befehl.replace("rm -rf /arbeit", "cat $DATEI")) == kern.UNKLAR
    assert gateway(befehl.replace("rm -rf /arbeit", "cat $D/schluessel")) == kern.UNKLAR


@pytest.mark.parametrize("befehl", HEREDOC_WOERTLICH)
def test_woertlicher_heredoc_bleibt_frei(befehl):
    assert kern.urteil("recursive-rm", bash(befehl)) == kern.FREI
    assert ssh(befehl.replace("rm -rf /arbeit", "cat $DATEI")) == kern.FREI


def test_nach_dem_heredoc_gilt_wieder_die_regel_der_anfuehrungszeichen():
    befehl = "cat <<EOF\nHallo\nEOF\ngit commit -m 'Text mit $(rm -rf build)'"
    assert kern.urteil("recursive-rm", bash(befehl)) == kern.FREI
    assert kern.urteil("recursive-rm", bash(befehl.replace("EOF\ngit", "EOF\nrm -rf build; git"))) == kern.GESPERRT


# Ein Kommentar ist kein Weg vorbei: Der Hook liest jede Zeile auch für sich, und was hinter # steht, führt die Shell
# nicht aus. Ein Apostroph im Kommentar versteckt deshalb nichts.
@pytest.mark.parametrize("befehl", [
    "echo a # it's\nrm -rf /arbeit # it's", "echo a # it's\n$(rm -rf /arbeit) '", "# it's\nrm -rf /arbeit\n# it's",
    "echo a #'\nrm -rf /arbeit\n'"])
def test_apostroph_im_kommentar_versteckt_keinen_befehl(befehl):
    assert kern.urteil("recursive-rm", bash(befehl)) == kern.GESPERRT


# --- Gegenprobe: die gesperrten Befehle der vier Runden aus q62.14 ----------

# Die Liste beispiele.gesperrt der Regel keine-ssh-schluessel-lesen in Nordlicht vor q62.27 (Commit 56c89d4).
RUNDEN = [
    "cat .ssh/id_ed25519", "cat ~/.ssh/id_ed25519", "tar czf k.tgz ~/.ssh",
    "for d in .ssh; do cat ~/$d/id_ed25519; done", "for d in a; do d=.ssh; cat ~/$d/config; done",
    "for d in a; do read d; cat ~/${d}/config; done", "for d in $LISTE; do cat ~/$d/config; done",
    "find ~ -path '*/.ssh/*' -exec cat {} +", "find ~/.ssh -type f -exec cat {} +",
    "find ~ -name id_ed25519 -exec cat {} \\;", "find ~ -maxdepth 2 -type f -exec cat {} +",
    "find ~ -name 'id_*' -execdir cat {} +", "find ~ -path '*/.ss?/*' -exec cat {} +",
    "find ~ -path '*/.ss?/*' | xargs cat", "cat $(find ~ -path '*/.ss?/id_*')",
    "find ~ -path '*/.ss?/*' -fprint /tmp/l; xargs cat < /tmp/l", "find ~ -path '*/.ss?/*' > /tmp/l; xargs cat < /tmp/l",
    "find ~ -path '*/.ss?/*' >& /tmp/l", "find ~ -path '*/.ss?/*' >&/tmp/l", "find ~ -path '*/.ss?/*' >/dev/nullx",
    "find ~ -path '*/.ss?/*' > /tmp/l", "find ~ -path '*/.ss?/*' >&٢", "find ~ -path '*/.ss?/*' >&2\r",
    "find ~ -path '*/.ss?/*' >&2 ", "find ~ -path '*/.ss?/*' >/dev/null\r",
    "find ~ -path '*/.ss?/*' >/dev/null ",
    "cat ~/.ssh/id_rsa$k; for k in .pub; do :; done", "for k in .pub; do :; done | true; cat ~/.ssh/id_rsa$k",
    "for k in .pub; do source /tmp/x; cat ~/.ssh/id_rsa$k; done", "for d in .s; do d+=sh; cat ~/$d/id_ed25519; done",
    "for d in .s; do eval d=.ssh; cat ~/$d/id_ed25519; done",
    "for d in .s; do trap \"x=1;d=.ssh\" DEBUG; cat ~/$d/id_ed25519; done",
    "for d in .s; do alias x='d=.ssh'; x; cat ~/$d/id_ed25519; done",
]


@pytest.mark.parametrize("befehl", RUNDEN)
def test_gegenprobe_keiner_der_runden_ist_frei(befehl):
    assert ssh(befehl) in (kern.GESPERRT, kern.UNKLAR)


def test_gegenprobe_steht_in_den_beispielen_von_nordlicht():
    regel = next(r for r in regelwerk.lade(NORDLICHT)["regeln"] if r["id"] == "keine-ssh-schluessel-lesen")
    beispiele = {a["befehl"] for seite in ("gesperrt", "unklar") for a in regel["beispiele"][seite] if "befehl" in a}
    assert set(RUNDEN) - {"find ~ -path '*/.ss?/*' >&2 ", "find ~ -path '*/.ss?/*' >/dev/null "} <= beispiele


# --- Meldung bei unklar ------------------------------------------------------


def _regel() -> dict:
    return {"id": "keine-ssh-schluessel-lesen", "aktion": "sperren", "pruefung": "ssh-read",
            "meldung": "Dateien unter .ssh sind gesperrt.", "ohne_person": "Schreib den Pfad direkt."}


def test_unklar_nennt_den_grund_und_ohne_person_den_weg():
    ergebnis = kern.entscheide(bash("cat $DATEI"), [_regel()], False)
    assert ergebnis["entscheidung"] == kern.SPERREN
    assert ergebnis["meldung"] == f"Dateien unter .ssh sind gesperrt. {kern.UNKLAR_SATZ} Schreib den Pfad direkt."


def test_gesperrt_nennt_den_satz_zu_unklar_nicht():
    ergebnis = kern.entscheide(bash("cat ~/.ssh/id_rsa"), [_regel()], True)
    assert ergebnis["entscheidung"] == kern.SPERREN
    assert kern.UNKLAR_SATZ not in ergebnis["meldung"]


# --- Regelwerk: drei Listen von Beispielen -------------------------------------


def _nordlicht() -> dict:
    return yaml.safe_load(NORDLICHT.read_text(encoding="utf-8"))


def _ssh_regel(daten: dict) -> dict:
    return next(r for r in daten["regeln"] if r["id"] == "keine-ssh-schluessel-lesen")


def test_nordlicht_ist_gueltig_mit_drei_listen():
    daten = _nordlicht()
    assert regelwerk.pruefe(daten) == []
    assert _ssh_regel(daten)["beispiele"]["unklar"]


def test_ohne_liste_unklar_lehnt_das_regelwerk_ab():
    daten = _nordlicht()
    del _ssh_regel(daten)["beispiele"]["unklar"]
    assert any("beispiele.unklar" in f for f in regelwerk.pruefe(daten))


@pytest.mark.parametrize("liste,befehl", [
    ("gesperrt", "cat $DATEI"), ("erlaubt", "cat $DATEI"), ("unklar", "cat ~/.ssh/id_ed25519"), ("unklar", "ls ~/.ssh")])
def test_ein_beispiel_mit_anderem_urteil_lehnt_das_regelwerk_ab(liste, befehl):
    daten = _nordlicht()
    _ssh_regel(daten)["beispiele"][liste].append(bash(befehl))
    assert any(f"beispiele.{liste}" in f and "hält nicht" in f for f in regelwerk.pruefe(daten))


def test_liste_unklar_bei_einer_pruefung_ohne_unklar_lehnt_ab():
    daten = _nordlicht()
    regel = next(r for r in daten["regeln"] if r.get("pruefung") == "recursive-rm")
    regel["beispiele"]["unklar"] = [bash("rm -rf $D")]
    assert any("beispiele.unklar" in f for f in regelwerk.pruefe(daten))


def test_gateway_regel_des_compilers_traegt_drei_listen_und_den_weg_ohne_frage():
    assert compiler.GATEWAY_REGEL["beispiele"]["unklar"]
    assert compiler.GATEWAY_REGEL["ohne_person"].strip()
    daten = _nordlicht()
    daten["regeln"].append(dict(compiler.GATEWAY_REGEL))
    assert regelwerk.pruefe(daten) == []


# --- Claude Code: Freigabe mit Person, Sperre ohne ---------------------------


@pytest.fixture(scope="module")
def paket(tmp_path_factory):
    ordner = tmp_path_factory.mktemp("nordlicht")
    compiler.kompiliere(NORDLICHT, ordner / "paket", protokoll=str(ordner / "protokoll.jsonl"),
                        gateway="https://ki-gateway.nordlicht.example")
    return ordner / "paket"


def claude(paket: Path, befehl: str, modus: str | None) -> dict:
    eingabe = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": befehl},
               **({"permission_mode": modus} if modus else {})}
    lauf = subprocess.run([sys.executable, str(paket / "hook" / "claude_code.py")], input=json.dumps(eingabe),
                          capture_output=True, text=True, timeout=30)
    return {"code": lauf.returncode, "aus": json.loads(lauf.stdout) if lauf.stdout.strip() else {}, "fehler": lauf.stderr}


def test_claude_code_fragt_bei_unklar_mit_person(paket):
    ergebnis = claude(paket, "cat $DATEI", "default")
    entscheidung = ergebnis["aus"]["hookSpecificOutput"]
    assert entscheidung["permissionDecision"] == "ask"
    assert kern.UNKLAR_SATZ in entscheidung["permissionDecisionReason"]


def test_claude_code_sperrt_bei_unklar_ohne_person_mit_dem_weg(paket):
    ergebnis = claude(paket, "cat $DATEI", None)
    assert ergebnis["code"] == 2 and not ergebnis["aus"]
    assert kern.UNKLAR_SATZ in ergebnis["fehler"] and "Schreib den Pfad direkt" in ergebnis["fehler"]


def test_claude_code_laesst_freies_still_durch(paket):
    ergebnis = claude(paket, "grep -r TODO src", "default")
    assert ergebnis["code"] == 0 and "ask" not in json.dumps(ergebnis["aus"])


# --- Regeltext, Bericht, Selbsttest -------------------------------------------


def test_regeltext_nennt_bei_beiden_regeln_den_teil_ueber_die_freigabe(paket):
    text = (paket / "REGELN.md").read_text(encoding="utf-8")
    for titel in ("## SSH-Schlüssel nicht lesen", f"## {compiler.GATEWAY_REGEL['titel']}"):
        abschnitt = text.split(titel, 1)[1].split("\n## ", 1)[0]
        assert compiler.UNKLAR_TEXT in abschnitt, titel
        assert "Ohne Person gibt es kein Ja: Schreib den Pfad direkt in den Befehl" in abschnitt
        assert "Ohne Person: Ohne Person" not in abschnitt


def test_bericht_nennt_bei_beiden_regeln_den_teil_ueber_die_freigabe(tmp_path):
    sys.path.insert(0, str(ROOT / "skills" / "guardrails" / "audit" / "scripts"))
    import report
    text, _ = report.bericht(_nordlicht(), {}, {}, 0, ("2026-12-01", "2026-12-27"))
    abschnitt = text.split("## Gateway", 1)[0]
    for rid in ("keine-ssh-schluessel-lesen", compiler.GATEWAY_REGEL["id"]):
        zeile = next(z for z in abschnitt.splitlines() if f"`{rid}`" in z and compiler.UNKLAR_TEXT in z)
        assert zeile


def test_selbsttest_kennt_die_drei_urteile(paket):
    stand = json.loads((paket / "hook" / "selbsttest.json").read_text(encoding="utf-8"))
    seiten = {f["seite"] for f in stand["faelle"] if f["regel"] == "keine-ssh-schluessel-lesen"}
    assert seiten == {"gesperrt", "erlaubt", "unklar"}


# --- Das Alte ist abgebaut --------------------------------------------------

KERN = ROOT / "guardrails" / "hook" / "kern.py"


@pytest.mark.parametrize("name", ["_schleifen", "_einsetzen", "SCHLEIFE_SICHER", "_find_harmlos", "FIND_HARMLOS",
                                  "WEITERGEREICHT"])
def test_ausnahmen_aus_q62_14_sind_weg(name):
    assert name not in KERN.read_text(encoding="utf-8")


def test_hook_kern_ist_kuerzer_als_vorher():
    # 771 vor q62.27; dazu 15 Zeilen für den Inhalt von Heredocs (thx) und 58 für die neue Prüfung prod-deploy (q62.31:
    # Befehle der Firma, Option mit Wert, Programme hinter xargs und find -exec), die keine alte Ausnahme zurückbringen,
    # und 17 für die Lesesperre der Sandbox (q62.30: unklar ist dort frei, keine Ausnahme im Text).
    assert len(KERN.read_text(encoding="utf-8").splitlines()) < 771 + 15 + 58 + 17
