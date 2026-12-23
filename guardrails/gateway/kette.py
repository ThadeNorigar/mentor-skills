"""Kern der Gateway-Kette: eine Anfrage rein, Schutzklasse, Zielmodell oder Verweigerung raus.

Nur Standardbibliothek, wie der Hook-Kern: Die Datei liegt im Regelpaket neben `kette.json` und dem
LiteLLM-Callback `leitplanken.py`, der sie lädt. Hier steht nichts, was LiteLLM braucht; die
Prüfung der Modellrechte des Schlüssels und das Verweigern macht der Callback.

Einordnen: Jede Schutzklasse außer der Grundklasse nennt Erkenner (Kennungen mit Prüfziffer) und
Stichworte. Treffen mehrere Klassen, gilt die strengste: Verweigern vor allem anderen, sonst der
höhere Modellweg, bei Gleichstand die spätere in rules.yaml. Trifft keine, gilt die Grundklasse.

Behandeln:
- `durchlassen`: Das angefragte Modell bleibt, wenn sein Modellweg die Untergrenze der Klasse
  erreicht; sonst geht die Anfrage an das Modell der Klasse.
- `umleiten`: immer an das Modell der Klasse.
- `pseudonymisieren`: Steht in kette.json `pseudonymisierung: true` (Spike q62.3, der Compiler setzt es
  ab q62.7), ersetzt der Callback jede Kennung der Erkenner und jeden Namen aus `personen` durch einen
  Platzhalter (pseudonym.py) und übersetzt die Antwort zurück; das Modell wählt die Kette wie bei
  `durchlassen`. Sonst gilt das `ersatz` der Klasse.
- `anonymisieren`: bis q62.7 das `ersatz` der Klasse, `verweigern` oder `umleiten`. Nie ohne Schutz
  durchgelassen.
- `verweigern`: mit dem Satz der Regel.

Das Protokoll enthält nie Inhalt: keine Texte, keine Treffer im Wortlaut, nur Zählungen je Erkenner.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
from pathlib import Path

# Wege, deren Inhalt die Kette lesen kann (call_type von LiteLLM). Alles andere wird verweigert.
ANTHROPIC = {"anthropic_messages", "aanthropic_messages"}
WEGE = {*ANTHROPIC, "completion", "acompletion", "text_completion",
        "atext_completion", "responses", "aresponses", "embedding", "aembedding"}
# Gelesen wird die ganze Anfrage (jede Zeichenkette, Zahl und jeder Schlüsselname), auch Felder, die
# erst eine neue Version bringt. Ausgenommen sind nur die Felder, die LiteLLM selbst vor dem Hook
# einträgt (gemessen am Abbild v1.108.33): Sie gehen nicht zum Anbieter oder doppeln den Inhalt, und
# `metadata` trägt im Chat-Weg die E-Mail des Nutzers; vom Client stammt darin nur
# `requester_metadata`. Auf /v1/messages und /v1/responses legt LiteLLM seine Daten in
# `litellm_metadata` ab: Dort ist `metadata` das Feld des Clients, geht zum Anbieter und wird ganz
# gelesen. Entschieden wird an dieser Form, nicht am Weg.
INTERN = {"litellm_call_id", "litellm_logging_obj", "litellm_metadata", "metadata", "proxy_server_request",
          "secret_fields", "model"}
DATEI = re.compile(r"^data:[\w.+-]+/[\w.+-]+;base64,", re.IGNORECASE)
# Verweise auf Verlauf beim Anbieter: Den sieht die Kette nicht, also kann sie ihn nicht einordnen.
VERLAUF = ("previous_response_id", "conversation")
# Ausweichmodelle des Clients (fallbacks, content_policy_fallbacks, ...): LiteLLM wiche damit an der
# Kette vorbei auf ein anderes Modell aus. Gesperrt ist jedes Feld mit „fallback“ im Namen, auch leer.
AUSWEICHEN = re.compile("fallback", re.IGNORECASE)

VERWEIGERT, UMGELEITET, DURCHGELASSEN = "verweigert", "umgeleitet", "durchgelassen"
MELDUNG_WEG = "Dieser Weg zum Modell ist im Gateway nicht freigegeben (Leitplanken); melde das der IT."
MELDUNG_VERLAUF = ("Das Gateway braucht die ganze Unterhaltung in der Anfrage; ein Verweis auf "
                   "gespeicherten Verlauf (previous_response_id, conversation) ist gesperrt (Leitplanken).")
MELDUNG_MODELL = "Das angefragte Modell ist im Gateway nicht eingetragen (Leitplanken); nimm ein eingetragenes."
MELDUNG_DATEI = ("Eingebettete Dateien und Bilder kann das Gateway nicht einordnen, darum gehen sie nicht "
                 "hinaus (Leitplanken); gib den Inhalt als Text mit.")
MELDUNG_AUSWEICHEN = "Ausweichmodelle (fallbacks) in der Anfrage sind im Gateway gesperrt (Leitplanken)."
NICHT_EINGETRAGEN = "nicht-eingetragen"  # steht im Protokoll statt des Namens, den der Client schickt


# --- Erkenner ---------------------------------------------------------------

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]){11,30}\b", re.IGNORECASE)
STEUER_ID = re.compile(r"(?<!\d)(?<!\d )[1-9](?: ?\d){10}(?! ?\d)")
SV_NUMMER = re.compile(r"(?<![A-Za-z0-9])\d{2}[0-3]\d[01]\d{3}[A-Z]\d{3}(?![A-Za-z0-9])")
KARTE = re.compile(r"(?<![\d-])(?:4\d{3}|5[1-5]\d{2}|2[2-7]\d{2}|3[47]\d{2})(?:[ -]?\d){11,15}(?![\d-])")


def _iban_gueltig(wert: str) -> bool:
    iban = wert.replace(" ", "").upper()
    if not 15 <= len(iban) <= 34:
        return False
    zahl = "".join(str(int(z, 36)) for z in iban[4:] + iban[:4])
    return int(zahl) % 97 == 1


def _steuer_id_gueltig(wert: str) -> bool:
    wert = wert.replace(" ", "")
    produkt = 10
    for ziffer in wert[:10]:
        summe = (int(ziffer) + produkt) % 10 or 10
        produkt = (summe * 2) % 11
    pruef = 11 - produkt
    return (0 if pruef == 10 else pruef) == int(wert[10])


def _quersumme(zahl: int) -> int:
    return sum(int(z) for z in str(zahl))


def _sv_nummer_gueltig(wert: str) -> bool:
    buchstabe = f"{ord(wert[8]) - ord('A') + 1:02d}"
    ziffern = wert[:8] + buchstabe + wert[9:11]
    gewichte = (2, 1, 2, 5, 7, 1, 2, 1, 2, 1, 2, 1)
    return sum(_quersumme(int(z) * g) for z, g in zip(ziffern, gewichte)) % 10 == int(wert[11])


def _luhn(wert: str) -> bool:
    ziffern = [int(z) for z in re.sub(r"\D", "", wert)][::-1]
    summe = sum(z if i % 2 == 0 else (z * 2 - 9 if z > 4 else z * 2) for i, z in enumerate(ziffern))
    return summe % 10 == 0


ERKENNER = {
    "email": (EMAIL, lambda w: True),
    "iban": (IBAN, _iban_gueltig),
    "steuer-id": (STEUER_ID, _steuer_id_gueltig),
    "sozialversicherungsnummer": (SV_NUMMER, _sv_nummer_gueltig),
    "kreditkarte": (KARTE, _luhn),
}


def zaehle(text: str, erkenner: list[str], stichworte: list[str], ausnahmen=()) -> dict[str, int]:
    """Treffer je Erkenner im Text, Stichworte zusammen unter `stichwort`. Nur Zahlen, kein Wortlaut."""
    for ausnahme in ausnahmen:
        text = text.replace(ausnahme, " ")
    treffer = {}
    for name in erkenner:
        muster, gueltig = ERKENNER[name]
        anzahl = sum(1 for m in muster.finditer(text) if gueltig(m.group(0)))
        if anzahl:
            treffer[name] = anzahl
    anzahl = sum(len(re.findall(r"(?<!\w)" + re.escape(w), text, re.IGNORECASE)) for w in stichworte)
    if anzahl:
        treffer["stichwort"] = anzahl
    return treffer


class Unlesbar(Exception):
    """Die Anfrage trägt eine eingebettete Datei (base64), deren Inhalt die Kette nicht lesen kann."""


def texte(wert):
    """Alle Zeichenketten, Zahlen und Schlüsselnamen, rekursiv. Eine eingebettete Datei wirft Unlesbar."""
    if isinstance(wert, str):
        if DATEI.match(wert):
            raise Unlesbar
        yield wert
    elif isinstance(wert, int | float) and not isinstance(wert, bool):
        yield str(wert)
    elif isinstance(wert, dict):
        if wert.get("type") == "base64":
            raise Unlesbar
        for k, v in wert.items():
            yield str(k)
            yield from texte(v)
    elif isinstance(wert, list | tuple):
        for v in wert:
            yield from texte(v)


def _metadata_vom_client(data: dict, call_type: str) -> bool:
    return "litellm_metadata" in data or call_type in ANTHROPIC


def intern(data: dict, call_type: str) -> set[str]:
    """Felder, die LiteLLM selbst einträgt; alle anderen gehen zum Anbieter und werden gelesen."""
    return INTERN - {"metadata"} if _metadata_vom_client(data, call_type) else INTERN


def inhalt(data: dict, call_type: str) -> str:
    teile = [v for k, v in data.items() if k not in INTERN]
    metadata = data.get("metadata")
    if _metadata_vom_client(data, call_type):
        teile.append(metadata)
    elif isinstance(metadata, dict):
        teile.append(metadata.get("requester_metadata"))
    return "\n".join(texte(teile))


def ausfuehrung(klasse: dict, stand: dict | None = None) -> str:
    """Was das Gateway mit der Klasse heute tut: anonymisieren gilt bis q62.7 als ihr `ersatz`
    (verweigern oder umleiten), pseudonymisieren auch, außer der Stand schaltet es ein."""
    behandlung = klasse["behandlung"]
    if behandlung == "pseudonymisieren" and (stand or {}).get("pseudonymisierung"):
        return behandlung
    return klasse.get("ersatz") if behandlung in ("pseudonymisieren", "anonymisieren") else behandlung


def fundstellen(text: str, stand: dict) -> list[tuple[str, str]]:
    """Was die Pseudonymisierung ersetzt: jede gültige Kennung aller Erkenner und jeder Name aus
    `personen` (ganzes Wort, ohne Rücksicht auf Groß- und Kleinschreibung), als (Art, Wert) in der
    Schreibweise des Textes. Bleibt im Speicher, nie im Protokoll."""
    for ausnahme in stand.get("ausnahmen", ()):
        text = text.replace(ausnahme, " ")
    werte = {}
    for name, (muster, gueltig) in ERKENNER.items():
        for m in muster.finditer(text):
            if gueltig(m.group(0)):
                werte.setdefault(m.group(0), name)
    for person in stand.get("personen", ()):
        for m in re.finditer(r"(?<!\w)" + re.escape(person) + r"(?!\w)", text, re.IGNORECASE):
            werte.setdefault(m.group(0), "person")
    return [(art, wert) for wert, art in werte.items()]


# --- Entscheidung -----------------------------------------------------------


def _strenge(klasse: dict, stand: dict) -> tuple:
    return (ausfuehrung(klasse, stand) == "verweigern", klasse.get("modellweg", 0))


def verweigerung(meldung: str, **werte) -> dict:
    """Ergebnis „verweigert“ mit Satz für den Nutzer; auch für den Callback (Modellrechte, Fehler)."""
    return _ergebnis(meldung=meldung, **werte)


def _ergebnis(**werte) -> dict:
    basis = {"ergebnis": VERWEIGERT, "schutzklasse": None, "regel": None, "behandlung": None,
             "modell_angefragt": None, "modell": None, "treffer": {}, "meldung": None, "pseudonymisieren": False}
    basis.update(werte)
    return basis


def entscheide(data: dict, call_type: str, stand: dict) -> dict:
    """Ordnet eine Anfrage ein. Ergebnis mit `ergebnis` (verweigert, umgeleitet, durchgelassen),
    `modell` (Ziel), `meldung` (bei verweigert), Schutzklasse, Regel und Treffern je Klasse."""
    modelle = stand["modelle"]
    angefragt = data.get("model")
    if angefragt not in modelle:
        return verweigerung(MELDUNG_MODELL, modell_angefragt=NICHT_EINGETRAGEN)
    if call_type not in WEGE:
        return verweigerung(MELDUNG_WEG, modell_angefragt=angefragt)
    if any(data.get(k) for k in VERLAUF):
        return verweigerung(MELDUNG_VERLAUF, modell_angefragt=angefragt)
    if any(AUSWEICHEN.search(str(k)) for k in data):
        return verweigerung(MELDUNG_AUSWEICHEN, modell_angefragt=angefragt)
    try:
        text = inhalt(data, call_type)
    except Unlesbar:
        return verweigerung(MELDUNG_DATEI, modell_angefragt=angefragt, behandlung="datei-unlesbar")

    treffer, wirksam = {}, []
    klassen = stand["schutzklassen"]
    for nr, klasse in enumerate(klassen):
        if klasse["id"] == stand["grundklasse"]:
            continue
        gefunden = zaehle(text, klasse.get("erkenner", []), klasse.get("stichworte", []), stand.get("ausnahmen", ()))
        if gefunden:
            treffer[klasse["id"]] = gefunden
            if klasse.get("aktion") != "protokollieren":
                wirksam.append((_strenge(klasse, stand), nr, klasse))
    if wirksam:
        klasse = max(wirksam, key=lambda w: w[:2])[2]
    else:
        klasse = next(k for k in klassen if k["id"] == stand["grundklasse"])

    behandlung = ausfuehrung(klasse, stand)
    werte = {"schutzklasse": klasse["id"], "regel": klasse.get("regel"), "behandlung": klasse["behandlung"],
             "modell_angefragt": angefragt, "treffer": treffer,
             "pseudonymisieren": behandlung == "pseudonymisieren"}
    if behandlung == "verweigern":
        return verweigerung(klasse["meldung"], **werte)
    if behandlung in ("durchlassen", "pseudonymisieren") and modelle[angefragt] >= klasse["modellweg"]:
        ziel = angefragt
    else:
        ziel = klasse["modell"]
    return _ergebnis(**werte, ergebnis=UMGELEITET if ziel != angefragt else DURCHGELASSEN, modell=ziel)


# --- Protokoll --------------------------------------------------------------


def wer(schluessel) -> dict:
    """Schlüssel, Team, Nutzer aus dem Schlüsselobjekt von LiteLLM. Nie der Schlüssel selbst: ohne
    Alias ein kurzer Hash des (schon gehashten) Werts."""
    alias = getattr(schluessel, "key_alias", None)
    if not alias:
        roh = str(getattr(schluessel, "api_key", "") or "")
        alias = "sha256:" + hashlib.sha256(roh.encode()).hexdigest()[:12] if roh else None
    return {"schluessel": alias,
            "team": getattr(schluessel, "team_alias", None) or getattr(schluessel, "team_id", None),
            "nutzer": getattr(schluessel, "user_id", None)}


FELDER = ("schutzklasse", "regel", "behandlung", "ergebnis", "modell_angefragt", "modell", "treffer")


def eintrag(ereignis: str, anfrage, weg, schluessel, ergebnis: dict | None = None, **mehr) -> dict:
    zeile = {"zeit": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
             "ereignis": ereignis, "anfrage": anfrage, "weg": weg, **wer(schluessel)}
    if ergebnis is not None:
        zeile.update({k: ergebnis[k] for k in FELDER})
    zeile.update(mehr)
    return zeile


def schreibe(pfad: str, zeile: dict) -> bool:
    """Hängt eine Zeile JSON an. Ein Fehler beim Schreiben ändert keine Entscheidung (wie im
    Hook-Kern); der Aufrufer meldet ihn."""
    try:
        ziel = Path(os.path.expanduser(pfad))
        ziel.parent.mkdir(parents=True, exist_ok=True)
        with ziel.open("a", encoding="utf-8") as f:
            f.write(json.dumps(zeile, ensure_ascii=False) + "\n")
        return True
    except Exception:  # noqa: BLE001 - das Protokoll darf die Entscheidung nicht kippen
        return False
