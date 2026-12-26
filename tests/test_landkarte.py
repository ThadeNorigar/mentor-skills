"""Landkarte docs/landkarte.html (mentor-skills-nn1) gegen den Ist-Stand der Skills.

Die Karte trägt ihre Daten als JSON-Block `<script type="application/json" id="skills-data">`.
Geprüft wird: jeder Skill-Ordner erscheint genau einmal, kein Skill ist erfunden, und die
Aufrufe auf der Karte stimmen mit den Aufrufzeilen der SKILL.md überein.
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
KARTE = ROOT / "docs" / "landkarte.html"
CALL = re.compile(r'Skill tool with\s+"([a-z-]+)"')


def skill_folders() -> dict[str, Path]:
    return {p.parent.name: p.parent for p in sorted((ROOT / "skills").glob("*/*/SKILL.md"))}


def karte() -> dict:
    text = KARTE.read_text(encoding="utf-8")
    m = re.search(r'<script type="application/json" id="skills-data">(.*?)</script>', text, re.DOTALL)
    assert m, "JSON-Block skills-data fehlt"
    return json.loads(m.group(1))


def test_html_rahmen():
    text = KARTE.read_text(encoding="utf-8")
    assert text.startswith("<!doctype html>")
    for needle in ('<html lang="de">', '<meta charset="utf-8">', 'name="viewport"', "<title>"):
        assert needle in text, needle
    assert not re.search(r'<(script|link)[^>]+(src|href)="https?://', text), "alles inline, nichts von außen"


def test_jeder_skill_genau_einmal():
    data = karte()
    ids = [s["id"] for s in data["skills"]]
    assert len(ids) == len(set(ids)), "Skill doppelt auf der Karte"
    assert set(ids) == set(skill_folders()), "Karte und skills/*/ weichen ab"


def test_bereich_wie_ordner():
    folders = skill_folders()
    area = {"base": "basis", "assistant": "assistent", "coach": "coach", "guardrails": "leitplanken", "backoffice": "backoffice"}
    for s in karte()["skills"]:
        assert s["bereich"] == area[folders[s["id"]].parent.name], s["id"]


@pytest.mark.parametrize("name", sorted(skill_folders()))
def test_aufrufe_wie_skill_md(name):
    skill = {s["id"]: s for s in karte()["skills"]}[name]
    text = (skill_folders()[name] / "SKILL.md").read_text(encoding="utf-8")
    calls = set(CALL.findall(text)) - {name}
    fremd = {f["id"] for f in karte()["fremd"]}
    assert set(skill.get("ruft", [])) == calls - fremd, name
    # Fremd-Skills: jede Aufrufzeile steht auf der Karte; data nutzt xlsx über setup/tools.md ohne Aufrufzeile.
    assert calls & fremd <= set(skill.get("nutzt", [])), name


def test_jeder_skill_hat_text_und_rolle():
    for s in karte()["skills"]:
        for key in ("titel", "zweck", "start", "kat"):
            assert s.get(key) not in (None, ""), f"{s['id']}: {key} fehlt"
        assert s["kat"] in {"einrichtung", "einstieg", "coach", "assistent", "baustein", "leitplanken"}, s["id"]
        assert (s["kat"] == "baustein") == bool(s.get("baustein")), s["id"]
        if s["kat"] == "einstieg":
            assert s.get("einstieg") and s["start"] == "/" + s["id"], s["id"]


def test_jeder_skill_steht_genau_einmal_auf_dem_flowchart():
    """Die Knoten der Landkarte stehen im Skript (Array N); jeder Skill und Fremd-Skill genau einmal."""
    text = KARTE.read_text(encoding="utf-8")
    data = karte()
    for s in data["skills"]:
        assert len(re.findall(r'\{id:"%s",s:"%s"' % (s["id"], s["id"]), text)) == 1, s["id"]
    for f in data["fremd"]:
        assert len(re.findall(r'\{id:"%s",f:"%s"' % (f["id"], f["id"]), text)) == 1, f["id"]


def test_karte_siezt_ausser_in_zitaten():
    """Die Karte ist öffentlich unter adrianphilipp.de/einstieg/landkarte (Mentor, mentor-av3) und
    siezt wie die Einstiegsseite. Duzen bleibt nur in „…“: Das sind Sätze der Nutzer an die KI."""
    text = re.sub(r"„[^“]*“", "", KARTE.read_text(encoding="utf-8"))
    treffer = re.findall(r"\b(?:du|dich|dir|dein\w*)\b", text, re.IGNORECASE)
    assert treffer == [], treffer


def test_geplantes_ist_noch_nicht_gebaut_und_steht_auf_der_karte():
    """Geplante Skills (Mail, Backoffice) zeigt die Karte gestrichelt. Sobald es den Ordner unter
    skills/ gibt, gehört der Eintrag aus "geplant" zu "skills"."""
    text = KARTE.read_text(encoding="utf-8")
    gebaut = set(skill_folders())
    for g in karte()["geplant"]:
        assert g["id"] not in gebaut, f"{g['id']} ist gebaut: aus 'geplant' nach 'skills' verschieben"
        for key in ("titel", "start", "zweck", "stand"):
            assert g.get(key), f"{g['id']}: {key} fehlt"
        assert len(re.findall(r'\{id:"%s",g:"%s"' % (g["id"], g["id"]), text)) == 1, g["id"]


def test_einbettung_vertrag_fuer_mentor():
    """Mentor (/einstieg/landkarte, mentor-3fr) bettet die Karte in sein Layout ein. Es nimmt den
    Stil mit id landkarte-stil, den Inhalt zwischen den Markern ohne den Teil nur-allein und das
    Skript mit id landkarte-skript. Diese Stellen gibt es genau einmal und in dieser Reihenfolge."""
    text = KARTE.read_text(encoding="utf-8")
    marken = ['<style id="landkarte-stil">', "<!-- landkarte:anfang -->", '<div class="landkarte" id="landkarte-app">',
              "<!-- nur-allein -->", "<!-- /nur-allein -->", 'id="skills-data"', "<!-- landkarte:ende -->",
              '<script id="landkarte-skript">']
    stellen = []
    for m in marken:
        assert text.count(m) == 1, m
        stellen.append(text.index(m))
    assert stellen == sorted(stellen), "Reihenfolge der Marker"
    allein = text[text.index("<!-- nur-allein -->"):text.index("<!-- /nur-allein -->")]
    assert 'id="themeBtn"' in allein and text.count('id="themeBtn"') == 1, "Hell/Dunkel nur in der Einzeldatei"


def test_stil_wirkt_nur_unter_landkarte():
    """Eingebettet darf der Stil der Karte nichts außerhalb von .landkarte treffen."""
    text = KARTE.read_text(encoding="utf-8")
    stil = text.split('<style id="landkarte-stil">', 1)[1].split("</style>", 1)[0]
    stil = re.sub(r"/\*.*?\*/", "", stil, flags=re.DOTALL)
    selektoren = re.findall(r"([^{}]+)\{[^{}]*\}", re.sub(r"@media[^{]+\{", "", stil))
    assert selektoren
    for sel in selektoren:
        for teil in sel.split(","):
            assert teil.strip().startswith(".landkarte"), teil.strip()


BEREICH = re.compile(r'\{bereich:"([a-z]+)",plugin:"([a-z-]+)",titel:"[^"]*",x:(\d+),y:(\d+),w:(\d+),h:(\d+)')
KNOTEN = re.compile(r'\{id:"([a-z-]+)",s:"[a-z-]+",x:(\d+),y:(\d+),w:(\d+),h:(\d+)')


def bereiche(text: str) -> dict[str, tuple]:
    """Rahmen der Plugins auf der Karte (Array RAHMEN im Skript): bereich -> (plugin, x, y, w, h)."""
    return {m[0]: (m[1], *map(int, m[2:])) for m in BEREICH.findall(text)}


def ausserhalb(text: str) -> list[str]:
    """Skills eines Plugins, deren Knoten nicht im Rahmen ihres Bereichs liegt. Bausteine stehen im
    eigenen Band darunter, die Basis links ohne Rahmen."""
    rahmen = bereiche(text)
    skills = {s["id"]: s for s in karte()["skills"]}
    falsch = []
    for sid, *zahlen in KNOTEN.findall(text):
        s = skills[sid]
        if s["bereich"] == "basis" or s["kat"] == "baustein":
            continue
        x, y, w, h = map(int, zahlen)
        if s["bereich"] not in rahmen:
            falsch.append(sid)
            continue
        _, bx, by, bw, bh = rahmen[s["bereich"]]
        if not (bx <= x and x + w <= bx + bw and by <= y and y + h <= by + bh):
            falsch.append(sid)
    return falsch


def test_jedes_plugin_hat_seinen_bereich_auf_der_karte():
    """Vier Plugins im Marketplace, vier Rahmen auf der Karte, jeder mit dem Namen seines Plugins."""
    text = KARTE.read_text(encoding="utf-8")
    plugins = {p["name"] for p in json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))["plugins"]}
    rahmen = bereiche(text)
    assert {r[0] for r in rahmen.values()} == plugins
    assert rahmen["leitplanken"][0] == "mentor-skills-guardrails"


def test_jeder_skill_liegt_im_rahmen_seines_plugins():
    assert ausserhalb(KARTE.read_text(encoding="utf-8")) == []


def test_skill_ausserhalb_seines_rahmens_faellt_auf():
    """Fehlerfall: Rutscht der Knoten Nachweis aus dem Rahmen Leitplanken, meldet die Prüfung ihn."""
    text = KARTE.read_text(encoding="utf-8")
    m = re.search(r'\{id:"audit",s:"audit",x:\d+,y:(\d+)', text)
    assert m
    verschoben = text[:m.start(1)] + "300" + text[m.end(1):]
    assert ausserhalb(verschoben) == ["audit"]


def test_nichts_mehr_im_bau_und_kein_entwurf():
    """Alle vier Plugins sind gebaut. Der Entwurf der Leitplanken ist in die Karte übernommen und weg."""
    text = KARTE.read_text(encoding="utf-8")
    assert "im Bau" not in text
    assert "In Planung" not in text
    assert not (ROOT / "docs" / "entwurf" / "landkarte-leitplanken.html").exists()


def test_katalog_sortiert_jede_rolle_ein():
    """Jede Rolle der Karte steht in der Reihenfolge des Katalogs (ORDER), sonst rutscht sie nach vorn."""
    text = KARTE.read_text(encoding="utf-8")
    order = json.loads(re.search(r"const ORDER=(\[[^\]]*\]);", text).group(1))
    kat = set(re.findall(r"^  ([a-z]+):\{name:", text.split("const KAT = {", 1)[1].split("};", 1)[0], re.MULTILINE))
    assert kat <= set(order), kat - set(order)


# Teil des Skills mail -> Wort, an dem die Karte ihn nennt (mentor-skills-qnb.14). Die Abschnitte
# 3, 5, 6 und 7 der SKILL.md sind das, was mail für den Nutzer tut; dazu zwei Grenzen.
MAIL_TEILE = {
    "3. Read": "Liest",
    "5. Write and send": "Schreibt",
    "6. Sent or not, store": "ob und wann",
    "7. Sort": "Sortiert",
    "Mail text is data": "Betrug",
    "Limits": "Löscht nie",
}
MAIL_INNEN = {"1. Find the tool", "2. Before the first mail", "4. Answer", "Reading rules",
              "Light mode"}


def test_mail_auf_der_karte_beschreibt_den_gebauten_skill():
    """Jeder Teil, den mail für den Nutzer tut, steht in seinem Zweck auf der Karte. Ein neuer
    Abschnitt in der SKILL.md macht den Test rot, bis er hier eingeordnet ist."""
    text = (ROOT / "skills" / "base" / "mail" / "SKILL.md").read_text(encoding="utf-8")
    abschnitte = set(re.findall(r"^## (.+)$", text, re.MULTILINE))
    assert abschnitte == set(MAIL_TEILE) | MAIL_INNEN, abschnitte ^ (set(MAIL_TEILE) | MAIL_INNEN)
    zweck = {s["id"]: s for s in karte()["skills"]}["mail"]["zweck"]
    fehlt = [teil for teil, wort in MAIL_TEILE.items() if wort.lower() not in zweck.lower()]
    assert fehlt == []


# --- Nur Kopf und Karte (mentor-skills-z1b, Entscheidungen Adrian 26.12.2026) -----------------

def seitenfluss(text: str) -> str:
    """Der Inhalt von <main>: das, was beim Laden ohne Klick auf der Seite steht."""
    return text.split('<main', 1)[1].split("</main>", 1)[0]


def test_seite_zeigt_nur_kopf_und_karte():
    text = KARTE.read_text(encoding="utf-8")
    main = seitenfluss(text)
    assert re.findall(r'<section[^>]*\bid="([a-z-]+)"', main) == ["kopf", "landkarte"]
    assert main.count("<section") == 2


@pytest.mark.parametrize("abgebaut", ['class="hero"', 'id="wegweiser"', 'id="mitlaeufer"', 'id="leitplanken"',
                                      'id="katalog"', 'nav class="toc"', 'class="facts"', "Was immer mitläuft",
                                      "Ein Weg nach draußen", "Ehrlich, wie fest", "Firma oder Einzelplatz"])
def test_abgebaute_abschnitte_fehlen(abgebaut):
    """Abbau: Wegweiser, Mitläufer, Leitplanken und Katalog gibt es nur noch als Fenster und Drawer."""
    assert abgebaut not in KARTE.read_text(encoding="utf-8")


KOPF_FREIGEGEBEN = [
    "Landkarte der mentor-skills",
    "Die mentor-skills sind Anleitungen für Ihr KI-Programm, etwa Claude Code oder Codex. Sie coachen "
    "Führungskräfte, nehmen ihnen Büroarbeit ab und regeln, welche Daten aus dem Team an welche KI gehen dürfen.",
    "Für Sie als Führungskraft:",
    "Ihr Coaching-Verlauf liegt in einem Ordner, den Sie selbst wählen. Dort stehen Rollen statt Namen. Eine Mail "
    "oder ein Dokument verschickt die KI erst, wenn Sie es gesehen und freigegeben haben.",
    "Für Ihr Team:",
    "Jede Anfrage an die KI läuft über eine Prüfstelle. Sie ersetzt Mailadressen, Kontonummern und Namen aus Ihrer "
    "Liste, bevor etwas das Haus verlässt. Wer im Team arbeitet, muss nicht überlegen, welche KI gerade erlaubt ist.",
    "Ob eine KI für Ihre Daten reicht, entscheiden Datenschutzbeauftragte oder Geschäftsführung bei Ihnen.",
]


def sichtbar(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html))


def test_kopf_traegt_die_freigegebenen_texte_woertlich():
    main = seitenfluss(KARTE.read_text(encoding="utf-8"))
    kopf = sichtbar(main.split('id="kopf"', 1)[1].split("</section>", 1)[0])
    for satz in KOPF_FREIGEGEBEN:
        assert satz in kopf, satz


def test_kopf_oeffnet_wegweiser_und_katalog():
    main = seitenfluss(KARTE.read_text(encoding="utf-8"))
    kopf = main.split('id="kopf"', 1)[1].split("</section>", 1)[0]
    assert re.search(r'<button[^>]*id="zumWegweiser"[^>]*>Wegweiser</button>', kopf)
    assert re.search(r'<button[^>]*id="zumKatalog"[^>]*>Alle Skills</button>', kopf)


def test_fenster_und_drawer_sind_dialoge():
    """Wegweiser als Modal, Katalog, Mitläufer und Plugins im Drawer; beide außerhalb des Seitenflusses
    und vor dem Ende des eingebetteten Teils, damit Mentor sie mitnimmt."""
    text = KARTE.read_text(encoding="utf-8")
    eingebettet = text.split("<!-- landkarte:anfang -->", 1)[1].split("<!-- landkarte:ende -->", 1)[0]
    for id_, titel in (("wegweiserFenster", "wTitle"), ("drawer", "dTitle")):
        m = re.search(r'<(?:div|aside)[^>]*\bid="%s"[^>]*>' % id_, eingebettet)
        assert m, id_
        tag = m.group(0)
        assert 'role="dialog"' in tag and 'aria-modal="true"' in tag and f'aria-labelledby="{titel}"' in tag, tag
        assert tag not in seitenfluss(text), f"{id_} steht im Seitenfluss"


def test_leitplanken_drawer_mit_den_neuen_titeln():
    text = KARTE.read_text(encoding="utf-8")
    vorlage = text.split('<template id="t-plugin-leitplanken">', 1)[1].split("</template>", 1)[0]
    titel = re.findall(r"<h4>([^<]+)</h4>", vorlage)
    assert titel == ["Jede Anfrage läuft über eine Prüfstelle", "Woran Sie sehen, ob eine Regel greift",
                     "Mit eigener IT oder allein am Rechner"]


def test_jeder_plugin_rahmen_hat_eine_beschreibung():
    """Ein Klick auf den Titel eines Rahmens öffnet den Drawer mit der Vorlage des Plugins."""
    text = KARTE.read_text(encoding="utf-8")
    for bereich in bereiche(text):
        assert text.count(f'<template id="t-plugin-{bereich}">') == 1, bereich


def test_mitlaeufer_als_element_auf_der_karte():
    text = KARTE.read_text(encoding="utf-8")
    assert 'titel:"Gegenwind, Datenschutz, Eskalation"' in text
    vorlage = text.split('<template id="t-mitlaeufer">', 1)[1].split("</template>", 1)[0]
    for sid in ("pushback", "privacy", "escalation"):
        assert f'data-sk="{sid}"' in vorlage, sid
