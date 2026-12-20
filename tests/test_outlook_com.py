"""Tests für das Outlook-Skript (skills/base/mail/scripts/outlook_com.py, mentor-skills-qnb.9).

Läuft gegen die COM-Attrappe in tests/outlook_attrappe.py, ohne Windows und ohne Outlook. Jeder
Befehl gibt JSON aus; geprüft wird von außen: Ausgabe, Rückgabewert und was im Postfach der
Attrappe ankommt. Personen und Firmen sind erfunden.
"""

import datetime as dt
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills/base/mail/scripts/outlook_com.py"
sys.path.insert(0, str(Path(__file__).resolve().parent))

import outlook_attrappe as oa  # noqa: E402

_spec = importlib.util.spec_from_file_location("outlook_com", SCRIPT)
oc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(oc)

ME = "mara.sommer@kontor-sommer.example"
INBOX = f"\\\\{ME}\\Posteingang"
SENT = f"\\\\{ME}\\Gesendete Elemente"
DRAFTS = f"\\\\{ME}\\Entwürfe"
DELETED = f"\\\\{ME}\\Gelöschte Elemente"
JUNK = f"\\\\{ME}\\Junk-E-Mail"
ARCHIVE = f"\\\\{ME}\\Archiv"
TOOLS_ALLOWED = "# Tools\n\n## mail\ntool: outlook-com\nsend: allowed\n\n## installed-skills\n"
SHARED = "info@kontor-sommer.example"
TOOLS_SHARED = f"# Tools\n\n## mail\ntool: outlook-com\nsend: drafts-only\nshared-mailboxes: {SHARED}\n"


def d(day, hour=9, minute=0):
    return dt.datetime(2026, 12, day, hour, minute)


class Box:
    """Postfach von Mara Sommer (Kontor Sommer) mit Sammelpostfach info@ und Archiv."""

    def __init__(self, root: Path, conversations=True):
        self.root = root
        self.app = oa.Application(conversations=conversations)
        me = self.app.add_store(ME, archive_name="Archiv", owner=ME)
        info = self.app.add_store("info@kontor-sommer.example", owner="info@kontor-sommer.example")
        f = {k: me._defaults[v] for k, v in
             (("inbox", oa.INBOX), ("sent", oa.SENT), ("drafts", oa.DRAFTS), ("deleted", oa.DELETED), ("junk", oa.JUNK))}
        self.folders = f
        self.archive = next(x for x in me._root.Folders if x.Name == "Archiv")
        self.kunden = f["inbox"]._child("Kunden")
        m = self.app.mail
        self.anfrage = m(f["inbox"], subject="Anfrage Büroeinrichtung", sender="Tobias Brandt",
                         address="t.brandt@brandt-moebel.example", to="Mara Sommer", received=d(14),
                         body="Guten Tag Frau Sommer, wir brauchen zwölf Schreibtische.",
                         message_id="<anfrage-1@brandt-moebel.example>", conversation="C-BRANDT")
        self.antwort = m(f["sent"], subject="AW: Anfrage Büroeinrichtung", sender="Mara Sommer",
                         address=ME, to="Tobias Brandt", received=d(15, 11), sent=d(15, 11),
                         message_id="<anfrage-2@kontor-sommer.example>",
                         in_reply_to="<anfrage-1@brandt-moebel.example>", conversation="C-BRANDT")
        self.rueck = m(f["inbox"], subject="AW: AW: Anfrage Büroeinrichtung", sender="Tobias Brandt",
                       address="t.brandt@brandt-moebel.example", to="Mara Sommer", cc="Jana Wolff",
                       received=d(18, 15, 30), unread=True, body="Danke, passt. Bitte schicken Sie das Angebot.",
                       attachments=["Grundriss.pdf"], message_id="<anfrage-3@brandt-moebel.example>",
                       in_reply_to="<anfrage-2@kontor-sommer.example>",
                       references="<anfrage-1@brandt-moebel.example> <anfrage-2@kontor-sommer.example>",
                       conversation="C-BRANDT")
        self.alt = m(self.archive, subject="Rahmenvertrag 2025", sender="Tobias Brandt",
                     address="t.brandt@brandt-moebel.example", received=dt.datetime(2025, 3, 2, 10, 0),
                     conversation="C-ALT")
        self.geloescht = m(f["deleted"], subject="AW: Anfrage Büroeinrichtung", sender="Tobias Brandt",
                           address="t.brandt@brandt-moebel.example", received=d(16), conversation="C-BRANDT")
        self.spam = m(f["junk"], subject="Gewinn!", sender="Tobias Brandt",
                      address="t.brandt@brandt-moebel.example", received=d(17))
        self.lindner = m(f["inbox"], subject="Rechnung 4711", sender="Petra Lindner",
                         address="p.lindner@lindner-druck.example", received=d(19, 8), unread=True,
                         exchange=True, categories="Buchhaltung")
        self.info = m(info._defaults[oa.INBOX], subject="Frage zu Öffnungszeiten", sender="Karl Ober",
                      address="k.ober@beispiel-mail.example", received=d(17, 12), unread=True)

    def run(self, *args):
        return run(self.app, self.root, *args)

    def write_tools(self, text=TOOLS_ALLOWED):
        (self.root / "setup").mkdir(exist_ok=True)
        (self.root / "setup/tools.md").write_text(text, encoding="utf-8")


def run(app, root, *args):
    code, out = oc.execute(list(args), app=app, root=root)
    return code, out


def ident(mail):
    return f"{mail.Parent.StoreID}.{mail.EntryID}"


@pytest.fixture
def box(tmp_path):
    return Box(tmp_path)


# --- Ordner ---------------------------------------------------------------------------------

def test_folders_lists_mail_folders_with_kind(box):
    box.write_tools(TOOLS_SHARED)
    code, out = box.run("folders")
    assert code == 0 and out["ok"]
    by_path = {f["path"]: f for f in out["folders"]}
    assert by_path[INBOX]["kind"] == "inbox"
    assert by_path[SENT]["kind"] == "sent"
    assert by_path[DRAFTS]["kind"] == "drafts"
    assert by_path[DELETED]["kind"] == "deleted"
    assert by_path[ARCHIVE]["kind"] == "archive"
    assert by_path[INBOX + "\\Kunden"]["kind"] == "other"
    assert by_path[INBOX]["unread"] == 2
    assert "\\\\info@kontor-sommer.example\\Posteingang" in by_path
    assert not any(p.endswith("Kalender") for p in by_path)


# --- Liste ----------------------------------------------------------------------------------

def test_list_inbox_newest_first(box):
    code, out = box.run("list")
    assert code == 0
    assert [m["subject"] for m in out["mails"]] == ["Rechnung 4711", "AW: AW: Anfrage Büroeinrichtung",
                                                    "Anfrage Büroeinrichtung"]
    first = out["mails"][1]
    assert first["from"] == "Tobias Brandt"
    assert first["from_address"] == "t.brandt@brandt-moebel.example"
    assert first["received"] == "2026-12-18T15:30:00"
    assert first["attachments"] == ["Grundriss.pdf"]
    assert first["unread"] is True
    assert first["id"] == ident(box.rueck)
    assert "body" not in first
    assert out["total"] == 3


def test_list_unread_and_period(box):
    code, out = box.run("list", "--unread")
    assert [m["subject"] for m in out["mails"]] == ["Rechnung 4711", "AW: AW: Anfrage Büroeinrichtung"]
    code, out = box.run("list", "--since", "2026-12-14", "--until", "2026-12-18")
    assert code == 0
    assert [m["subject"] for m in out["mails"]] == ["AW: AW: Anfrage Büroeinrichtung", "Anfrage Büroeinrichtung"]
    assert not any("ReceivedTime" in f for f in box.app.filters), "Datumsliterale hängen am Gebietsschema"


def test_list_max_reports_total(box):
    code, out = box.run("list", "--max", "1")
    assert len(out["mails"]) == 1 and out["total"] == 3
    code, out = box.run("list", "--max", "1", "--since", "2026-12-14")
    assert [m["subject"] for m in out["mails"]] == ["Rechnung 4711"] and out["total"] == 3


def test_list_reads_only_what_it_shows(box, monkeypatch):
    for n in range(300):
        box.app.mail(box.folders["inbox"], subject=f"Alt {n}", sender="Karl Ober",
                     address="k.ober@beispiel-mail.example", received=dt.datetime(2026, 1, 1, 8, 0))
    read = []
    monkeypatch.setattr(oc.Mailbox, "summary", lambda self, m, f=oc.Mailbox.summary: read.append(m) or f(self, m))
    code, out = box.run("list", "--max", "5")
    assert len(read) == 5 and out["total"] == 303


def test_list_other_folder_by_short_name_and_path(box):
    box.write_tools(TOOLS_SHARED)
    code, out = box.run("list", "--folder", "sent")
    assert [m["subject"] for m in out["mails"]] == ["AW: Anfrage Büroeinrichtung"]
    assert out["mails"][0]["sent"] == "2026-12-15T11:00:00"
    code, out = box.run("list", "--folder", "\\\\info@kontor-sommer.example\\posteingang")
    assert [m["subject"] for m in out["mails"]] == ["Frage zu Öffnungszeiten"]


def test_list_unknown_folder_names_it(box):
    code, out = box.run("list", "--folder", "Lieferanten")
    assert code == 1 and out["ok"] is False
    assert "Lieferanten" in out["error"] and "folders" in out["error"]


def test_list_bad_date_is_an_error(box):
    code, out = box.run("list", "--since", "14.12.2026")
    assert code == 1 and "YYYY-MM-DD" in out["error"]


# --- Suche ----------------------------------------------------------------------------------

def test_search_from_sender_all_folders_without_trash_and_junk(box):
    code, out = box.run("search", "--from", "brandt")
    assert code == 0
    subjects = [m["subject"] for m in out["mails"]]
    assert subjects == ["AW: AW: Anfrage Büroeinrichtung", "Anfrage Büroeinrichtung", "Rahmenvertrag 2025"]
    assert "Gewinn!" not in subjects


def test_search_from_exchange_sender_by_smtp_address(box):
    code, out = box.run("search", "--from", "p.lindner@lindner-druck.example")
    assert [m["subject"] for m in out["mails"]] == ["Rechnung 4711"]
    assert out["mails"][0]["from_address"] == "p.lindner@lindner-druck.example"


def test_search_quote_in_value_is_escaped(box):
    code, out = box.run("search", "--subject", "O'Brien")
    assert code == 0 and out["mails"] == []
    assert any("'%O''Brien%'" in f for f in box.app.filters)


def test_search_sent_folder_by_recipient_and_subject_since(box):
    code, out = box.run("search", "--folder", "sent", "--to", "Brandt", "--subject", "Büroeinrichtung",
                        "--since", "2026-12-15")
    assert [m["sent"] for m in out["mails"]] == ["2026-12-15T11:00:00"]


def test_search_period_over_all_folders(box):
    code, out = box.run("search", "--since", "2026-12-15", "--until", "2026-12-18")
    assert [m["subject"] for m in out["mails"]] == ["AW: AW: Anfrage Büroeinrichtung", "AW: Anfrage Büroeinrichtung"]


def test_search_shared_mailbox_only_when_named(box):
    box.write_tools(TOOLS_SHARED)
    code, out = box.run("search", "--from", "Ober")
    assert code == 0 and out["mails"] == []
    code, out = box.run("search", "--from", "Ober", "--mailbox", "info@kontor-sommer.example")
    assert [m["subject"] for m in out["mails"]] == ["Frage zu Öffnungszeiten"]
    code, out = box.run("search", "--from", "Ober", "--mailbox", "chef@kontor-sommer.example")
    assert code == 1 and "chef@kontor-sommer.example" in out["error"]


def test_search_needs_a_criterion(box):
    code, out = box.run("search")
    assert code == 1 and "--from" in out["error"]


# --- Thread ---------------------------------------------------------------------------------

def test_thread_oldest_first_with_own_replies(box):
    code, out = box.run("thread", "--id", ident(box.rueck))
    assert code == 0
    assert [(m["subject"], m["folder"]) for m in out["mails"]] == [
        ("Anfrage Büroeinrichtung", INBOX),
        ("AW: Anfrage Büroeinrichtung", SENT),
        ("AW: AW: Anfrage Büroeinrichtung", INBOX),
    ]
    assert out["via"] == "conversation"


def test_thread_without_conversations_falls_back_to_topic(tmp_path):
    box = Box(tmp_path, conversations=False)
    code, out = box.run("thread", "--id", ident(box.anfrage))
    assert out["via"] == "topic"
    assert [m["received"] for m in out["mails"]] == ["2026-12-14T09:00:00", "2026-12-15T11:00:00",
                                                     "2026-12-18T15:30:00"]


# --- Lesen ----------------------------------------------------------------------------------

def test_read_gives_body_and_ids(box):
    code, out = box.run("read", "--id", ident(box.rueck))
    assert code == 0
    mail = out["mail"]
    assert mail["body"] == "Danke, passt. Bitte schicken Sie das Angebot."
    assert mail["message_id"] == "<anfrage-3@brandt-moebel.example>"
    assert mail["in_reply_to"] == "<anfrage-2@kontor-sommer.example>"
    assert mail["references"].startswith("<anfrage-1@")
    assert mail["conversation_id"] == "C-BRANDT"
    assert mail["cc"] == "Jana Wolff"
    assert mail["attachments"] == [{"name": "Grundriss.pdf", "size": 1234}]


def test_read_mail_without_message_id_gives_null(box):
    code, out = box.run("read", "--id", ident(box.lindner))
    assert code == 0 and out["mail"]["message_id"] is None


def test_read_unknown_id(box):
    code, out = box.run("read", "--id", "S00.FFFF")
    assert code == 1 and "S00.FFFF" in out["error"]


# --- Verschieben, Kategorie, Ordner ---------------------------------------------------------

def test_move_into_folder(box):
    code, out = box.run("move", "--id", ident(box.anfrage), "--to", INBOX + "\\Kunden")
    assert code == 0
    assert out["folder"] == INBOX + "\\Kunden"
    assert box.kunden._items[0].Subject == "Anfrage Büroeinrichtung"
    assert out["id"] == ident(box.kunden._items[0])


@pytest.mark.parametrize("target", ["deleted", DELETED, JUNK, "junk", "outbox", DELETED + "\\Alt"])
def test_move_never_into_trash_junk_or_outbox(box, target):
    box.folders["deleted"]._child("Alt")
    code, out = box.run("move", "--id", ident(box.anfrage), "--to", target)
    assert code == 1 and "not allowed" in out["error"]
    assert not [e for e in box.app.log if e[0] == "move"]


def test_move_never_out_of_archive(box):
    code, out = box.run("move", "--id", ident(box.alt), "--to", "inbox")
    assert code == 1 and "archive" in out["error"]
    assert box.alt in box.archive._items


def test_move_never_into_a_non_mail_folder(box):
    code, out = box.run("move", "--id", ident(box.anfrage), "--to", f"\\\\{ME}\\Kalender")
    assert code == 1 and "not a mail folder" in out["error"]
    code, out = box.run("create-folder", "--parent", f"\\\\{ME}\\Kalender", "--name", "X")
    assert code == 1 and "not a mail folder" in out["error"]


def test_store_named_like_archive_word_is_no_archive(box):
    box.write_tools(TOOLS_SHARED.replace(SHARED, "archivierung@kontor-sommer.example"))
    store = box.app.add_store("archivierung@kontor-sommer.example")
    mail = box.app.mail(store._defaults[oa.INBOX], subject="Scan", sender="Karl Ober",
                        address="k.ober@beispiel-mail.example", received=d(19))
    code, out = box.run("move", "--id", ident(mail), "--to", "\\\\archivierung@kontor-sommer.example\\Gesendete Elemente")
    assert code == 0, out
    online = box.app.add_store("Online-Archiv - mara.sommer@kontor-sommer.example")
    old = box.app.mail(online._defaults[oa.INBOX], subject="Alt", sender="Karl Ober",
                       address="k.ober@beispiel-mail.example", received=d(1))
    code, out = box.run("move", "--id", ident(old), "--to", "inbox")
    assert code == 1 and "archive" in out["error"]


def test_move_into_archive_is_fine(box):
    code, out = box.run("move", "--id", ident(box.anfrage), "--to", ARCHIVE)
    assert code == 0 and out["folder"] == ARCHIVE


def test_category_adds_without_duplicates(box):
    code, out = box.run("category", "--id", ident(box.lindner), "--name", "Kunde")
    assert out["categories"] == ["Buchhaltung", "Kunde"]
    code, out = box.run("category", "--id", ident(box.lindner), "--name", "kunde")
    assert out["categories"] == ["Buchhaltung", "Kunde"]
    assert box.lindner.Categories == "Buchhaltung, Kunde"


def test_category_keeps_semicolon_separator(box):
    box.lindner.Categories = "Buchhaltung; Rot"
    code, out = box.run("category", "--id", ident(box.lindner), "--name", "Kunde")
    assert out["categories"] == ["Buchhaltung", "Rot", "Kunde"]
    assert box.lindner.Categories == "Buchhaltung; Rot; Kunde"


def test_category_first_join_uses_windows_list_separator(box, monkeypatch):
    monkeypatch.setattr(oc, "list_separator", lambda: ";")
    code, out = box.run("category", "--id", ident(box.lindner), "--name", "Kunde")
    assert box.lindner.Categories == "Buchhaltung; Kunde"
    code, out = box.run("category", "--id", ident(box.lindner), "--name", "a;b")
    assert code == 1


def test_create_folder_and_again(box):
    code, out = box.run("create-folder", "--parent", "inbox", "--name", "Lieferanten")
    assert code == 0 and out["created"] is True and out["path"] == INBOX + "\\Lieferanten"
    code, out = box.run("create-folder", "--parent", "inbox", "--name", "lieferanten")
    assert code == 0 and out["created"] is False


@pytest.mark.parametrize("parent", ["deleted", "junk", "outbox"])
def test_create_folder_not_under_trash_junk_outbox(box, parent):
    code, out = box.run("create-folder", "--parent", parent, "--name", "Sammeln")
    assert code == 1 and "not allowed" in out["error"]


def test_create_folder_rejects_backslash(box):
    code, out = box.run("create-folder", "--parent", "inbox", "--name", "a\\b")
    assert code == 1


# --- Sortierplan ----------------------------------------------------------------------------

def plan(box, steps):
    path = box.root / "sortierplan.json"
    path.write_text(json.dumps({"steps": steps}, ensure_ascii=False), encoding="utf-8")
    return "sortierplan.json"


def test_plan_runs_steps_in_order_and_reports_each(box):
    name = plan(box, [
        {"action": "create-folder", "parent": "inbox", "name": "Brandt Möbel"},
        {"action": "move", "id": ident(box.anfrage), "to": INBOX + "\\Brandt Möbel"},
        {"action": "move", "id": ident(box.alt), "to": "inbox"},
        {"action": "category", "id": ident(box.rueck), "name": "Angebot"},
    ])
    code, out = box.run("plan", "--file", name)
    assert code == 1 and out["ok"] is False
    assert [r["ok"] for r in out["results"]] == [True, True, False, True]
    assert "archive" in out["results"][2]["error"]
    assert out["done"] == 3 and out["failed"] == 1
    assert box.rueck.Categories == "Angebot"


def test_plan_follows_a_mail_after_its_move(box):
    name = plan(box, [
        {"action": "move", "id": ident(box.anfrage), "to": INBOX + "\\Kunden"},
        {"action": "category", "id": ident(box.anfrage), "name": "Kunde"},
    ])
    code, out = box.run("plan", "--file", name)
    assert code == 0, out
    assert box.kunden._items[0].Categories == "Kunde"


def test_plan_checks_all_steps_before_doing_any(box):
    name = plan(box, [
        {"action": "create-folder", "parent": "inbox", "name": "Neu"},
        {"action": "delete", "id": ident(box.anfrage)},
    ])
    code, out = box.run("plan", "--file", name)
    assert code == 1 and "step 2" in out["error"] and "delete" in out["error"]
    assert box.app.log == []


def test_plan_file_outside_working_folder(box, tmp_path_factory):
    other = tmp_path_factory.mktemp("fremd") / "plan.json"
    other.write_text('{"steps": []}', encoding="utf-8")
    code, out = box.run("plan", "--file", str(other))
    assert code == 1 and "working folder" in out["error"]


# --- Entwurf --------------------------------------------------------------------------------

def test_draft_with_recipients_and_attachments(box):
    (box.root / "angebote").mkdir()
    (box.root / "angebote/Angebot 2026-118.pdf").write_bytes(b"%PDF")
    (box.root / "text.txt").write_text("Guten Tag Herr Brandt,\nanbei das Angebot.", encoding="utf-8")
    code, out = box.run("draft", "--to", "t.brandt@brandt-moebel.example", "--cc", "jana.wolff@kontor-sommer.example",
                        "--bcc", "ablage@kontor-sommer.example", "--subject", "Angebot Büroeinrichtung",
                        "--body-file", "text.txt", "--attach", "angebote/Angebot 2026-118.pdf")
    assert code == 0, out
    draft = box.folders["drafts"]._items[0]
    assert (draft.To, draft.CC, draft.BCC) == ("t.brandt@brandt-moebel.example", "jana.wolff@kontor-sommer.example",
                                              "ablage@kontor-sommer.example")
    assert draft.Body.startswith("Guten Tag Herr Brandt")
    assert [a.FileName for a in draft.Attachments] == ["Angebot 2026-118.pdf"]
    assert Path(draft.Attachments.Item(1).path) == (box.root / "angebote/Angebot 2026-118.pdf").resolve()
    assert out["id"] == ident(draft) and out["folder"] == DRAFTS
    assert out["attachments"] == ["Angebot 2026-118.pdf"]
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", out["created"])
    assert not box.app.sent


def test_draft_attachment_outside_working_folder_creates_nothing(box, tmp_path_factory):
    outside = tmp_path_factory.mktemp("fremd") / "geheim.pdf"
    outside.write_bytes(b"%PDF")
    code, out = box.run("draft", "--to", "a@b.example", "--subject", "x", "--body", "y", "--attach", str(outside))
    assert code == 1 and "outside the working folder" in out["error"]
    assert box.app.log == [] and box.folders["drafts"]._items == []


def test_draft_attachment_symlink_out_of_working_folder(box, tmp_path_factory):
    outside = tmp_path_factory.mktemp("fremd") / "geheim.pdf"
    outside.write_bytes(b"%PDF")
    (box.root / "link.pdf").symlink_to(outside)
    code, out = box.run("draft", "--to", "a@b.example", "--subject", "x", "--body", "y", "--attach", "link.pdf")
    assert code == 1 and "outside the working folder" in out["error"]


def test_draft_attachment_dotdot_and_missing(box):
    code, out = box.run("draft", "--to", "a@b.example", "--subject", "x", "--body", "y", "--attach", "../x.pdf")
    assert code == 1 and "outside the working folder" in out["error"]
    code, out = box.run("draft", "--to", "a@b.example", "--subject", "x", "--body", "y", "--attach", "fehlt.pdf")
    assert code == 1 and "not found" in out["error"]


def test_draft_needs_to_and_subject_without_reply(box):
    code, out = box.run("draft", "--body", "y")
    assert code == 1 and "--to" in out["error"]


def test_draft_reply_keeps_thread_and_quote(box):
    code, out = box.run("draft", "--reply-to", ident(box.rueck), "--body", "Gern, anbei.", "--cc", "Jana Wolff")
    assert code == 0, out
    draft = box.folders["drafts"]._items[0]
    assert draft.Subject == "AW: AW: AW: Anfrage Büroeinrichtung"
    assert draft.To == "t.brandt@brandt-moebel.example" and draft.CC == "Jana Wolff"
    assert draft.ConversationID == "C-BRANDT"
    assert draft.Body.startswith("Gern, anbei.") and "Danke, passt." in draft.Body


def test_draft_reply_to_html_mail_keeps_html_quote(box):
    html_mail = box.app.mail(box.folders["inbox"], subject="Termin", sender="Petra Lindner",
                             address="p.lindner@lindner-druck.example", received=d(19, 9),
                             body="Passt Dienstag?", html="<p>Passt <b>Dienstag</b>?</p>")
    code, out = box.run("draft", "--reply-to", ident(html_mail), "--body", "Ja, Dienstag <10 Uhr> passt.")
    assert code == 0, out
    draft = box.folders["drafts"]._items[0]
    assert draft.HTMLBody.startswith('<html><body lang="de"><div>Ja, Dienstag &lt;10 Uhr&gt; passt.</div>')
    assert "<b>Dienstag</b>" in draft.HTMLBody


# --- Senden ---------------------------------------------------------------------------------

def make_draft(box):
    code, out = box.run("draft", "--to", "t.brandt@brandt-moebel.example", "--subject", "Angebot", "--body", "Anbei.")
    assert code == 0
    return out["id"]


def test_send_draft_when_allowed(box):
    box.write_tools()
    draft = make_draft(box)
    code, out = box.run("send", "--id", draft)
    assert code == 0, out
    assert out["sent"] is True and out["subject"] == "Angebot" and out["to"] == "t.brandt@brandt-moebel.example"
    assert [e[0] for e in box.app.log].count("send") == 1


@pytest.mark.parametrize("tools", [
    "## mail\ntool: outlook-com\nsend: drafts-only\n",
    "## mail\ntool: outlook-com\n",
    "## mail\ntool: outlook-com\nsend: maybe\n",
    "## mail\ntool: outlook-com\nsend: allowed | drafts-only\n",  # die Formatzeile aus setup/SKILL.md (qnb.18)
    "## mail\ntool: outlook-com\nsend: allowed, later drafts-only\n",
    "## meetings\nsend: allowed\n",
    None,
])
def test_send_refused_unless_allowed(box, tools):
    if tools is not None:
        box.write_tools(tools)
    draft = make_draft(box)
    code, out = box.run("send", "--id", draft)
    assert code == 1 and "setup/tools.md" in out["error"]
    assert not box.app.sent and box.folders["drafts"]._items


def test_send_refused_for_drafts_only_names_drafts_folder(box):
    box.write_tools("## mail\ntool: outlook-com\nsend: drafts-only\n")
    code, out = box.run("send", "--id", make_draft(box))
    assert "drafts-only" in out["error"] and "Drafts" in out["error"]


def test_send_refusal_never_touches_outlook(tmp_path, monkeypatch):
    monkeypatch.setattr(oc, "connect", lambda: pytest.fail("Outlook angefasst"))
    code, out = oc.execute(["send", "--id", "S1.E1"], root=tmp_path)
    assert code == 1 and "setup/tools.md" in out["error"]


def test_send_only_from_drafts(box):
    box.write_tools()
    code, out = box.run("send", "--id", ident(box.rueck))
    assert code == 1 and "draft" in out["error"]
    assert not box.app.sent


def test_send_error_from_outlook_is_reported(box):
    box.write_tools()
    draft = make_draft(box)
    box.app.send_fails = True
    code, out = box.run("send", "--id", draft)
    assert code == 1 and "cannot send" in out["error"]


# --- Ablage ---------------------------------------------------------------------------------

def test_save_as_msg(box):
    code, out = box.run("save", "--id", ident(box.rueck), "--dir", "vorgang/brandt", "--format", "msg")
    assert code == 0, out
    assert out["path"] == "vorgang/brandt/2026-12-18 AW AW Anfrage Büroeinrichtung.msg"
    saveas = [e for e in box.app.log if e[0] == "saveas"][0]
    assert saveas[3] == 9 and Path(saveas[2]) == (box.root / out["path"]).resolve()


def test_save_as_markdown_with_heads(box):
    code, out = box.run("save", "--id", ident(box.rueck), "--dir", "vorgang", "--format", "md")
    text = (box.root / out["path"]).read_text(encoding="utf-8")
    for line in ("From: Tobias Brandt <t.brandt@brandt-moebel.example>", "Cc: Jana Wolff",
                 "Message-ID: <anfrage-3@brandt-moebel.example>", "Thread: Anfrage Büroeinrichtung",
                 "Grundriss.pdf", "Danke, passt."):
        assert line in text
    assert out["attachments_missing"] == ["Grundriss.pdf"]


def test_save_does_not_overwrite(box):
    box.run("save", "--id", ident(box.rueck), "--dir", "vorgang", "--format", "md")
    code, out = box.run("save", "--id", ident(box.rueck), "--dir", "vorgang", "--format", "md")
    assert out["path"].endswith("(2).md")


def test_save_outside_working_folder(box, tmp_path_factory):
    outside = tmp_path_factory.mktemp("fremd")
    code, out = box.run("save", "--id", ident(box.rueck), "--dir", str(outside), "--format", "msg")
    assert code == 1 and "outside the working folder" in out["error"]
    code, out = box.run("save", "--id", ident(box.rueck), "--dir", "../x", "--format", "md")
    assert code == 1


# --- Rahmen ---------------------------------------------------------------------------------

def test_without_windows_names_what_is_needed(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "win32com", None)
    monkeypatch.setitem(sys.modules, "win32com.client", None)
    code, out = oc.execute(["folders"], root=tmp_path)
    assert code == 1 and "Windows" in out["error"] and "pywin32" in out["error"]


def test_usage_error_is_json(box):
    code, out = box.run("verschieben")
    assert code == 1 and out["ok"] is False and "verschieben" in out["error"]


def test_cli_prints_json_on_stdout(box, capsys):
    code = oc.main(["list", "--max", "1"], app=box.app, root=box.root)
    data = json.loads(capsys.readouterr().out)
    assert code == 0 and len(data["mails"]) == 1


def test_script_declares_pywin32_for_uv_run():
    head = SCRIPT.read_text(encoding="utf-8").split("# ///", 2)[1]
    assert "pywin32" in head and "sys_platform == 'win32'" in head


def test_script_names_origin_of_patterns():
    doc = oc.__doc__
    assert "anasahmed07/Outlook-Classic-MCP" in doc and "MIT" in doc and "Anas Ahmed Shaikh" in doc


def test_source_never_deletes_trashes_or_forwards():
    """ADR 0016: Löschen, Papierkorb und Weiterleiten ohne Entwurf fehlen im Quelltext."""
    code = re.sub(r'"""[\s\S]*?"""', "", SCRIPT.read_text(encoding="utf-8"))
    code = re.sub(r"#.*", "", code)
    for pattern in (r"\bDelete\b", r"PermanentDelete", r"EmptyDeletedItems", r"\bForward\b",
                    r"Folders\.Remove", r"\.Remove\s*\("):
        assert not re.search(pattern, code), pattern
    assert len(re.findall(r"\.Send\s*\(", code)) == 1, "genau ein Send(), nur für Entwürfe"
    assert len(re.findall(r"\.Move\s*\(", code)) == 1, "genau ein Move(), hinter der Prüfung des Ziels"


def test_tool_file_names_every_command():
    text = (ROOT / "skills/base/mail/tools/outlook-com.md").read_text(encoding="utf-8")
    for command in oc.COMMANDS:
        assert f"`{command}" in text, command


# --- Aufrufe aus outlook-com.md durch eine echte Shell (qnb.16) -----------------------------

TOOL_MD = ROOT / "skills/base/mail/tools/outlook-com.md"


def tool_text() -> str:
    """outlook-com.md mit Zeilenumbrüchen als Leerzeichen; erst im Test gelesen."""
    return " ".join(TOOL_MD.read_text(encoding="utf-8").split())

# Startet outlook_com.py in einem eigenen Prozess gegen die Attrappe: Postfach von Mara Sommer mit
# einer gesendeten Mail, deren Betreff Leerzeichen, & und einen Apostroph trägt.
SHIM = """\
import datetime as dt, importlib.util, sys
sys.path.insert(0, {tests!r})
import outlook_attrappe as oa
spec = importlib.util.spec_from_file_location("outlook_com", {script!r})
oc = importlib.util.module_from_spec(spec); spec.loader.exec_module(oc)
app = oa.Application()
me = app.add_store({me!r})
app.mail(me._defaults[oa.SENT], subject="Angebot Büroeinrichtung für Brandt & Söhne", sender="Mara Sommer",
         address={me!r}, to="Tobias Brandt; Info Brandt", received=dt.datetime(2026, 12, 20, 10),
         sent=dt.datetime(2026, 12, 20, 10))
app.mail(me._defaults[oa.SENT], subject="Re: Brandt's Angebot über $500", sender="Mara Sommer",
         address={me!r}, to="Tobias Brandt", received=dt.datetime(2026, 12, 20, 11),
         sent=dt.datetime(2026, 12, 20, 11))
sys.exit(oc.main(sys.argv[1:], app=app))
"""


def tool_call(command: str) -> str:
    """Die Vorlage aus outlook-com.md für `command`, mit dem Startbefehl aus der Zeile **Run:**."""
    text = tool_text()
    runs = re.findall(r"`(uv run [^`]*outlook_com\.py[^`]*) <command> <options>`", text)
    assert len(runs) == 1, "Startbefehl für outlook_com.py fehlt in outlook-com.md oder steht doppelt"
    calls = re.findall(rf"`({re.escape(command)} --[^`]*)`", text)
    assert len(calls) == 1, f"Vorlage `{command} …` fehlt in outlook-com.md oder steht doppelt: {calls}"
    return f"{runs[0]} {calls[0]}"


def shell_quote(value: str) -> str:
    """Wie outlook-com.md es für bash vorschreibt: ein `'` im Wert wird zu `'\\''`."""
    assert "`'\\''` in bash" in tool_text(), "outlook-com.md nennt die Regel nicht"
    return value.replace("'", "'\\''")


def fill(template: str, values: dict[str, str], shim: Path) -> str:
    """Setzt jeden Wert an die Stelle seines Platzhalters; die Quotierung kommt allein aus der Vorlage.
    Optionen, für die der Test keinen Wert hat, fallen weg."""
    cmd = re.sub(r"^uv run ('?)<skill folder>/scripts/outlook_com\.py\1", f"'{sys.executable}' '{shim}'", template)
    assert cmd != template, template
    option = re.compile(r" --([a-z-]+) ('[^']*<[^>]*>[^']*'|[^\s']*<[^>]*>[^\s']*)")

    def one(m: re.Match) -> str:
        name, token = m.groups()
        if name not in values:
            return ""
        value = shell_quote(values[name]) if token.startswith("'") else values[name]
        return f" --{name} " + re.sub(r"<[^>]*>", lambda _: value, token, count=1)

    cmd = option.sub(one, cmd)
    missing = set(values) - set(re.findall(r"--([a-z-]+) ", template))
    assert not missing, f"outlook-com.md zeigt keine Option für {missing}"
    return cmd


@pytest.fixture
def shell(tmp_path):
    work = tmp_path / "arbeit"
    work.mkdir()
    shim = tmp_path / "outlook_attrappe_start.py"
    shim.write_text(SHIM.format(tests=str(Path(__file__).resolve().parent), script=str(SCRIPT), me=ME),
                    encoding="utf-8")

    def run_shell(command: str, values: dict[str, str]) -> dict:
        cmd = fill(tool_call(command), values, shim)
        out = subprocess.run(["bash", "-c", cmd], cwd=work, capture_output=True, text=True, timeout=30)
        res = json.loads(out.stdout) if out.stdout.startswith("{") else {}
        assert out.returncode == 0 and res.get("ok"), (cmd, out.stdout, out.stderr)
        return res

    run_shell.work = work
    return run_shell


def test_tool_md_draft_survives_a_real_shell(shell):
    """Zwei Empfänger mit `;` und ein Betreff mit Leerzeichen kommen ganz im Entwurf an."""
    (shell.work / "angebote").mkdir()
    (shell.work / "angebote/Angebot 2026-118.pdf").write_bytes(b"%PDF")
    (shell.work / "text.txt").write_text("Guten Tag Herr Brandt,\nanbei das Angebot.", encoding="utf-8")
    out = shell("draft", {
        "to": "t.brandt@brandt-moebel.example;info@brandt-moebel.example",
        "cc": "Wolff, Jana <jana.wolff@kontor-sommer.example>",
        "bcc": "ablage@kontor-sommer.example",
        "subject": "Re: Brandt's Angebot über $500 & Lieferung",
        "body-file": "text.txt",
        "attach": "angebote/Angebot 2026-118.pdf",
    })
    assert out["to"] == "t.brandt@brandt-moebel.example;info@brandt-moebel.example"
    assert out["cc"] == "Wolff, Jana <jana.wolff@kontor-sommer.example>"
    assert out["subject"] == "Re: Brandt's Angebot über $500 & Lieferung"
    assert out["attachments"] == ["Angebot 2026-118.pdf"]


@pytest.mark.parametrize("subject", ["Angebot Büroeinrichtung für Brandt & Söhne", "Re: Brandt's Angebot über $500"])
def test_tool_md_sent_check_survives_a_real_shell(shell, subject):
    """Die Versandprüfung findet die gesendete Mail auch, wenn der Betreff Leerzeichen, & oder ' trägt."""
    out = shell("search --folder sent", {"subject": subject, "since": "2026-12-20"})
    assert [m["subject"] for m in out["mails"]] == [subject]


def test_tool_md_quotes_every_value():
    """In keinem Aufruf steht ein Platzhalter außerhalb einfacher Anführungszeichen; ausgenommen sind
    nur `<command> <options>` der Startzeile, die für den Aufruf selbst stehen."""
    text = tool_text()
    calls = [s for s in re.findall(r"`([^`]*)`", text) if re.match(r"(uv run |[a-z-]+ --|--)", s)]
    assert len(calls) > 15, calls
    bare = [s for s in calls if "<" in re.sub(r"'[^']*'", "", s).replace(" <command> <options>", "")]
    assert not bare, bare
    assert "uv run '<skill folder>/scripts/outlook_com.py'" in text


# --- Befunde aus dem Gesamt-Review (qnb.18) -------------------------------------------------

def test_root_option_is_gone(box, tmp_path_factory):
    """Kein --root: Pfad-Sandbox und send-Schalter gelten immer für das aktuelle Verzeichnis."""
    assert "--root" not in SCRIPT.read_text(encoding="utf-8")
    other = tmp_path_factory.mktemp("fremd")
    (other / "setup").mkdir()
    (other / "setup/tools.md").write_text(TOOLS_ALLOWED, encoding="utf-8")
    code, out = oc.execute(["--root", str(other), "send", "--id", "S1.E1"], app=box.app, root=box.root)
    assert code == 1 and out["ok"] is False and out["error"].startswith("usage:")
    assert not box.app.sent


def test_send_setting_reads_the_working_folder_only(box, tmp_path_factory, monkeypatch):
    other = tmp_path_factory.mktemp("fremd")
    (other / "setup").mkdir()
    (other / "setup/tools.md").write_text(TOOLS_ALLOWED, encoding="utf-8")
    draft = make_draft(box)
    monkeypatch.chdir(box.root)
    code, out = oc.execute(["send", "--id", draft], app=box.app)
    assert code == 1 and "setup/tools.md" in out["error"] and not box.app.sent


@pytest.mark.parametrize("parent", ["deleted", "junk"])
def test_archive_below_trash_or_junk_is_trash_or_junk(box, parent):
    """Gelöschte Elemente\\Archiv ist Papierkorb, kein Archiv: kein Verschieben hinein."""
    sub = box.folders[parent]._child("Archiv")
    code, out = box.run("move", "--id", ident(box.anfrage), "--to", sub.FolderPath)
    assert code == 1 and "not allowed" in out["error"]
    assert not [e for e in box.app.log if e[0] == "move"]
    code, out = box.run("folders")
    assert {f["path"]: f["kind"] for f in out["folders"]}[sub.FolderPath] == parent


@pytest.mark.parametrize("name", ["Archive 2025", "Archiv 2024", "Archiv-alt", "Archives_2023", "archive2022"])
def test_archive_name_variants_are_archives(box, name):
    folder = box.app._ns._stores[0]._root._child(name)
    old = box.app.mail(folder, subject="Alt", sender="Karl Ober", address="k.ober@beispiel-mail.example",
                       received=d(1))
    code, out = box.run("move", "--id", ident(old), "--to", "inbox")
    assert code == 1 and "archive" in out["error"]
    assert old in folder._items


@pytest.mark.parametrize("name", ["Archivierung", "Archivar"])
def test_words_starting_with_archiv_are_no_archive(box, name):
    folder = box.app._ns._stores[0]._root._child(name)
    mail = box.app.mail(folder, subject="Scan", sender="Karl Ober", address="k.ober@beispiel-mail.example",
                        received=d(1))
    code, out = box.run("move", "--id", ident(mail), "--to", "inbox")
    assert code == 0, out


class ForeignBox(Box):
    """Dazu das persönliche Postfach eines Kollegen, das Mara Sommer im Profil sehen kann."""

    def __init__(self, root):
        super().__init__(root)
        chef = self.app.add_store("jonas.keller@kontor-sommer.example", owner="jonas.keller@kontor-sommer.example")
        self.chef_inbox = chef._defaults[oa.INBOX]
        self.chef = self.app.mail(self.chef_inbox, subject="Gehalt 2027", sender="Karl Ober",
                                  address="k.ober@beispiel-mail.example", received=d(18), conversation="C-BRANDT")


@pytest.fixture
def foreign(tmp_path):
    return ForeignBox(tmp_path)


CHEF = "jonas.keller@kontor-sommer.example"


def test_foreign_mailbox_is_hidden_in_folders(foreign):
    code, out = foreign.run("folders")
    paths = [f["path"] for f in out["folders"]]
    assert code == 0 and paths
    assert not any(CHEF in p for p in paths)
    assert not any(SHARED in p for p in paths), "Sammelpostfach nur mit shared-mailboxes"
    foreign.write_tools(TOOLS_SHARED)
    code, out = foreign.run("folders")
    paths = [f["path"] for f in out["folders"]]
    assert any(SHARED in p for p in paths) and not any(CHEF in p for p in paths)


@pytest.mark.parametrize("args", [
    ("list", "--folder", f"\\\\{CHEF}\\Posteingang"),
    ("search", "--from", "Ober", "--mailbox", CHEF),
    ("search", "--from", "Ober", "--folder", f"\\\\{CHEF}\\Posteingang"),
    ("read", "--id", "CHEF"),
    ("thread", "--id", "CHEF"),
    ("move", "--id", "CHEF", "--to", "inbox"),
    ("move", "--id", "ANFRAGE", "--to", f"\\\\{CHEF}\\Posteingang"),
    ("category", "--id", "CHEF", "--name", "Kunde"),
    ("save", "--id", "CHEF", "--dir", "ablage", "--format", "md"),
    ("draft", "--reply-to", "CHEF", "--body", "x"),
    ("create-folder", "--parent", f"\\\\{CHEF}\\Posteingang", "--name", "Neu"),
])
def test_foreign_mailbox_is_refused(foreign, args):
    foreign.write_tools(TOOLS_SHARED)
    ids = {"CHEF": ident(foreign.chef), "ANFRAGE": ident(foreign.anfrage)}
    code, out = foreign.run(*[ids.get(a, a) for a in args])
    assert code == 1 and out["ok"] is False, out
    assert "closed" in out["error"] and "shared-mailboxes" in out["error"]
    assert "Gehalt" not in json.dumps(out, ensure_ascii=False)
    assert not [e for e in foreign.app.log if e[0] in ("move", "save", "saveas", "create-folder")]
    assert foreign.chef in foreign.chef_inbox._items


def test_shared_mailbox_needs_shared_mailboxes(box):
    code, out = box.run("search", "--from", "Ober", "--mailbox", SHARED)
    assert code == 1 and "closed" in out["error"]
    code, out = box.run("read", "--id", ident(box.info))
    assert code == 1 and "closed" in out["error"]
    box.write_tools(TOOLS_SHARED)
    code, out = box.run("read", "--id", ident(box.info))
    assert code == 0 and out["mail"]["subject"] == "Frage zu Öffnungszeiten"


def test_thread_leaves_out_mails_of_a_foreign_mailbox(foreign):
    code, out = foreign.run("thread", "--id", ident(foreign.rueck))
    assert code == 0
    assert "Gehalt 2027" not in [m["subject"] for m in out["mails"]]
    assert len(out["mails"]) == 3


def test_own_online_archive_stays_open(box):
    online = box.app.add_store(f"Online-Archiv - {ME}")
    old = box.app.mail(online._defaults[oa.INBOX], subject="Alt", sender="Karl Ober",
                       address="k.ober@beispiel-mail.example", received=d(1))
    code, out = box.run("read", "--id", ident(old))
    assert code == 0, out


@pytest.mark.parametrize("subject", ["-Rückfrage", "--Rückfrage", "- Rückfrage zum Angebot"])
def test_value_with_leading_dash_is_a_value(box, subject):
    code, out = box.run("draft", "--to", "t.brandt@brandt-moebel.example", "--subject", subject, "--body", "-x")
    assert code == 0, out
    assert out["subject"] == subject
    assert box.folders["drafts"]._items[0].Body == "-x"


def test_missing_value_is_still_an_error(box):
    code, out = box.run("draft", "--to", "--subject", "x", "--body", "y")
    assert code == 1 and out["ok"] is False


def test_tool_md_leading_dash_subject_survives_a_real_shell(shell):
    (shell.work / "text.txt").write_text("Kurze Rückfrage.", encoding="utf-8")
    out = shell("draft", {"to": "t.brandt@brandt-moebel.example", "subject": "-Rückfrage", "body-file": "text.txt"})
    assert out["subject"] == "-Rückfrage"
    out = shell("search --folder sent", {"subject": "-Rückfrage", "since": "2026-12-20"})
    assert out["mails"] == []


def test_tool_md_names_the_powershell_quote_rule():
    """Windows PowerShell 5.1 zerlegt einen Wert mit `"` beim Aufruf; die Regel steht in outlook-com.md."""
    text = tool_text()
    assert "PowerShell 5.1" in text and '`"`' in text


def test_tool_md_values_without_double_quotes_survive_a_real_shell(shell):
    """Was die PowerShell-Regel empfiehlt (Adresse ohne Namen in Anführungszeichen, „…“ im Betreff),
    kommt durch eine echte Shell ganz an."""
    (shell.work / "text.txt").write_text("Anbei.", encoding="utf-8")
    out = shell("draft", {"to": "jana.wolff@kontor-sommer.example", "subject": "Angebot „Premium“",
                          "body-file": "text.txt"})
    assert out["to"] == "jana.wolff@kontor-sommer.example" and out["subject"] == "Angebot „Premium“"


# --- Befunde aus dem Review zu qnb.18 -------------------------------------------------------

def test_shared_mailbox_named_by_display_name_opens_by_its_owner_address(box):
    """Outlook zeigt ein Sammelpostfach oft unter seinem Anzeigenamen; freigegeben ist seine Adresse."""
    store = box.app.add_store("Einkauf Kontor Sommer", owner="einkauf@kontor-sommer.example")
    mail = box.app.mail(store._defaults[oa.INBOX], subject="Bestellung", sender="Karl Ober",
                        address="k.ober@beispiel-mail.example", received=d(19))
    code, out = box.run("read", "--id", ident(mail))
    assert code == 1 and "closed" in out["error"]
    box.write_tools(TOOLS_SHARED.replace(SHARED, "einkauf@kontor-sommer.example"))
    code, out = box.run("read", "--id", ident(mail))
    assert code == 0 and out["mail"]["subject"] == "Bestellung"
    code, out = box.run("search", "--from", "Ober", "--mailbox", "Einkauf Kontor Sommer")
    assert [m["subject"] for m in out["mails"]] == ["Bestellung"]


@pytest.mark.parametrize("name, owner", [
    (f"{ME} (alt)", None),
    (f"Team {ME}", "team@kontor-sommer.example"),
    ("Mara Sommer Team", "team@kontor-sommer.example"),
])
def test_store_merely_containing_the_own_name_stays_closed(box, name, owner):
    store = box.app.add_store(name, owner=owner)
    mail = box.app.mail(store._defaults[oa.INBOX], subject="Intern", sender="Karl Ober",
                        address="k.ober@beispiel-mail.example", received=d(19))
    code, out = box.run("read", "--id", ident(mail))
    assert code == 1 and "closed" in out["error"]


def test_own_online_archive_without_owner_stays_open(box):
    online = box.app.add_store(f"Online-Archiv - {ME}")
    old = box.app.mail(online._defaults[oa.INBOX], subject="Alt", sender="Karl Ober",
                       address="k.ober@beispiel-mail.example", received=d(1))
    code, out = box.run("read", "--id", ident(old))
    assert code == 0, out


@pytest.mark.parametrize("args", [("folders",), ("search", "--from", "Ober"), ("list",),
                                  ("move", "--id", "ANFRAGE", "--to", INBOX + "\\Kunden")])
def test_closed_mailbox_folders_are_never_opened(foreign, args):
    code, out = foreign.run(*[ident(foreign.anfrage) if a == "ANFRAGE" else a for a in args])
    assert code == 0, out
    assert CHEF not in foreign.app.touched and SHARED not in foreign.app.touched


def test_foreign_id_is_refused_before_opening_the_mail(foreign):
    code, out = foreign.run("read", "--id", ident(foreign.chef))
    assert code == 1 and "closed" in out["error"]
    assert foreign.chef.Parent.StoreID not in foreign.app.opened


def test_two_stores_with_one_name_search_only_the_open_one(box):
    box.write_tools(TOOLS_SHARED.replace(SHARED, "einkauf@kontor-sommer.example"))
    good = box.app.add_store("Einkauf", owner="einkauf@kontor-sommer.example")
    bad = box.app.add_store("Einkauf", owner="jonas.keller@kontor-sommer.example")
    for store, subject in ((good, "Bestellung"), (bad, "Gehalt")):
        box.app.mail(store._defaults[oa.INBOX], subject=subject, sender="Karl Ober",
                     address="k.ober@beispiel-mail.example", received=d(19))
    code, out = box.run("search", "--from", "Ober", "--mailbox", "Einkauf")
    assert code == 0 and [m["subject"] for m in out["mails"]] == ["Bestellung"]
    code, out = box.run("list", "--folder", "\\\\Einkauf\\Posteingang")
    assert code == 0 and [m["subject"] for m in out["mails"]] == ["Bestellung"]


def test_abbreviated_options_are_refused(box):
    """Nur ausgeschriebene Optionen: `--subj` wäre sonst mal Abkürzung, mal Fehler (glue_values)."""
    code, out = box.run("draft", "--to", "a@b.example", "--subj", "-Rückfrage", "--body", "x")
    assert code == 1 and out["error"].startswith("usage:")
    code, out = box.run("draft", "--to", "a@b.example", "--subj", "Rückfrage", "--body", "x")
    assert code == 1 and out["error"].startswith("usage:")
