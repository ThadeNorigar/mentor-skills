#!/usr/bin/env python3
"""Baut die Word-Vorlagen der erfundenen Beispielfirma (mentor-skills-83b.6).

    uv run python scripts/beispielfirma_vorlagen.py [ziel]   # Vorgabe: backoffice/beispielfirma/vorlagen

Die Vorlagen tragen Platzhalter in der Syntax von docxtpl: `{{ kunde.name }}`, Tabellenzeilen mit
`{%tr for p in posten %}`. Jeder Platzhalter steht in einem einzigen Textlauf, damit docxtpl ihn sicher
findet (Recherche docs/research/2026-12-25-docx-zu-pdf.md, Fallstrick 3). Nach einer Änderung hier die
Dateien neu bauen und committen; tests/test_einrichtung.py vergleicht sie mit dem Generator.
"""

from __future__ import annotations

import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parent.parent
ZIEL = ROOT / "backoffice/beispielfirma/vorlagen"
SCHRIFT = "Calibri"


def dokument(titel_kopf: str) -> Document:
    doc = Document()
    stil = doc.styles["Normal"]
    stil.font.name = SCHRIFT
    stil.font.size = Pt(10.5)
    for sec in doc.sections:
        sec.left_margin = sec.right_margin = Cm(2.2)
        kopf = sec.header.paragraphs[0]
        kopf.text = "{{ firma.name }} · {{ firma.strasse }} · {{ firma.plz_ort }}"
        kopf.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        fuss = sec.footer.paragraphs[0]
        fuss.text = f"{titel_kopf} · {{{{ firma.name }}}} · {{{{ firma.mail }}}}"
        fuss.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.core_properties.author = "Feldahorn Beratung (Beispiel)"
    return doc


def absatz(doc: Document, text: str, fett: bool = False, rechts: bool = False):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = fett
    if rechts:
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    return p


def angebot() -> Document:
    doc = dokument("Angebot {{ angebot.nummer }}")
    for zeile in ("{{ kunde.name }}", "{{ kunde.kontakt }}", "{{ kunde.strasse }}", "{{ kunde.plz_ort }}"):
        absatz(doc, zeile)
    absatz(doc, "{{ firma.plz_ort }}, {{ angebot.datum }}", rechts=True)
    doc.add_heading("Angebot {{ angebot.nummer }}: {{ leistungsart }}", level=1)
    absatz(doc, "Guten Tag {{ kunde.kontakt }},")
    absatz(doc, "{{ einleitung }}")
    absatz(doc, "Gern biete ich Ihnen an:")

    tabelle = doc.add_table(rows=3, cols=5)
    tabelle.style = "Table Grid"
    tabelle.alignment = WD_TABLE_ALIGNMENT.CENTER
    for zelle, text in zip(tabelle.rows[0].cells, ("Leistung", "Menge", "Einheit", "Preis netto", "Betrag netto")):
        zelle.paragraphs[0].add_run(text).bold = True
    tabelle.rows[1].cells[0].paragraphs[0].add_run("{%tr for p in posten %}")
    for zelle, text in zip(tabelle.rows[2].cells,
                           ("{{ p.text }}", "{{ p.menge }}", "{{ p.einheit }}", "{{ p.preis }}", "{{ p.betrag }}")):
        zelle.paragraphs[0].add_run(text)
    ende = tabelle.add_row()
    ende.cells[0].paragraphs[0].add_run("{%tr endfor %}")
    for beschriftung, wert in (("Summe netto", "{{ summe.netto }}"),
                               ("Umsatzsteuer {{ summe.ust_satz }}", "{{ summe.ust }}"),
                               ("Gesamt", "{{ summe.brutto }}")):
        zeile = tabelle.add_row().cells
        links = zeile[0].merge(zeile[3])
        links.paragraphs[0].add_run(beschriftung).bold = beschriftung == "Gesamt"
        zeile[4].paragraphs[0].add_run(wert).bold = beschriftung == "Gesamt"

    absatz(doc, "")
    absatz(doc, "Das Angebot gilt bis {{ angebot.gueltig_bis }}. Zahlungsziel: {{ angebot.zahlungsziel }}.")
    absatz(doc, "Ich freue mich auf Ihre Rückmeldung.")
    absatz(doc, "Viele Grüße")
    absatz(doc, "{{ firma.inhaber }}")
    absatz(doc, "{{ firma.name }}")
    return doc


def vertrag() -> Document:
    doc = dokument("Vertrag über freie Mitarbeit")
    doc.add_heading("Vertrag über freie Mitarbeit", level=1)
    absatz(doc, "zwischen")
    absatz(doc, "{{ firma.name }}, {{ firma.strasse }}, {{ firma.plz_ort }}, vertreten durch {{ firma.inhaber }}")
    absatz(doc, "(Auftraggeberin)")
    absatz(doc, "und")
    absatz(doc, "{{ person.name }}, {{ person.strasse }}, {{ person.plz_ort }}, {{ person.mail }}")
    absatz(doc, "(Auftragnehmerin oder Auftragnehmer)")

    abschnitte = [
        ("1. Gegenstand",
         ["Die Auftragnehmerin oder der Auftragnehmer übernimmt im Projekt „{{ projekt.name }}“ für "
          "{{ projekt.kunde }} folgende Leistung: {{ projekt.leistung }}."]),
        ("2. Zeitraum",
         ["Der Auftrag beginnt am {{ projekt.beginn }} und endet am {{ projekt.ende }}."]),
        ("3. Vergütung",
         ["Die Vergütung beträgt {{ verguetung.satz }} netto je {{ verguetung.einheit }}, zuzüglich "
          "Umsatzsteuer, soweit sie anfällt.",
          "Das Budget für diesen Auftrag beträgt höchstens {{ verguetung.budget }} netto. Mehraufwand "
          "darüber hinaus braucht vorher eine Zustimmung in Textform."]),
        ("4. Abrechnung und Zeiterfassung",
         ["Abgerechnet wird {{ abrechnung.rhythmus }} mit einer Rechnung, zahlbar innerhalb von "
          "{{ abrechnung.zahlungsziel }} nach Eingang.",
          "Die Zeiten werden in {{ zeiterfassung.werkzeug }} im Projekt „{{ zeiterfassung.projekt }}“ "
          "erfasst; die Erfassung ist Grundlage der Rechnung."]),
        ("5. Selbstständigkeit",
         ["Die Auftragnehmerin oder der Auftragnehmer ist in der Gestaltung der Arbeit frei, an keine "
          "Arbeitszeiten gebunden und kann auch für andere tätig sein."]),
        ("6. Vertraulichkeit und Datenschutz",
         ["Über alles, was im Auftrag über Kunden und Teilnehmende bekannt wird, ist Stillschweigen zu "
          "wahren, auch nach dem Ende des Auftrags. Personenbezogene Daten werden nur für diesen Auftrag "
          "verarbeitet."]),
        ("7. Schluss",
         ["Änderungen bedürfen der Textform. Ist eine Bestimmung unwirksam, bleibt der übrige Vertrag "
          "wirksam."]),
    ]
    for titel, saetze in abschnitte:
        doc.add_heading(titel, level=2)
        for satz in saetze:
            absatz(doc, satz)

    absatz(doc, "")
    absatz(doc, "{{ firma.plz_ort }}, {{ vertrag.datum }}")
    unterschrift = doc.add_table(rows=2, cols=2)
    for zelle, text in zip(unterschrift.rows[0].cells, ("______________________", "______________________")):
        zelle.paragraphs[0].add_run(text)
    for zelle, text in zip(unterschrift.rows[1].cells, ("{{ firma.inhaber }}", "{{ person.name }}")):
        zelle.paragraphs[0].add_run(text)
    return doc


def main(argv: list[str]) -> int:
    ziel = Path(argv[0]) if argv else ZIEL
    ziel.mkdir(parents=True, exist_ok=True)
    for name, bau in (("angebot.docx", angebot), ("vertrag.docx", vertrag)):
        bau().save(ziel / name)
        print(ziel / name)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
