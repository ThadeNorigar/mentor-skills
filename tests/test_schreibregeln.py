"""Schreibregeln gegen KI-Muster (docs/schreibregeln.md, mentor-skills-z1b) über jeden sichtbaren
Text der Landkarte (Kopf, Knoten, Drawer, Wegweiser, Katalog) und der Architekturkarte der Leitplanken
(docs/leitplanken-karte.html, mentor-skills-q62.24).

Jedes maschinell prüfbare Muster hat hier einen Ausdruck und ein Beispiel, das er finden muss;
ein Ausdruck, der nie gegen einen bekannten Treffer lief, prüft nichts. Welche Muster es gibt,
steht in der Datei; die Spalte Prüfung nennt den Schlüssel hier oder „Urteil“.
"""

import html as html_lib
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
KARTE = ROOT / "docs" / "landkarte.html"
LEITPLANKEN = ROOT / "docs" / "leitplanken-karte.html"
KARTEN = {"landkarte": KARTE, "leitplanken": LEITPLANKEN}
REGELN = ROOT / "docs" / "schreibregeln.md"

I = re.IGNORECASE
MUSTER = {
    "bedeutung": (re.compile(r"\b(spielt eine (?:wichtige|entscheidende|zentrale|große) Rolle|von (?:zentraler|"
                             r"entscheidender|großer) Bedeutung|steht als Zeugnis|ist ein Beweis für|Meilenstein\w*|"
                             r"unverzichtbar\w*)", I),
                  "Der Check-in spielt eine zentrale Rolle für Ihre Entwicklung."),
    "werbewoerter": (re.compile(r"\b(nahtlos\w*|ganzheitlich\w*|innovativ\w*|einzigartig\w*|atemberaubend\w*|"
                                r"revolution\w*|bahnbrechend\w*|maßgeschneidert\w*|vielschichtig\w*|facettenreich\w*|"
                                r"spannend\w*|Game-Changer)", I),
                     "Die Skills fügen sich nahtlos in Ihren Alltag ein."),
    "nicht_nur_sondern": (re.compile(r"\bnicht nur\b[^.!?]*\bsondern\b", I),
                          "Der Coach hört nicht nur zu, sondern widerspricht auch."),
    "satzanfang": (re.compile(r"(?:^|[.!?:]\s+)(Darüber hinaus|Zudem|Ferner|Des Weiteren)\b"),
                   "Der Coach fragt nach. Darüber hinaus setzt er ein Experiment."),
    "ankuendigung": (re.compile(r"\b(Hier (?:finden|erfahren|sehen|erscheint|erscheinen)|Im Folgenden|Schauen wir|"
                                r"Werfen wir einen Blick|Lassen Sie uns)\b", I),
                     "Hier finden Sie alle Skills."),
    "dient_als": (re.compile(r"\b(dient|dienen|diente|fungiert|fungieren|fungierte) als\b", I),
                  "Das Gateway dient als Prüfstelle."),
    "nominalstil": (re.compile(r"\b(Maßnahmen|Aspekte?n?|Lösungen|Optimierung|Implementierung|Gewährleistung|"
                               r"Sicherstellung|Durchführung|Inanspruchnahme)\b"),
                    "Zur Sicherstellung des Datenschutzes erfolgt eine Prüfung."),
    "spruch": (re.compile(r"\b(ist die Sprache de[rs]|die Währung de[rs]|wird zur Falle|am Ende des Tages|"
                          r"Weniger ist mehr)", I),
               "Vertrauen ist die Währung der Führung."),
    "gedankenstrich": (re.compile(r"\s[–—]\s|—"), "Der Coach fragt – und Sie antworten."),
    "chat_reste": (re.compile(r"(Ich hoffe, das hilft|Gerne helfe ich|Natürlich!|Lassen Sie mich wissen|"
                              r"Als KI-Sprachmodell|Gute Frage|Zögern Sie nicht)", I),
                   "Ich hoffe, das hilft Ihnen weiter."),
    "ihr_ja": (re.compile(r"\b(?:Ihr|Ihrem|Ihres|ein|einem|kein|ohne) Ja\b"),
               "Nichts geht ohne Ihr Ja hinaus."),
    "meta_kommentar": (re.compile(r"\b(es ist wichtig zu|wichtig ist(?: es)?, dass|zu beachten ist|"
                                  r"es sei darauf hingewiesen)", I),
                       "Es ist wichtig zu wissen, dass die KI irren kann."),
    "kunstwoerter": (re.compile(r"\b(Spiegel\b|Weiche\b|Fremd-Skill\w*|Modellweg\w*|Datenübergang\w*|"
                                r"KI-Paket\w*|Führungs-Experiment\w*|Mitläufer\w*|Mit KI reden)\b"),
                     "Der Modellweg steht in den Einstellungen."),
    "doppeldeutig": (re.compile(r"\b(?:Erstes|erstes|ersten|erste) Mal\b"),
                     "Pille: Erstes Mal"),
    "analyse_anhang": (re.compile(r", was (?:\w+ ){1,3}(?:unterstreicht|verdeutlicht|belegt)\b"),
                       "Das Gateway ersetzt Namen, was seine Stärke unterstreicht."),
}
# Nur auf Titel angewandt (Überschriften, Titel von Knoten, Fragen, Wege, Rollen).
DOPPELPUNKT_TITEL = (re.compile(r"^[^:]{1,40}:\s"), "Weiche: wofür gerade?")


def eingebettet(text: str) -> str:
    """Der lesbare Teil: bei der Landkarte zwischen den Markern für Mentor, sonst der ganze body."""
    if "<!-- landkarte:anfang -->" in text:
        teil = text.split("<!-- landkarte:anfang -->", 1)[1].split("<!-- landkarte:ende -->", 1)[0]
    else:
        teil = text.split("<body>", 1)[1].split("</body>", 1)[0]
    return re.sub(r"<!--.*?-->", "", teil, flags=re.DOTALL)


def skript(text: str) -> str:
    js = re.split(r'<script id="(?:landkarte|karte)-skript">', text, maxsplit=1)[1].split("</script>", 1)[0]
    js = re.sub(r"/\*.*?\*/", "", js, flags=re.DOTALL)
    return "\n".join(z for z in js.splitlines() if not z.strip().startswith("//"))


def ohne_tags(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", re.sub(r"\$\{[^}]*\}", " ", s))
    return re.sub(r"\s+", " ", html_lib.unescape(s)).strip()


BLOCK = re.compile(r"</?(?:p|li|ul|ol|h[1-6]|div|section|header|main|footer|aside|template|button|span class=\"kt\")\b[^>]*>")


def daten(teil: str):
    m = re.search(r'<script type="application/json" id="[a-z-]+">(.*?)</script>', teil, re.DOTALL)
    assert m, "Datenblock der Karte fehlt"
    return json.loads(m.group(1))


def zeichenketten(wert) -> list[str]:
    """Jede Zeichenkette im Datenblock, auch verschachtelt."""
    if isinstance(wert, dict):
        wert = list(wert.values())
    if isinstance(wert, list):
        return [t for v in wert for t in zeichenketten(v)]
    return [wert] if isinstance(wert, str) else []


def titelwerte(wert) -> list[str]:
    """Jeder Wert eines Felds titel im Datenblock, auch verschachtelt."""
    if isinstance(wert, dict):
        return [*([wert["titel"]] if isinstance(wert.get("titel"), str) else []), *titelwerte(list(wert.values()))]
    if isinstance(wert, list):
        return [t for v in wert for t in titelwerte(v)]
    return []


def sichtbare_texte(text: str) -> list[str]:
    """Jeder Text, den jemand auf der Karte lesen kann: HTML samt Vorlagen und Beschriftungen, der
    Datenblock und die Zeichenketten des Skripts."""
    teil = eingebettet(text)
    html = re.sub(r"<script.*?</script>", " ", teil, flags=re.DOTALL)
    texte = [ohne_tags(block) for block in BLOCK.split(html)]
    texte += [html_lib.unescape(a) for a in re.findall(r'(?:aria-label|placeholder|title|alt)="([^"]+)"', html)]
    texte += zeichenketten(daten(teil))
    js = skript(text)
    literale = re.findall(r"""("(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|`[^`]*`)""", js)
    texte += [ohne_tags(s[1:-1]) for s in literale if len(s) > 2]
    return [t for t in texte if t]


def titel(text: str) -> list[str]:
    teil = eingebettet(text)
    html = re.sub(r"<script.*?</script>", " ", teil, flags=re.DOTALL)
    gefunden = [ohne_tags(h) for h in re.findall(r"<h[1-4][^>]*>(.*?)</h[1-4]>", html, re.DOTALL)]
    gefunden += titelwerte(daten(teil))
    gefunden += re.findall(r'\b(?:titel|t|name):"([^"]+)"', skript(text))
    return gefunden


def treffer(texte: list[str], muster: re.Pattern) -> list[str]:
    return [m.group(0) + " | " + t[max(0, m.start() - 40):m.end() + 40] for t in texte for m in [muster.search(t)] if m]


@pytest.mark.parametrize("name", sorted(MUSTER))
def test_muster_findet_sein_beispiel(name):
    muster, beispiel = MUSTER[name]
    assert muster.search(beispiel), name


def test_doppelpunkt_titel_findet_sein_beispiel():
    assert DOPPELPUNKT_TITEL[0].search(DOPPELPUNKT_TITEL[1])


def test_sichtbare_texte_reichen_bis_in_drawer_und_wegweiser():
    """Die Auslese sieht Kopf, Vorlagen der Drawer, Daten der Skills und Texte des Wegweisers."""
    alles = "\n".join(sichtbare_texte(KARTE.read_text(encoding="utf-8")))
    for probe in ("Landkarte der mentor-skills", "Mit eigener IT oder allein am Rechner", "Heute nur zuhören",
                  "Wo stehen Sie im Coaching?", "Noch kein Weg gewählt.", "Kanban-Board", "Skills im Plugin"):
        assert probe in alles, probe


def test_sichtbare_texte_der_leitplanken_karte():
    """Kopf, verschachtelte Punkte im Datenblock, Dateien für die IT und Zeichenketten des Skripts."""
    text = LEITPLANKEN.read_text(encoding="utf-8")
    alles = "\n".join(sichtbare_texte(text))
    for probe in ("Architekturkarte der Leitplanken", "Scheitert der Hook selbst, sperrt er auch.",
                  "ruft vor jedem Werkzeug den Hook", "Mehr zeigen", "Für die IT"):
        assert probe in alles, probe
    assert "Stufe streng" in titel(text)


def test_fehlerfall_verschachtelter_punkt_faellt_auf():
    text = LEITPLANKEN.read_text(encoding="utf-8").replace(
        "Scheitert der Hook selbst, sperrt er auch.", "Scheitert der Hook selbst, sperrt er auch. Zudem prüft er.", 1)
    assert treffer(sichtbare_texte(text), MUSTER["satzanfang"][0])


def test_fehlerfall_ein_eingeschleuster_satz_faellt_auf():
    text = KARTE.read_text(encoding="utf-8").replace(
        "<p class=\"kurz\">Diese drei Skills", "<p class=\"kurz\">Hier finden Sie drei Skills. Diese drei Skills", 1)
    assert treffer(sichtbare_texte(text), MUSTER["ankuendigung"][0])


@pytest.mark.parametrize("karte", sorted(KARTEN))
@pytest.mark.parametrize("name", sorted(MUSTER))
def test_karte_frei_von_muster(name, karte):
    assert treffer(sichtbare_texte(KARTEN[karte].read_text(encoding="utf-8")), MUSTER[name][0]) == []


@pytest.mark.parametrize("karte", sorted(KARTEN))
def test_keine_doppelpunkt_titel(karte):
    falsch = [t for t in titel(KARTEN[karte].read_text(encoding="utf-8")) if DOPPELPUNKT_TITEL[0].search(t)]
    assert falsch == []


def test_regeldatei_nennt_genau_die_geprueften_muster():
    text = REGELN.read_text(encoding="utf-8")
    genannt = set(re.findall(r"`test:([a-z_]+)`", text))
    assert genannt == set(MUSTER) | {"doppelpunkt_titel"}
    assert "Urteil" in text
    for quelle in ("Anzeichen für KI-generierte Inhalte", "CC BY-SA 4.0", "marmbiz/humanizer-de", "MIT"):
        assert quelle in text, quelle


@pytest.mark.parametrize("einschub,name", [
    ("<h4>Hinterfragen</h4><p>Zudem fragt die KI nach.</p>", "satzanfang"),
    ("<p>Der Coach fragt &mdash; und Sie antworten.</p>", "gedankenstrich"),
])
def test_fehlerfall_auslese_je_block_und_mit_entities(einschub, name):
    """Satzanfang nach einer Überschrift ohne Punkt und ein Gedankenstrich als Entity fallen auf."""
    text = KARTE.read_text(encoding="utf-8").replace('<template id="t-mitlaeufer">',
                                                     '<template id="t-mitlaeufer">' + einschub, 1)
    assert treffer(sichtbare_texte(text), MUSTER[name][0])
