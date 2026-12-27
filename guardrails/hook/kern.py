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
import fnmatch
import getpass
import json
import os
import re
import shlex
from pathlib import Path
from typing import Callable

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
UNZERLEGBAR = re.compile(r"\bgit\b.*\bpush\b.*(--f|--mi|\s-[A-Za-z]*f|\s\+\S)", re.DOTALL)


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
    if tiefe > 4:
        yield None
        return
    # Zwei Lesarten, gesperrt wird, wenn eine trifft: roh (Zeilenende trennt immer, so endet
    # auch ein Kommentar) und mit Zeilenfortsetzung wie die Shell (Escapes paarweise gelesen).
    fortgesetzt = FORTSETZUNG.sub(lambda m: "" if m.group(1) == "\n" else m.group(0), text)
    for lesart in dict.fromkeys([*text.splitlines(), fortgesetzt]):
        yield from _lesart(lesart, tiefe)


def _lesart(text: str, tiefe: int):
    for innen in EINGEBETTET.finditer(text):
        yield from _befehle(innen.group(1) or innen.group(2) or "", tiefe + 1)
    woerter = _woerter(EINGEBETTET.sub(ERSATZ, text))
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
            befehl.append(wort)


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
    """Streng ausgelegt: git an beliebiger Stelle (auch hinter sudo, env, timeout), push an
    beliebiger Stelle danach, dann ein Force-Zeichen. Ein Befehl, dessen Name erst zur Laufzeit
    feststeht ($g, $(...)), zählt als git."""
    if os.path.basename(woerter[0]) in HARMLOS:
        return False
    if woerter[0].startswith("$"):
        anfang = 0
    else:
        anfang = next((i for i, w in enumerate(woerter) if os.path.basename(w) == "git"), None)
        if anfang is None:
            return False
    rest = woerter[anfang + 1:]
    if "push" not in rest:
        return False
    return any(_ist_force(w) for w in rest[rest.index("push") + 1:])


def force_push(aufruf: dict) -> bool:
    """Wahr bei einem git push, der die Historie der Gegenstelle überschreiben kann.

    Grenzen: Werte aus Variablen (`X=--force; git push $X`) und Aliase in der git-Konfiguration
    sieht der Hook nicht. Die feste Grenze ist der Schutz der Zweige auf dem Git-Server."""
    if aufruf.get("werkzeug") != "Bash":
        return False
    befehl = aufruf.get("befehl") or ""
    for woerter in _befehle(befehl):
        if woerter is None:
            if UNZERLEGBAR.search(befehl):
                return True
            continue
        if _ist_force_push(woerter):
            return True
    return False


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


def _bash_befehle(aufruf: dict, unzerlegbar: re.Pattern | None = None):
    """Die einfachen Befehle eines Bash-Aufrufs. Unzerlegbarer Text kommt als None, außer `unzerlegbar`
    trifft den Rohtext: dann als leere Liste, die der Aufrufer wie einen Treffer behandelt."""
    befehl = aufruf.get("befehl") or ""
    for woerter in _befehle(befehl):
        if woerter is None:
            if unzerlegbar is not None and unzerlegbar.search(befehl):
                yield []
            continue
        if _name(woerter[0]) not in HARMLOS:
            yield woerter


def _git_unterbefehl(woerter: list[str]) -> tuple[str, list[str], list[str]] | None:
    """(Unterbefehl, Wörter danach, globale Optionen davor) eines git-Aufrufs an beliebiger Stelle; ein
    Befehl, dessen Name erst zur Laufzeit feststeht ($g, $(...)), zählt als git."""
    if woerter[0].startswith("$"):
        anfang = 0
    else:
        anfang = next((i for i, w in enumerate(woerter) if _name(w) == "git"), None)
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
    if aufruf.get("werkzeug") != "Bash":
        return False
    for woerter in _bash_befehle(aufruf, re.compile(r"\brm\b[^\n]*\s-[A-Za-z]*[rR]")):
        if not woerter:
            return True
        if any(_name(w) == "rm" and not any(_name(g) == "git" for g in woerter[:i]) and _rm_rekursiv(woerter[i + 1:])
               for i, w in enumerate(woerter)):
            return True
    return False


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
    if aufruf.get("werkzeug") != "Bash":
        return False
    for woerter in _bash_befehle(aufruf, re.compile(r"\bcommit\b[^\n]*(\s-[A-Za-z]*n|--no-v)")):
        if not woerter:
            return True
        git = _git_unterbefehl(woerter)
        if git and git[0] == "commit" and _ohne_hooks(git[1]):
            return True
    return False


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
    if aufruf.get("werkzeug") != "Bash":
        return False
    if GIT_UMGEBUNG.search(aufruf.get("befehl") or ""):
        return True
    for woerter in _bash_befehle(aufruf, re.compile(r"core\.hookspath|include(if)?\.|config\b.*--edit", re.IGNORECASE)):
        if not woerter:
            return True
        git = _git_unterbefehl(woerter)
        if not git:
            continue
        unterbefehl, rest, optionen = git
        if _setzt_hookspath(optionen):
            return True
        if unterbefehl == "config" and _config_schreibt(rest):
            return True
    return False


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
    if aufruf.get("werkzeug") != "Bash":
        return False
    for woerter in _bash_befehle(aufruf, re.compile(r"\bvolume\b|--volumes|\bdown\b[^\n]*\s-v")):
        if not woerter:
            return True
        start = next((i for i, w in enumerate(woerter) if _name(w) in DOCKER | COMPOSE), None)
        if start is None:
            continue
        rest = woerter[start + 1:]
        stellen = [w for w in rest if not w.startswith("-")]
        nach_volume = _nach(stellen, "volume")
        if nach_volume and nach_volume[0] in ("rm", "remove", "prune"):
            return True
        nach_system = _nach(stellen, "system")
        if nach_system and nach_system[0] == "prune" and _mit_volumes(rest):
            return True
        compose = _name(woerter[start]) in COMPOSE or "compose" in stellen
        for unterbefehl in ("down", "rm"):
            if compose and unterbefehl in rest and _mit_volumes(rest[rest.index(unterbefehl) + 1:]):
                return True
        if (stellen[:1] == ["rm"] or stellen[:2] == ["container", "rm"]) and _mit_volumes(rest):
            return True
    return False


def _passt(teil: str, name: str) -> bool:
    """Kann ein Pfadteil zur Laufzeit `name` sein? Gleich, als Muster (*, ?, [...]), mit Klammern ({a,b}, die
    Shell erweitert sie) oder als Variable ($D, ${D}), deren Wert der Hook nicht kennt."""
    if teil == name or teil.startswith("$"):
        return True
    muster = re.sub(r"\{[^{}]*\}", "*", teil)
    return bool(re.search(r"[*?\[]", muster)) and fnmatch.fnmatchcase(name, muster)


# --- ~/.ssh lesen ----------------------------------------------------------------------------------

SSH_FREI = {"ssh", "ssh-add", "ssh-keygen", "ssh-copy-id", "ssh-keyscan", "sftp", "ls", "chmod", "chown",
            "stat", "mkdir", "test", "[", "touch"}


def _ssh_geheim(pfad: str) -> bool:
    """Liegt der Pfad in einem Ordner .ssh (oder ist er es)? Öffentliche Schlüssel (*.pub) bleiben frei."""
    teile = os.path.normpath(os.path.expanduser(pfad.strip("'\""))).split("/")
    ssh = [i for i, t in enumerate(teile) if _passt(t, ".ssh")]
    return bool(ssh) and not (ssh[-1] < len(teile) - 1 and teile[-1].endswith(".pub"))


FEST = re.compile(r"[^\s$`*?\[\]{}~'\"\\]+")  # ein Wert ohne Variable, Muster, Klammer oder Anführung
FIND_MUSTER = {"-name", "-iname", "-path", "-ipath", "-wholename", "-iwholename", "-regex", "-iregex", "-lname",
               "-ilname"}


# Wörter, mit denen ein Befehl eine Variable unsichtbar setzen kann; mit ihnen setzt der Hook keine Werte ein.
SETZT_VARIABLEN = {"eval", "source", ".", "read", "declare", "typeset", "export", "local", "let", "readonly",
                   "mapfile", "readarray", "getopts", "printf", "unset", "set", "shift"}
# Programme, die in einer Schleife stehen dürfen, deren Werte der Hook einsetzt: keines setzt Variablen der Shell.
SCHLEIFE_SICHER = {"rm", "rmdir", "ls", "cat", "mkdir", "touch", "cp", "mv", "head", "tail", "wc", "grep", "echo",
                   "test", "[", ":", "true", "stat", "chmod", "du", "find", "git", "sed", "awk", "sort", "diff"}
FIND_HARMLOS = {"rm", "rmdir"}  # Programme, an die find seine Funde weiterreichen darf, ohne sie zu lesen
FIND_AUSFUEHREN = {"-exec", "-execdir", "-ok", "-okdir"}
FIND_SCHREIBT = {"-fprint", "-fprint0", "-fprintf", "-fls"}  # Liste der Funde in eine Datei, für später
# Funde, die den Befehl verlassen: Pipe (nicht ||), Befehlsausgabe, Prozessersatz, xargs, Umleitung in eine Datei.
# Frei bleiben nur genau /dev/null und das Verdoppeln oder Schließen einer Ausgabe (2>&1, >&2, 2>&-); `>& datei`
# schreibt dagegen in eine Datei. Nur die Zeichen, die auch Bash trennt: \s und \d träfen \r, ein geschütztes
# Leerzeichen und Ziffern anderer Schriften, die für Bash Teil eines Dateinamens sind.
_ENDE = r"(?=\Z|[ \t\n;&|)])"
WEITERGEREICHT = re.compile(
    rf"(?<!\|)\|(?!\|)|\$\(|`|<\(|>\(|\bxargs\b|>(?!>?[ \t]*/dev/null{_ENDE}|&[ \t]*(?:[0-9]+|-){_ENDE})")


def _schleifen(befehl: str) -> dict[str, list[str]]:
    """Die Variable einer einzigen `for NAME in WERT...; do ...; done`, wenn der Hook ihre Werte sicher kennt: feste
    Werte, die Variable nur zwischen do und done, keine zweite Schleife, kein Wort, das Variablen setzen kann, keine
    Zuweisung an sie. Sonst leer: Jede Variable bleibt unbekannt und könnte alles sein."""
    woerter = _woerter(EINGEBETTET.sub(ERSATZ, befehl)) or []
    if ERSATZ in " ".join(woerter) or sum(w in ("for", "while", "until", "select") for w in woerter) != 1:
        return {}
    if any(w in SETZT_VARIABLEN or "(" in w for w in woerter):
        return {}
    try:
        i = woerter.index("for")
        name, in_, do, done = woerter[i + 1], woerter[i + 2], woerter.index("do", i), woerter.index("done", i)
    except (ValueError, IndexError):
        return {}
    werte = [w for w in woerter[i + 3:do] if w not in (";", "\n")]
    if in_ != "in" or not werte or not all(FEST.fullmatch(w) for w in werte) or woerter.count("done") != 1:
        return {}
    bezug = re.compile(rf"\$(?:{re.escape(name)}\b|\{{{re.escape(name)}\b)")
    zuweisung = re.compile(rf"(?:^|[^\w$]){re.escape(name)}(?:\[[^\]]*\])?\+?=")  # auch in Text für trap oder alias
    for k, w in enumerate(woerter):
        if k != i + 1 and (zuweisung.search(w) or w == name):
            return {}
        if bezug.search(w) and not do < k < done:
            return {}
    # Variablen der Shell ändern nur eingebaute Befehle (trap, alias, ...); ein Programm kann es nicht. Darum nur,
    # wenn jeder Befehl ein bekanntes Programm ist.
    for befehl_woerter in _befehle(befehl):
        if befehl_woerter is None:
            return {}
        if befehl_woerter[0] in ("for", "done"):
            continue
        if (_programm(befehl_woerter)[0] or _name(befehl_woerter[0])) not in SCHLEIFE_SICHER:
            return {}
    return {name: werte}


def _find_harmlos(woerter: list[str]) -> bool:
    """Reicht find seine Funde an kein Programm weiter, oder nur an rm und rmdir? Dann liest es keinen Inhalt."""
    return all(_name(woerter[j + 1]) in FIND_HARMLOS for j, w in enumerate(woerter[:-1]) if w in FIND_AUSFUEHREN) \
        and not any(w in FIND_AUSFUEHREN for w in woerter[-1:])


def _einsetzen(wort: str, schleifen: dict[str, list[str]]) -> list[str]:
    """Das Wort mit jedem Wert der Schleifenvariablen darin; ohne bekannte Variable das Wort selbst."""
    for name, werte in schleifen.items():
        muster = re.compile(rf"\$(?:{re.escape(name)}\b|\{{{re.escape(name)}\}})")
        if muster.search(wort):
            return [x for wert in werte for x in _einsetzen(muster.sub(lambda _: wert, wort), schleifen)]
    return [wort]


def _liest_geheim(aufruf: dict, geheim, frei: set[str], roh: re.Pattern) -> bool:
    """Liest das Lesewerkzeug oder ein Shell-Befehl einen Pfad, für den `geheim` wahr ist? Programme aus `frei`
    dürfen den Pfad nennen (ssh benutzt den Schlüssel, ls und stat lesen keinen Inhalt). Unzerlegbarer Text,
    der `roh` trifft, sperrt."""
    werkzeug = aufruf.get("werkzeug")
    if werkzeug == "Read":
        return geheim(aufruf.get("pfad") or "")
    if werkzeug != "Bash":
        return False
    befehl = aufruf.get("befehl") or ""
    if any(geheim(m.group(2)) for m in UMLEITUNG_EIN.finditer(befehl)):
        return True
    schleifen = _schleifen(befehl)
    for woerter in _bash_befehle(aufruf, roh):
        if not woerter:
            return True
        programm, _ = _programm(woerter)
        if programm in frei:
            continue
        # find, das nur sucht oder löscht: Muster und {} lesen nichts. Reicht es Funde an ein anderes Programm
        # weiter (-exec cat {}), gilt jedes Wort wie bisher, das Muster also als möglicher geheimer Pfad.
        harmlos = (programm == "find" and _find_harmlos(woerter) and not WEITERGEREICHT.search(befehl)
                   and not FIND_SCHREIBT & set(woerter))
        # Alle Wörter, nicht nur die hinter dem Programm: Erkennt _programm es falsch, sperrt der Pfad trotzdem.
        for i, w in enumerate(woerter):
            if w.startswith("-") and "/" not in w:
                continue
            if harmlos and w == "{}":
                continue
            if harmlos and i and woerter[i - 1] in FIND_MUSTER:
                # Ein Suchmuster liest nichts; es sperrt nur, wenn es den Ordner wörtlich nennt.
                if roh.search(w):
                    return True
                continue
            if any(geheim(x) for x in _einsetzen(w, schleifen)):
                return True
    return False


def ssh_read(aufruf: dict) -> bool:
    """Wahr, wenn das Lesewerkzeug oder ein Shell-Befehl eine Datei unter .ssh liest (private Schlüssel,
    config, known_hosts). ssh, ssh-keygen und ssh-add dürfen Schlüssel benutzen; *.pub bleibt lesbar."""
    return _liest_geheim(aufruf, _ssh_geheim, SSH_FREI, re.compile(r"\.ssh\b"))


# --- Schlüssel des Firmen-Gateways lesen --------------------------------------------------------------

# Programme, die den Ordner nennen dürfen, ohne den Inhalt zu lesen.
GATEWAY_FREI = {"ls", "stat", "test", "[", "chmod"}


def _gateway_geheim(pfad: str) -> bool:
    """Liegt der Pfad im Ordner des Gateway-Schlüssels (.config/ki-gateway, auch über eine Variable wie
    $XDG_CONFIG_HOME/ki-gateway, ein Muster wie ~/.config/ki-* oder Klammern), oder ist er es? Streng ausgelegt:
    Jedes Muster und jede Variable, die zur Laufzeit dorthin zeigen kann, zählt."""
    teile = os.path.normpath(os.path.expanduser(pfad.strip("'\""))).split("/")
    return any(_passt(teil, "ki-gateway") and i > 0 and _passt(teile[i - 1], ".config") for i, teil in enumerate(teile))


def gateway_key_read(aufruf: dict) -> bool:
    """Wahr, wenn das Lesewerkzeug oder ein Shell-Befehl den Schlüssel des Firmen-Gateways unter
    ~/.config/ki-gateway liest. apiKeyHelper (Claude Code), der auth-Befehl (Codex) und {file:...} (OpenCode)
    lesen ihn ohne Werkzeugaufruf und laufen nicht über den Hook; ls, stat und chmod bleiben frei."""
    return _liest_geheim(aufruf, _gateway_geheim, GATEWAY_FREI, re.compile(r"ki-gateway"))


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
    for woerter in _bash_befehle(aufruf, re.compile(r"/etc/(claude-code|codex|opencode|git-hooks)", re.IGNORECASE)):
        if not woerter:
            return True
        programm, rest = _programm(woerter)
        # Jedes schreibende Programm im Befehl, auch wenn _programm ein anderes Wort für das Programm hält.
        stellen = [(programm, rest)] + [(_name(w), woerter[j + 1:]) for j, w in enumerate(woerter)
                                        if _name(w) in SCHREIBER_ALLE | SCHREIBER_ZIEL | {"sed", "perl", "tar", "dd"}]
        if any(_verwaltet(z) for name, argumente in stellen for z in _schreibziele(name, argumente)):
            return True
    return False


# Bibliothek der Prüfungen: Name in rules.yaml (Feld `pruefung`) -> Funktion, Werkzeuge, auf die der
# Hook des Agenten lauschen muss (neutral; `Patch` ist apply_patch von Codex), und die Grenze, die der
# Regeltext nennt: was die Prüfung nicht sieht.
# Je Prüfung: `pruefe` (Aufruf -> True, False oder UNKLAR), `werkzeuge`, `grenze` für den Regeltext, `unklar: True`, wenn sie
# UNKLAR melden kann (dann braucht auch eine sperrende Regel `ohne_person`).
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
        "pruefe": ssh_read, "werkzeuge": ["Bash", "Read"],
        "grenze": "Skripte, die die Datei selbst öffnen, und Wege über Variablen sieht der Hook nicht; die feste "
                  "Grenze sind Schlüssel mit Passphrase oder im ssh-agent."},
    "gateway-key-read": {
        "pruefe": gateway_key_read, "werkzeuge": ["Bash", "Read"],
        "grenze": "Skripte, die die Datei selbst öffnen, relative Pfade nach cd, ein Pfad ganz aus einer Variable, "
                  "Programme, die einen übergeordneten Ordner ganz lesen (grep -r ~, tar ~/.config), und die "
                  "Suchwerkzeuge von OpenCode sieht der Hook nicht; in Codex gibt es unter dem Hook kein Netz. Die "
                  "feste Grenze ist das Gateway: Der "
                  "Schlüssel gilt nur dort, trägt ein Budget und lässt sich sperren."},
    "managed-config-write": {
        "pruefe": managed_config_write, "werkzeuge": ["Bash", "Edit", "Write", "Patch"],
        "grenze": "Relative Pfade nach cd, Editoren, Skripte und Werte aus Variablen sieht der Hook nicht; die "
                  "feste Grenze sind die Dateirechte: Die Ordner gehören root und sind nur lesbar (der Selbsttest "
                  "prüft das)."},
}
KEINE_REGEL = "Keine Leitplanke greift."
GESPERRT, FREI, UNKLAR = "gesperrt", "frei", "unklar"
SPERREN, FREIGABE, DURCHLASSEN = "sperren", "freigabe", "durchlassen"
# Aktion der Regel -> was ein Urteil gesperrt oder unklar auslöst. Unklar heißt nie Sperre ohne Frage: Der Hook
# sieht den Pfad nicht, die Person schon (ADR 0018).
PROTOKOLLIEREN = "protokollieren"
AUSGANG = {SPERREN: {GESPERRT: SPERREN, UNKLAR: FREIGABE},
           FREIGABE: {GESPERRT: FREIGABE, UNKLAR: FREIGABE},
           PROTOKOLLIEREN: {GESPERRT: PROTOKOLLIEREN, UNKLAR: PROTOKOLLIEREN}}


def urteil(name: str, aufruf: dict) -> str:
    """Urteil der Prüfung `name` über einen Aufruf: GESPERRT, FREI oder UNKLAR."""
    pruefung = PRUEFUNGEN.get(name)
    if pruefung is None:
        raise ValueError(f"unbekannte Prüfung {name!r}")
    wert = pruefung["pruefe"](aufruf)
    if wert is True or wert is False:
        return GESPERRT if wert else FREI
    if wert == UNKLAR:
        return UNKLAR
    raise ValueError(f"Prüfung {name!r} gibt kein Urteil, sondern {wert!r}")


def einfache_woerter(befehl: str) -> list[str] | None:
    """Die Wörter eines einzelnen Befehls ohne Operator, Zuweisung, Variable, Befehlsausgabe oder Maskierung;
    None, wenn der Befehl mehr ist. So lesen ihn auch Programme, die nur den Anfang prüfen (Präfixregeln)."""
    if re.search(r"[$`\\]", befehl):
        return None
    woerter = _woerter(befehl)
    if not woerter or any(set(w) <= set(OPERATOR) for w in woerter) or ZUWEISUNG.match(woerter[0]):
        return None
    return woerter


def entscheide(aufruf: dict, regeln: list[dict], person: bool | Callable[[list[dict]], bool] = False) -> dict:
    """Prüft einen Aufruf gegen die Hook-Regeln aus regeln.json.

    Ergebnis: {"entscheidung": SPERREN | FREIGABE | DURCHLASSEN, "meldung": str, "treffer": [{"regel", "aktion"}]},
    bei FREIGABE dazu "ohne_person" (der Weg ohne Frage, falls der Agent die Frage selbst ablehnt).
    Eine Sperre geht vor der Freigabe, die Freigabe vor dem Protokoll. `person` sagt, ob jemand Ja sagen kann;
    der Adapter weiß es (Modus des Agenten), als Funktion bekommt es die Regeln, die fragen wollen. Ohne Angabe ist
    niemand da: Ein Adapter, der es vergisst, sperrt. Ohne Person
    wird die Freigabe zur Sperre mit `ohne_person`. Die Meldung ist nie leer.
    """
    treffer = []
    for regel in regeln:
        befund = urteil(regel["pruefung"], aufruf)
        if befund != FREI:
            treffer.append({**regel, "aktion": AUSGANG[regel["aktion"]][befund]})
    sperren = [t for t in treffer if t["aktion"] == SPERREN]
    fragen = [t for t in treffer if t["aktion"] == FREIGABE]
    if sperren:
        entscheidung, meldung = SPERREN, " ".join(t["meldung"] for t in sperren)
    elif fragen and (person(fragen) if callable(person) else person):
        entscheidung, meldung = FREIGABE, " ".join(t["meldung"] for t in fragen)
        ohne_person = " ".join(t["ohne_person"] for t in fragen if t.get("ohne_person"))
        for t in fragen:
            t["gefragt"] = True
    elif fragen:
        entscheidung = SPERREN
        meldung = " ".join(f"{t['meldung']} {t.get('ohne_person') or ''}".strip() for t in fragen)
        for t in fragen:
            t["gefragt"] = False
    else:
        entscheidung, meldung = DURCHLASSEN, " ".join(t["meldung"] for t in treffer) or KEINE_REGEL
    return {"entscheidung": entscheidung, "meldung": meldung,
            **({"ohne_person": ohne_person} if entscheidung == FREIGABE else {}),
            "treffer": [{k: t[k] for k in ("regel", "aktion", "gefragt") if k in t} for t in
                        ({**t, "regel": t["id"]} for t in treffer)]}


def laufe(agent: str, aufruf: dict, regeln_pfad: Path,
          person: bool | Callable[[list[dict]], bool] = False) -> dict:
    """Was jeder Adapter tut, nachdem er übersetzt hat: regeln.json lesen, entscheiden, protokollieren.
    Wirft bei jedem Fehler; der Adapter wandelt das in eine Sperre."""
    stand = json.loads(Path(regeln_pfad).read_text(encoding="utf-8"))
    ergebnis = entscheide(aufruf, stand["regeln"], person)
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
