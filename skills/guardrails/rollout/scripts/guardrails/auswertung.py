"""Auswertung der Protokolle der Leitplanken ohne Inhalt (mentor-skills-q62.12), für audit und /guardrails.

Liest Hook-Protokoll (`regel`, `aktion`, `agent`), Selbsttest-Protokoll (`pruefung`, `rechner`), Regelstand beim
Sitzungsstart (`regelstand`, `rechner`; q62.22) und Gateway-Protokoll (`ereignis`) aus beliebigen *.jsonl und zählt. Personen nur als Zahl, unter WENIGE als
„weniger als 5“ (Entscheidung Adrian, 25.12.2026); kein Login, kein Schlüssel-Alias, kein Rechnername verlässt
dieses Modul. Hook-Einträge mit der Marke `selbsttest` sind Tests, keine Sperren.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from collections import Counter, defaultdict
from pathlib import Path

from guardrails import compiler
from guardrails.gateway.kette import NICHT_EINGETRAGEN

WENIGE = 5
HOOK, SELBSTTEST, GATEWAY, REGELSTAND = "hook", "selbsttest", "gateway", "regelstand"


def personen(namen: set) -> str:
    """Zahl der Personen, unter WENIGE vergröbert: kein Rückschluss auf Einzelne aus dem Bericht."""
    return str(len(namen)) if not namen or len(namen) >= WENIGE else f"weniger als {WENIGE}"


def art(eintrag: dict) -> str | None:
    """Art eines Eintrags an seinen Feldern; None für alles, was keine der drei Arten ist."""
    if not isinstance(eintrag.get("zeit"), str):
        return None
    if "ereignis" in eintrag:
        return GATEWAY
    if "pruefung" in eintrag and isinstance(eintrag.get("rechner"), str):
        return SELBSTTEST
    if isinstance(eintrag.get("regelstand"), str) and isinstance(eintrag.get("rechner"), str):
        return REGELSTAND
    if {"aktion", "agent"} <= eintrag.keys() and isinstance(eintrag.get("regel"), str):
        return HOOK
    return None


def lies(dateien: list[Path], von: dt.date | None, bis: dt.date | None) -> tuple[dict, dict, int]:
    """Einträge je Art, Zahl der Dateien je Art, Zahl unlesbarer Zeilen.

    Gleiche Zeilen in einer Datei sind echte Ereignisse (zwei Sperren in einer Sekunde). Über Dateien hinweg
    zählt eine Zeile so oft wie in der Datei, die sie am häufigsten enthält: Eine spätere Kopie desselben
    Protokolls (oder die eigene Datei dieses Rechners neben ihrer abgelegten Kopie) zählt nichts doppelt.
    Zeilen verschiedener Personen oder Rechner unterscheiden sich in `wer` oder `rechner`."""
    haeufigkeit, quellen, unlesbar = Counter(), defaultdict(int), 0
    for datei in dateien:
        try:
            zeilen = Counter(z.strip() for z in datei.read_text(encoding="utf-8", errors="replace").splitlines()
                             if z.strip())
        except OSError:
            unlesbar += 1
            continue
        arten = set()
        for zeile, anzahl in zeilen.items():
            haeufigkeit[zeile] = max(haeufigkeit[zeile], anzahl)
            arten.add(_sorte(zeile)[0])
        for sorte in arten - {None}:
            quellen[sorte] += 1
    eintraege = defaultdict(list)
    for zeile, anzahl in haeufigkeit.items():
        sorte, eintrag = _sorte(zeile)
        if sorte is None:
            unlesbar += anzahl
            continue
        tag = dt.date.fromisoformat(eintrag["zeit"][:10])
        if not ((von and tag < von) or (bis and tag > bis)):
            eintraege[sorte] += [eintrag] * anzahl
    return eintraege, quellen, unlesbar


def _sorte(zeile: str) -> tuple[str | None, dict | None]:
    try:
        eintrag = json.loads(zeile)
        sorte = art(eintrag) if isinstance(eintrag, dict) else None
        if sorte is not None:
            dt.date.fromisoformat(eintrag["zeit"][:10])
        return sorte, eintrag
    except ValueError:
        return None, None


def hook_teil(eintraege: list[dict]) -> dict:
    """Je Regel: Treffer im Alltag, davon `gefragt` (eine Freigabe ging als Frage an die Person; die Antwort kennt das
    Protokoll nicht), Personen als Zahl, Agenten, Versuche des Selbsttests."""
    je_regel = defaultdict(lambda: {"treffer": 0, "gefragt": 0, "wer": set(), "selbsttest": 0, "aktion": None,
                                    "agenten": set()})
    for e in eintraege:
        r = je_regel[e["regel"]]
        r["aktion"] = r["aktion"] or e["aktion"]
        if e.get("selbsttest"):
            r["selbsttest"] += 1
            continue
        r["treffer"] += 1
        r["gefragt"] += e.get("gefragt") is True
        if e.get("wer"):
            r["wer"].add(e["wer"])
        r["agenten"].add(e.get("agent"))
    return {rid: {"aktion": r["aktion"], "treffer": r["treffer"], "gefragt": r["gefragt"], "personen": personen(r["wer"]),
                  "agenten": sorted(a for a in r["agenten"] if a), "selbsttest": r["selbsttest"]}
            for rid, r in sorted(je_regel.items())}


ERGEBNISSE = ("durchgelassen", "umgeleitet", "verweigert")


def wer(eintrag: dict) -> str | None:
    """Person einer Gateway-Anfrage: der persönliche Schlüssel (je Person einer, IT-Kit), sonst der Nutzer."""
    return eintrag.get("schluessel") or eintrag.get("nutzer")


def gateway_teil(eintraege: list[dict]) -> dict:
    """Nur Einordnungen zählen als Anfrage; das Ende einer Anfrage trägt keine Entscheidung."""
    anfragen = [e for e in eintraege if e.get("ereignis") == "einordnung"]
    klassen = defaultdict(lambda: {"anfragen": 0, **{x: 0 for x in ERGEBNISSE}, "wer": set()})
    fremd = [e for e in anfragen if e.get("modell_angefragt") == NICHT_EINGETRAGEN]
    modelle = defaultdict(int)
    for e in anfragen:
        if e.get("modell") and e.get("ergebnis") != "verweigert":
            modelle[e["modell"]] += 1
        if not e.get("schutzklasse"):
            continue
        k = klassen[e["schutzklasse"]]
        k["anfragen"] += 1
        if e.get("ergebnis") in ERGEBNISSE:
            k[e["ergebnis"]] += 1
        if wer(e):
            k["wer"].add(wer(e))
    return {"anfragen": len(anfragen),
            "ergebnis": {x: sum(e.get("ergebnis") == x for e in anfragen) for x in ERGEBNISSE},
            "vor_der_einordnung": sum(not e.get("schutzklasse") for e in anfragen),
            "schutzklassen": {kid: {**{f: v for f, v in k.items() if f != "wer"}, "personen": personen(k["wer"])}
                              for kid, k in sorted(klassen.items())},
            "nicht_eingetragen": {"anfragen": len(fremd), "personen": personen({wer(e) for e in fremd} - {None})},
            "modelle": dict(sorted(modelle.items()))}


def selbsttest_teil(eintraege: list[dict]) -> dict:
    """Je Rechner zählt nur der letzte Lauf (alle Prüfungen mit dessen Zeit). Grün: jede Prüfung ok; rot: eine
    false; offen: sonst (eine null). Der Rechnername bleibt im Skript."""
    letzte = {}
    for e in eintraege:
        if e["zeit"] > letzte.get(e["rechner"], ""):
            letzte[e["rechner"]] = e["zeit"]
    zaehlung, rot = {"gruen": 0, "rot": 0, "offen": 0}, defaultdict(int)
    for rechner, zeit in letzte.items():
        lauf = [e for e in eintraege if e["rechner"] == rechner and e["zeit"] == zeit]
        falsch = [e for e in lauf if e.get("ok") is False]
        zaehlung["rot" if falsch else "gruen" if all(e.get("ok") is True for e in lauf) else "offen"] += 1
        for e in falsch:
            rot[f"{e.get('agent')}: {e.get('pruefung')}"] += 1
    return {"rechner": len(letzte), **zaehlung,
            "aeltester_lauf": min(letzte.values())[:10] if letzte else None, "rot_je_pruefung": dict(sorted(rot.items()))}


REGELSTAENDE = ("veraltet", "ungeprueft", "aktuell")  # Rangfolge: der schlechteste Agent bestimmt den Rechner


def regelstand_teil(eintraege: list[dict]) -> dict:
    """Je Rechner und Agent zählt nur der letzte Sitzungsstart. Ein Rechner ist veraltet, sobald einer seiner
    Agenten es ist; sonst ungeprüft (Gateway nicht erreichbar oder mit Fehler, Schlüssel fehlt, Fehler), sobald
    einer es ist; sonst aktuell. Veraltet je Grund: gateway (anderes Paket als im Gateway) oder dateien."""
    letzte = {}
    for e in eintraege:
        schluessel = (e["rechner"], e.get("agent"))
        if e["zeit"] >= letzte.get(schluessel, {"zeit": ""})["zeit"]:
            letzte[schluessel] = e
    je_rechner = {}
    for (rechner, _), e in sorted(letzte.items(), key=lambda x: str(x[0])):
        rang = REGELSTAENDE.index(e["regelstand"]) if e["regelstand"] in REGELSTAENDE else 1
        if rechner not in je_rechner or rang < je_rechner[rechner][0]:
            je_rechner[rechner] = (rang, e)
    zaehlung = {s: sum(REGELSTAENDE[rang] == s for rang, _ in je_rechner.values()) for s in ("aktuell", "veraltet",
                                                                                           "ungeprueft")}
    grund = Counter(str(e.get("grund")) for rang, e in je_rechner.values() if REGELSTAENDE[rang] == "veraltet")
    return {"rechner": len(je_rechner), **zaehlung, "veraltet_je_grund": dict(sorted(grund.items()))}


def dateien(ordner: Path, this_machine: bool = False) -> list[Path]:
    dateien = sorted(p for p in ordner.rglob("*.jsonl") if p.is_file()) if ordner.is_dir() else []
    if this_machine:
        eigen = Path(os.path.expanduser(compiler.PROTOKOLL))
        dateien += [p for p in (eigen, eigen.with_name("selbsttest.jsonl"), eigen.with_name("regelstand.jsonl"))
                    if p.is_file()]
    return dateien
