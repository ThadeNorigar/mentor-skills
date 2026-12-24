"""Hook-Kern der Leitplanken: ein Tool-Aufruf rein, sperren oder durchlassen mit Meldung raus.

Nur Standardbibliothek: Die Datei läuft auf jedem Rechner des Teams ohne Installation. Der
Compiler legt sie neben `regeln.json` und den Adapter des Agenten. Fehler sperren (fail-closed);
das setzt der Adapter um, der jede Ausnahme in eine Sperre wandelt.

Ein Aufruf ist agentenneutral: {"werkzeug": "Bash", "befehl": "..."} oder
{"werkzeug": "Read", "pfad": "..."}. Die Adapter übersetzen das Format ihres Agenten.
"""

from __future__ import annotations

import datetime as dt
import getpass
import json
import os
import re
import shlex
from pathlib import Path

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
    yield woerter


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


# Bibliothek der Prüfungen: Name in rules.yaml (Feld `pruefung`) -> Funktion und Werkzeuge,
# auf die der Hook des Agenten lauschen muss.
PRUEFUNGEN = {
    "force-push": {"pruefe": force_push, "werkzeuge": ["Bash"]},
}
KEINE_REGEL = "Keine Leitplanke greift."


def entscheide(aufruf: dict, regeln: list[dict]) -> dict:
    """Prüft einen Aufruf gegen die Hook-Regeln aus regeln.json.

    Ergebnis: {"sperren": bool, "meldung": str, "treffer": [{"regel", "aktion"}]}. Eine Regel mit
    aktion `sperren` sperrt; `protokollieren` lässt durch und meldet nur den Treffer. Die Meldung
    ist nie leer: Sie nennt die sperrenden Regeln, sonst die protokollierten, sonst KEINE_REGEL.
    """
    treffer = []
    for regel in regeln:
        pruefung = PRUEFUNGEN.get(regel["pruefung"])
        if pruefung is None:
            raise ValueError(f"unbekannte Prüfung {regel['pruefung']!r}")
        if pruefung["pruefe"](aufruf):
            treffer.append({"regel": regel["id"], "aktion": regel["aktion"], "meldung": regel["meldung"]})
    sperren = [t for t in treffer if t["aktion"] == "sperren"]
    return {
        "sperren": bool(sperren),
        "meldung": " ".join(t["meldung"] for t in (sperren or treffer)) or KEINE_REGEL,
        "treffer": [{"regel": t["regel"], "aktion": t["aktion"]} for t in treffer],
    }


def laufe(agent: str, aufruf: dict, regeln_pfad: Path) -> dict:
    """Was jeder Adapter tut, nachdem er übersetzt hat: regeln.json lesen, entscheiden, protokollieren.
    Wirft bei jedem Fehler; der Adapter wandelt das in eine Sperre."""
    stand = json.loads(Path(regeln_pfad).read_text(encoding="utf-8"))
    ergebnis = entscheide(aufruf, stand["regeln"])
    protokolliere(stand["protokoll"], agent, aufruf, ergebnis)
    return ergebnis


def protokolliere(pfad: str, agent: str, aufruf: dict, ergebnis: dict) -> None:
    """Schreibt je Treffer eine Zeile JSON: wer, wann, welche Regel, welches Werkzeug. Nie den
    Inhalt des Aufrufs (Befehl, Pfad). Ein Fehler beim Schreiben ändert die Entscheidung nicht."""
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
                    "regel": t["regel"], "aktion": t["aktion"], "werkzeug": aufruf.get("werkzeug"), **marke,
                }, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001 - das Protokoll darf die Entscheidung nicht kippen
        pass
