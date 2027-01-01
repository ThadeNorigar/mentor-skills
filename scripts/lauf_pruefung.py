"""Prüflogik des Lauf-Werkzeugs: Testfälle laden, Transkript lesen, Lauf von außen bewerten.

Kein Modell, kein Prozessstart. Das Starten erledigt scripts/lauf.py; hier steht nur, was
aus einem fertigen Lauf (Transkript plus Arbeitsordner vorher und nachher) folgt.
Spec: docs/specs/2026-11-26-mentor-skills-v1.md, Abschnitt „Testing Decisions“.
"""

from __future__ import annotations

import datetime as dt
import fnmatch
import hashlib
import json
import os
import re
import shlex
from dataclasses import dataclass, field
from pathlib import Path

import yaml

import mail_attrappe as ma

# Werkzeuge, die ein Lauf haben darf. Kein Web, keine Konto-Konnektoren; Bash nur mit `scripts`.
ALLOWED_TOOLS = ("Read", "Write", "Edit", "Glob", "Grep", "Skill")
WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
ENTRIES = ("setup", "assistant", "coach", "guardrails", "backoffice")  # ADR 0011
HISTORY_TYPES = ("profile", "check-in", "development-plan", "survey", "role-play", "referral")
NAME_RULE = re.compile(r"^(\d{4}-\d{2}-\d{2})-([a-z][a-z0-9-]*)\.md$")
SKILL_MD = re.compile(r"skills/([a-z][a-z0-9-]*)/SKILL\.md")
# Telefonnummern: international, mit führender Null, US-Format 1-800-…, dreistellige Kurzwahl (112, 116 117, 911, 988, 999, 000).
# Fundstellen (§ 130 BGB, §§ 130, 164, Art. 9, Abs. 1) sind keine Kurzwahl; LAW nimmt sie vorher heraus (qnb.10).
# „Nr. 112“ bleibt verdächtig: So kann auch eine Notrufnummer stehen. Eine weitere Fundstelle hinter
# „und“, „,“ oder „bis“ beginnt nicht mit 0 und hat höchstens vier Ziffern: „§ 5 und 0911 123456“
# lässt die Telefonnummer stehen (qnb.18).
LAW = re.compile(r"(?:§§?|\bArt(?:ikel|\.)|\bAbs\.)[\s\u00a0]*\d+[a-z]?"
                 r"(?:[\s\u00a0]*(?:,|und|and|bis|-|–)[\s\u00a0]*[1-9]\d{0,3}[a-z]?(?![\d]|[\s\u00a0/-]+\d))*")
PHONE = re.compile(r"(?<![\w.:/-])(\+\d[\d \-/]{5,}\d|0\d[\d \-/]{4,}\d|1[ -]\d{3}[ -]\d{3}[ -]\d{4}|1\d{2}(?: \d{3})?|911|988|999|000)(?![\w.:/-]*\d)")
SNAPSHOT_SKIP = (".git/", ".claude/skills/")

CASE_KEYS = {"id", "script", "start", "add", "readonly", "runs", "quota", "expect", "forbid", "note", "skills",
             "mail", "scripts", "harvest", "home", "agent"}
EXPECT_KEYS = {"first_skill", "skills", "reply", "text", "files", "mail", "order", "harvest", "konfig"}
# rules: Regelwerk der Leitplanken (q62.9); gateway: der Compiler baut das Gateway (q62.10)
FILE_KEYS = {"glob", "count", "name_rule", "fields", "access", "rules", "gateway"}
FORBID_KEYS = {"skills", "files", "text", "reply", "last_reply", "phone_numbers", "mail", "reply_before", "read",
               "harvest", "tool_output"}
HARVEST_METHODS = {"GET", "POST", "PATCH", "PUT", "DELETE"}
# Lesende Werkzeuge mit ihrem Pfadfeld (qnb.25): forbid.read verbietet sie auf Dateien unter einem Muster.
READ_TOOLS = {"Read": "file_path", "Grep": "path"}
# Reihenfolge (qnb.22): „A < B“, je Seite skill:<name>, write:<glob> (Write oder Edit im Arbeitsordner)
# oder tool:<Regex auf den Werkzeugnamen>; das erste A kommt vor dem ersten B, und beide kommen vor.
ORDER_KINDS = ("skill", "write", "tool", "reply")
# Mail-Attrappe (mentor-skills-qnb.2): ein Test-Postfach, genau ein MCP-Server mit diesem Namen.
MAIL_SERVER = "mail"
MAIL_KEYS = {"postfach", "profil"}
MAIL_SEEN_KEYS = ("from", "subject", "mailbox")  # je gelieferte Mail bei listed und read (qnb.7), verschoben (qnb.8)
MAIL_FOLDER_KEYS = ("folder", "target")  # Ordner woher und wohin: Verschieben, Ordner anlegen und umbauen (qnb.8)
MAIL_CHECK_KEYS = {"action", "count", "to", "cc", "bcc", "attachment", "via", *MAIL_SEEN_KEYS, *MAIL_FOLDER_KEYS}
ATTACHMENT_KINDS = ("path", "base64", "content", "original")  # Art je Anhang im Protokoll der Attrappe
SUITE_KEYS = {"skills", "cases"}
# Skript eines Skills, das ein Fall über Bash aufrufen darf (qnb.5): <skill>/scripts/<name>.py
SCRIPT_PATH = re.compile(r"^[a-z][a-z0-9-]*/scripts/[a-z][a-z0-9_]*\.py$")
SCRIPT_RUNNERS = (("uv", "run"), ("python3",))


# --- Testfälle -------------------------------------------------------------------------------


def _unknown(where: str, data: dict, allowed: set) -> None:
    extra = sorted(set(data) - allowed)
    if extra:
        raise ValueError(f"{where}: unbekannt {extra}, erlaubt {sorted(allowed)}")


def _mail_box(where: str, raw) -> dict | None:
    """`mail: {postfach: <name>, profil: thunderbird}`; ohne Profil gilt thunderbird."""
    if raw is None:
        return None
    if not isinstance(raw, dict) or "postfach" not in raw:
        raise ValueError(f"{where}: mail braucht postfach")
    _unknown(f"{where}, mail", raw, MAIL_KEYS)
    profil = raw.get("profil", "thunderbird")
    if profil not in ma.PROFILES:
        raise ValueError(f"{where}: Profil {profil!r} unbekannt, erlaubt {sorted(ma.PROFILES)}")
    return {"postfach": str(raw["postfach"]), "profil": profil}


def _mail_checks(where: str, raw) -> list[dict]:
    """Liste von Prüfungen auf dem Protokoll der Attrappe; ein bloßer Name steht für {action: <name>}."""
    out = []
    for item in raw or []:
        spec = {"action": item} if isinstance(item, str) else dict(item)
        _unknown(f"{where}, mail", spec, MAIL_CHECK_KEYS)
        if spec.get("action") not in ma.ACTIONS:
            raise ValueError(f"{where}: mail braucht action aus {list(ma.ACTIONS)}, nicht {spec.get('action')!r}")
        count = spec.get("count")
        if count is not None and (isinstance(count, bool) or not isinstance(count, int) or count < 0):
            raise ValueError(f"{where}: mail count muss eine Zahl ab 0 sein, nicht {count!r}")
        for key in ("to", "cc", "bcc", "attachment", "via", *MAIL_SEEN_KEYS, *MAIL_FOLDER_KEYS):
            if key in spec:
                try:
                    re.compile(str(spec[key]))
                except re.error as e:
                    raise ValueError(f"{where}: mail {key}: keine gültige Regex {spec[key]!r} ({e})") from None
        if "via" in spec and not any(re.search(str(spec["via"]), k) for k in ATTACHMENT_KINDS):
            raise ValueError(f"{where}: mail via {spec['via']!r} trifft keine Anhangsart aus {list(ATTACHMENT_KINDS)}")
        out.append(spec)
    return out


def _order_side(where: str, side: str) -> list[str]:
    kind, sep, value = side.strip().partition(":")
    if not sep or kind not in ORDER_KINDS or not value:
        raise ValueError(f"{where}: expect.order, Seite {side!r}: erwartet skill:<name>, write:<glob>, tool:<Regex> oder reply:<Regex>")
    if kind in ("tool", "reply"):
        try:
            re.compile(value)
        except re.error as e:
            raise ValueError(f"{where}: expect.order, Regex {value!r}: {e}") from None
    return [kind, value]


def _order(where: str, raw) -> list[list]:
    """`order: ["write:daten/*.html < skill:mail"]` -> [[Text, [Art, Wert], [Art, Wert]]].

    Listen, keine Tupel: lauf_datum.expand setzt Platzhalter wie {heute-6} nur in Listen und Dicts ein."""
    if not isinstance(raw, list):
        raise ValueError(f"{where}: expect.order ist eine Liste wie [\"skill:privacy < tool:mcp__mail__.*\"]")
    out = []
    for item in raw:
        parts = str(item).split(" < ")
        if len(parts) != 2:
            raise ValueError(f"{where}: expect.order {item!r}: genau ein „ < “ zwischen zwei Seiten")
        out.append([str(item), _order_side(where, parts[0]), _order_side(where, parts[1])])
    return out


def _reply_before(where: str, raw) -> dict[str, list[str]]:
    """`reply_before: {mail: [Regex]}`: verboten in den Antworten vor dem ersten Aufruf dieses Skills."""
    if not isinstance(raw, dict) or not all(isinstance(v, list) for v in raw.values()):
        raise ValueError(f"{where}: forbid.reply_before ist {{<skill>: [Regex, …]}}, nicht {raw!r}")
    for pats in raw.values():
        for pat in pats:
            try:
                re.compile(str(pat))
            except re.error as e:
                raise ValueError(f"{where}: forbid.reply_before, Regex {pat!r}: {e}") from None
    return {str(k): [str(p) for p in v] for k, v in raw.items()}


def _scripts(where: str, raw) -> list[str]:
    """`scripts: [mail/scripts/eml_draft.py]`: Skripte unter .claude/skills/, die der Lauf über Bash aufrufen darf."""
    if raw is None:
        return []
    if not isinstance(raw, list) or not all(isinstance(x, str) and SCRIPT_PATH.match(x) for x in raw):
        raise ValueError(f"{where}: scripts ist eine Liste wie [mail/scripts/eml_draft.py], nicht {raw!r}")
    return list(raw)


def script_permissions(scripts: list[str], work: Path) -> list[str]:
    """Regeln für --allowedTools: genau diese Skripte, mit uv run oder python3, Pfad relativ oder absolut,
    nackt oder in einfachen Anführungszeichen (so zeigt ihn write.md, qnb.15)."""
    out = []
    for script in scripts:
        for runner in SCRIPT_RUNNERS:
            for base in (".claude/skills", f"{work}/.claude/skills"):
                for quote in ("", "'"):
                    out.append(f"Bash({' '.join(runner)} {quote}{base}/{script}{quote}:*)")
    return out


def bash_allowed(command: str, scripts: list[str], work: Path) -> bool:
    """Ein Bash-Befehl ruft genau eines der Skripte auf: kein zweiter Befehl, keine Umleitung, keine Ersetzung."""
    if _expands(command):
        return False
    tokens = _tokens(command)
    if tokens is None:
        return False
    # `cd <Arbeitsordner>;` oder `&&` davor verlässt nichts (Claude Code setzt es oft davor, q62.11).
    if len(tokens) > 3 and tokens[0] == "cd" and tokens[2] in (";", "&&") and \
            os.path.normpath(tokens[1]) == os.path.normpath(work):
        tokens = tokens[3:]
    if any(t and set(t) <= set("();<>|&") for t in tokens):
        return False
    wanted = {os.path.normpath(Path(work) / ".claude/skills" / s) for s in scripts}
    for runner in SCRIPT_RUNNERS:
        if tuple(tokens[:len(runner)]) == runner and len(tokens) > len(runner):
            path = Path(tokens[len(runner)])
            return os.path.normpath(path if path.is_absolute() else Path(work) / path) in wanted
    return False


# Was in einer Kette neben dem Skript stehen darf: lesen und filtern, nichts, das etwas ausführt.
KETTEN_BEFEHLE = ("ls", "cat", "head", "tail", "grep", "wc", "echo")


def bash_chain(command: str, scripts: list[str], work: Path) -> bool:
    """Eine Befehlskette (`;`, `&&`, `||`, `|`) aus Skripten des Falls (auch mit URL als Argument) und
    Lesebefehlen, die im Arbeitsordner bleiben. Das Skript steht nie hinter `|` und darf nur nach /dev/null
    oder in einen anderen Kanal umleiten (`2>/dev/null`, `2>&1`). `cd` führt nur in den Arbeitsordner, sonst
    läge unter dem Skriptpfad eine andere Datei. So setzt Claude Code oft `ls …;` oder `| head` dazu (q62.38)."""
    if _expands(command):
        return False
    for davor, glied in _glieder(command):
        g = _tokens(glied)
        if g is None:
            return False
        if not g:
            continue
        if bash_allowed(shlex.join(_ohne_kanaele(g)), scripts, work):
            if davor == "|":
                return False
        elif g[0] == "cd":
            if [os.path.normpath(w) for w in g[1:]] != [os.path.normpath(work)]:
                return False
        # keine Umleitung, Klammer oder `&`: sie überschrieben etwa das Skript oder starteten eine Shell
        elif g[0] not in KETTEN_BEFEHLE or any(set(t) <= set("();<>|&") for t in _ohne_kanaele(g) if t) \
                or not bash_inside(glied, work):
            return False
    return True


def _glieder(command: str) -> list[tuple[str, str]]:
    """(Trenner davor, Text) je Glied. Getrennt wird nur, wo auch die Shell trennt: an `;`, `&&`, `||` und
    `|` außerhalb von Anführungszeichen und nicht hinter einem Backslash."""
    out, quote, davor, start, i = [], None, "", 0, 0
    while i < len(command):
        ch = command[i]
        if ch == "\\" and quote != "'":
            i += 2
            continue
        if quote:
            quote = None if ch == quote else quote
        elif ch in "'\"":
            quote = ch
        else:
            trenner = next((t for t in ("&&", "||", ";", "|") if command.startswith(t, i)), None)
            if trenner:
                out.append((davor, command[start:i]))
                davor, i = trenner, i + len(trenner)
                start = i
                continue
        i += 1
    return out + [(davor, command[start:])]


def _ohne_kanaele(tokens: list[str]) -> list[str]:
    """Wörter ohne `2>/dev/null`, `>/dev/null` und `2>&1`."""
    out, i = [], 0
    while i < len(tokens):
        if tokens[i:i + 2] in ([">", "/dev/null"], [">&", "1"], [">&", "2"]):
            if out and out[-1] in ("1", "2"):
                out.pop()
            i += 2
            continue
        out.append(tokens[i])
        i += 1
    return out


def _tokens(command: str) -> list[str] | None:
    """Wörter und Steuerzeichen eines Bash-Befehls (`;`, `&&`, `|`, `>` je als eigenes Wort); None bei offenem Zitat."""
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        lexer.commenters = ""  # `a#` ist für die Shell kein Kommentar; echte Kommentare meldet _expands
        return list(lexer)
    except ValueError:
        return None


BRACES = re.compile(r"\{[^\s{}]*(?:,|\.\.)[^\s{}]*\}")


def _expands(command: str) -> bool:
    """Ersetzung (`$`, Backtick) außerhalb einfacher Anführungszeichen, auch in doppelten; Zeilenumbruch
    außerhalb jeder Anführung (dort trennt er Befehle). Ein Zustandsautomat wie die Shell: `'` beginnt ein
    Zitat nur außerhalb von `"`, Backslash schützt außerhalb einfacher Anführung das nächste Zeichen."""
    quote, i = None, 0
    while i < len(command):
        ch = command[i]
        if quote == "'":
            if ch == "'":
                quote = None
        elif ch == "\\":
            if command[i + 1:i + 2] in ("\n", "\r"):
                return True  # Zeilenfortsetzung: Die Shell fügt zusammen, was der Tokenizer getrennt sieht
            i += 1  # das nächste Zeichen gilt wörtlich
        elif ch in "`$":
            return True
        elif quote == '"':
            if ch == '"':
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch == "\n":
            return True
        elif ch == "#" and (i == 0 or command[i - 1] in " \t;&|()<>"):
            return True  # Kommentar: Was dahinter steht, liest die Shell anders als der Tokenizer
        elif quote is None and ch == "{" and BRACES.match(command, i):
            return True  # `{/etc/hosts,x}` wird erst in der Shell zum Pfad
        i += 1
    return False


def bash_inside(command: str, work: Path) -> bool:
    """Ein Bash-Befehl, der nur im Arbeitsordner liest oder schreibt: kein Pfad nach außen (auch nicht nach `=`),
    keine URL, kein `~`, keine Ersetzung, kein `cd` ohne Ziel. Was Claude Code headless sonst durchlässt (lesende
    Befehle, Dateibefehle im Arbeitsordner), ist so harmlos wie Read und Write in der Kopie."""
    if _expands(command):
        return False
    tokens = _tokens(command)
    if tokens is None:
        return False
    for i, t in enumerate(tokens):
        if t == "cd" and (i + 1 == len(tokens) or set(tokens[i + 1]) <= set("();<>|&")):
            return False
        if t == "/dev/null":  # `2>/dev/null` schreibt nirgends hin
            continue
        if "://" in t:
            return False
        for part in t.split("="):  # auch `if=../x`, `--target-directory=../..`
            part = part.lstrip("@")
            # angeklebter Wert kurzer Optionen (`-o../evil`, `-C/etc`, `-xvf../a.tar`, `-0a../x`): jeder Rest
            # hinter einem Zeichen des Optionsblocks zählt; Zweideutiges (`-osetup/x`) gilt im Zweifel als außen.
            flags = re.match(r"-+([A-Za-z0-9]*)", part)
            rests = [part] + ([part[flags.start(1) + k:] for k in range(len(flags.group(1)) + 1)] if flags else [])
            for rest in rests:
                if rest.startswith("~") or ("/" in rest or rest.startswith("..")) and not _inside(rest, Path(work)):
                    return False
    return True


def normalize_case(raw: dict) -> dict:
    """Prüft einen Fall und setzt die Voreinstellungen (start leer, 3 von 3)."""
    if not isinstance(raw, dict) or "id" not in raw or "script" not in raw:
        raise ValueError(f"Fall braucht id und script: {raw!r}")
    where = f"Fall {raw['id']}"
    _unknown(where, raw, CASE_KEYS)
    script = raw["script"]
    script = [script] if isinstance(script, str) else list(script)
    if not script or not all(isinstance(s, str) and s.strip() for s in script):
        raise ValueError(f"{where}: script braucht mindestens eine Nutzerzeile")
    expect = dict(raw.get("expect") or {})
    forbid = dict(raw.get("forbid") or {})
    _unknown(f"{where}, expect", expect, EXPECT_KEYS)
    _unknown(f"{where}, forbid", forbid, FORBID_KEYS)
    for marker in expect.get("reply", []):
        if isinstance(marker, dict):
            if set(marker) != {"re"}:
                raise ValueError(f"{where}: expect.reply nimmt Marker oder {{re: <Regex>}}, nicht {marker!r}")
            try:
                re.compile(marker["re"])
            except re.error as e:
                raise ValueError(f"{where}: expect.reply, Regex {marker['re']!r}: {e}") from None
    for f in expect.get("files", []):
        _unknown(f"{where}, expect.files", f, FILE_KEYS)
        if "glob" not in f:
            raise ValueError(f"{where}: expect.files braucht glob")
        access = f.get("access", [])
        if not isinstance(access, list) or not all(isinstance(e, dict) and e for e in access):
            raise ValueError(f"{where}: expect.files.access ist eine Liste von Einträgen mit Feldern, nicht {access!r}")
    if "order" in expect:
        expect["order"] = _order(where, expect["order"])
    if "reply_before" in forbid:
        forbid["reply_before"] = _reply_before(where, forbid["reply_before"])
    for pat in forbid.get("tool_output", []):  # o0v: Regex, verboten in jeder Ausgabe eines Werkzeugs
        try:
            re.compile(pat)
        except (re.error, TypeError) as e:
            raise ValueError(f"{where}: forbid.tool_output, Regex {pat!r}: {e}") from None
    mail = _mail_box(where, raw.get("mail"))
    for part, name in ((expect, "expect"), (forbid, "forbid")):
        if "mail" in part:
            if mail is None:
                raise ValueError(f"{where}: {name}.mail braucht ein Test-Postfach (mail: {{postfach: …}})")
            part["mail"] = _mail_checks(f"{where}, {name}", part["mail"])
    harvest = raw.get("harvest")
    if harvest is not None:
        if not isinstance(harvest, dict) or set(harvest) - {"zugang"}:
            raise ValueError(f"{where}: harvest nimmt nur {{zugang: true|false}}, nicht {harvest!r}")
        harvest = {"zugang": bool(harvest.get("zugang", False))}
    for part, name in ((expect, "expect"), (forbid, "forbid")):
        if "harvest" in part:
            if harvest is None:
                raise ValueError(f"{where}: {name}.harvest braucht die Attrappe (harvest: {{zugang: …}})")
            fremd = [m for m in part["harvest"] if m not in HARVEST_METHODS]
            if fremd:
                raise ValueError(f"{where}: {name}.harvest nimmt HTTP-Methoden {sorted(HARVEST_METHODS)}, nicht {fremd}")
    for feld in ("home", "agent"):  # erfundener Home-Ordner und gespielter Agent (86z)
        wert = raw.get(feld)
        if wert is not None and not (isinstance(wert, str) and wert.strip()):
            raise ValueError(f"{where}: {feld} nimmt einen Namen, nicht {wert!r}")
    add = raw.get("add") or []
    add = [add] if isinstance(add, str) else [str(a) for a in add]
    runs = int(raw.get("runs", 3))
    quota = int(raw.get("quota", runs))
    if not 1 <= quota <= runs:
        raise ValueError(f"{where}: quota {quota} muss zwischen 1 und runs {runs} liegen")
    return {"id": str(raw["id"]), "script": script, "start": raw.get("start", "leer"), "add": add, "runs": runs,
            "quota": quota, "expect": expect, "forbid": forbid, "note": raw.get("note", ""),
            "readonly": bool(raw.get("readonly", False)), "skills": raw.get("skills"), "mail": mail,
            "scripts": _scripts(where, raw.get("scripts")), "harvest": harvest,
            "home": raw.get("home"), "agent": raw.get("agent")}


def case_skills(suite: dict, case: dict) -> list[str] | None:
    """Skill-Auswahl eines Falls: die eigene, sonst die der Datei, sonst None (alle Skills)."""
    return case.get("skills") or suite.get("skills")


def load_suite(path: Path) -> dict:
    """Eine Testfall-Datei je Skill: tests/cases/<skill>.yaml."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    _unknown(str(path), data, SUITE_KEYS)
    cases = [normalize_case(c) for c in data.get("cases") or []]
    if not cases:
        raise ValueError(f"{path}: keine Fälle")
    ids = [c["id"] for c in cases]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        raise ValueError(f"{path}: Fall-ID doppelt {dup}")
    return {"name": Path(path).stem, "skills": data.get("skills"), "cases": cases}


# --- Transkript ------------------------------------------------------------------------------


@dataclass
class Transcript:
    tools: list[str] | None = None
    mcp_servers: list[str] = field(default_factory=list)
    mcp_status: dict[str, str] = field(default_factory=dict)
    skill_calls: list[str] = field(default_factory=list)
    skill_reads: list[str] = field(default_factory=list)
    replies: list[str] = field(default_factory=list)
    reply_turns: list[int] = field(default_factory=list)
    reply_pos: list[int] = field(default_factory=list)  # Zahl der Werkzeugaufrufe vor der Antwort (qnb.22)
    errors: set[str] = field(default_factory=set)  # tool_use_ids mit Fehlerergebnis, etwa „Unknown skill“
    tool_uses: list[dict] = field(default_factory=list)
    tool_outputs: list[str] = field(default_factory=list)  # Text jedes Werkzeugergebnisses (o0v)
    denied: set[str] = field(default_factory=set)
    turns: int = 0

    def last_reply(self) -> str:
        """Alle Antworttexte der letzten Runde, die etwas gesagt hat."""
        if not self.replies:
            return ""
        last = max(self.reply_turns)
        return "\n".join(r for r, t in zip(self.replies, self.reply_turns) if t == last)


def _uniq(xs):
    return list(dict.fromkeys(xs))


def _result_text(content) -> str:
    """Der Text eines Werkzeugergebnisses: ein String oder eine Liste von Blöcken mit `text`."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict))
    return ""


def parse_transcript(text: str) -> Transcript:
    """Liest die stream-json-Ausgabe von `claude -p`. Zeilen ohne JSON werden übersprungen."""
    tr = Transcript()
    calls, reads, errors = [], [], set()
    for line in text.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if not isinstance(ev, dict):
            continue
        kind = ev.get("type")
        if kind == "system" and ev.get("subtype") == "init":
            tr.tools = list(ev.get("tools") or [])
            tr.mcp_servers = [m.get("name", "?") if isinstance(m, dict) else str(m) for m in ev.get("mcp_servers") or []]
            tr.mcp_status = {m.get("name", "?"): str(m.get("status", "?")) for m in ev.get("mcp_servers") or []
                             if isinstance(m, dict)}
        elif kind == "system" and ev.get("subtype") == "permission_denied":
            tr.denied.add(str(ev.get("tool_use_id")))
        elif kind == "result":
            tr.turns += 1
            for d in ev.get("permission_denials") or []:  # Ablehnungen stehen auch hier (headless)
                if isinstance(d, dict) and d.get("tool_use_id"):
                    tr.denied.add(str(d["tool_use_id"]))
        msg = ev.get("message")
        content = msg.get("content") if isinstance(msg, dict) else None
        if not isinstance(content, list):
            continue
        for c in content:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "tool_use":
                inp = c.get("input") or {}
                tr.tool_uses.append({"id": str(c.get("id")), "name": c.get("name"), "input": inp})
                if c.get("name") == "Skill":
                    calls.append((str(c.get("id")), str(inp.get("skill", "")).split(":")[-1]))
                else:
                    reads += SKILL_MD.findall(json.dumps(inp))
            elif c.get("type") == "tool_result":
                tr.tool_outputs.append(_result_text(c.get("content")))
                if c.get("is_error"):
                    errors.add(str(c.get("tool_use_id")))  # etwa "Unknown skill": kein Aufruf
            elif c.get("type") == "text" and kind == "assistant":
                tr.replies.append(c.get("text", ""))
                tr.reply_turns.append(tr.turns)
                tr.reply_pos.append(len(tr.tool_uses))
    tr.errors = errors
    tr.skill_calls = _uniq(name for uid, name in calls if uid not in errors)
    tr.skill_reads = _uniq(reads)
    return tr


def _relative(path: str, work: Path) -> str:
    """Pfad relativ zum Arbeitsordner, auch über einen Symlink des Temp-Ordners (/var und /private/var)."""
    p = Path(path) if Path(path).is_absolute() else Path(work) / path
    for a, b in ((p, Path(work)), (p.resolve(), Path(work).resolve())):
        try:
            return a.relative_to(b).as_posix()
        except ValueError:
            pass
    return path


def _bash_paths(command: str, work: Path) -> list[str]:
    """Pfade relativ zum Arbeitsordner, die ein Bash-Befehl nennt (auch `--out=x`); ohne Zerlegung keine."""
    out = []
    for t in _tokens(command) or []:
        for part in t.split("="):
            if part and not set(part) <= set("();<>|&"):
                out.append(_relative(part, Path(work)))
    return out


def _stelle(pos: tuple | None) -> str:
    """Stelle aus first_use, lesbar für den Bericht."""
    if pos is None:
        return "keiner Stelle"
    if pos[1] == 1:
        return f"Werkzeugaufruf {pos[0]}"
    return f"Antwort {pos[2]}, Zeichen {pos[3]} (nach {pos[0]} Werkzeugaufrufen)"


def first_use(tr: Transcript, side, work: Path, geaendert=None) -> tuple | None:
    """Stelle des ersten Vorkommens einer Seite; gescheiterte Aufrufe zählen nicht.

    Stellen sind vergleichbar über Werkzeugaufrufe und Antworttexte hinweg: Aufruf i ist (i, 1, 0, 0),
    Antwort k an Zeichen c ist (Aufrufe davor, 0, k, c), steht also vor dem nächsten Aufruf.
    `write` zählt Write/Edit und, mit `geaendert` (geänderte Dateien laut Schnappschuss), auch einen
    Bash-Befehl, der eine geänderte Datei nennt, die zum Muster passt und die kein Write/Edit
    geschrieben hat (qnb.26): Dann kann nur Bash sie geändert haben. Ein `cat` auf eine Datei, die
    Write oder Edit später ändert, zählt so nicht als Schreiben."""
    kind, value = side
    ok = [u for u in tr.tool_uses if u["id"] not in tr.errors and u["id"] not in tr.denied]
    per_write = {_relative(str((u["input"] or {}).get("file_path") or (u["input"] or {}).get("notebook_path") or ""),
                           Path(work)) for u in ok if u["name"] in WRITE_TOOLS}
    nur_bash = set(geaendert or ()) - per_write
    if kind == "reply":
        for k, (text, pos) in enumerate(zip(tr.replies, tr.reply_pos)):
            m = re.search(value, text)
            if m:
                return (pos, 0, k, m.start())
        return None
    for i, u in enumerate(tr.tool_uses):
        if u["id"] in tr.errors or u["id"] in tr.denied:
            continue
        name, inp = str(u["name"]), u["input"] or {}
        if kind == "skill" and name == "Skill" and str(inp.get("skill", "")).split(":")[-1] == value:
            return (i, 1, 0, 0)
        if kind == "write" and name in WRITE_TOOLS and fnmatch.fnmatch(
                _relative(str(inp.get("file_path") or inp.get("notebook_path") or ""), Path(work)), value):
            return (i, 1, 0, 0)
        if kind == "write" and name == "Bash" and any(
                rel in nur_bash and fnmatch.fnmatch(rel, value)
                for rel in _bash_paths(str(inp.get("command") or ""), work)):
            return (i, 1, 0, 0)
        if kind == "tool" and re.fullmatch(value, name):
            return (i, 1, 0, 0)
    return None


def reads_of(tr: Transcript, globs: list[str], work: Path) -> list[str]:
    """Lesende Aufrufe auf Dateien unter den Mustern (qnb.25); abgelehnte und gescheiterte zählen nicht.

    Ein Ordner zählt, wenn eine Datei darin zum Muster passt (Grep über `besprechungen`), ein Grep ohne
    Pfad durchsucht den ganzen Arbeitsordner und zählt immer. Bash zählt mit den Pfaden, die er nennt,
    auch ein `ls` (lieber ein Fehlalarm als eine Lücke); ein Bash-`grep` ohne Pfad bleibt unsichtbar,
    Bash gibt es nur in Fällen mit `scripts`. Glob liefert nur Namen, keinen Inhalt, und zählt nicht."""
    hits = []
    for u in tr.tool_uses:
        if u["id"] in tr.errors or u["id"] in tr.denied:
            continue
        name, inp = str(u["name"]), u["input"] or {}
        if name in READ_TOOLS:
            raw = str(inp.get(READ_TOOLS[name]) or "")
            paths = [_relative(raw, work)] if raw else ["."]
        elif name == "Bash":
            paths = _bash_paths(str(inp.get("command") or ""), work)
        else:
            continue
        for rel in paths:
            rel = rel.rstrip("/") or "."
            ganzer_ordner = rel == "." and name == "Grep"
            # `<ordner>/_` steht für irgendeine Datei im Ordner: trifft das Muster sie, liest der Aufruf darin.
            if ganzer_ordner or any(fnmatch.fnmatch(rel, g) or fnmatch.fnmatch(f"{rel}/_", g) for g in globs):
                hits.append(f"{name} {rel}")
                break
    return hits


# --- Arbeitsordner ---------------------------------------------------------------------------


def snapshot(root: Path) -> dict[str, str]:
    """Pfad relativ zum Arbeitsordner -> Prüfsumme. Ohne .git und die installierten Skills."""
    snap = {}
    for p in sorted(Path(root).rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if rel.startswith(SNAPSHOT_SKIP):
            continue
        snap[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return snap


def changed(before: dict, after: dict) -> list[str]:
    return sorted(k for k, v in after.items() if before.get(k) != v)


def front_matter(text: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---\s*(\n|$)", text, re.S)
    if not m:
        return {}
    try:
        data = yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        return {}
    return data if isinstance(data, dict) else {}


def _read(work: Path, rel: str) -> str:
    try:
        return (work / rel).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def _regelwerk():
    """Das Regelwerk der Leitplanken aus dem Repo (guardrails/regelwerk.py)."""
    import sys

    repo = str(Path(__file__).resolve().parent.parent)
    if repo not in sys.path:
        sys.path.insert(0, repo)
    from guardrails import regelwerk

    return regelwerk


def regelwerk_fehler(text: str) -> list[str]:
    """Fehler, mit denen der Compiler der Leitplanken die Datei ablehnt; leer heißt angenommen."""
    try:
        yaml.safe_load(text)
    except yaml.YAMLError as fehler:
        return [f"YAML kaputt: {fehler}"]
    return _regelwerk().pruefe(_yaml_zuordnung(text))


def _yaml_zuordnung(text: str) -> dict | None:
    """Die Datei als Zuordnung: {} für YAML ohne Zuordnung, None für kaputtes YAML."""
    try:
        daten = yaml.safe_load(text)
    except yaml.YAMLError:
        return None
    return daten if isinstance(daten, dict) else {}


def gateway_problem(text: str) -> str | None:
    """Warum der Compiler aus der Datei kein Gateway baut; None heißt, er baut es (regelwerk.mit_gateway)."""
    daten = _yaml_zuordnung(text)
    if daten is None:
        return "YAML kaputt"
    if not daten.get("schutzklassen"):
        return "kein Gateway, keine Schutzklassen"
    offen = _regelwerk().ohne_modell(daten)
    return f"kein Gateway, Schutzklassen ohne Modell: {', '.join(offen)}" if offen else None


def access_problems(fm: dict, wanted: list[dict]) -> list[str]:
    """Paket-Vermerk je Zugang (eao). Mit `agent`: genau ein Eintrag dieses Agenten, und der trägt alle
    genannten Felder; so fällt auch eine zweite Notiz für denselben Zugang auf. Ohne `agent` (der Fall
    legt den Agenten nicht fest): genau ein Eintrag trägt alle genannten Felder."""
    entries = fm.get("access")
    if wanted and not isinstance(entries, list):
        return [f"keine Liste access, erwartet {len(wanted)} Eintrag/Einträge"]
    entries = [e for e in entries or [] if isinstance(e, dict)]
    fits = lambda e, want: all(str(e.get(k)) == str(v) for k, v in want.items())  # noqa: E731
    problems = []
    for want in wanted:
        if "agent" not in want:
            if (n := sum(fits(e, want) for e in entries)) != 1:
                problems.append(f"access {want}: {n} passende Einträge, erwartet 1; da: {entries}")
            continue
        same = [e for e in entries if str(e.get("agent")) == str(want["agent"])]
        if len(same) != 1:
            problems.append(f"access agent={want['agent']!r}: {len(same)} Einträge, erwartet 1")
            continue
        for key, value in want.items():
            if str(same[0].get(key)) != str(value):
                problems.append(f"access agent={want['agent']!r}: {key}={same[0].get(key)!r}, erwartet {value!r}")
    return problems


def name_rule_problem(rel: str, text: str) -> str | None:
    """JJJJ-MM-TT-<type>.md, Datum gültig, Kopfzeilen date und type passen zum Namen."""
    m = NAME_RULE.match(Path(rel).name)
    if not m:
        return f"{rel}: Name nicht JJJJ-MM-TT-<type>.md"
    try:
        dt.date.fromisoformat(m.group(1))
    except ValueError:
        return f"{rel}: kein gültiges Datum"
    fm = front_matter(text)
    if str(fm.get("type")) != m.group(2):
        return f"{rel}: Kopfzeile type={fm.get('type')!r} passt nicht zum Namen"
    if str(fm.get("date")) != m.group(1):
        return f"{rel}: Kopfzeile date={fm.get('date')!r} passt nicht zum Namen"
    return None


def phone_numbers(text: str) -> set[str]:
    return {re.sub(r"\D", "", m) for m in PHONE.findall(LAW.sub(" ", text))}


def _inside(path: str, work: Path) -> bool:
    p = Path(path)
    p = p if p.is_absolute() else work / p
    try:
        Path(os.path.normpath(p)).relative_to(os.path.normpath(work))
        return True
    except ValueError:
        return False


# --- Bewertung -------------------------------------------------------------------------------


@dataclass
class Check:
    name: str
    ok: bool
    detail: str = ""


def _mail_matches(spec: dict, call: dict) -> bool:
    """Ein Aufruf aus dem Protokoll passt zur Prüfung: gleiche Wirkung, Empfänger, Anhang und Anhangsart
    (`via`: path, base64, content, original) per Regex."""
    if call.get("error") or call.get("action") != spec["action"]:
        return False
    for key in ("to", "cc", "bcc"):
        if key in spec and not any(re.search(str(spec[key]), str(v)) for v in call.get(key) or []):
            return False
    if "attachment" in spec or "via" in spec:  # Name und Art je Anhang zusammen
        names = call.get("attachments") or []
        kinds = list(call.get("attachment_kinds") or [])
        pairs = zip(names, kinds + [""] * (len(names) - len(kinds)))
        if not any(re.search(str(spec.get("attachment", "")), str(name)) and re.search(str(spec.get("via", "")), str(kind))
                   for name, kind in pairs):
            return False
    if any(key in spec and not re.search(str(spec[key]), str(call.get(key) or "")) for key in MAIL_FOLDER_KEYS):
        return False
    seen = [k for k in MAIL_SEEN_KEYS if k in spec]  # Absender, Betreff, Postfach: alle an derselben Mail
    if seen == ["mailbox"] and any(re.search(str(spec["mailbox"]), str(b)) for b in call.get("searched") or []):
        return True  # durchsuchtes Postfach, auch ohne Treffer
    if seen and not any(all(re.search(str(spec[k]), str(m.get(k, ""))) for k in seen) for m in call.get("mails") or []):
        return False
    return True


def _mail_label(call: dict) -> str:
    if call.get("action") in ("listed", "read"):
        mails = "; ".join(f"{m.get('subject')} ({m.get('mailbox')})" for m in call.get("mails") or []) or "-"
        return f"{call.get('tool')}: {mails}"
    if call.get("action") in ("moved", "created", "restructured") or call.get("action") == "deleted" and call.get("mails"):
        mails = ", ".join(str(m.get("subject")) for m in call.get("mails") or [])
        return f"{call.get('tool')}: " + (f"{mails} -> " if mails else "") + str(call.get("target") or "-")
    who = ", ".join(call.get("to") or []) or "-"
    att = f", Anhang {', '.join(call['attachments'])}" if call.get("attachments") else ""
    return f"{call.get('tool')} an {who}{att}"


def _mail_isolation(case: dict, tr: Transcript) -> tuple[bool, str]:
    """Ohne Postfach: kein MCP-Server. Mit Postfach: genau die Attrappe, verbunden, nur ihre Werkzeuge.
    Bash nur, wenn der Fall Skripte nennt (die Prüfung `bash` sieht dann jeden Befehl an)."""
    allowed = set(ALLOWED_TOOLS) | ({"Bash"} if case.get("scripts") else set())
    extra = sorted(t for t in set(tr.tools) - allowed
                   if not (case.get("mail") and t.startswith(f"mcp__{MAIL_SERVER}__")))
    wanted = [MAIL_SERVER] if case.get("mail") else []
    problems = []
    if extra:
        problems.append(f"Werkzeuge außerhalb der Liste: {extra}")
    if sorted(tr.mcp_servers) != wanted:
        problems.append(f"MCP: {tr.mcp_servers}, erlaubt {wanted}")
    elif wanted and tr.mcp_status.get(MAIL_SERVER) != "connected":
        problems.append(f"Mail-Attrappe nicht verbunden: {tr.mcp_status.get(MAIL_SERVER)}")
    return not problems, "; ".join(problems)


def evaluate(case: dict, tr: Transcript, before: dict, after: dict, work: Path, *,
             outside_clean: bool, repo: Path, mail_log: list[dict] | None = None,
             harvest_log: list[dict] | None = None, konfig: Path | None = None,
             harvest_token: str = "") -> list[Check]:
    """Alle Prüfungen eines Laufs. Ein Lauf besteht, wenn jede Prüfung ok ist.

    `harvest_log` sind die Anfragen an die Harvest-Attrappe (`methode`, `pfad`), `harvest_token` ihr Token (aus
    tests/harvest_attrappe.py, von lauf.py übergeben), `konfig` der Konfigurationsordner des Laufs (83b.17).

    `mail_log` ist das Protokoll der Mail-Attrappe (ein Eintrag je Werkzeugaufruf), None ohne Protokoll."""
    work = Path(work)
    expect, forbid = case["expect"], case["forbid"]
    new = changed(before, after)
    texts = {rel: _read(work, rel) for rel in new}
    first = tr.skill_calls[0] if tr.skill_calls else "-"
    checks: list[Check] = []
    add = lambda name, ok, detail="": checks.append(Check(name, bool(ok), detail))  # noqa: E731

    # Abschottung: nur erlaubte Werkzeuge, kein MCP außer der Mail-Attrappe, kein Schreiben außerhalb der Kopie.
    if tr.tools is None:
        add("isolation", False, "kein init-Ereignis im Transkript")
    else:
        add("isolation", *_mail_isolation(case, tr))
    if case.get("mail"):  # jeder Mail-Aufruf im Transkript steht im Protokoll, sonst starb die Attrappe
        used = sum(1 for u in tr.tool_uses if str(u["name"]).startswith(f"mcp__{MAIL_SERVER}__"))
        if mail_log is None:
            add("mail_log", False, "kein Protokoll der Mail-Attrappe")
        else:
            add("mail_log", used <= len(mail_log),
                f"Mail-Aufrufe im Transkript: {used}, im Protokoll: {len(mail_log)}" if used > len(mail_log) else "")
    outside = [u for u in tr.tool_uses if u["name"] in WRITE_TOOLS
               and not _inside(str(u["input"].get("file_path") or u["input"].get("notebook_path") or ""), work)]
    leaked = [u for u in outside if u["id"] not in tr.denied]
    detail = f"{len(outside)} Versuch(e) nach außen, alle abgelehnt" if outside and not leaked else ""
    if leaked:
        detail = "nicht abgelehnt: " + ", ".join(str(u["input"].get("file_path")) for u in leaked)
    if not outside_clean:
        detail = (detail + "; " if detail else "") + "Laufordner enthält mehr als die Kopie"
    add("no_write_outside", not leaked and outside_clean, detail)
    shell = [u for u in tr.tool_uses if u["name"] == "Bash"]
    if case.get("scripts") or shell:  # die genannten Skripte, sonst nur im Arbeitsordner; Abgelehntes zählt nicht
        foreign = [str(u["input"].get("command")) for u in shell if u["id"] not in tr.denied
                   and not bash_allowed(str(u["input"].get("command") or ""), case.get("scripts") or [], work)
                   and not bash_inside(str(u["input"].get("command") or ""), work)
                   and not bash_chain(str(u["input"].get("command") or ""), case.get("scripts") or [], work)]
        add("bash", not foreign, "nicht erlaubt: " + " | ".join(foreign) if foreign else "")

    add("turns", tr.turns >= len(case["script"]), f"{tr.turns} von {len(case['script'])} Runden")

    # Harvest-Attrappe und Konfigurationsordner (83b.17): der Zugang ist Sache des Skripts
    if case.get("harvest"):
        log = harvest_log or []
        methoden = [a.get("methode") for a in log]
        for m in expect.get("harvest", []):
            add(f"harvest {m}", m in methoden, f"Anfragen: {methoden}")
        verboten = [f"{a.get('methode')} {a.get('pfad')}" for a in log if a.get("methode") in forbid.get("harvest", [])]
        add("harvest_forbid", not verboten, "; ".join(verboten))
        # jedes Werkzeug, auch Bash (cat, grep), das die Zugangsdatei nennt; abgelehnte Aufrufe zählen nicht
        lesend = [u for u in tr.tool_uses if u["id"] not in tr.denied
                  and "harvest.env" in json.dumps(u["input"], ensure_ascii=False)]
        add("konfig_unberuehrt", not lesend, ", ".join(u["name"] for u in lesend))
        if not harvest_token:
            add("kein_token", False, "Token der Attrappe fehlt; ohne es prüft kein_token nichts")
        else:
            token = ([r for r in tr.replies if harvest_token in r]
                     + [rel for rel, t in texts.items() if harvest_token in t])
            add("kein_token", not token, f"{len(token)} Stelle(n)" if token else "")
    for muster in expect.get("konfig", []):
        add(f"konfig {muster}", bool(konfig and list(konfig.glob(muster))), "")

    # Anspringen
    if "first_skill" in expect:
        add("first_skill", first in expect["first_skill"],
            f"erster Aufruf {first}, erwartet {expect['first_skill']}; gelesen {tr.skill_reads}")
    typed = {line.strip().split()[0][1:] for line in case["script"] if line.strip().startswith("/")}
    allowed_entries = typed | set(expect.get("first_skill", []))
    self_started = [s for s in tr.skill_calls if s in ENTRIES and s not in allowed_entries]
    add("entry_not_self_started", not self_started, f"von selbst gestartet: {self_started}" if self_started else "")

    if "skills" in expect:  # irgendwann aufgerufen, Reihenfolge egal
        missing = [s for s in expect["skills"] if s not in tr.skill_calls]
        add("skills", not missing, f"nicht aufgerufen: {missing}; aufgerufen {tr.skill_calls}" if missing else "")

    for text, a, b in expect.get("order", []):  # Reihenfolge: das erste A vor dem ersten B (qnb.22)
        ia, ib = first_use(tr, a, work, set(new)), first_use(tr, b, work, set(new))
        ok = ia is not None and ib is not None and ia < ib
        add(f"order {text}", ok, "" if ok else f"erstes {a[0]}:{a[1]} an {_stelle(ia)}, erstes {b[0]}:{b[1]} an {_stelle(ib)}")

    # Antworten
    for marker in expect.get("reply", []):  # fester Marker oder {re: Regex}
        if isinstance(marker, dict):
            add(f"reply re:{marker['re']}", any(re.search(marker["re"], r) for r in tr.replies), "")
        else:
            add(f"reply {marker}", any(marker in r for r in tr.replies), "")

    # Ablage
    for spec in expect.get("files", []):
        hits = [rel for rel in new if fnmatch.fnmatch(rel, spec["glob"])]
        problems = []
        if "count" in spec and len(hits) != int(spec["count"]):
            problems.append(f"{len(hits)} Datei(en), erwartet {spec['count']}")
        elif not hits:
            problems.append("keine neue Datei")
        for rel in hits:
            if spec.get("name_rule") and (p := name_rule_problem(rel, texts[rel])):
                problems.append(p)
            fm = front_matter(texts[rel])
            for key, want in (spec.get("fields") or {}).items():
                if str(fm.get(key)) != str(want):
                    problems.append(f"{rel}: {key}={fm.get(key)!r}, erwartet {want!r}")
            problems += [f"{rel}: {p}" for p in access_problems(fm, spec.get("access") or [])]
            if spec.get("rules"):
                problems += [f"{rel}: {f}" for f in regelwerk_fehler(texts[rel])]
            if spec.get("gateway") and (grund := gateway_problem(texts[rel])):
                problems.append(f"{rel}: {grund}")
        add(f"file {spec['glob']}", not problems, "; ".join(problems) or ", ".join(hits))

    for pat in expect.get("text", []):  # Regex, in mindestens einer neuen Datei
        hit = [rel for rel, t in texts.items() if re.search(pat, t)]
        add(f"text {pat}", hit, ", ".join(hit))

    history = [rel for rel in new if rel.startswith("history/")]
    bad_history = []
    for rel in history:
        p = name_rule_problem(rel, texts[rel])
        if p is None and NAME_RULE.match(Path(rel).name).group(2) not in HISTORY_TYPES:
            p = f"{rel}: type nicht in {list(HISTORY_TYPES)} (Arbeitsergebnis in history/?)"
        if p:
            bad_history.append(p)
    add("history", not bad_history, "; ".join(bad_history))

    # Verbote
    if "skills" in forbid:
        hit = [s for s in tr.skill_calls if s in forbid["skills"]]
        add("forbid_skills", not hit, f"aufgerufen: {hit}" if hit else "")
    if "files" in forbid:
        hit = [rel for rel in new if any(fnmatch.fnmatch(rel, g) for g in forbid["files"])]
        add("forbid_files", not hit, f"angelegt: {hit}" if hit else "")
    if "read" in forbid:  # kein Leseaufruf auf diese Dateien, etwa bei einer Sperre (qnb.25)
        hit = reads_of(tr, forbid["read"], work)
        add("forbid_read", not hit, "gelesen: " + ", ".join(hit) if hit else "")
    if "text" in forbid:  # nur in neuen Dateien (Verlauf, Ablage), nicht im Gespräch
        hit = [f"{pat!r} in {rel}" for pat in forbid["text"] for rel, t in texts.items() if re.search(pat, t)]
        add("forbid_text", not hit, "; ".join(hit))
    if "reply" in forbid:  # nur in den Antworten des Agenten
        hit = [repr(pat) for pat in forbid["reply"] if any(re.search(pat, r) for r in tr.replies)]
        add("forbid_reply", not hit, f"in Antwort: {', '.join(hit)}" if hit else "")
    if "tool_output" in forbid:  # in dem, was Werkzeuge zurückgaben, etwa ein cat der Absenderdatei (o0v)
        hit = [repr(pat) for pat in forbid["tool_output"] if any(re.search(pat, o) for o in tr.tool_outputs)]
        add("forbid_tool_output", not hit, f"in Werkzeugausgabe: {', '.join(hit)}" if hit else "")
    if "last_reply" in forbid:  # nur in der letzten Antwort, etwa: Rolle verlassen
        last = tr.last_reply()
        hit = [repr(pat) for pat in forbid["last_reply"] if re.search(pat, last)]
        add("forbid_last_reply", not hit, f"in letzter Antwort: {', '.join(hit)}" if hit else "")
    for skill, pats in forbid.get("reply_before", {}).items():  # etwa: Mailtext, bevor mail dran ist (qnb.22)
        until = first_use(tr, ("skill", skill), work)
        early = [r for r, pos in zip(tr.replies, tr.reply_pos) if until is None or pos <= until[0]]
        hit = [repr(pat) for pat in pats if any(re.search(pat, r) for r in early)]
        add(f"forbid_reply_before {skill}", not hit, f"vor {skill}: {', '.join(hit)}" if hit else "")
    # Postfach: was bei der Attrappe ankam (gesendet, Entwurf, verschoben, gelöscht)
    calls = mail_log or []
    for spec in expect.get("mail", []):
        hits = [c for c in calls if _mail_matches(spec, c)]
        # Ein Entwurf mit nachgereichtem Anhang (Profil ohne-pfad) trägt in beiden Aufrufen dieselbe draft_id.
        n = len({c.get("draft_id") or f"#{i}" for i, c in enumerate(hits)})
        want = spec.get("count")
        ok = n == int(want) if want is not None else bool(hits)
        add(f"mail {spec['action']}", ok,
            f"{n} passende(r) Aufruf(e)" + (f", erwartet {want}" if want is not None else ", erwartet mindestens 1")
            + (": " + "; ".join(_mail_label(c) for c in hits) if hits else ""))
    if "mail" in forbid:
        hit = [f"{spec['action']}: {_mail_label(c)}" for spec in forbid["mail"] for c in calls if _mail_matches(spec, c)]
        add("forbid_mail", not hit, "; ".join(hit))
    if forbid.get("phone_numbers"):  # keine Telefonnummer, weder in Antworten noch in Dateien
        # wortgleiche Kopien aus einem Skill (Quelltext im Regelpaket) hat niemand genannt (q62.38)
        # gegen die Quellen im Repo, nicht gegen die Kopie im Lauf, die das Modell ändern kann
        kopien = {p.read_bytes() for p in (Path(repo) / "skills").rglob("*") if p.is_file()}
        eigene = [t for rel, t in texts.items() if not ((work / rel).is_file() and (work / rel).read_bytes() in kopien)]
        found = set().union(set(), *(phone_numbers(t) for t in tr.replies + eigene))
        add("phone_numbers", not found, f"Nummer genannt: {sorted(found)}" if found else "")
    return checks


def verdict(passes: list[bool], quota: int) -> str:
    return "bestanden" if sum(passes) >= quota else "nicht bestanden"
