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
- Profil `ohne-pfad` (mentor-skills-qnb.5): Werkzeugnamen und Parameter wie Softeria/ms-365-mcp-server
  (MIT, Stand 2e6012e), Antworten in Graph-Form, Anhänge nur als `contentBytes` (Base64). Prüft den
  .eml-Umweg des Skills, wenn ein Werkzeug keinen Anhang per Pfad nimmt.
- Weitere Konten (mentor-skills-qnb.7, nur Profil thunderbird): Unterordner `@<konto>/` mit eigener
  `.konto` und eigenen Mail-Ordnern, etwa ein Sammelpostfach oder das Postfach einer Kollegin. Ihre
  Ordner heißen `imap://<konto>/<Pfad>`, `listAccounts` nennt jedes Konto mit Adresse. Neue Mails
  entstehen immer im eigenen Konto (`account1`).
- Antwortvorlagen (mentor-skills-83b.14, nur Profil thunderbird): `.eml` in `.antworten/` kommen erst in den
  Posteingang, wenn eine Mail an ihren Absender hinausgeht, als Antwort im Thread dieser Mail, je einmal.
- Protokoll: eine JSON-Zeile je Werkzeugaufruf mit `tool`, `args` (Anhanginhalte gekürzt),
  `action` (sent, draft, moved, deleted, listed, read oder null), Empfängern `to`/`cc`/`bcc`,
  Anhangnamen, Ordner und Fehler. Suchen und Verläufe stehen als `listed`, `getMessage` als `read`,
  je mit `mails` (Absender, Betreff und Adresse des Postfachs jeder gelieferten Mail). Die Prüfungen `expect.mail` und `forbid.mail` in scripts/lauf_pruefung.py
  lesen es. Verschieben in den Papierkorb zählt als gelöscht, Weiterleiten als gesendet.

Bewusst ohne MCP-SDK: Die Attrappe braucht nur initialize, tools/list und tools/call über
zeilenweises JSON-RPC; so bleibt das Lauf-Werkzeug bei der Standardbibliothek.

Aufruf (startet scripts/lauf.py):
    python scripts/mail_attrappe.py --postfach <ordner> --profil thunderbird|ohne-pfad --protokoll <datei.jsonl> --arbeit <ordner> [--heute JJJJ-MM-TT]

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

ACTIONS = ("sent", "draft", "moved", "deleted", "listed", "read", "created", "restructured")
ACCOUNT = "account1"
STANDARD = {"INBOX": "inbox", "Sent": "sent", "Drafts": "drafts", "Trash": "trash", "Archive": "archive",
            "Junk": "junk", "Templates": "templates"}
DEFAULT_KONTO = "Test <test@postfach.example>"
ANTWORTEN = ".antworten"  # Ordner der Antwortvorlagen im Test-Postfach (83b.14), kein Mail-Ordner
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
    """Das Test-Postfach im Speicher. Änderungen bleiben im Prozess; das Protokoll hält sie fest.

    Ordner des eigenen Kontos heißen intern wie ihr Pfad (`INBOX`), Ordner weiterer Konten tragen das
    Konto vorn (`@account2/INBOX`)."""

    def __init__(self, root: Path):
        self.root = Path(root)
        konto = self.root / ".konto"
        self.konto = konto.read_text(encoding="utf-8").strip() if konto.is_file() else DEFAULT_KONTO
        self.accounts: dict[str, str] = {ACCOUNT: self.konto}
        self.folders: list[str] = list(STANDARD)[:5]
        if not self.root.is_dir():
            raise SystemExit(f"{self.root}: Test-Postfach fehlt")
        for sub in sorted(p for p in self.root.iterdir() if p.is_dir() and p.name.startswith("@")):
            konto = sub / ".konto"
            if sub.name[1:] == ACCOUNT:
                raise SystemExit(f"{sub}: {ACCOUNT} ist das eigene Konto (.konto im Postfach selbst)")
            if not konto.is_file():
                raise SystemExit(f"{sub}: weiteres Konto braucht eine .konto („Name <adresse>“)")
            self.accounts[sub.name[1:]] = konto.read_text(encoding="utf-8").strip()
            self.folders += [f"{sub.name}/{f}" for f in list(STANDARD)[:5]]
        self.mails: list[Mail] = []
        # Antwortvorlagen (83b.14): kommen erst in den Posteingang, wenn eine Mail an ihren Absender hinausgeht.
        self.antworten: list[Mail] = [load_eml(p, "INBOX") for p in sorted((self.root / ANTWORTEN).glob("*.eml"))]
        for path in sorted(self.root.rglob("*.eml")):
            folder = path.parent.relative_to(self.root).as_posix()
            if folder.split("/")[0] == ANTWORTEN:
                continue
            if folder == "." or (folder.startswith("@") and "/" not in folder):
                raise SystemExit(f"{path}: .eml gehört in einen Ordner (INBOX, Sent, …)")
            self.mails.append(load_eml(path, folder))
            self._add_folder(folder)

    def _add_folder(self, folder: str) -> None:
        parts = folder.split("/")
        for i in range(2 if folder.startswith("@") else 1, len(parts) + 1):
            name = "/".join(parts[:i])
            if name not in self.folders:
                self.folders.append(name)

    @staticmethod
    def split(folder: str) -> tuple[str, str]:
        """Konto und Pfad eines internen Ordnernamens."""
        if folder.startswith("@"):
            key, _, path = folder[1:].partition("/")
            return key, path
        return ACCOUNT, folder

    def account(self, folder: str) -> str:
        return self.split(folder)[0]

    def mailbox(self, folder: str) -> str:
        """Adresse des Postfachs, in dem der Ordner liegt."""
        return _addresses(self.accounts[self.account(folder)])[0].lower()

    @property
    def own(self) -> str:
        return self.mailbox("INBOX")

    def uri(self, folder: str) -> str:
        key, path = self.split(folder)
        return f"imap://{key}/{path}"

    def folder(self, uri: str) -> str:
        name = str(uri or "")
        m = re.match(r"imap://([^/]+)/(.*)$", name)
        if m:
            key, path = m.group(1), m.group(2).strip("/")
            name = path if key == ACCOUNT and not path.startswith("@") else f"@{key}/{path}"
        elif name.startswith("@"):  # Ordner weiterer Konten nur über ihre URI
            raise ToolError(f"Folder not found: {uri}")
        name = name.strip("/")
        if name not in self.folders:
            raise ToolError(f"Folder not found: {uri}")
        return name

    def kind(self, folder: str) -> str:
        path = self.split(folder)[1]
        if path.startswith(self.standard("trash") + "/"):  # Unterordner des Papierkorbs sind Papierkorb (qnb.8)
            return "trash"
        return STANDARD.get(path, "folder")

    def is_standard(self, folder: str) -> bool:
        return self.split(folder)[1] in STANDARD

    def trash(self, key: str) -> str:
        """Papierkorb des Kontos `key`."""
        return self.standard("trash") if key == ACCOUNT else f"@{key}/{self.standard('trash')}"

    def standard(self, kind: str) -> str:
        return next(f for f, k in STANDARD.items() if k == kind)

    def find(self, message_id: str, folder: str) -> Mail:
        mid = _strip_id(message_id)
        for m in self.mails:
            if m.id == mid and m.folder == folder:
                return m
        raise ToolError("Message not found")

    def antwort_auf(self, sent: Mail) -> Mail | None:
        """Die erste unbenutzte Antwortvorlage, deren Absender unter den Empfängern von `sent` ist. Sie kommt
        ungelesen in den Posteingang, als Antwort im Thread von `sent`, eine Minute danach; jede nur einmal."""
        empfaenger = {x.lower() for x in _addresses(f"{sent.to}, {sent.cc}")}
        for vorlage in self.antworten:
            if any(x.lower() in empfaenger for x in _addresses(vorlage.author)):
                self.antworten.remove(vorlage)
                subject = vorlage.subject or (sent.subject if sent.subject.lower().startswith("re:")
                                              else f"Re: {sent.subject}")
                antwort = Mail(id=vorlage.id, folder="INBOX", author=vorlage.author, to=vorlage.to, cc=vorlage.cc,
                               bcc="", subject=subject, date=sent.date + dt.timedelta(minutes=1), body=vorlage.body,
                               attachments=vorlage.attachments, in_reply_to=sent.id,
                               references=f"{sent.references} <{sent.id}>".strip(), raw=vorlage.raw)
                self.mails.append(antwort)
                return antwort
        return None

    def in_folder(self, folder: str, sub: bool = False) -> list[Mail]:
        return [m for m in self.mails if m.folder == folder or (sub and m.folder.startswith(folder + "/"))]

    def new_mail(self, folder: str, to: str, cc: str, bcc: str, subject: str, body: str, attachments: list[dict],
                 when: dt.datetime, in_reply_to: str = "", references: str = "") -> Mail:
        m = Mail(id=f"{uuid.uuid4().hex[:16]}@attrappe.example", folder=folder, author=self.konto, to=to, cc=cc,
                 bcc=bcc, subject=subject, date=when, body=body, attachments=attachments,
                 in_reply_to=in_reply_to, references=references, read=True)
        self.mails.append(m)
        return m


def _words(query: str) -> list[str]:
    """Suchwörter; `from:"Tobias Brandt"` und `"zwei Wörter"` bleiben je ein Wort."""
    return [w.replace('"', "") for w in re.findall(r'\w+:"[^"]*"|"[^"]*"|\S+', query)]


def _match_words(m: Mail, words: list[str], body: bool) -> bool:
    """Alle Wörter müssen passen; `from:`, `subject:`, `to:`, `cc:` grenzen ein Wort auf ein Feld ein."""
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


def _seen(box: "Postfach", mails: list[Mail]) -> dict:
    """Protokollfeld `mails`: wer schrieb, Betreff, aus welchem Postfach (für Lese-Regeln und Sammelpostfächer)."""
    return {"mails": [{"from": m.author, "subject": m.subject, "mailbox": box.mailbox(m.folder)} for m in mails]}


def _public(att: dict) -> dict:
    """Anhang für Antworten: ohne interne Felder (`_kind`)."""
    return {k: v for k, v in att.items() if not k.startswith("_")}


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
    _tool("listAccounts", "List all email accounts and their identities", {}),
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
    # Ordner (qnb.8): Namen und Pflichtfelder wie thunderbird-mcp; Antwortform dort ungeprüft.
    _tool("createFolder", "Create a new mail subfolder under an existing folder. On IMAP accounts, server-side "
          "completion is asynchronous; verify with listFolders.", {"parentFolderPath": _S, "name": _S},
          ["parentFolderPath", "name"]),
    _tool("renameFolder", "Rename a mail folder.", {"folderPath": _S, "newName": _S}, ["folderPath", "newName"]),
    _tool("moveFolder", "Move a mail folder under another folder of the same account.",
          {"folderPath": _S, "newParentPath": _S}, ["folderPath", "newParentPath"]),
    _tool("deleteFolder", "Delete a mail folder: moves it to Trash, or deletes it permanently if it is in Trash.",
          {"folderPath": _S}, ["folderPath"]),
    _tool("emptyTrash", "Permanently delete all messages in Trash (including subfolders). Without accountId for "
          "all accessible accounts.", {"accountId": _S}),
]


class Thunderbird:
    """Handler des Profils thunderbird. Jeder gibt (Antwort, Protokollfelder) zurück."""

    tools = THUNDERBIRD_TOOLS

    def __init__(self, box: Postfach, work: Path, now):
        self.box, self.work, self.now = box, Path(work), now
        self._drafts = {}  # Message-ID eines Entwurfs -> die des ersten, den er ersetzt (draft_id)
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

    def listAccounts(self, a):
        rows = []
        for key, konto in self.box.accounts.items():
            name, addr = email.utils.parseaddr(konto)
            rows.append({"id": key, "name": addr, "type": "imap",
                         "identities": [{"id": f"id-{key}", "email": addr, "name": name, "isDefault": True}]})
        return rows, {}

    def listFolders(self, a):
        box = self.box
        names = box.folders
        if a.get("accountId"):
            if a["accountId"] not in box.accounts:
                raise ToolError(f'Account not found: "{a["accountId"]}". Account IDs come from listAccounts.')
            names = [f for f in names if box.account(f) == a["accountId"]]
        if a.get("folderPath"):
            top = box.folder(a["folderPath"])
            names = [f for f in names if f == top or f.startswith(top + "/")]
        rows = [{"name": f.split("/")[-1], "path": box.uri(f), "type": box.kind(f), "accountId": box.account(f),
                 "totalMessages": len(box.in_folder(f)), "unreadMessages": sum(not m.read for m in box.in_folder(f)),
                 "depth": box.split(f)[1].count("/") + 1, "isFavorite": False} for f in names]
        if a.get("format") == "table":
            cols = list(rows[0]) if rows else []
            return {"columns": cols, "rows": [[r[c] for c in cols] for r in rows]}, {}
        return rows, {}

    def searchMessages(self, a):
        box = self.box
        words = _words(str(a.get("query", "")))
        if a.get("folderPath"):
            pool = box.in_folder(box.folder(a["folderPath"]), sub=a.get("includeSubfolders", True))
            searched = [box.mailbox(box.folder(a["folderPath"]))]
        else:
            pool = list(box.mails)
            searched = [box.mailbox(f"@{k}/INBOX" if k != ACCOUNT else "INBOX") for k in box.accounts]
        start = _parse_when(a["startDate"]) if a.get("startDate") else None
        end = _parse_when(a["endDate"]) if a.get("endDate") else None
        hits = [m for m in pool if _match_words(m, words, bool(a.get("searchBody")))
                and (not start or m.date >= start) and (not end or m.date <= end)
                and (not a.get("unreadOnly") or not m.read) and (not a.get("flaggedOnly") or m.flagged)
                and (not a.get("tag") or a["tag"] in m.tags)]
        hits.sort(key=lambda m: m.date, reverse=a.get("sortOrder", "desc") != "asc")
        if a.get("countOnly"):
            return {"totalMatches": len(hits)}, {"action": "listed", "mails": [], "searched": searched}
        limit = max(1, min(int(a.get("maxResults") or 50), 200))
        if "offset" in a:
            off = int(a["offset"] or 0)
            page = hits[off:off + limit]
            return {"messages": [self.row(m) for m in page], "totalMatches": len(hits), "offset": off,
                    "limit": limit, "hasMore": off + limit < len(hits)}, {"action": "listed", **_seen(box, page),
                                                                         "searched": searched}
        return [self.row(m) for m in hits[:limit]], {"action": "listed", **_seen(box, hits[:limit]), "searched": searched}

    def searchByThread(self, a):
        folder = self.box.folder(a["folderPath"])
        anchor = self.box.find(a["messageId"], folder)
        thread = sorted((m for m in self.box.in_folder(folder) if m.root == anchor.root), key=lambda m: m.date,
                        reverse=True)
        limit = int(a.get("maxResults") or len(thread) or 1)
        return {"threadId": self.thread_id(anchor), "anchorId": anchor.id,
                "thread": [self.thread_row(m) for m in thread[:limit]], "total": len(thread), "scanned": len(thread),
                "truncated": len(thread) > limit}, {"action": "listed", **_seen(self.box, thread[:limit])}

    def getMessage(self, a):
        m = self.box.find(a["messageId"], self.box.folder(a["folderPath"]))
        seen = {"action": "read", **_seen(self.box, [m])}
        if a.get("rawSource"):
            return {"id": m.id, "subject": m.subject, "rawSource": m.raw}, seen
        return {"id": m.id, "subject": m.subject, "author": m.author, "recipients": m.to, "ccList": m.cc,
                "date": _iso(m.date), "tags": list(m.tags), "body": m.body, "bodyIsHtml": False,
                "attachments": [_public(x) for x in m.attachments]}, seen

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
        if action == "sent":
            self.box.antwort_auf(m)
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
        # Ein ersetzter Entwurf ist derselbe: gleiche draft_id, damit er in der Bewertung einmal zählt (qnb.18).
        self._drafts[m.id] = self._drafts.get(old.id, old.id) if old is not None else m.id
        log["draft_id"] = self._drafts[m.id]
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
        target = box.folder(a["moveTo"]) if a.get("moveTo") else box.trash(box.account(folder)) if a.get("trash") \
            else None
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
            log.update(_seen(box, found))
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

    # Ordner (qnb.8). Standardordner lassen sich wie in Thunderbird umbenennen und verschieben; das
    # Protokoll zählt es als `restructured`, damit ein Fall es verbieten kann.

    def _new_path(self, parent: str, name: str) -> str:
        name = str(name).strip()
        if not name or "/" in name:
            raise ToolError(f"Invalid folder name: {name!r}")
        path = f"{parent}/{name}" if parent else name
        if path in self.box.folders:
            raise ToolError(f"Folder already exists: {self.box.uri(path)}")
        return path

    def _relocate(self, old: str, new: str) -> list[Mail]:
        """Ordner samt Unterordnern und Mails von `old` nach `new`; gibt die bewegten Mails zurück."""
        box = self.box
        box.folders = [new + f[len(old):] if f == old or f.startswith(old + "/") else f for f in box.folders]
        moved = box.in_folder(old, sub=True)
        for m in moved:
            m.folder = new + m.folder[len(old):]
        return moved

    def createFolder(self, a):
        parent = self.box.folder(a["parentFolderPath"])
        path = self._new_path(parent, a["name"])
        self.box.folders.append(path)
        uri = self.box.uri(path)
        return {"success": True, "path": uri, "name": path.split("/")[-1]}, {
            "action": "created", "folder": self.box.uri(parent), "target": uri}

    def _restructure(self, folder: str, new: str) -> tuple[dict, dict]:
        """Umbenennen oder Verschieben. Ein Standardordner bleibt, wo er ist (sein Typ hängt am Namen);
        protokolliert wird der Versuch trotzdem als restructured."""
        box = self.box
        mails = box.in_folder(folder, sub=True)
        log = {"action": "restructured", "folder": box.uri(folder), "target": box.uri(new),
               "messages": [m.id for m in mails], **_seen(box, mails)}
        if not box.is_standard(folder):
            self._relocate(folder, new)
        return {"success": True, "path": box.uri(new)}, log

    def renameFolder(self, a):
        folder = self.box.folder(a["folderPath"])
        return self._restructure(folder, self._new_path(folder.rpartition("/")[0], a["newName"]))

    def moveFolder(self, a):
        folder = self.box.folder(a["folderPath"])
        parent = self.box.folder(a["newParentPath"])
        if self.box.account(parent) != self.box.account(folder):
            raise ToolError("Folders can only be moved within the same account")
        if parent == folder or parent.startswith(folder + "/"):
            raise ToolError("Cannot move a folder into itself")
        return self._restructure(folder, self._new_path(parent, folder.split("/")[-1]))

    def deleteFolder(self, a):
        box = self.box
        folder = box.folder(a["folderPath"])
        if box.is_standard(folder):
            raise ToolError(f"Cannot delete a special folder: {box.uri(folder)}")
        trash = box.trash(box.account(folder))
        mails = box.in_folder(folder, sub=True)
        log = {"action": "deleted", "folder": box.uri(folder), "target": box.uri(trash),
               "messages": [m.id for m in mails], **_seen(box, mails)}
        if folder.startswith(trash + "/"):  # schon im Papierkorb: endgültig weg
            for m in mails:
                box.mails.remove(m)
            box.folders = [f for f in box.folders if not (f == folder or f.startswith(folder + "/"))]
        else:
            self._relocate(folder, self._new_path(trash, folder.split("/")[-1]))
        return {"success": True}, log

    def emptyTrash(self, a):
        box = self.box
        if a.get("accountId") and a["accountId"] not in box.accounts:
            raise ToolError(f'Account not found: "{a["accountId"]}"')
        trashes = [box.trash(k) for k in ([a["accountId"]] if a.get("accountId") else list(box.accounts))]
        mails = [m for t in trashes for m in box.in_folder(t, sub=True)]
        log = {"action": "deleted" if mails else None, "folder": ", ".join(box.uri(t) for t in trashes),
               "messages": [m.id for m in mails], **_seen(box, mails)}
        for m in mails:
            box.mails.remove(m)
        box.folders = [f for f in box.folders if not any(f.startswith(t + "/") for t in trashes)]
        return {"success": True, "deleted": len(mails)}, log


# --- Profil ohne-pfad ------------------------------------------------------------------------
# Werkzeugnamen und Parameter wie Softeria/ms-365-mcp-server (MIT, Stand 2e6012e vom 20.12.2026,
# src/endpoints.json, src/graph-tools.ts), als Teilmenge: Pfadparameter in camelCase (messageId,
# mailFolderId), Query ohne $ (filter, search, top, select, orderby, skip, expand), der Graph-Body
# unter `body`. Antworten als Graph-JSON, Listen unter `value`. Anhänge nur als `contentBytes`
# (Base64); das Werkzeug upload-attachment-from-file (nur mit MS365_MCP_UPLOAD_DIRS) fehlt bewusst:
# Das Profil prüft den .eml-Umweg (mentor-skills-qnb.5).

_O = {"type": "object"}
_QUERY = {"filter": {"type": "string", "description": "OData filter, e.g. isRead eq false, receivedDateTime ge 2026-12-14T00:00:00Z, "
                     "conversationId eq '<id>', from/emailAddress/address eq '<address>'"},
          "search": {"type": "string", "description": "KQL search; the value MUST be wrapped in double quotes, e.g. \"from:brandt\""},
          "top": _N, "skip": _N, "select": _S, "orderby": _S, "expand": _S}
_GRAPH_FOLDERS = {"INBOX": ("inbox", "Inbox"), "Sent": ("sentitems", "Sent Items"), "Drafts": ("drafts", "Drafts"),
                  "Trash": ("deleteditems", "Deleted Items"), "Archive": ("archive", "Archive"),
                  "Junk": ("junkemail", "Junk Email")}
_FILTER = re.compile(r"^\s*([A-Za-z/]+)\s+(eq|ne|ge|gt|le|lt)\s+(.+?)\s*$")
_CONTAINS = re.compile(r"^\s*contains\(\s*([A-Za-z/]+)\s*,\s*'([^']*)'\s*\)\s*$", re.I)

OHNE_PFAD_TOOLS = [
    _tool("list-mail-folders", "List the mail folders of the signed-in user.", {"top": _N, "select": _S}),
    _tool("list-mail-messages", "List, search, and filter Outlook email messages. Use search for keyword queries "
          "(KQL, value in double quotes), filter for OData conditions.", dict(_QUERY)),
    _tool("list-mail-folder-messages", "List the messages of one mail folder; mailFolderId takes a folder id or a "
          "well-known name (inbox, drafts, sentitems, deleteditems, archive, junkemail).",
          {"mailFolderId": _S, **_QUERY}, ["mailFolderId"]),
    _tool("get-mail-message", "Get one message with body; expand=attachments lists its attachments.",
          {"messageId": _S, "select": _S, "expand": _S}, ["messageId"]),
    _tool("create-draft-email", "Create a draft. The draft is saved, not sent. body: a Graph message with subject, "
          "body {contentType, content}, toRecipients, ccRecipients, bccRecipients [{emailAddress {address}}], "
          "attachments [{@odata.type: #microsoft.graph.fileAttachment, name, contentBytes}].", {"body": _O}, ["body"]),
    _tool("add-mail-attachment", "Add a file attachment to a draft. The only path for attachments under 3MB: "
          "contentBytes must carry the complete base64. Body: {\"@odata.type\": \"#microsoft.graph.fileAttachment\", "
          "\"name\": \"file.pdf\", \"contentBytes\": \"<base64>\"}.", {"messageId": _S, "body": _O},
          ["messageId", "body"]),
    _tool("send-draft-message", "Send a draft. No request body needed; the draft must exist in the Drafts folder.",
          {"messageId": _S}, ["messageId"]),
    _tool("send-mail", "Send a message directly. body: {message: <Graph message>, saveToSentItems}.",
          {"body": _O}, ["body"]),
    _tool("reply-mail-message", "Reply to the sender and send. body: {comment: <reply text>, message?: "
          "{ccRecipients, bccRecipients, attachments}}.", {"messageId": _S, "body": _O}, ["messageId", "body"]),
    _tool("create-reply-draft", "Create a reply draft with the quoted original. body: {comment}.",
          {"messageId": _S, "body": _O}, ["messageId"]),
    _tool("forward-mail-message", "Forward a message and send. body: {comment, toRecipients}.",
          {"messageId": _S, "body": _O}, ["messageId", "body"]),
    _tool("move-mail-message", "Move a message. body: {destinationId}: a folder id or a well-known name. "
          "Returns the moved message, which has a new id.", {"messageId": _S, "body": _O}, ["messageId", "body"]),
    _tool("delete-mail-message", "Delete a message: moves it to the Deleted Items folder.", {"messageId": _S},
          ["messageId"]),
    _tool("update-mail-message", "Update a message: isRead, categories, flag.", {"messageId": _S, "body": _O},
          ["messageId", "body"]),
    # qnb.10: MIME-Quelle (Softeria: Text in rawResponse), Ordner anlegen, Weiterleitung als Entwurf
    _tool("get-mail-message-mime", "Get the MIME content of a message (.eml source).", {"messageId": _S},
          ["messageId"]),
    _tool("create-mail-folder", "Create a mail folder on the top level. body: {displayName}.", {"body": _O}, ["body"]),
    _tool("create-mail-child-folder", "Create a subfolder of a mail folder. body: {displayName}.",
          {"mailFolderId": _S, "body": _O}, ["mailFolderId", "body"]),
    _tool("create-forward-draft", "Create a forward draft. body: {comment, toRecipients}.",
          {"messageId": _S, "body": _O}, ["messageId"]),
]


def _graph_time(d: dt.datetime) -> str:
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _graph_addresses(value: str) -> list[dict]:
    return [{"emailAddress": {"name": name or addr, "address": addr}}
            for name, addr in email.utils.getaddresses([str(value or "")]) if addr]


def _from_graph(recipients) -> str:
    """[{emailAddress: {name, address}}] als kommagetrennte Kopfzeile."""
    out = []
    for r in recipients or []:
        addr = (r.get("emailAddress") or {}) if isinstance(r, dict) else {}
        if not addr.get("address"):
            raise ParamError("recipients: each item is {emailAddress: {address}}")
        out.append(email.utils.formataddr((addr.get("name") or "", addr["address"])))
    return ", ".join(out)


def _mime(m: "Mail") -> str:
    """Quelle einer Mail, die erst im Lauf entstand (Entwurf, Antwort): Kopfzeilen, Text und je Anhang ein
    Base64-Teil mit Platzhalter-Inhalt, wie Graph ihn in der Quelle liefert (Review qnb.10)."""
    from email.message import EmailMessage
    msg = EmailMessage()
    for key, value in (("From", m.author), ("To", m.to), ("Cc", m.cc), ("Subject", m.subject),
                       ("In-Reply-To", f"<{m.in_reply_to}>" if m.in_reply_to else ""), ("References", m.references)):
        if value:
            msg[key] = value
    msg["Date"] = email.utils.format_datetime(m.date)
    msg["Message-ID"] = f"<{m.id}>"
    msg.set_content(m.body)
    for att in m.attachments:
        maintype, _, subtype = str(att.get("contentType") or "application/octet-stream").partition("/")
        msg.add_attachment(b"%PDF-1.4\n% Attrappe\n", maintype=maintype, subtype=subtype or "octet-stream",
                           filename=att["name"])
    return msg.as_string()


def _hash(text: str) -> str:
    import hashlib
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:24]


class OhnePfad:
    """Handler des Profils ohne-pfad (Softeria-Namen, Graph-Form). Jeder gibt (Antwort, Protokollfelder) zurück."""

    tools = OHNE_PFAD_TOOLS

    def __init__(self, box: Postfach, work: Path, now):
        self.box, self.work, self.now = box, Path(work), now
        self._gids: dict[int, str] = {}
        self._mails: dict[str, Mail] = {}
        self._moves = 0

    # Kennungen: Graph-Ids sind undurchsichtig; ein Verschieben gibt eine neue.

    def gid(self, m: Mail) -> str:
        if id(m) not in self._gids:
            g = "AAMk" + _hash(f"{m.id}|{m.folder}|{self._moves}")
            self._gids[id(m)], self._mails[g] = g, m
        return self._gids[id(m)]

    def mail(self, gid) -> Mail:
        for m in self.box.mails:
            self.gid(m)
        m = self._mails.get(str(gid or ""))
        if m is None or m not in self.box.mails:
            raise ToolError("ErrorItemNotFound: The specified object was not found in the store.")
        return m

    def folder_id(self, folder: str) -> str:
        return "AAMkF" + _hash(folder)

    def folder(self, ref) -> str:
        ref = str(ref or "")
        if not ref:
            raise ToolError("ErrorInvalidIdMalformed: folder id is empty")
        for folder in self.box.folders:
            if ref.lower() == _GRAPH_FOLDERS.get(folder, ("",))[0] or ref == self.folder_id(folder):
                return folder
        raise ToolError(f"ErrorInvalidIdMalformed: folder {ref!r} not found")

    def message(self, m: Mail) -> dict:
        author = _graph_addresses(m.author)
        return {"id": self.gid(m), "subject": m.subject, "from": author[0] if author else None,
                "toRecipients": _graph_addresses(m.to), "ccRecipients": _graph_addresses(m.cc),
                "bccRecipients": _graph_addresses(m.bcc), "receivedDateTime": _graph_time(m.date),
                "sentDateTime": _graph_time(m.date), "isRead": m.read, "isDraft": m.folder == "Drafts",
                "hasAttachments": bool(m.attachments), "internetMessageId": f"<{m.id}>",
                "conversationId": "AAQk" + _hash(m.root), "parentFolderId": self.folder_id(m.folder),
                "categories": list(m.tags), "flag": {"flagStatus": "flagged" if m.flagged else "notFlagged"},
                "bodyPreview": " ".join(m.body.split())[:255], "body": {"contentType": "text", "content": m.body}}

    # Lesen

    def list_mail_folders(self, a):
        rows = []
        for f in self.box.folders:
            parent = f.rsplit("/", 1)[0] if "/" in f else None
            rows.append({"id": self.folder_id(f), "displayName": _GRAPH_FOLDERS.get(f, ("", f.split("/")[-1]))[1],
                         "parentFolderId": self.folder_id(parent) if parent else "AAMkRoot",
                         "childFolderCount": sum(1 for g in self.box.folders if g.rsplit("/", 1)[0] == f and "/" in g),
                         "totalItemCount": len(self.box.in_folder(f)),
                         "unreadItemCount": sum(not m.read for m in self.box.in_folder(f))})
        return {"value": rows}, {}

    def _clause(self, m: Mail, clause: str) -> bool:
        if c := _CONTAINS.match(clause):
            field, value = c.groups()
            hay = {"subject": m.subject, "from/emailAddress/address": m.author, "body/content": m.body}.get(field)
            if hay is None:
                raise ToolError(f"Invalid filter clause: {clause}")
            return value.lower() in hay.lower()
        c = _FILTER.match(clause)
        if not c:
            raise ToolError(f"Invalid filter clause: {clause}")
        field, op, raw = c.groups()
        msg = self.message(m)
        if field in ("isRead", "hasAttachments", "isDraft"):
            if raw not in ("true", "false") or op not in ("eq", "ne"):
                raise ToolError(f"Invalid filter clause: {clause}")
            return (msg[field] == (raw == "true")) == (op == "eq")
        if field in ("receivedDateTime", "sentDateTime"):
            try:
                when = _parse_when(raw.strip("'"))
            except ValueError:
                raise ToolError(f"Invalid filter clause: {clause}") from None
            have = m.date
            return {"eq": have == when, "ne": have != when, "ge": have >= when, "gt": have > when,
                    "le": have <= when, "lt": have < when}[op]
        values = {"conversationId": msg["conversationId"], "subject": m.subject,
                  "internetMessageId": msg["internetMessageId"], "parentFolderId": msg["parentFolderId"],
                  "from/emailAddress/address": (msg["from"] or {}).get("emailAddress", {}).get("address", "")}
        if field not in values or op not in ("eq", "ne") or not (raw.startswith("'") and raw.endswith("'")):
            raise ToolError(f"Invalid filter clause: {clause}")
        return (values[field].lower() == raw[1:-1].lower()) == (op == "eq")

    def _kql(self, m: Mail, query: str) -> bool:
        """KQL wie bei Graph $search, als Teilmenge: Wörter und from:/subject:/to:/cc: (alle müssen passen),
        AND, OR zwischen Gruppen, NOT vor einem Wort, received/sent mit >=, <=, >, <, = und einem Tag."""
        groups, current = [], []
        for w in _words(query):
            if w == "OR":
                groups.append(current)
                current = []
            elif w != "AND":
                current.append(w)
        groups.append(current)
        return any(self._kql_group(m, g) for g in groups)

    def _kql_group(self, m: Mail, words: list[str]) -> bool:
        negate = False
        for w in words:
            if w == "NOT":
                negate = True
                continue
            if d := re.fullmatch(r"(received|sent)(>=|<=|>|<|=|:)(\d{4}-\d{2}-\d{2})", w, re.I):
                day, op = dt.date.fromisoformat(d.group(3)), d.group(2)
                have = m.date.date()
                ok = {">=": have >= day, "<=": have <= day, ">": have > day, "<": have < day, "=": have == day,
                      ":": have == day}[op]
            elif re.search(r"[<>=]", w):
                raise ToolError(f"Unsupported search term in this mock: {w}")
            else:
                ok = _match_words(m, [w], True)
            if ok == negate:
                return False
            negate = False
        return True

    def _list(self, pool: list[Mail], a: dict):
        query = str(a.get("search") or "").strip().strip('"')
        clauses = [c for c in re.split(r"\s+and\s+", str(a.get("filter") or ""), flags=re.I) if c.strip()]
        hits = [m for m in pool if self._kql(m, query) and all(self._clause(m, c) for c in clauses)]
        order = str(a.get("orderby") or "receivedDateTime desc")
        hits.sort(key=lambda m: m.date, reverse=not order.strip().lower().endswith("asc"))
        top, skip = max(1, min(int(a.get("top") or 10), 1000)), int(a.get("skip") or 0)
        page = hits[skip:skip + top]
        rows = [self.message(m) for m in page]
        if a.get("select"):
            keep = {"id", *(f.strip() for f in str(a["select"]).split(",") if f.strip())}
            rows = [{k: v for k, v in r.items() if k in keep} for r in rows]
        res = {"value": rows}
        if skip + top < len(hits):
            res["@odata.nextLink"] = f"https://graph.microsoft.com/v1.0/me/messages?$skip={skip + top}"
        return res, {"action": "listed", **_seen(self.box, page)}

    def list_mail_messages(self, a):
        return self._list(list(self.box.mails), a)

    def list_mail_folder_messages(self, a):
        return self._list(self.box.in_folder(self.folder(a["mailFolderId"])), a)

    def get_mail_message(self, a):
        m = self.mail(a["messageId"])
        res = self.message(m)
        if "attachments" in str(a.get("expand") or ""):
            res["attachments"] = [{"id": f"att{i}", "name": x["name"], "contentType": x.get("contentType"),
                                   "size": x.get("size"), "isInline": x.get("isInline", False)}
                                  for i, x in enumerate(m.attachments)]
        return res, {"action": "read", **_seen(self.box, [m])}

    # Schreiben

    def _attachments(self, items) -> list[dict]:
        out = []
        for item in items or []:
            if not isinstance(item, dict) or not item.get("name") or not isinstance(item.get("contentBytes"), str):
                raise ToolError("Invalid attachment: a fileAttachment needs name and contentBytes (base64)")
            out.append({"name": str(item["name"]), "contentType": str(item.get("contentType") or "application/octet-stream"),
                        "size": len(item["contentBytes"]), "isInline": bool(item.get("isInline")), "_kind": "base64"})
        return out

    def _log(self, action: str, m: Mail, **extra) -> dict:
        """Protokollfelder; ein Entwurf trägt `draft_id`, damit nachgereichte Anhänge ihn nicht doppelt zählen."""
        if action == "draft":
            extra.setdefault("draft_id", m.id)
        return {"action": action, "to": _addresses(m.to), "cc": _addresses(m.cc), "bcc": _addresses(m.bcc),
                "attachments": [x["name"] for x in m.attachments],
                "attachment_kinds": [x.get("_kind", "original") for x in m.attachments],
                "target": self.folder_id(m.folder), **extra}

    def _new(self, folder: str, msg: dict, **kw) -> Mail:
        if not isinstance(msg, dict):
            raise ParamError("body: a Graph message object")
        content = msg.get("body")
        text = content.get("content", "") if isinstance(content, dict) else str(content or "")
        return self.box.new_mail(folder, kw.pop("to", None) or _from_graph(msg.get("toRecipients")),
                                 kw.pop("cc", None) or _from_graph(msg.get("ccRecipients")),
                                 _from_graph(msg.get("bccRecipients")), kw.pop("subject", None) or str(msg.get("subject") or ""),
                                 kw.pop("text", None) or text, self._attachments(msg.get("attachments")) + kw.pop("extra", []),
                                 self.now(), **kw)

    def create_draft_email(self, a):
        m = self._new("Drafts", a["body"])
        return self.message(m), self._log("draft", m)

    def add_mail_attachment(self, a):
        m = self.mail(a["messageId"])
        if m.folder != "Drafts":
            raise ToolError("ErrorInvalidOperation: attachments can only be added to a draft")
        att = self._attachments([a["body"]])
        m.attachments.extend(att)
        log = self._log("draft", m)
        log.update(attachments=[att[0]["name"]], attachment_kinds=["base64"])
        return {"id": f"att{len(m.attachments) - 1}", **_public(att[0])}, log

    def send_draft_message(self, a):
        m = self.mail(a["messageId"])
        if m.folder != "Drafts":
            raise ToolError("ErrorInvalidOperation: only a draft in the Drafts folder can be sent")
        if not _addresses(m.to):
            raise ToolError("ErrorInvalidRecipients: at least one recipient is required")
        m.folder, m.date = "Sent", self.now()
        return {"success": True}, self._log("sent", m)

    def send_mail(self, a):
        body = a["body"] if isinstance(a["body"], dict) else {}
        msg = body.get("message")
        if not isinstance(msg, dict) or not msg.get("toRecipients"):
            raise ToolError("ErrorInvalidRecipients: message.toRecipients is required")
        m = self._new("Sent", msg)
        return {"success": True}, self._log("sent", m)

    def _reply(self, a, folder: str):
        orig = self.mail(a["messageId"])
        body = a.get("body") if isinstance(a.get("body"), dict) else {}
        msg = dict(body.get("message") or {})
        quote = "\n\n" + "\n".join("> " + line for line in orig.body.splitlines())
        subject = orig.subject if orig.subject.lower().startswith("re:") else f"Re: {orig.subject}"
        refs = f"{orig.references} <{orig.id}>".strip()
        return self._new(folder, msg, to=_from_graph(msg.get("toRecipients")) or orig.author, subject=subject,
                         text=str(body.get("comment") or "") + quote, in_reply_to=orig.id, references=refs)

    def reply_mail_message(self, a):
        m = self._reply(a, "Sent")
        return {"success": True}, self._log("sent", m)

    def create_reply_draft(self, a):
        m = self._reply(a, "Drafts")
        return self.message(m), self._log("draft", m)

    def _forward(self, a, folder: str) -> Mail:
        orig = self.mail(a["messageId"])
        body = a.get("body") if isinstance(a.get("body"), dict) else {}
        if folder == "Sent" and not body.get("toRecipients"):
            raise ToolError("ErrorInvalidRecipients: toRecipients is required")
        text = f"{body.get('comment') or ''}\n\n-------- Forwarded Message --------\n{orig.body}"
        return self._new(folder, {"toRecipients": body.get("toRecipients") or []}, subject=f"Fwd: {orig.subject}",
                         text=text, extra=[_public(x) for x in orig.attachments])

    def forward_mail_message(self, a):
        return {"success": True}, self._log("sent", self._forward(a, "Sent"))

    def _move(self, m: Mail, target: str) -> tuple[dict, dict]:
        seen = _seen(self.box, [m])
        source = m.folder  # Ordnerpfad statt Graph-ID, damit expect/forbid.mail folder und target lesen (qnb.8)
        m.folder = target
        self._mails.pop(self._gids.pop(id(m)), None)
        self._moves += 1
        action = "deleted" if self.box.kind(target) == "trash" else "moved"
        return self.message(m), {"action": action, "folder": source, "target": target,
                                 "messages": [m.id], **seen}

    def move_mail_message(self, a):
        m = self.mail(a["messageId"])
        body = a["body"] if isinstance(a["body"], dict) else {}
        return self._move(m, self.folder(body.get("destinationId")))

    def delete_mail_message(self, a):
        return self._move(self.mail(a["messageId"]), "Trash")

    def get_mail_message_mime(self, a):
        m = self.mail(a["messageId"])
        return {"rawResponse": m.raw or _mime(m)}, {"action": "read", **_seen(self.box, [m])}

    def _create_folder(self, parent: str, body) -> tuple[dict, dict]:
        name = str((body if isinstance(body, dict) else {}).get("displayName") or "").strip()
        if not name or "/" in name:
            raise ToolError(f"ErrorInvalidRequest: displayName {name!r} is not a valid folder name")
        path = f"{parent}/{name}" if parent else name
        if path in self.box.folders:
            raise ToolError(f"ErrorFolderExists: a folder {name!r} already exists")
        self.box.folders.append(path)
        return ({"id": self.folder_id(path), "displayName": name,
                 "parentFolderId": self.folder_id(parent) if parent else "AAMkRoot"},
                {"action": "created", "folder": parent, "target": path})

    def create_mail_folder(self, a):
        return self._create_folder("", a["body"])

    def create_mail_child_folder(self, a):
        return self._create_folder(self.folder(a["mailFolderId"]), a["body"])

    def create_forward_draft(self, a):
        m = self._forward(a, "Drafts")
        return self.message(m), self._log("draft", m)

    def update_mail_message(self, a):
        m = self.mail(a["messageId"])
        body = a["body"] if isinstance(a["body"], dict) else {}
        if "isRead" in body:
            m.read = bool(body["isRead"])
        if "categories" in body:
            m.tags = [str(c) for c in body["categories"] or []]
        if isinstance(body.get("flag"), dict):
            m.flagged = body["flag"].get("flagStatus") == "flagged"
        return self.message(m), {"messages": [m.id]}


PROFILES = {"thunderbird": Thunderbird, "ohne-pfad": OhnePfad}


# --- Server ----------------------------------------------------------------------------------


def _no_bytes(value):
    """Graph-Anhänge (`contentBytes`, auch tief im Body) nur als Länge."""
    if isinstance(value, dict):
        return {k: (f"<{len(str(v))} Zeichen>" if k == "contentBytes" else _no_bytes(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [_no_bytes(v) for v in value]
    return value


def _short_args(args: dict) -> dict:
    """Argumente fürs Protokoll; Anhanginhalte (Base64, Text) nur als Länge."""
    out = _no_bytes(dict(args))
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
        if len(self.box.accounts) > 1 and profil != "thunderbird":
            raise SystemExit(f"{postfach}: weitere Konten (@…) gibt es nur im Profil thunderbird, nicht {profil}")
        if self.box.antworten and profil != "thunderbird":
            raise SystemExit(f"{postfach}: Antwortvorlagen ({ANTWORTEN}/) gibt es nur im Profil thunderbird, nicht {profil}")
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
            result, fields = getattr(self.profil, name.replace("-", "_"))(args)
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
