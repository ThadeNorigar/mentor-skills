"""Tests für das .eml-Skript des Mail-Skills (skills/base/mail/scripts/eml_draft.py, mentor-skills-qnb.5).

Kann das Mail-Werkzeug keinen Anhang per Pfad (oder gibt es keins), legt /mail einen .eml-Entwurf
mit `X-Unsent: 1` an, den das Mailprogramm als neue Mail öffnet. Das Skript liest die Anhänge
selbst von der Platte: Kein Base64 läuft durch das Modell. Personen und Firmen sind erfunden.
"""

import email
import email.policy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills/base/mail/scripts/eml_draft.py"
_spec = importlib.util.spec_from_file_location("eml_draft", SCRIPT)
ed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ed)

PDF = b"%PDF-1.4\n% Probe Angebot\n" + bytes(range(256))


@pytest.fixture
def work(tmp_path):
    w = tmp_path / "work"
    (w / "angebote").mkdir(parents=True)
    (w / "angebote/angebot-brandt.pdf").write_bytes(PDF)
    (w / "text.txt").write_text("Guten Tag Herr Brandt,\n\nanbei unser Angebot.\n\nViele Grüße\nMara Sommer\n",
                                encoding="utf-8")
    return w


def run(work, *args):
    """Wie der Agent es aufruft: im Arbeitsordner, Ausgabe JSON auf stdout."""
    out = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=work, capture_output=True, text=True, timeout=30)
    return out.returncode, json.loads(out.stdout)


def parse(path: Path):
    return email.message_from_bytes(path.read_bytes(), policy=email.policy.default)


def test_draft_with_attachment_cc_and_x_unsent(work):
    code, res = run(work, "--to", "Tobias Brandt <t.brandt@brandt-moebel.example>",
                    "--cc", "jana.wolff@kontor-sommer.example", "--subject", "Angebot Büroeinrichtung",
                    "--body-file", "text.txt", "--attach", "angebote/angebot-brandt.pdf",
                    "--out", "entwuerfe/angebot-brandt.eml")
    assert code == 0 and res["ok"] is True
    assert res["file"] == "entwuerfe/angebot-brandt.eml"
    assert res["attachments"] == [{"name": "angebot-brandt.pdf", "size": len(PDF)}]
    msg = parse(work / res["file"])
    assert msg["X-Unsent"] == "1"
    assert msg["To"] == "Tobias Brandt <t.brandt@brandt-moebel.example>"
    assert msg["Cc"] == "jana.wolff@kontor-sommer.example"
    assert msg["Subject"] == "Angebot Büroeinrichtung"
    assert "anbei unser Angebot" in msg.get_body(preferencelist=("plain",)).get_content()
    parts = list(msg.iter_attachments())
    assert [p.get_filename() for p in parts] == ["angebot-brandt.pdf"]
    assert parts[0].get_content_type() == "application/pdf"
    assert parts[0].get_payload(decode=True) == PDF  # unversehrt, Byte für Byte


def test_output_carries_no_file_content(work):
    _, res = run(work, "--to", "t.brandt@brandt-moebel.example", "--subject", "Angebot", "--body", "Anbei.",
                 "--attach", "angebote/angebot-brandt.pdf", "--out", "a.eml")
    text = json.dumps(res)
    assert "JVBER" not in text and "Probe Angebot" not in text  # kein Base64, kein Inhalt


def test_several_recipients_bcc_and_reply_headers(work):
    code, res = run(work, "--to", "t.brandt@brandt-moebel.example; info@brandt-moebel.example",
                    "--bcc", "ablage@kontor-sommer.example", "--subject", "Re: Anfrage Büroeinrichtung",
                    "--body", "Danke.", "--from", "Mara Sommer <mara.sommer@kontor-sommer.example>",
                    "--in-reply-to", "anfrage-3@brandt-moebel.example",
                    "--references", "<anfrage-1@brandt-moebel.example> <anfrage-3@brandt-moebel.example>",
                    "--out", "antwort.eml")
    assert code == 0, res
    assert res["to"] == ["t.brandt@brandt-moebel.example", "info@brandt-moebel.example"]
    assert res["bcc"] == ["ablage@kontor-sommer.example"]
    msg = parse(work / "antwort.eml")
    assert msg["In-Reply-To"] == "<anfrage-3@brandt-moebel.example>"
    assert "<anfrage-1@brandt-moebel.example>" in msg["References"]
    assert msg["From"] == "Mara Sommer <mara.sommer@kontor-sommer.example>"
    assert msg["Bcc"] == "ablage@kontor-sommer.example"
    assert list(msg.iter_attachments()) == []


def test_body_file_is_removed_only_on_request_and_only_after_success(work):
    _, res = run(work, "--to", "t.brandt@brandt-moebel.example", "--subject", "A", "--body-file", "text.txt",
                 "--out", "a.eml")
    assert res["ok"] and (work / "text.txt").exists()
    code, res = run(work, "--to", "t.brandt@brandt-moebel.example", "--subject", "A", "--body-file", "text.txt",
                    "--attach", "fehlt.pdf", "--remove-body-file", "--out", "b.eml")
    assert code == 1 and (work / "text.txt").exists()  # Fehler: Text bleibt
    _, res = run(work, "--to", "t.brandt@brandt-moebel.example", "--subject", "A", "--body-file", "text.txt",
                 "--remove-body-file", "--out", "b.eml")
    assert res["ok"] and not (work / "text.txt").exists()
    assert "anbei unser Angebot" in parse(work / "b.eml").get_body(preferencelist=("plain",)).get_content()
    code, res = run(work, "--to", "t.brandt@brandt-moebel.example", "--subject", "A", "--body", "B",
                    "--remove-body-file", "--out", "c.eml")
    assert code == 1 and "--body-file" in res["error"]


def test_existing_file_is_not_overwritten(work):
    (work / "a.eml").write_text("alt", encoding="utf-8")
    _, res = run(work, "--to", "t.brandt@brandt-moebel.example", "--subject", "A", "--body", "B", "--out", "a.eml")
    assert res["file"] == "a-2.eml"
    assert (work / "a.eml").read_text(encoding="utf-8") == "alt"


@pytest.mark.parametrize("args, fehler", [
    (["--attach", "fehlt.pdf"], "not found"),
    (["--attach", "../draussen.pdf"], "outside the working folder"),
    (["--out", "../draussen.eml"], "outside the working folder"),
    (["--out", "entwurf.txt"], ".eml"),
    (["--to", "kein-adresse"], "address"),
])
def test_refusals(work, args, fehler):
    (work.parent / "draussen.pdf").write_bytes(PDF)
    base = {"--to": "t.brandt@brandt-moebel.example", "--subject": "A", "--body": "B", "--out": "a.eml"}
    base.update(zip(args[::2], args[1::2]))
    code, res = run(work, *[x for kv in base.items() for x in kv])
    assert code == 1 and res["ok"] is False and fehler in res["error"]
    assert not list(work.rglob("*.eml")) and not (work.parent / "draussen.eml").exists()


def test_body_file_outside_is_refused(work):
    (work.parent / "geheim.txt").write_text("x", encoding="utf-8")
    code, res = run(work, "--to", "t.brandt@brandt-moebel.example", "--subject", "A",
                    "--body-file", "../geheim.txt", "--out", "a.eml")
    assert code == 1 and "outside the working folder" in res["error"]


def test_script_only_uses_the_standard_library():
    """Läuft ohne Installation, mit `uv run` oder `python3`."""
    head = SCRIPT.read_text(encoding="utf-8")
    assert "dependencies = []" in head
    assert ed.main is not None


# --- Befunde aus dem Review (qnb.5) ----------------------------------------------------------


def test_unexpected_errors_are_json_too(work):
    """Auch ein unerwarteter Fehler kommt als JSON, damit der Skill ihn in einem Satz nennen kann."""
    (work / "latin1.txt").write_bytes("Grüße".encode("latin-1"))
    code, res = run(work, "--to", "t.brandt@brandt-moebel.example", "--subject", "A", "--body-file", "latin1.txt",
                    "--out", "a.eml")
    assert code == 1 and res["ok"] is False and res["error"]
    code, res = run(work, "--to", "t.brandt@brandt-moebel.example", "--subject", "A\nB", "--body", "x", "--out", "b.eml")
    assert code == 1 and res["ok"] is False
    assert not list(work.glob("*.eml"))


def test_body_file_that_is_also_attached_survives_until_the_answer(work):
    code, res = run(work, "--to", "t.brandt@brandt-moebel.example", "--subject", "A", "--body-file", "text.txt",
                    "--remove-body-file", "--attach", "text.txt", "--out", "a.eml")
    assert code == 0 and res["attachments"][0]["name"] == "text.txt"
    assert len(list(work.glob("*.eml"))) == 1


@pytest.mark.parametrize("raw, want", [
    ("Müller, Hans <h.mueller@x.example>", [("Müller, Hans", "h.mueller@x.example")]),
    ("a@x.example, Müller, Hans <h.mueller@x.example>; b@y.example",
     [("", "a@x.example"), ("Müller, Hans", "h.mueller@x.example"), ("", "b@y.example")]),
    ('"Wolff; Jana" <jana.wolff@kontor-sommer.example>, Brandt <t.brandt@brandt-moebel.example>',
     [("Wolff; Jana", "jana.wolff@kontor-sommer.example"), ("Brandt", "t.brandt@brandt-moebel.example")]),
    ("t.brandt@brandt-moebel.example;jana.wolff@kontor-sommer.example",
     [("", "t.brandt@brandt-moebel.example"), ("", "jana.wolff@kontor-sommer.example")]),
])
def test_outlook_style_names_with_comma(raw, want):
    assert ed.addresses(raw, "--to") == want


def test_name_with_comma_lands_in_the_head_line(work):
    _, res = run(work, "--to", "Müller, Hans <h.mueller@x.example>", "--subject", "A", "--body", "x", "--out", "a.eml")
    assert res["ok"] and res["to"] == ["h.mueller@x.example"]
    assert parse(work / "a.eml")["To"].addresses[0].display_name == "Müller, Hans"
