"""Lauf-Werkzeug mit erfundenem Home-Ordner und gespieltem Agenten (mentor-skills-86z).

Kiro legt seine Anmeldung im Home-Ordner ab, nicht im Arbeitsordner. Ein Fall mit `home: <name>` bekommt
eine Kopie von tests/fixtures/home/<name>/ als HOME, nie den echten. Die Anmeldung von Claude Code selbst
bleibt erreichbar: `.claude` und `.claude.json` zeigen auf die echten. Mit `agent: <name>` sagt der
Lauf dem Modell, in welchem Agenten es läuft (der Lauf ist immer Claude Code).
"""

import datetime as dt
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import lauf  # noqa: E402
import lauf_pruefung as lp  # noqa: E402


def case(**kw):
    return lp.normalize_case({"id": "probe", "script": ["Hallo"], **kw})


def test_fall_nimmt_home_und_agent():
    c = case(home="kiro-enterprise", agent="Kiro")
    assert c["home"] == "kiro-enterprise" and c["agent"] == "Kiro"
    assert case()["home"] is None and case()["agent"] is None


@pytest.mark.parametrize("feld", ["home", "agent"])
def test_fall_lehnt_leere_oder_fremde_werte_ab(feld):
    for wert in ("", ["a"], 3):
        with pytest.raises(ValueError, match=feld):
            case(**{feld: wert})


def test_prepare_home_kopiert_den_ordner_und_verweist_auf_die_echte_anmeldung(tmp_path, monkeypatch):
    quelle = tmp_path / "homes/kiro/.aws/sso/cache"
    quelle.mkdir(parents=True)
    (quelle / "kiro-auth-token.json").write_text('{"authMethod": "IdC"}', encoding="utf-8")
    echt = tmp_path / "echt"
    (echt / ".claude").mkdir(parents=True)
    (echt / ".claude.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(lauf, "HOMES", tmp_path / "homes")
    rundir = tmp_path / "lauf"
    rundir.mkdir()
    home = lauf.prepare_home(case(home="kiro"), rundir, echt)
    assert home == rundir / "home"
    datei = home / ".aws/sso/cache/kiro-auth-token.json"
    assert datei.is_file() and not datei.is_symlink()
    assert (home / ".claude").resolve() == (echt / ".claude").resolve()
    assert (home / ".claude.json").resolve() == (echt / ".claude.json").resolve()
    assert (tmp_path / "homes/kiro/.claude").exists() is False, "die Vorlage bleibt unberührt"


def test_aufraeumen_laesst_die_echte_anmeldung_unberuehrt(tmp_path):
    echt = tmp_path / "echt/.claude"
    echt.mkdir(parents=True)
    (echt / "datei").write_text("x", encoding="utf-8")
    echt.chmod(0o700)
    rundir = tmp_path / "lauf"
    (rundir / "home").mkdir(parents=True)
    (rundir / "home/.claude").symlink_to(echt)
    lauf.remove(rundir)
    assert not rundir.exists()
    assert (echt / "datei").is_file()
    assert echt.stat().st_mode & 0o777 == 0o700, "chmod folgte dem Verweis"


def test_prepare_home_ohne_feld_legt_nichts_an(tmp_path):
    assert lauf.prepare_home(case(), tmp_path, tmp_path / "echt") is None
    assert not (tmp_path / "home").exists()


def test_prepare_home_mit_fehlender_vorlage_bricht_ab(tmp_path, monkeypatch):
    monkeypatch.setattr(lauf, "HOMES", tmp_path / "homes")
    with pytest.raises(SystemExit, match="Home-Ordner fehlt"):
        lauf.prepare_home(case(home="fehlt"), tmp_path, tmp_path / "echt")


def test_home_ordner_zaehlt_nicht_als_fremd(tmp_path):
    (tmp_path / "work").mkdir()
    (tmp_path / "home").mkdir()
    assert lauf.outside_entries(tmp_path) == []


def test_claude_env_setzt_home_nur_mit_ordner(tmp_path, monkeypatch):
    monkeypatch.setenv("LAUF_HEUTE", "1")
    monkeypatch.setenv("HOME", "/echt")
    env = lauf.claude_env(tmp_path / "work", dt.date(2026, 12, 29), dt.timedelta(hours=1))
    assert env["HOME"] == "/echt"
    env = lauf.claude_env(tmp_path / "work", dt.date(2026, 12, 29), dt.timedelta(hours=1), home=tmp_path / "home")
    assert env["HOME"] == env["USERPROFILE"] == str(tmp_path / "home")


def test_claude_cmd_gibt_den_home_ordner_frei_und_nennt_den_agenten(tmp_path):
    cmd = lauf.claude_cmd("m")
    assert "--add-dir" not in cmd and "--append-system-prompt" not in cmd
    home = tmp_path / "home"
    (home / ".aws").mkdir(parents=True)
    (home / ".config").mkdir()
    (home / ".claude").symlink_to(tmp_path)
    (home / ".claude.json").symlink_to(tmp_path / "x")
    cmd = lauf.claude_cmd("m", home=home, agent="Kiro")
    freigegeben = [cmd[i + 1] for i, a in enumerate(cmd) if a == "--add-dir"]
    assert sorted(freigegeben) == [str(home / ".aws"), str(home / ".config")], "nie der Verweis auf ~/.claude"
    text = cmd[cmd.index("--append-system-prompt") + 1]
    assert "Kiro" in text and "Claude Code" in text
