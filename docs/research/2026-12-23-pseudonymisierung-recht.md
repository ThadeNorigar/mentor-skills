# Recherche: Was Pseudonymisierung und Anonymisierung rechtlich ändern

Stand 23.12.2026. Ticket `mentor-skills-q62.4` (Matrix `skills/base/ai-access/matrix.md`, Spalten
Pseudonymised und Anonymised). Primärtexte, gelesen durch einen Hilfsagenten; EUR-Lex blockte den
Abruf, die Texte kamen über `publications.europa.eu/resource/celex/<CELEX>`. **Keine
Rechtsberatung.**

## Befunde

| Punkt | Befund | Quelle | Sicherheit |
|---|---|---|---|
| Pseudonymisierte Daten | bleiben personenbezogen, wenn sie mit Zusatzwissen einer Person zugeordnet werden können; Maßstab sind die Mittel des Verantwortlichen „or by another person“ | DSGVO ErwG 26 Satz 2, Art. 4 Nr. 5 ([ABl.](https://eur-lex.europa.eu/eli/reg/2016/679/oj)) | 99 % |
| Anonyme Daten | DSGVO gilt nicht („does not therefore concern the processing of such anonymous information“) | DSGVO ErwG 26 | 99 % |
| Relativer Ansatz beim Empfänger | pseudonymisierte Daten sind „not … in all cases and for every person, personal data“; für einen Empfänger nicht personenbezogen nur, wenn er die Maßnahmen nicht aufheben **und** die Person nicht über andere Mittel (Abgleich mit weiteren Angaben) erkennen kann | EuGH 04.09.2025, C-413/23 P, EDSB/SRB, ECLI:EU:C:2025:645, Rn. 77, 86 ([Urteil](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:62023CJ0413)) | 95 % |
| Beim Verantwortlichen | bleiben sie personenbezogen (Rn. 76); Informationspflicht über Empfänger aus Sicht des Verantwortlichen zum Zeitpunkt der Erhebung (Rn. 111 f.) | ebd. | 95 % |
| Übertragung auf die DSGVO | Urteil legt VO 2018/1725 (EU-Organe) aus, gleicher Wortlaut | ebd. | 85 % |
| EDSA-Leitlinien 01/2025 | angenommen 16.01.2025 als Konsultationsfassung; pseudonymisierte Daten personenbezogen, auch wenn Daten und Zusatzwissen bei verschiedenen Stellen liegen (strenger als der EuGH); beim Drittlandtransfer nur „supplementary measure“ (Rn. 63), Kapitel V gilt weiter | [Leitlinien](https://www.edpb.europa.eu/system/files/2025-01/edpb_guidelines_202501_pseudonymisation_en.pdf) | 90 %; Endfassung nicht gefunden (70 %) |
| KI-Verordnung Art. 5 Abs. 1 Buchst. f | verboten: Emotionserkennung am Arbeitsplatz und in Bildungseinrichtungen, außer aus medizinischen oder Sicherheitsgründen; anwendbar seit 02.02.2025 (Art. 113 Buchst. a) | [VO 2024/1689](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) | 99 % |
| Digitaler Omnibus | VO 2026/1744 vom 08.07.2026 ergänzt Art. 5 Abs. 1 um Buchst. ba, bb (intime Darstellungen, Missbrauchsmaterial, ab 02.12.2026); Buchst. f unverändert | [VO 2026/1744](https://eur-lex.europa.eu/eli/reg/2026/1744/oj) | 90 % |

## Folgen für mentor-skills

- Pseudonymisieren senkt die Untergrenze nicht: Beim Verantwortlichen bleiben die Daten
  personenbezogen, ein Transfer bleibt ein Transfer. Beim Anbieter könnten sie nach dem EuGH als nicht
  personenbezogen gelten, aber die Gateway-Kette ersetzt nur Namen der Personenliste und erkannte
  Kennungen; der übrige Text geht im Klartext hinaus und erlaubt oft den Abgleich. Das stützt die
  Entscheidung aus q62.7 (Modellwahl wie durchlassen).
- Anonymisieren hängt am übrigen Text; ein niedrigerer Modellweg für eine Klasse „nur anonym“ bleibt
  eine Entscheidung vor Ort.

## Offen

- Endfassung der EDSA-Leitlinien 01/2025; Leitlinien 02/2026 zur Anonymisierung (Konsultation,
  Juli 2026) nicht gelesen.
- Änderungstext der VO 2026/1744 nur maschinell durchsucht.
