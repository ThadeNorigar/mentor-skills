# Aufruf (eigene Umgebung, nicht im Projekt): uv venv; uv pip install spacy; python -m spacy download de_core_news_md
# und de_core_news_lg; dann python docs/research/2026-12-23-ner-messung.py. Ergebnis: 2026-12-23-pseudonymisierung-spike.md
"""Namen per spaCy-NER (Grundlage von Presidio) gegen Namensliste. Erfundene Personen."""
import json
import pathlib
import time

import spacy

# (Satz, erwartete Namen)
SAETZE = [
    ("Schreib Kai Muster eine Mail wegen seiner Krankmeldung.", ["Kai Muster"]),
    ("Die Abmahnung für Jana Schmid muss bis Freitag raus.", ["Jana Schmid"]),
    ("Frank hat diese Woche wieder gefehlt, wie spreche ich das an?", ["Frank"]),
    ("Herr Koch und Frau Weber streiten sich im Team.", ["Koch", "Weber"]),
    ("Mai Nguyen kommt im Mai aus der Elternzeit zurück.", ["Mai Nguyen"]),
    ("Klaus-Dieter Wolf möchte Teilzeit, Ute Bauer auch.", ["Klaus-Dieter Wolf", "Ute Bauer"]),
    ("Fasse das Gespräch mit Ayşe Özdemir zusammen.", ["Ayşe Özdemir"]),
    ("schreib an kai, dass seine krankmeldung fehlt", ["kai"]),
    ("Wie bewerte ich die Leistung von Ina im letzten Quartal?", ["Ina"]),
    ("Bitte ein Zeugnis für Tobias Engel entwerfen, Eintritt 2019.", ["Tobias Engel"]),
    ("Lukas Fischer und Lea Hoffmann bekommen eine Gehaltserhöhung.", ["Lukas Fischer", "Lea Hoffmann"]),
    ("Kann ich Herrn Dr. Becker wegen der Fehlzeiten abmahnen?", ["Becker"]),
    ("Der Projektplan für die Migration auf Kubernetes ist fertig.", []),
    ("Die Weber-Maschine in Halle Nord ist ausgefallen.", []),
    ("Bitte prüfe den Pull Request und die Tests im Ordner guardrails.", []),
    ("Morgen Meeting mit dem Vertrieb zur Strategie 2027.", []),
    ("Erstelle eine Präsentation über Agile Führung und Scrum.", []),
    ("Wie läuft der Urlaubsantrag im neuen Portal?", []),
]

def treffer(nlp, text):
    return [e.text for e in nlp(text).ents if e.label_ == "PER"]

def bewerte(nlp):
    tp = fn = fp = 0
    fehler = []
    for satz, erwartet in SAETZE:
        gefunden = treffer(nlp, satz)
        for n in erwartet:
            if any(n in g or g in n for g in gefunden):
                tp += 1
            else:
                fn += 1
                fehler.append(("verpasst", n))
        for g in gefunden:
            if not any(n in g or g in n for n in erwartet):
                fp += 1
                fehler.append(("falsch", g))
    return tp, fn, fp, fehler

ROOT = pathlib.Path(__file__).resolve().parents[2]
agent = "\n".join(p.read_text() for p in [ROOT/"CLAUDE.md", ROOT/"guardrails/gateway/kette.py",
        ROOT/"skills/coach/coach/SKILL.md"] if p.exists())

for name in ("de_core_news_md", "de_core_news_lg"):
    nlp = spacy.load(name)
    tp, fn, fp, fehler = bewerte(nlp)
    t = time.perf_counter()
    doc = nlp(agent)
    dauer = time.perf_counter() - t
    per = [e.text for e in doc.ents if e.label_ == "PER"]
    print(json.dumps({"modell": name, "saetze": len(SAETZE), "namen_erwartet": tp + fn, "erkannt": tp,
        "verpasst": fn, "falsch_positiv": fp, "fehler": fehler,
        "agent_kontext_zeichen": len(agent), "agent_sekunden": round(dauer, 2),
        "agent_PER_treffer": len(per), "agent_PER_beispiele": sorted(set(per))[:25]}, ensure_ascii=False, indent=1))
