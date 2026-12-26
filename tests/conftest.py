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
