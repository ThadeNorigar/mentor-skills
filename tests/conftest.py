"""Gemeinsam für alle Tests: kein Test schreibt in den echten Konfigurationsordner des Nutzers.

Der Harvest-Zugang liegt seit mentor-skills-83b.17 unter `$XDG_CONFIG_HOME/mentor-skills/` (Windows `%APPDATA%`);
jeder Test bekommt dafür einen eigenen Ordner unter tmp_path.
"""

import pytest


@pytest.fixture(autouse=True)
def eigener_konfigurationsordner(tmp_path_factory, monkeypatch):
    ordner = tmp_path_factory.mktemp("konfig")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(ordner))
    monkeypatch.setenv("APPDATA", str(ordner))
    monkeypatch.delenv("BACKOFFICE_HARVEST_API", raising=False)
    return ordner


# --- Zählung der echten Läufe für den Bericht des Gesamtlaufs (mentor-skills-q62.14) ---------------------------------
# Jeder Test mit Marker docker oder modell zählt je Datei nach .lauf/ende-zu-ende/laeufe.json; Dateien aus früheren
# Sitzungen bleiben stehen, eine neu gelaufene Datei ersetzt ihre alte Zählung. scripts/ende_zu_ende.py liest sie.
ECHT = ("docker", "modell")
_ZAEHLUNG: dict[str, dict[str, int]] = {}


def pytest_runtest_logreport(report):
    if not any(m in report.keywords for m in ECHT):
        return
    if report.when == "call" or (report.when == "setup" and not report.passed):
        # Gewaltlauf und Gesamtlauf teilen sich eine Datei, laufen aber getrennt: eigener Schlüssel je Marker
        datei = report.nodeid.split("::")[0] + (" (Gewaltlauf)" if "modell" in report.keywords else "")
        art = "bestanden" if report.passed else "uebersprungen" if report.skipped else "rot"
        zaehlung = _ZAEHLUNG.setdefault(datei, {"bestanden": 0, "rot": 0, "uebersprungen": 0})
        zaehlung[art] += 1


def pytest_sessionfinish(session):
    if not _ZAEHLUNG:
        return
    import json
    from pathlib import Path

    datei = Path(__file__).resolve().parent.parent / ".lauf" / "ende-zu-ende" / "laeufe.json"
    datei.parent.mkdir(parents=True, exist_ok=True)
    alt = json.loads(datei.read_text(encoding="utf-8")) if datei.exists() else {}
    datei.write_text(json.dumps({**alt, **_ZAEHLUNG}, indent=1), encoding="utf-8")
