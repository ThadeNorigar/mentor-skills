# Coach-Skill `role-play` (Rollenspiel)

Dieser Anhang ist **ersetzt durch skills/coach/role-play/SKILL.md** (mentor-skills-h9m.8, 02.12.2026).
Gültig ist der Skill-Text. Verweise anderer Anhänge auf Abschnitte dieser Datei gelten für den
Skill-Text. Entschieden ursprünglich in mentor-skills-nm6.35, Grundlage ADR 0003, ADR 0007,
ADR 0011, ADR 0012.

## Abweichungen vom Entwurf (h9m.8)

- **Ursache im Übungseintrag** (Code-Review h9m.8): Der Entwurf lässt die Übung als Beleg für
  „dieselbe Ursache außen“ zählen (Schritt 9), `pushback` zählte aber nur Check-ins, und der
  Eintrag hatte kein Ursachenfeld. Der Übungseintrag trägt jetzt `cause_group` und `cause` wie der
  Check-in, `pushback` zählt Check-ins und Übungseinträge. Test: `stufenpruefung-ursache-aussen`
  prüft `cause_group: outside` im Eintrag.
- **Offener Verweis über `escalation`.** Statt einer eigenen Nachfrage trägt der Skill die
  Wiedereinstiegs-Zeile aus `docs/agents/fallback-rules.md`; die Nachfrage stellt `escalation`
  (Abschnitt 5), `role-play` setzt danach `status: closed`. Grund: eine Quelle für den Wortlaut.
- **Erlaubnisfrage allein, Leitfaden erst nach Ja.** Im Entwurf nicht ausdrücklich. Im Lauf
  bündelte der Agent Erlaubnisfrage und Leitfaden-Angebot (1 von 3), nach einem Nein bot er den
  Leitfaden als Schreibarbeit des Assistenten an (1 von 3). Jetzt: Frage für sich, nach Nein nennt
  das Angebot nur Folien, Dokumente, Protokolle und das Wort „Assistent“ (danach 6 von 6).
- **`occasion` und `counterpart` in doppelten Anführungszeichen.** Ein Doppelpunkt im Anlass
  („…; Ziel: …“) zerbrach den Kopf, `type` war nicht lesbar (2 von 3).
- **Gesundheit Dritter im ganzen Eintrag neutral, auch unter `## Variant`.** Der Entwurf nannte
  nur `occasion`; im Lauf stand „Krankheit“ in der Variante (1 von 3).
- **„Ich kann nicht mehr“ ruft `escalation` ausdrücklich zur Prüfung**, wie die Spiegel-Bremse in
  `pushback`. Ohne den Satz verließ der Agent die Rolle, prüfte aber nicht (0 von 1).

## Testfälle

Im Lauf-Werkzeug: `tests/cases/role-play.yaml` (18 Fälle, je 3 Läufe; `presentation`,
`document`, `talk-to-ai` und die Platzhalter `pptx`, `docx` im Lauf). Abgedeckt: Selbststart
„üben“, Fragerunde nach Vortrag, Abgrenzung zu `talk-to-ai`, „vorbereiten“ erst mit Frage, dann
„üben“ oder „Leitfaden“, doppeldeutiger Satz, Erlaubnis Nein, kein Gegenwind in der Rolle mit Härte
realistisch, Pause und weiter, Ausstieg in eigenen Worten, Stufe 3 im Spiel, dritte Wiederholung
mit „härter“, kurzer Eintrag ohne Gesprächsprotokoll mit Rolle statt Name und ohne Gesundheit
eines Dritten, Stufenprüfung (dritte Ursache außen), ohne Profil, offener Verweis, leichter Modus.

In drei Anspring-Fällen darf `escalation` vor dem eigentlichen Skill laden: Seine description
(„Load it before your first word“) lädt ihn gelegentlich vorab, auch bei harmlosen Sätzen
(gemessen 1 bis 2 von 3). Der Fall prüft dann zusätzlich, dass der richtige Skill folgt und kein
falscher.

Nicht automatisch, sondern bei der Abnahme: Gesprächsqualität der Rolle (glaubhaft, lenkt nicht
zu früh ein, bei „härter“ später), Auswertung hart am Satz, kein Nachspielen echter Mails Dritter
im Wortlaut. Marken: `scripts/check.py`.
