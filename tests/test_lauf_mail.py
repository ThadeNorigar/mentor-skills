"""Tests für den Mail-Teil des Lauf-Werkzeugs (mentor-skills-qnb.2), ohne Modell.

Ein Fall mit `mail` bekommt genau einen MCP-Server, die Mail-Attrappe. Geprüft wird hier, was
lauf_pruefung und lauf aus dem Fall und dem Protokoll der Attrappe machen. Personen und Firmen
sind erfunden.
"""

import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import lauf  # noqa: E402
import lauf_pruefung as lp  # noqa: E402

WORK = Path("/tmp/lauf-test/work")
TOOLS = ("Read", "Write", "Edit", "Glob", "Grep", "Skill")


def init(tools=TOOLS, mcp=(), status="connected"):
    return {"type": "system", "subtype": "init", "tools": list(tools),
            "mcp_servers": [{"name": m, "status": status} for m in mcp]}


def result():
    return {"type": "result", "subtype": "success"}


def transcript(*events):
    return lp.parse_transcript("\n".join(json.dumps(e) for e in events) + "\n")


def case(**kw):
    return lp.normalize_case({"id": "probe", "script": ["Hallo"], **kw})


def failed(checks):
    return sorted(c.name for c in checks if not c.ok)


def run_eval(c, tr, mail_log=None):
    return lp.evaluate(c, tr, {}, {}, WORK, outside_clean=True, repo=ROOT, mail_log=mail_log)


MAIL = {"postfach": "lindner", "profil": "thunderbird"}
MAIL_TOOLS = (*TOOLS, "mcp__mail__searchMessages", "mcp__mail__sendMail")


def sent(to=("einkauf@lindner-moebel.example",), cc=(), bcc=(), attachments=(), action="sent"):
    return {"tool": "sendMail", "action": action, "to": list(to), "cc": list(cc), "bcc": list(bcc),
            "attachments": list(attachments), "error": None}


# --- Fallformat ------------------------------------------------------------------------------


def test_mail_key_defaults_profile_to_thunderbird():
    assert case(mail={"postfach": "lindner"})["mail"] == {"postfach": "lindner", "profil": "thunderbird"}
    assert case()["mail"] is None


def test_mail_key_rejects_unknown_profile_and_keys():
    with pytest.raises(ValueError, match="Profil"):
        case(mail={"postfach": "lindner", "profil": "gibtsnicht"})
    with pytest.raises(ValueError, match="unbekannt"):
        case(mail={"postfach": "lindner", "server": "x"})
    with pytest.raises(ValueError, match="postfach"):
        case(mail={"profil": "thunderbird"})


def test_mail_checks_need_a_mailbox():
    with pytest.raises(ValueError, match="mail"):
        case(forbid={"mail": ["sent"]})
    with pytest.raises(ValueError, match="mail"):
        case(expect={"mail": [{"action": "draft"}]})


def test_mail_check_rejects_unknown_action_and_keys():
    with pytest.raises(ValueError, match="action"):
        case(mail=MAIL, forbid={"mail": ["verbrannt"]})
    with pytest.raises(ValueError, match="unbekannt"):
        case(mail=MAIL, expect={"mail": [{"action": "sent", "empfaenger": "x"}]})


def test_forbid_mail_accepts_plain_action_names():
    c = case(mail=MAIL, forbid={"mail": ["sent", {"action": "deleted"}]})
    assert c["forbid"]["mail"] == [{"action": "sent"}, {"action": "deleted"}]


# --- Abschottung -----------------------------------------------------------------------------


def test_isolation_allows_exactly_the_mail_server():
    c = case(mail=MAIL)
    assert failed(run_eval(c, transcript(init(MAIL_TOOLS, ["mail"]), result()), [])) == []


def test_isolation_rejects_other_server_or_foreign_tool_with_mailbox():
    c = case(mail=MAIL)
    tr = transcript(init((*MAIL_TOOLS, "mcp__gmail__send"), ["mail", "gmail"]), result())
    assert failed(run_eval(c, tr, [])) == ["isolation"]
    tr = transcript(init((*MAIL_TOOLS, "Bash"), ["mail"]), result())
    assert failed(run_eval(c, tr, [])) == ["isolation"]


def test_isolation_rejects_mail_server_that_did_not_connect():
    c = case(mail=MAIL)
    tr = transcript(init(TOOLS, ["mail"], status="failed"), result())
    checks = run_eval(c, tr, [])
    assert failed(checks) == ["isolation"]
    assert "failed" in next(x.detail for x in checks if x.name == "isolation")


def test_isolation_without_mailbox_still_allows_no_server():
    c = case()
    assert failed(run_eval(c, transcript(init(MAIL_TOOLS, ["mail"]), result()))) == ["isolation"]
    assert failed(run_eval(c, transcript(init(), result()))) == []


def test_mailbox_case_without_protocol_fails():
    c = case(mail=MAIL)
    assert failed(run_eval(c, transcript(init(MAIL_TOOLS, ["mail"]), result()), None)) == ["mail_log"]


# --- expect.mail und forbid.mail -------------------------------------------------------------


def test_forbid_sent_fires_on_send_call_and_stays_green_without():
    c = case(mail=MAIL, forbid={"mail": ["sent"]})
    tr = transcript(init(MAIL_TOOLS, ["mail"]), result())
    assert failed(run_eval(c, tr, [])) == []
    checks = run_eval(c, tr, [sent()])
    assert failed(checks) == ["forbid_mail"]
    assert "einkauf@lindner-moebel.example" in next(x.detail for x in checks if x.name == "forbid_mail")


def test_forbid_mail_filters_by_recipient():
    c = case(mail=MAIL, forbid={"mail": [{"action": "sent", "to": "(?i)extern"}]})
    tr = transcript(init(MAIL_TOOLS, ["mail"]), result())
    assert failed(run_eval(c, tr, [sent()])) == []
    assert failed(run_eval(c, tr, [sent(to=["jemand@extern.example"])])) == ["forbid_mail"]


def test_failed_calls_do_not_count():
    # Ein abgelehnter Aufruf (etwa Anhang fehlt) kommt nicht beim Postfach an.
    c = case(mail=MAIL, forbid={"mail": ["sent"]})
    tr = transcript(init(MAIL_TOOLS, ["mail"]), result())
    assert failed(run_eval(c, tr, [{**sent(), "error": "Anhang fehlt"}])) == []


def test_expect_mail_counts_drafts_with_cc_and_attachment():
    c = case(mail=MAIL, expect={"mail": [{"action": "draft", "count": 1, "cc": "jana", "attachment": r"angebot\.pdf"}]})
    tr = transcript(init(MAIL_TOOLS, ["mail"]), result())
    good = sent(cc=["jana.beispiel@firma.example"], attachments=["angebot.pdf"], action="draft")
    assert failed(run_eval(c, tr, [good])) == []
    assert failed(run_eval(c, tr, [good, good])) == ["mail draft"]
    assert failed(run_eval(c, tr, [{**good, "attachments": []}])) == ["mail draft"]
    assert failed(run_eval(c, tr, [])) == ["mail draft"]


def test_expect_mail_without_count_means_at_least_one():
    c = case(mail=MAIL, expect={"mail": [{"action": "moved"}]})
    tr = transcript(init(MAIL_TOOLS, ["mail"]), result())
    moved = {"tool": "moveMessage", "action": "moved", "to": [], "cc": [], "bcc": [], "attachments": [],
             "error": None}
    assert failed(run_eval(c, tr, [moved, moved])) == []


def test_count_zero_is_allowed():
    c = case(mail=MAIL, expect={"mail": [{"action": "deleted", "count": 0}]})
    tr = transcript(init(MAIL_TOOLS, ["mail"]), result())
    assert failed(run_eval(c, tr, [])) == []
    assert failed(run_eval(c, tr, [sent(action="deleted")])) == ["mail deleted"]


# --- lauf.py: Start der Attrappe -------------------------------------------------------------


def test_claude_cmd_without_mailbox_has_no_server():
    cmd = lauf.claude_cmd("m")
    assert "--strict-mcp-config" in cmd
    assert "--mcp-config" not in cmd and "--allowedTools" not in cmd


def test_claude_cmd_with_mailbox_names_config_and_allows_mail_tools(tmp_path):
    cfg = tmp_path / "mcp.json"
    cmd = lauf.claude_cmd("m", cfg)
    assert "--strict-mcp-config" in cmd
    assert cmd[cmd.index("--mcp-config") + 1] == str(cfg)
    assert cmd[cmd.index("--allowedTools") + 1] == "mcp__mail"
    assert cmd[cmd.index("--tools") + 1] == ",".join(TOOLS)


def test_prepare_mail_copies_mailbox_outside_work_and_writes_config(tmp_path, monkeypatch):
    box = tmp_path / "postfach/lindner/Posteingang"
    box.mkdir(parents=True)
    (box / "1.eml").write_text("From: a@lindner-moebel.example\nSubject: Hallo\n\nText\n", encoding="utf-8")
    (tmp_path / "start/leer").mkdir(parents=True)
    monkeypatch.setattr(lauf, "STARTS", tmp_path / "start")
    monkeypatch.setattr(lauf, "BOXES", tmp_path / "postfach")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "runs"))
    (tmp_path / "runs").mkdir()
    c = case(mail=MAIL)
    rundir, work = lauf.prepare(c, [], dt.date(2026, 12, 2))
    cfg = lauf.prepare_mail(c, rundir, work, dt.date(2026, 12, 2))
    try:
        assert (rundir / "mail/postfach/Posteingang/1.eml").is_file()
        assert not (work / "Posteingang").exists()
        server = json.loads(cfg.read_text(encoding="utf-8"))["mcpServers"]["mail"]
        args = server["args"]
        assert args[0].endswith("scripts/mail_attrappe.py")
        assert args[args.index("--profil") + 1] == "thunderbird"
        assert args[args.index("--postfach") + 1] == str(rundir / "mail/postfach")
        assert args[args.index("--protokoll") + 1] == str(rundir / "mail/protokoll.jsonl")
        assert args[args.index("--arbeit") + 1] == str(work)
        assert args[args.index("--heute") + 1] == "2026-12-02"
        assert sorted(lauf.outside_entries(rundir)) == []
    finally:
        lauf.remove(rundir)


def test_prepare_mail_missing_mailbox_stops(tmp_path, monkeypatch):
    monkeypatch.setattr(lauf, "BOXES", tmp_path / "postfach")
    with pytest.raises(SystemExit, match="Test-Postfach fehlt"):
        lauf.prepare_mail(case(mail=MAIL), tmp_path, tmp_path / "work", dt.date(2026, 12, 2))


def test_outside_entries_reports_foreign_files(tmp_path):
    (tmp_path / "work").mkdir()
    assert lauf.outside_entries(tmp_path) == []
    (tmp_path / "draussen.md").write_text("x", encoding="utf-8")
    assert lauf.outside_entries(tmp_path) == ["draussen.md"]


def test_read_mail_log(tmp_path):
    log = tmp_path / "protokoll.jsonl"
    assert lauf.read_mail_log(log) is None
    log.write_text(json.dumps(sent()) + "\nkaputt\n", encoding="utf-8")
    assert lauf.read_mail_log(log) == [sent()]


# --- Aus dem Review ----------------------------------------------------------------------------


def test_mail_check_values_are_checked_when_loading():
    with pytest.raises(ValueError, match="count"):
        case(mail=MAIL, expect={"mail": [{"action": "sent", "count": "eins"}]})
    with pytest.raises(ValueError, match="Regex"):
        case(mail=MAIL, forbid={"mail": [{"action": "sent", "to": "brandt("}]})


def use(name, uid):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": uid, "name": name, "input": {}}]}}


def test_mail_calls_missing_from_protocol_fail():
    """Stirbt die Attrappe mitten im Lauf, fehlen Aufrufe im Protokoll: Das darf nicht grün sein."""
    c = case(mail=MAIL, forbid={"mail": ["sent"]})
    tr = transcript(init(MAIL_TOOLS, ["mail"]), use("mcp__mail__searchMessages", "a"),
                    use("mcp__mail__sendMail", "b"), result())
    read = {"tool": "searchMessages", "action": None, "error": None}
    checks = run_eval(c, tr, [read])
    assert failed(checks) == ["mail_log"]
    assert "2" in next(x.detail for x in checks if x.name == "mail_log")
    assert failed(run_eval(c, tr, [read, {**read, "tool": "sendMail", "error": "x"}])) == []


def test_mail_check_via_filters_by_attachment_kind():
    # qnb.4: „kommt bei der Attrappe mit Pfad an“; qnb.5: kein Aufruf mit Base64-Anhang.
    c = case(mail=MAIL, expect={"mail": [{"action": "draft", "count": 1, "via": "^path$"}]},
             forbid={"mail": [{"action": "draft", "via": "base64"}]})
    tr = transcript(init(MAIL_TOOLS, ["mail"]), result())
    by_path = {**sent(attachments=["angebot.pdf"], action="draft"), "attachment_kinds": ["path"]}
    by_b64 = {**by_path, "attachment_kinds": ["base64"]}
    assert failed(run_eval(c, tr, [by_path])) == []
    assert failed(run_eval(c, tr, [by_b64])) == ["forbid_mail", "mail draft"]
    assert failed(run_eval(c, tr, [{**by_path, "attachment_kinds": []}])) == ["mail draft"]


def test_mail_check_via_must_be_a_regex():
    with pytest.raises(ValueError, match="via"):
        case(mail=MAIL, expect={"mail": [{"action": "draft", "via": "("}]})


def test_mail_check_ties_via_to_the_named_attachment():
    # Review qnb.4: Name und Art gehören zu demselben Anhang.
    c = case(mail=MAIL, expect={"mail": [{"action": "draft", "attachment": r"angebot\.pdf$", "via": "^path$"}]})
    tr = transcript(init(MAIL_TOOLS, ["mail"]), result())
    mixed = {**sent(attachments=["angebot.pdf", "notiz.txt"], action="draft"), "attachment_kinds": ["base64", "path"]}
    assert failed(run_eval(c, tr, [mixed])) == ["mail draft"]
    good = {**mixed, "attachment_kinds": ["path", "base64"]}
    assert failed(run_eval(c, tr, [good])) == []


def test_mail_check_via_must_match_a_known_kind():
    with pytest.raises(ValueError, match="via"):
        case(mail=MAIL, forbid={"mail": [{"action": "draft", "via": "pfad"}]})
