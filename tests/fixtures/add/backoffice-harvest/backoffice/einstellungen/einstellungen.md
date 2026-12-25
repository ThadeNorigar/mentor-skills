---
firma: Feldahorn Beratung
inhaber: Mara Feldahorn
strasse: Beispielweg 12
plz_ort: 00000 Ahornstadt
mail: angebote@feldahorn-beratung.example
ust_satz: 19
angebot_gueltig_tage: 30
zahlungsziel_tage: 14
follow_up_tage: 28
zeiterfassung: harvest
cc_angebot: buero@feldahorn-beratung.example
cc_nachfrage:
cc_follow_up:
cc_vertrag: buero@feldahorn-beratung.example
---

# Einstellungen des Backoffice

Die Einrichtung des Backoffice schreibt diese Datei; ändern Sie sie über `/backoffice` („Einstellungen
ändern“) oder hier von Hand und lassen Sie danach die Prüfung laufen. Ausgangspunkt war die erfundene
Beispielfirma Feldahorn Beratung; ersetzen Sie ihre Angaben durch Ihre eigenen.

- `firma` bis `mail`: Absender auf Angebot und Vertrag.
- `ust_satz`: Umsatzsteuer in Prozent, `0` als Kleinunternehmer.
- `angebot_gueltig_tage`, `zahlungsziel_tage`: Gültigkeit des Angebots und Zahlungsziel in Tagen.
- `follow_up_tage`: so viele Tage nach dem Versand eines Angebots wird nachgefasst, höchstens zweimal.
- `zeiterfassung`: `keiner` (Checkliste zum Selbstanlegen), `harvest` oder `kimai`. Den Zugang trägt
  der Schritt „Projekt anlegen“ ein, nie diese Datei.
- `cc_…`: wer je Dokumentart in Kopie geht, mehrere Adressen mit Komma, leer heißt niemand.

Leistungsarten, Pflichtangaben und Konditionen stehen in `leistungsarten.md`, die Vorlagen in
`vorlagen/`. Der Vertrag für freie Mitarbeitende ist ein Beispiel, keine Rechtsberatung: Lassen Sie
Ihre eigene Fassung prüfen.
