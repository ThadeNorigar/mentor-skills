# 0009 Einstiegsberatung als öffentlicher Teil von Mentor auf adrianphilipp.de

**Status:** angenommen, 19.11.2026 (Adrian), Ticket mentor-skills-nm6.16; Reihenfolge der Pakete ergänzt durch ADR 0010; **Paketwahl (vier Fragen, Kosten, Einrichtung je Paket) ersetzt durch ADR 0013** (06.12.2026). Es gilt nur noch: öffentliche Seite auf adrianphilipp.de vor dem Setup.

## Kontext

Ohne passendes Paket aus Agent und Modell-Anbieter läuft kein Skill. Die Recherche
(`docs/research/2026-11-19-dsgvo-pakete.md`) fand vier datenschutztaugliche Pakete, keins davon richtet eine
Führungskraft ohne Hilfe ein. Die Beratung muss also stattfinden, bevor der Nutzer einen Agenten
hat. Deshalb kann sie kein Skill sein.

## Entscheidung

- Eine **Einstiegsberatung** führt mit vier Fragen zu genau einem Paket: freigegebene Firmen-KI
  (wird bevorzugt), Daten nur in der EU oder AVV reicht, einmalige IT-Hilfe vorhanden, Abo oder
  Abrechnung nach Verbrauch. Dazu erklärt sie die Kosten: Abo gegen API nach Verbrauch, wann was lohnt.
- Sie ist ein **öffentlicher, interaktiver Teil der Mentor-App auf adrianphilipp.de**, ohne
  Anmeldung, auf Deutsch mit Umschalter auf Englisch. Nicht im Skillset-Repo, nicht als README,
  nicht als Prompt für einen Gratis-Chat.
- Die Seite enthält die Einrichtungsanleitung je Paket. Der Skill `/ai-access` (früher `/ki-zugang`)
  richtet nicht mehr ein, sondern prüft im laufenden Agenten Region, AVV und Training und hilft
  beim späteren Paketwechsel.
- Laufende KI-Beratung (welches Werkzeug für welche Aufgabe) gehört nicht dazu; das bleibt beim
  Skill-Katalog in `/setup` (mentor-skills-nm6.24, nm6.30).

## Folgen

- Gebaut wird im Mentor-Repo, nach der abgenommenen Spec. Die Spec beschreibt nur Inhalt und Ablauf.
- Die Seite ist eine ausdrücklich öffentliche Seite im Sinne der Pocket-ID-Regel (APC-Umfeld).
- Preise und Pakete veralten; jemand muss sie pflegen (offene Frage auf der Karte).
- Das offene Skillset verweist auf eine Seite in Adrians eigener App: Fällt die App weg, fehlt
  der Einstieg.
