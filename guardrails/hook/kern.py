"""Hook-Kern der Leitplanken: ein Tool-Aufruf rein, sperren, Freigabe oder durchlassen mit Meldung raus.

Nur Standardbibliothek: Die Datei läuft auf jedem Rechner des Teams ohne Installation. Der
Compiler legt sie neben `regeln.json` und den Adapter des Agenten. Fehler sperren (fail-closed);
das setzt der Adapter um, der jede Ausnahme in eine Sperre wandelt.

Ein Aufruf ist agentenneutral: {"werkzeug": "Bash", "befehl": "..."}, {"werkzeug": "Read" (oder Edit,
Write), "pfad": "..."} oder {"werkzeug": "Patch", "patch": "..."} (apply_patch von Codex). Die Adapter
übersetzen das Format ihres Agenten.

Eine Prüfung urteilt `gesperrt` (True), `frei` (False) oder `unklar` (UNKLAR, ADR 0018). Was daraus wird, sagt die
Aktion der Regel (AUSGANG). Eine Freigabe fragt die Person; kann niemand Ja sagen, wird sie zur Sperre, und die
Meldung nennt den Weg ohne Frage (`ohne_person`).
"""

from __future__ import annotations

import datetime as dt
import collections
import fnmatch
import getpass
import itertools
import json
import os
import re
import shlex
from pathlib import Path
from typing import Callable

GESPERRT, FREI, UNKLAR = "gesperrt", "frei", "unklar"  # die drei Urteile einer Prüfung
OPERATOR = "();<>|&\n"
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
HARMLOS = {"echo", "printf", "true", ":"}
VORSATZ = {"!", "{", "}", "if", "then", "else", "elif", "do", "while", "until", "time"}
ZUWEISUNG = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
EINGEBETTET = re.compile(r"\$\((.*?)\)|`(.*?)`", re.DOTALL)
ERSATZ = "$ERSATZ"  # steht für eine eingebettete Befehlsausgabe: ein unbekannter Befehl
SHELL_C = re.compile(r"-[A-Za-z]*c[A-Za-z]*")
KURZ_F = re.compile(r"-[A-Za-z]*f[A-Za-z]*")
LANG_FORCE = ("--force", "--force-with-lease", "--force-if-includes", "--mirror")
FORTSETZUNG = re.compile(r"\\(.)", re.DOTALL)
MASKIERT = re.compile(r"\\(?:([();<>|&])|.)", re.DOTALL)  # \( \; ...: ein Wort; paarweise, \\; trennt
UNZERLEGBAR = re.compile(r"\bgit\b.*\bpush\b.*(--f|--mi|\s-[A-Za-z]*f|\s\+\S)", re.DOTALL)
# In einfachen Anführungszeichen ersetzt die Shell nichts: Dort werden $ und ` zu festen Zeichen (FEST), zurück (OFFEN),
# wenn ein Wort selbst Shell-Text ist (sh -c, eval). Wie die Shell: \ maskiert, in "…" und $'…' ist ' kein Anfang (q62.33).
FEST, OFFEN = str.maketrans("$`", "\x01\x02"), str.maketrans("\x01\x02", "$`")
ANFUEHRUNG = re.compile(r"\\.|\$'(?:\\.|[^'\\])*'?|\"(?:\\.|[^\"\\])*\"?|'[^']*'?", re.DOTALL)
HEREDOC = re.compile(r"(?<!<)<<(?!<)(-?)[ \t]*([^ \t\n;&|<>()]+)")  # <<EOF, <<-EOF, nicht <<<; \r gehört zum Endwort


def _heredocs(text: str):
    """Inhalt jedes Heredocs ohne Anführungszeichen am Endwort: Dort führt die Shell $( ) aus, ' ist ein Zeichen (thx).
    Jeder Treffer für sich bis zur letzten Endzeile: Ein falscher Treffer (in "…", im Kommentar) prüft nur mehr."""
    zeilen = text.split("\n")
    for m in HEREDOC.finditer(text):
        if not any(z in m[2] for z in "\"'\\"):
            anfang = text.count("\n", 0, m.start()) + 1
            enden = [i for i in range(anfang, len(zeilen)) if zeilen[i].lstrip("\t" * len(m[1])) == m[2]]
            yield "\n".join(zeilen[anfang:max(enden, default=len(zeilen))])


def _woerter(text: str) -> list[str] | None:
    lexer = shlex.shlex(text, posix=True, punctuation_chars=OPERATOR)
    lexer.whitespace, lexer.whitespace_split, lexer.commenters = " \t\r", True, ""
    try:
        return list(lexer)
    except ValueError:
        return None


def _befehle(text: str, tiefe: int = 0):
    """Liefert die einfachen Befehle eines Shell-Texts als Wortlisten, auch aus `sh -c`, `eval`,
    `$( )` und Backticks. Ein Text, der sich nicht zerlegen lässt, kommt als None."""
    text = text.translate(OFFEN)
    if tiefe > 4:
        yield None
        return
    for inhalt in _heredocs(text):  # ohne die Regel der einfachen Anführungszeichen
        for innen in EINGEBETTET.finditer(inhalt):
            yield from _befehle(innen.group(1) or innen.group(2) or "", tiefe + 1)
    # Zwei Lesarten, gesperrt wird, wenn eine trifft: roh (Zeilenende trennt immer, so endet
    # auch ein Kommentar) und mit Zeilenfortsetzung wie die Shell (Escapes paarweise gelesen).
    for lesart in dict.fromkeys([*text.splitlines(), _fortgesetzt(text)]):
        yield from _lesart(lesart, tiefe)


def _fortgesetzt(text: str) -> str:
    return FORTSETZUNG.sub(lambda m: "" if m.group(1) == "\n" else m.group(0), text)


def _lesart(text: str, tiefe: int):
    text = ANFUEHRUNG.sub(lambda m: m[0].translate(FEST) if m[0][0] == "'" else m[0], text)  # vor $( ) und Backticks
    for innen in EINGEBETTET.finditer(text):
        yield from _befehle(innen.group(1) or innen.group(2) or "", tiefe + 1)
    woerter = _woerter(MASKIERT.sub(lambda m: f"\0{OPERATOR.index(m[1])}" if m[1] else m[0], EINGEBETTET.sub(ERSATZ, text)))
    if woerter is None:
        yield None
        return
    befehl, umleitung = [], False
    for wort in woerter + [";"]:
        if wort and all(z in OPERATOR for z in wort):
            umleitung = "<" in wort or ">" in wort
            if not umleitung:
                yield from _einfach(befehl, tiefe)
                befehl = []
        elif umleitung:
            umleitung = False  # Ziel der Umleitung, kein Wort des Befehls
        else:
            befehl.append(re.sub("\0(\\d)", lambda m: OPERATOR[int(m.group(1))], wort))


def _einfach(woerter: list[str], tiefe: int):
    while woerter and (woerter[0] in VORSATZ or ZUWEISUNG.match(woerter[0])):
        woerter = woerter[1:]
    if not woerter:
        return
    # Shell oder eval an beliebiger Stelle (auch hinter sudo, env, timeout): jedes Wort nach -c
    # kann das Skript sein, also wird jedes geprüft.
    if os.path.basename(woerter[0]) not in HARMLOS:
        for s, wort in enumerate(woerter):
            name = os.path.basename(wort)
            if name in SHELLS:
                schalter = next((i for i in range(s + 1, len(woerter)) if SHELL_C.fullmatch(woerter[i])), None)
                if schalter is not None:
                    for skript in woerter[schalter + 1:]:
                        yield from _befehle(skript, tiefe + 1)
                break
            if name == "eval":
                yield from _befehle(" ".join(woerter[s + 1:]), tiefe + 1)
                break
            if name == "env" and (geteilt := _env_split(woerter[s + 1:])) is not None:
                yield from _befehle(geteilt, tiefe + 1)
                break
    yield woerter


ENV_KURZ_WERT = "uCa"  # env -u NAME, -C ORDNER, -a ARGV0
ENV_LANG_WERT = ("--unset", "--chdir", "--argv0")


def _env_split(argumente: list[str]) -> str | None:
    """Der Befehl hinter `env -S <text>` (auch -iS, --split-string=): env teilt den Text in Wörter wie eine
    Shell, also wird er wie das Skript von sh -c geprüft. Optionen liest es wie env: Werte von -u, -C, -a
    (angehängt oder im nächsten Wort) und abgekürzte Langformen (--split, --uns). None, wenn env kein -S trägt."""
    i = 0
    while i < len(argumente):
        wort = argumente[i]
        if wort == "--" or not wort.startswith("-") or wort == "-":
            return None
        if wort.startswith("--"):
            name, gleich, wert = wort.partition("=")
            if len(name) > 2 and "--split-string".startswith(name):
                if gleich:
                    return " ".join([wert, *argumente[i + 1:]])
                return " ".join(argumente[i + 1:])
            mit_wert = len(name) > 2 and any(o.startswith(name) for o in ENV_LANG_WERT)
            i += 2 if mit_wert and not gleich else 1
            continue
        schritt = 1
        for j, zeichen in enumerate(wort[1:], 1):
            if zeichen == "S":
                angehaengt = wort[j + 1:]
                return " ".join(([angehaengt] if angehaengt else []) + argumente[i + 1:])
            if zeichen in ENV_KURZ_WERT:
                schritt = 1 if wort[j + 1:] else 2
                break
        i += schritt
    return None


def _ist_force(wort: str) -> bool:
    if KURZ_F.fullmatch(wort) or (wort.startswith("+") and len(wort) > 1):
        return True
    lang = wort.split("=", 1)[0]
    # git nimmt eindeutige Abkürzungen langer Optionen an (--forc, --mirr).
    return lang.startswith("--") and len(lang) >= 4 and any(o.startswith(lang) for o in LANG_FORCE)


def _ist_force_push(woerter: list[str]) -> bool:
    """Streng ausgelegt: git an beliebiger Stelle (auch hinter sudo, env, timeout), push an beliebiger Stelle danach,
    dann ein Force-Zeichen. Ein Befehl, dessen Name erst zur Laufzeit feststeht ($g, $(...)), zählt als git."""
    anfang = 0 if woerter[0].startswith("$") else next((i for i, w in enumerate(woerter) if _name(w) == "git"), None)
    if anfang is None:
        return False
    rest = woerter[anfang + 1:]
    return "push" in rest and any(_ist_force(w) for w in rest[rest.index("push") + 1:])


def force_push(aufruf: dict) -> bool:
    """Wahr bei einem git push, der die Historie der Gegenstelle überschreiben kann (Grenze in PRUEFUNGEN)."""
    return _trifft_einen(aufruf, UNZERLEGBAR, _ist_force_push)


# --- Gemeinsame Helfer der Prüfungen aus der früheren Sperrliste (q62.18) ------------------------

# Programme, die einen anderen Befehl starten; ihre Optionen und Werte stehen vor dem eigentlichen Befehl.
STARTER = {"sudo", "doas", "env", "nice", "nohup", "timeout", "command", "exec", "time", "stdbuf", "ionice",
           "chroot", "setsid"}
# Optionen mit Wert im nächsten Wort, je Starter (alle anderen Optionen stehen allein, etwa sudo -n, -E).
STARTER_WERT = {"sudo": {"-u", "-g", "-h", "-p", "-C", "-D", "-R", "-r", "-t", "-T", "-U"}, "doas": {"-u", "-C"},
                "nice": {"-n"}, "ionice": {"-c", "-n", "-p"}, "env": {"-u", "-C"}, "timeout": {"-s", "-k"},
                "stdbuf": {"-i", "-o", "-e"}}
UMLEITUNG_AUS = re.compile(r"(?:^|[^<])&?>>?\|?\s*([\"']?)([^\s;&|()'\"<>]+)\1")
UMLEITUNG_EIN = re.compile(r"(?:^|[^<])<(?![<(])\s*([\"']?)([^\s;&|()'\"<>]+)\1")


def _name(wort: str) -> str:
    return os.path.basename(wort)


def _programm(woerter: list[str]) -> tuple[str, list[str]]:
    """Das Programm eines einfachen Befehls hinter Startern wie sudo, env, timeout, und seine Wörter
    danach. Werte der Starter-Optionen (`sudo -u bot`) gehören nicht dazu."""
    i, starter = 0, ""
    while i < len(woerter):
        wort, name = woerter[i], _name(woerter[i])
        if name in STARTER:
            i, starter = i + 1, name
        elif ZUWEISUNG.match(wort) or wort.isdigit() or re.fullmatch(r"\d+[smhd]", wort):
            i += 1
        elif wort.startswith("-") and starter:
            i += 2 if wort in STARTER_WERT.get(starter, set()) else 1
        else:
            return name, woerter[i + 1:]
    return "", []


def _trifft_einen(aufruf: dict, unzerlegbar: re.Pattern, trifft: Callable[[list[str]], bool]) -> bool:
    """Trifft `trifft` einen einfachen Befehl eines Bash-Aufrufs (echo und Co. ausgenommen)? Text, den der Hook nicht
    zerlegen kann, zählt als Treffer, wenn `unzerlegbar` den Rohtext trifft."""
    if aufruf.get("werkzeug") != "Bash":
        return False
    befehl = aufruf.get("befehl") or ""
    return any(bool(unzerlegbar.search(befehl)) if w is None else _name(w[0]) not in HARMLOS and trifft(w)
               for w in _befehle(befehl))


def _git_unterbefehl(woerter: list[str]) -> tuple[str, list[str], list[str]] | None:
    """(Unterbefehl, Wörter danach, globale Optionen davor) eines git-Aufrufs an beliebiger Stelle; ein
    Befehl, dessen Name erst zur Laufzeit feststeht ($g, $(...)), zählt als git."""
    anfang = 0 if woerter[0].startswith("$") else next((i for i, w in enumerate(woerter) if _name(w) == "git"), None)
    if anfang is None:
        return None
    optionen, i = [], anfang + 1
    while i < len(woerter) and woerter[i].startswith("-"):
        wort = woerter[i]
        optionen.append(wort)
        if wort in ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--super-prefix"):
            if i + 1 < len(woerter):
                optionen.append(woerter[i + 1])
            i += 1
        i += 1
    if i >= len(woerter):
        return "", [], optionen
    return woerter[i], woerter[i + 1:], optionen


# --- rekursives Löschen ---------------------------------------------------------------------------


def _rm_rekursiv(argumente: list[str]) -> bool:
    for wort in argumente:
        if wort == "--":
            return False
        if wort.startswith("--"):
            lang = wort.split("=", 1)[0]
            if len(lang) >= 3 and "--recursive".startswith(lang):
                return True
        elif wort.startswith("-") and ("r" in wort or "R" in wort):
            return True
    return False


def recursive_rm(aufruf: dict) -> bool:
    """Wahr bei rm mit -r, -R oder --recursive, auch in kombinierten Kurzoptionen, hinter den Dateien
    und hinter find -exec, xargs oder sudo. `git rm` löscht aus Git, nicht unwiderruflich, und bleibt frei."""
    return _trifft_einen(aufruf, re.compile(r"\brm\b[^\n]*\s-[A-Za-z]*[rR]"), lambda woerter: any(
        _name(w) == "rm" and not any(_name(g) == "git" for g in woerter[:i]) and _rm_rekursiv(woerter[i + 1:])
        for i, w in enumerate(woerter)))


# --- Commit ohne Hooks -------------------------------------------------------------------------------

COMMIT_WERT_KURZ = set("mFCct")  # Kurzoptionen von git commit mit Wert: der Rest des Wortes oder das nächste
COMMIT_WERT_ANGEHAENGT = set("Su")  # optionaler Wert, nur angehängt
COMMIT_WERT_LANG = ("--message", "--file", "--reuse-message", "--reedit-message", "--fixup", "--squash",
                    "--template", "--author", "--date", "--cleanup", "--trailer", "--pathspec-from-file")


def _ohne_hooks(argumente: list[str]) -> bool:
    i = 0
    while i < len(argumente):
        wort = argumente[i]
        if wort == "--":
            return False
        if wort.startswith("--"):
            lang = wort.split("=", 1)[0]
            # git nimmt eindeutige Abkürzungen an; --no-v ist schon gesperrt (streng ausgelegt).
            if len(lang) >= 6 and "--no-verify".startswith(lang):
                return True
            if "=" not in wort and len(lang) >= 4 and any(o.startswith(lang) for o in COMMIT_WERT_LANG):
                i += 1
        elif wort.startswith("-") and len(wort) > 1:
            for nr, zeichen in enumerate(wort[1:], 1):
                if zeichen == "n":
                    return True
                if zeichen in COMMIT_WERT_ANGEHAENGT:
                    break
                if zeichen in COMMIT_WERT_KURZ:
                    if nr == len(wort) - 1:
                        i += 1  # Wert im nächsten Wort
                    break
        i += 1
    return False


def commit_no_verify(aufruf: dict) -> bool:
    """Wahr bei git commit mit -n oder --no-verify, auch in kombinierten Kurzoptionen (-an, -anm);
    Werte von -m, -F und Co. zählen nicht (`git commit -m -n` bleibt frei)."""
    return _trifft_einen(aufruf, re.compile(r"\bcommit\b[^\n]*(\s-[A-Za-z]*n|--no-v)"), lambda woerter: bool(
        (git := _git_unterbefehl(woerter)) and git[0] == "commit" and _ohne_hooks(git[1])))


# --- core.hooksPath umbiegen -------------------------------------------------------------------------

HOOKSPATH = "core.hookspath"
GIT_UMGEBUNG = re.compile(r"(?<![\w=])GIT_CONFIG_(?:KEY_\d+|PARAMETERS)=\S*core\.hookspath", re.IGNORECASE)
CONFIG_SCHREIBT = {"--unset", "--unset-all", "--replace-all", "--add", "set", "unset"}
CONFIG_ABSCHNITT = {"--remove-section", "--rename-section", "remove-section", "rename-section"}
CONFIG_EDITOR = {"--edit", "-e", "edit"}  # öffnet die Datei im Editor: jeder Schlüssel änderbar
CONFIG_WERT = {"--default", "--type", "--comment", "--file", "-f", "--blob", "--value"}  # Option mit Wert


def _geschuetzt(schluessel: str) -> bool:
    """core.hooksPath und die Schlüssel, die eine weitere Konfigurationsdatei einbinden (und darüber
    core.hooksPath setzen können)."""
    schluessel = schluessel.lower().split("=", 1)[0]
    return schluessel in (HOOKSPATH, "include.path") or schluessel.startswith("includeif.")


def _setzt_hookspath(optionen: list[str]) -> bool:
    """Setzt eine globale Option von git (-c, --config-env) einen geschützten Schlüssel?"""
    for i, wort in enumerate(optionen):
        if wort in ("-c", "--config-env"):
            wert = optionen[i + 1] if i + 1 < len(optionen) else ""
        elif wort.startswith("--config-env="):
            wert = wort.split("=", 1)[1]
        elif wort.startswith("-c"):
            wert = wort[2:]
        else:
            continue
        if _geschuetzt(wert):
            return True
    return False


def _config_schreibt(rest: list[str]) -> bool:
    """Schreibt `git config <rest>` einen geschützten Schlüssel (Wert dahinter, --unset, set) oder öffnet
    es den Editor? Werte von Optionen wie --default zählen nicht als Wert des Schlüssels."""
    klein = [w.lower() for w in rest]
    if CONFIG_EDITOR & set(klein):
        return True
    if CONFIG_ABSCHNITT & set(klein) and "core" in klein:
        return True
    stelle = next((i for i, w in enumerate(klein) if _geschuetzt(w)), None)
    if stelle is None:
        return False
    if CONFIG_SCHREIBT & set(klein):
        return True
    danach, i = klein[stelle + 1:], 0
    while i < len(danach):
        if danach[i] in CONFIG_WERT:
            i += 2
            continue
        if not danach[i].startswith("-"):
            return True
        i += 1
    return False


def hooks_path(aufruf: dict) -> bool:
    """Wahr, wenn ein Befehl core.hooksPath setzt, löscht oder für einen Aufruf umbiegt (git -c,
    --config-env, git config mit Wert, --unset, den Abschnitt core entfernen, GIT_CONFIG_KEY_<n>), eine
    weitere Konfigurationsdatei einbindet (include.path, includeIf) oder git config im Editor öffnet.
    Lesen (`git config --get core.hooksPath`) bleibt frei."""
    if aufruf.get("werkzeug") == "Bash" and GIT_UMGEBUNG.search(aufruf.get("befehl") or ""):
        return True
    return _trifft_einen(aufruf, re.compile(r"core\.hookspath|include(if)?\.|config\b.*--edit", re.IGNORECASE),
                         lambda woerter: bool((git := _git_unterbefehl(woerter)) and (
                             _setzt_hookspath(git[2]) or (git[0] == "config" and _config_schreibt(git[1])))))


# --- Docker-Volumes löschen --------------------------------------------------------------------------

DOCKER = {"docker", "podman"}
COMPOSE = {"docker-compose", "podman-compose"}


def _nach(liste: list[str], wort: str) -> list[str] | None:
    return liste[liste.index(wort) + 1:] if wort in liste else None


def _mit_volumes(argumente: list[str]) -> bool:
    return any(w == "--volumes" or (w.startswith("--volumes=") and not w.endswith("=false"))
               or re.fullmatch(r"-[A-Za-z]*v[A-Za-z]*", w) for w in argumente)


def docker_volumes(aufruf: dict) -> bool:
    """Wahr bei docker volume rm/remove/prune, docker system prune --volumes, compose down mit -v oder
    --volumes und beim Löschen von Containern samt ihrer Volumes (docker rm -v, compose rm -v); auch
    docker-compose und podman."""
    return _trifft_einen(aufruf, re.compile(r"\bvolume\b|--volumes|\bdown\b[^\n]*\s-v"), _loescht_volumes)


def _loescht_volumes(woerter: list[str]) -> bool:
    start = next((i for i, w in enumerate(woerter) if _name(w) in DOCKER | COMPOSE), None)
    if start is None:
        return False
    rest = woerter[start + 1:]
    stellen = [w for w in rest if not w.startswith("-")]
    nach_volume, nach_system = _nach(stellen, "volume"), _nach(stellen, "system")
    compose = _name(woerter[start]) in COMPOSE or "compose" in stellen
    return bool(nach_volume and nach_volume[0] in ("rm", "remove", "prune")) or bool(
        nach_system and nach_system[0] == "prune" and _mit_volumes(rest)) or any(
        compose and u in rest and _mit_volumes(rest[rest.index(u) + 1:]) for u in ("down", "rm")) or (
        (stellen[:1] == ["rm"] or stellen[:2] == ["container", "rm"]) and _mit_volumes(rest))


KLAMMERN = re.compile(r"\{[^{}]*(?:,|\.\.)[^{}]*\}")  # {a,b} und {1..3} erweitert die Shell, {} nicht


def _passt(teil: str, name: str) -> bool:
    """Kann ein Pfadteil zur Laufzeit `name` sein? Gleich, als Muster (*, ?, [...]) oder mit Klammern, die die Shell
    erweitert ({a,b}, {1..3}). `{}` allein ist keine Erweiterung: Dort setzt find seinen Fund ein."""
    if teil == name:
        return True
    muster = KLAMMERN.sub("*", teil)
    return bool(re.search(r"[*?\[]", muster)) and fnmatch.fnmatchcase(name, muster)


# --- geschützte Dateien lesen: gesperrt, frei oder unklar (ADR 0018) --------------------------------

# Programme, die keinen Inhalt lesen; jedes andere liest, auch ein unbekanntes. mv, cp, ln und cd lesen: Sie bringen
# Inhalt an einen offenen Ort (cd ohne den Test auf übergeordnete Ordner).
LIEST_NICHT = frozenset({"rm", "rmdir", "mkdir", "ls", "stat", "chmod", "chown", "touch", "test", "[", "du", "pwd",
                         "echo", "printf", "true", ":"})
SSH_PROGRAMME = frozenset({"ssh", "ssh-add", "ssh-keygen", "ssh-copy-id", "ssh-keyscan", "sftp"})  # benutzen den Schlüssel
FIND_MUSTER = {"-name", "-iname", "-path", "-ipath", "-wholename", "-iwholename", "-regex", "-iregex", "-lname",
               "-ilname"}
FIND_AUSFUEHREN = {"-exec", "-execdir", "-ok", "-okdir"}
XARGS_WERT = {"-a", "-d", "-E", "-I", "-L", "-n", "-P", "-s", "--arg-file", "--delimiter", "--max-args", "--max-procs",
              "--max-chars", "--process-slot-var"}  # Wert im nächsten Wort; --eof, --replace, --max-lines nur mit =
VARIABEL = re.compile(r"\$[\w{(@*#?!$\\'\"-]|`")  # Variable, Befehlsausgabe, $'…': der Wert steht erst beim Ausführen fest
RANG = {FREI: 0, UNKLAR: 1, GESPERRT: 2}  # das schlimmste Urteil gilt


# Was geschützt ist: `geheim` (Pfad -> liegt im Ordner?), `frei` (Programme, die den Pfad nennen dürfen), `roh` (der Ordner
# im Rohtext, für Text, den der Hook nicht zerlegen kann), `name` (darf kein Suchmuster von find treffen), `probe` (ein
# geschützter Pfad für -regex), `config` (zählt ~/.config als übergeordneter Ordner?).
_Art = collections.namedtuple("_Art", "geheim frei roh name probe config")


def _oberordner(wort: str, config: bool) -> bool:
    """Liegt der geschützte Ordner unter diesem Wort, auch als Muster: /, /home, /root, /Users, ein Heimordner, beim
    Gateway auch dessen .config, oder ein Pfad über ..? Wer so einen Ordner ganz liest (grep -r x ~), liest ihn mit."""
    heim, pfad = os.path.expanduser("~").rstrip("/"), os.path.normpath(os.path.expanduser(wort))
    pfad = "/home/ich" + pfad[len(heim):] if heim and (pfad == heim or pfad.startswith(heim + "/")) else pfad  # HOME=/srv/x
    teile = KLAMMERN.sub("*", pfad).strip("/").split("/") if pfad.startswith("/") else []
    if teile and config and _passt(teile[-1], ".config"):
        teile = teile[:-1] or [""]
    oben = lambda teil, namen: any(fnmatch.fnmatchcase(n, teil) for n in namen)  # noqa: E731
    return len(teile) == 1 and (teile[0] == "" or oben(teile[0], ("home", "root", "Users"))) or (
        len(teile) == 2 and oben(teile[0], ("home", "Users"))) or pfad.split("/")[0] == ".."


def _muster_zeigt(art: _Art, test: str, wert: str) -> bool:
    """Zeigt ein Suchmuster von find auf den geschützten Ordner? Ein Teil, der nur aus * besteht, zählt nicht."""
    if art.roh.search(wert):
        return True
    if test in ("-regex", "-iregex"):
        try:
            return bool(re.fullmatch(wert, art.probe, re.IGNORECASE if test == "-iregex" else 0))
        except re.error:
            return False
    return any(_passt(teil, art.name) and re.search(r"[^*?\[\]]", teil) for teil in wert.split("/"))


def _find(rest: list[str], art: _Art) -> str:
    """find listet nur Namen. Gesperrt, wenn ein Suchmuster auf den Ordner zeigt (außer hinter -not oder !): Die Liste
    kann später gelesen werden. Unklar, wenn ein lesendes Programm hinter -exec Funde ab ~, / oder einer Variable bekommt."""
    if any(i and rest[i - 1] in FIND_MUSTER and not (i > 1 and rest[i - 2] in ("-not", "!"))
           and _muster_zeigt(art, rest[i - 1], w) for i, w in enumerate(rest)):
        return GESPERRT
    i = 0
    while i < len(rest) and (rest[i] in ("-H", "-L", "-P", "-D") or rest[i].startswith("-O")):
        i += 2 if rest[i] == "-D" else 1
    start = list(itertools.takewhile(lambda w: not w.startswith(("-", "(", "!")), rest[i:]))
    breit = rest[i:i + 1] == ["("] or "-files0-from" in rest or any(
        VARIABEL.search(s) or _oberordner(s, art.config) for s in start)
    urteile = []
    for innen in (list(itertools.takewhile(lambda x: x not in (";", "+"), rest[i + 1:]))
                  for i, w in enumerate(rest) if w in FIND_AUSFUEHREN):
        if innen and _programm(innen)[0] not in art.frei:
            urteile += [UNKLAR if breit else FREI, _befehl_urteil(innen, art)]
    return max(urteile, key=RANG.__getitem__, default=FREI)  # das schlimmste Urteil


def _xargs_programm(rest: list[str], art: _Art) -> bool:
    """Liest das Programm hinter xargs? Ohne Programm ruft xargs echo auf."""
    i = 0
    while i < len(rest) and rest[i].startswith("-"):
        i += 2 if rest[i] in XARGS_WERT else 1
    return i < len(rest) and _programm(rest[i:])[0] not in art.frei


def _befehl_urteil(woerter: list[str], art: _Art) -> str:
    programm, rest = _programm(woerter)
    if programm in art.frei:
        return FREI
    # Alle Wörter, nicht nur die hinter dem Programm: Erkennt _programm es falsch, sperrt der Pfad trotzdem. Suchmuster
    # von find prüft _find.
    if any(art.geheim(w) for i, w in enumerate(woerter) if (not w.startswith("-") or "/" in w)
           and not (programm == "find" and i and woerter[i - 1] in FIND_MUSTER)):
        return GESPERRT
    if programm == "find":
        return _find(rest, art)
    if programm == "xargs" or programm in ("for", "select", "case"):  # ein Schleifenkopf nennt nur Werte
        return UNKLAR if programm == "xargs" and _xargs_programm(rest, art) else FREI
    if any(VARIABEL.search(w) for w in woerter):
        return UNKLAR
    ziele = _schreibziele("cp", rest) if programm in SCHREIBER_ZIEL | {"mv"} else []  # Ziel wird geschrieben (q62.33)
    ziel = {max(i for i, w in enumerate(rest) if w == z) for z in ziele if z in rest}  # letzte Stelle: die Quelle zählt
    if programm != "cd" and any(_oberordner(w, art.config) for i, w in enumerate(rest) if w[:1] != "-" and i not in ziel):
        return UNKLAR
    return FREI


def _liest_geheim(aufruf: dict, art: _Art) -> str:
    """Urteil über einen Aufruf des Lesewerkzeugs oder der Shell: GESPERRT, FREI oder UNKLAR."""
    if aufruf.get("werkzeug") != "Bash":
        return GESPERRT if aufruf.get("werkzeug") == "Read" and art.geheim(aufruf.get("pfad") or "") else FREI
    befehl = aufruf.get("befehl") or ""
    urteile = [GESPERRT if art.geheim(z) else UNKLAR if VARIABEL.search(z) else FREI
               for z in (m.group(2) for m in UMLEITUNG_EIN.finditer(befehl))]
    for woerter in _befehle(befehl):
        if woerter is not None:
            urteile.append(_befehl_urteil(woerter, art))
        elif art.roh.search(befehl):
            urteile.append(GESPERRT)
        elif _woerter(EINGEBETTET.sub(ERSATZ, _fortgesetzt(befehl))) is None:
            urteile.append(UNKLAR)  # Den ganzen Text kann der Hook nicht zerlegen.
    return max(urteile, key=RANG.__getitem__, default=FREI)  # das schlimmste Urteil


def _ssh_geheim(pfad: str) -> bool:
    """Liegt der Pfad in einem Ordner .ssh (oder ist er es)? Öffentliche Schlüssel (*.pub) bleiben frei."""
    teile = os.path.normpath(os.path.expanduser(pfad.strip("'\""))).split("/")
    ssh = [i for i, t in enumerate(teile) if _passt(t, ".ssh")]
    return bool(ssh) and not (ssh[-1] < len(teile) - 1 and teile[-1].endswith(".pub"))


SSH = _Art(_ssh_geheim, LIEST_NICHT | SSH_PROGRAMME, re.compile(r"\.ssh\b"), ".ssh", "/home/team/.ssh/id_ed25519", False)


def ssh_read(aufruf: dict) -> str:
    """Liest das Lesewerkzeug oder ein Shell-Befehl eine Datei unter .ssh (private Schlüssel, config, known_hosts)?
    ssh, ssh-keygen und ssh-add dürfen Schlüssel benutzen; *.pub bleibt lesbar."""
    return _liest_geheim(aufruf, SSH)


def _gateway_geheim(pfad: str) -> bool:
    """Liegt der Pfad im Ordner des Gateway-Schlüssels (.config/ki-gateway, auch als Muster wie ~/.config/ki-* oder
    mit Klammern), oder ist er es? Vor ki-gateway darf statt .config eine Variable stehen ($XDG_CONFIG_HOME)."""
    teile = os.path.normpath(os.path.expanduser(pfad.strip("'\"").translate(OFFEN))).split("/")
    return any(_passt(teil, "ki-gateway") and i > 0 and (_passt(teile[i - 1], ".config") or VARIABEL.search(teile[i - 1]))
               for i, teil in enumerate(teile))


GATEWAY = _Art(_gateway_geheim, LIEST_NICHT, re.compile(r"ki-gateway"), "ki-gateway", "/h/.config/ki-gateway/k", True)


def gateway_key_read(aufruf: dict) -> str:
    """Liest das Lesewerkzeug oder ein Shell-Befehl den Schlüssel des Firmen-Gateways unter ~/.config/ki-gateway?
    apiKeyHelper (Claude Code), der auth-Befehl (Codex) und {file:...} (OpenCode) lesen ihn ohne Werkzeugaufruf."""
    return _liest_geheim(aufruf, GATEWAY)


# --- verwaltete Ordner ändern ----------------------------------------------------------------------

VERWALTET = ("/etc/claude-code", "/etc/codex", "/etc/opencode", "/etc/git-hooks",
             "/library/application support/claudecode")
SCHREIBER_ALLE = {"rm", "mv", "tee", "touch", "truncate", "chmod", "chown", "chgrp", "unlink", "mkdir", "rmdir",
                  "shred", "setfacl", "chattr", "patch"}
IN_PLACE = re.compile(r"-[A-Za-z]*i\S*|--in-place\S*")  # sed -i, perl -pi: ändern die Datei selbst
SCHREIBER_ZIEL = {"cp", "install", "ln", "rsync"}  # schreiben nur ins letzte Wort (oder -t <ordner>)
PATCH_KOPF = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+)$", re.MULTILINE)


def _verwaltet(pfad: str) -> bool:
    ziel = re.sub(r"^/+", "/", os.path.normpath(os.path.expanduser(pfad.strip("'\""))).lower())
    return any(ziel == o or ziel.startswith(o + "/") for o in VERWALTET)


def _schreibziele(programm: str, rest: list[str]) -> list[str]:
    operanden = [w for w in rest if not w.startswith("-")]
    if programm in SCHREIBER_ALLE:
        return operanden
    if programm in ("sed", "perl"):
        return operanden if any(IN_PLACE.fullmatch(w) for w in rest) else []
    if programm == "tar":  # entpackt in den Ordner hinter -C
        return [rest[i + 1] for i, w in enumerate(rest[:-1]) if w in ("-C", "--directory")] + [
            w.split("=", 1)[1] for w in rest if w.startswith("--directory=")]
    if programm == "dd":
        return [w[3:] for w in rest if w.startswith("of=")]
    if programm in SCHREIBER_ZIEL:
        ziel = [rest[i + 1] for i, w in enumerate(rest[:-1]) if w in ("-t", "--target-directory")]
        ziel += [w.split("=", 1)[1] for w in rest if w.startswith("--target-directory=")]
        return ziel or operanden[-1:]
    return []


def managed_config_write(aufruf: dict) -> bool:
    """Wahr, wenn ein Aufruf eine Datei der verwalteten Ordner (/etc/claude-code, /etc/codex,
    /etc/opencode, /etc/git-hooks, unter macOS /Library/Application Support/ClaudeCode) anlegt, ändert,
    verschiebt oder löscht: Schreibwerkzeuge, apply_patch von Codex, Shell mit Umleitung oder einem
    schreibenden Programm. Lesen bleibt frei."""
    werkzeug = aufruf.get("werkzeug")
    if werkzeug in ("Edit", "Write"):
        return _verwaltet(aufruf.get("pfad") or "")
    if werkzeug == "Patch":
        return any(_verwaltet(m.group(1).strip()) for m in PATCH_KOPF.finditer(aufruf.get("patch") or ""))
    if werkzeug != "Bash":
        return False
    befehl = aufruf.get("befehl") or ""
    if any(_verwaltet(m.group(2)) for m in UMLEITUNG_AUS.finditer(befehl)):
        return True
    return _trifft_einen(aufruf, re.compile(r"/etc/(claude-code|codex|opencode|git-hooks)", re.IGNORECASE), _schreibt_verwaltet)


def _schreibt_verwaltet(woerter: list[str]) -> bool:
    # Jedes schreibende Programm im Befehl, auch wenn _programm ein anderes Wort für das Programm hält.
    stellen = [_programm(woerter)] + [(_name(w), woerter[j + 1:]) for j, w in enumerate(woerter)
                                      if _name(w) in SCHREIBER_ALLE | SCHREIBER_ZIEL | {"sed", "perl", "tar", "dd"}]
    return any(_verwaltet(z) for name, argumente in stellen for z in _schreibziele(name, argumente))


# --- Prod-Deploy mit den Befehlen der Firma (q62.31) ------------------------------------------------


def _geteilt(woerter: list[str]) -> list[str]:
    return [t for w in woerter for t in (w.split("=", 1) if w.startswith("-") and "=" in w else [w])]  # --opt=wert


def _passt_deploy(muster: list[str], woerter: list[str]) -> bool:
    """Eine Option mit Wert im Muster (`--context prod`) muss mit diesem Wert stehen, eine Option allein irgendwo; die
    Wörter ohne Bindestrich kommen in der Reihenfolge des Musters, andere dürfen dazwischen stehen."""
    reihe, i = [], 0
    while i < len(muster):
        if not muster[i].startswith("-"):
            reihe, i = reihe + [muster[i]], i + 1
        elif i + 1 < len(muster) and not muster[i + 1].startswith("-"):
            if not any(woerter[j:j + 2] == muster[i:i + 2] for j in range(len(woerter))):
                return False
            i += 2
        elif muster[i] not in woerter:
            return False
        else:
            i += 1
    rest = iter(w for w in woerter if not w.startswith("-"))
    return all(w in rest for w in reihe)


def _deploy_programme(woerter: list[str]):
    """(Programm, Wörter danach) eines Befehls hinter sudo, env, timeout und der Befehle, die xargs oder find -exec startet."""
    name, rest = _programm(woerter)
    yield name, rest
    i = 0
    while name == "xargs" and i < len(rest) and rest[i].startswith("-"):
        i += 2 if rest[i] in XARGS_WERT else 1
    for j, w in enumerate(rest):
        if (name == "xargs" and j == i) or (name == "find" and w in FIND_AUSFUEHREN):
            yield from _deploy_programme(list(itertools.takewhile(lambda x: x not in (";", "+"), rest[j + (name == "find"):])))


def prod_deploy(aufruf: dict, befehle: list[str]) -> bool:
    """Wahr bei einem Befehl, den die Firma an der Regel als Prod-Deploy einträgt (`befehle`): gleiches Programm, und die
    übrigen Wörter passen (_passt_deploy). Auch in sh -c, hinter sudo, xargs und find -exec."""
    zerlegt = [einfache_woerter(b) if isinstance(b, str) else None for b in befehle] if isinstance(befehle, list) else []
    if not zerlegt or None in zerlegt:
        raise ValueError("prod-deploy braucht befehle")
    # Das Programm als eigenes Wort, auch hinter einem Pfad; `.ssh/` oder `terraform.tfvars` sind kein Programm.
    roh = re.compile("|".join(rf"(?<![\w.-]){re.escape(_name(b[0]))}(?![\w./-])" for b in zerlegt))
    return _trifft_einen(aufruf, roh, lambda woerter: any(name == _name(b[0]) and _passt_deploy(_geteilt(b[1:]), _geteilt(rest))
                                                          for name, rest in _deploy_programme(woerter) for b in zerlegt))


# Bibliothek der Prüfungen: Name in rules.yaml (Feld `pruefung`) -> `pruefe` (Aufruf -> True/False oder ein Urteil),
# `werkzeuge`, auf die der Hook lauschen muss (neutral; `Patch` ist apply_patch von Codex), `grenze` für den Regeltext
# (was die Prüfung nicht sieht) und `unklar: True`, wenn sie UNKLAR melden kann (dann braucht jede Regel `ohne_person`).
# `sandbox_ordner`: der Ordner, den in der Stufe streng die Sandbox für jeden Shell-Befehl sperrt (q62.30); dort ist UNKLAR
# frei, wenn der Adapter sagt, dass der Befehl sicher in der Sandbox läuft.
# `befehle: True`: Die Prüfung bekommt die Befehle, die die Firma an der Regel einträgt (Feld `befehle`).
PRUEFUNGEN = {
    "force-push": {
        "pruefe": force_push, "werkzeuge": ["Bash"],
        "grenze": "Werte aus Variablen und Aliase der git-Konfiguration sieht der Hook nicht; die feste Grenze "
                  "ist der Schutz der Zweige auf dem Git-Server."},
    "recursive-rm": {
        "pruefe": recursive_rm, "werkzeuge": ["Bash"],
        "grenze": "Andere Wege zu löschen (find -delete, Skripte in Python, Werte aus Variablen) sieht der Hook "
                  "nicht; die feste Grenze sind Sicherungen und Dateirechte."},
    "commit-no-verify": {
        "pruefe": commit_no_verify, "werkzeuge": ["Bash"],
        "grenze": "Aliase der git-Konfiguration und Werte aus Variablen sieht der Hook nicht; die feste Grenze "
                  "sind dieselben Prüfungen auf dem Git-Server (CI)."},
    "hooks-path": {
        "pruefe": hooks_path, "werkzeuge": ["Bash"],
        "grenze": "Eine mit einem Editor oder Skript geänderte .git/config oder ~/.gitconfig und Aliase sieht "
                  "der Hook nicht; die feste Grenze sind dieselben Prüfungen auf dem Git-Server (CI)."},
    "docker-volumes": {
        "pruefe": docker_volumes, "werkzeuge": ["Bash"],
        "grenze": "Aufrufe über die Docker-API (Socket, Skripte) sieht der Hook nicht; die feste Grenze sind "
                  "Sicherungen der Volumes und kein Docker-Zugang für den Agenten."},
    "ssh-read": {
        "pruefe": ssh_read, "werkzeuge": ["Bash", "Read"], "unklar": True, "sandbox_ordner": "~/.ssh",
        "grenze": "Programme, die die Datei selbst öffnen oder ein Wort als Befehl ausführen (awk, watch, su -c), relative "
                  "Pfade nach cd und Programme, die Dateinamen aus einer Pipe oder Datei lesen (cpio, tar -T), sieht der "
                  "Hook nicht; die feste Grenze sind Schlüssel mit Passphrase oder im ssh-agent."},
    "gateway-key-read": {
        "pruefe": gateway_key_read, "werkzeuge": ["Bash", "Read"], "unklar": True,
        "sandbox_ordner": "~/.config/ki-gateway",
        "grenze": "Programme, die die Datei selbst öffnen oder ein Wort als Befehl ausführen (awk, watch, su -c), relative "
                  "Pfade nach cd, Programme, die Dateinamen aus einer Pipe oder Datei lesen (cpio, tar -T), und die "
                  "Suchwerkzeuge von OpenCode sieht der Hook nicht; in Codex gibt es unter dem Hook kein Netz. Die feste "
                  "Grenze ist das Gateway: Der Schlüssel gilt nur dort, trägt ein Budget und lässt sich sperren."},
    "managed-config-write": {
        "pruefe": managed_config_write, "werkzeuge": ["Bash", "Edit", "Write", "Patch"],
        "grenze": "Relative Pfade nach cd, Editoren, Skripte und Werte aus Variablen sieht der Hook nicht; die "
                  "feste Grenze sind die Dateirechte: Die Ordner gehören root und sind nur lesbar (der Selbsttest "
                  "prüft das)."},
    "prod-deploy": {
        "pruefe": prod_deploy, "werkzeuge": ["Bash"], "befehle": True,
        "grenze": "Andere Wege zum Deploy (ein Skript, make, ein Alias, Werte aus Variablen, der Knopf in der CI) und "
                  "andere Schreibweisen desselben Ziels (ssh deploy@prod statt ssh deploy prod) sieht der Hook nur, wenn sie "
                  "unter den Befehlen stehen. Die feste Grenze kann nur der Zugang zu Prod selbst sein, etwa ein Deploy "
                  "nur über die CI mit Freigabe."},
}
KEINE_REGEL = "Keine Leitplanke greift."
UNKLAR_SATZ = "Welche Datei der Befehl liest, steht erst beim Ausführen fest."
SPERREN, FREIGABE, DURCHLASSEN, PROTOKOLLIEREN = "sperren", "freigabe", "durchlassen", "protokollieren"
# Aktion der Regel -> was ein Urteil gesperrt oder unklar auslöst. Unklar heißt nie Sperre ohne Frage: Der Hook
# sieht den Pfad nicht, die Person schon (ADR 0018).
AUSGANG = {SPERREN: {GESPERRT: SPERREN, UNKLAR: FREIGABE},
           FREIGABE: {GESPERRT: FREIGABE, UNKLAR: FREIGABE},
           PROTOKOLLIEREN: {GESPERRT: PROTOKOLLIEREN, UNKLAR: PROTOKOLLIEREN}}


def urteil(name: str, aufruf: dict, regel: dict | None = None) -> str:
    """Urteil der Prüfung `name` über einen Aufruf: GESPERRT, FREI oder UNKLAR. Trägt die Prüfung `befehle: True`,
    bekommt sie die Befehle der Regel."""
    if name not in PRUEFUNGEN:
        raise ValueError(f"unbekannte Prüfung {name!r}")
    pruefe = PRUEFUNGEN[name]["pruefe"]
    wert = pruefe(aufruf, (regel or {}).get("befehle")) if PRUEFUNGEN[name].get("befehle") else pruefe(aufruf)
    if not isinstance(wert, (bool, str)) or wert not in (True, False, GESPERRT, FREI, UNKLAR):
        raise ValueError(f"Prüfung {name!r} gibt kein Urteil, sondern {wert!r}")
    return {True: GESPERRT, False: FREI}.get(wert, wert)


def einfache_woerter(befehl: str) -> list[str] | None:
    """Die Wörter eines einzelnen Befehls ohne Operator, Zuweisung, Variable, Befehlsausgabe oder Maskierung;
    None, wenn der Befehl mehr ist. So lesen ihn auch Programme, die nur den Anfang prüfen (Präfixregeln)."""
    if re.search(r"[$`\\]", befehl):
        return None
    woerter = _woerter(befehl)
    if not woerter or any(set(w) <= set(OPERATOR) for w in woerter) or ZUWEISUNG.match(woerter[0]):
        return None
    return woerter


def entscheide(aufruf: dict, regeln: list[dict], person: bool | Callable[[list[dict]], bool] = False,
               sandbox: bool = False) -> dict:
    """Prüft einen Aufruf gegen die Hook-Regeln aus regeln.json.

    Ergebnis: {"entscheidung": SPERREN | FREIGABE | DURCHLASSEN, "meldung": str, "treffer": [{"regel", "aktion"}]},
    bei FREIGABE dazu "ohne_person" (der Weg ohne Frage, falls der Agent die Frage selbst ablehnt). Jeder Treffer mit
    Aktion FREIGABE trägt "gefragt" (bool), auch neben einer Sperre (q62.40).
    Eine Sperre geht vor der Freigabe, die Freigabe vor dem Protokoll. `person` sagt, ob jemand Ja sagen kann (der
    Adapter weiß es; als Funktion bekommt es die Regeln, die fragen wollen). Ohne Angabe ist niemand da, und ohne
    Person wird die Freigabe zur Sperre mit `ohne_person`. Die Meldung ist nie leer.
    `sandbox`: Der Aufruf läuft sicher in einer Sandbox, die die Ordner aus `sandbox_ordner` sperrt (Stufe streng). Dann
    ist ein unklarer Shell-Befehl für diese Prüfungen frei; das Lesewerkzeug läuft nie in der Sandbox."""
    treffer = []
    for regel in regeln:
        befund = urteil(regel["pruefung"], aufruf, regel)
        if befund == UNKLAR and in_sandbox(regel, aufruf, sandbox):
            befund = FREI
        if befund != FREI:
            meldung = f"{regel['meldung']} {UNKLAR_SATZ}" if befund == UNKLAR else regel["meldung"]
            treffer.append({**regel, "meldung": meldung, "aktion": AUSGANG[regel["aktion"]][befund]})
    sperren = [t for t in treffer if t["aktion"] == SPERREN]
    fragen = [t for t in treffer if t["aktion"] == FREIGABE]
    if sperren:
        entscheidung, meldung = SPERREN, " ".join(t["meldung"] for t in sperren)
    elif fragen and (person(fragen) if callable(person) else person):
        entscheidung, meldung = FREIGABE, " ".join(t["meldung"] for t in fragen)
        ohne_person = " ".join(t["ohne_person"] for t in fragen if t.get("ohne_person"))
    elif fragen:
        entscheidung = SPERREN
        meldung = " ".join(f"{t['meldung']} {t.get('ohne_person') or ''}".strip() for t in fragen)
    else:
        entscheidung, meldung = DURCHLASSEN, " ".join(t["meldung"] for t in treffer) or KEINE_REGEL
    for t in fragen:  # gefragt wird nur ohne Sperre und mit Person; jede Freigabe sagt, ob
        t["gefragt"] = entscheidung == FREIGABE
    return {"entscheidung": entscheidung, "meldung": meldung,
            **({"ohne_person": ohne_person} if entscheidung == FREIGABE else {}),
            "treffer": [{k: t[k] for k in ("regel", "aktion", "gefragt") if k in t} for t in
                        ({**t, "regel": t["id"]} for t in treffer)]}


def in_sandbox(regel: dict, aufruf: dict, sandbox: bool) -> bool:
    """Sperrt die Sandbox, was die Prüfung der Regel schützt, für diesen Aufruf?"""
    return sandbox and aufruf.get("werkzeug") == "Bash" and bool(PRUEFUNGEN[regel["pruefung"]].get("sandbox_ordner"))


def laufe(agent: str, aufruf: dict, regeln_pfad: Path,
          person: bool | Callable[[list[dict]], bool] = False, sandbox: bool | Callable[[], bool] = False) -> dict:
    """Was jeder Adapter tut, nachdem er übersetzt hat: regeln.json lesen, entscheiden, protokollieren.
    Die Sandbox zählt nur, wenn regeln.json den Agenten unter `sandbox` nennt (Stufe streng) und der Adapter sie für
    sicher hält (`sandbox`, als Funktion erst gefragt, wenn sie zählt). Wirft bei jedem Fehler; der Adapter wandelt
    das in eine Sperre."""
    stand = json.loads(Path(regeln_pfad).read_text(encoding="utf-8"))
    sicher = agent in stand.get("sandbox", []) and (sandbox() if callable(sandbox) else sandbox)
    ergebnis = entscheide(aufruf, stand["regeln"], person, sicher)
    protokolliere(stand["protokoll"], agent, aufruf, ergebnis)
    return ergebnis


def protokolliere(pfad: str, agent: str, aufruf: dict, ergebnis: dict) -> None:
    """Schreibt je Treffer eine Zeile JSON: wer, wann, welche Regel, welches Werkzeug, bei einer Freigabe, ob
    gefragt wurde. Nie den Inhalt des Aufrufs (Befehl, Pfad). Ein Fehler beim Schreiben ändert die Entscheidung
    nicht."""
    if not ergebnis["treffer"]:
        return
    try:
        ziel = Path(os.path.expanduser(pfad))
        ziel.parent.mkdir(parents=True, exist_ok=True)
        zeit = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        # Der Selbsttest (selbsttest.py) setzt die Marke; sie ändert nur den Eintrag, nie die Entscheidung.
        marke = {"selbsttest": True} if os.environ.get("LEITPLANKEN_SELBSTTEST") == "1" else {}
        with ziel.open("a", encoding="utf-8") as f:
            for t in ergebnis["treffer"]:
                f.write(json.dumps({
                    "zeit": zeit, "wer": getpass.getuser(), "agent": agent,
                    "regel": t["regel"], "aktion": t["aktion"], "werkzeug": aufruf.get("werkzeug"),
                    **({"gefragt": t["gefragt"]} if "gefragt" in t else {}), **marke,
                }, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001 - das Protokoll darf die Entscheidung nicht kippen
        pass
