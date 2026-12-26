"""Einen neuen Vorgang anlegen wie der Skill: Werte mit Write in backoffice/vorgang-eingabe.json, dann
`vorgang.py create` ohne Werte auf der Befehlszeile (mentor-skills-83b.17)."""

import io
import json
from contextlib import redirect_stdout
from pathlib import Path


def anlegen(vg, work: Path, datum: str | None = None, **werte) -> dict:
    datei = Path(work) / "backoffice/vorgang-eingabe.json"
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_text(json.dumps(werte, ensure_ascii=False), encoding="utf-8")
    out = io.StringIO()
    with redirect_stdout(out):
        code = vg.main(["--root", str(work), "create", *(["--datum", datum] if datum else [])])
    data = json.loads(out.getvalue())
    assert code == 0, data
    return data
