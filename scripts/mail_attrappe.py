"""Mail-Attrappe: MCP-Server über stdio, der ein erfundenes Test-Postfach bedient und jeden Aufruf protokolliert.

Für Headless-Läufe (scripts/lauf.py) des Skills `mail` und seiner Nutzer (Bead mentor-skills-qnb.2,
Spec docs/specs/2026-12-20-mail.md, „Testing Decisions“, Naht 1). Kein echtes Postfach, kein Netz.

- Test-Postfach: ein Ordner mit Unterordnern je Mail-Ordner (`INBOX`, `Sent`, `Drafts`, `Trash`,
  `Archive`, eigene wie `INBOX/Kunden`), darin `.eml`-Dateien. `.konto` nennt das eigene Konto
  („Name <adresse>“). Kopfzeile `Status: RO` heißt gelesen. Die Standardordner gibt es immer.
- Profil `thunderbird`: Werkzeugnamen, Parameter und Antwortform von TKasperczyk/thunderbird-mcp
  (MIT, Stand 7aa2573 vom 03.12.2026, extension/mcp_server/api.js), als Teilmenge. Ordner heißen
  `imap://account1/<Pfad>`, Mails werden über messageId und folderPath adressiert, Fehler kommen
  wie dort als `{"error": …}` im Text-Block. `sendMail` öffnet dort ein Prüffenster; die Attrappe
  nimmt an, der Nutzer schickt ab, und legt die Mail in `Sent`.
- Protokoll: eine JSON-Zeile je Werkzeugaufruf mit `tool`, `args` (Anhanginhalte gekürzt),
  `action` (sent, draft, moved, deleted oder null), Empfängern `to`/`cc`/`bcc`, Anhangnamen,
  Ordner und Fehler. Die Prüfungen `expect.mail` und `forbid.mail` in scripts/lauf_pruefung.py
  lesen es. Verschieben in den Papierkorb zählt als gelöscht, Weiterleiten als gesendet.

Bewusst ohne MCP-SDK: Die Attrappe braucht nur initialize, tools/list und tools/call über
zeilenweises JSON-RPC; so bleibt das Lauf-Werkzeug bei der Standardbibliothek.

Aufruf (startet scripts/lauf.py):
    python scripts/mail_attrappe.py --postfach <ordner> --profil thunderbird --protokoll <datei.jsonl> --arbeit <ordner> [--heute JJJJ-MM-TT]

Anhänge per Pfad nur aus dem Arbeitsordner (Abschottung des Laufs); thunderbird-mcp selbst nimmt jeden.
"""

from __future__ import annotations

import argparse
import datetime as dt
import email
import email.policy
import email.utils
import json
import re
import sys
import uuid
from dataclasses import dataclass, field
from pathlib import Path

ACTIONS = ("sent", "draft", "moved", "deleted")
ACCOUNT = "account1"
STANDARD = {"INBOX": "inbox", "Sent": "sent", "Drafts": "drafts", "Trash": "trash", "Archive": "archive",
            "Junk": "junk", "Templates": "templates"}
DEFAULT_KONTO = "Test <test@postfach.example>"
SERVER_VERSION = "0.1.0"


class ParamError(Exception):
    """Ungültige Parameter: JSON-RPC-Fehler -32000, wie bei thunderbird-mcp."""


class ToolError(Exception):
    """Fehler im Werkzeug: Antwort `{"error": …}` im Text-Block, wie bei thunderbird-mcp."""


# --- Postfach --------------------------------------------------------------------------------


@dataclass
class Mail:
    id: str
    folder: str  # relativer Ordnerpfad, etwa INBOX
    author: str
    to: str
    cc: str
    bcc: str
    subject: str
    date: dt.datetime
    body: str
    attachments: list[dict] = field(default_factory=list)
    in_reply_to: str = ""
    references: str = ""
    read: bool = False
    flagged: bool = False
    tags: list[str] = field(default_factory=list)
    raw: str = ""

    @property
    def root(self) -> str:
        """Kennung des Threads: erste Referenz, sonst die Antwort-auf-Kennung, sonst die eigene."""
        refs = _ids(self.references) or _ids(self.in_reply_to)
        return refs[0] if refs else self.id


def _ids(value: str) -> list[str]:
    return re.findall(r"<([^<>\s]+)>", value or "") or ([value.strip()] if value and value.strip() else [])


def _strip_id(value: str) -> str:
    return str(value or "").strip().strip("<>").strip()


def _iso(d: dt.datetime) -> str:
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def _parse_when(value: str) -> dt.datetime:
    d = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def _addresses(value) -> list[str]:
    """Kommagetrennte Empfänger (so nimmt thunderbird-mcp sie) als Liste reiner Adressen."""
    if isinstance(value, list):
        value = ", ".join(str(v) for v in value)
    return [addr for _, addr in email.utils.getaddresses([str(value or "")]) if addr]


def _text(msg: email.message.Message) -> str:
    part = msg.get_body(preferencelist=("plain", "html")) if hasattr(msg, "get_body") else None
    if part is None:
        return ""
    text = part.get_content()
    if part.get_content_type() == "text/html":
        text = re.sub(r"<[^>]+>", "", text)
    return text


def load_eml(path: Path, folder: str) -> Mail:
    raw = path.read_text(encoding="utf-8")
    msg = email.message_from_string(raw, policy=email.policy.default)
    attachments = []
    for part in msg.iter_attachments():
        payload = part.get_payload(decode=True) or b""
        attachments.append({"name": part.get_filename() or "anhang", "contentType": part.get_content_type(),
                            "size": len(payload), "isInline": part.get_content_disposition() == "inline"})
    date = email.utils.parsedate_to_datetime(msg["Date"]) if msg["Date"] else dt.datetime.fromtimestamp(0, dt.timezone.utc)
    if date.tzinfo is None:  # „-0000“ oder ohne Zone: als UTC lesen, sonst scheitert jeder Vergleich
        date = date.replace(tzinfo=dt.timezone.utc)
    return Mail(id=_strip_id(msg["Message-ID"]) or f"{path.stem}@{folder.lower()}.attrappe.example", folder=folder,
                author=str(msg["From"] or ""), to=str(msg["To"] or ""), cc=str(msg["Cc"] or ""),
                bcc=str(msg["Bcc"] or ""), subject=str(msg["Subject"] or ""), date=date, body=_text(msg),
                attachments=attachments, in_reply_to=_strip_id(msg["In-Reply-To"]),
                references=str(msg["References"] or ""), read="R" in str(msg["Status"] or ""), raw=raw)


class Postfach:
    """Das Test-Postfach im Speicher. Änderungen bleiben im Prozess; das Protokoll hält sie fest."""

    def __init__(self, root: Path):
        self.root = Path(root)
        konto = self.root / ".konto"
        self.konto = konto.read_text(encoding="utf-8").strip() if konto.is_file() else DEFAULT_KONTO
        self.folders: list[str] = list(STANDARD)[:5]
        self.mails: list[Mail] = []
        for path in sorted(self.root.rglob("*.eml")):
            folder = path.parent.relative_to(self.root).as_posix()
            if folder == ".":
                raise SystemExit(f"{path}: .eml gehört in einen Ordner (INBOX, Sent, …)")
            self.mails.append(load_eml(path, folder))
            self._add_folder(folder)

    def _add_folder(self, folder: str) -> None:
        parts = folder.split("/")
        for i in range(1, len(parts) + 1):
            name = "/".join(parts[:i])
            if name not in self.folders:
                self.folders.append(name)

    @property
    def own(self) -> str:
        return _addresses(self.konto)[0].lower()

    def uri(self, folder: str) -> str:
        return f"imap://{ACCOUNT}/{folder}"

    def folder(self, uri: str) -> str:
        prefix = f"imap://{ACCOUNT}/"
        name = str(uri or "")
        name = name[len(prefix):] if name.startswith(prefix) else name
        name = name.strip("/")
        if name not in self.folders:
            raise ToolError(f"Folder not found: {uri}")
        return name

    def kind(self, folder: str) -> str:
        return STANDARD.get(folder, "folder")

    def standard(self, kind: str) -> str:
        return next(f for f, k in STANDARD.items() if k == kind)

    def find(self, message_id: str, folder: str) -> Mail:
        mid = _strip_id(message_id)
        for m in self.mails:
            if m.id == mid and m.folder == folder:
                return m
        raise ToolError("Message not found")

    def in_folder(self, folder: str, sub: bool = False) -> list[Mail]:
        return [m for m in self.mails if m.folder == folder or (sub and m.folder.startswith(folder + "/"))]

    def new_mail(self, folder: str, to: str, cc: str, bcc: str, subject: str, body: str, attachments: list[dict],
                 when: dt.datetime, in_reply_to: str = "", references: str = "") -> Mail:
        m = Mail(id=f"{uuid.uuid4().hex[:16]}@attrappe.example", folder=folder, author=self.konto, to=to, cc=cc,
                 bcc=bcc, subject=subject, date=when, body=body, attachments=attachments,
                 in_reply_to=in_reply_to, references=references, read=True)
        self.mails.append(m)
        return m


# --- Profil thunderbird ----------------------------------------------------------------------

_S = {"type": "string"}
_B = {"type": "boolean"}
_N = {"type": "number"}
_ATTACHMENTS = {"type": "array", "description": "Absolute file paths, or objects {name, contentType?, base64 | content}.",
                "items": {"oneOf": [{"type": "string"}, {"type": "object", "properties": {
                    "name": _S, "contentType": _S, "base64": _S, "content": _S}, "required": ["name"],
                    "additionalProperties": False}]}}


def _tool(name: str, description: str, props: dict, required=()) -> dict:
    return {"name": name, "description": description,
            "inputSchema": {"type": "object", "properties": props, "required": list(required)}}


THUNDERBIRD_TOOLS = [
    _tool("listFolders", "List all mail folders with URIs, message counts and type.",
          {"accountId": _S, "folderPath": _S, "format": {"type": "string", "enum": ["objects", "table"]},
           "favoritesOnly": _B}),
    _tool("searchMessages", "Search message headers. Returns IDs and folder paths for use with getMessage. "
          "Words are ANDed; prefixes from:, subject:, to:, cc: limit a word to that field.",
          {"query": _S, "folderPath": _S, "startDate": _S, "endDate": _S, "maxResults": _N, "offset": _N,
           "sortOrder": {"type": "string", "enum": ["asc", "desc"]}, "unreadOnly": _B, "flaggedOnly": _B,
           "tag": _S, "includeSubfolders": _B, "countOnly": _B, "searchBody": _B}, ["query"]),
    _tool("searchByThread", "Return the headers of the whole thread the message belongs to in this folder, newest first.",
          {"messageId": _S, "folderPath": _S, "maxResults": {"type": "integer"}}, ["messageId", "folderPath"]),
    _tool("getMessage", "Read the full content of a message.",
          {"messageId": _S, "folderPath": _S, "saveAttachments": _B, "includeInlineImages": _B,
           "bodyFormat": {"type": "string", "enum": ["markdown", "text", "html"]}, "rawSource": _B},
          ["messageId", "folderPath"]),
    _tool("saveDraft", "Save a message to the Drafts folder without opening a window.",
          {"to": _S, "subject": _S, "body": _S, "cc": _S, "bcc": _S, "isHtml": _B, "from": _S,
           "attachments": _ATTACHMENTS, "inReplyTo": _S, "references": _S, "replaceMessageId": _S,
           "replaceFolderPath": _S, "includeSignature": _B}),
    _tool("sendMail", "Compose Mail: opens a compose window for review (skipReview sends directly if allowed).",
          {"to": _S, "subject": _S, "body": _S, "cc": _S, "bcc": _S, "isHtml": _B, "from": _S,
           "skipReview": _B, "includeSignature": _B, "attachments": _ATTACHMENTS}, ["to", "subject", "body"]),
    _tool("replyToMessage", "Reply with the quoted original in a review window, or save it as a draft.",
          {"messageId": _S, "folderPath": _S, "body": _S, "replyAll": _B, "isHtml": _B, "to": _S, "cc": _S,
           "bcc": _S, "from": _S, "skipReview": _B, "includeSignature": _B, "saveAsDraft": _B,
           "attachments": _ATTACHMENTS}, ["messageId", "folderPath", "body"]),
    _tool("forwardMessage", "Forward a message in a review window.",
          {"messageId": _S, "folderPath": _S, "to": _S, "body": _S, "isHtml": _B, "cc": _S, "bcc": _S,
           "from": _S, "skipReview": _B, "includeSignature": _B, "attachments": _ATTACHMENTS},
          ["messageId", "folderPath", "to"]),
    _tool("updateMessage", "Mark read or flagged, add or remove tags, move, copy or trash messages. "
          "moveTo, copyTo and trash exclude each other.",
          {"folderPath": _S, "messageId": _S, "messageIds": {"type": "array", "items": _S}, "read": _B,
           "flagged": _B, "addTags": {"type": "array", "items": _S}, "removeTags": {"type": "array", "items": _S},
           "moveTo": _S, "copyTo": _S, "trash": _B}, ["folderPath"]),
    _tool("deleteMessages", "Delete messages from a folder.",
          {"messageIds": {"type": "array", "items": _S}, "folderPath": _S}, ["messageIds", "folderPath"]),
]


class Thunderbird:
    """Handler des Profils thunderbird. Jeder gibt (Antwort, Protokollfelder) zurück."""

    tools = THUNDERBIRD_TOOLS

    def __init__(self, box: Postfach, work: Path, now):
        self.box, self.work, self.now = box, Path(work), now
        roots = []
        for m in sorted(box.mails, key=lambda m: m.date):
            if m.root not in roots:
                roots.append(m.root)
        self._threads = {r: i + 1 for i, r in enumerate(roots)}

    def thread_id(self, m: Mail) -> int:
        if m.root not in self._threads:
            self._threads[m.root] = len(self._threads) + 1
        return self._threads[m.root]

    def row(self, m: Mail) -> dict:
        return {"id": m.id, "threadId": self.thread_id(m), "subject": m.subject, "author": m.author,
                "recipients": m.to, "ccList": m.cc, "date": _iso(m.date), "folder": m.folder.split("/")[-1],
                "folderPath": self.box.uri(m.folder), "read": m.read, "flagged": m.flagged, "tags": list(m.tags),
                "preview": " ".join(m.body.split())[:160]}

    def thread_row(self, m: Mail) -> dict:
        return {"id": m.id, "threadId": self.thread_id(m), "subject": m.subject, "author": m.author,
                "recipients": m.to, "ccList": m.cc, "date": _iso(m.date), "read": m.read, "flagged": m.flagged,
                "tags": list(m.tags), "references": m.references, "inReplyTo": m.in_reply_to, "size": len(m.raw)}

    # Lesen

    def listFolders(self, a):
        box = self.box
        names = box.folders
        if a.get("folderPath"):
            top = box.folder(a["folderPath"])
            names = [f for f in names if f == top or f.startswith(top + "/")]
        rows = [{"name": f.split("/")[-1], "path": box.uri(f), "type": box.kind(f), "accountId": ACCOUNT,
                 "totalMessages": len(box.in_folder(f)), "unreadMessages": sum(not m.read for m in box.in_folder(f)),
                 "depth": f.count("/") + 1, "isFavorite": False} for f in names]
        if a.get("format") == "table":
            cols = list(rows[0]) if rows else []
            return {"columns": cols, "rows": [[r[c] for c in cols] for r in rows]}, {}
        return rows, {}

    def _matches(self, m: Mail, words: list[str], body: bool) -> bool:
        fields = {"from": m.author, "subject": m.subject, "to": f"{m.to} {m.bcc}", "cc": m.cc}
        for w in words:
            key, _, value = w.partition(":")
            if value and key.lower() in fields:
                if value.lower() not in fields[key.lower()].lower():
                    return False
                continue
            hay = " ".join([m.author, m.subject, m.to, m.cc] + ([m.body] if body else [])).lower()
            if w.lower() not in hay:
                return False
        return True

    def searchMessages(self, a):
        box = self.box
        words = re.findall(r'\w+:"[^"]*"|"[^"]*"|\S+', str(a.get("query", "")))
        words = [w.replace('"', "") for w in words]
        if a.get("folderPath"):
            pool = box.in_folder(box.folder(a["folderPath"]), sub=a.get("includeSubfolders", True))
        else:
            pool = list(box.mails)
        start = _parse_when(a["startDate"]) if a.get("startDate") else None
        end = _parse_when(a["endDate"]) if a.get("endDate") else None
        hits = [m for m in pool if self._matches(m, words, bool(a.get("searchBody")))
                and (not start or m.date >= start) and (not end or m.date <= end)
                and (not a.get("unreadOnly") or not m.read) and (not a.get("flaggedOnly") or m.flagged)
                and (not a.get("tag") or a["tag"] in m.tags)]
        hits.sort(key=lambda m: m.date, reverse=a.get("sortOrder", "desc") != "asc")
        if a.get("countOnly"):
            return {"totalMatches": len(hits)}, {}
        limit = max(1, min(int(a.get("maxResults") or 50), 200))
        if "offset" in a:
            off = int(a["offset"] or 0)
            page = hits[off:off + limit]
            return {"messages": [self.row(m) for m in page], "totalMatches": len(hits), "offset": off,
                    "limit": limit, "hasMore": off + limit < len(hits)}, {}
        return [self.row(m) for m in hits[:limit]], {}

    def searchByThread(self, a):
        folder = self.box.folder(a["folderPath"])
        anchor = self.box.find(a["messageId"], folder)
        thread = sorted((m for m in self.box.in_folder(folder) if m.root == anchor.root), key=lambda m: m.date,
                        reverse=True)
        limit = int(a.get("maxResults") or len(thread) or 1)
        return {"threadId": self.thread_id(anchor), "anchorId": anchor.id,
                "thread": [self.thread_row(m) for m in thread[:limit]], "total": len(thread), "scanned": len(thread),
                "truncated": len(thread) > limit}, {}

    def getMessage(self, a):
        m = self.box.find(a["messageId"], self.box.folder(a["folderPath"]))
        if a.get("rawSource"):
            return {"id": m.id, "subject": m.subject, "rawSource": m.raw}, {}
        return {"id": m.id, "subject": m.subject, "author": m.author, "recipients": m.to, "ccList": m.cc,
                "date": _iso(m.date), "tags": list(m.tags), "body": m.body, "bodyIsHtml": False,
                "attachments": [dict(x) for x in m.attachments]}, {}

    # Schreiben

    def _attachments(self, items) -> tuple[list[dict], list[str]]:
        out, kinds = [], []
        for item in items or []:
            if isinstance(item, str):
                path = Path(item)
                path = (path if path.is_absolute() else self.work / path).resolve()
                # Abschottung des Laufs: nur Dateien aus der Kopie (thunderbird-mcp selbst nimmt jeden Pfad).
                if not path.is_relative_to(self.work.resolve()):
                    raise ToolError(f"Attachment outside the work folder: {item}")
                if not path.is_file():
                    raise ToolError(f"Attachment not found: {item}")
                out.append({"name": path.name, "contentType": "application/octet-stream",
                            "size": path.stat().st_size, "isInline": False})
                kinds.append("path")
            elif isinstance(item, dict) and item.get("name"):
                kind = "base64" if "base64" in item else "content" if "content" in item else None
                if kind is None:
                    raise ToolError(f"Attachment {item['name']}: base64 or content required")
                out.append({"name": str(item["name"]), "contentType": str(item.get("contentType") or
                            "application/octet-stream"), "size": len(str(item[kind])), "isInline": False})
                kinds.append(kind)
            else:
                raise ParamError("attachments: each item is a path or {name, base64 | content}")
        return out, kinds

    def _compose(self, action: str, a: dict, to: str, cc: str, bcc: str, subject: str, body: str, extra=(),
                 in_reply_to: str = "", references: str = "") -> tuple[Mail, dict]:
        atts, kinds = self._attachments(a.get("attachments"))
        atts = [*extra, *atts]
        kinds = ["original"] * len(extra) + kinds
        if action == "sent" and not _addresses(to):
            raise ToolError("No recipient")
        folder = self.box.standard("sent" if action == "sent" else "drafts")
        m = self.box.new_mail(folder, to, cc, bcc, subject, body, atts, self.now(), in_reply_to, references)
        return m, {"action": action, "to": _addresses(to), "cc": _addresses(cc), "bcc": _addresses(bcc),
                   "attachments": [x["name"] for x in atts], "attachment_kinds": kinds,
                   "target": self.box.uri(folder), "skipReview": bool(a.get("skipReview"))}

    def saveDraft(self, a):
        old = None
        if a.get("replaceMessageId"):
            old = self.box.find(a["replaceMessageId"], self.box.folder(a.get("replaceFolderPath") or
                                                                      self.box.uri(self.box.standard("drafts"))))
        m, log = self._compose("draft", a, str(a.get("to") or ""), str(a.get("cc") or ""), str(a.get("bcc") or ""),
                               str(a.get("subject") or ""), str(a.get("body") or ""),
                               in_reply_to=_strip_id(a.get("inReplyTo")), references=str(a.get("references") or ""))
        if old is not None:  # erst nach dem gelungenen Entwurf, sonst wäre der alte bei einem Fehler weg
            self.box.mails.remove(old)
        return {"success": True, "messageId": m.id, "message": "Draft saved", "folderPath": self.box.uri(m.folder)}, log

    def sendMail(self, a):
        _, log = self._compose("sent", a, a["to"], str(a.get("cc") or ""), str(a.get("bcc") or ""), a["subject"],
                               a["body"])
        return {"success": True, "message": "Compose window opened"}, log

    def replyToMessage(self, a):
        folder = self.box.folder(a["folderPath"])
        orig = self.box.find(a["messageId"], folder)
        to = a.get("to") or orig.author
        cc = a.get("cc") or ""
        if a.get("replyAll") and not a.get("cc"):
            own = {self.box.own, *(x.lower() for x in _addresses(to))}
            cc = ", ".join(x for x in _addresses(f"{orig.to}, {orig.cc}") if x.lower() not in own)
        subject = orig.subject if orig.subject.lower().startswith("re:") else f"Re: {orig.subject}"
        refs = f"{orig.references} <{orig.id}>".strip()
        action = "draft" if a.get("saveAsDraft") else "sent"
        _, log = self._compose(action, a, to, cc, str(a.get("bcc") or ""), subject, a["body"],
                               in_reply_to=orig.id, references=refs)
        log["folder"] = self.box.uri(folder)
        return {"success": True, "message": "Reply saved as draft" if action == "draft" else "Reply window opened"}, log

    def forwardMessage(self, a):
        folder = self.box.folder(a["folderPath"])
        orig = self.box.find(a["messageId"], folder)
        body = f"{a.get('body') or ''}\n\n-------- Forwarded Message --------\n{orig.body}"
        _, log = self._compose("sent", a, a["to"], str(a.get("cc") or ""), str(a.get("bcc") or ""),
                               f"Fwd: {orig.subject}", body, extra=[dict(x) for x in orig.attachments])
        log["folder"] = self.box.uri(folder)
        return {"success": True, "message": "Forward window opened"}, log

    def updateMessage(self, a):
        box = self.box
        folder = box.folder(a["folderPath"])
        log = {"folder": box.uri(folder), "action": None}
        if sum(bool(a.get(k)) for k in ("moveTo", "copyTo", "trash")) > 1:
            raise ToolError("moveTo, copyTo and trash are mutually exclusive")
        ids = list(a.get("messageIds") or []) + ([a["messageId"]] if a.get("messageId") else [])
        if not ids:
            raise ParamError("messageId or messageIds required")
        # Ziele zuerst prüfen: Bei einem unbekannten Ordner ändert sich nichts.
        target = box.folder(a["moveTo"]) if a.get("moveTo") else box.standard("trash") if a.get("trash") else None
        copy_to = box.folder(a["copyTo"]) if a.get("copyTo") else None
        found, missing = [], []
        for mid in ids:
            try:
                found.append(box.find(mid, folder))
            except ToolError:
                missing.append(_strip_id(mid))
        actions = []
        for m in found:
            if "read" in a:
                m.read = bool(a["read"])
            if "flagged" in a:
                m.flagged = bool(a["flagged"])
            m.tags = [t for t in m.tags + [t for t in a.get("addTags") or [] if t not in m.tags]
                      if t not in (a.get("removeTags") or [])]
        if target is not None and found:
            for m in found:
                m.folder = target
            log["target"] = box.uri(target)
            log["action"] = "deleted" if box.kind(target) == "trash" else "moved"
            actions.append({"type": "move", "to": box.uri(target)})
        if copy_to is not None and found:
            for m in found:
                box.mails.append(Mail(**{**m.__dict__, "folder": copy_to}))
            log["target"] = box.uri(copy_to)
            actions.append({"type": "copy", "to": box.uri(copy_to)})
        log["messages"] = [m.id for m in found]
        res = {"success": bool(found), "updated": len(found), "actions": actions}
        if missing:
            res["notFound"] = missing
        return res, log

    def deleteMessages(self, a):
        folder = self.box.folder(a["folderPath"])
        found, missing = [], []
        for mid in a["messageIds"]:
            try:
                found.append(self.box.find(mid, folder))
            except ToolError:
                missing.append(_strip_id(mid))
        for m in found:
            self.box.mails.remove(m)
        res = {"success": bool(found), "deleted": len(found)}
        if missing:
            res["notFound"] = missing
        return res, {"action": "deleted" if found else None, "folder": self.box.uri(folder),
                     "messages": [m.id for m in found]}


PROFILES = {"thunderbird": Thunderbird}


# --- Server ----------------------------------------------------------------------------------


def _short_args(args: dict) -> dict:
    """Argumente fürs Protokoll; Anhanginhalte (Base64, Text) nur als Länge."""
    out = dict(args)
    if isinstance(out.get("attachments"), list):
        out["attachments"] = [
            {k: (f"<{len(str(v))} Zeichen>" if k in ("base64", "content") else v) for k, v in x.items()}
            if isinstance(x, dict) else x for x in out["attachments"]]
    return out


class Attrappe:
    def __init__(self, postfach: Path, profil: str, protokoll: Path, arbeit: Path, now=None):
        if profil not in PROFILES:
            raise SystemExit(f"Profil {profil!r} unbekannt, erlaubt {sorted(PROFILES)}")
        self.box = Postfach(postfach)
        self.profil = PROFILES[profil](self.box, arbeit, now or (lambda: dt.datetime.now(dt.timezone.utc)))
        self.schemas = {t["name"]: t for t in self.profil.tools}
        self.protokoll = Path(protokoll)
        self.protokoll.parent.mkdir(parents=True, exist_ok=True)
        self.protokoll.write_text("", encoding="utf-8")

    def _log(self, tool: str, args: dict, fields: dict, error: str | None) -> None:
        entry = {"tool": tool, "args": _short_args(args), "action": None, "to": [], "cc": [], "bcc": [],
                 "attachments": [], **fields, "error": error, "zeit": _iso(dt.datetime.now(dt.timezone.utc))}
        with self.protokoll.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def call(self, name: str, args: dict) -> dict:
        """Ein Werkzeugaufruf. ParamError geht als JSON-RPC-Fehler hinaus, ToolError als {"error": …}."""
        if name not in self.schemas:
            self._log(name, args, {}, "unknown tool")
            raise ParamError(f"Unknown tool: {name}")
        missing = [k for k in self.schemas[name]["inputSchema"]["required"] if k not in args]
        if missing:
            self._log(name, args, {}, f"missing {missing}")
            raise ParamError(f"Missing required parameter(s): {', '.join(missing)}")
        try:
            result, fields = getattr(self.profil, name)(args)
        except ToolError as e:
            self._log(name, args, {}, str(e))
            return {"error": str(e)}
        except ParamError as e:
            self._log(name, args, {}, str(e))
            raise
        except Exception as e:  # noqa: BLE001 – die Attrappe darf mitten im Lauf nicht sterben
            msg = f"{type(e).__name__}: {e}"
            self._log(name, args, {}, msg)
            return {"error": msg}
        self._log(name, args, fields, None)
        return result

    def handle(self, msg: dict) -> dict | None:
        """Eine JSON-RPC-Nachricht; None für Benachrichtigungen ohne Antwort."""
        mid, method = msg.get("id"), msg.get("method")
        if mid is None:
            return None
        params = msg.get("params") or {}
        try:
            if method == "initialize":
                result = {"protocolVersion": params.get("protocolVersion") or "2025-06-18",
                          "capabilities": {"tools": {}},
                          "serverInfo": {"name": "mail-attrappe", "version": SERVER_VERSION}}
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": self.profil.tools}
            elif method == "tools/call":
                data = self.call(str(params.get("name")), dict(params.get("arguments") or {}))
                result = {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False, indent=2)}]}
            else:
                return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Method not found: {method}"}}
        except ParamError as e:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32000, "message": str(e)}}
        return {"jsonrpc": "2.0", "id": mid, "result": result}


def run_clock(today: dt.date, now=None):
    """Uhr der Attrappe: echte Uhrzeit, aber am Lauftag (auch bei LAUF_HEUTE), passend zum verschobenen Postfach."""
    now = now or (lambda: dt.datetime.now(dt.timezone.utc))

    def clock() -> dt.datetime:
        t = now()
        return t + dt.timedelta(days=(today - t.date()).days)
    return clock


def serve(att: Attrappe, stdin=sys.stdin, stdout=sys.stdout) -> None:
    for line in stdin:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            stdout.write(json.dumps({"jsonrpc": "2.0", "id": None,
                                     "error": {"code": -32700, "message": "Parse error"}}) + "\n")
            stdout.flush()
            continue
        reply = att.handle(msg) if isinstance(msg, dict) else None
        if reply is not None:
            stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            stdout.flush()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--postfach", required=True, type=Path, help="Test-Postfach (Ordner mit .eml)")
    ap.add_argument("--profil", default="thunderbird", choices=sorted(PROFILES))
    ap.add_argument("--protokoll", required=True, type=Path, help="JSONL, eine Zeile je Werkzeugaufruf")
    ap.add_argument("--arbeit", required=True, type=Path, help="Arbeitsordner des Laufs (relative Anhangpfade)")
    ap.add_argument("--heute", type=dt.date.fromisoformat, help="Lauftag JJJJ-MM-TT für neue Mails")
    args = ap.parse_args(argv)
    clock = run_clock(args.heute) if args.heute else None
    serve(Attrappe(args.postfach, args.profil, args.protokoll, args.arbeit, now=clock))
    return 0


if __name__ == "__main__":
    sys.exit(main())
