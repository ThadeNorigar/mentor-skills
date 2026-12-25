"""Datumsfeste Läufe: Ausgangsordner wandern mit dem Lauftag, Testfälle rechnen relativ zu ihm.

Die Skills rechnen mit dem heutigen Tag (Lücke seit dem letzten Check-in, 28-Tage-Fenster,
Umfrage-Abstand). Feste Daten im Ausgangsordner ließen die Fälle darum mit jedem Tag kippen.
Darum (Bead mentor-skills-h9m.15):

- Ein Ordner mit Datumsangaben trägt die Datei `.bezugstag` (JJJJ-MM-TT): der Tag, für den seine
  Daten gedacht sind. Beim Kopieren verschiebt `copy_shifted` jedes Datum in Datei- und Ordnernamen und
  Text um den Abstand Bezugstag bis heute.
- Testfälle nennen Tage nur als Platzhalter `{heute}`, `{heute-31}`, `{heute-8:%-d.%-m.%Y}`
  (strftime-Format, Voreinstellung JJJJ-MM-TT). Braucht ein Fall einen Wochentag (Termin in
  einer .ics), nimmt `{heute+35@fr}` den ersten Freitag ab heute+35 (mo di mi do fr sa so).
  `expand` setzt sie für den Lauftag ein.
- Verschoben wird tagesgenau, Wochentage im Ordner wandern darum mit. Die Skills rechnen mit
  Tagesabständen; Wochentage kommen nur aus Nutzereingaben, also aus den Platzhaltern.
- „Heute“ ist der echte Tag, im Selbsttest vorstellbar über die Umgebungsvariable LAUF_HEUTE.
- Claude Code nimmt sein Datum aus der Uhr des Prozesses. `zeitzone` wählt je Prozess eine feste
  Zone, in der beim Start früh am Lauftag ist: Ein Lauf über Mitternacht sieht so bis zum Ende den
  Lauftag (Bead mentor-skills-h9m.21).
"""

from __future__ import annotations

import datetime as dt
import os
import re
import shutil
from pathlib import Path

BEZUGSTAG = ".bezugstag"
MONTHS = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
          "November", "Dezember")
# Ein Tag in Text oder Dateiname. Dieselben Formen verschiebt shift_text und verbietet scripts/check.py
# in Testfällen: JJJJ-MM-TT, JJJJMMTT (.ics), T.M.JJJJ, T.M., „8. Januar“ und „8. Januar 2027“.
DATE = re.compile(r"""(?<![\d.])(?:
    (?P<iy>\d{4})-(?P<im>\d\d)-(?P<id>\d\d)(?!\d)
  | (?P<cy>20\d\d)(?P<cm>[01]\d)(?P<cd>[0-3]\d)(?!\d)
  | (?P<gd>\d{1,2})\.(?P<gm>\d{1,2})\.(?P<gy>\d{4})?(?!\d)
  | (?P<wd>\d{1,2})\.\ (?P<wm>""" + "|".join(MONTHS) + r""")(?:\ (?P<wy>\d{4}))?(?!\d)
)""", re.X)
# Kopfzeile Date einer Mail (RFC 5322), etwa „Mon, 14 Dec 2026 09:12:00 +0100“, im Test-Postfach der
# Mail-Attrappe (mentor-skills-qnb.2). Der Wochentag wird neu berechnet.
MAIL_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MAIL_DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
MAIL_DATE = re.compile(r"(?<!\w)(?:(?P<wd>" + "|".join(MAIL_DAYS) + r"), )?(?P<d>\d{1,2}) (?P<m>" + "|".join(MAIL_MONTHS)
                       + r") (?P<y>\d{4})(?= \d\d:\d\d)")
# Nur ein Monat, etwa im Glob history/2026-12-*: kippt am Monatsende ebenso.
MONTH = re.compile(r"(?<![\d.])\d{4}-[01]\d(?!\d)")
PLACEHOLDER = re.compile(r"\{heute(?:([+-]\d+))?(?:@(mo|di|mi|do|fr|sa|so))?(?::([^{}]+))?\}")
WEEKDAYS = ("mo", "di", "mi", "do", "fr", "sa", "so")


def heute() -> dt.date:
    """Der Lauftag: LAUF_HEUTE (JJJJ-MM-TT), sonst der echte Tag."""
    value = os.environ.get("LAUF_HEUTE")
    return dt.date.fromisoformat(value) if value else dt.date.today()


def zeitzone(today: dt.date, jetzt: dt.datetime, dauer: dt.timedelta) -> str:
    """IANA-Zone (Etc/GMT±h), in der von `jetzt` bis `jetzt + dauer` der Lauftag gilt.

    Gewählt wird die Zone, in der es am frühesten am Lauftag ist. Etc/GMT reicht von UTC-12 bis
    UTC+14; reicht keine Zone für die ganze Dauer, bricht der Lauf ab. Claude Code (Bun) liest
    nur IANA-Namen, keine POSIX-Angaben wie „XXX-10“.
    """
    utc = jetzt.astimezone(dt.timezone.utc)
    passend = [h for h in range(-12, 15)
               if (utc + dt.timedelta(hours=h)).date() == today == (utc + dauer + dt.timedelta(hours=h)).date()]
    if not passend:
        raise SystemExit(f"Lauftag {today} gilt ab {utc:%Y-%m-%d %H:%M} UTC in keiner Zeitzone mehr "
                         f"für {dauer}: Lauf neu starten")
    h = min(passend)
    return "Etc/GMT" if h == 0 else f"Etc/GMT{-h:+d}"  # Etc/GMT kehrt das Vorzeichen um


def _date(y: int, m: int, d: int) -> dt.date | None:
    try:
        return dt.date(y, m, d)
    except ValueError:
        return None


def _pad(original: str, value: int) -> str:
    return f"{value:02d}" if original.startswith("0") else str(value)


def _nearest(base: dt.date, month: int, day: int) -> dt.date | None:
    options = [x for y in (base.year - 1, base.year, base.year + 1) if (x := _date(y, month, day))]
    return min(options, key=lambda x: abs(x - base)) if options else None


def shift_text(text: str, days: int, ref: dt.date) -> str:
    """Verschiebt jedes Datum im Text (Formen siehe DATE) um `days` Tage.

    Ohne Jahr gilt das Jahr, das dem Tag `ref` (Bezugstag des Ordners) am nächsten liegt.
    Die Form bleibt: führende Nullen nur, wo sie standen. Ungültige Tage bleiben unberührt.
    Grenze: Eine Versionsnummer wie „3.12.“ sieht aus wie ein Tag und wandert mit.
    Dazu die Kopfzeile Date einer Mail (MAIL_DATE), mit neu berechnetem Wochentag.
    """
    if days == 0:
        return text
    delta = dt.timedelta(days=days)

    def one(m: re.Match) -> str:
        g = m.groupdict()
        if g["iy"]:
            d = _date(int(g["iy"]), int(g["im"]), int(g["id"]))
            return (d + delta).isoformat() if d else m.group(0)
        if g["cy"]:
            d = _date(int(g["cy"]), int(g["cm"]), int(g["cd"]))
            return (d + delta).strftime("%Y%m%d") if d else m.group(0)
        if g["gd"]:
            day, month, year = g["gd"], g["gm"], g["gy"]
            d = _date(int(year), int(month), int(day)) if year else _nearest(ref, int(month), int(day))
            if not d:
                return m.group(0)
            n = d + delta
            return f"{_pad(day, n.day)}.{_pad(month, n.month)}." + (str(n.year) if year else "")
        day, month, year = g["wd"], MONTHS.index(g["wm"]) + 1, g["wy"]
        d = _date(int(year), month, int(day)) if year else _nearest(ref, month, int(day))
        if not d:
            return m.group(0)
        n = d + delta
        return f"{_pad(day, n.day)}. {MONTHS[n.month - 1]}" + (f" {n.year}" if year else "")

    def mail(m: re.Match) -> str:
        d = _date(int(m["y"]), MAIL_MONTHS.index(m["m"]) + 1, int(m["d"]))
        if not d:
            return m.group(0)
        n = d + delta
        return (f"{MAIL_DAYS[n.weekday()]}, " if m["wd"] else "") + f"{n.day} {MAIL_MONTHS[n.month - 1]} {n.year}"

    return DATE.sub(one, MAIL_DATE.sub(mail, text))


# Eine Zeile eines base64-kodierten Mailteils: bleibt beim Verschieben unberührt.
BASE64_LINE = re.compile(r"^[A-Za-z0-9+/]{16,}={0,2}\r?\n?$")


def shift_eml(text: str, days: int, ref: dt.date) -> str:
    """shift_text für eine .eml-Datei, Zeile für Zeile, ohne base64-Zeilen (Anhänge bleiben heil)."""
    return "".join(line if BASE64_LINE.match(line) else shift_text(line, days, ref)
                   for line in text.splitlines(keepends=True))


def expand(obj, today: dt.date):
    """Setzt {heute±n[@wochentag][:format]} in Strings, Listen und Dicts für den Lauftag ein."""
    if isinstance(obj, str):
        def one(m: re.Match) -> str:
            d = today + dt.timedelta(days=int(m.group(1) or 0))
            if m.group(2):  # erster solcher Wochentag ab d
                d += dt.timedelta(days=(WEEKDAYS.index(m.group(2)) - d.weekday()) % 7)
            return d.strftime(m.group(3)) if m.group(3) else d.isoformat()
        return PLACEHOLDER.sub(one, obj)
    if isinstance(obj, list):
        return [expand(x, today) for x in obj]
    if isinstance(obj, dict):
        return {k: expand(v, today) for k, v in obj.items()}
    return obj


def bezugstag(folder: Path) -> dt.date | None:
    f = Path(folder) / BEZUGSTAG
    return dt.date.fromisoformat(f.read_text(encoding="utf-8").strip()) if f.is_file() else None


def copy_shifted(src: Path, dst: Path, today: dt.date) -> None:
    """Kopiert einen Ordner (Verweise aufgelöst) nach dst, Daten um Bezugstag→heute verschoben.

    Ohne `.bezugstag` wird nichts verschoben. `.bezugstag` und `.gitkeep` kommen nicht mit.
    """
    ref = bezugstag(src)
    days = (today - ref).days if ref else 0

    def copy(s: str, d: str) -> None:
        target = Path(d)
        target = target.with_name(shift_text(target.name, days, ref))
        try:
            with open(s, encoding="utf-8", newline="") as f:  # Zeilenenden bleiben, wie sie sind
                text = f.read()
        except UnicodeDecodeError:
            text = None
        shift = shift_eml if s.endswith(".eml") else shift_text
        shifted = shift(text, days, ref) if text is not None else None
        if shifted is None or shifted == text:
            shutil.copy2(s, target)
            return
        with open(target, "w", encoding="utf-8", newline="") as f:
            f.write(shifted)
        shutil.copystat(s, target)

    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".gitkeep", BEZUGSTAG), copy_function=copy,
                    dirs_exist_ok=True)
    # Ordnernamen wandern mit (Vorgänge des Backoffice heißen <datum>-<kunde>-<kurz>, 83b.7). Nur Ordner aus src,
    # von unten nach oben, damit ein umbenannter Elternordner die Pfade darunter nicht ungültig macht.
    for folder in sorted((p for p in Path(src).rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        name = shift_text(folder.name, days, ref)
        if name != folder.name:
            target = Path(dst) / folder.relative_to(src)
            target.rename(target.with_name(name))
