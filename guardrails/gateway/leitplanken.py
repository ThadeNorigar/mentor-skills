"""LiteLLM-Callback der Leitplanken: die Gateway-Kette als eigener CustomLogger.

LiteLLM lädt die Datei aus der erzeugten `config.yaml` (`callbacks: ["leitplanken.pruefkette"]`),
neben ihr liegen `kette.py`, `pseudonym.py` und `kette.json`. Getestet gegen das Abbild
`ghcr.io/berriai/litellm:v1.108.33` (tests/test_gateway_docker.py), nicht über die eingebaute
Presidio-Guardrail: Die verwirft auf `/v1/messages` jede Textänderung (Recherche
docs/research/2026-12-22-hooks-codex-opencode-litellm.md, Abschnitt 5).

- `async_pre_call_hook` ordnet ein, setzt `data["model"]` und verweigert mit HTTP 400 und einem
  Satz für den Nutzer, bevor etwas den Anbieter erreicht. Jeder Fehler der Prüfung verweigert.
- Umleiten nur auf ein Modell, das der Schlüssel nutzen darf: LiteLLM prüft die Modellrechte vor
  dem Hook auf das angefragte Modell und danach nicht mehr. Die Prüfung hier nimmt dieselbe
  Funktion, mit der LiteLLM Ausweichmodelle prüft.
- Pseudonymisieren: Kennungen und Namen der Personenliste werden in der Anfrage zu Platzhaltern,
  Antwort und Strom zurückübersetzt (pseudonym.py). Die Zuordnung lebt nur im Speicher, bis die
  Antwort fertig ist. Anonymisieren: Zählmarken, nichts zurück, keine Zuordnung. Findet die Kette nach
  dem Ersetzen noch einen Wert, wird verweigert; jeder Fehler beim Ersetzen verweigert auch.
- Protokoll ohne Inhalt: eine Zeile bei der Einordnung, eine am Ende (ohne Streaming im Erfolgs-
  Hook, mit Streaming am Ende des Stroms, weil der Erfolgs-Hook dort nicht läuft).
- Token zählen nur im Haus: `/v1/messages/count_tokens` und `/v1/responses/input_tokens` rufen in
  LiteLLM den Zählendpunkt des Anbieters, ohne `pre_call_hook`, also an der Kette vorbei. Beim Laden
  stellt die Datei das Zählen auf den lokalen Zähler um; gelingt das nicht, startet das Gateway nicht.

Gebunden an den Abbild-Tag: `_is_fallback_model_authorized` und `count_request_tokens` sind innere
Funktionen von LiteLLM. Ein neuer Tag gilt erst, wenn tests/test_gateway_docker.py mit ihm grün ist.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
if str(HIER) not in sys.path:
    sys.path.insert(0, str(HIER))

import kette  # noqa: E402
import pseudonym  # noqa: E402

try:
    from litellm.integrations.custom_logger import CustomLogger
except ImportError:  # außerhalb des Gateways (Tests ohne LiteLLM)
    CustomLogger = object

try:
    from fastapi import HTTPException
except ImportError:
    class HTTPException(Exception):  # noqa: N818 - gleiche Form wie bei FastAPI
        def __init__(self, status_code: int, detail=None):
            super().__init__(detail)
            self.status_code, self.detail = status_code, detail

MAX_ZUORDNUNGEN = 10_000  # offene Anfragen mit Pseudonymisierung; die älteste fällt zuerst
MELDUNG_ERSETZEN = ("Leitplanken: Das Gateway konnte nicht alle Personendaten ersetzen, Anfrage verweigert. "
                    "Melde das der IT.")
MELDUNG_FEHLER = "Leitplanken: Prüfung im Gateway fehlgeschlagen, Anfrage verweigert. Melde das der IT."
MELDUNG_PROTOKOLL = ("Leitplanken: Das Gateway kann sein Protokoll nicht schreiben, ohne Nachweis geht keine "
                     "Anfrage hinaus. Melde das der IT.")
MELDUNG_RECHTE = ("Die Schutzklasse {klasse} verlangt das Modell {modell}, und das darf dein Schlüssel "
                  "nicht nutzen (Leitplanken); bitte die IT, es deinem Schlüssel freizugeben.")


async def litellm_modellrechte(schluessel, modell: str) -> bool:
    """Darf der Schlüssel das Modell rufen? Dieselbe Prüfung wie für Ausweichmodelle in LiteLLM
    (Schlüssel, Team, Mitglied, Projekt)."""
    from litellm.proxy.auth.user_api_key_auth import _is_fallback_model_authorized
    from litellm.proxy.proxy_server import llm_router, prisma_client

    return await _is_fallback_model_authorized(
        model=modell, valid_token=schluessel,
        llm_model_list=llm_router.model_list if llm_router is not None else None,
        llm_router=llm_router, prisma_client=prisma_client)


def zaehle_nur_im_haus() -> None:
    """Zwingt jeden Token-Zähler des Gateways auf den lokalen Zähler (`call_endpoint=False`)."""
    from litellm.proxy import proxy_server

    original = proxy_server.count_request_tokens
    if getattr(original, "leitplanken", False):
        return

    async def lokal(*args, **kwargs):
        if len(args) > 1:
            args = (args[0], False, *args[2:])
        else:
            kwargs["call_endpoint"] = False
        return await original(*args, **kwargs)

    lokal.leitplanken = True
    proxy_server.count_request_tokens = lokal


class Pruefkette(CustomLogger):
    def __init__(self, stand: dict | None = None, modellrechte=None):
        super().__init__()
        self.stand = stand if stand is not None else json.loads((HIER / "kette.json").read_text(encoding="utf-8"))
        self.modellrechte = modellrechte or litellm_modellrechte
        self.salz = os.urandom(32)  # Platzhalter fest, solange das Gateway läuft; nie gespeichert
        self.zuordnungen: dict = {}  # Anfrage -> pseudonym.Zuordnung, nur im Speicher

    def _schreibe(self, zeile: dict) -> bool:
        if kette.schreibe(self.stand["protokoll"], zeile):
            return True
        print(f"Leitplanken: Protokoll {self.stand['protokoll']} nicht schreibbar", file=sys.stderr)
        return False

    async def _entscheide(self, schluessel, data: dict, call_type: str) -> dict:
        ergebnis = kette.entscheide(data, call_type, self.stand)
        if ergebnis["ergebnis"] == kette.UMGELEITET and not await self.modellrechte(schluessel, ergebnis["modell"]):
            klasse = next(k for k in self.stand["schutzklassen"] if k["id"] == ergebnis["schutzklasse"])
            ergebnis = _verweigert(ergebnis, MELDUNG_RECHTE.format(klasse=klasse["titel"], modell=ergebnis["modell"]),
                                   "modellrecht-fehlt")
        return ergebnis

    def _ersetze(self, data: dict, call_type: str, behandlung: str) -> dict[str, int]:
        """Ersetzt Kennungen und Namen in der Anfrage. Pseudonymisieren: Die Zuordnung bleibt bis zum
        Ende der Antwort; ohne Kennung der Anfrage keine Zuordnung, also keine Anfrage (fail-closed).
        Anonymisieren: Zählmarken, die Zählung wird verworfen."""
        pseudonymisieren = behandlung == "pseudonymisieren"
        if pseudonymisieren and not data.get("litellm_call_id"):
            raise KeyError("litellm_call_id")
        zuordnung = pseudonym.Zuordnung(self.salz) if pseudonymisieren else pseudonym.Zaehlung()
        funde = kette.fundstellen(kette.inhalt(data, call_type), self.stand)
        ersetzt = pseudonym.ersetze(data, funde, zuordnung.platzhalter, kette.intern(data, call_type))
        if kette.fundstellen(kette.inhalt(data, call_type), self.stand):
            raise Nachpruefung
        if ersetzt and pseudonymisieren:
            while len(self.zuordnungen) >= MAX_ZUORDNUNGEN:  # Anfragen ohne Ende-Hook (Abbruch vor dem Strom)
                self.zuordnungen.pop(next(iter(self.zuordnungen)))
            self.zuordnungen[_anfrage(data)] = zuordnung
        return ersetzt

    async def async_pre_call_hook(self, user_api_key_dict, cache, data: dict, call_type):
        ersetzt, ergebnis = None, None
        try:
            ergebnis = await self._entscheide(user_api_key_dict, data, str(call_type))
            if ergebnis["behandlung"] in kette.ERSETZEN and ergebnis["ergebnis"] != kette.VERWEIGERT:
                ersetzt = self._ersetze(data, str(call_type), ergebnis["behandlung"])
        except Nachpruefung:
            ersetzt = None
            ergebnis = _verweigert(ergebnis, MELDUNG_ERSETZEN, "ersetzen-unvollstaendig")
        except Exception as fehler:  # noqa: BLE001 - fail-closed
            ergebnis = kette.verweigerung(MELDUNG_FEHLER, behandlung=f"fehler:{type(fehler).__name__}")
            self.zuordnungen.pop(_anfrage(data), None)
        mehr = {"ersetzt": ersetzt} if ersetzt is not None else {}
        geschrieben = self._schreibe(kette.eintrag("einordnung", data.get("litellm_call_id"), str(call_type),
                                                   user_api_key_dict, ergebnis, **mehr))
        if not geschrieben:
            ergebnis = kette.verweigerung(MELDUNG_PROTOKOLL)
        if ergebnis["ergebnis"] == kette.VERWEIGERT:
            self.zuordnungen.pop(_anfrage(data), None)
            sperre = HTTPException(status_code=400, detail={"error": ergebnis["meldung"]})
            sperre.leitplanken = True
            raise sperre
        data["model"] = ergebnis["modell"]
        return data

    def _ende(self, data: dict, schluessel, status: str) -> None:
        self.zuordnungen.pop(_anfrage(data or {}), None)
        self._schreibe(kette.eintrag("ende", (data or {}).get("litellm_call_id"), None, schluessel,
                                     modell=(data or {}).get("model"), status=status))

    async def async_post_call_success_hook(self, data: dict, user_api_key_dict, response):
        zuordnung = self.zuordnungen.get(_anfrage(data or {}))
        try:
            if zuordnung is not None:
                response = zuordnung.ganz(response)
        finally:
            self._ende(data, user_api_key_dict, "ok")
        return response

    async def async_post_call_failure_hook(self, request_data: dict, original_exception, user_api_key_dict,
                                           traceback_str=None):
        if not getattr(original_exception, "leitplanken", False):
            self._ende(request_data, user_api_key_dict, "fehler")

    async def async_post_call_streaming_iterator_hook(self, user_api_key_dict, response, request_data: dict):
        zuordnung = self.zuordnungen.get(_anfrage(request_data or {}))
        try:
            if zuordnung is None:
                async for brocken in response:
                    yield brocken
            else:
                rueck = zuordnung.strom()
                async for brocken in response:
                    for neu in rueck.brocken(brocken):
                        yield neu
                for neu in rueck.ende():
                    yield neu
        except BaseException:
            self._ende(request_data, user_api_key_dict, "abgebrochen")
            raise
        self._ende(request_data, user_api_key_dict, "ok")


def _verweigert(ergebnis: dict, meldung: str, behandlung: str) -> dict:
    """Verweigerung, die Schutzklasse, Regel und Treffer der Einordnung im Protokoll behält."""
    return kette.verweigerung(meldung, **{k: v for k, v in ergebnis.items()
                                          if k not in ("ergebnis", "meldung", "modell", "behandlung")},
                              behandlung=behandlung)


class Nachpruefung(Exception):
    """Nach dem Ersetzen findet die Kette noch einen Wert in der Anfrage."""


def _anfrage(data: dict):
    return data.get("litellm_call_id")


if CustomLogger is not object:  # im Gateway: ohne diese Umstellung kein Start (fail-closed)
    zaehle_nur_im_haus()
pruefkette = Pruefkette()
