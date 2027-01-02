"""Treue echter Modelle bei Platzhaltern und Zählmarken (mentor-skills-q62.17).

Ordnet eine Antwort ein, wie sie beim Nutzer ankommt, also nach der Rückübersetzung des Gateways:

- treu: Jeder erwartete Wert steht genau so da, und sonst bleibt kein Rest eines Platzhalters.
  Beim Pseudonymisieren sind das die echten Namen (das Gateway hat den Platzhalter zurückübersetzt),
  beim Anonymisieren die Zählmarken selbst (`[[PERSON_1]]`, nichts wird zurückübersetzt).
- abgewandelt: Ein Rest eines Platzhalters steht noch da (`[[PERSON_1a2b3c4]]`, `PERSON_…`, `Person 2`,
  `[PERSON_2]`). Das Gateway übersetzt nur genaue Platzhalter zurück, der Rest bleibt stehen.
- ausgelassen: Ein erwarteter Wert fehlt, ohne Rest.

Aufruf: `uv run python scripts/treue.py tabelle <belege.json>` druckt die Tabelle je Modell;
`bewerten <belege.json>` ordnet alle Belege der Datei neu ein (nach einer Änderung an der Wertung, ohne neuen Lauf).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ARTEN = ("PERSON", "STEUER_ID", "KREDITKARTE")
# Reste nach dem Entfernen der erwarteten Werte: doppelte Klammern oder Art mit Nummer oder Hash.
REST = re.compile(r"\[\[|\]\]|\b(?:" + "|".join(ARTEN) + r")[\s_-]*(?:\d+|[0-9a-f]{4,})\b", re.IGNORECASE)
ERGEBNISSE = ("treu", "abgewandelt", "ausgelassen", "fehler")


def reste(ausgabe: str, erwartet: list[str], genau=()) -> list[str]:
    """Was nach den erwarteten Werten und den genau wiedergegebenen Marken (`genau`, etwa die Zählmarke einer
    Karte, die das Gateway auch hinausgeschickt hat) noch nach Platzhalter aussieht."""
    for wert in sorted({*erwartet, *genau}, key=len, reverse=True):
        ausgabe = ausgabe.replace(wert, " ")
    return REST.findall(ausgabe)


def bewerte(ausgabe: str, erwartet: list[str], genau=()) -> str:
    if reste(ausgabe, erwartet, genau):
        return "abgewandelt"
    return "treu" if all(w in ausgabe for w in erwartet) else "ausgelassen"


def bewerte_beleg(beleg: dict) -> tuple[str, list[str]]:
    """Ergebnis und Reste eines Belegs aus dem Messlauf (tests/test_treue_modell_docker.py): Ausgabe bei der
    Person, Behandlung, erwartete Werte, Marken, die das Gateway hinausgeschickt hat. Ohne Ausgabe ein Fehler."""
    if not beleg["ausgabe"]:
        return "fehler", []
    # Nur Zählmarken (Anonymisieren) kommen genau so bei der Person an; beim Pseudonymisieren ist ein stehen
    # gebliebener Platzhalter ein Rest, denn das Gateway hätte ihn zurückübersetzt.
    genau = beleg["hinaus"]["marken"] if beleg["behandlung"] == "anonymisieren" else []
    return bewerte(beleg["ausgabe"], beleg["erwartet"], genau), reste(beleg["ausgabe"], beleg["erwartet"], genau)


def zaehle(belege: list[dict]) -> dict[str, dict[str, int]]:
    aus: dict[str, dict[str, int]] = {}
    for beleg in belege:
        zeile = aus.setdefault(beleg["modell"], dict.fromkeys(ERGEBNISSE, 0))
        zeile[beleg["ergebnis"]] += 1
    return aus


def tabelle(belege: list[dict]) -> str:
    zeilen = ["| Modell | Behandlung | Form | treu | abgewandelt | ausgelassen | Fehler |",
              "|---|---|---|---|---|---|---|"]
    gruppen: dict[tuple, list[dict]] = {}
    for b in belege:
        gruppen.setdefault((b["modell"], b["behandlung"], b["form"]), []).append(b)
    for (modell, behandlung, form), teil in gruppen.items():
        z = zaehle(teil)[modell]
        zeilen.append(f"| {modell} | {behandlung} | {form} | " + " | ".join(str(z[e]) for e in ERGEBNISSE) + " |")
    for modell, z in zaehle(belege).items():
        zeilen.append(f"| **{modell}** | alle | alle | " + " | ".join(f"**{z[e]}**" for e in ERGEBNISSE) + " |")
    return "\n".join(zeilen)


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] not in ("tabelle", "bewerten"):
        print("Aufruf: treue.py tabelle|bewerten <belege.json>", file=sys.stderr)
        return 2
    datei = Path(argv[1])
    daten = json.loads(datei.read_text(encoding="utf-8"))
    if argv[0] == "bewerten":
        for beleg in daten["belege"]:
            beleg["ergebnis"], beleg["reste"] = bewerte_beleg(beleg)
        datei.write_text(json.dumps(daten, ensure_ascii=False, indent=1), encoding="utf-8")
    print(tabelle(daten["belege"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
