"""Architekturkarte der Leitplanken docs/leitplanken-karte.html (mentor-skills-q62.24) gegen den Code.

Die Karte trägt ihre Daten als JSON-Block `<script type="application/json" id="architektur-daten">`: Stationen mit
Dateien, Zielpfaden und Skills, dazu die Pfeile. Geprüft wird gegen den Compiler, nicht gegen eine Liste im Test:
Das Regelpaket entsteht im Test frisch aus der Beispielfirma, die Zielpfade kommen aus `compiler.ZIELE`, die
Protokolle aus den Konstanten und dem Quelltext von Selbsttest und Regelstand. So veraltet die Karte nicht still.
"""

import copy
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from guardrails import compiler  # noqa: E402

KARTE = ROOT / "docs" / "leitplanken-karte.html"
BEISPIEL = ROOT / "guardrails" / "beispiele" / "nordlicht-gmbh" / "rules.yaml"
GATEWAY = "https://ki-gateway.nordlicht.example"
STATIONEN = {"regeln", "compiler", "paket", "rechner", "gateway", "anbieter", "protokolle", "nachweis"}


def daten(text: str | None = None) -> dict:
    text = KARTE.read_text(encoding="utf-8") if text is None else text
    m = re.search(r'<script type="application/json" id="architektur-daten">(.*?)</script>', text, re.DOTALL)
    assert m, "JSON-Block architektur-daten fehlt"
    return json.loads(m.group(1))


@pytest.fixture(scope="module")
def paket(tmp_path_factory) -> set[str]:
    """Jede Datei des Regelpakets, so wie der Compiler es heute baut, dazu stand.json aus dem Skill rollout."""
    ziel = tmp_path_factory.mktemp("paket")
    compiler.kompiliere(BEISPIEL, ziel, gateway=GATEWAY)
    return {p.relative_to(ziel).as_posix() for p in ziel.rglob("*") if p.is_file()} | {compiler.STAND}


def zielpfade() -> dict[str, str]:
    return {**compiler.ZIELE, "hook/": compiler.INSTALLPFAD.rstrip("/") + "/", "gateway/": compiler.GATEWAY_ZIEL}


def protokolle() -> set[str]:
    """Hook und Gateway schreiben an ihre Konstanten; Selbsttest und Regelstand neben das Protokoll des Hooks."""
    quelle = "".join((ROOT / "guardrails" / "hook" / n).read_text(encoding="utf-8") for n in compiler.HOOK_DATEIEN)
    daneben = set(re.findall(r'with_name\("([a-z]+\.jsonl)"\)', quelle))
    assert daneben, "Selbsttest und Regelstand schreiben nicht mehr neben das Protokoll: Prüfung anpassen"
    ordner = compiler.PROTOKOLL.rsplit("/", 1)[0]
    return {compiler.PROTOKOLL, compiler.GATEWAY_PROTOKOLL, *(f"{ordner}/{n}" for n in daneben)}


def guardrails_skills() -> set[str]:
    """Skills unter skills/guardrails; den Einstieg guardrails nennt die Karte so, wie man ihn aufruft."""
    namen = {p.parent.name for p in (ROOT / "skills" / "guardrails").glob("*/SKILL.md")}
    return {"/guardrails" if n == "guardrails" else n for n in namen}


def abweichungen(d: dict, paket: set[str]) -> list[str]:
    """Alles, worin die Karte vom Code abweicht; leer heißt: Die Karte stimmt."""
    fehler = []
    st = {s["id"]: s for s in d["stationen"]}

    def dateien(sid: str) -> dict[str, dict]:
        return {f["pfad"]: f for f in st.get(sid, {}).get("dateien", [])}

    if set(st) != STATIONEN:
        fehler.append(f"Stationen {sorted(set(st) ^ STATIONEN)}")
    for s in d["stationen"]:
        for k in ("titel", "kurz", "text"):
            if not s.get(k):
                fehler.append(f"{s['id']}: {k} fehlt")
        if not all(isinstance(s.get(k), int) for k in ("x", "y", "w", "h")):
            fehler.append(f"{s['id']}: Lage auf der Karte fehlt")
    im_paket = set(dateien("paket"))
    fehler += [f"Paket: {p} fehlt auf der Karte" for p in sorted(paket - im_paket)]
    fehler += [f"Paket: {p} gibt es nicht" for p in sorted(im_paket - paket)]
    ziele = {f["pfad"]: f["ziel"] for s in d["stationen"] for f in s.get("dateien", []) if "ziel" in f}
    for teil, ort in zielpfade().items():
        if teil not in ziele:
            fehler.append(f"Zielpfad von {teil} fehlt")
        elif ziele[teil] != ort:
            fehler.append(f"Zielpfad von {teil}: {ziele[teil]} statt {ort}")
    fehler += [f"Zielpfad von {t} gibt es nicht" for t in sorted(set(ziele) - set(zielpfade()))]
    if dateien("gateway").get("gateway/", {}).get("ziel_allein") != compiler.EINZELPLATZ_GATEWAY_ZIEL:
        fehler.append("Zielpfad von gateway/ allein weicht von compiler.EINZELPLATZ_GATEWAY_ZIEL ab")
    if "~/" + compiler.SCHLUESSEL not in dateien("rechner"):
        fehler.append("Schlüssel der Person fehlt beim Rechner")
    geschrieben = set(dateien("protokolle"))
    fehler += [f"Protokoll {p} fehlt" for p in sorted(protokolle() - geschrieben)]
    fehler += [f"Protokoll {p} gibt es nicht" for p in sorted(geschrieben - protokolle())]
    genannt = [k for s in d["stationen"] for k in s.get("skills", [])]
    for name in sorted(guardrails_skills()):
        if genannt.count(name) != 1:
            fehler.append(f"Skill {name} steht {genannt.count(name)}-mal auf der Karte")
    fehler += [f"Skill {k} gibt es nicht" for k in sorted(set(genannt) - guardrails_skills())]
    for k in d["kanten"]:
        for ende in (k["von"], k["nach"]):
            if ende not in st:
                fehler.append(f"Pfeil zu unbekannter Station {ende}")
    return fehler


def test_karte_stimmt_mit_dem_code(paket):
    assert abweichungen(daten(), paket) == []


def _ohne(d: dict, sid: str, pfad: str) -> dict:
    d = copy.deepcopy(d)
    s = next(s for s in d["stationen"] if s["id"] == sid)
    s["dateien"] = [f for f in s["dateien"] if f["pfad"] != pfad]
    return d


def test_fehlerfall_zielpfad_fehlt(paket):
    teil = next(iter(compiler.ZIELE))
    d = daten()
    sid = next(s["id"] for s in d["stationen"] for f in s.get("dateien", []) if f["pfad"] == teil and "ziel" in f)
    assert f"Zielpfad von {teil} fehlt" in abweichungen(_ohne(d, sid, teil), paket)


def test_fehlerfall_zielpfad_falsch(paket):
    d = daten()
    f = next(f for s in d["stationen"] for f in s.get("dateien", []) if f.get("pfad") == "hook/" and "ziel" in f)
    f["ziel"] = "/opt/anderswo/"
    assert any(a.startswith("Zielpfad von hook/: /opt/anderswo/") for a in abweichungen(d, paket))


def test_fehlerfall_neue_datei_im_paket(paket):
    """Baut der Compiler eine neue Datei, fällt die Karte auf, bis sie die Datei nennt."""
    assert "Paket: neu/datei.json fehlt auf der Karte" in abweichungen(daten(), paket | {"neu/datei.json"})


def test_fehlerfall_datei_gibt_es_nicht_mehr(paket):
    weg = "hook/regelstand.py"
    assert f"Paket: {weg} gibt es nicht" in abweichungen(daten(), paket - {weg})


def test_fehlerfall_skill_fehlt_und_pfeil_ins_leere(paket):
    d = daten()
    for s in d["stationen"]:
        s["skills"] = [k for k in s.get("skills", []) if k != "audit"]
    d["kanten"].append({"von": "paket", "nach": "drucker", "text": "x"})
    fehler = abweichungen(d, paket)
    assert "Skill audit steht 0-mal auf der Karte" in fehler
    assert "Pfeil zu unbekannter Station drucker" in fehler


def test_fehlerfall_einzelplatz_ziel_falsch(paket):
    d = daten()
    f = next(f for s in d["stationen"] if s["id"] == "gateway" for f in s["dateien"] if f["pfad"] == "gateway/")
    f["ziel_allein"] = "irgendwo"
    assert "Zielpfad von gateway/ allein weicht von compiler.EINZELPLATZ_GATEWAY_ZIEL ab" in abweichungen(d, paket)


def test_fehlerfall_protokoll_fehlt(paket):
    d = _ohne(daten(), "protokolle", compiler.GATEWAY_PROTOKOLL)
    assert f"Protokoll {compiler.GATEWAY_PROTOKOLL} fehlt" in abweichungen(d, paket)


def test_html_rahmen():
    text = KARTE.read_text(encoding="utf-8")
    assert text.startswith("<!doctype html>")
    for needle in ('<html lang="de">', '<meta charset="utf-8">', 'name="viewport"', "<title>", "prefers-color-scheme"):
        assert needle in text, needle
    assert not re.search(r'<(script|link|img)[^>]+(src|href)="https?://', text), "alles inline, nichts von außen"


def test_karte_siezt_ausser_in_zitaten():
    """Wie die Landkarte in der Sie-Form (Entscheidung Adrian 02.01.2027), damit sie später öffentlich werden kann.
    Meldungen der Leitplanken an die Person stehen in „…“ und dürfen duzen."""
    text = re.sub(r"„[^“]*“", "", KARTE.read_text(encoding="utf-8"))
    assert re.findall(r"\b(?:du|dich|dir|dein\w*)\b", text, re.IGNORECASE) == []


def test_kaesten_kommen_nur_aus_dem_datenblock():
    """Das Skript zeichnet Stationen und Pfeile aus dem Datenblock; im HTML steht kein hart verdrahteter Kasten."""
    text = KARTE.read_text(encoding="utf-8")
    skript = text.split('<script id="karte-skript">', 1)[1]
    assert "architektur-daten" in skript and "<rect" not in text.split('<script id="karte-skript">', 1)[0]
