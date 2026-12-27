#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Money of the backoffice: read an amount, write it the German way, round commercially (half up).

Standard library only; angebot.py, vertrag.py (through angebot.py) and zeiterfassung.py load it from their own
folder, so a skill that links one of them links this file next to it (mentor-skills-83b.17: before, the quote
rounded half up and the time tracking half to even).
"""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENT = Decimal("0.01")


class Fail(Exception):
    """A number that is none; the callers turn it into their JSON error."""


def zahl(wert, was: str) -> Decimal:
    """A number from an input file: JSON number, or text like `1320`, `1.320,00`, `0,40` or `4.800 €`."""
    if isinstance(wert, bool) or wert is None:
        raise Fail(f"{was}: a number is missing")
    if isinstance(wert, (int, float)):
        d = Decimal(str(wert))
    elif isinstance(wert, str):
        t = wert.strip().replace("€", "").replace(" ", "")
        if "," in t and "." in t:  # the later sign separates the cents: 1.320,00 or 1,320.00
            t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
        elif "," in t:
            t = t.replace(",", ".")
        elif re.fullmatch(r"\d{1,3}(\.\d{3})+", t):  # 1.650 is thousands, not 1,65
            t = t.replace(".", "")
        try:
            d = Decimal(t)
        except InvalidOperation:
            raise Fail(f"{was}: '{wert}' is not a number") from None
    else:
        raise Fail(f"{was}: '{wert}' is not a number")
    if not d.is_finite():
        raise Fail(f"{was}: '{wert}' is not a number")
    return d


def runden(betrag: Decimal) -> Decimal:
    """To the cent, half up, as a merchant rounds: 0,005 € becomes 0,01 €."""
    return betrag.quantize(CENT, rounding=ROUND_HALF_UP)


def euro(betrag: Decimal) -> str:
    """German money format: 1.650,00 €."""
    q = runden(betrag)
    ganz, _, cent = f"{abs(q):.2f}".partition(".")
    ganz = f"{int(ganz):,}".replace(",", ".")
    return f"{'-' if q < 0 else ''}{ganz},{cent} €"
