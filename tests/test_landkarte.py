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
    eigenen Band rechts."""
    rahmen = bereiche(text)
    skills = {s["id"]: s for s in karte()["skills"]}
    falsch = []
    for sid, *zahlen in KNOTEN.findall(text):
        s = skills[sid]
        if s["kat"] == "baustein":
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
    """Fünf Plugins im Marketplace, fünf Rahmen auf der Karte, jeder mit dem Namen seines Plugins.
    Die Basis ist seit 5zh ein eigenes Plugin, das jedes Set mitbringt."""
    text = KARTE.read_text(encoding="utf-8")
    plugins = {p["name"] for p in json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))["plugins"]}
    rahmen = bereiche(text)
    assert {r[0] for r in rahmen.values()} == plugins
    assert rahmen["leitplanken"][0] == "mentor-skills-guardrails"
    assert rahmen["basis"][0] == "mentor-skills-base"


def test_karte_sagt_nicht_mehr_die_basis_sei_kein_plugin():
    """5zh: Das Alte ist abgebaut. Die Basis ist ein Plugin, nicht mehr eine Kopie in jedem."""
    text = KARTE.read_text(encoding="utf-8")
    for alt in ("kein eigenes Plugin", "in jedem Plugin", "in allen Plugins", "const BASIS"):
        assert alt not in text, alt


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


def test_katalog_sortiert_jedes_plugin_ein():
    """Katalog und Karte ordnen nach Plugin (mentor-skills-u2y): Jedes Plugin der Karte steht in der
    Reihenfolge des Katalogs (ORDER), sonst rutscht es nach vorn; jeder Bereich hat ein Plugin."""
    text = KARTE.read_text(encoding="utf-8")
    order = json.loads(re.search(r"const ORDER=(\[[^\]]*\]);", text).group(1))
    plugins = set(re.findall(r"^  ([a-z]+):\{name:", text.split("const PLUGINS = {", 1)[1].split("};", 1)[0], re.MULTILINE))
    assert plugins <= set(order), plugins - set(order)
    assert {s["bereich"] for s in karte()["skills"]} | {"fremd"} <= plugins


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
    assert 'titel:"Hinterfragen, Datenschutz, Eskalation"' in text
    vorlage = text.split('<template id="t-mitlaeufer">', 1)[1].split("</template>", 1)[0]
    for sid in ("pushback", "privacy", "escalation"):
        assert f'data-sk="{sid}"' in vorlage, sid


def test_pushback_heisst_hinterfragen():
    """Anzeigename von pushback ist „Hinterfragen“ (Adrian 27.12.2026, mentor-skills-3rc).

    Das Verb „widersprechen“ in Sätzen bleibt erlaubt, das Nomen als Name nicht.
    """
    text = KARTE.read_text(encoding="utf-8")
    assert not re.search(r"Widerspruch", text, re.IGNORECASE), re.findall(r".{30}Widerspruch.{30}", text)
    assert {s["id"]: s for s in karte()["skills"]}["pushback"]["titel"] == "Hinterfragen"
    vorlage = text.split('<template id="t-mitlaeufer">', 1)[1].split("</template>", 1)[0]
    assert "<h4>Hinterfragen</h4>" in vorlage


# --- CI, ohne Scrollen, Links statt Knöpfe (mentor-skills-76l, Abnahme Adrian 26.12.2026) -------

ALTE_BLAUTOENE = ("#2f4bd1", "#8ea2ff")


def stile(text: str) -> str:
    """Beide Stilblöcke der Einzeldatei: die Seite (nur allein) und die Karte (auch eingebettet)."""
    return "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", text, re.DOTALL))


def farbton(wert: str) -> tuple[float, float] | None:
    """(Farbton in Grad, Buntheit) einer Farbe als #hex oder oklch(); None, wenn unbunt oder unbekannt."""
    m = re.fullmatch(r"oklch\(\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*\)", wert)
    if m:
        return float(m[3]), float(m[2])
    m = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", wert)
    if not m:
        return None
    h = m[1] if len(m[1]) == 6 else "".join(c * 2 for c in m[1])
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hoch, tief = max(r, g, b), min(r, g, b)
    if hoch == tief:
        return 0.0, 0.0
    d = hoch - tief
    if hoch == r:
        grad = 60 * (((g - b) / d) % 6)
    elif hoch == g:
        grad = 60 * ((b - r) / d + 2)
    else:
        grad = 60 * ((r - g) / d + 4)
    return grad, d


def blautoene(css: str) -> list[str]:
    farben = re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|oklch\([^)]*\)", css)
    return [f for f in farben if (t := farbton(f)) and 200 <= t[0] <= 280 and t[1] > 0.02]


def test_ci_farben_ohne_blau():
    """Die Karte folgt der APC-CI: Olive, Wine, neutrale Graustufen, kein Blau, auch nicht im Dunkelmodus."""
    text = KARTE.read_text(encoding="utf-8")
    assert blautoene(stile(text)) == []
    for alt in ALTE_BLAUTOENE:
        assert alt not in text.lower(), alt


def test_fehlerfall_blau_faellt_auf():
    assert blautoene(".landkarte{--accent:#2f4bd1}") == ["#2f4bd1"]
    assert blautoene(".landkarte{--accent:oklch(0.6 0.15 260)}") == ["oklch(0.6 0.15 260)"]
    assert blautoene(".landkarte{--ink:oklch(0.5 0.01 250)}") == [], "Grau mit Spur Blau ist kein Blau"


def test_farben_stehen_als_variablen_mit_quelle():
    """Werte nur als Variablen auf .landkarte (Mentor belegt dieselben über landkarte-ci.css), Quelle genannt."""
    text = KARTE.read_text(encoding="utf-8")
    stil = text.split('<style id="landkarte-stil">', 1)[1].split("</style>", 1)[0]
    assert "apc-ci" in stil and "tokens" in stil
    assert feste_farben(stil) == []


def feste_farben(stil: str) -> list[str]:
    """Farbwerte außerhalb einer Variablen-Deklaration: die belegt Mentor nicht um."""
    ohne_variablen = re.sub(r"--[a-z0-9-]+\s*:[^;{}]*;", "", re.sub(r"/\*.*?\*/", "", stil, flags=re.DOTALL))
    return re.findall(r"#[0-9a-fA-F]{3,6}\b|oklch\([^)]*\)", ohne_variablen)


def falsche_radien(css: str) -> list[str]:
    erlaubt = {"var(--radius)", "var(--radius-lg)", "999px", "50%", "0"}
    return [w for w in re.findall(r"border-radius:\s*([^;}]+)", css) if not set(w.split()) <= erlaubt]


def test_fehlerfall_fester_farbwert_und_freier_radius_fallen_auf():
    assert feste_farben(".landkarte{--accent:#8b1a1a;}.landkarte a{color:#fff;}") == ["#fff"]
    assert feste_farben(".landkarte .x{background:oklch(0.5 0.1 120)}") == ["oklch(0.5 0.1 120)"]
    assert falsche_radien(".landkarte .x{border-radius:16px}.landkarte .y{border-radius:var(--radius)}") == ["16px"]


def test_schrift_montserrat_ohne_serifen():
    """Eine Familie wie /einstieg: Montserrat mit Fallback-Kette, Hierarchie über Gewicht und Größe."""
    css = re.sub(r"/\*.*?\*/", "", stile(KARTE.read_text(encoding="utf-8")), flags=re.DOTALL)
    # --serif bleibt nur als Name, weil Mentor ihn in landkarte-ci.css belegt (Einbettungsvertrag).
    assert re.findall(r"--serif:[^;]*;", css) == ["--serif:var(--sans);"]
    css = css.replace("--serif:var(--sans);", "")
    assert re.sub(r"sans-serif", "", css).count("serif") == 0
    assert "Fraunces" not in css and "Georgia" not in css and "var(--serif)" not in css
    assert re.search(r"--sans:\s*\"Montserrat\",[^;]*sans-serif;", css)
    seite = KARTE.read_text(encoding="utf-8").split('<style id="landkarte-seite">', 1)[1].split("</style>", 1)[0]
    assert re.search(r'@font-face\{font-family:"Montserrat";[^}]*src:url\(data:font/woff2;base64,', seite), "allein ohne Laden von außen"


def test_radien_und_flaechen_nach_ci():
    """Radius 8 (Knöpfe, Felder) und 12 (Karten, Fenster), Pillen rund; keine Verläufe."""
    text = KARTE.read_text(encoding="utf-8")
    css = stile(text)
    assert "gradient(" not in css
    assert falsche_radien(css) == []
    assert re.search(r"--radius:\s*8px", css) and re.search(r"--radius-lg:\s*12px", css)


def test_kopf_oeffnet_wegweiser_und_katalog_als_links():
    """Wegweiser und Alle Skills sind Textlinks mit Pfeil, keine Knöpfe; semantisch bleibt es ein button."""
    main = seitenfluss(KARTE.read_text(encoding="utf-8"))
    kopf = main.split('id="kopf"', 1)[1].split("</section>", 1)[0]
    for id_, wort in (("zumWegweiser", "Wegweiser"), ("zumKatalog", "Alle Skills")):
        m = re.search(r'<button class="textlink"[^>]*id="%s"[^>]*>(.*?)</button>' % id_, kopf, re.DOTALL)
        assert m, id_
        assert sichtbar(m.group(1)).strip().startswith(wort), m.group(1)
        assert 'aria-hidden="true"' in m.group(1), "Pfeil nur zur Zierde"
    assert 'class="btn' not in kopf


def test_wegweiser_oeffnet_auch_von_der_karte():
    """Die Knoten Sie und Wofür gerade? bieten im Drawer den Weg in den Wegweiser."""
    text = KARTE.read_text(encoding="utf-8")
    info = text.split("const INFO = {", 1)[1].split("};", 1)[0]
    for key in ("sie", "f1"):
        assert re.search(r"\b%s:\{[^}]*wegweiser:true" % key, info), key


def pillen(text: str) -> list[str]:
    pfade = text.split("const PFADE = {", 1)[1].split("};", 1)[0]
    return [re.search(r'mk\("__alle","([^"]+)"\)', text).group(1)] + re.findall(r'name:"([^"]+)"', pfade)


def test_pillen_kurz_und_in_einer_zeile():
    """Bei 1280 px stehen alle Pillen in einer Zeile: kurze Namen, die Leiste bricht nicht um."""
    text = KARTE.read_text(encoding="utf-8")
    namen = pillen(text)
    assert all(len(n) <= 14 for n in namen), [n for n in namen if len(n) > 14]
    assert sum(len(n) for n in namen) <= 110, sum(len(n) for n in namen)
    assert re.search(r"\.landkarte \.pathbar\{[^}]*flex-wrap:nowrap", stile(text))


def test_karte_so_breit_wie_vorher_und_nur_so_hoch_wie_noetig():
    """Die Karte wurde höher, damit nichts gequetscht ist (mentor-skills-eij). Die Breite bleibt 1560:
    Bei 1280x800 ist die Karte 1230 px breit; der Maßstab höchstens 0,788 wie in 11aedd5. Höher als 770
    darf sie nicht werden, sonst reicht die Resthöhe bei 1280x800 nicht mehr (gemessen, Bericht am Bead)."""
    m = re.search(r'<svg id="map" viewBox="(-?\d+) (-?\d+) (\d+) (\d+)"', KARTE.read_text(encoding="utf-8"))
    assert m and int(m[3]) == 1560 and int(m[4]) <= 770, m and m.groups()


def test_amber_nur_fuer_die_warnung_im_notfall():
    """Amber (--warn) zeigt nur eine Warnung: den Hinweis „Wenn es ernst wird“; andere Hinweise sind Olive."""
    text = KARTE.read_text(encoding="utf-8")
    assert re.search(r"\.landkarte \.warnline\.warnung\{border-left-color:var\(--warn\)\}", stile(text))
    ziele = text.split("const ZIELE = {", 1)[1].split("\n};", 1)[0]
    assert re.findall(r"^  (\w+):\{(?:(?!^  \w+:\{).)*?warnung:true", ziele, re.MULTILINE | re.DOTALL) == ["hilfe"]


# --- Farben je Plugin, Mail in der Basis, Schrift (mentor-skills-u2y, Abnahme Adrian 26.12.2026) --

PLUGIN_FARBEN = ("basis", "coach", "assistent", "leitplanken", "backoffice", "fremd")


def variablen(block: str) -> dict[str, str]:
    return dict(re.findall(r"(--[a-z0-9-]+)\s*:\s*([^;{}]+?)\s*;", re.sub(r"/\*.*?\*/", "", block, flags=re.DOTALL)))


def modi(text: str) -> dict[str, dict[str, str]]:
    """Variablen der Karte je Modus: hell (.landkarte), dunkel nach System und dunkel per Knopf."""
    stil = text.split('<style id="landkarte-stil">', 1)[1].split("</style>", 1)[0]
    hell = variablen(re.search(r"^\.landkarte\{(.*?)^\}", stil, re.DOTALL | re.MULTILINE).group(1))
    system = re.search(r'\.landkarte:not\(\[data-theme="light"\]\)\{(.*?)\}', stil, re.DOTALL).group(1)
    knopf = re.search(r'\.landkarte\[data-theme="dark"\]\{(.*?)\}', stil, re.DOTALL).group(1)
    return {"hell": hell, "dunkel": {**hell, **variablen(system)}, "dunkel per Knopf": {**hell, **variablen(knopf)}}


def srgb(wert: str) -> tuple[float, float, float]:
    """Lineares sRGB einer oklch()-Farbe (Björn Ottosson, OKLab)."""
    import math
    L, C, H = map(float, re.fullmatch(r"oklch\(\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*\)", wert).groups())
    a, b = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
    l_, m_, s_ = L + 0.3963377774 * a + 0.2158037573 * b, L - 0.1055613458 * a - 0.0638541728 * b, L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    rgb = (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
           -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)
    return tuple(min(1.0, max(0.0, x)) for x in rgb)


def kontrast(a: str, b: str) -> float:
    """Kontrast nach WCAG 2 zwischen zwei oklch()-Farben."""
    la, lb = (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] for c in (srgb(a), srgb(b)))
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def wert(v: dict[str, str], name: str) -> str:
    """Löst var(--x) innerhalb desselben Modus auf."""
    w = v[name]
    while w.startswith("var("):
        w = v[w[4:-1]]
    return w


def kontrast_paare(v: dict[str, str]) -> list[tuple[str, str]]:
    """Text auf Fläche, wie die Karte ihn zeichnet: Titel und Kanten (--ink) auf dem Rahmen, Titel und
    Unterzeile (--ink, --ink2) im Knoten, Farbe des Plugins als Schrift im Drawer und im Katalog."""
    paare = []
    for p in PLUGIN_FARBEN:
        paare += [("--ink", f"--p-{p}-knoten"), ("--ink-knoten", f"--p-{p}-knoten"), (f"--p-{p}", "--paper")]
        if p != "fremd":
            paare += [("--ink", f"--p-{p}-flaeche")]
    # Bänder der rechten Spalte (Titel in --ink auf --bg) und Seite.
    return paare + [("--on-primary", "--primary"), ("--ink2", "--paper"), ("--ink2", "--bg"), ("--ink", "--bg")]


def test_jedes_plugin_hat_farbe_flaeche_und_knoten_in_jedem_modus():
    for modus, v in modi(KARTE.read_text(encoding="utf-8")).items():
        for p in PLUGIN_FARBEN:
            for teil in ("", "-flaeche", "-knoten"):
                assert f"--p-{p}{teil}" in v, (modus, p, teil)
        flaechen = [wert(v, f"--p-{p}-flaeche") for p in PLUGIN_FARBEN if p != "fremd"]
        assert len(set(flaechen)) == len(flaechen), (modus, "zwei Plugins mit derselben Fläche")
        knoten = [wert(v, f"--p-{p}-knoten") for p in PLUGIN_FARBEN if p != "fremd"]
        assert len(set(knoten)) == len(knoten), (modus, "Knoten zweier Plugins in derselben Stufe")
        assert all(f != k for f, k in zip(flaechen, knoten)), (modus, "Knoten wie die Fläche")


def test_kontrast_text_zu_flaeche_mindestens_4_5():
    zu_wenig = []
    for modus, v in modi(KARTE.read_text(encoding="utf-8")).items():
        for schrift, flaeche in kontrast_paare(v):
            k = kontrast(wert(v, schrift), wert(v, flaeche))
            if k < 4.5:
                zu_wenig.append(f"{modus}: {schrift} auf {flaeche} {k:.2f}")
    assert zu_wenig == []


def test_fehlerfall_kontrast_misst_richtig():
    weiss, schwarz = "oklch(1 0 0)", "oklch(0 0 0)"
    assert round(kontrast(weiss, schwarz), 1) == 21.0
    assert kontrast("oklch(0.7161 0.0091 56.26)", weiss) < 4.5, "gray.400 auf Weiß reicht nicht"
    assert kontrast("oklch(0.4444 0.0096 73.64)", weiss) > 4.5, "gray.600 auf Weiß reicht"


def test_altes_farbschema_nach_rolle_ist_abgebaut():
    """Abbau: Die Farben je Rolle (--k-*) und das Objekt KAT gibt es nicht mehr, nur Farben je Plugin."""
    text = KARTE.read_text(encoding="utf-8")
    assert re.findall(r"--k-[a-z]+", text) == []
    assert "const KAT" not in text and "KAT[" not in text


def test_rahmen_und_knoten_tragen_die_farbe_ihres_plugins():
    """Rahmen und Knoten nehmen die Farbe aus dem Plugin, nicht aus der Rolle des Skills."""
    skript = KARTE.read_text(encoding="utf-8").split('<script id="landkarte-skript">', 1)[1]
    assert re.search(r"--p-\$\{[^}]+\}-flaeche", skript), "Rahmen"
    assert re.search(r"--p-\$\{[^}]+\}-knoten", skript), "Knoten"


def im_basisrahmen(text: str) -> set[str]:
    _, bx, by, bw, bh = bereiche(text)["basis"]
    return {sid for sid, x, y, w, h in KNOTEN.findall(text)
            if bx <= int(x) and int(x) + int(w) <= bx + bw and by <= int(y) and int(y) + int(h) <= by + bh}


def test_mail_steht_in_der_basis_und_assistent_und_backoffice_fuehren_hin():
    """Mail liegt in skills/base, im Plugin mentor-skills-base. Die Karte zeigt es: Mail im Rahmen der
    Basis, beschriftete Kanten von Assistent und Backoffice zu Mail."""
    text = KARTE.read_text(encoding="utf-8")
    assert (ROOT / "skills" / "base" / "mail" / "SKILL.md").exists()
    assert im_basisrahmen(text) == {"setup", "ai-access", "mail"}
    for von in ("assistant", "backoffice"):
        assert re.search(r'\{a:"%s",b:"mail",[^}]*\bl:"[^"]+"' % von, text), von


def test_fehlerfall_mail_ausserhalb_der_basis_faellt_auf():
    text = KARTE.read_text(encoding="utf-8")
    m = re.search(r'\{id:"mail",s:"mail",x:(\d+)', text)
    assert "mail" not in im_basisrahmen(text[:m.start(1)] + "1300" + text[m.end(1):])


def svg_schrift(text: str, klasse: str) -> float:
    m = re.search(r"\.landkarte #map \.node \.%s\{font:\d+ ([\d.]+)px" % klasse, stile(text))
    return float(m.group(1))


def test_befehle_bei_1280_mindestens_10_px():
    """Bei 1280x800 ist die Karte 1230 px breit (gemessen, Bericht am Bead). Die Breite des viewBox
    bestimmt den Maßstab; die Befehle der Einstiege bleiben damit bei mindestens 10 px, und fitTexts
    verkleinert sie nicht. Unterzeilen gibt es nicht mehr (mentor-skills-hxf). Die Höhe misst der
    Browser-Lauf am Bead."""
    text = KARTE.read_text(encoding="utf-8")
    breite = int(re.search(r'<svg id="map" viewBox="0 0 (\d+) \d+"', text).group(1))
    assert svg_schrift(text, "cmd") * 1230 / breite >= 10
    assert re.search(r"const KLEINSTE=\{lbl:[\d.]+,cmd:%s\}" % f'{svg_schrift(text, "cmd"):g}', text), \
        "fitTexts hält die Befehle auf ihrer Größe"


# --- Plugin-Farben nach Entscheidung Adrian 27.12.2026 (mentor-skills-bie) --------------------------

FAMILIE = {"assistent": "olive", "backoffice": "olive", "leitplanken": "wine", "coach": "grau", "basis": "grau"}


def familie(wert: str) -> str:
    """CI-Familie einer oklch()-Farbe: grau, olive oder wine. Die hellen Stufen von Olive und Wine sind
    kaum bunter als Grau (olive.50 0,009, gray.500 0,012); getrennt wird über den Farbton, den die
    Graustufen nie treffen (34 bis 106 Grad)."""
    H, C = farbton(wert)
    if 110 <= H <= 125 and C >= 0.009:
        return "olive"
    if 15 <= H <= 30 and C >= 0.01:
        return "wine"
    return "grau" if C < 0.02 else f"fremd ({H:g})"


def helligkeit(wert: str) -> float:
    return float(re.match(r"oklch\(\s*([\d.]+)", wert).group(1))


def test_plugin_farben_wie_entschieden():
    """Assistent Olive, Backoffice dunkles Olive, Leitplanken Wein, Coach Grau, Basis neutral, in jedem Modus.
    Geprüft werden Farbe und Rahmen; die Knoten folgen der Helligkeit (test_backoffice_dunkler_als_assistent)."""
    falsch = []
    for modus, v in modi(KARTE.read_text(encoding="utf-8")).items():
        for p, soll in FAMILIE.items():
            for teil in ("", "-flaeche"):
                ist = familie(wert(v, f"--p-{p}{teil}"))
                if ist != soll:
                    falsch.append(f"{modus}: --p-{p}{teil} {ist} statt {soll}")
    assert falsch == []


def test_backoffice_dunkler_als_assistent():
    """Assistent und Backoffice teilen das Olive und unterscheiden sich über die Helligkeit: Rahmen und
    Knoten des Backoffice sind in jedem Modus um mindestens 0,1 (OKLCH-L) dunkler. Dunkel liegen die
    Knoten des Backoffice deshalb auf gray.900: zwischen olive.900 und olive.800 bliebe nur eine Stufe."""
    for modus, v in modi(KARTE.read_text(encoding="utf-8")).items():
        for teil in ("-flaeche", "-knoten"):
            a, b = (helligkeit(wert(v, f"--p-{p}{teil}")) for p in ("assistent", "backoffice"))
            assert a - b >= 0.1, (modus, teil, a, b)


def test_fehlerfall_falsche_familie_faellt_auf():
    assert familie("oklch(0.4158 0.1484 26.59)") == "wine"
    assert familie("oklch(0.5084 0.0891 120.11)") == "olive"
    assert familie("oklch(0.2161 0.0061 56.04)") == "grau"
    assert familie("oklch(0.9629 0.0108 17.34)") == "wine", "wine.50"
    assert familie("oklch(0.9848 0.0013 106.42)") == "grau", "gray.50"
    assert familie("oklch(0.6 0.15 260)").startswith("fremd")


# --- Ohne Untertitel, Backoffice in der Mitte, graue Bänder rechts (mentor-skills-hxf, Abnahme Adrian 27.12.2026)

ALLE_KNOTEN = re.compile(r'\{id:"([a-z0-9-]+)",(?:s|f|info):"[a-z0-9-]+",x:(\d+),y:(\d+),w:(\d+),h:(\d+)')
KANTE = re.compile(r'\{a:"([a-z0-9-]+)",b:"([a-z0-9-]+)",p:(\[\[[\d,\[\]]+\]\])')
BAND = re.compile(r'\{titel:"([^"]+)",x:(\d+),y:(\d+),w:(\d+),h:(\d+)')


def array(text: str, name: str) -> str:
    return text.split(f"const {name} = [\n", 1)[1].split("\n];", 1)[0]


def knoten(text: str) -> dict[str, tuple[int, int, int, int]]:
    teil = array(text, "N")
    k = {m[0]: tuple(map(int, m[1:])) for m in ALLE_KNOTEN.findall(teil)}
    assert len(k) == teil.count("{id:"), "Knoten in N, die das Muster nicht liest"
    return k


def kanten(text: str) -> list[tuple[str, str, list[list[int]]]]:
    teil = array(text, "E")
    k = [(a, b, json.loads(p)) for a, b, p in KANTE.findall(teil)]
    assert len(k) == teil.count("{a:"), "Kanten in E, die das Muster nicht liest"
    return k


def baender(text: str) -> dict[str, tuple[int, int, int, int]]:
    teil = text.split("const BAENDER = [", 1)[1].split("];", 1)[0]
    return {m[0]: tuple(map(int, m[1:])) for m in BAND.findall(teil)}


def test_knoten_ohne_untertitel():
    """Die kleinen Untertitel in den Knoten sind weg; was sie sagten, steht im Drawer. Die Befehle der
    Einstiege (/coach, /assistant ...) bleiben."""
    text = KARTE.read_text(encoding="utf-8")
    skript = text.split('<script id="landkarte-skript">', 1)[1]
    assert re.findall(r"\bsub:", skript) == []
    assert "n.sub" not in skript
    assert not re.search(r"\.node \.sl\b", stile(text)), "Stil der Unterzeile abgebaut"


def test_backoffice_zwischen_assistent_und_leitplanken():
    rahmen = bereiche(KARTE.read_text(encoding="utf-8"))
    spalte = {b: rahmen[b][1:] for b in ("coach", "assistent", "backoffice", "leitplanken")}
    assert len({(x, w) for x, y, w, h in spalte.values()}) == 1, spalte
    reihe = sorted(spalte, key=lambda b: spalte[b][1])
    assert reihe == ["coach", "assistent", "backoffice", "leitplanken"], reihe
    for oben, unten in zip(reihe, reihe[1:]):
        assert spalte[oben][1] + spalte[oben][3] < spalte[unten][1], (oben, unten)


def test_graue_baender_rechts_hinter_den_skills():
    text = KARTE.read_text(encoding="utf-8")
    rechts = max(x + w for _, x, y, w, h in bereiche(text).values())
    b = baender(text)
    assert set(b) == {"Hinterfragen, Datenschutz, Eskalation", "Skills von Anthropic für Dateien"}
    for titel, zeilen in re.findall(r'\{titel:"([^"]+)",[^}]*zeilen:(\[[^\]]*\])', array(text, "BAENDER")):
        assert " ".join(json.loads(zeilen)) == titel, "umbrochener Titel weicht vom Titel ab"
    assert all(x > rechts for x, y, w, h in b.values()), (rechts, b)
    k = knoten(text)
    for titel, ids in (("Hinterfragen, Datenschutz, Eskalation", ("pushback", "privacy", "escalation")),
                       ("Skills von Anthropic für Dateien", ("pptx", "docx", "pdf", "xlsx"))):
        bx, by, bw, bh = b[titel]
        for i in ids:
            x, y, w, h = k[i]
            assert bx <= x and x + w <= bx + bw and by <= y and y + h <= by + bh, (titel, i)


def innen(r: tuple[int, int, int, int], rand: int = 1) -> tuple[int, int, int, int]:
    """Das Innere eines Knotens. Eine Kante, die an ihrem Rand andockt oder ihn berührt, schneidet nicht."""
    x, y, w, h = r
    return x + rand, y + rand, x + w - rand, y + h - rand


def schneidet(p, q, r) -> bool:
    """Schneidet die waagrechte oder senkrechte Strecke p-q das Innere des Rechtecks r?"""
    x1, y1, x2, y2 = innen(r)
    (ax, ay), (bx, by) = p, q
    return min(ax, bx) < x2 and max(ax, bx) > x1 and min(ay, by) < y2 and max(ay, by) > y1


def kanten_durch_knoten(text: str) -> list[str]:
    k = knoten(text)
    treffer = []
    for a, b, punkte in kanten(text):
        for p, q in zip(punkte, punkte[1:]):
            assert p[0] == q[0] or p[1] == q[1], (a, b, p, q)
            for nid, r in k.items():
                if nid not in (a, b) and schneidet(p, q, r):
                    treffer.append(f"{a}->{b} durch {nid}")
    return treffer


def test_kanten_laufen_um_die_knoten():
    assert kanten_durch_knoten(KARTE.read_text(encoding="utf-8")) == []


def test_fehlerfall_kante_durch_einen_knoten_faellt_auf():
    text = KARTE.read_text(encoding="utf-8")
    x, y, w, h = knoten(text)["document"]
    quer = f'{{a:"setup",b:"data",p:[[10,{y + h // 2}],[1500,{y + h // 2}]]}},\n'
    text = text.replace("const E = [\n", "const E = [\n" + quer, 1)
    assert "setup->data durch document" in kanten_durch_knoten(text)


def ueberlappende_knoten(text: str) -> list[tuple[str, str]]:
    k = list(knoten(text).items())
    return [(a, b) for i, (a, (x, y, w, h)) in enumerate(k) for b, rb in k[i + 1:]
            if innen(rb)[0] < x + w and x < innen(rb)[2] and innen(rb)[1] < y + h and y < innen(rb)[3]]


def test_knoten_ueberlappen_nicht():
    assert ueberlappende_knoten(KARTE.read_text(encoding="utf-8")) == []


def test_fehlerfall_ueberlappende_knoten_fallen_auf():
    text = KARTE.read_text(encoding="utf-8")
    m = re.search(r'\{id:"tasks",s:"tasks",x:(\d+)', text)
    x = knoten(text)["minutes"][0] + 20
    assert ("minutes", "tasks") in ueberlappende_knoten(text[:m.start(1)] + str(x) + text[m.end(1):])


def test_pillen_wege_fuehren_ueber_knoten_und_kanten_der_karte():
    """Jeder Weg einer Pille nennt nur Knoten der Karte und hebt mindestens eine Kante hervor
    (highlight färbt eine Kante, wenn beide Enden im Weg liegen)."""
    text = KARTE.read_text(encoding="utf-8")
    k = knoten(text)
    paare = {(a, b) for a, b, _ in kanten(text)}
    pfade = re.findall(r'^  ([a-z]+):\{name:"[^"]+",n:(\[[^\]]*\])\}', text.split("const PFADE = {", 1)[1].split("};", 1)[0], re.MULTILINE)
    assert len(pfade) == 10
    for name, ids in pfade:
        ids = json.loads(ids)
        assert set(ids) <= set(k), (name, set(ids) - set(k))
        if len(ids) > 1:
            assert any(a in ids and b in ids for a, b in paare), name


# --- Jeder Skill mit Befehl, Blöcke wie vor hxf, Kopf einklappbar (mentor-skills-eij, Abnahme Adrian 27.12.2026)

def test_jede_skill_md_ist_als_befehl_aufrufbar():
    """Die Karte zeigt jeden Skill als /<ordner>. Das stimmt nur, wenn der Name in der SKILL.md der
    Ordner ist und kein Skill den Aufruf per user-invocable: false sperrt."""
    for name, ordner in skill_folders().items():
        md = (ordner / "SKILL.md").read_text(encoding="utf-8")
        kopf = md.split("---", 2)[1]
        assert re.search(r"^name:\s*%s\s*$" % re.escape(name), kopf, re.MULTILINE), name
        assert not re.search(r"^user-invocable:\s*false", kopf, re.MULTILINE), name


def test_jeder_knoten_zeigt_seinen_befehl():
    """Zweite Zeile jedes Skill-Knotens und jedes Anthropic-Knotens ist der Befehl in der Schreibweise
    von Claude Code. Ein beschreibender Untertitel steht dort nicht."""
    text = KARTE.read_text(encoding="utf-8")
    skript = text.split('<script id="landkarte-skript">', 1)[1]
    assert 'function befehl(n){return "/"+(n.s||n.f);}' in skript
    zeichnen = skript.split("function drawMap(){", 1)[1].split("\nfunction ", 1)[0]
    assert re.search(r'class:"cmd"[^;]*\.textContent=befehl\(n\)', zeichnen), "cmd-Zeile aus befehl(n)"
    assert "s.einstieg" not in zeichnen, "der Befehl hängt nicht mehr am Einstieg"
    assert re.search(r"if\(n\.s\|\|n\.f\)", zeichnen), "Skills und Anthropic-Skills tragen beide Zeilen"


VOR_HXF = {"coach": 144, "assistent": 232, "leitplanken": 138}  # Höhe der Rahmen in 11aedd5
VOR_HXF_BACKOFFICE = 428 * 334  # Backoffice stand dort als Spalte rechts; verglichen wird die Fläche


def test_bloecke_mindestens_so_hoch_wie_vor_hxf():
    """Gleiche Breite des viewBox (Test oben), also gleicher Maßstab der Breite: Die Höhe in Einheiten
    ist mit 11aedd5 vergleichbar. Der Browser-Lauf am Bead misst dazu die Pixel bei 1280x800."""
    rahmen = bereiche(KARTE.read_text(encoding="utf-8"))
    for bereich, hoehe in VOR_HXF.items():
        assert rahmen[bereich][4] >= hoehe, (bereich, rahmen[bereich][4], hoehe)
    _, x, y, w, h = rahmen["backoffice"]
    assert w * h >= VOR_HXF_BACKOFFICE, (w, h)


def test_knoten_nicht_kleiner_als_vor_hxf():
    """In 11aedd5 waren die Knoten mit zwei Zeilen 36 bis 48 hoch. Jeder Skill-Knoten hat jetzt zwei
    Zeilen; Sie und die beiden Fragen sind keine Skills."""
    for nid, (x, y, w, h) in knoten(KARTE.read_text(encoding="utf-8")).items():
        if nid not in ("sie", "f1", "f2"):
            assert h >= 40, (nid, h)


def test_fehlerfall_niedriger_block_faellt_auf():
    text = KARTE.read_text(encoding="utf-8")
    m = re.search(r'\{bereich:"coach",plugin:"[a-z-]+",titel:"[^"]*",x:\d+,y:\d+,w:\d+,h:(\d+)', text)
    text = text[:m.start(1)] + "108" + text[m.end(1):]
    assert bereiche(text)["coach"][4] < VOR_HXF["coach"]


def test_titel_bei_1280_mindestens_11_px():
    """fitTexts verkleinert Titel nie unter KLEINSTE.lbl; bei Maßstab 0,76 (Resthöhe bei 1280x800,
    gemessen) sind das mindestens 11 px."""
    text = KARTE.read_text(encoding="utf-8")
    kleinste = float(re.search(r"const KLEINSTE=\{lbl:([\d.]+),", text).group(1))
    assert kleinste * 0.76 >= 11, kleinste
    assert svg_schrift(text, "lbl") >= kleinste


def test_kopf_einklappbar_mit_unveraendertem_text():
    """Der Text über der Karte steht beim Laden in einer Zeile; ein Knopf klappt ihn ganz auf.
    Titel, Wegweiser und Alle Skills bleiben in jedem Zustand sichtbar."""
    text = KARTE.read_text(encoding="utf-8")
    main = seitenfluss(text)
    kopf = main.split('id="kopf"', 1)[1].split("</section>", 1)[0]
    assert re.search(r'<section class="kopf zu" id="kopf"', main)
    knopf = re.search(r'<button[^>]*id="kopfKnopf"[^>]*>', kopf).group(0)
    assert 'aria-expanded="false"' in knopf and 'aria-controls="kopfText"' in knopf, knopf
    innen = sichtbar(kopf.split('id="kopfText"', 1)[1].split('id="kopfKnopf"', 1)[0])
    for satz in KOPF_FREIGEGEBEN[1:]:
        assert satz in innen, satz
    ausserhalb = kopf.split('id="kopfText"', 1)[0] + kopf.split('id="kopfKnopf"', 1)[1]
    for muss in ('id="kopfTitel"', 'id="zumWegweiser"', 'id="zumKatalog"'):
        assert muss in ausserhalb, muss
    css = stile(text)
    assert re.search(r"\.landkarte \.kopf\.zu \.lead\{[^}]*white-space:nowrap[^}]*text-overflow:ellipsis", css)
    assert re.search(r"\.landkarte \.kopf\.zu \.zwei,\s*\.landkarte \.kopf\.zu \.vorort\{display:none\}", css)
    skript = text.split('<script id="landkarte-skript">', 1)[1]
    assert 'getElementById("kopfKnopf")' in skript and 'classList.toggle("zu"' in skript


def test_fehlerfall_kleines_backoffice_faellt_auf():
    text = KARTE.read_text(encoding="utf-8")
    m = re.search(r'\{bereich:"backoffice",plugin:"[a-z-]+",titel:"[^"]*",x:\d+,y:\d+,w:\d+,h:(\d+)', text)
    _, x, y, w, h = bereiche(text[:m.start(1)] + "108" + text[m.end(1):])["backoffice"]
    assert w * h < VOR_HXF_BACKOFFICE
