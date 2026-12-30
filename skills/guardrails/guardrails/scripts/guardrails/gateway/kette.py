"""Kern der Gateway-Kette: eine Anfrage rein, Schutzklasse, Zielmodell oder Verweigerung raus.

Nur Standardbibliothek, wie der Hook-Kern: Die Datei liegt im Regelpaket neben `kette.json` und dem
LiteLLM-Callback `leitplanken.py`, der sie lädt. Hier steht nichts, was LiteLLM braucht; die
Prüfung der Modellrechte des Schlüssels und das Verweigern macht der Callback.

Einordnen: Jede Schutzklasse außer der Grundklasse nennt Erkenner (Kennungen mit Prüfziffer, dazu
`person` für die Namen der Personenliste) und Stichworte. Treffen mehrere Klassen, gilt die strengste: Verweigern vor allem anderen, sonst der
höhere Modellweg, bei Gleichstand die spätere in rules.yaml. Trifft keine, gilt die Grundklasse.

Behandeln:
- `durchlassen`: Das angefragte Modell bleibt, wenn sein Modellweg die Untergrenze der Klasse
  erreicht; sonst geht die Anfrage an das Modell der Klasse.
- `umleiten`: immer an das Modell der Klasse.
- `pseudonymisieren`: Der Callback ersetzt jede Kennung der Erkenner und jeden Namen aus `personen`
  durch einen Platzhalter (pseudonym.py) und übersetzt die Antwort zurück. Das Modell wählt die Kette
  wie bei `durchlassen`: Die Liste schützt nur ihre Personen, der übrige Text geht im Klartext hinaus.
- `anonymisieren`: wie `pseudonymisieren`, aber mit Zählmarken (`[[PERSON_1]]`) ohne Rückübersetzung;
  das Gateway behält keine Zuordnung.
- `verweigern`: mit dem Satz der Regel.

Das Protokoll enthält nie Inhalt: keine Texte, keine Treffer im Wortlaut, nur Zählungen je Erkenner.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
from collections.abc import Callable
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
# Dateien und Bilder, eingebettet oder als Verweis (Adresse, Datei-ID beim Anbieter), und Inhalt, den
# der Anbieter gespeichert hält (Einträge, Container, Prompts, Ton): Den sieht die Kette nicht, also
# kann sie ihn nicht einordnen. Inhaltsteile nach Typ (Anthropic, Chat Completions, Responses; `base64`
# ist der Typ einer eingebetteten Quelle) und Felder, die mit einer Zeichenkette auf eine Datei zeigen,
# auch in Werkzeugen (Vektorspeicher). Im Schema eines Werkzeugs tragen dieselben Namen ein Schema.
DATEI_TEILE = {"base64", "image", "image_url", "input_image", "file", "input_file", "input_audio",
               "container_upload", "computer_screenshot", "item_reference"}
DATEI_FELDER = {"file_id", "file_ids", "file_url", "file_data", "file_uri", "image_url", "vector_store_ids"}
LESBARE_QUELLEN = {"text", "content"}  # Dokument als Text oder als Textblöcke (die prüft texte weiter)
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
MELDUNG_DATEI = ("Dateien und Bilder, eingebettet oder als Verweis, und beim Anbieter gespeicherte Inhalte kann "
                 "das Gateway nicht einordnen, darum gehen sie nicht hinaus (Leitplanken); gib den Inhalt als "
                 "Text mit.")
MELDUNG_AUSWEICHEN = "Ausweichmodelle (fallbacks) in der Anfrage sind im Gateway gesperrt (Leitplanken)."
NICHT_EINGETRAGEN = "nicht-eingetragen"  # steht im Protokoll statt des Namens, den der Client schickt


# --- Erkenner ---------------------------------------------------------------

# Jede Kennung ist ein eigenes Wort: Buchstaben oder Ziffern direkt daneben heißen Hexkette (Hash,
# Container-ID, device_id von Claude Code in metadata.user_id), keine Kennung. Ohne diese Grenze traf
# eine zufällige Ziffernfolge mit gültiger Prüfziffer etwa jede hundertste Anfrage (mentor-skills-q62.16).
#
# Die Kartennummer hat keine feste Länge, ihr Muster nimmt Ziffern dahinter mit („4111 … 1111 12 26“).
# Fällt die Prüfziffer durch, prüft _gueltiges_ende kürzere Treffer ab demselben Anfang, die an der
# Grenze `KARTE_ENDE` aufhören (mentor-skills-q62.34). Die IBAN hat je Land genau eine Länge. Die
# Steuer-ID ohne Leerzeichen ist ein Wort für sich; in Gruppen geschrieben darf keine weitere Ziffer
# daneben stehen, sonst ist sie Teil einer längeren Folge.
# Aufbau des Kontoteils der IBAN je Land nach dem SWIFT-Register, in dessen Schreibweise: „8!n“ heißt
# acht Ziffern, „4!a“ vier Großbuchstaben, „12!c“ zwölf Ziffern oder Großbuchstaben. Dazu kommen die
# Länder mit Teilregister (Stand Wikipedia „International Bank Account Number“, 29.12.2026). Ein Kürzel,
# das hier fehlt, ist keine IBAN. Ein Buchstabe, wo das Register eine Ziffer verlangt, auch nicht: Sonst
# träfen in Gruppen geschriebene Hexketten („be23 5088 …“) mit 1/97 die Prüfziffer, etwa eine von 2600
# Reihen zu acht Gruppen. Mit dem Aufbau ist es eine von 690 000 (mentor-skills-q62.36).
IBAN_AUFBAU = {
    "AD": "4!n4!n12!c", "AE": "3!n16!n", "AL": "8!n16!c", "AT": "5!n11!n", "AZ": "4!a20!c",
    "BA": "3!n3!n8!n2!n", "BE": "3!n7!n2!n", "BG": "4!a4!n2!n8!c", "BH": "4!a14!c", "BI": "5!n5!n11!n2!n",
    "BR": "8!n5!n10!n1!a1!c", "BY": "4!c4!n16!c", "CH": "5!n12!c", "CR": "4!n14!n", "CY": "3!n5!n16!c",
    "CZ": "4!n16!n", "DE": "8!n10!n", "DJ": "5!n5!n11!n2!n", "DK": "4!n9!n1!n", "DO": "4!c20!n",
    "EE": "2!n14!n", "EG": "4!n4!n17!n", "ES": "4!n4!n1!n1!n10!n", "FI": "3!n11!n", "FK": "2!a12!n",
    "FO": "4!n9!n1!n", "FR": "5!n5!n11!c2!n", "GB": "4!a6!n8!n", "GE": "2!a16!n", "GI": "4!a15!c",
    "GL": "4!n9!n1!n", "GR": "3!n4!n16!c", "GT": "4!c20!c", "HN": "4!a20!n", "HR": "7!n10!n",
    "HU": "3!n4!n1!n15!n1!n", "IE": "4!a6!n8!n", "IL": "3!n3!n13!n", "IQ": "4!a3!n12!n",
    "IS": "4!n2!n6!n10!n", "IT": "1!a5!n5!n12!c", "JO": "4!a4!n18!c", "KW": "4!a22!c", "KZ": "3!n13!c",
    "LB": "4!n20!c", "LC": "4!a24!c", "LI": "5!n12!c", "LT": "5!n11!n", "LU": "3!n13!c", "LV": "4!a13!c",
    "LY": "3!n3!n15!n", "MC": "5!n5!n11!c2!n", "MD": "2!c18!c", "ME": "3!n13!n2!n", "MK": "3!n10!c2!n",
    "MN": "4!n12!n", "MR": "5!n5!n11!n2!n", "MT": "4!a5!n18!c", "MU": "4!a2!n2!n12!n3!n3!a", "NI": "4!a20!n",
    "NL": "4!a10!n", "NO": "4!n6!n1!n", "OM": "3!n16!c", "PK": "4!a16!c", "PL": "8!n16!n", "PS": "4!a21!c",
    "PT": "4!n4!n11!n2!n", "QA": "4!a21!c", "RO": "4!a16!c", "RS": "3!n13!n2!n", "RU": "9!n5!n15!c",
    "SA": "2!n18!c", "SC": "4!a2!n2!n16!n3!a", "SD": "2!n12!n", "SE": "3!n16!n1!n", "SI": "5!n8!n2!n",
    "SK": "4!n6!n10!n", "SM": "1!a5!n5!n12!c", "SO": "4!n3!n12!n", "ST": "4!n4!n11!n2!n", "SV": "4!a20!n",
    "TL": "3!n14!n2!n", "TN": "2!n3!n13!n2!n", "TR": "5!n1!n16!c", "UA": "6!n19!c", "VA": "3!n15!n",
    "VG": "4!a16!n", "XK": "4!n10!n2!n", "YE": "4!a4!n18!c",
    # Teilregister
    "AO": "21!n", "BF": "2!c22!n", "BJ": "2!c22!n", "CF": "23!n", "CG": "23!n", "CI": "2!a22!n",
    "CM": "23!n", "CV": "21!n", "DZ": "22!n", "GA": "23!n", "GQ": "23!n", "GW": "2!c19!n", "IR": "22!n",
    "KM": "23!n", "MA": "24!n", "MG": "23!n", "ML": "2!c22!n", "MZ": "21!n", "NE": "2!a22!n",
    "SN": "2!a22!n", "TD": "23!n", "TG": "2!a22!n",
}
IBAN_TEILE = {land: [(int(anzahl), art) for anzahl, art in re.findall(r"(\d+)!([nac])", aufbau)]
              for land, aufbau in IBAN_AUFBAU.items()}
IBAN_LAENGE = {land: 4 + sum(anzahl for anzahl, _ in teile) for land, teile in IBAN_TEILE.items()}

# Die Adresse fängt nur dort an, wo kein Zeichen der Adresse davor steht: Sonst prüfte die Kette in
# einer langen Zeichenkette ohne Leerzeichen jeden Anfang bis zum Ende, und 1 MB brauchte Minuten. Die
# Endung hört dort auf, wo ein großgeschriebenes Wort anschließt („.exampleBitte“, „.DEBitte“); in
# gemischter Schreibweise („.dE“) nimmt sie alle Buchstaben. Ein Wort direkt vor der Adresse („Mailmax@“)
# ist vom Namen nicht zu unterscheiden und bleibt Teil des Treffers (mentor-skills-q62.35).
EMAIL = re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*"
                   r"\.(?:[A-Z]{2,}(?![a-z])|[A-Za-z][a-z]+|[A-Za-z]{2,})")
# Zwischen zwei Zeichen einer IBAN oder Kartennummer darf ein Leerzeichen oder ein Zeilenumbruch stehen
# (aus einem PDF kopiert, auch mit Einzug). Das Muster lässt bis zu drei solche Zeichen zu, was davon
# erlaubt ist, prüft _luecken_erlaubt (mentor-skills-q62.35).
LUECKEN_ZEICHEN = r"[ \r\n]{0,3}"
# Je Land genau seine Länge: Ein Kürzel, das es nicht gibt („AB12“), fängt keinen Treffer an. Sonst
# prüfte die Kette bei jedem solchen Anfang alle kürzeren Stücke, und 1 MB Text brauchte 3 s.
IBAN_ZEICHEN = {"n": r"\d", "a": "[A-Z]", "c": "[A-Z0-9]"}
IBAN_JE_LAND = "(?:" + "|".join(
    land + r"\d{2}" + "".join(rf"(?:{LUECKEN_ZEICHEN}{IBAN_ZEICHEN[art]}){{{anzahl}}}" for anzahl, art in teile)
    for land, teile in IBAN_TEILE.items()) + ")"
# Freistehend in jeder Schreibweise. Groß geschrieben auch mit einem Wort direkt davor („KontoDE89 …“),
# das klein endet, oder dahinter („… 00bitte“, „… 00Bitte“), das klein weitergeht. Kleingeschrieben
# braucht sie Abstand, sonst träfe sie in Hexketten („…de89 3704 … 00ab“); Hexketten in Großbuchstaben
# haben keinen Kleinbuchstaben. Der Unterstrich zählt als Abstand (mentor-skills-q62.35).
IBAN = re.compile(r"(?<![A-Za-z0-9])(?=[A-Za-z]{2}\d{2})(?i:" + IBAN_JE_LAND + r")(?![A-Za-z0-9])"
                  r"|(?<![A-Z0-9])(?=[A-Z]{2}\d{2})" + IBAN_JE_LAND + r"(?![0-9])(?![A-Z](?![a-z]))")
STEUER_ID = re.compile(r"(?<![A-Za-z0-9])(?:[1-9]\d{10}|(?<!\d )[1-9](?: ?\d){10}(?! ?\d))(?![A-Za-z0-9])")
# Auch klein geschrieben und in Gruppen wie auf dem Ausweis („65 170839 J 003“). Klein am Stück mit
# a bis f als Buchstaben verwirft _sv_nummer_gueltig.
SV_NUMMER = re.compile(r"(?<![A-Za-z0-9])\d{2} ?[0-3]\d[01]\d{3} ?[A-Za-z] ?\d{3}(?![A-Za-z0-9])")
# Ein Bindestrich dahinter ist erlaubt, wenn höchstens zwei Ziffern folgen (Ablaufdatum „-12-26“);
# mit Buchstaben oder mehr Ziffern ist die Nummer der Anfang einer ID.
KARTE_ENDE = re.compile(r"(?![A-Za-z0-9])(?!-(?:\D|\d{3}))")
# Ein Bindestrich davor ist erlaubt, wenn davor weder Buchstabe noch Ziffer steht („Nr.-4111…“). Ein
# Wort direkt davor („Kartennr4111…“) nicht: Ziffern direkt hinter Buchstaben sind die Form von Hashes und
# IDs, und die Prüfziffer trifft jede zehnte Folge (mentor-skills-q62.16).
KARTE = re.compile(r"(?<![A-Za-z0-9])(?<![A-Za-z0-9]-)(?:4\d{3}|5[1-5]\d{2}|2[2-7]\d{2}|3[47]\d{2})"
                   r"(?:[ \r\n-]{0,3}\d){11,15}"
                   + KARTE_ENDE.pattern)
BUCHSTABE_ALS_ZAHL = str.maketrans({chr(ord("A") + i): str(10 + i) for i in range(26)})  # A=10 … Z=35


def _ohne_luecken(wert: str) -> str:
    return re.sub(r"\s", "", wert)


def _luecken_erlaubt(wert: str) -> bool:
    """Jede Lücke ist ein Leerzeichen oder ein Bindestrich oder ein Zeilenumbruch, dieser auch mit einem
    Leerzeichen oder Bindestrich davor und Einzug danach. In der ganzen Nummer steht höchstens ein
    Umbruch: Sonst sähe eine Spalte von Zahlen, eine je Zeile, wie eine umbrochene Nummer aus."""
    return wert.count("\n") <= 1 and all(re.fullmatch(r"[ -]|[ -]?\r?\n *", luecke)
                                         for luecke in re.findall(r"[^0-9A-Za-z]+", wert))


def _wie_eine_karte_gruppiert(wert: str) -> bool:
    """Mindestens drei Gruppen zu vier Ziffern, die letzte darf kürzer sein (4111 1111 1111 1111 111),
    oder 4-6-5 und 4-6-4 (Amex, Diners). Nur so geschrieben zählt eine Karte mit Zeilenumbruch: Zwei
    beliebige Zahlen untereinander stehen in jeder Liste."""
    laengen = [len(g) for g in re.split(r"[\s-]+", wert)]
    return (len(laengen) > 2 and all(n == 4 for n in laengen[:-1]) and laengen[-1] <= 4) \
        or laengen in ([4, 6, 5], [4, 6, 4])


def _iban_gueltig(wert: str) -> bool:
    if not _luecken_erlaubt(wert):
        return False
    if "\n" in wert and not wert[:2].isupper():  # Kürzel nicht groß und umbrochen: zwei Zeilen einer Hexkette
        return False
    iban = _ohne_luecken(wert).upper()
    if len(iban) != IBAN_LAENGE.get(iban[:2]):
        return False
    return int((iban[4:] + iban[:4]).translate(BUCHSTABE_ALS_ZAHL)) % 97 == 1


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
    # Klein am Stück mit a bis f an der Stelle des Buchstabens ist die Form einer Docker-ID (zwölf
    # Hexzeichen); rechnerisch trifft etwa eine von 60 000 die Prüfziffer. Eine echte SV-Nummer, deren Geburtsname
    # mit A bis F beginnt, ist so geschrieben nicht zu erkennen (mentor-skills-q62.35).
    if " " not in wert and wert[8] in "abcdef":
        return False
    wert = _ohne_luecken(wert).upper()
    buchstabe = f"{ord(wert[8]) - ord('A') + 1:02d}"
    ziffern = wert[:8] + buchstabe + wert[9:11]
    gewichte = (2, 1, 2, 5, 7, 1, 2, 1, 2, 1, 2, 1)
    return sum(_quersumme(int(z) * g) for z, g in zip(ziffern, gewichte)) % 10 == int(wert[11])


def _luhn(wert: str) -> bool:
    if not _luecken_erlaubt(wert):
        return False
    if "\n" in wert and not _wie_eine_karte_gruppiert(wert):
        return False
    ziffern = [int(z) for z in re.sub(r"\D", "", wert)][::-1]
    summe = sum(z if i % 2 == 0 else (z * 2 - 9 if z > 4 else z * 2) for i, z in enumerate(ziffern))
    return summe % 10 == 0


PERSON = "person"  # Erkenner für die Namen der Personenliste (`personen` in kette.json)
# Muster, Prüfziffer und die Grenze, an der ein kürzerer Treffer enden darf (None: nicht kürzen).
ERKENNER = {
    "email": (EMAIL, lambda _: True, None),
    "iban": (IBAN, _iban_gueltig, None),  # je Land genau eine Länge, kürzer passt nie
    "steuer-id": (STEUER_ID, _steuer_id_gueltig, None),
    "sozialversicherungsnummer": (SV_NUMMER, _sv_nummer_gueltig, None),
    "kreditkarte": (KARTE, _luhn, KARTE_ENDE),
}


ERKENNER_NAMEN = (*ERKENNER, PERSON)


def namen(personen) -> re.Pattern | None:
    """Ein Muster für alle Namensformen der Liste: ganzes Wort, auch im Genitiv („Schmids“, „Tom’s“),
    ohne Rücksicht auf Groß- und Kleinschreibung, die längste Form zuerst („Jana Schmid“ vor „Jana“)."""
    formen = sorted({p for p in personen if p.strip()}, key=lambda p: (-len(p), p))
    if not formen:
        return None
    return re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, formen)) + r")(?:['’]?s)?(?!\w)", re.IGNORECASE)


def _funde(name: str, text: str, personen=()):
    if name == PERSON:
        muster = namen(personen)
        return [m.group(0) for m in muster.finditer(text)] if muster else []
    muster, gueltig, ende = ERKENNER[name]
    funde, pos = [], 0
    while treffer := muster.search(text, pos):
        schluss = _gueltiges_ende(treffer, text, gueltig, ende)
        if schluss is None:  # kein gültiger Treffer ab hier: ab dem nächsten Zeichen weitersuchen
            pos = treffer.start() + 1
        else:
            funde.append(text[treffer.start():schluss])
            pos = schluss
    return funde


def _gueltiges_ende(treffer: re.Match, text: str, gueltig: Callable[[str], bool],
                    ende: re.Pattern | None) -> int | None:
    """Ende des längsten gültigen Treffers ab dem Anfang von `treffer`: erst der ganze, dann kürzere,
    die das Muster auch allein trägt und die an der Grenze `ende` aufhören. `fullmatch` mit Endposition
    behandelt sie als Textende, die Grenze am Schluss des Musters hält dort immer; darum prüft `ende`
    sie am echten Text."""
    anfang = treffer.start()
    if gueltig(treffer.group(0)):
        return treffer.end()
    if ende is None:
        return None
    for schluss in range(treffer.end() - 1, anfang, -1):
        if ende.match(text, schluss) and treffer.re.fullmatch(text, anfang, schluss) \
                and gueltig(text[anfang:schluss]):
            return schluss
    return None


def zaehle(text: str, erkenner: list[str], stichworte: list[str], ausnahmen=(), personen=()) -> dict[str, int]:
    """Treffer je Erkenner im Text, Stichworte zusammen unter `stichwort`. Nur Zahlen, kein Wortlaut."""
    for ausnahme in ausnahmen:
        text = text.replace(ausnahme, " ")
    treffer = {}
    for name in erkenner:
        anzahl = len(_funde(name, text, personen))
        if anzahl:
            treffer[name] = anzahl
    anzahl = sum(len(re.findall(r"(?<!\w)" + re.escape(w), text, re.IGNORECASE)) for w in stichworte)
    if anzahl:
        treffer["stichwort"] = anzahl
    return treffer


class Unlesbar(Exception):
    """Die Anfrage trägt eine Datei oder ein Bild, eingebettet oder als Verweis, deren Inhalt die Kette
    nicht lesen kann."""


def _unlesbar(teil: dict) -> bool:
    """Ein Inhaltsteil mit Datei, Bild oder gespeichertem Inhalt beim Anbieter."""
    typ = teil.get("type")
    if not isinstance(typ, str):  # im Schema eines Werkzeugs ist `type` auch ein Parameter
        typ = None
    if typ in DATEI_TEILE:
        return True
    if any(isinstance(teil[f], str | list) for f in DATEI_FELDER & teil.keys()):
        return True
    if typ == "document":  # Quelle als Text oder Textblöcke lesbar, alles andere nicht
        quelle = teil.get("source")
        return not (isinstance(quelle, dict) and quelle.get("type") in LESBARE_QUELLEN)
    if typ == "code_interpreter" and isinstance(teil.get("container"), str):
        return True  # Container-ID: Dateien beim Anbieter
    audio = teil.get("audio")
    return isinstance(audio, dict) and "id" in audio  # Ton einer früheren Antwort, beim Anbieter


def texte(wert):
    """Alle Zeichenketten, Zahlen und Schlüsselnamen, rekursiv. Eine Datei oder ein Bild, eingebettet
    oder als Verweis, wirft Unlesbar."""
    if isinstance(wert, str):
        if DATEI.match(wert):
            raise Unlesbar
        yield wert
    elif isinstance(wert, int | float) and not isinstance(wert, bool):
        yield str(wert)
    elif isinstance(wert, dict):
        if _unlesbar(wert):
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
    """Der Text der Anfrage, den der Anbieter bekommt. Wirft Unlesbar bei Dateien, Bildern und Inhalt,
    den der Anbieter gespeichert hält (auch ein Container oder Prompt oben in der Anfrage)."""
    if isinstance(data.get("container"), str) or isinstance(data.get("prompt"), dict):
        raise Unlesbar
    teile = [v for k, v in data.items() if k not in INTERN]
    metadata = data.get("metadata")
    if _metadata_vom_client(data, call_type):
        teile.append(metadata)
    elif isinstance(metadata, dict):
        teile.append(metadata.get("requester_metadata"))
    return "\n".join(texte(teile))


ERSETZEN = ("pseudonymisieren", "anonymisieren")  # Behandlungen, die Werte in der Anfrage ersetzen


def fundstellen(text: str, stand: dict) -> list[tuple[str, str]]:
    """Was die Pseudonymisierung ersetzt: jede gültige Kennung aller Erkenner und jeder Name aus
    `personen` (ganzes Wort, ohne Rücksicht auf Groß- und Kleinschreibung), als (Art, Wert) in der
    Schreibweise des Textes. Bleibt im Speicher, nie im Protokoll."""
    for ausnahme in stand.get("ausnahmen", ()):
        text = text.replace(ausnahme, " ")
    werte = {}
    for name in ERKENNER_NAMEN:
        for wert in _funde(name, text, stand.get("personen", ())):
            werte.setdefault(wert, name)
    return [(art, wert) for wert, art in werte.items()]


# --- Entscheidung -----------------------------------------------------------


def _strenge(klasse: dict) -> tuple:
    return (klasse["behandlung"] == "verweigern", klasse.get("modellweg", 0))


def verweigerung(meldung: str, **werte) -> dict:
    """Ergebnis „verweigert“ mit Satz für den Nutzer; auch für den Callback (Modellrechte, Fehler)."""
    return _ergebnis(meldung=meldung, **werte)


def _ergebnis(**werte) -> dict:
    basis = {"ergebnis": VERWEIGERT, "schutzklasse": None, "regel": None, "behandlung": None,
             "modell_angefragt": None, "modell": None, "treffer": {}, "meldung": None}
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
        gefunden = zaehle(text, klasse.get("erkenner", []), klasse.get("stichworte", []),
                          stand.get("ausnahmen", ()), stand.get("personen", ()))
        if gefunden:
            treffer[klasse["id"]] = gefunden
            if klasse.get("aktion") != "protokollieren":
                wirksam.append((_strenge(klasse), nr, klasse))
    if wirksam:
        klasse = max(wirksam, key=lambda w: w[:2])[2]
    else:
        klasse = next(k for k in klassen if k["id"] == stand["grundklasse"])

    behandlung = klasse["behandlung"]
    werte = {"schutzklasse": klasse["id"], "regel": klasse.get("regel"), "behandlung": behandlung,
             "modell_angefragt": angefragt, "treffer": treffer}
    if behandlung == "verweigern":
        return verweigerung(klasse["meldung"], **werte)
    if behandlung in ("durchlassen", *ERSETZEN) and modelle[angefragt] >= klasse["modellweg"]:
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
