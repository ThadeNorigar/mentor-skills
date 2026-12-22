"""Schema von rules.yaml: laden, prüfen, Wirkung berechnen (ADR 0017).

Jede Regel hat `id`, `titel` und das Pflichtfeld `durchsetzung`:

- `hook`: `aktion` (`sperren` oder `protokollieren`), `pruefung` (Name aus der Bibliothek im
  Hook-Kern), `meldung` (ein Satz: welche Regel greift, was stattdessen geht).
- `sperre`: `sperre` mit `werkzeug` und `muster` (Liste, Form `**/<name>`); wird zur Sperrliste
  der verwalteten Einstellungen. Sperrt immer, trägt kein `aktion`.
- `gateway`: kommt mit der Gateway-Kette (q62.6), bis dahin abgelehnt.
- `regel`: `text` und `warum` (warum keine stärkere Ebene greift).

Die **Wirkung** schreibt niemand von Hand, sie folgt aus den Feldern: sperren auf hook, sperre
oder gateway heißt erzwungen und verlangt `beispiele` mit `gesperrt` und `erlaubt`, die der Compiler
ausführt (hält eines nicht, lehnt er ab); protokollieren
heißt geprüft; regel heißt nur Regel.
"""

from __future__ import annotations

import fnmatch
import re
from pathlib import Path

import yaml

from guardrails.hook import kern

DURCHSETZUNG = ("gateway", "sperre", "hook", "regel")
AKTIONEN = ("sperren", "protokollieren")
ERZWUNGEN, GEPRUEFT, NUR_REGEL = "erzwungen", "geprüft", "nur Regel"
SPERR_WERKZEUGE = ("Read", "Edit", "Write")
MUSTER = re.compile(r"^\*\*/[^/]+$")
ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


class RegelwerkFehler(ValueError):
    def __init__(self, fehler: list[str]):
        super().__init__("; ".join(fehler))
        self.fehler = fehler


def lade(pfad: Path) -> dict:
    daten = yaml.safe_load(Path(pfad).read_text(encoding="utf-8"))
    return daten if isinstance(daten, dict) else {}


def wirkung(regel: dict) -> str:
    if regel.get("durchsetzung") == "regel":
        return NUR_REGEL
    if regel.get("aktion") == "protokollieren":
        return GEPRUEFT
    return ERZWUNGEN


def _leer(wert) -> bool:
    return not isinstance(wert, str) or not wert.strip()


def pruefe(daten: dict) -> list[str]:
    """Alle Fehler eines Regelwerks, leer heißt gültig."""
    if daten.get("version") != 1:
        return ["version: 1 fehlt"]
    regeln = daten.get("regeln")
    if not isinstance(regeln, list) or not regeln:
        return ["regeln: keine Regeln"]
    fehler, gesehen = [], set()
    for nr, regel in enumerate(regeln, 1):
        rid = regel.get("id") if isinstance(regel, dict) else None
        wo = f"Regel {rid or nr}"
        if not isinstance(regel, dict):
            fehler.append(f"{wo}: keine Zuordnung")
            continue
        if not isinstance(rid, str) or not ID.match(rid):
            fehler.append(f"{wo}: id fehlt oder ist nicht klein-mit-bindestrich")
        elif rid in gesehen:
            fehler.append(f"{wo}: id doppelt")
        else:
            gesehen.add(rid)
        if _leer(regel.get("titel")):
            fehler.append(f"{wo}: titel fehlt")
        art = regel.get("durchsetzung")
        if art not in DURCHSETZUNG:
            fehler.append(f"{wo}: durchsetzung fehlt oder unbekannt (erlaubt: {', '.join(DURCHSETZUNG)})")
            continue
        fehler += [f"{wo}: {f}" for f in _pruefe_art(regel, art)]
    return fehler


def _pruefe_art(regel: dict, art: str) -> list[str]:
    fehler = []
    if art == "regel":
        if _leer(regel.get("text")):
            fehler.append("text fehlt")
        if _leer(regel.get("warum")):
            fehler.append("durchsetzung regel ohne warum (ADR 0017: begründen, warum keine stärkere Ebene greift)")
        return fehler
    if art == "gateway":
        return ["durchsetzung gateway kommt mit der Gateway-Kette (q62.6), noch nicht unterstützt"]
    if art == "hook":
        if regel.get("aktion") not in AKTIONEN:
            fehler.append(f"aktion fehlt oder unbekannt (erlaubt: {', '.join(AKTIONEN)})")
        if regel.get("pruefung") not in kern.PRUEFUNGEN:
            fehler.append(f"pruefung fehlt oder unbekannt (bekannt: {', '.join(kern.PRUEFUNGEN)})")
        if _leer(regel.get("meldung")):
            fehler.append("meldung fehlt")
    if art == "sperre":
        if "aktion" in regel:
            fehler.append("sperre sperrt immer und trägt kein aktion")
        sperre = regel.get("sperre")
        if not isinstance(sperre, dict):
            return fehler + ["sperre fehlt oder ist keine Zuordnung mit werkzeug und muster"]
        if sperre.get("werkzeug") not in SPERR_WERKZEUGE:
            fehler.append(f"sperre.werkzeug fehlt oder unbekannt (erlaubt: {', '.join(SPERR_WERKZEUGE)})")
        muster = sperre.get("muster")
        if not isinstance(muster, list) or not muster:
            fehler.append("sperre.muster fehlt")
        else:
            fehler += [f"sperre.muster {m!r}: nur die Form **/<name> wird unterstützt"
                       for m in muster if not isinstance(m, str) or not MUSTER.match(m)]
    if wirkung(regel) == ERZWUNGEN:
        beispiele = regel.get("beispiele")
        beispiele = beispiele if isinstance(beispiele, dict) else {}
        for seite in ("gesperrt", "erlaubt"):
            faelle = beispiele.get(seite)
            if not isinstance(faelle, list) or not faelle:
                fehler.append(f"erzwungen ohne beispiele.{seite} (ADR 0017: Test für Sperre und Durchlassen)")
            elif not fehler:
                fehler += _probe(regel, seite, faelle)
    return fehler


def _probe(regel: dict, seite: str, faelle: list) -> list[str]:
    """Führt die Beispiele einer erzwungenen Regel aus: Ein Beispiel, das nicht hält, macht die
    Wirkung „erzwungen“ unwahr, also lehnt der Compiler ab."""
    fehler = []
    for aufruf in faelle:
        if not isinstance(aufruf, dict) or not isinstance(aufruf.get("werkzeug"), str):
            fehler.append(f"beispiele.{seite}: {aufruf!r} ist kein Aufruf mit werkzeug")
            continue
        if regel["durchsetzung"] == "hook":
            gesperrt = kern.PRUEFUNGEN[regel["pruefung"]]["pruefe"](aufruf)
        else:
            gesperrt = sperre_trifft(regel, aufruf)
        if gesperrt != (seite == "gesperrt"):
            fehler.append(f"beispiele.{seite}: {aufruf!r} hält nicht")
    return fehler


def pruefe_datei(pfad: Path) -> dict:
    """Lädt und prüft; wirft RegelwerkFehler bei ungültigem Regelwerk."""
    try:
        daten = lade(pfad)
    except yaml.YAMLError as fehler:
        raise RegelwerkFehler([f"YAML kaputt: {fehler}"]) from fehler
    fehler = pruefe(daten)
    if fehler:
        raise RegelwerkFehler(fehler)
    return daten


def sperre_trifft(regel: dict, aufruf: dict) -> bool:
    """Bildet die Sperrliste von Claude Code für die Form `**/<name>` nach: gleiches Werkzeug und
    der Dateiname passt in beliebiger Tiefe. Nur für die Beispiele der Regel gedacht."""
    sperre = regel["sperre"]
    if aufruf.get("werkzeug") != sperre["werkzeug"]:
        return False
    name = Path(aufruf.get("pfad") or "").name
    return any(fnmatch.fnmatchcase(name, m[3:]) for m in sperre["muster"])
