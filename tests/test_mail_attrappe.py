"""Tests für die Mail-Attrappe (scripts/mail_attrappe.py, mentor-skills-qnb.2), ohne Modell.

Die Attrappe ist ein MCP-Server über stdio. Sie liest ein Test-Postfach aus .eml-Dateien, spielt
die Werkzeuge eines Mail-Servers nach (Profil thunderbird: Namen und Parameter von thunderbird-mcp)
und schreibt jeden Werkzeugaufruf ins Protokoll. Personen und Firmen sind erfunden.
"""

import base64
import datetime as dt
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
    assert {"listFolders", "searchMessages", "searchByThread", "getMessage", "saveDraft", "sendMail",
            "updateMessage", "deleteMessages", "replyToMessage", "forwardMessage"} == names
    send = next(t for t in tools if t["name"] == "sendMail")["inputSchema"]
    assert set(send["required"]) == {"to", "subject", "body"}
    assert {"cc", "bcc", "attachments", "skipReview"} <= set(send["properties"])


def test_unknown_method_and_missing_parameter_are_jsonrpc_errors(att):
    assert att.handle({"jsonrpc": "2.0", "id": 3, "method": "resources/list"})["error"]["code"] == -32601
    res = att.handle({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                      "params": {"name": "sendMail", "arguments": {"to": "a@b.example"}}})
    assert res["error"]["code"] == -32000 and "subject" in res["error"]["message"]
    res = att.handle({"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "emptyTrash", "arguments": {}}})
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


def test_reading_is_logged_without_action(att):
    call(att, "getMessage", messageId="anfrage-1@brandt-moebel.example", folderPath=INBOX)
    entry = log(att)[-1]
    assert entry["tool"] == "getMessage" and entry["action"] is None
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
    for f in [*folder.rglob("*.eml"), folder / ".konto"]:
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
