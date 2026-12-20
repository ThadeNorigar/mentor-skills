"""COM-Attrappe für klassisches Outlook (mentor-skills-qnb.9), ohne Windows.

Spielt den Teil des Outlook-Objektmodells nach, den `skills/base/mail/scripts/outlook_com.py`
nutzt: Application, Namespace, Store, Folder, Items mit Sort und Restrict (Jet-Datumsfilter und
DASL mit LIKE), MailItem mit PropertyAccessor, Attachments, Move, Save, Send, SaveAs, Reply und
GetConversation. Jede Änderung landet in `app.log`. Löschen gibt es nicht: ein Aufruf schlägt
den Test fehl. Personen und Firmen sind erfunden.
"""

from __future__ import annotations

import datetime as dt
import itertools
import re

INBOX, SENT, DRAFTS, DELETED, OUTBOX, JUNK = 6, 5, 16, 3, 4, 23
DEFAULTS = {INBOX: "Posteingang", SENT: "Gesendete Elemente", DRAFTS: "Entwürfe",
            DELETED: "Gelöschte Elemente", OUTBOX: "Postausgang", JUNK: "Junk-E-Mail"}
PR_MESSAGE_ID = "http://schemas.microsoft.com/mapi/proptag/0x1035001F"
PR_IN_REPLY_TO = "http://schemas.microsoft.com/mapi/proptag/0x1042001F"
PR_REFERENCES = "http://schemas.microsoft.com/mapi/proptag/0x1039001F"
PR_SENDER_SMTP = "http://schemas.microsoft.com/mapi/proptag/0x5D01001F"
PR_MAILBOX_OWNER_ENTRYID = "http://schemas.microsoft.com/mapi/proptag/0x661B0102"
DASL_FIELDS = {
    "urn:schemas:httpmail:fromname": lambda m: m.SenderName,
    "urn:schemas:httpmail:fromemail": lambda m: m.SenderEmailAddress,
    PR_SENDER_SMTP: lambda m: m._smtp,
    "urn:schemas:httpmail:subject": lambda m: m.Subject,
    "urn:schemas:httpmail:displayto": lambda m: m.To,
    "urn:schemas:httpmail:displaycc": lambda m: m.CC,
    "urn:schemas:httpmail:thread-topic": lambda m: m.ConversationTopic,
}
_ids = itertools.count(1)


def _new_id() -> str:
    return f"{next(_ids):08X}"


class Collection:
    """1-basierte COM-Sammlung, iterierbar."""

    def __init__(self, items=None):
        self._items = list(items or [])

    def __iter__(self):
        return iter(list(self._items))

    @property
    def Count(self):
        return len(self._items)

    def Item(self, index):
        return self._items[index - 1]


class Attachment:
    def __init__(self, path: str):
        self.FileName = path.replace("\\", "/").rsplit("/", 1)[-1]
        self.Size = 1234
        self.path = path


class Attachments(Collection):
    def __init__(self, mail, names=()):
        super().__init__([Attachment(n) for n in names])
        self._mail = mail

    def Add(self, path):
        self._mail._app.log.append(("attach", self._mail.Subject, path))
        att = Attachment(path)
        self._items.append(att)
        return att


class PropertyAccessor:
    def __init__(self, mail):
        self._mail = mail

    def GetProperty(self, name):
        if name not in self._mail._props:
            raise RuntimeError(f"property {name} not found")
        return self._mail._props[name]


class ExchangeUser:
    def __init__(self, smtp):
        self.PrimarySmtpAddress = smtp


class AddressEntry:
    def __init__(self, smtp):
        self._smtp = smtp

    def GetExchangeUser(self):
        return ExchangeUser(self._smtp)


class Conversation:
    def __init__(self, mails):
        self._mails = mails

    def GetRootItems(self):
        return Collection(self._mails[:1])

    def GetChildren(self, item):
        if item is self._mails[0]:
            return Collection(self._mails[1:])
        return Collection()


class MailItem:
    Class = 43

    def __init__(self, app, *, subject="", sender="", address="", to="", cc="", bcc="",
                 received=None, sent=None, unread=False, body="", attachments=(),
                 message_id=None, in_reply_to=None, references=None, conversation=None,
                 categories="", exchange=False, html=None):
        self._app = app
        self.EntryID = _new_id()
        self.Subject = subject
        self.SenderName = sender
        self._smtp = address
        self.SenderEmailType = "EX" if exchange else "SMTP"
        self.SenderEmailAddress = (f"/O=KONTOR/OU=EXCHANGE/CN=RECIPIENTS/CN={sender.upper().replace(' ', '')}"
                                   if exchange else address)
        self.Sender = AddressEntry(address)
        self.To, self.CC, self.BCC = to, cc, bcc
        self.ReceivedTime = received or dt.datetime(4501, 1, 1)
        self.SentOn = sent or self.ReceivedTime
        self.UnRead = unread
        self.Body = body
        if html is not None:
            self.BodyFormat, self.HTMLBody = 2, html
        self.Categories = categories
        self.Sent = sent is not None or received is not None
        self.Attachments = Attachments(self, attachments)
        self.ConversationTopic = re.sub(r"^((re|aw|fwd|wg):\s*)+", "", subject, flags=re.I)
        self.ConversationID = conversation or f"CONV-{self.ConversationTopic}"
        self._props = {PR_SENDER_SMTP: address}
        if message_id:
            self._props[PR_MESSAGE_ID] = message_id
        if in_reply_to:
            self._props[PR_IN_REPLY_TO] = in_reply_to
        if references:
            self._props[PR_REFERENCES] = references
        self.PropertyAccessor = PropertyAccessor(self)
        self.Parent = None
        self._moved = False

    def _alive(self):
        if self._moved:
            raise RuntimeError("The item has been moved or deleted.")

    def Move(self, folder):
        self._alive()
        self._app.log.append(("move", self.Subject, folder.FolderPath))
        self.Parent._items.remove(self)
        self._moved = True
        clone = MailItem.__new__(MailItem)
        clone.__dict__.update({k: v for k, v in self.__dict__.items()})
        clone._moved = False
        clone.EntryID = _new_id()
        clone.PropertyAccessor = PropertyAccessor(clone)
        folder._add(clone)
        return clone

    def Save(self):
        self._alive()
        self._app.log.append(("save", self.Subject))
        if self.Parent is None:
            self._app._ns._drafts()._add(self)

    def Send(self):
        self._alive()
        if self._app.send_fails:
            raise RuntimeError("Outlook cannot send right now.")
        self._app.log.append(("send", self.Subject, self.To, self.CC, self.BCC,
                              [a.FileName for a in self.Attachments]))
        self.Parent._items.remove(self)
        self._moved = True
        self._app.sent.append(self)

    def SaveAs(self, path, kind):
        self._alive()
        self._app.log.append(("saveas", self.Subject, path, kind))
        with open(path, "wb") as fh:
            fh.write(b"MSG-ATTRAPPE")

    def Reply(self):
        self._alive()
        reply = MailItem(self._app, subject=f"AW: {self.Subject}", to=self._smtp,
                         body=f"\n-----\nVon: {self.SenderName}\n{self.Body}",
                         conversation=self.ConversationID)
        reply.Sent = False
        if getattr(self, "BodyFormat", 1) == 2:
            reply.BodyFormat, reply.HTMLBody = 2, f'<html><body lang="de"><p>Von: {self.SenderName}</p>{self.HTMLBody}</body></html>'
        return reply

    def ReplyAll(self):
        reply = self.Reply()
        reply.CC = self.CC
        return reply

    def GetConversation(self):
        if not self._app.conversations:
            return None
        found = [m for m in self._app._ns._all_items() if m.ConversationID == self.ConversationID]
        found.sort(key=lambda m: m.ReceivedTime)
        return Conversation(found)

    def __getattr__(self, name):
        if name in ("Delete", "PermanentDelete", "Forward"):
            raise AssertionError(f"MailItem.{name} darf das Skript nie aufrufen")
        raise AttributeError(name)


def _jet_date(text: str) -> dt.datetime:
    return dt.datetime.strptime(text, "%m/%d/%Y %I:%M %p")


def _match_jet(mail, clause: str) -> bool:
    clause = clause.strip()
    if clause == "[UnRead] = True":
        return bool(mail.UnRead)
    m = re.fullmatch(r"\[ReceivedTime\] (>=|<=|<|>) '([^']+)'", clause)
    if not m:
        raise ValueError(f"Attrappe kennt den Jet-Filter nicht: {clause!r}")
    op, when = m.group(1), _jet_date(m.group(2))
    value = mail.ReceivedTime
    return {">=": value >= when, "<=": value <= when, "<": value < when, ">": value > when}[op]


def _match_dasl(mail, text: str) -> bool:
    clauses = []

    def token(m):
        prop, op, raw = m.group(1), m.group(2), m.group(3).replace("''", "'")
        if prop not in DASL_FIELDS:
            raise ValueError(f"Attrappe kennt die DASL-Eigenschaft nicht: {prop}")
        value = (DASL_FIELDS[prop](mail) or "").lower()
        if op == "LIKE":
            hit = raw.strip("%").lower() in value
        else:
            hit = raw.lower() == value
        clauses.append(hit)
        return f" C{len(clauses) - 1} "

    expr = re.sub(r'"([^"]+)" (LIKE|=) \'((?:[^\']|\'\')*)\'', token, text)
    if re.search(r"[^()\sC0-9ANDOR]", expr):
        raise ValueError(f"Attrappe versteht den DASL-Filter nicht: {text!r}")
    expr = expr.replace("AND", " and ").replace("OR", " or ")
    expr = re.sub(r"C(\d+)", lambda m: str(clauses[int(m.group(1))]), expr)
    return eval(expr, {"__builtins__": {}}, {})  # noqa: S307 - nur Testattrappe, Ausdruck geprüft


class Items(Collection):
    def __init__(self, mails, folder=None):
        super().__init__(mails)
        self._folder = folder

    def Sort(self, field, descending=False):
        assert field == "[ReceivedTime]", field
        self._items.sort(key=lambda m: m.ReceivedTime, reverse=bool(descending))

    def Restrict(self, text):
        self._folder and self._folder._app.filters.append(text)
        if text.startswith("@SQL="):
            keep = [m for m in self._items if _match_dasl(m, text[5:])]
        else:
            keep = [m for m in self._items if all(_match_jet(m, c) for c in text.split(" AND "))]
        return Items(keep, self._folder)


class Folders(Collection):
    def __init__(self, parent):
        super().__init__()
        self._parent = parent

    def Add(self, name):
        if any(f.Name.lower() == name.lower() for f in self._items):
            raise RuntimeError("Cannot create the folder. A folder with that name already exists.")
        self._parent._app.log.append(("create-folder", self._parent.FolderPath, name))
        return self._parent._child(name)


class Folder:
    def __init__(self, app, store, name, parent=None, kind=None, item_type=0):
        self._app = app
        self.Store = store
        self.StoreID = store.StoreID
        self.EntryID = _new_id()
        self.Name = name
        self.Parent = parent
        self.FolderPath = (parent.FolderPath if parent else "\\") + "\\" + name
        self.DefaultItemType = item_type
        self.Folders = Folders(self)
        self._items = []
        self._kind = kind

    def _child(self, name, kind=None, item_type=0):
        child = Folder(self._app, self.Store, name, self, kind, item_type)
        self.Folders._items.append(child)
        return child

    def _add(self, mail):
        mail.Parent = self
        self._items.append(mail)
        return mail

    @property
    def Items(self):
        return Items(self._items, self)

    @property
    def UnReadItemCount(self):
        return sum(1 for m in self._items if m.UnRead)


class StorePropertyAccessor:
    """Eigentümer eines Exchange-Postfachs als binäre EntryID; ein PST hat keinen."""

    def __init__(self, store):
        self._store = store

    def GetProperty(self, name):
        if name != PR_MAILBOX_OWNER_ENTRYID or not self._store._owner:
            raise RuntimeError(f"property {name} not found")
        return ("OWNER:" + self._store._owner).encode()

    def BinaryToString(self, value):
        return value.hex().upper()


class Store:
    def __init__(self, app, name, owner=None):
        self._app = app
        self.DisplayName = name
        self.StoreID = f"S{_new_id()}"
        self._root = Folder(app, self, name)
        self._defaults = {}
        self._owner = owner
        self.PropertyAccessor = StorePropertyAccessor(self)

    def GetRootFolder(self):
        self._app.touched.append(self.DisplayName)
        return self._root

    def GetDefaultFolder(self, kind):
        self._app.touched.append(self.DisplayName)
        if kind not in self._defaults:
            raise RuntimeError("The default folder does not exist in this store.")
        return LongId(self._defaults[kind])


class LongId:
    """Derselbe Ordner mit der langen Form der EntryID, wie Outlook sie teils liefert."""

    def __init__(self, folder):
        self.__dict__["_folder"] = folder
        self.__dict__["EntryID"] = "LONG-" + folder.EntryID

    def __getattr__(self, name):
        return getattr(self._folder, name)


class Namespace:
    def __init__(self, app):
        self._app = app
        self._stores = []

    @property
    def Stores(self):
        return Collection(self._stores)

    @property
    def Folders(self):
        return Collection([s._root for s in self._stores])

    def _drafts(self):
        return self._stores[0]._defaults[DRAFTS]

    def GetDefaultFolder(self, kind):
        return self._stores[0].GetDefaultFolder(kind)

    def _all_folders(self):
        def walk(folder):
            yield folder
            for sub in folder.Folders:
                yield from walk(sub)
        for store in self._stores:
            yield from walk(store._root)

    def _all_items(self):
        for folder in self._all_folders():
            yield from folder._items

    def CompareEntryIDs(self, a, b):
        return a.removeprefix("LONG-") == b.removeprefix("LONG-")

    def GetAddressEntryFromID(self, entry_id):
        raw = bytes.fromhex(entry_id).decode()
        if not raw.startswith("OWNER:"):
            raise RuntimeError("The operation failed. An object could not be found.")
        return AddressEntry(raw[6:])

    def GetItemFromID(self, entry_id, store_id=None):
        self._app.opened.append(store_id)
        for mail in self._all_items():
            if mail.EntryID == entry_id and (not store_id or mail.Parent.StoreID == store_id):
                return mail
        raise RuntimeError("The operation failed. An object could not be found.")


class Application:
    """Outlook.Application mit einem Postfach, optional einem Sammelpostfach."""

    def __init__(self, conversations=True):
        self.log = []
        self.filters = []
        self.touched = []  # DisplayName je Zugriff auf Stammordner oder Standardordner eines Stores
        self.opened = []  # StoreID je GetItemFromID
        self.sent = []
        self.conversations = conversations
        self.send_fails = False
        self._ns = Namespace(self)

    def GetNamespace(self, name):
        assert name == "MAPI"
        return self._ns

    def CreateItem(self, kind):
        assert kind == 0
        mail = MailItem(self, sender="Mara Sommer", address="mara.sommer@kontor-sommer.example")
        mail.Sent = False
        mail.ReceivedTime = dt.datetime(4501, 1, 1)
        return mail

    def add_store(self, name, *, archive_name=None, owner=None):
        store = Store(self, name, owner)
        for kind, label in DEFAULTS.items():
            store._defaults[kind] = store._root._child(label, kind)
        store._root._child("Kalender", item_type=1)
        if archive_name:
            store._root._child(archive_name)
        self._ns._stores.append(store)
        return store

    def mail(self, folder, **kw):
        return folder._add(MailItem(self, **kw))
