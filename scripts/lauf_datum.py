"""Datumsfeste Läufe: Ausgangsordner wandern mit dem Lauftag, Testfälle rechnen relativ zu ihm.

Die Skills rechnen mit dem heutigen Tag (Lücke seit dem letzten Check-in, 28-Tage-Fenster,
Umfrage-Abstand). Feste Daten im Ausgangsordner ließen die Fälle darum mit jedem Tag kippen.
Darum (Bead mentor-skills-h9m.15):

- Ein Ordner mit Datumsangaben trägt die Datei `.bezugstag` (JJJJ-MM-TT): der Tag, für den seine
  Daten gedacht sind. Beim Kopieren verschiebt `copy_shifted` jedes Datum in Dateinamen und
  Text um den Abstand Bezugstag bis heute.
- Testfälle nennen Tage nur als Platzhalter `{heute}`, `{heute-31}`, `{heute-8:%-d.%-m.%Y}`
  (strftime-Format, Voreinstellung JJJJ-MM-TT). Braucht ein Fall einen Wochentag (Termin in
  einer .ics), nimmt `{heute+35@fr}` den ersten Freitag ab heute+35 (mo di mi do fr sa so).
  `expand` setzt sie für den Lauftag ein.
- Verschoben wird tagesgenau, Wochentage im Ordner wandern darum mit. Die Skills rechnen mit
  Tagesabständen; Wochentage kommen nur aus Nutzereingaben, also aus den Platzhaltern.
- „Heute“ ist der echte Tag, im Selbsttest vorstellbar über die Umgebungsvariable LAUF_HEUTE.
"""

from __future__ import annotations

import datetime as dt
import os
import re
import shutil
from pathlib import Path

BEZUGSTAG = ".bezugstag"
ISO = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
GERMAN = re.compile(r"(?<![\d.])(\d{1,2})\.(\d{1,2})\.(\d{4})?(?![\d])")
PLACEHOLDER = re.compile(r"\{heute(?:([+-]\d+))?(?:@(mo|di|mi|do|fr|sa|so))?(?::([^{}]+))?\}")
WEEKDAYS = ("mo", "di", "mi", "do", "fr", "sa", "so")


def heute() -> dt.date:
    """Der Lauftag: LAUF_HEUTE (JJJJ-MM-TT), sonst der echte Tag."""
    value = os.environ.get("LAUF_HEUTE")
    return dt.date.fromisoformat(value) if value else dt.date.today()


def _date(y: int, m: int, d: int) -> dt.date | None:
    try:
        return dt.date(y, m, d)
    except ValueError:
        return None


def _pad(original: str, value: int) -> str:
    return f"{value:02d}" if original.startswith("0") else str(value)


def shift_text(text: str, days: int, ref: dt.date | None = None) -> str:
    """Verschiebt jedes Datum im Text um `days` Tage: JJJJ-MM-TT, T.M.JJJJ und T.M. (ohne Jahr).

    Ohne Jahr gilt das Jahr, das dem Tag `ref` am nächsten liegt (Voreinstellung heute).
    Die Form bleibt: führende Nullen nur, wo sie standen. Ungültige Tage bleiben unberührt.
    """
    if days == 0:
        return text
    delta = dt.timedelta(days=days)

    def iso(m: re.Match) -> str:
        d = _date(*map(int, m.groups()))
        return (d + delta).isoformat() if d else m.group(0)

    def german(m: re.Match) -> str:
        day, month, year = m.groups()
        if year:
            d = _date(int(year), int(month), int(day))
        else:
            base = ref or heute()
            options = [x for y in (base.year - 1, base.year, base.year + 1) if (x := _date(y, int(month), int(day)))]
            d = min(options, key=lambda x: abs(x - base)) if options else None
        if not d:
            return m.group(0)
        n = d + delta
        return f"{_pad(day, n.day)}.{_pad(month, n.month)}." + (str(n.year) if year else "")

    return GERMAN.sub(german, ISO.sub(iso, text))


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
            text = Path(s).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            shutil.copy2(s, target)
            return
        target.write_text(shift_text(text, days, ref), encoding="utf-8")
        shutil.copystat(s, target)

    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".gitkeep", BEZUGSTAG), copy_function=copy,
                    dirs_exist_ok=True)
