"""Die Backoffice-Skripte schreiben UTF-8, auch wenn die Konsole cp1252 erwartet (mentor-skills-o0v).

Unter Windows ist die Ausgabe eines Python-Skripts oft cp1252. Ein Zeichen außerhalb davon (etwa „Ł“ in
einem Firmen- oder Ortsnamen) brach dort mit UnicodeEncodeError ab. Die Tests stellen das mit
PYTHONIOENCODING=cp1252 nach. Firmen und Orte sind erfunden.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKRIPTE = ("angebot", "einrichtung", "mailtext", "vertrag", "vorgang", "zeiterfassung")


def lauf(skript: str, *args: str, cwd: Path) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    return subprocess.run([sys.executable, str(ROOT / "backoffice" / f"{skript}.py"), *args],
                          cwd=cwd, env=env, capture_output=True, timeout=60)


@pytest.mark.parametrize("skript", SKRIPTE)
def test_fehlermeldung_mit_sonderzeichen_kommt_als_utf8_json(skript, tmp_path):
    """Fehlerfall: ein unbekannter Befehl mit „Ł“ kommt als JSON an, nicht als Absturz."""
    p = lauf(skript, "Łódź", cwd=tmp_path)
    assert b"UnicodeEncodeError" not in p.stderr, p.stderr.decode("utf-8", "replace")
    data = json.loads(p.stdout.decode("utf-8"))
    assert data["ok"] is False
    assert "Łódź" in data["error"]


def test_pruefen_mit_sonderzeichen_im_firmennamen_laeuft_unter_cp1252(tmp_path):
    """Normalfall: eine eingerichtete Firma mit „Ł“ im Namen wird geprüft und ausgegeben."""
    assert lauf("einrichtung", "beispiel", cwd=tmp_path).returncode == 0
    datei = tmp_path / "backoffice/einstellungen/einstellungen.md"
    text = datei.read_text(encoding="utf-8")
    datei.write_text(re.sub(r"(?m)^firma:.*$", "firma: Łąka Beratung", text, count=1), encoding="utf-8")
    p = lauf("einrichtung", "pruefen", cwd=tmp_path)
    assert p.returncode == 0, p.stderr.decode("utf-8", "replace")
    assert json.loads(p.stdout.decode("utf-8"))["einstellungen"]["firma"]["name"] == "Łąka Beratung"
