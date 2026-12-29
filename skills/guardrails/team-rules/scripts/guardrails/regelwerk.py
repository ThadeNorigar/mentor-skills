"""Schema von rules.yaml: laden, prüfen, Wirkung berechnen (ADR 0017).

Jede Regel hat `id`, `titel` und das Pflichtfeld `durchsetzung`:

- `hook`: `aktion` (`sperren`, `freigabe` oder `protokollieren`), `pruefung` (Name aus der Bibliothek im
  Hook-Kern), `meldung` (ein Satz: welche Regel greift, was stattdessen geht). `freigabe` hält den Aufruf an, bis
  die Person Ja sagt (ADR 0018); dafür trägt die Regel `ohne_person`: der Weg, wenn niemand Ja sagen kann. Eine
  Prüfung mit `befehle: True` in `kern.PRUEFUNGEN` (prod-deploy, q62.31) liest dazu `befehle`, die Befehle der Firma.
- `sperre`: `sperre` mit `werkzeug` und `muster` (Liste, Form `**/<name>`); wird zur Sperrliste
  der verwalteten Einstellungen. Sperrt immer, trägt kein `aktion`.
- `gateway`: `schutzklasse` (id aus `schutzklassen`), `meldung` (Satz bei Verweigerung); optional
  `aktion: protokollieren`. Beispiele sind Texte (`{text: ...}`): `gesperrt` trifft die Klasse,
  erreicht also das Modell der Grundklasse nicht unverändert, `erlaubt` trifft sie nicht.
- `regel`: `text` und `warum` (warum keine stärkere Ebene greift).

Gateway-Abschnitte: `modelle`, `ausnahmen`, `schutzklassen` und `personen` (Personenliste, je Person
`vorname` und `nachname`). Ein Modell trägt `name`, `modellweg`, `litellm` (Parameter für LiteLLM,
Zugangsdaten nur als Verweis `os.environ/<NAME>`) und den Prüfblock `pruefung` aus model-register
(`paket`, `region`, `av_vertrag`, `training_aus`, `datum`): Ohne AV-Vertrag und mit Training an
kommt kein Modell ins Gateway. Für Mistral und Bedrock liest die Prüfung die Region aus `litellm`.
Ein **Entwurf** (aus team-rules) hat Schutzklassen ohne `modell` und darf `modelle` weglassen; die
Modelle trägt model-register ein, bis dahin baut der Compiler kein Gateway (`ohne_modell`). Der
Erkenner `person` findet den ganzen Namen und Vor- und Nachnamen einzeln; er schützt nur, wer auf der
Liste steht.

Die **Wirkung** schreibt niemand von Hand, sie folgt aus den Feldern: sperren auf hook, sperre
oder gateway heißt erzwungen, freigabe ebenso (ohne Freigabe läuft nichts), und verlangt `beispiele` mit `gesperrt` und `erlaubt`, die der Compiler
ausführt (hält eines nicht, lehnt er ab). Kann die Prüfung unklar melden (ADR 0018), kommt die Liste `unklar` dazu; jede
Liste nennt das Urteil der Prüfung, nicht die Aktion der Regel. Die Aktion protokollieren
heißt geprüft; regel heißt nur Regel.
"""

from __future__ import annotations

import fnmatch
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

import yaml

from guardrails.gateway import kette
from guardrails.hook import kern

DURCHSETZUNG = ("gateway", "sperre", "hook", "regel")
AKTIONEN = ("sperren", "protokollieren")  # Gateway-Regeln
FREIGABE = "freigabe"
HOOK_AKTIONEN = ("sperren", FREIGABE, "protokollieren")
ANHALTEN = ("sperren", FREIGABE)  # Hook-Aktionen, die einen Aufruf anhalten: Wirkung erzwungen
ERZWUNGEN, GEPRUEFT, NUR_REGEL = "erzwungen", "geprüft", "nur Regel"
# Liste der Beispiele -> Urteil der Prüfung (ADR 0018): Die Liste nennt das Urteil, nicht die Aktion der Regel.
URTEIL_DER_LISTE = {"gesperrt": kern.GESPERRT, "erlaubt": kern.FREI, "unklar": kern.UNKLAR}
SPERR_WERKZEUGE = ("Read", "Edit", "Write")
MUSTER = re.compile(r"^\*\*/[^/]+$")
ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
KLASSEN_FELDER = ("id", "titel", "erkenner", "stichworte", "modellweg", "behandlung", "modell")
BEHANDLUNG = ("durchlassen", "umleiten", "pseudonymisieren", "anonymisieren", "verweigern")
MODELLWEGE = (0, 1, 2, 3, 4)
MODELL_FELDER = ("name", "modellweg", "litellm", "pruefung")
PRUEF_FELDER = ("paket", "region", "av_vertrag", "training_aus", "datum")
BESTAETIGT, ENTFAELLT = "bestätigt", "entfällt"
MODELLWEG_LOKAL = 4
# Parameter in litellm, deren Wert ein Zugang ist: nur als Verweis auf die Umgebung des Gateways.
# „tokens“ (max_tokens) zählt Wörter, keinen Zugang.
GEHEIM = re.compile(r"key|secret|token(?!s)|password|credential|authorization", re.IGNORECASE)
VERWEIS = re.compile(r"^os\.environ/[A-Za-z_][A-Za-z0-9_]*$")
MISTRAL_EU = "api.eu.mistral.ai"
MISTRAL_WEG = 2  # matrix.md, Plans: Mistral rechnet in Rechenzentren von US-Konzernen
BUDGET_FELDER = ("je_schluessel", "hoechstens", "zeitraum")
ZEITRAUM = re.compile(r"^[1-9][0-9]*(s|m|h|d|mo)$")  # Schreibweise von LiteLLM für budget_duration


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


def kann_unklar(regel: dict) -> bool:
    """Kann die Prüfung einer Hook-Regel unklar melden (ADR 0018)? Dann trägt sie die Liste `unklar`."""
    return regel.get("durchsetzung") == "hook" and bool(kern.PRUEFUNGEN.get(regel.get("pruefung"), {}).get("unklar"))


def _leer(wert) -> bool:
    return not isinstance(wert, str) or not wert.strip()


def pruefe(daten: dict) -> list[str]:
    """Alle Fehler eines Regelwerks, leer heißt gültig."""
    if daten.get("version") != 1:
        return ["version: 1 fehlt"]
    regeln = daten.get("regeln")
    if not isinstance(regeln, list) or not regeln:
        return ["regeln: keine Regeln"]
    fehler, gesehen = pruefe_gateway(daten) + pruefe_budget(daten), set()
    klassen = {k["id"]: k for k in daten.get("schutzklassen") or [] if isinstance(k, dict) and "id" in k}
    gateway_gueltig = not fehler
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
        fehler += [f"{wo}: {f}" for f in _pruefe_art(regel, art, daten, klassen if gateway_gueltig else None)]
    gebunden = [r.get("schutzklasse") for r in regeln if isinstance(r, dict) and r.get("durchsetzung") == "gateway"]
    for kid in klassen:
        if kid != grundklasse(daten) and gebunden.count(kid) != 1:
            fehler.append(f"Schutzklasse {kid}: braucht genau eine Regel mit durchsetzung gateway "
                          f"(hat {gebunden.count(kid)})")
    return fehler


def grundklasse(daten: dict) -> str | None:
    """Die eine Schutzklasse ohne Erkenner und Stichworte: gilt, wenn keine andere trifft."""
    ohne = [k.get("id") for k in daten.get("schutzklassen") or []
            if isinstance(k, dict) and not k.get("erkenner") and not k.get("stichworte")]
    return ohne[0] if len(ohne) == 1 else None


def namensformen(daten: dict) -> list[str]:
    """Was der Erkenner `person` sucht: je Person der ganze Name, Vor- und Nachname einzeln."""
    formen = []
    for person in daten.get("personen") or []:
        teile = [person.get("vorname"), person.get("nachname")] if isinstance(person, dict) else []
        if all(isinstance(t, str) and t.strip() for t in teile):
            vorname, nachname = (t.strip() for t in teile)
            formen += [f"{vorname} {nachname}", vorname, nachname]
    return list(dict.fromkeys(formen))


def _pruefe_personen(daten: dict) -> list[str]:
    personen = daten.get("personen", [])
    if not isinstance(personen, list):
        return ["personen: Liste mit vorname und nachname je Person"]
    return [f"personen: Eintrag {nr} braucht vorname und nachname" for nr, p in enumerate(personen, 1)
            if not isinstance(p, dict) or _leer(p.get("vorname")) or _leer(p.get("nachname"))]


def pruefe_gateway(daten: dict) -> list[str]:
    """Abschnitte `modelle`, `ausnahmen`, `personen` und `schutzklassen`. Ohne `schutzklassen` kein Gateway."""
    modelle, klassen = daten.get("modelle"), daten.get("schutzklassen")
    if modelle is None and klassen is None:
        return []
    fehler, wege = [], {}
    if modelle is not None and (not isinstance(modelle, list) or not modelle):
        return ["modelle: keine Modelle eingetragen (das Gateway erreicht nur eingetragene Modelle)"]
    for nr, modell in enumerate(modelle or [], 1):
        name = modell.get("name") if isinstance(modell, dict) else None
        wo = f"Modell {name or nr}"
        if _leer(name):
            fehler.append(f"{wo}: name fehlt")
            continue
        if name in wege:
            fehler.append(f"{wo}: name doppelt")
        fehler += [f"{wo}: {f}" for f in _pruefe_modell(modell)]
        wege[name] = modell.get("modellweg")
    ausnahmen = daten.get("ausnahmen", [])
    if not isinstance(ausnahmen, list) or any(_leer(a) for a in ausnahmen):
        fehler.append("ausnahmen: Liste von Zeichenketten")
    fehler += _pruefe_personen(daten)
    if not isinstance(klassen, list) or not klassen:
        return fehler + ["schutzklassen: keine Schutzklassen"]
    gesehen = set()
    for nr, klasse in enumerate(klassen, 1):
        kid = klasse.get("id") if isinstance(klasse, dict) else None
        wo = f"Schutzklasse {kid or nr}"
        if not isinstance(kid, str) or not ID.match(kid) or kid in gesehen:
            fehler.append(f"{wo}: id fehlt, doppelt oder nicht klein-mit-bindestrich")
            continue
        gesehen.add(kid)
        fehler += [f"{wo}: {f}" for f in _pruefe_klasse(klasse, wege, bool(namensformen(daten)))]
    if grundklasse(daten) is None:
        fehler.append("schutzklassen: genau eine Grundklasse ohne erkenner und stichworte nötig")
    return fehler


def _betrag(wert) -> bool:
    return isinstance(wert, (int, float)) and not isinstance(wert, bool) and wert > 0


def pruefe_budget(daten: dict) -> list[str]:
    """Abschnitt `budget`: was ein neuer Schlüssel im Gateway je Zeitraum ausgeben darf
    (`je_schluessel`) und was kein Schlüssel überschreiten darf (`hoechstens`). Fehlt er, legt das
    Gateway kein Budget fest."""
    if "budget" not in daten:
        return []
    budget = daten["budget"]
    if not isinstance(budget, dict):
        return [f"budget: Zuordnung mit {', '.join(BUDGET_FELDER)}"]
    fehler = [f"budget: unbekanntes Feld {f}" for f in budget if f not in BUDGET_FELDER]
    for feld in ("je_schluessel", "hoechstens"):
        if not _betrag(budget.get(feld)):
            fehler.append(f"budget: {feld} fehlt oder ist kein Betrag über 0")
    if not isinstance(budget.get("zeitraum"), str) or not ZEITRAUM.match(budget["zeitraum"]):
        fehler.append("budget: zeitraum fehlt oder nicht wie 30d, 7d, 24h, 1mo")
    if not fehler and budget["je_schluessel"] > budget["hoechstens"]:
        fehler.append("budget: je_schluessel darf nicht über hoechstens liegen")
    return fehler


def mit_gateway(daten: dict) -> bool:
    """Baut der Compiler ein Gateway? Nur mit Schutzklassen, und nur, wenn jede ihr Modell hat."""
    return bool(daten.get("schutzklassen")) and not ohne_modell(daten)


def wartet_auf_gateway(regel: dict, daten: dict) -> bool:
    """Eine Gateway-Regel eines Entwurfs: Ihre Wirkung gilt erst, wenn das Gateway steht."""
    return regel.get("durchsetzung") == "gateway" and not mit_gateway(daten)


def ohne_modell(daten: dict) -> list[str]:
    """Schutzklassen, die ein Modell brauchen und noch keines haben. Ist die Liste nicht leer, ist
    rules.yaml ein Entwurf: Der Compiler baut alles außer dem Gateway."""
    return [k["id"] for k in daten.get("schutzklassen") or []
            if k.get("behandlung") != "verweigern" and k.get("modell") is None]


def _pruefe_modell(modell: dict) -> list[str]:
    fehler = [f"unbekanntes Feld {f} (bekannt: {', '.join(MODELL_FELDER)})" for f in modell if f not in MODELL_FELDER]
    weg = modell.get("modellweg")
    if not _modellweg(weg):
        fehler.append("modellweg fehlt oder nicht 0 bis 4")
    elif weg == 0:
        fehler.append("Modellweg 0 (Verbraucher-Abo, kein AV-Vertrag) kommt nicht ins Gateway")
    elif weg > MISTRAL_WEG and str((modell.get("litellm") or {}).get("model", "")).startswith("mistral/"):
        fehler.append(f"Mistral zählt in matrix.md als Modellweg {MISTRAL_WEG}, nicht {weg}")
    litellm = modell.get("litellm")
    if not isinstance(litellm, dict) or _leer(litellm.get("model")):
        fehler.append("litellm.model fehlt")
    else:
        fehler += _pruefe_zugang(litellm)
        if _modellweg(weg) and weg >= 2:
            fehler += _pruefe_region(litellm)
    return fehler + _pruefe_pruefung(modell.get("pruefung"), weg)


def _pruefe_zugang(werte: dict, pfad: str = "litellm") -> list[str]:
    """Zugangsdaten nie im Klartext, auch nicht verschachtelt (Kopfzeilen); der Wert selbst erscheint
    in keiner Meldung."""
    fehler = []
    for feld, wert in werte.items():
        wo = f"{pfad}.{feld}"
        if GEHEIM.search(str(feld)) and not (isinstance(wert, str) and VERWEIS.match(wert)):
            fehler.append(f"{wo}: Zugangsdaten nur als Verweis os.environ/<NAME>, nie den Wert")
        elif isinstance(wert, dict):
            fehler += _pruefe_zugang(wert, wo)
    return fehler


def _pruefe_region(litellm: dict) -> list[str]:
    """EU-Wege (Modellweg 2 und höher), deren Region in den Feldern steht (plans.md, „Read“)."""
    ziel = litellm["model"]
    if ziel.startswith("mistral/"):
        adresse = urlparse(str(litellm.get("api_base", "")))
        if (adresse.scheme, adresse.hostname) != ("https", MISTRAL_EU):
            return [f"Mistral rechnet nur über api_base https://{MISTRAL_EU}/v1 sicher in der EU"]
    if ziel.startswith("bedrock/"):
        fehler = []
        if not str(litellm.get("aws_region_name", "")).startswith("eu-"):
            fehler.append("Bedrock braucht aws_region_name in der EU (etwa eu-central-1)")
        profil = ziel.split("/")[-1].split(".")[0]
        if profil in ("global", "us", "apac", "jp", "au", "ca", "us-gov"):
            fehler.append(f"Bedrock-Profil {profil}. rechnet außerhalb der EU, nimm das Profil eu.")
        return fehler
    return []


def _pruefe_pruefung(pruefung, weg) -> list[str]:
    """Der Prüfblock aus model-register: Region, AV-Vertrag, Training aus wie in ai-access."""
    if not isinstance(pruefung, dict):
        return [f"pruefung fehlt ({', '.join(PRUEF_FELDER)}; model-register)"]
    fehler = [f"pruefung: unbekanntes Feld {f} (bekannt: {', '.join(PRUEF_FELDER)})"
              for f in pruefung if f not in PRUEF_FELDER]
    for feld in ("paket", "region"):
        if _leer(pruefung.get(feld)):
            fehler.append(f"pruefung.{feld} fehlt")
    av = pruefung.get("av_vertrag")
    if av == ENTFAELLT and weg != MODELLWEG_LOKAL:
        fehler.append("pruefung.av_vertrag: entfällt nur lokal (Modellweg 4)")
    elif av not in (BESTAETIGT, ENTFAELLT):
        fehler.append("pruefung.av_vertrag nicht bestätigt: ohne AV-Vertrag kein Modell im Gateway")
    if pruefung.get("training_aus") not in (BESTAETIGT, ENTFAELLT):
        fehler.append("pruefung.training_aus nicht bestätigt: mit Training an kein Modell im Gateway")
    if not _datum(pruefung.get("datum")):
        fehler.append("pruefung.datum fehlt oder ist kein Tag JJJJ-MM-TT")
    return fehler


def _datum(wert) -> bool:
    if isinstance(wert, date):
        return True
    try:
        return isinstance(wert, str) and len(wert) == 10 and bool(date.fromisoformat(wert))
    except ValueError:
        return False


def _modellweg(wert) -> bool:
    return isinstance(wert, int) and not isinstance(wert, bool) and wert in MODELLWEGE


def _pruefe_klasse(klasse: dict, wege: dict, mit_personen: bool) -> list[str]:
    fehler = [f"unbekanntes Feld {f} (bekannt: {', '.join(KLASSEN_FELDER)})"
              for f in klasse if f not in KLASSEN_FELDER and f != "ersatz"]
    if _leer(klasse.get("titel")):
        fehler.append("titel fehlt")
    unbekannt = [e for e in klasse.get("erkenner", []) if e not in kette.ERKENNER_NAMEN]
    if unbekannt:
        fehler.append(f"erkenner unbekannt: {', '.join(map(str, unbekannt))} (bekannt: {', '.join(kette.ERKENNER_NAMEN)})")
    if kette.PERSON in klasse.get("erkenner", []) and not mit_personen:
        fehler.append("erkenner person braucht personen (Liste mit vorname und nachname)")
    if any(_leer(w) for w in klasse.get("stichworte", [])):
        fehler.append("stichworte: Liste von Zeichenketten")
    behandlung = klasse.get("behandlung")
    if behandlung not in BEHANDLUNG:
        return fehler + [f"behandlung fehlt oder unbekannt (erlaubt: {', '.join(BEHANDLUNG)})"]
    if "ersatz" in klasse:  # bis q62.7 die Behandlung, solange die Kette nicht ersetzen konnte
        fehler.append("ersatz gibt es nicht mehr: das Gateway pseudonymisiert und anonymisiert selbst")
    if behandlung == "verweigern":
        return fehler
    if not _modellweg(klasse.get("modellweg")):
        fehler.append("modellweg fehlt oder nicht 0 bis 4")
    modell = klasse.get("modell")
    if modell is None:  # Entwurf: das Modell trägt model-register ein, bis dahin kein Gateway
        return fehler
    if modell not in wege:
        fehler.append(f"modell {modell!r} ist nicht unter modelle eingetragen")
    elif _modellweg(wege[modell]) and _modellweg(klasse.get("modellweg")) and wege[modell] < klasse["modellweg"]:
        fehler.append(f"modell {modell} hat Modellweg {wege[modell]}, die Klasse verlangt mindestens {klasse['modellweg']}")
    return fehler


def _pruefe_art(regel: dict, art: str, daten: dict, klassen: dict | None) -> list[str]:
    """Fehler einer Regel. `klassen` ist None, wenn der Gateway-Teil schon Fehler hat: Dann
    bleiben Gateway-Regeln ungeprüft, bis er gültig ist."""
    fehler = []
    if art == "regel":
        if _leer(regel.get("text")):
            fehler.append("text fehlt")
        if _leer(regel.get("warum")):
            fehler.append("durchsetzung regel ohne warum (ADR 0017: begründen, warum keine stärkere Ebene greift)")
        return fehler
    if art == "gateway":
        if klassen is None:
            return fehler
        if regel.get("schutzklasse") not in klassen:
            return fehler + ["schutzklasse fehlt oder ist nicht unter schutzklassen eingetragen"]
        if regel["schutzklasse"] == grundklasse(daten):
            fehler.append("die Grundklasse trifft immer und trägt keine Regel")
        if "aktion" in regel and regel["aktion"] not in AKTIONEN:
            fehler.append(f"aktion unbekannt (erlaubt: {', '.join(AKTIONEN)})")
        if _leer(regel.get("meldung")):
            fehler.append("meldung fehlt")
    if art == "hook":
        if regel.get("aktion") not in HOOK_AKTIONEN:
            fehler.append(f"aktion fehlt oder unbekannt (erlaubt: {', '.join(HOOK_AKTIONEN)})")
        kann_fragen = regel.get("aktion") == FREIGABE or (regel.get("aktion") == "sperren" and kann_unklar(regel))
        if kann_fragen and _leer(regel.get("ohne_person")):
            fehler.append("ohne_person fehlt: Diese Regel kann nach einer Freigabe fragen und braucht den Weg, wenn "
                          "niemand freigeben kann")
        if regel.get("pruefung") not in kern.PRUEFUNGEN:
            fehler.append(f"pruefung fehlt oder unbekannt (bekannt: {', '.join(kern.PRUEFUNGEN)})")
        fehler += _pruefe_befehle(regel)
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
        if "unklar" in beispiele and not kann_unklar(regel):
            fehler.append("beispiele.unklar: Diese Prüfung meldet nie unklar")
        for seite in ("gesperrt", "erlaubt", *(["unklar"] if kann_unklar(regel) else [])):
            faelle = beispiele.get(seite)
            if not isinstance(faelle, list) or not faelle:
                fehler.append(f"erzwungen ohne beispiele.{seite} (ADR 0017 und 0018: ein Test je Urteil)")
            elif not fehler:
                fehler += _probe(regel, seite, faelle, daten, klassen)
    return fehler


def _pruefe_befehle(regel: dict) -> list[str]:
    """Das Feld `befehle` (q62.31): Pflicht für eine Prüfung, die es liest (prod-deploy), sonst verboten. Jeder Eintrag ist
    ein einzelner Befehl ohne Verkettung, Umleitung oder Variable, so wie die Person ihn eintippt."""
    braucht = bool(kern.PRUEFUNGEN.get(regel.get("pruefung"), {}).get("befehle"))
    befehle = regel.get("befehle")
    if not braucht:
        return ["befehle: Diese Prüfung liest keine Befehle"] if "befehle" in regel else []
    if not isinstance(befehle, list) or not befehle:
        return ["befehle fehlt: Liste der Befehle, mit denen die Firma auf Prod ausliefert (etwa terraform apply)"]
    return [f"befehle: {b!r} ist kein einzelner Befehl (ohne ; && | > und $)" for b in befehle
            if not isinstance(b, str) or kern.einfache_woerter(b) is None]


def _probe(regel: dict, seite: str, faelle: list, daten: dict, klassen: dict) -> list[str]:
    """Führt die Beispiele einer erzwungenen Regel aus: Ein Beispiel, das nicht hält, macht die
    Wirkung „erzwungen“ unwahr, also lehnt der Compiler ab."""
    fehler = []
    if regel["durchsetzung"] == "gateway":
        for fall in faelle:
            if not isinstance(fall, dict) or not isinstance(fall.get("text"), str):
                fehler.append(f"beispiele.{seite}: {fall!r} ist kein Fall mit text")
            elif gateway_trifft(klassen[regel["schutzklasse"]], fall["text"], daten) != (seite == "gesperrt"):
                fehler.append(f"beispiele.{seite}: {fall!r} hält nicht")
        return fehler
    for aufruf in faelle:
        if not isinstance(aufruf, dict) or not isinstance(aufruf.get("werkzeug"), str):
            fehler.append(f"beispiele.{seite}: {aufruf!r} ist kein Aufruf mit werkzeug")
            continue
        if regel["durchsetzung"] == "hook":
            haelt = kern.urteil(regel["pruefung"], aufruf, regel) == URTEIL_DER_LISTE[seite]
        else:
            haelt = sperre_trifft(regel, aufruf) == (seite == "gesperrt")
        if not haelt:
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


def gateway_trifft(klasse: dict, text: str, daten: dict) -> bool:
    """Trifft die Schutzklasse den Text? Dieselben Erkenner wie in der Kette."""
    return bool(kette.zaehle(text, klasse.get("erkenner", []), klasse.get("stichworte", []),
                             daten.get("ausnahmen", []), namensformen(daten)))


def sperre_trifft(regel: dict, aufruf: dict) -> bool:
    """Bildet die Sperrliste von Claude Code für die Form `**/<name>` nach: gleiches Werkzeug und
    der Dateiname passt in beliebiger Tiefe. Nur für die Beispiele der Regel gedacht."""
    sperre = regel["sperre"]
    if aufruf.get("werkzeug") != sperre["werkzeug"]:
        return False
    name = Path(aufruf.get("pfad") or "").name
    return any(fnmatch.fnmatchcase(name, m[3:]) for m in sperre["muster"])
