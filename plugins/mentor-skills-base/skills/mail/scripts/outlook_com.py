#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pywin32>=306; sys_platform == 'win32'"]
# ///
"""Classic Outlook on Windows over COM, for the mail skill (ADR 0016). Output is always JSON.

Run from the working folder: `uv run '<mail skill folder>/scripts/outlook_com.py' <command> ...`,
every value in single quotes so `;` and spaces reach the script; a `'` inside a value becomes
`'\\''` in bash or zsh, `''` in PowerShell.
Commands: folders, list, search, thread, read, move, category, create-folder, plan, draft, send,
save. Nothing here removes a mail, moves one to the trash, empties a folder or forwards a mail;
`send` sends one draft from the Drafts folder and only with `send: allowed` under `## mail` in
`setup/tools.md`. Only the user's own mailbox and those under `shared-mailboxes` there are opened;
every other mailbox in the Outlook profile stays hidden and closed. Attachments, body files, plan
files and save folders must lie inside the working folder, the current folder.

Origin: patterns adapted from anasahmed07/Outlook-Classic-MCP, MIT licence,
Copyright (c) 2026 Anas Ahmed Shaikh, commit 6e764389bf79bb92bbb06a08226d93dca3427017:
- path check with resolve() and relative_to() (src/outlook_mcp/utils/paths.py), here bound to
  the working folder instead of the user profile;
- dates as naive local time, newest first by Sort("[ReceivedTime]", True)
  (src/outlook_mcp/client/mail.py); the period is checked while reading instead of with a
  date literal in Restrict, because Outlook parses those by the Windows regional settings;
- read a draft's properties before Send(), so a COM error on the moved item cannot make the
  caller retry and send twice (src/outlook_mcp/client/mail.py);
- folder by path: store name as first segment, names case-insensitive, short names for default
  folders (src/outlook_mcp/client/folders.py);
- SMTP address of an Exchange user through GetExchangeUser().PrimarySmtpAddress
  (src/outlook_mcp/client/contacts.py).
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

COMMANDS = ("folders", "list", "search", "thread", "read", "move", "category", "create-folder",
            "plan", "draft", "send", "save")

# OlDefaultFolders; the trash constant only serves to recognise that folder and refuse it.
DEFAULT_FOLDERS = {"inbox": 6, "sent": 5, "drafts": 16, "deleted": 3, "outbox": 4, "junk": 23}
ALIASES = {"inbox": "inbox", "sent": "sent", "drafts": "drafts", "deleted": "deleted", "trash": "deleted",
           "outbox": "outbox", "junk": "junk", "spam": "junk"}
NO_TARGET = {"deleted", "junk", "outbox"}          # never move into these or create folders there
NO_SEARCH = {"deleted", "junk", "outbox", "drafts"}  # left out of searches over all folders
OL_MAIL_ITEM, OL_MAIL_CLASS, OL_MSG_UNICODE, OL_FORMAT_HTML = 0, 43, 9, 2
NO_DATE_YEAR = 4501  # Outlook's "no date"
# "Archiv", "Archive 2025", "Archiv-alt", not "Archivierung"
ARCHIVE_FOLDER = re.compile(r"archiv(e|es)?(?![^\W\d_])", re.I)
ARCHIVE_STORE = re.compile(r"(online[- ]?|in-place )?archiv(e|es)?\b", re.I)

PROP = "http://schemas.microsoft.com/mapi/proptag/"
PR_MESSAGE_ID = PROP + "0x1035001F"
PR_IN_REPLY_TO = PROP + "0x1042001F"
PR_REFERENCES = PROP + "0x1039001F"
PR_SENDER_SMTP = PROP + "0x5D01001F"
PR_MAILBOX_OWNER_ENTRYID = PROP + "0x661B0102"  # owner of an Exchange mailbox store; a PST has none
FROM_FIELDS = ("urn:schemas:httpmail:fromname", "urn:schemas:httpmail:fromemail", PR_SENDER_SMTP)
TO_FIELDS = ("urn:schemas:httpmail:displayto", "urn:schemas:httpmail:displaycc")
SUBJECT_FIELDS = ("urn:schemas:httpmail:subject",)
TOPIC_FIELD = "urn:schemas:httpmail:thread-topic"


class Fail(Exception):
    """An error the caller can act on; its text goes out as `error`."""


# --- working folder ----------------------------------------------------------------------------

def inside(root: Path, raw: str, what: str) -> Path:
    """Resolve `raw` (relative to the working folder or absolute) and require it inside `root`."""
    if not raw:
        raise Fail(f"{what} path is empty")
    path = Path(raw)
    path = (path if path.is_absolute() else root / path).resolve()
    try:
        path.relative_to(root)
    except ValueError:
        raise Fail(f"{what} '{raw}' is outside the working folder {root}") from None
    return path


def existing_file(root: Path, raw: str, what: str) -> Path:
    path = inside(root, raw, what)
    if not path.is_file():
        raise Fail(f"{what} '{raw}' not found in the working folder")
    return path


def mail_setting(root: Path, key: str) -> str | None:
    """The value of `key:` under `## mail` in setup/tools.md, the whole rest of the line."""
    tools = root / "setup" / "tools.md"
    if not tools.is_file():
        return None
    section = re.search(r"^## mail[ \t]*\n(.*?)(?=^## |\Z)", tools.read_text(encoding="utf-8"), re.M | re.S)
    if not section:
        return None
    value = re.search(rf"^{re.escape(key)}:(.*)$", section.group(1), re.M)
    return value.group(1).strip() if value else None


def send_setting(root: Path) -> str | None:
    """`allowed` or `drafts-only`, exactly; anything else, the format line `allowed | drafts-only` too, is None."""
    value = mail_setting(root, "send")
    return value if value in ("allowed", "drafts-only") else None


def shared_mailboxes(root: Path) -> list[str]:
    value = mail_setting(root, "shared-mailboxes") or ""
    return [v.strip().lower() for v in value.split(",") if v.strip() and v.strip().lower() != "none"]


# --- values ------------------------------------------------------------------------------------

def day(text: str, option: str) -> dt.datetime:
    try:
        return dt.datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        raise Fail(f"{option} '{text}' is not a date as YYYY-MM-DD") from None


def iso(value) -> str | None:
    """COM dates are local wall time; pywin32 may label them UTC, so the zone is dropped."""
    value = local(value)
    return value.isoformat(timespec="seconds") if value else None


def local(value) -> dt.datetime | None:
    if value is None or value.year >= NO_DATE_YEAR:
        return None
    return dt.datetime(value.year, value.month, value.day, value.hour, value.minute, value.second)


def dasl_like(fields, text: str) -> str:
    value = text.replace("'", "''")
    return "(" + " OR ".join(f"\"{f}\" LIKE '%{value}%'" for f in fields) + ")"


def prop(mail, name: str):
    try:
        return mail.PropertyAccessor.GetProperty(name) or None
    except Exception:
        return None


def sender_address(mail) -> str:
    if getattr(mail, "SenderEmailType", "") == "EX":
        try:
            return mail.Sender.GetExchangeUser().PrimarySmtpAddress
        except Exception:
            return prop(mail, PR_SENDER_SMTP) or mail.SenderEmailAddress
    return mail.SenderEmailAddress


def attachment_names(mail) -> list[str]:
    return [a.FileName for a in mail.Attachments]


def categories(mail) -> list[str]:
    """Outlook joins categories with the Windows list separator: ',' or ';' by region."""
    return [c.strip() for c in re.split(r"[;,]", mail.Categories or "") if c.strip()]


def list_separator() -> str:
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\International") as key:
            return winreg.QueryValueEx(key, "sList")[0] or ","
    except Exception:
        return ","


def mail_id(mail) -> str:
    return f"{mail.Parent.StoreID}.{mail.EntryID}"


# --- Outlook -----------------------------------------------------------------------------------

def connect():
    try:
        import win32com.client
    except ImportError:
        raise Fail("Outlook over COM needs Windows with classic Outlook and pywin32; "
                   "start the script there with uv run, which installs pywin32") from None
    try:
        return win32com.client.Dispatch("Outlook.Application")
    except Exception as err:
        raise Fail(f"classic Outlook is not reachable over COM: {err}") from None


class Mailbox:
    """Outlook, connected on first use, so a refused command never touches it."""

    def __init__(self, app=None, shared=()):
        self._app = app
        self._ns = None
        self._defaults = None
        self._shared = [s.lower() for s in shared]
        self._own = None
        self._owners = {}

    @property
    def app(self):
        if self._app is None:
            self._app = connect()
        return self._app

    @property
    def ns(self):
        if self._ns is None:
            self._ns = self.app.GetNamespace("MAPI")
        return self._ns

    # folders
    def defaults(self) -> list[tuple[str, str]]:
        """(EntryID, kind) of each default folder in every open store."""
        if self._defaults is None:
            self._defaults = []
            for store in self.open_stores():
                for kind, number in DEFAULT_FOLDERS.items():
                    try:
                        self._defaults.append((store.GetDefaultFolder(number).EntryID, kind))
                    except Exception:
                        continue
        return self._defaults

    def same(self, a: str, b: str) -> bool:
        """EntryIDs come in short- and long-term forms; Outlook compares them, not the strings."""
        if a == b:
            return True
        try:
            return bool(self.ns.CompareEntryIDs(a, b))
        except Exception:
            return False

    def kind(self, folder) -> str:
        own = next((kind for entry, kind in self.defaults() if self.same(entry, folder.EntryID)), None)
        if own in NO_TARGET:
            return own
        if ARCHIVE_STORE.match(folder.Store.DisplayName):
            return "archive"  # every folder of an archive mailbox, its inbox too
        if own:
            return own
        parent = folder.Parent
        if getattr(parent, "EntryID", None) and getattr(parent, "Parent", None) is not None:
            inherited = self.kind(parent)  # first: an "Archive" below the trash is trash
            if inherited in ("deleted", "junk", "archive"):
                return inherited
        if ARCHIVE_FOLDER.match(folder.Name):
            return "archive"
        return "other"

    # mailboxes
    def own_store(self):
        if self._own is None:
            self._own = self.ns.GetDefaultFolder(DEFAULT_FOLDERS["inbox"]).Store
        return self._own

    def owner(self, store) -> str | None:
        """SMTP address of the store's owner (Exchange), read from the store itself; None for a PST."""
        if store.StoreID not in self._owners:
            try:
                access = store.PropertyAccessor
                entry = access.BinaryToString(access.GetProperty(PR_MAILBOX_OWNER_ENTRYID))
                user = self.ns.GetAddressEntryFromID(entry).GetExchangeUser()
                self._owners[store.StoreID] = user.PrimarySmtpAddress.lower() or None
            except Exception:
                self._owners[store.StoreID] = None
        return self._owners[store.StoreID]

    def is_open(self, store) -> bool:
        """The user's own mailbox, its online archive, or one under shared-mailboxes: by StoreID, by
        the whole display name, or by the owner's address. Never by a part of a name."""
        own = self.own_store()
        if store.StoreID == own.StoreID:
            return True
        mine = {n for n in (own.DisplayName.lower(), self.owner(own)) if n}
        name = store.DisplayName.lower()
        if name in mine or name in self._shared:
            return True
        archive = re.fullmatch(ARCHIVE_STORE.pattern + r"\s*[-–]\s*(.+)", name, re.I)
        if archive and archive.group(archive.lastindex).strip() in mine:
            return True  # "Online-Archiv - <own address>"
        owner = self.owner(store)
        return bool(owner) and (owner in mine or owner in self._shared)

    def open_stores(self) -> list:
        return [s for s in self.ns.Stores if self.is_open(s)]

    def require_open(self, store, what: str) -> None:
        if not self.is_open(store):
            raise Fail(f"{what} is in a mailbox that stays closed; only the user's own mailbox and those "
                       f"under shared-mailboxes in setup/tools.md are opened")

    def walk(self, mailboxes=None, stores=None):
        """Mail folders of every open mailbox, of the named ones (store display names) or of `stores`."""
        def down(folder):
            for sub in folder.Folders:
                if sub.DefaultItemType == OL_MAIL_ITEM:
                    yield sub
                    yield from down(sub)
        if stores is None:
            stores = self.open_stores()
        if mailboxes is not None:
            every, chosen = list(self.ns.Stores), set()
            for name in {m.lower() for m in mailboxes}:
                named = [s for s in every if s.DisplayName.lower() == name]
                if not named:
                    raise Fail(f"mailbox {name} not found; the command folders lists them")
                opened = [s.StoreID for s in named if self.is_open(s)]
                if not opened:
                    self.require_open(named[0], f"mailbox {named[0].DisplayName}")
                chosen.update(opened)
            stores = [s for s in stores if s.StoreID in chosen]
        for store in stores:
            yield from down(store.GetRootFolder())

    def own(self) -> str:
        """Display name of the user's own mailbox: the store of the default inbox."""
        return self.own_store().DisplayName

    def folder(self, name: str | None):
        name = (name or "inbox").strip()
        if name.lower() in ALIASES:
            return self.ns.GetDefaultFolder(DEFAULT_FOLDERS[ALIASES[name.lower()]])
        parts = [p for p in name.split("\\") if p]
        current = None
        named = [s for s in self.ns.Stores if parts and s.DisplayName.lower() == parts[0].lower()]
        if named:
            opened = [s for s in named if self.is_open(s)]
            if not opened:
                self.require_open(named[0], f"folder '{name}'")
            current, parts = opened[0].GetRootFolder(), parts[1:]
        if current is None:
            current = self.ns.GetDefaultFolder(DEFAULT_FOLDERS["inbox"]).Parent
        for part in parts:
            match = next((f for f in current.Folders if f.Name.lower() == part.lower()), None)
            if match is None:
                raise Fail(f"folder '{name}' not found ('{part}' missing under '{current.Name}'); "
                           f"the command folders lists the paths")
            current = match
        return current

    def item(self, ident: str):
        store, _, entry = ident.rpartition(".")
        closed = next((s for s in self.ns.Stores if s.StoreID == store and not self.is_open(s)), None)
        if closed is not None:  # refuse before Outlook opens the mail
            self.require_open(closed, f"mail {ident}")
        try:
            mail = self.ns.GetItemFromID(entry, store) if store else self.ns.GetItemFromID(entry)
        except Exception:
            raise Fail(f"no mail with id {ident}; take ids from list, search or thread") from None
        self.require_open(mail.Parent.Store, f"mail {ident}")
        if getattr(mail, "Class", OL_MAIL_CLASS) != OL_MAIL_CLASS:
            raise Fail(f"item {ident} is not a mail")
        return mail

    # mails
    def summary(self, mail) -> dict:
        return {
            "id": mail_id(mail),
            "folder": mail.Parent.FolderPath,
            "from": mail.SenderName,
            "from_address": sender_address(mail),
            "to": mail.To,
            "cc": mail.CC,
            "subject": mail.Subject,
            "received": iso(mail.ReceivedTime),
            "sent": iso(mail.SentOn),
            "unread": bool(mail.UnRead),
            "categories": categories(mail),
            "attachments": attachment_names(mail),
            "conversation_id": mail.ConversationID,
        }

    def full(self, mail) -> dict:
        data = self.summary(mail)
        data.update({
            "bcc": mail.BCC,
            "message_id": prop(mail, PR_MESSAGE_ID),
            "in_reply_to": prop(mail, PR_IN_REPLY_TO),
            "references": prop(mail, PR_REFERENCES),
            "conversation_topic": mail.ConversationTopic,
            "attachments": [{"name": a.FileName, "size": a.Size} for a in mail.Attachments],
            "body": mail.Body,
        })
        return data

    def mails_in(self, folder, since=None, until=None, unread=False, dasl=None):
        """Mails of one folder received in [since, until), newest first, read one by one.

        Returns (mails, count): count is Outlook's own count when no period is set, else None.
        """
        items = folder.Items
        if unread:
            items = items.Restrict("[UnRead] = True")
        if dasl:
            items = items.Restrict("@SQL=" + dasl)
        items.Sort("[ReceivedTime]", True)

        def read():
            for mail in items:
                if getattr(mail, "Class", OL_MAIL_CLASS) != OL_MAIL_CLASS:
                    continue
                received = local(mail.ReceivedTime)
                if since or until:
                    if received is None or (until and received >= until):
                        continue
                    if since and received < since:
                        break
                yield mail
        return read(), (None if since or until else items.Count)


# --- commands ----------------------------------------------------------------------------------

def period(args):
    since = day(args.since, "--since") if args.since else None
    until = day(args.until, "--until") + dt.timedelta(days=1) if args.until else None
    return since, until


def newest_first(box, folders, args, **query):
    """Summaries of the newest --max mails over all folders, and how many match in total."""
    since, until = period(args)
    hits, total = [], 0
    for folder in folders:
        mails, count = box.mails_in(folder, since, until, **query)
        taken = 0
        for mail in mails:
            if taken == args.max:
                if count is not None:
                    break
                total += 1
                continue
            hits.append(box.summary(mail))
            taken += 1
            total += 1
        if count is not None:
            total += count - taken
    hits.sort(key=lambda h: h["received"] or "", reverse=True)
    return {"mails": hits[:args.max], "total": total}


def cmd_folders(box, args, root):
    return {"folders": [{"path": f.FolderPath, "name": f.Name, "kind": box.kind(f), "items": f.Items.Count,
                         "unread": f.UnReadItemCount} for f in box.walk()]}


def cmd_list(box, args, root):
    period(args)
    folder = box.folder(args.folder)
    return {"folder": folder.FolderPath, **newest_first(box, [folder], args, unread=args.unread)}


def cmd_search(box, args, root):
    parts = [dasl_like(fields, value) for fields, value in
             ((FROM_FIELDS, args.sender), (TO_FIELDS, args.to), (SUBJECT_FIELDS, args.subject)) if value]
    if not parts and not args.since and not args.until:
        raise Fail("search needs --from, --to, --subject, --since or --until")
    period(args)
    if args.folder:
        folders = [box.folder(args.folder)]
    else:
        mailboxes = [box.own(), *args.mailbox]
        folders = [f for f in box.walk(mailboxes) if box.kind(f) not in NO_SEARCH]
    return newest_first(box, folders, args, dasl=" AND ".join(parts) or None)


def cmd_thread(box, args, root):
    anchor = box.item(args.id)
    conversation = None
    try:
        conversation = anchor.GetConversation()
    except Exception:
        conversation = None
    found, via = [], "conversation"
    if conversation is not None:
        def down(items):
            for item in items:
                yield item
                yield from down(conversation.GetChildren(item))
        found = [m for m in down(conversation.GetRootItems())
                 if getattr(m, "Class", OL_MAIL_CLASS) == OL_MAIL_CLASS and box.is_open(m.Parent.Store)
                 and box.kind(m.Parent) not in NO_SEARCH]
    else:
        via = "topic"
        topic = anchor.ConversationTopic.replace("'", "''")
        for folder in box.walk(stores=[anchor.Parent.Store]):
            if box.kind(folder) not in NO_SEARCH:
                found += list(box.mails_in(folder, dasl=f"\"{TOPIC_FIELD}\" = '{topic}'")[0])
        if anchor.ConversationID:
            found = [m for m in found if not m.ConversationID or m.ConversationID == anchor.ConversationID]
    found.sort(key=lambda m: iso(m.ReceivedTime) or iso(m.SentOn) or "")
    return {"via": via, "mails": [box.summary(m) for m in found]}


def cmd_read(box, args, root):
    return {"mail": box.full(box.item(args.id))}


def move(box, ident: str, target_name: str) -> dict:
    mail = box.item(ident)
    source = box.kind(mail.Parent)
    if source == "archive":
        raise Fail(f"moving out of the archive is not allowed ({mail.Parent.FolderPath})")
    target = box.folder(target_name)
    if target.DefaultItemType != OL_MAIL_ITEM:
        raise Fail(f"{target.FolderPath} is not a mail folder")
    kind = box.kind(target)
    if kind in NO_TARGET:
        raise Fail(f"moving into {target.FolderPath} ({kind}) is not allowed")
    moved = mail.Move(target)
    return {"id": mail_id(moved), "folder": target.FolderPath, "subject": moved.Subject}


def add_category(box, ident: str, name: str) -> dict:
    name = name.strip()
    if not name or "," in name or ";" in name:
        raise Fail("a category name must not be empty or contain , or ;")
    mail = box.item(ident)
    current = categories(mail)
    if name.lower() not in (c.lower() for c in current):
        text = mail.Categories or ""
        sep = ";" if ";" in text else "," if "," in text else list_separator()
        current.append(name)
        mail.Categories = f"{sep} ".join(current)
        mail.Save()
    return {"id": ident, "categories": current}


def create_folder(box, parent_name: str, name: str) -> dict:
    name = name.strip()
    if not name or "\\" in name or "/" in name:
        raise Fail("a folder name must not be empty or contain \\ or /")
    parent = box.folder(parent_name)
    if parent.DefaultItemType != OL_MAIL_ITEM:
        raise Fail(f"{parent.FolderPath} is not a mail folder")
    kind = box.kind(parent)
    if kind in NO_TARGET:
        raise Fail(f"creating folders in {parent.FolderPath} ({kind}) is not allowed")
    existing = next((f for f in parent.Folders if f.Name.lower() == name.lower()), None)
    if existing is not None:
        return {"path": existing.FolderPath, "created": False}
    return {"path": parent.Folders.Add(name).FolderPath, "created": True}


def cmd_move(box, args, root):
    return move(box, args.id, args.to)


def cmd_category(box, args, root):
    return add_category(box, args.id, args.name)


def cmd_create_folder(box, args, root):
    return create_folder(box, args.parent, args.name)


PLAN_STEPS = {
    "create-folder": (("parent", "name"), create_folder),
    "move": (("id", "to"), move),
    "category": (("id", "name"), add_category),
}


def cmd_plan(box, args, root):
    path = existing_file(root, args.file, "plan file")
    try:
        steps = json.loads(path.read_text(encoding="utf-8"))["steps"]
    except (ValueError, KeyError, TypeError):
        raise Fail("the plan file must be JSON with a list under \"steps\"") from None
    if not isinstance(steps, list):
        raise Fail("the plan file must be JSON with a list under \"steps\"")
    for number, step in enumerate(steps, 1):
        action = step.get("action") if isinstance(step, dict) else None
        if action not in PLAN_STEPS:
            raise Fail(f"step {number}: unknown action '{action}'; allowed: {', '.join(PLAN_STEPS)}")
        missing = [k for k in PLAN_STEPS[action][0] if not isinstance(step.get(k), str) or not step[k]]
        if missing:
            raise Fail(f"step {number} ({action}) lacks {', '.join(missing)}")
    results, moved = [], {}
    for number, step in enumerate(steps, 1):
        keys, run = PLAN_STEPS[step["action"]]
        values = [moved.get(step[k], step[k]) if k == "id" else step[k] for k in keys]
        try:
            result = run(box, *values)
            if step["action"] == "move":
                moved[step["id"]] = result["id"]
            results.append({"step": number, "action": step["action"], "ok": True, **result})
        except Fail as err:
            results.append({"step": number, "action": step["action"], "ok": False, "error": str(err)})
        except Exception as err:
            results.append({"step": number, "action": step["action"], "ok": False, "error": f"Outlook: {err}"})
    failed = sum(1 for r in results if not r["ok"])
    return {"ok": failed == 0, "results": results, "done": len(results) - failed, "failed": failed}


def put_above_quote(mail, text: str) -> None:
    """Put the reply text above the quoted mail, keeping an HTML quote as HTML."""
    if getattr(mail, "BodyFormat", None) == OL_FORMAT_HTML:
        page = mail.HTMLBody or ""
        block = "<div>" + html.escape(text).replace("\n", "<br>\n") + "</div>"
        start = re.search(r"<body[^>]*>", page, re.I)
        mail.HTMLBody = page[:start.end()] + block + page[start.end():] if start else block + page
    else:
        mail.Body = text + "\n\n" + (mail.Body or "")


def cmd_draft(box, args, root):
    files = [existing_file(root, raw, "attachment") for raw in args.attach]
    if args.body_file:
        body = existing_file(root, args.body_file, "body file").read_text(encoding="utf-8")
    else:
        body = args.body or ""
    if args.reply_to:
        original = box.item(args.reply_to)
        mail = original.ReplyAll() if args.reply_all else original.Reply()
        put_above_quote(mail, body)
    else:
        if not args.to or not args.subject:
            raise Fail("a new draft needs --to and --subject (or --reply-to)")
        mail = box.app.CreateItem(OL_MAIL_ITEM)
        mail.Body = body
    if args.to:
        mail.To = args.to
    if args.cc:
        mail.CC = args.cc
    if args.bcc:
        mail.BCC = args.bcc
    if args.subject:
        mail.Subject = args.subject
    for path in files:
        mail.Attachments.Add(str(path))
    created = dt.datetime.now().isoformat(timespec="seconds")
    mail.Save()
    return {"id": mail_id(mail), "folder": mail.Parent.FolderPath, "subject": mail.Subject, "to": mail.To,
            "cc": mail.CC, "bcc": mail.BCC, "attachments": attachment_names(mail), "created": created}


def cmd_send(box, args, root):
    setting = send_setting(root)
    if setting == "drafts-only":
        raise Fail("sending is switched off in setup/tools.md (send: drafts-only); "
                   "the draft stays in the Drafts folder for the user to send")
    if setting != "allowed":
        raise Fail("setup/tools.md has no 'send: allowed' under ## mail; sending stays off until /setup records it")
    mail = box.item(args.id)
    if box.kind(mail.Parent) != "drafts" or mail.Sent:
        raise Fail(f"{args.id} is not a draft in the Drafts folder; only drafts are sent")
    # Read everything before Send(): afterwards the item has moved and reading it fails.
    sent = {"sent": True, "subject": mail.Subject, "to": mail.To, "cc": mail.CC, "bcc": mail.BCC,
            "attachments": attachment_names(mail), "conversation_id": mail.ConversationID,
            "requested": dt.datetime.now().isoformat(timespec="seconds")}
    mail.Send()
    return sent


def file_name(mail, suffix: str) -> str:
    when = (iso(mail.ReceivedTime) or iso(mail.SentOn) or dt.datetime.now().isoformat())[:10]
    subject = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", mail.Subject or "no subject")
    subject = re.sub(r"\s+", " ", subject).strip().rstrip(".")[:80] or "no subject"
    return f"{when} {subject}{suffix}"


def free_path(folder: Path, name: str) -> Path:
    path = folder / name
    stem, suffix, n = path.stem, path.suffix, 2
    while path.exists():
        path = folder / f"{stem} ({n}){suffix}"
        n += 1
    return path


def markdown(box, mail) -> str:
    data = box.full(mail)
    lines = [f"# {data['subject']}", "",
             f"- From: {data['from']} <{data['from_address']}>",
             f"- To: {data['to']}"]
    if data["cc"]:
        lines.append(f"- Cc: {data['cc']}")
    lines += [f"- Date: {data['received'] or data['sent']}",
              f"- Subject: {data['subject']}",
              f"- Message-ID: {data['message_id'] or '-'}",
              f"- Thread: {data['conversation_topic']}"]
    if data["attachments"]:
        names = ", ".join(a["name"] for a in data["attachments"])
        lines.append(f"- Attachments (not stored in this file): {names}")
    return "\n".join(lines) + "\n\n" + (data["body"] or "").strip() + "\n"


def cmd_save(box, args, root):
    folder = inside(root, args.dir, "save folder")
    mail = box.item(args.id)
    folder.mkdir(parents=True, exist_ok=True)
    path = free_path(folder, file_name(mail, "." + args.format))
    missing = []
    if args.format == "msg":
        mail.SaveAs(str(path), OL_MSG_UNICODE)
    else:
        path.write_text(markdown(box, mail), encoding="utf-8")
        missing = attachment_names(mail)
    return {"path": path.relative_to(root).as_posix(), "format": args.format, "attachments_missing": missing}


# --- command line ------------------------------------------------------------------------------

class Parser(argparse.ArgumentParser):
    """Usage errors as JSON; options only spelled out, so `--subj` never half works (glue_values)."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message):
        raise Fail(f"usage: {message}")


# Same function in eml_draft.py; both scripts run on their own, without a shared module.
def glue_values(p: argparse.ArgumentParser, argv: list[str]) -> list[str]:
    """`--subject -Rückfrage` becomes `--subject=-Rückfrage`: argparse reads a value starting with `-`
    as an option. A known option after an option stays an option, so a missing value is still an error."""
    parsers, takes, known = [p], set(), set()
    while parsers:
        for action in parsers.pop()._actions:
            known.update(action.option_strings)
            if action.option_strings and action.nargs != 0:
                takes.update(action.option_strings)
            if isinstance(action, argparse._SubParsersAction):
                parsers.extend(action.choices.values())
    out, i = [], 0
    while i < len(argv):
        arg = argv[i]
        if arg in takes and i + 1 < len(argv) and argv[i + 1].startswith("-") \
                and argv[i + 1].split("=", 1)[0] not in known:
            out.append(f"{arg}={argv[i + 1]}")
            i += 2
            continue
        out.append(arg)
        i += 1
    return out


def parser() -> Parser:
    p = Parser(prog="outlook_com.py", description="Classic Outlook over COM for the mail skill; output JSON.")
    sub = p.add_subparsers(dest="command", required=True, parser_class=Parser)

    sub.add_parser("folders", help="list mail folders with path and kind")

    def period_options(cmd):
        cmd.add_argument("--since", help="first day, YYYY-MM-DD")
        cmd.add_argument("--until", help="last day, YYYY-MM-DD, inclusive")
        cmd.add_argument("--max", type=int, default=50)

    cmd = sub.add_parser("list", help="mails of one folder, newest first")
    cmd.add_argument("--folder", help="path from folders, or inbox, sent, drafts (default inbox)")
    cmd.add_argument("--unread", action="store_true")
    period_options(cmd)

    cmd = sub.add_parser("search", help="mails by sender, recipient or subject")
    cmd.add_argument("--from", dest="sender")
    cmd.add_argument("--to")
    cmd.add_argument("--subject")
    cmd.add_argument("--folder", help="one folder; default all except trash, junk, drafts, outbox")
    cmd.add_argument("--mailbox", action="append", default=[],
                     help="also search this mailbox (display name from folders); default only the own one")
    period_options(cmd)

    for name, help_text in (("thread", "every mail of the conversation, oldest first"),
                            ("read", "one mail with body, Message-ID and attachments")):
        sub.add_parser(name, help=help_text).add_argument("--id", required=True)

    cmd = sub.add_parser("move", help="move one mail")
    cmd.add_argument("--id", required=True)
    cmd.add_argument("--to", required=True)

    cmd = sub.add_parser("category", help="add a category to one mail")
    cmd.add_argument("--id", required=True)
    cmd.add_argument("--name", required=True)

    cmd = sub.add_parser("create-folder", help="create a subfolder")
    cmd.add_argument("--parent", required=True)
    cmd.add_argument("--name", required=True)

    sub.add_parser("plan", help="run a sort plan from a JSON file").add_argument("--file", required=True)

    cmd = sub.add_parser("draft", help="save a draft in the Drafts folder")
    cmd.add_argument("--to")
    cmd.add_argument("--cc")
    cmd.add_argument("--bcc")
    cmd.add_argument("--subject")
    body = cmd.add_mutually_exclusive_group()
    body.add_argument("--body")
    body.add_argument("--body-file")
    cmd.add_argument("--attach", action="append", default=[])
    cmd.add_argument("--reply-to", help="id of the mail to answer; keeps the thread")
    cmd.add_argument("--reply-all", action="store_true")

    sub.add_parser("send", help="send one draft").add_argument("--id", required=True)

    cmd = sub.add_parser("save", help="store one mail as a file")
    cmd.add_argument("--id", required=True)
    cmd.add_argument("--dir", required=True)
    cmd.add_argument("--format", choices=("msg", "md"), default="msg")
    return p


def execute(argv: list[str], app=None, root: Path | None = None) -> tuple[int, dict]:
    """Run one command; `root` is the working folder, the current folder unless a test passes one."""
    try:
        p = parser()
        args = p.parse_args(glue_values(p, argv))
        root = Path(root or Path.cwd()).resolve()
        handler = globals()["cmd_" + args.command.replace("-", "_")]
        out = handler(Mailbox(app, shared_mailboxes(root)), args, root)
    except Fail as err:
        return 1, {"ok": False, "error": str(err)}
    except Exception as err:
        return 1, {"ok": False, "error": f"Outlook: {err}"}
    out = {"ok": True, **out}
    return (0 if out["ok"] else 1), out


def main(argv: list[str] | None = None, app=None, root: Path | None = None) -> int:
    code, out = execute(sys.argv[1:] if argv is None else argv, app, root)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(main())
