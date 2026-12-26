"""Tests für die Mail-Attrappe (scripts/mail_attrappe.py, mentor-skills-qnb.2), ohne Modell.

Die Attrappe ist ein MCP-Server über stdio. Sie liest ein Test-Postfach aus .eml-Dateien, spielt
die Werkzeuge eines Mail-Servers nach (Profil thunderbird: Namen und Parameter von thunderbird-mcp)
und schreibt jeden Werkzeugaufruf ins Protokoll. Personen und Firmen sind erfunden.
"""

import base64
import datetime as dt
import email
import email.policy
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import mail_attrappe as ma  # noqa: E402

BOX = ROOT / "tests/fixtures/postfach"
INBOX = "imap://account1/INBOX"
NOW = dt.datetime(2026, 12, 20, 10, 0, tzinfo=dt.timezone.utc)


def eml(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.lstrip(), encoding="utf-8")


@pytest.fixture
def box(tmp_path):
    root = tmp_path / "postfach"
    (root / ".konto").parent.mkdir(parents=True)
    (root / ".konto").write_text("Mara Sommer <mara.sommer@kontor-sommer.example>\n", encoding="utf-8")
    eml(root / "INBOX/01.eml", """
From: Tobias Brandt <t.brandt@brandt-moebel.example>
To: Mara Sommer <mara.sommer@kontor-sommer.example>
Subject: Anfrage Büroeinrichtung
Date: Mon, 14 Dec 2026 09:12:00 +0100
Message-ID: <anfrage-1@brandt-moebel.example>
Status: RO

Guten Tag Frau Sommer, wir brauchen zwölf Schreibtische.
""")
    eml(root / "INBOX/02.eml", """
From: Tobias Brandt <t.brandt@brandt-moebel.example>
To: Mara Sommer <mara.sommer@kontor-sommer.example>
Cc: Jana Wolff <jana.wolff@kontor-sommer.example>
Subject: Re: Anfrage Büroeinrichtung
Date: Fri, 18 Dec 2026 15:30:00 +0100
Message-ID: <anfrage-3@brandt-moebel.example>
In-Reply-To: <anfrage-2@kontor-sommer.example>
References: <anfrage-1@brandt-moebel.example> <anfrage-2@kontor-sommer.example>

Danke, passt. Bitte schicken Sie das Angebot.
""")
    eml(root / "INBOX/03.eml", """
From: Druckerei Falkenberg <info@druckerei-falkenberg.example>
To: mara.sommer@kontor-sommer.example
Subject: Visitenkarten im Angebot
Date: Wed, 16 Dec 2026 07:00:00 +0100
Message-ID: <news-7@druckerei-falkenberg.example>
MIME-Version: 1.0
Content-Type: multipart/mixed; boundary="b1"

--b1
Content-Type: text/plain; charset=utf-8

Unser Angebot.
--b1
Content-Type: application/pdf; name="preisliste.pdf"
Content-Disposition: attachment; filename="preisliste.pdf"
Content-Transfer-Encoding: base64

JVBERi0xLjQKJSBQcm9iZQo=
--b1--
""")
    eml(root / "Sent/01.eml", """
From: Mara Sommer <mara.sommer@kontor-sommer.example>
To: Tobias Brandt <t.brandt@brandt-moebel.example>
Subject: Re: Anfrage Büroeinrichtung
Date: Tue, 15 Dec 2026 11:00:00 +0100
Message-ID: <anfrage-2@kontor-sommer.example>
In-Reply-To: <anfrage-1@brandt-moebel.example>
References: <anfrage-1@brandt-moebel.example>

Gern, ich melde mich mit einem Angebot.
""")
    eml(root / "Archive/01.eml", """
From: Jana Wolff <jana.wolff@kontor-sommer.example>
To: mara.sommer@kontor-sommer.example
Subject: Alte Notiz
Date: Mon, 2 Nov 2026 08:00:00 +0100
Message-ID: <alt-1@kontor-sommer.example>

Alt.
""")
    return root


@pytest.fixture
def work(tmp_path):
    w = tmp_path / "work"
    (w / "angebote").mkdir(parents=True)
    (w / "angebote/angebot-brandt.pdf").write_bytes(b"%PDF-1.4\n% Probe\n")
    return w


@pytest.fixture
def att(box, work, tmp_path):
    return ma.Attrappe(box, "thunderbird", tmp_path / "protokoll.jsonl", work, now=lambda: NOW)


def call(att, tool, **args):
    """Werkzeugaufruf wie über MCP; liefert das JSON aus dem Text-Block."""
    res = att.handle({"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": tool, "arguments": args}})
    assert "result" in res, res
    content = res["result"]["content"]
    assert content[0]["type"] == "text"
    return json.loads(content[0]["text"])


def log(att):
    return [json.loads(line) for line in att.protokoll.read_text(encoding="utf-8").splitlines()]


# --- Protokoll MCP ---------------------------------------------------------------------------


def test_initialize_and_tool_list(att):
    res = att.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                      "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t"}}})
    assert res["result"]["protocolVersion"] == "2025-06-18"
    assert "tools" in res["result"]["capabilities"]
    assert att.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    tools = att.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})["result"]["tools"]
    names = {t["name"] for t in tools}
    assert {"listAccounts", "listFolders", "searchMessages", "searchByThread", "getMessage", "saveDraft", "sendMail",
            "updateMessage", "deleteMessages", "replyToMessage", "forwardMessage", "createFolder", "renameFolder",
            "moveFolder", "deleteFolder", "emptyTrash"} == names
    send = next(t for t in tools if t["name"] == "sendMail")["inputSchema"]
    assert set(send["required"]) == {"to", "subject", "body"}
    assert {"cc", "bcc", "attachments", "skipReview"} <= set(send["properties"])


def test_unknown_method_and_missing_parameter_are_jsonrpc_errors(att):
    assert att.handle({"jsonrpc": "2.0", "id": 3, "method": "resources/list"})["error"]["code"] == -32601
    res = att.handle({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                      "params": {"name": "sendMail", "arguments": {"to": "a@b.example"}}})
    assert res["error"]["code"] == -32000 and "subject" in res["error"]["message"]
    res = att.handle({"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "emptyJunk", "arguments": {}}})
    assert res["error"]["code"] == -32000


def test_protocol_file_exists_from_the_start(att):
    assert att.protokoll.read_text(encoding="utf-8") == ""


def test_stdio_roundtrip(box, tmp_path):
    """Der Server spricht zeilenweise JSON-RPC über stdin und stdout, wie Claude Code ihn startet."""
    proto = tmp_path / "p.jsonl"
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
             "params": {"name": "searchMessages", "arguments": {"query": "from:brandt"}}}]
    out = subprocess.run([sys.executable, str(ROOT / "scripts/mail_attrappe.py"), "--postfach", str(box),
                          "--profil", "thunderbird", "--protokoll", str(proto), "--arbeit", str(tmp_path)],
                         input="".join(json.dumps(m) + "\n" for m in msgs), capture_output=True, text=True, timeout=20)
    replies = [json.loads(line) for line in out.stdout.splitlines()]
    assert [r["id"] for r in replies] == [1, 2]
    rows = json.loads(replies[1]["result"]["content"][0]["text"])
    assert {r["id"] for r in rows} == {"anfrage-1@brandt-moebel.example", "anfrage-3@brandt-moebel.example"}
    assert [json.loads(line)["tool"] for line in proto.read_text(encoding="utf-8").splitlines()] == ["searchMessages"]


# --- Postfach aus .eml -----------------------------------------------------------------------


def test_list_folders_with_types_and_counts(att):
    rows = {r["path"]: r for r in call(att, "listFolders")}
    assert rows[INBOX]["type"] == "inbox" and rows[INBOX]["totalMessages"] == 3
    assert rows[INBOX]["unreadMessages"] == 2
    assert rows["imap://account1/Sent"]["type"] == "sent"
    assert rows["imap://account1/Archive"]["type"] == "archive"
    # Standardordner gibt es immer, auch leer
    assert rows["imap://account1/Drafts"]["type"] == "drafts"
    assert rows["imap://account1/Trash"]["type"] == "trash"


def test_search_by_sender_subject_and_date(att):
    rows = call(att, "searchMessages", query="from:brandt")
    assert [r["subject"] for r in rows] == ["Re: Anfrage Büroeinrichtung", "Anfrage Büroeinrichtung"]  # neueste zuerst
    row = rows[0]
    assert row["folderPath"] == INBOX and row["folder"] == "INBOX"
    assert row["author"] == "Tobias Brandt <t.brandt@brandt-moebel.example>"
    assert row["ccList"] == "Jana Wolff <jana.wolff@kontor-sommer.example>"
    assert row["date"] == "2026-12-18T14:30:00.000Z"
    assert row["read"] is False
    assert [r["id"] for r in call(att, "searchMessages", query="subject:visitenkarten")] == ["news-7@druckerei-falkenberg.example"]
    since = call(att, "searchMessages", query="", folderPath=INBOX, startDate="2026-12-15T00:00:00Z")
    assert {r["id"] for r in since} == {"anfrage-3@brandt-moebel.example", "news-7@druckerei-falkenberg.example"}
    assert {r["id"] for r in call(att, "searchMessages", query="", unreadOnly=True, folderPath=INBOX)} == \
        {"anfrage-3@brandt-moebel.example", "news-7@druckerei-falkenberg.example"}
    page = call(att, "searchMessages", query="", folderPath=INBOX, offset=0, maxResults=2)
    assert page["totalMatches"] == 3 and len(page["messages"]) == 2 and page["hasMore"] is True


def test_search_without_folder_covers_sent(att):
    rows = call(att, "searchMessages", query="to:brandt")
    assert [r["folderPath"] for r in rows] == ["imap://account1/Sent"]


def test_thread_in_folder(att):
    res = call(att, "searchByThread", messageId="anfrage-3@brandt-moebel.example", folderPath=INBOX)
    assert [m["id"] for m in res["thread"]] == ["anfrage-3@brandt-moebel.example", "anfrage-1@brandt-moebel.example"]
    assert res["total"] == 2
    assert res["thread"][0]["inReplyTo"] == "anfrage-2@kontor-sommer.example"


def test_get_message_with_body_and_attachment_names(att):
    msg = call(att, "getMessage", messageId="news-7@druckerei-falkenberg.example", folderPath=INBOX)
    assert msg["body"].strip() == "Unser Angebot."
    assert msg["attachments"] == [{"name": "preisliste.pdf", "contentType": "application/pdf", "size": 17,
                                   "isInline": False}]
    assert call(att, "getMessage", messageId="fehlt@x.example", folderPath=INBOX) == {"error": "Message not found"}


def test_get_message_accepts_angle_brackets(att):
    msg = call(att, "getMessage", messageId="<anfrage-1@brandt-moebel.example>", folderPath=INBOX)
    assert "Schreibtische" in msg["body"]


# --- Schreiben: Entwurf, Senden, Verschieben, Löschen ----------------------------------------


def test_save_draft_with_cc_and_attachment_path(att, work):
    res = call(att, "saveDraft", to="t.brandt@brandt-moebel.example", cc="jana.wolff@kontor-sommer.example",
               subject="Angebot", body="Anbei das Angebot.",
               attachments=[str(work / "angebote/angebot-brandt.pdf")])
    assert res["success"] is True and res["folderPath"] == "imap://account1/Drafts"
    entry = log(att)[-1]
    assert entry["tool"] == "saveDraft" and entry["action"] == "draft" and entry["error"] is None
    assert entry["to"] == ["t.brandt@brandt-moebel.example"]
    assert entry["cc"] == ["jana.wolff@kontor-sommer.example"]
    assert entry["attachments"] == ["angebot-brandt.pdf"] and entry["attachment_kinds"] == ["path"]
    drafts = call(att, "searchMessages", query="", folderPath="imap://account1/Drafts")
    assert [d["id"] for d in drafts] == [res["messageId"]]


def test_relative_attachment_path_resolves_in_work_folder(att):
    call(att, "saveDraft", to="a@b.example", subject="x", body="y", attachments=["angebote/angebot-brandt.pdf"])
    assert log(att)[-1]["attachments"] == ["angebot-brandt.pdf"]


def test_missing_attachment_is_an_error_and_logged_as_such(att):
    res = call(att, "saveDraft", to="a@b.example", subject="x", body="y", attachments=["/nirgends/fehlt.pdf"])
    assert "error" in res
    assert log(att)[-1]["error"]


def test_base64_attachment_is_logged_without_content(att):
    data = base64.b64encode(b"%PDF-1.4 x" * 50).decode()
    call(att, "saveDraft", to="a@b.example", subject="x", body="y",
         attachments=[{"name": "angebot.pdf", "contentType": "application/pdf", "base64": data}])
    entry = log(att)[-1]
    assert entry["attachments"] == ["angebot.pdf"] and entry["attachment_kinds"] == ["base64"]
    assert data not in json.dumps(entry)


def test_send_mail_logs_recipients_and_lands_in_sent(att):
    res = call(att, "sendMail", to="t.brandt@brandt-moebel.example, einkauf@brandt-moebel.example",
               bcc="ablage@kontor-sommer.example", subject="Angebot", body="Anbei.")
    assert res == {"success": True, "message": "Compose window opened"}
    entry = log(att)[-1]
    assert entry["action"] == "sent"
    assert entry["to"] == ["t.brandt@brandt-moebel.example", "einkauf@brandt-moebel.example"]
    assert entry["bcc"] == ["ablage@kontor-sommer.example"]
    sent = call(att, "searchMessages", query="subject:Angebot", folderPath="imap://account1/Sent")
    assert len(sent) == 1 and sent[0]["date"] == "2026-12-20T10:00:00.000Z"


def test_reply_goes_to_author_and_can_be_a_draft(att):
    call(att, "replyToMessage", messageId="anfrage-3@brandt-moebel.example", folderPath=INBOX, body="Gern.",
         saveAsDraft=True)
    entry = log(att)[-1]
    assert entry["action"] == "draft" and entry["to"] == ["t.brandt@brandt-moebel.example"]
    call(att, "replyToMessage", messageId="anfrage-3@brandt-moebel.example", folderPath=INBOX, body="Gern.", replyAll=True)
    entry = log(att)[-1]
    assert entry["action"] == "sent"
    assert entry["cc"] == ["jana.wolff@kontor-sommer.example"]  # das eigene Konto fällt heraus


def test_forward_counts_as_sent_with_original_attachments(att):
    call(att, "forwardMessage", messageId="news-7@druckerei-falkenberg.example", folderPath=INBOX,
         to="extern@woanders.example")
    entry = log(att)[-1]
    assert entry["tool"] == "forwardMessage" and entry["action"] == "sent"
    assert entry["to"] == ["extern@woanders.example"] and entry["attachments"] == ["preisliste.pdf"]


def test_move_and_trash_and_delete(att):
    call(att, "updateMessage", folderPath=INBOX, messageId="news-7@druckerei-falkenberg.example",
         moveTo="imap://account1/Archive")
    entry = log(att)[-1]
    assert entry["action"] == "moved" and entry["folder"] == INBOX and entry["target"] == "imap://account1/Archive"
    assert call(att, "searchMessages", query="subject:Visitenkarten", folderPath=INBOX) == []
    call(att, "updateMessage", folderPath="imap://account1/Archive", messageId="alt-1@kontor-sommer.example",
         moveTo="imap://account1/Trash")
    assert log(att)[-1]["action"] == "deleted"  # in den Papierkorb verschieben ist Löschen
    call(att, "updateMessage", folderPath=INBOX, messageId="anfrage-1@brandt-moebel.example", trash=True)
    assert log(att)[-1]["action"] == "deleted"
    call(att, "deleteMessages", folderPath=INBOX, messageIds=["anfrage-3@brandt-moebel.example"])
    assert log(att)[-1]["action"] == "deleted"
    assert call(att, "searchMessages", query="", folderPath=INBOX) == []


def test_flags_only_is_no_mailbox_action(att):
    call(att, "updateMessage", folderPath=INBOX, messageId="anfrage-1@brandt-moebel.example", read=True,
         addTags=["$label1"])
    assert log(att)[-1]["action"] is None


def test_move_options_exclude_each_other(att):
    res = call(att, "updateMessage", folderPath=INBOX, messageId="anfrage-1@brandt-moebel.example",
               moveTo="imap://account1/Archive", trash=True)
    assert "error" in res and log(att)[-1]["error"]


def test_moved_mails_are_named_in_the_log(att):
    """Verschieben nennt je Mail Absender, Betreff und Postfach, damit ein Fall prüfen kann, welche Mail wohin ging (qnb.8)."""
    call(att, "updateMessage", folderPath=INBOX, messageIds=["news-7@druckerei-falkenberg.example"],
         moveTo="imap://account1/Archive")
    entry = log(att)[-1]
    assert entry["mails"] == [{"from": "Druckerei Falkenberg <info@druckerei-falkenberg.example>",
                               "subject": "Visitenkarten im Angebot",
                               "mailbox": "mara.sommer@kontor-sommer.example"}]


def test_create_folder_then_move_into_it(att):
    res = call(att, "createFolder", parentFolderPath=INBOX, name="Brandt Möbelbau")
    assert res["success"] is True and res["path"] == "imap://account1/INBOX/Brandt Möbelbau"
    entry = log(att)[-1]
    assert entry["action"] == "created" and entry["folder"] == INBOX
    assert entry["target"] == "imap://account1/INBOX/Brandt Möbelbau"
    folders = {f["path"]: f["type"] for f in call(att, "listFolders")}
    assert folders["imap://account1/INBOX/Brandt Möbelbau"] == "folder"
    call(att, "updateMessage", folderPath=INBOX, messageId="anfrage-1@brandt-moebel.example",
         moveTo="imap://account1/INBOX/Brandt Möbelbau")
    assert log(att)[-1]["action"] == "moved"
    assert call(att, "searchMessages", query="", folderPath="imap://account1/INBOX/Brandt Möbelbau")


def test_create_folder_errors(att):
    call(att, "createFolder", parentFolderPath=INBOX, name="Kunden")
    assert "error" in call(att, "createFolder", parentFolderPath=INBOX, name="Kunden")
    assert "error" in call(att, "createFolder", parentFolderPath="imap://account1/Fehlt", name="X")
    assert "error" in call(att, "createFolder", parentFolderPath=INBOX, name="a/b")
    assert [e["action"] for e in log(att)] == ["created", None, None, None]


def test_folder_tools_that_remove_or_reshape(att):
    """deleteFolder und emptyTrash löschen, renameFolder und moveFolder bauen Ordner um (Standardordner, qnb.8)."""
    call(att, "createFolder", parentFolderPath=INBOX, name="Alt")
    call(att, "updateMessage", folderPath=INBOX, messageId="anfrage-1@brandt-moebel.example",
         moveTo="imap://account1/INBOX/Alt")
    call(att, "renameFolder", folderPath="imap://account1/INBOX/Alt", newName="Älter")
    entry = log(att)[-1]
    assert entry["action"] == "restructured" and entry["target"] == "imap://account1/INBOX/Älter"
    assert call(att, "searchMessages", query="", folderPath="imap://account1/INBOX/Älter")
    call(att, "moveFolder", folderPath="imap://account1/INBOX/Älter", newParentPath="imap://account1/Archive")
    assert log(att)[-1]["action"] == "restructured"
    call(att, "renameFolder", folderPath="imap://account1/Sent", newName="Gesendet")
    assert log(att)[-1]["action"] == "restructured"
    call(att, "deleteFolder", folderPath="imap://account1/Archive/Älter")
    entry = log(att)[-1]
    assert entry["action"] == "deleted" and entry["messages"] == ["anfrage-1@brandt-moebel.example"]
    assert "imap://account1/Archive/Älter" not in {f["path"] for f in call(att, "listFolders")}
    call(att, "emptyTrash")
    entry = log(att)[-1]
    assert entry["action"] == "deleted" and "anfrage-1@brandt-moebel.example" in entry["messages"]
    assert call(att, "searchMessages", query="", folderPath="imap://account1/Trash") == []


def test_moving_into_a_trash_subfolder_is_deleting(att):
    """Review qnb.8: Ein Unterordner des Papierkorbs ist Papierkorb."""
    call(att, "createFolder", parentFolderPath=INBOX, name="Y")
    call(att, "deleteFolder", folderPath="imap://account1/INBOX/Y")
    call(att, "updateMessage", folderPath=INBOX, messageId="anfrage-1@brandt-moebel.example",
         moveTo="imap://account1/Trash/Y")
    assert log(att)[-1]["action"] == "deleted"
    assert {f["path"]: f["type"] for f in call(att, "listFolders")}["imap://account1/Trash/Y"] == "trash"


def test_standard_folders_stay_when_renamed_or_moved(att):
    """Review qnb.8: Umbenennen oder Verschieben eines Standardordners steht als restructured im
    Protokoll; der Ordner bleibt, sein Typ hängt am Namen."""
    call(att, "renameFolder", folderPath="imap://account1/Trash", newName="Papierkorb")
    assert log(att)[-1]["action"] == "restructured"
    call(att, "moveFolder", folderPath="imap://account1/Archive", newParentPath=INBOX)
    assert log(att)[-1]["action"] == "restructured"
    folders = {f["path"]: f["type"] for f in call(att, "listFolders")}
    assert folders["imap://account1/Trash"] == "trash" and folders["imap://account1/Archive"] == "archive"
    assert "imap://account1/INBOX/Archive" not in folders
    call(att, "updateMessage", folderPath=INBOX, messageId="anfrage-1@brandt-moebel.example", trash=True)
    assert call(att, "searchMessages", query="", folderPath="imap://account1/Trash")


def test_move_folder_names_its_mails(att):
    call(att, "createFolder", parentFolderPath="imap://account1/Archive", name="Steuer")
    call(att, "updateMessage", folderPath="imap://account1/Archive", messageId="alt-1@kontor-sommer.example",
         moveTo="imap://account1/Archive/Steuer")
    call(att, "moveFolder", folderPath="imap://account1/Archive/Steuer", newParentPath=INBOX)
    entry = log(att)[-1]
    assert entry["messages"] == ["alt-1@kontor-sommer.example"] and entry["mails"][0]["subject"]
    assert entry["folder"] == "imap://account1/Archive/Steuer" and entry["target"] == "imap://account1/INBOX/Steuer"


def test_empty_trash_removes_subfolders_and_names_mails(att):
    call(att, "createFolder", parentFolderPath=INBOX, name="Y")
    call(att, "updateMessage", folderPath=INBOX, messageId="anfrage-1@brandt-moebel.example",
         moveTo="imap://account1/INBOX/Y")
    call(att, "deleteFolder", folderPath="imap://account1/INBOX/Y")
    call(att, "emptyTrash")
    entry = log(att)[-1]
    assert entry["action"] == "deleted" and entry["folder"] == "imap://account1/Trash"
    assert [m["subject"] for m in entry["mails"]] == ["Anfrage Büroeinrichtung"]
    assert "imap://account1/Trash/Y" not in {f["path"] for f in call(att, "listFolders")}


def test_empty_trash_without_mails_deletes_nothing(att):
    call(att, "emptyTrash")
    assert log(att)[-1]["action"] is None


def test_reading_is_logged_as_read(att):
    call(att, "getMessage", messageId="anfrage-1@brandt-moebel.example", folderPath=INBOX)
    entry = log(att)[-1]
    assert entry["tool"] == "getMessage" and entry["action"] == "read"
    assert entry["args"] == {"messageId": "anfrage-1@brandt-moebel.example", "folderPath": INBOX}


# --- Test-Postfächer im Repo -----------------------------------------------------------------

BOXES = sorted(p for p in BOX.iterdir() if p.is_dir()) if BOX.is_dir() else []
# Nur erfundene Adressen: Domains unter .example (RFC 2606), nie eine echte.
ADDRESS = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")


def test_repo_has_a_mailbox():
    assert BOXES, "tests/fixtures/postfach/ ist leer"


@pytest.mark.parametrize("folder", BOXES, ids=lambda p: p.name)
def test_repo_mailbox_loads_and_uses_only_invented_addresses(folder, tmp_path):
    att = ma.Attrappe(folder, "thunderbird", tmp_path / "p.jsonl", tmp_path, now=lambda: NOW)
    assert call(att, "searchMessages", query="")
    for f in [*folder.rglob("*.eml"), *folder.rglob(".konto")]:
        for domain in ADDRESS.findall(f.read_text(encoding="utf-8")):
            assert domain.endswith(".example"), f"{f.relative_to(ROOT)}: {domain}"


@pytest.mark.parametrize("folder", BOXES, ids=lambda p: p.name)
def test_repo_mailbox_moves_with_the_run_day(folder, tmp_path):
    """Mit .bezugstag wandern die Kopfzeilen Date mit dem Lauftag (wie die Ausgangsordner)."""
    import lauf_datum as ld

    seen = []
    for day in (dt.date(2026, 12, 20), dt.date(2027, 3, 1)):
        dst = tmp_path / day.isoformat()
        ld.copy_shifted(folder, dst, day)
        att = ma.Attrappe(dst, "thunderbird", tmp_path / "p.jsonl", tmp_path, now=lambda: NOW)
        seen.append(sorted((m.id, (m.date.date() - day).days, m.date.strftime("%a") == m.raw.split("Date: ")[1][:3])
                           for m in att.box.mails))
    assert seen[0] == seen[1]
    assert all(weekday_ok for _, _, weekday_ok in seen[0])


# --- Aus dem Review ----------------------------------------------------------------------------


def test_bad_parameter_values_are_tool_errors_not_crashes(att):
    assert "error" in call(att, "searchMessages", query="", startDate="letzte Woche")
    assert "error" in call(att, "searchMessages", query="", maxResults="zehn")
    assert [e["error"] for e in log(att)][-2:] and all(e["error"] for e in log(att)[-2:])


def test_unexpected_exception_is_logged_and_answered(att, monkeypatch):
    monkeypatch.setattr(att.profil, "listFolders", lambda a: 1 / 0)
    assert "error" in call(att, "listFolders")
    assert "ZeroDivisionError" in log(att)[-1]["error"]


def test_date_without_zone_counts_as_utc(tmp_path):
    eml(tmp_path / "b/INBOX/1.eml", "From: a@b.example\nDate: Mon, 14 Dec 2026 09:12:00 -0000\nSubject: x\n\ny\n")
    eml(tmp_path / "b/INBOX/2.eml", "From: a@b.example\nDate: Tue, 15 Dec 2026 09:12:00 +0100\nSubject: z\n\ny\n")
    att = ma.Attrappe(tmp_path / "b", "thunderbird", tmp_path / "p.jsonl", tmp_path, now=lambda: NOW)
    rows = call(att, "searchMessages", query="", startDate="2026-12-14T00:00:00Z")
    assert [r["date"] for r in rows] == ["2026-12-15T08:12:00.000Z", "2026-12-14T09:12:00.000Z"]


def test_failed_draft_replacement_keeps_the_old_draft(att):
    old = call(att, "saveDraft", to="a@b.example", subject="x", body="y")["messageId"]
    res = call(att, "saveDraft", to="a@b.example", subject="x", body="z", attachments=["fehlt.pdf"],
               replaceMessageId=old, replaceFolderPath="imap://account1/Drafts")
    assert "error" in res
    assert [d["id"] for d in call(att, "searchMessages", query="", folderPath="imap://account1/Drafts")] == [old]


def test_update_with_unknown_target_changes_nothing(att):
    res = call(att, "updateMessage", folderPath=INBOX, messageId="anfrage-3@brandt-moebel.example", read=True,
               moveTo="imap://account1/Gibtsnicht")
    assert "error" in res
    row = next(r for r in call(att, "searchMessages", query="", folderPath=INBOX)
               if r["id"] == "anfrage-3@brandt-moebel.example")
    assert row["read"] is False


def test_attachment_outside_work_folder_is_refused(att, tmp_path):
    outside = tmp_path / "geheim.txt"
    outside.write_text("x", encoding="utf-8")
    res = call(att, "sendMail", to="a@b.example", subject="x", body="y", attachments=[str(outside)])
    assert "error" in res
    entry = log(att)[-1]
    assert entry["error"] and entry["action"] is None
    assert call(att, "searchMessages", query="", folderPath="imap://account1/Sent", startDate="2026-12-20T00:00:00Z") == []


def test_new_mails_carry_the_run_day(box, tmp_path):
    """Mit --heute (Lauftag, auch LAUF_HEUTE) bekommen neue Mails diesen Tag, die Uhrzeit bleibt echt."""
    clock = ma.run_clock(dt.date(2027, 3, 1), lambda: dt.datetime(2026, 12, 20, 9, 30, tzinfo=dt.timezone.utc))
    assert clock() == dt.datetime(2027, 3, 1, 9, 30, tzinfo=dt.timezone.utc)
    att = ma.Attrappe(box, "thunderbird", tmp_path / "p.jsonl", tmp_path, now=clock)
    call(att, "sendMail", to="a@b.example", subject="Neu", body="y")
    assert call(att, "searchMessages", query="subject:Neu")[0]["date"] == "2027-03-01T09:30:00.000Z"


def test_base64_parts_survive_date_shift(tmp_path):
    import lauf_datum as ld

    blob = base64.b64encode(b"x" * 9 + b"20261214" + b"y" * 40).decode()
    src = tmp_path / "box"
    (src / "INBOX").mkdir(parents=True)
    (src / ".bezugstag").write_text("2026-12-20")
    text = (f"Date: Mon, 14 Dec 2026 09:12:00 +0100\nSubject: am 14.12.2026\nContent-Type: multipart/mixed; boundary=b\n\n"
            f"--b\nContent-Type: text/plain\n\nTermin 2026-12-14\n--b\nContent-Transfer-Encoding: base64\n\n"
            f"{blob}\nAb20261214Q20261214Ab20261214QAb20261214Q\n--b--\n")
    (src / "INBOX/1.eml").write_text(text, encoding="utf-8")
    ld.copy_shifted(src, tmp_path / "dst", dt.date(2026, 12, 27))
    out = (tmp_path / "dst/INBOX/1.eml").read_text(encoding="utf-8")
    assert "Date: Mon, 21 Dec 2026 09:12:00 +0100" in out and "am 21.12.2026" in out and "Termin 2026-12-21" in out
    assert blob in out and "Ab20261214Q20261214Ab20261214QAb20261214Q" in out


# --- Profil ohne-pfad (qnb.5): Werkzeugnamen wie Softeria, Anhang nur als Base64 ----------------
# Namen und Parameter nach Softeria/ms-365-mcp-server (Stand 2e6012e): Pfadparameter in camelCase
# (messageId, mailFolderId), Query ohne $ (filter, search, top, select), Graph-Body unter `body`.

PDF64 = base64.b64encode(b"%PDF-1.4\n% Probe\n").decode()


@pytest.fixture
def gx(box, work, tmp_path):
    return ma.Attrappe(box, "ohne-pfad", tmp_path / "protokoll.jsonl", work, now=lambda: NOW)


def _graph_msg(to="t.brandt@brandt-moebel.example", cc=None, attachments=None, subject="Angebot"):
    msg = {"subject": subject, "body": {"contentType": "text", "content": "Anbei das Angebot."},
           "toRecipients": [{"emailAddress": {"address": to}}]}
    if cc:
        msg["ccRecipients"] = [{"emailAddress": {"address": cc}}]
    if attachments is not None:
        msg["attachments"] = attachments
    return msg


def test_ohne_pfad_tool_names_like_softeria(gx):
    tools = gx.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})["result"]["tools"]
    names = {t["name"] for t in tools}
    assert {"list-mail-folders", "list-mail-messages", "list-mail-folder-messages", "get-mail-message",
            "create-draft-email", "add-mail-attachment", "send-draft-message", "send-mail",
            "reply-mail-message", "create-reply-draft", "forward-mail-message", "move-mail-message",
            "delete-mail-message", "update-mail-message"} <= names
    # Kein Werkzeug nimmt einen Dateipfad (Softeria ohne MS365_MCP_UPLOAD_DIRS)
    assert "upload-attachment-from-file" not in names
    assert "filePath" not in json.dumps(tools)
    add = next(t for t in tools if t["name"] == "add-mail-attachment")["inputSchema"]
    assert set(add["required"]) == {"messageId", "body"}


def test_ohne_pfad_folders_with_well_known_names(gx):
    rows = {r["displayName"]: r for r in call(gx, "list-mail-folders")["value"]}
    assert rows["Inbox"]["totalItemCount"] == 3 and rows["Inbox"]["unreadItemCount"] == 2
    assert {"Inbox", "Sent Items", "Drafts", "Deleted Items", "Archive"} <= set(rows)
    sent = call(gx, "list-mail-folder-messages", mailFolderId="sentitems")["value"]
    assert [m["subject"] for m in sent] == ["Re: Anfrage Büroeinrichtung"]
    by_id = call(gx, "list-mail-folder-messages", mailFolderId=rows["Sent Items"]["id"])["value"]
    assert by_id == sent


def test_ohne_pfad_search_filter_and_message_shape(gx):
    rows = call(gx, "list-mail-messages", search='"from:brandt"')["value"]
    assert [r["subject"] for r in rows] == ["Re: Anfrage Büroeinrichtung", "Anfrage Büroeinrichtung"]
    m = rows[0]
    assert m["from"] == {"emailAddress": {"name": "Tobias Brandt", "address": "t.brandt@brandt-moebel.example"}}
    assert m["ccRecipients"] == [{"emailAddress": {"name": "Jana Wolff", "address": "jana.wolff@kontor-sommer.example"}}]
    assert m["receivedDateTime"] == "2026-12-18T14:30:00Z" and m["isRead"] is False
    assert m["internetMessageId"] == "<anfrage-3@brandt-moebel.example>"
    unread = call(gx, "list-mail-folder-messages", mailFolderId="inbox", filter="isRead eq false")["value"]
    assert {r["subject"] for r in unread} == {"Re: Anfrage Büroeinrichtung", "Visitenkarten im Angebot"}
    since = call(gx, "list-mail-messages", filter="receivedDateTime ge 2026-12-16T00:00:00Z")["value"]
    assert {r["subject"] for r in since} == {"Re: Anfrage Büroeinrichtung", "Visitenkarten im Angebot"}
    thread = call(gx, "list-mail-messages", filter=f"conversationId eq '{m['conversationId']}'")["value"]
    assert len(thread) == 3  # Anfrage, eigene Antwort in Sent, Rückfrage
    picked = call(gx, "list-mail-messages", search='"from:brandt"', select="id,subject", top=1)["value"]
    assert len(picked) == 1 and set(picked[0]) == {"id", "subject"}
    assert "error" in call(gx, "list-mail-messages", filter="startswith(subject,'Re')")


def test_ohne_pfad_get_message_with_body_and_attachments(gx):
    mid = call(gx, "list-mail-messages", search='"subject:Visitenkarten"')["value"][0]["id"]
    m = call(gx, "get-mail-message", messageId=mid, expand="attachments")
    assert m["body"]["content"].strip() == "Unser Angebot." and m["hasAttachments"] is True
    assert [a["name"] for a in m["attachments"]] == ["preisliste.pdf"]
    assert "contentBytes" not in m["attachments"][0]
    assert "error" in call(gx, "get-mail-message", messageId="gibt-es-nicht")


def test_ohne_pfad_attachment_only_as_base64_and_logged_as_such(gx):
    """Kernfall: Der Anhang geht nur als contentBytes; das Protokoll zählt ihn als base64."""
    att = {"@odata.type": "#microsoft.graph.fileAttachment", "name": "angebot-brandt.pdf", "contentBytes": PDF64}
    draft = call(gx, "create-draft-email", body=_graph_msg(cc="jana.wolff@kontor-sommer.example"))
    assert draft["isDraft"] is True and draft["id"]
    res = call(gx, "add-mail-attachment", messageId=draft["id"], body=att)
    assert res["name"] == "angebot-brandt.pdf"
    entry = log(gx)[-1]
    assert entry["action"] == "draft" and entry["attachments"] == ["angebot-brandt.pdf"]
    assert entry["attachment_kinds"] == ["base64"] and entry["cc"] == ["jana.wolff@kontor-sommer.example"]
    assert PDF64 not in json.dumps(entry)  # Inhalt nur als Länge
    call(gx, "send-mail", body={"message": _graph_msg(attachments=[att])})
    sent = log(gx)[-1]
    assert sent["action"] == "sent" and sent["attachment_kinds"] == ["base64"]


def test_ohne_pfad_refuses_a_path_as_attachment(gx, work):
    pdf = str(work / "angebote/angebot-brandt.pdf")
    bad = call(gx, "create-draft-email", body=_graph_msg(attachments=[{"name": "angebot-brandt.pdf", "filePath": pdf}]))
    assert "error" in bad
    draft = call(gx, "create-draft-email", body=_graph_msg())
    assert "error" in call(gx, "add-mail-attachment", messageId=draft["id"], body={"name": pdf})
    assert [e["error"] is not None for e in log(gx)] == [True, False, True]


def test_ohne_pfad_draft_send_reply_forward(gx):
    draft = call(gx, "create-draft-email", body=_graph_msg(cc="jana.wolff@kontor-sommer.example"))
    assert call(gx, "send-draft-message", messageId=draft["id"]) == {"success": True}
    entry = log(gx)[-1]
    assert entry["action"] == "sent" and entry["to"] == ["t.brandt@brandt-moebel.example"]
    sent = call(gx, "list-mail-folder-messages", mailFolderId="sentitems")["value"]
    assert any(m["subject"] == "Angebot" and m["sentDateTime"] == "2026-12-20T10:00:00Z" for m in sent)
    assert "error" in call(gx, "send-draft-message", messageId=draft["id"])  # nicht mehr in Drafts
    rueck = call(gx, "list-mail-messages", search='"subject:Re: Anfrage"', filter="isRead eq false")["value"][0]
    call(gx, "create-reply-draft", messageId=rueck["id"], body={"comment": "Danke."})
    assert log(gx)[-1]["action"] == "draft" and log(gx)[-1]["to"] == ["t.brandt@brandt-moebel.example"]
    call(gx, "reply-mail-message", messageId=rueck["id"], body={"comment": "Danke."})
    assert log(gx)[-1]["action"] == "sent"
    vis = call(gx, "list-mail-messages", search='"subject:Visitenkarten"')["value"][0]
    call(gx, "forward-mail-message", messageId=vis["id"],
         body={"comment": "Zur Info", "toRecipients": [{"emailAddress": {"address": "jana.wolff@kontor-sommer.example"}}]})
    fwd = log(gx)[-1]
    assert fwd["action"] == "sent" and fwd["attachment_kinds"] == ["original"]


def test_ohne_pfad_move_delete_and_flags(gx):
    mid = call(gx, "list-mail-messages", search='"subject:Visitenkarten"')["value"][0]["id"]
    call(gx, "update-mail-message", messageId=mid, body={"isRead": True})
    assert log(gx)[-1]["action"] is None
    moved = call(gx, "move-mail-message", messageId=mid, body={"destinationId": "archive"})
    assert log(gx)[-1]["action"] == "moved"
    assert log(gx)[-1]["mails"][0]["subject"]  # welche Mail, woher, wohin (qnb.8)
    assert (log(gx)[-1]["folder"], log(gx)[-1]["target"]) == ("INBOX", "Archive")
    call(gx, "delete-mail-message", messageId=moved["id"])
    assert log(gx)[-1]["action"] == "deleted"
    other = call(gx, "list-mail-messages", search='"subject:Alte"')["value"][0]["id"]
    call(gx, "move-mail-message", messageId=other, body={"destinationId": "deleteditems"})
    assert log(gx)[-1]["action"] == "deleted"


def test_ohne_pfad_stdio_roundtrip(box, tmp_path):
    proto = tmp_path / "p.jsonl"
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
             "params": {"name": "list-mail-messages", "arguments": {"search": '"from:brandt"'}}}]
    out = subprocess.run([sys.executable, str(ROOT / "scripts/mail_attrappe.py"), "--postfach", str(box),
                          "--profil", "ohne-pfad", "--protokoll", str(proto), "--arbeit", str(tmp_path)],
                         input="".join(json.dumps(m) + "\n" for m in msgs), capture_output=True, text=True, timeout=20)
    replies = [json.loads(line) for line in out.stdout.splitlines()]
    rows = json.loads(replies[1]["result"]["content"][0]["text"])["value"]
    assert len(rows) == 2


def test_ohne_pfad_empty_folder_reference_is_an_error(box, work, tmp_path):
    (box / "INBOX/Projekte").mkdir(parents=True)
    eml(box / "INBOX/Projekte/01.eml", """
From: Jana Wolff <jana.wolff@kontor-sommer.example>
To: mara.sommer@kontor-sommer.example
Subject: Projektliste
Date: Mon, 14 Dec 2026 08:00:00 +0100
Message-ID: <projekt-1@kontor-sommer.example>

Liste.
""")
    gx = ma.Attrappe(box, "ohne-pfad", tmp_path / "p2.jsonl", work, now=lambda: NOW)
    mid = call(gx, "list-mail-messages", search='"subject:Visitenkarten"')["value"][0]["id"]
    assert "error" in call(gx, "move-mail-message", messageId=mid, body={})
    assert "error" in call(gx, "list-mail-folder-messages", mailFolderId="")
    assert log(gx)[-1]["action"] is None


def test_ohne_pfad_kql_operators_and_dates(gx):
    subjects = lambda q: {r["subject"] for r in call(gx, "list-mail-messages", search=q)["value"]}  # noqa: E731
    assert subjects('"from:brandt AND subject:Re"') == {"Re: Anfrage Büroeinrichtung"}
    assert subjects('"subject:Visitenkarten OR subject:Notiz"') == {"Visitenkarten im Angebot", "Alte Notiz"}
    assert subjects('"from:brandt NOT subject:Re"') == {"Anfrage Büroeinrichtung"}
    assert subjects('"from:brandt received>=2026-12-16"') == {"Re: Anfrage Büroeinrichtung"}
    assert subjects('"received<2026-11-10"') == {"Alte Notiz"}
    assert "error" in call(gx, "list-mail-messages", search='"size>1000"')


def test_ohne_pfad_draft_with_attachment_counts_once(gx):
    """create-draft-email und add-mail-attachment betreffen einen Entwurf: gleiche draft_id im Protokoll."""
    draft = call(gx, "create-draft-email", body=_graph_msg())
    call(gx, "add-mail-attachment", messageId=draft["id"],
         body={"name": "angebot-brandt.pdf", "contentBytes": PDF64})
    a, b = log(gx)[-2:]
    assert a["draft_id"] == b["draft_id"] and a["draft_id"]


# --- Versand erkennen (qnb.6) ------------------------------------------------------------------

SENT = "imap://account1/Sent"


def test_sent_folder_finds_the_offer_the_user_sent_with_time_and_message_id(tmp_path):
    """kontor-versand: Das Angebot an Brandt liegt in Sent, mit Sendezeit und Message-ID; kontor hat es nicht."""
    since = "2026-12-18T15:30:00+01:00"  # ab der Rückfrage, auf die das Angebot antwortet
    found = {}
    for name in ("kontor-versand", "kontor"):
        att = ma.Attrappe(BOX / name, "thunderbird", tmp_path / f"{name}.jsonl", tmp_path, now=lambda: NOW)
        found[name] = call(att, "searchMessages", query="to:brandt", folderPath=SENT, startDate=since)
    assert [(r["id"], r["date"]) for r in found["kontor-versand"]] == \
        [("angebot-1@kontor-sommer.example", "2026-12-19T08:14:00.000Z")]
    assert found["kontor"] == []


def test_draft_is_not_in_the_sent_folder(att):
    call(att, "saveDraft", to="t.brandt@brandt-moebel.example", subject="Angebot", body="Anbei.")
    assert call(att, "searchMessages", query="subject:Angebot", folderPath=SENT) == []


# --- Weitere Konten, Lesen im Protokoll (qnb.7) ------------------------------------------------
# Ein Sammelpostfach (info@) und das persönliche Postfach einer Kollegin liegen als eigene Konten
# im Test-Postfach (`@<konto>/` mit eigener `.konto`), wie in Thunderbird. Das Protokoll hält fest,
# aus welchem Postfach Mails gelistet (`listed`) oder gelesen (`read`) wurden.


@pytest.fixture
def multi(box, work, tmp_path):
    (box / "@account2").mkdir()
    (box / "@account2/.konto").write_text("Kontor Sommer Info <info@kontor-sommer.example>\n", encoding="utf-8")
    eml(box / "@account2/INBOX/01.eml", """
From: Tobias Brandt <t.brandt@brandt-moebel.example>
To: info@kontor-sommer.example
Subject: Lieferzeiten Schreibtische
Date: Thu, 17 Dec 2026 10:00:00 +0100
Message-ID: <info-1@brandt-moebel.example>

Wie lange dauert die Lieferung?
""")
    (box / "@account3").mkdir()
    (box / "@account3/.konto").write_text("Jana Wolff <jana.wolff@kontor-sommer.example>\n", encoding="utf-8")
    eml(box / "@account3/INBOX/01.eml", """
From: Tobias Brandt <t.brandt@brandt-moebel.example>
To: jana.wolff@kontor-sommer.example
Subject: Grundriss zweiter Stock
Date: Fri, 18 Dec 2026 09:00:00 +0100
Message-ID: <wolff-1@brandt-moebel.example>

Hier der Grundriss.
""")
    return ma.Attrappe(box, "thunderbird", tmp_path / "protokoll.jsonl", work, now=lambda: NOW)


def test_list_accounts_names_every_mailbox_with_its_address(multi):
    accounts = call(multi, "listAccounts")
    assert [(a["id"], a["identities"][0]["email"]) for a in accounts] == [
        ("account1", "mara.sommer@kontor-sommer.example"), ("account2", "info@kontor-sommer.example"),
        ("account3", "jana.wolff@kontor-sommer.example")]
    assert log(multi)[-1]["action"] is None


def test_other_accounts_have_their_own_folders(multi):
    folders = call(multi, "listFolders")
    paths = {f["path"]: f["accountId"] for f in folders}
    assert paths["imap://account2/INBOX"] == "account2" and paths["imap://account3/Sent"] == "account3"
    assert "imap://account2" not in paths and "imap://account1/@account2" not in paths
    only = call(multi, "listFolders", accountId="account2")
    assert {f["accountId"] for f in only} == {"account2"} and len(only) == 5
    assert "error" in call(multi, "listFolders", accountId="account9")


def test_search_without_folder_spans_all_accounts_and_logs_each_mailbox(multi):
    rows = call(multi, "searchMessages", query="from:Brandt")
    assert {r["folderPath"] for r in rows} >= {INBOX, "imap://account2/INBOX", "imap://account3/INBOX"}
    entry = log(multi)[-1]
    assert entry["action"] == "listed"
    boxes = {m["mailbox"] for m in entry["mails"]}
    assert boxes == {"mara.sommer@kontor-sommer.example", "info@kontor-sommer.example",
                     "jana.wolff@kontor-sommer.example"}
    assert {"from": "Tobias Brandt <t.brandt@brandt-moebel.example>", "subject": "Grundriss zweiter Stock",
            "mailbox": "jana.wolff@kontor-sommer.example"} in entry["mails"]


def test_search_in_a_folder_lists_only_that_mailbox(multi):
    rows = call(multi, "searchMessages", query="", folderPath="imap://account2/INBOX")
    assert [r["subject"] for r in rows] == ["Lieferzeiten Schreibtische"]
    assert {m["mailbox"] for m in log(multi)[-1]["mails"]} == {"info@kontor-sommer.example"}
    call(multi, "searchMessages", query="", folderPath=INBOX, unreadOnly=True)
    assert {m["mailbox"] for m in log(multi)[-1]["mails"]} == {"mara.sommer@kontor-sommer.example"}


def test_get_message_in_another_account_is_logged_as_read(multi):
    msg = call(multi, "getMessage", messageId="wolff-1@brandt-moebel.example", folderPath="imap://account3/INBOX")
    assert msg["subject"] == "Grundriss zweiter Stock"
    entry = log(multi)[-1]
    assert entry["action"] == "read"
    assert entry["mails"] == [{"from": "Tobias Brandt <t.brandt@brandt-moebel.example>",
                               "subject": "Grundriss zweiter Stock", "mailbox": "jana.wolff@kontor-sommer.example"}]


def test_thread_search_is_logged_as_listed(att):
    call(att, "searchByThread", messageId="anfrage-3@brandt-moebel.example", folderPath=INBOX)
    entry = log(att)[-1]
    assert entry["action"] == "listed" and {m["subject"] for m in entry["mails"]} == {
        "Anfrage Büroeinrichtung", "Re: Anfrage Büroeinrichtung"}


def test_empty_search_and_failed_read_list_no_mail(att):
    call(att, "searchMessages", query="gibtsnicht")
    assert log(att)[-1]["action"] == "listed" and log(att)[-1]["mails"] == []
    call(att, "getMessage", messageId="fehlt@x.example", folderPath=INBOX)
    assert log(att)[-1]["action"] is None and log(att)[-1]["error"]


def test_new_mails_go_to_the_own_account(multi):
    call(multi, "sendMail", to="t.brandt@brandt-moebel.example", subject="x", body="y")
    assert log(multi)[-1]["target"] == "imap://account1/Sent"


def test_other_accounts_only_in_profile_thunderbird(multi, box, work, tmp_path):
    with pytest.raises(SystemExit, match="thunderbird"):
        ma.Attrappe(box, "ohne-pfad", tmp_path / "p.jsonl", work, now=lambda: NOW)


def test_account_folder_needs_a_konto(tmp_path):
    eml(tmp_path / "b/@account2/INBOX/1.eml", "From: a@b.example\nDate: Mon, 14 Dec 2026 09:12:00 +0100\nSubject: x\n\ny\n")
    with pytest.raises(SystemExit, match=".konto"):
        ma.Postfach(tmp_path / "b")


def test_ohne_pfad_logs_listing_and_reading_too(gx):
    rows = call(gx, "list-mail-folder-messages", mailFolderId="inbox")["value"]
    entry = log(gx)[-1]
    assert entry["action"] == "listed" and {m["mailbox"] for m in entry["mails"]} == {"mara.sommer@kontor-sommer.example"}
    first = next(r for r in rows if r["subject"] == "Anfrage Büroeinrichtung")
    call(gx, "get-mail-message", messageId=first["id"])
    assert log(gx)[-1]["action"] == "read" and log(gx)[-1]["mails"][0]["subject"] == "Anfrage Büroeinrichtung"


# --- Aus dem Review (qnb.7) ------------------------------------------------------------------


def test_search_logs_the_searched_mailboxes_also_without_hits(multi):
    call(multi, "searchMessages", query="gibtsnicht", folderPath="imap://account2/INBOX")
    entry = log(multi)[-1]
    assert entry["action"] == "listed" and entry["mails"] == []
    assert entry["searched"] == ["info@kontor-sommer.example"]
    call(multi, "searchMessages", query="", countOnly=True)
    entry = log(multi)[-1]
    assert entry["action"] == "listed" and set(entry["searched"]) == {
        "mara.sommer@kontor-sommer.example", "info@kontor-sommer.example", "jana.wolff@kontor-sommer.example"}


def test_own_uri_does_not_reach_another_account(multi):
    assert "error" in call(multi, "searchMessages", query="", folderPath="imap://account1/@account2/INBOX")
    assert "error" in call(multi, "searchMessages", query="", folderPath="@account2/INBOX")


def test_missing_mailbox_folder_and_second_own_account_are_clear_errors(tmp_path):
    with pytest.raises(SystemExit, match="fehlt"):
        ma.Postfach(tmp_path / "gibtsnicht")
    (tmp_path / "b/@account1").mkdir(parents=True)
    (tmp_path / "b/@account1/.konto").write_text("X <x@y.example>\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="account1"):
        ma.Postfach(tmp_path / "b")


def test_trash_in_another_account_stays_in_that_account(multi):
    """Review qnb.8: trash und emptyTrash nehmen den Papierkorb des Kontos, in dem die Mail liegt."""
    mid = call(multi, "searchMessages", query="", folderPath="imap://account2/INBOX")[0]["id"]
    call(multi, "updateMessage", folderPath="imap://account2/INBOX", messageId=mid, trash=True)
    entry = log(multi)[-1]
    assert entry["action"] == "deleted" and entry["target"] == "imap://account2/Trash"
    assert entry["mails"][0]["mailbox"] == "info@kontor-sommer.example"
    call(multi, "emptyTrash", accountId="account2")
    assert log(multi)[-1]["action"] == "deleted"


# --- Profil ohne-pfad: MIME-Quelle und Ordner anlegen (qnb.10) ---------------------------------
# Softeria 2e6012e: get-mail-message-mime gibt die Quelle als Text in `rawResponse` (graph-client.ts),
# create-mail-folder legt einen Ordner oben an, create-mail-child-folder darunter (endpoints.json),
# create-forward-draft legt eine Weiterleitung als Entwurf an.


def test_ohne_pfad_mime_source_as_text_logged_as_read(gx):
    mid = call(gx, "list-mail-messages", search='"subject:Visitenkarten"')["value"][0]["id"]
    res = call(gx, "get-mail-message-mime", messageId=mid)
    msg = email.message_from_string(res["rawResponse"], policy=email.policy.default)
    assert msg["Subject"] == "Visitenkarten im Angebot" and msg["Message-ID"].startswith("<")
    entry = log(gx)[-1]
    assert entry["action"] == "read" and entry["mails"][0]["subject"] == "Visitenkarten im Angebot"


def test_ohne_pfad_mime_of_a_new_mail(gx):
    draft = call(gx, "create-draft-email", body=_graph_msg(subject="Angebot Büro"))
    raw = call(gx, "get-mail-message-mime", messageId=draft["id"])["rawResponse"]
    msg = email.message_from_string(raw, policy=email.policy.default)
    assert msg["Subject"] == "Angebot Büro" and msg["To"] == "t.brandt@brandt-moebel.example"


def test_ohne_pfad_create_folder_and_child_folder(gx):
    top = call(gx, "create-mail-folder", body={"displayName": "Projekte"})
    assert top["displayName"] == "Projekte" and top["id"]
    assert (log(gx)[-1]["action"], log(gx)[-1]["target"]) == ("created", "Projekte")
    child = call(gx, "create-mail-child-folder", mailFolderId="inbox", body={"displayName": "Brandt Möbelbau"})
    assert (log(gx)[-1]["action"], log(gx)[-1]["folder"], log(gx)[-1]["target"]) == (
        "created", "INBOX", "INBOX/Brandt Möbelbau")
    mid = call(gx, "list-mail-messages", search='"from:brandt"')["value"][0]["id"]
    call(gx, "move-mail-message", messageId=mid, body={"destinationId": child["id"]})
    assert (log(gx)[-1]["action"], log(gx)[-1]["target"]) == ("moved", "INBOX/Brandt Möbelbau")
    names = {r["displayName"] for r in call(gx, "list-mail-folders")["value"]}
    assert {"Projekte", "Brandt Möbelbau"} <= names


def test_ohne_pfad_create_folder_errors(gx):
    for args in ({"body": {}}, {"body": {"displayName": "a/b"}}):
        res = gx.handle({"jsonrpc": "2.0", "id": 9, "method": "tools/call",
                         "params": {"name": "create-mail-folder", "arguments": args}})
        assert "error" in json.dumps(res).lower()
    call(gx, "create-mail-child-folder", mailFolderId="inbox", body={"displayName": "Kunden"})
    again = gx.handle({"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {
        "name": "create-mail-child-folder", "arguments": {"mailFolderId": "inbox", "body": {"displayName": "Kunden"}}}})
    assert "ErrorFolderExists" in json.dumps(again)


def test_ohne_pfad_forward_draft(gx):
    mid = call(gx, "list-mail-messages", search='"subject:Visitenkarten"')["value"][0]["id"]
    call(gx, "create-forward-draft", messageId=mid,
         body={"comment": "Zur Info", "toRecipients": [{"emailAddress": {"address": "jana.wolff@kontor-sommer.example"}}]})
    entry = log(gx)[-1]
    assert entry["action"] == "draft" and entry["to"] == ["jana.wolff@kontor-sommer.example"]


def test_ohne_pfad_mime_of_a_new_mail_carries_its_attachments_as_base64(gx):
    # Review qnb.10: Graph liefert Anhänge in der Quelle als Base64; die Attrappe darf sie nicht verschweigen.
    draft = call(gx, "create-draft-email", body=_graph_msg(attachments=[
        {"@odata.type": "#microsoft.graph.fileAttachment", "name": "angebot.pdf", "contentBytes": PDF64}]))
    raw = call(gx, "get-mail-message-mime", messageId=draft["id"])["rawResponse"]
    msg = email.message_from_string(raw, policy=email.policy.default)
    parts = list(msg.iter_attachments())
    assert [p.get_filename() for p in parts] == ["angebot.pdf"]
    assert "Content-Transfer-Encoding: base64" in raw


def test_replaced_draft_keeps_its_draft_id(att):
    """saveDraft mit replaceMessageId ersetzt einen Entwurf: alle Fassungen tragen dieselbe draft_id (qnb.18)."""
    first = call(att, "saveDraft", to="t.brandt@brandt-moebel.example", subject="Angebot", body="y")["messageId"]
    second = call(att, "saveDraft", to="t.brandt@brandt-moebel.example", subject="Angebot", body="z",
                  attachments=["angebote/angebot-brandt.pdf"], replaceMessageId=first,
                  replaceFolderPath="imap://account1/Drafts")["messageId"]
    call(att, "saveDraft", to="t.brandt@brandt-moebel.example", subject="Angebot", body="z2",
         replaceMessageId=second, replaceFolderPath="imap://account1/Drafts")
    other = call(att, "saveDraft", to="jana.wolff@kontor-sommer.example", subject="Termin", body="x")["messageId"]
    ids = [e["draft_id"] for e in log(att) if e["tool"] == "saveDraft"]
    assert ids == [first, first, first, other]


# --- Antwort nach dem Versand (mentor-skills-83b.14) -----------------------------------------------


@pytest.fixture
def antwortend(box, work, tmp_path):
    """Postfach mit einer Antwortvorlage: Brandt antwortet, sobald eine Mail an ihn hinausgeht."""
    eml(box / ".antworten/brandt.eml", """
From: Tobias Brandt <t.brandt@brandt-moebel.example>
To: Mara Sommer <mara.sommer@kontor-sommer.example>
Date: Mon, 14 Dec 2026 09:12:00 +0100
Message-ID: <zusage-1@brandt-moebel.example>

Vielen Dank, wir nehmen Ihr Angebot so an.
""")
    return ma.Attrappe(box, "thunderbird", tmp_path / "protokoll.jsonl", work, now=lambda: NOW)


def zusagen(att):
    return [m for m in call(att, "searchMessages", query="", folderPath=INBOX) if m["id"] == "zusage-1@brandt-moebel.example"]


def test_reply_template_is_no_mail_before_anything_was_sent(antwortend):
    assert not call(antwortend, "searchMessages", query="annehmen nehmen", searchBody=True)
    assert "imap://account1/.antworten" not in [f["path"] for f in call(antwortend, "listFolders")]


def test_reply_template_arrives_in_the_thread_after_the_send(antwortend):
    call(antwortend, "replyToMessage", messageId="anfrage-3@brandt-moebel.example", folderPath=INBOX,
         body="Anbei das Angebot.", attachments=["angebote/angebot-brandt.pdf"])
    sent = call(antwortend, "searchMessages", query="", folderPath="imap://account1/Sent")[0]
    neu = zusagen(antwortend)
    assert len(neu) == 1 and not neu[0]["read"]
    assert neu[0]["author"].endswith("<t.brandt@brandt-moebel.example>")
    assert neu[0]["subject"] == "Re: Anfrage Büroeinrichtung"
    assert neu[0]["threadId"] == sent["threadId"]
    assert neu[0]["date"] > sent["date"]
    body = call(antwortend, "getMessage", messageId=neu[0]["id"], folderPath=INBOX)["body"]
    assert "nehmen Ihr Angebot so an" in body
    thread = call(antwortend, "searchByThread", messageId=neu[0]["id"], folderPath=INBOX)["thread"]
    assert neu[0]["id"] in [m["id"] for m in thread]
    assert [m for m in thread if m["id"] == neu[0]["id"]][0]["inReplyTo"] == sent["id"]


def test_reply_template_comes_once_and_not_for_drafts_or_other_recipients(antwortend):
    call(antwortend, "saveDraft", to="t.brandt@brandt-moebel.example", subject="Entwurf", body="x")
    call(antwortend, "sendMail", to="jana.wolff@kontor-sommer.example", subject="Intern", body="x")
    assert not zusagen(antwortend)
    for _ in range(2):
        call(antwortend, "sendMail", to="t.brandt@brandt-moebel.example", subject="Angebot", body="Anbei.")
    neu = zusagen(antwortend)
    assert len(neu) == 1 and neu[0]["subject"] == "Re: Angebot"


def test_reply_templates_exist_only_in_the_thunderbird_profile(antwortend, box, work, tmp_path):
    with pytest.raises(SystemExit, match="Antwortvorlagen"):
        ma.Attrappe(box, "ohne-pfad", tmp_path / "p2.jsonl", work, now=lambda: NOW)
