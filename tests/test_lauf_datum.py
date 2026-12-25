"""Selbsttest: Ausgangsordner und Testfälle sind datumsfest (Bead mentor-skills-h9m.15).

Ein Lauf an einem anderen Tag muss dasselbe prüfen wie heute: Die Daten im Ordner wandern mit
dem Lauftag, die Erwartungen stehen relativ zum Lauftag ({heute-31}).
"""

import datetime as dt
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import lauf  # noqa: E402
import lauf_datum as ld  # noqa: E402
import lauf_pruefung as lp  # noqa: E402

D = dt.date
REF = D(2026, 12, 1)  # Bezugstag für Daten ohne Jahr


# --- Text verschieben ------------------------------------------------------------------------


def test_shift_iso_dates_in_text_and_file_names():
    text = "date: 2026-11-25\nprofile: 2026-11-01-profile.md\nreview_dates: [2027-02-02]"
    assert ld.shift_text(text, 10, REF) == "date: 2026-12-05\nprofile: 2026-11-11-profile.md\nreview_dates: [2027-02-12]"


def test_shift_german_dates_keeps_their_form():
    assert ld.shift_text("Teamrunde 25.11.2026, Frist 5.12., Messe 24.11., Start 01.09.", 7, REF) == \
        "Teamrunde 2.12.2026, Frist 12.12., Messe 1.12., Start 08.09."


def test_german_date_without_year_crosses_new_year():
    assert ld.shift_text("bis 28.12.", 10, REF) == "bis 7.1."


def test_shift_ics_dates():
    assert ld.shift_text("DTSTART:20261202T100000\nUNTIL=20270224T235959", 7, REF) == \
        "DTSTART:20261209T100000\nUNTIL=20270303T235959"


def test_shift_dates_in_words():
    assert ld.shift_text("Vertriebsrunde vom 26. November, Inventur am 8. Januar 2027", 10, REF) == \
        "Vertriebsrunde vom 6. Dezember, Inventur am 18. Januar 2027"


def test_shift_mail_dates_and_their_weekday():
    # .eml-Kopfzeile Date (RFC 5322) im Test-Postfach der Mail-Attrappe (qnb.2): Wochentag wandert mit.
    assert ld.shift_text("Date: Mon, 14 Dec 2026 09:12:00 +0100\n", 7, REF) == "Date: Mon, 21 Dec 2026 09:12:00 +0100\n"
    assert ld.shift_text("Date: Thu, 31 Dec 2026 23:59 +0000", 1, REF) == "Date: Fri, 1 Jan 2027 23:59 +0000"
    assert ld.shift_text("Date: 3 Dec 2026 08:00:00 GMT", 2, REF) == "Date: 5 Dec 2026 08:00:00 GMT"


def test_copy_keeps_bytes_and_line_ends(tmp_path):
    src = tmp_path / "src"
    (src / "h").mkdir(parents=True)
    (src / ".bezugstag").write_text("2026-12-02")
    (src / "h/2026-11-25-a.md").write_bytes(b"date: 2026-11-25\r\nx\r\n")
    (src / "plain.csv").write_bytes(b"a,b\r\n1,2\r\n")
    ld.copy_shifted(src, tmp_path / "dst", D(2026, 12, 9))
    assert (tmp_path / "dst/h/2026-12-02-a.md").read_bytes() == b"date: 2026-12-02\r\nx\r\n"
    assert (tmp_path / "dst/plain.csv").read_bytes() == b"a,b\r\n1,2\r\n"


def test_copy_shifts_folder_names_but_not_folders_already_in_the_target(tmp_path):
    """Vorgänge des Backoffice heißen <datum>-<kunde>-<kurz> (mentor-skills-83b.7): der Ordnername wandert mit,
    auch verschachtelt; ein Ordner einer anderen Schicht im Ziel bleibt, wie er ist."""
    src = tmp_path / "src"
    (src / "v/2026-11-25-amsel/2026-11-30-anhang").mkdir(parents=True)
    (src / ".bezugstag").write_text("2026-12-02")
    (src / "v/2026-11-25-amsel/vorgang.md").write_text("angelegt: 2026-11-25\n")
    (src / "v/2026-11-25-amsel/2026-11-30-anhang/x.txt").write_text("x")
    dst = tmp_path / "dst"
    (dst / "v/2026-10-01-fremd").mkdir(parents=True)
    ld.copy_shifted(src, dst, D(2026, 12, 9))
    assert (dst / "v/2026-12-02-amsel/vorgang.md").read_text() == "angelegt: 2026-12-02\n"
    assert (dst / "v/2026-12-02-amsel/2026-12-07-anhang/x.txt").is_file()
    assert not (dst / "v/2026-11-25-amsel").exists()
    assert (dst / "v/2026-10-01-fremd").is_dir()

def test_no_dates_no_change():
    for text in ["Version 1.2.3", "00:05:10 Kim", "Betrag 4719", "1.13. ist kein Tag", "Note 2.5"]:
        assert ld.shift_text(text, 30, REF) == text


def test_shift_by_zero_is_identity():
    text = "date: 2026-11-25, am 24.11."
    assert ld.shift_text(text, 0, REF) == text


# --- Platzhalter in Fällen -------------------------------------------------------------------


def test_expand_placeholders_relative_to_today():
    heute = D(2026, 12, 2)
    assert ld.expand("history/{heute-31}-profile.md", heute) == "history/2026-11-01-profile.md"
    assert ld.expand("DTSTART:{heute+37:%Y%m%d}T0730", heute) == "DTSTART:20270108T0730"
    assert ld.expand("vom {heute-8:%-d.%-m.%Y}", heute) == "vom 24.11.2026"
    assert ld.expand("{heute}", heute) == "2026-12-02"


def test_expand_weekday_finds_first_such_day_on_or_after():
    # 02.12.2026 ist ein Mittwoch; +35 = Mi 06.01.2027, erster Freitag ab dann: 08.01.2027.
    assert ld.expand("{heute+35@fr:%Y%m%d}", D(2026, 12, 2)) == "20270108"
    assert ld.expand("{heute+119@fr:%Y%m%d}", D(2026, 12, 2)) == "20270402"
    assert ld.expand("{heute@mi}", D(2026, 12, 2)) == "2026-12-02"
    # An jedem Lauftag ein Freitag, fünf bis elf Tage nach heute+30.
    for k in range(7):
        today = D(2027, 3, 1) + dt.timedelta(days=k)
        d = D.fromisoformat(ld.expand("{heute+35@fr}", today))
        assert d.weekday() == 4 and 0 <= (d - today).days - 35 <= 6


def test_expand_leaves_regex_quantifiers_alone():
    assert ld.expand(r"@\{{heute+13}\} \d{4}-\d\d", D(2026, 12, 2)) == r"@\{2026-12-15\} \d{4}-\d\d"


def test_expand_walks_lists_and_dicts():
    case = {"script": ["am {heute-1}"], "expect": {"files": [{"glob": "h/{heute}.md", "count": 1}]}}
    assert ld.expand(case, D(2026, 12, 2)) == \
        {"script": ["am 2026-12-01"], "expect": {"files": [{"glob": "h/2026-12-02.md", "count": 1}]}}


def test_today_comes_from_environment(monkeypatch):
    monkeypatch.setenv("LAUF_HEUTE", "2027-03-01")
    assert ld.heute() == D(2027, 3, 1)
    monkeypatch.delenv("LAUF_HEUTE")
    assert ld.heute() == D.today()


# --- Ausgangsordner kopieren -----------------------------------------------------------------

STARTS = sorted(p.name for p in (ROOT / "tests/fixtures/start").iterdir() if p.is_dir())
# Zusatzordner ohne Bezug zum heutigen Tag (arbeit: Buchungsdaten für Auswertungen) bleiben, wie sie sind.
ADDS = sorted(p.parent.name for p in (ROOT / "tests/fixtures/add").glob("*/.bezugstag"))
DAYS = [D(2026, 12, 2), D(2026, 12, 20), D(2027, 3, 1), D(2027, 12, 31)]


def _relative(work: Path, today: D) -> dict[str, str]:
    """Ordnerinhalt mit jedem Datum als Abstand zum Lauftag: an jedem Tag gleich, wenn datumsfest."""
    def rel(m: re.Match) -> str:
        return f"<T{(D.fromisoformat(m.group(0)) - today).days:+d}>"

    def rel_de(m: re.Match) -> str:
        d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
        if y:
            return f"<T{(D(int(y), mo, d) - today).days:+d}>"
        near = min((D(today.year + k, mo, d) for k in (-1, 0, 1)), key=lambda x: abs(x - today))
        return f"<T{(near - today).days:+d}~>"

    months = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
              "November", "Dezember"]

    def rel_word(m: re.Match) -> str:
        return rel_de(re.match(r"(\d+)\.(\d+)\.(\d{4})?",
                               f"{m.group(1)}.{months.index(m.group(2)) + 1}.{m.group(3) or ''}"))

    def rel_mail(m: re.Match) -> str:
        """Kopfzeile Date einer .eml (ld.MAIL_DATE): Abstand zum Lauftag, ein Wochentag muss zum Tag passen."""
        d = D(int(m["y"]), ld.MAIL_MONTHS.index(m["m"]) + 1, int(m["d"]))
        wd_ok = not m["wd"] or ld.MAIL_DAYS[d.weekday()] == m["wd"]
        return f"<T{(d - today).days:+d}{'' if wd_ok else '!Wochentag'}>"

    def norm(text: str) -> str:
        text = ld.MAIL_DATE.sub(rel_mail, text)
        text = re.sub(r"\d{4}-\d\d-\d\d", rel, text)
        text = re.sub(r"\b(\d{1,2})\. (" + "|".join(months) + r")(?: (\d{4}))?", rel_word, text)
        return re.sub(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})?", rel_de, text)

    out = {}
    for p in sorted(work.rglob("*")):
        if p.is_file() and ".git" not in p.relative_to(work).parts:
            try:
                body = p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                body = "<binär>"
            out[norm(str(p.relative_to(work)))] = norm(body)
    return out


_RUNDIRS: list[Path] = []


@pytest.fixture(autouse=True)
def _cleanup():
    yield
    while _RUNDIRS:
        lauf.remove(_RUNDIRS.pop())


def _prepare(start: str, today: D, add=()) -> Path:
    case = lp.normalize_case({"id": "t", "script": "x", "start": start, "add": list(add)})
    rundir, work = lauf.prepare(case, [], today)
    _RUNDIRS.append(rundir)
    return work


@pytest.mark.parametrize("start", STARTS)
def test_start_folder_is_the_same_on_every_day(start):
    seen = [_relative(_prepare(start, day), day) for day in DAYS]
    assert all(s == seen[0] for s in seen[1:])


@pytest.mark.parametrize("add", ADDS)
def test_add_folder_is_the_same_on_every_day(add):
    seen = [_relative(_prepare("leer", day, [add]), day) for day in DAYS]
    assert all(s == seen[0] for s in seen[1:])


@pytest.mark.parametrize("name", STARTS)
def test_on_reference_day_the_copy_equals_the_folder(name):
    src = ROOT / "tests/fixtures/start" / name
    ref = ld.bezugstag(src) or D(2026, 12, 2)
    work = _prepare(name, ref)
    for f in src.rglob("*"):
        if f.is_file() and f.name not in (".gitkeep", ".bezugstag"):
            assert (work / f.relative_to(src)).read_bytes() == f.read_bytes(), f


def test_dates_move_with_the_run_day():
    work = _prepare("drei-check-ins", D(2027, 3, 1))
    names = sorted(p.name for p in (work / "history").iterdir())
    # Bezugstag 2026-12-02, letzter Check-in sieben Tage davor: am 01.03.2027 also der 22.02.2027.
    assert "2027-02-22-check-in.md" in names
    assert "date: 2027-02-22" in (work / "history/2027-02-22-check-in.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("start", STARTS)
def test_references_in_history_point_to_existing_files(start):
    work = _prepare(start, D(2027, 3, 1))
    for f in (work / "history").glob("*.md") if (work / "history").is_dir() else []:
        for ref in re.findall(r"(?m)^(?:profile|plan|replaces): *(\S+\.md)$", f.read_text(encoding="utf-8")):
            assert (work / "history" / ref).is_file(), f"{f.name} -> {ref}"


# --- Testfälle -------------------------------------------------------------------------------

CASE_FILES = sorted((ROOT / "tests/cases").glob("*.yaml"))
ISO_IN = re.compile(r"\d{4}-\d\d-\d\d")


@pytest.mark.parametrize("path", CASE_FILES, ids=lambda p: p.stem)
def test_case_references_hit_existing_files_on_any_day(path):
    """Ein Glob ohne Stern und ein .md-Feldwert mit Datum meinen eine Datei im Ausgangsordner."""
    for today in (D(2026, 12, 20), D(2027, 7, 1)):
        for case in lp.load_suite(path)["cases"]:
            case = ld.expand(case, today)
            work = _prepare(case["start"], today, case["add"])
            for f in case["expect"].get("files", []):
                # Ein Glob mit dem Lauftag selbst meint eine Datei, die der Lauf erst schreibt.
                exact = "*" not in f["glob"] and ISO_IN.search(f["glob"]) and today.isoformat() not in f["glob"]
                refs = [f["glob"]] if exact else []
                refs += [f"history/{v}" for v in (f.get("fields") or {}).values()
                         if isinstance(v, str) and v.endswith(".md") and ISO_IN.search(v)]
                for ref in refs:
                    assert (work / ref).is_file(), f"{case['id']}: {ref} am {today}"
            for line in case["script"]:
                for ref in re.findall(r"\b[\w/-]*\d{4}-\d\d-\d\d[\w.-]*\.(?:md|vtt|txt)\b", line):
                    assert (work / ref).is_file(), f"{case['id']}: {ref} am {today}"


# --- Lauf über Mitternacht (Bead mentor-skills-h9m.21) ------------------------------------------
# Claude Code nimmt „Today's date“ aus der Uhr seines Prozesses. Die Umgebung des Prozesses legt
# darum den Lauftag fest, nicht die Uhrzeit beim Start.


def _tag_im_prozess(env: dict, jetzt: dt.datetime) -> D:
    from zoneinfo import ZoneInfo
    return jetzt.astimezone(ZoneInfo(env["TZ"])).date()


ZWEI_STUNDEN = dt.timedelta(hours=2)


@pytest.mark.parametrize("jetzt", [
    dt.datetime(2026, 12, 6, 22, 59, tzinfo=dt.timezone.utc),   # kurz vor Mitternacht MEZ
    dt.datetime(2026, 12, 6, 23, 30, tzinfo=dt.timezone.utc),   # Tag in MEZ gewechselt
    dt.datetime(2026, 12, 7, 8, 0, tzinfo=dt.timezone.utc),     # Gesamtlauf über die Nacht
    dt.datetime(2026, 12, 5, 13, 0, tzinfo=dt.timezone.utc),    # Uhr steht vor dem Lauftag
])
def test_claude_sieht_den_lauftag_auch_nach_mitternacht(tmp_path, monkeypatch, jetzt):
    monkeypatch.delenv("LAUF_HEUTE", raising=False)
    env = lauf.claude_env(tmp_path, D(2026, 12, 6), ZWEI_STUNDEN, jetzt)
    assert _tag_im_prozess(env, jetzt) == D(2026, 12, 6)
    # Bis zum spätesten Ende des Prozesses bleibt es der Lauftag.
    assert _tag_im_prozess(env, jetzt + ZWEI_STUNDEN) == D(2026, 12, 6)


@pytest.mark.parametrize("jetzt", [
    dt.datetime(2026, 12, 7, 11, 0, tzinfo=dt.timezone.utc),    # Lauftag nur noch eine Stunde erreichbar
    dt.datetime(2026, 12, 9, 12, 0, tzinfo=dt.timezone.utc),    # Lauftag nirgends mehr heute
])
def test_lauftag_ausser_reichweite_bricht_ab(tmp_path, monkeypatch, jetzt):
    monkeypatch.delenv("LAUF_HEUTE", raising=False)
    with pytest.raises(SystemExit, match="Lauftag"):
        lauf.claude_env(tmp_path, D(2026, 12, 6), ZWEI_STUNDEN, jetzt)


def test_gegenprobe_mit_lauf_heute_laesst_claude_den_echten_tag(tmp_path, monkeypatch):
    """LAUF_HEUTE drei Wochen zurück altert die Ordner; Claude sieht dabei bewusst den echten Tag."""
    monkeypatch.setenv("LAUF_HEUTE", "2026-11-15")
    monkeypatch.setenv("TZ", "Europe/Berlin")
    jetzt = dt.datetime(2026, 12, 6, 12, 0, tzinfo=dt.timezone.utc)
    assert lauf.claude_env(tmp_path, D(2026, 11, 15), ZWEI_STUNDEN, jetzt)["TZ"] == "Europe/Berlin"


def test_prozess_dauer_folgt_aus_den_nutzerzeilen():
    assert lauf.max_dauer(["a", "b", "c"]) == dt.timedelta(seconds=3 * lauf.LINE_TIMEOUT + 60)


def test_nur_eine_stelle_bestimmt_den_lauftag():
    """Das Alte ist weg: Kein Teil des Laufs liest den Tag selbst, alle bekommen ihn von main()."""
    quellen = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "scripts").glob("lauf*.py")}
    tagesquellen = [(n, m.group(0)) for n, t in quellen.items()
                    for m in re.finditer(r"date\.today\(\)|(?<!def )heute\(\)", t)]
    assert sorted(tagesquellen) == [("lauf.py", "heute()"), ("lauf_datum.py", "date.today()")]


def test_mail_date_needs_a_word_boundary():
    assert ld.shift_text("Los 114 Dec 2026 09:00", 7, REF) == "Los 114 Dec 2026 09:00"


@pytest.mark.parametrize("lauf_heute", [None, "2026-11-15"])
def test_claude_schreibt_kein_auto_gedaechtnis(tmp_path, monkeypatch, lauf_heute):
    """Abschottung (qnb.6): Das Auto-Gedächtnis von Claude Code schreibt nach ~/.claude/projects/,
    außerhalb der Kopie. Ein Lauf merkte sich dort „Angebot an Brandt ist raus“."""
    if lauf_heute:
        monkeypatch.setenv("LAUF_HEUTE", lauf_heute)
    else:
        monkeypatch.delenv("LAUF_HEUTE", raising=False)
    jetzt = dt.datetime(2026, 12, 6, 12, 0, tzinfo=dt.timezone.utc)
    env = lauf.claude_env(tmp_path, D(2026, 12, 6), ZWEI_STUNDEN, jetzt)
    assert env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] == "1"
