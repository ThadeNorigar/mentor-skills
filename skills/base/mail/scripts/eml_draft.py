#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Write a mail as an .eml draft with `X-Unsent: 1`, for the mail skill. Output is always JSON.

Run from the working folder: `uv run '<mail skill folder>/scripts/eml_draft.py' --to '<addresses>'
--subject '<text>' --body-file '<file>' --attach '<file>' --out '<file.eml>'`, every value in single
quotes so `;` and spaces reach the script (`python3` instead of `uv run` works too; standard
library only). Mail programs such as Outlook open such a file as a
new, unsent mail: the user checks it there and presses Send. The script reads attachments from
disk itself, so no file content passes through the model. Attachments, the body file and the
output lie inside the working folder; an existing file is never overwritten. With
`--remove-body-file` the text file goes once the .eml holds it.
"""

from __future__ import annotations

import argparse
import email.policy
import email.utils
import json
import mimetypes
import re
import sys
from email.message import EmailMessage
from pathlib import Path


class Fail(Exception):
    """An error for the user: JSON `{"ok": false, "error": …}`, exit code 1."""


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


ADDRESS = re.compile(r"[^@\s<>,;\"]+@[^@\s<>,;\"]+\.[^@\s<>,;\"]+")
NAMED = re.compile(r'(?:"([^"]*)"|([^<>"]*?))\s*<([^<>]*)>')


def addresses(raw: str | None, what: str) -> list[tuple[str, str]]:
    """`a@x.example; Name <b@y.example>` as (name, address) pairs, in order. `;` and `,` both separate,
    except inside quotes and in a name before `<…>`: Outlook writes "Müller, Hans <h@x.example>"."""
    text, out, pos = str(raw or ""), [], 0

    def bare(chunk: str) -> None:
        for part in re.split(r"[;,]", chunk):
            part = part.strip()
            if not part:
                continue
            if not ADDRESS.fullmatch(part):
                raise Fail(f"{what}: '{part}' is no mail address")
            out.append(("", part))

    for m in NAMED.finditer(text):
        quoted, plain, addr = m.groups()
        bare(text[pos:m.start()])
        name = quoted if quoted is not None else plain
        if quoted is None:  # bare addresses before the name: "a@x.example, Müller, Hans <h@…>"
            parts = re.split(r"[;,]", name)
            lead = [p for p in parts if "@" in p]
            bare(",".join(lead))
            name = ",".join(p for p in parts if "@" not in p)
        addr = addr.strip()
        if not ADDRESS.fullmatch(addr):
            raise Fail(f"{what}: '{addr or name.strip()}' is no mail address")
        out.append((name.strip().strip(",;").strip(), addr))
        pos = m.end()
    bare(text[pos:])
    return out


def free_name(path: Path) -> Path:
    """The path itself, or `<stem>-2.eml`, `-3`, … if it exists."""
    n, out = 1, path
    while out.exists():
        n += 1
        out = path.with_name(f"{path.stem}-{n}{path.suffix}")
    return out


def build(args: argparse.Namespace, root: Path) -> dict:
    to = addresses(args.to, "--to")
    if not to:
        raise Fail("--to needs at least one address")
    cc, bcc = addresses(args.cc, "--cc"), addresses(args.bcc, "--bcc")
    if args.remove_body_file and not args.body_file:
        raise Fail("--remove-body-file needs --body-file")
    body = None
    if args.body_file:
        body = inside(root, args.body_file, "body file")
        if not body.is_file():
            raise Fail(f"body file '{args.body_file}' not found")
        text = body.read_text(encoding="utf-8")
    else:
        text = args.body or ""
    out = inside(root, args.out, "output")
    if out.suffix.lower() != ".eml":
        raise Fail(f"output '{args.out}' must end in .eml")
    files = []
    for raw in args.attach or []:
        path = inside(root, raw, "attachment")
        if not path.is_file():
            raise Fail(f"attachment '{raw}' not found")
        files.append(path)

    msg = EmailMessage(policy=email.policy.SMTP)
    msg["X-Unsent"] = "1"  # opens as a new mail to send, not as a received one
    if args.sender:
        msg["From"] = ", ".join(email.utils.formataddr(p) for p in addresses(args.sender, "--from"))
    msg["To"] = ", ".join(email.utils.formataddr(p) for p in to)
    if cc:
        msg["Cc"] = ", ".join(email.utils.formataddr(p) for p in cc)
    if bcc:
        msg["Bcc"] = ", ".join(email.utils.formataddr(p) for p in bcc)
    msg["Subject"] = args.subject or ""
    if args.in_reply_to:
        msg["In-Reply-To"] = "<" + args.in_reply_to.strip().strip("<>") + ">"
    if args.references:
        msg["References"] = args.references.strip()
    msg.set_content(text)
    for path in files:
        kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        main, sub = kind.split("/", 1)
        msg.add_attachment(path.read_bytes(), maintype=main, subtype=sub, filename=path.name)

    data = msg.as_bytes()  # fails here, before any file is written, on a bad head line
    out = free_name(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    result = {"ok": True, "file": out.relative_to(root).as_posix(),
              "to": [a for _, a in to], "cc": [a for _, a in cc], "bcc": [a for _, a in bcc],
              "subject": args.subject or "", "attachments": [{"name": p.name, "size": p.stat().st_size} for p in files]}
    if args.remove_body_file:  # the text now lives in the .eml; only after it was written
        body.unlink()
    return result


class Parser(argparse.ArgumentParser):
    """Usage errors as JSON, not argparse's text on stderr; options only spelled out, so `--subj`
    never half works (glue_values)."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message):
        raise Fail(f"usage: {message}")


# Same function in outlook_com.py; both scripts run on their own, without a shared module.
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


def parser() -> argparse.ArgumentParser:
    ap = Parser(description=__doc__.split("\n")[0])
    ap.add_argument("--to", required=True, help="addresses, separated by ; or ,")
    ap.add_argument("--cc")
    ap.add_argument("--bcc")
    ap.add_argument("--from", dest="sender", help="the user's own address, if known")
    ap.add_argument("--subject", required=True)
    body = ap.add_mutually_exclusive_group(required=True)
    body.add_argument("--body", help="short text")
    body.add_argument("--body-file", help="UTF-8 text file with the mail text")
    ap.add_argument("--remove-body-file", action="store_true", help="remove the body file once the .eml is written")
    ap.add_argument("--attach", action="append", help="a file to attach; once per file")
    ap.add_argument("--in-reply-to", help="Message-ID of the mail answered")
    ap.add_argument("--references", help="References of the mail answered, plus its Message-ID")
    ap.add_argument("--out", required=True, help="the .eml file to write")
    return ap


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):  # Windows consoles default to a code page, JSON is UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
    root = (root or Path.cwd()).resolve()
    argv = sys.argv[1:] if argv is None else argv
    try:
        ap = parser()
        result = build(ap.parse_args(glue_values(ap, argv)), root)
    except Fail as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
        return 1
    except Exception as e:  # noqa: BLE001 - every answer is JSON, also an unexpected one
        print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
