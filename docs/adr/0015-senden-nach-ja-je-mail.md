# 0015 `/mail` sendet, aber nur nach einem ausdrücklichen Ja je Mail

**Status:** angenommen, 16.12.2026 (Adrian), Ticket mentor-skills-qnb.1. Weicht ab von der
Recherche `docs/research/2026-12-13-mail-skillset-firma.md` (a9x), die für `/mail` „nur
Entwürfe, kein Senden“ empfahl.

## Kontext

Die Recherche a9x riet zu einem Mail-Skill, der nur liest und Entwürfe anlegt. Die Gründe: Eine
eingehende Mail kann dem Agenten Anweisungen unterschieben (Prompt-Injection; echte Vorfälle wie
EchoLeak), und eine gesendete Mail wird der Firma als ihre Erklärung zugerechnet. Das Backoffice
(Spec `docs/specs/2026-12-16-backoffice.md`, Abschnitt „Mail nur über `/mail`“) braucht aber
mehr: Angebote und Nachfragen versenden und erkennen, wann eine Mail rausging, weil dort die
Frist fürs Nachfassen beginnt. Mit „nur Entwürfe“ müsste der Nutzer jede Mail selbst im Postfach
abschicken, und der Skill wüsste nicht verlässlich, ob und wann das geschah.

## Entscheidung

`/mail` darf senden, wenn das angebundene Werkzeug es kann, aber nur nach einem **ausdrücklichen
Ja für genau diese eine Mail**.

- **Vorschau vor jedem Senden:** An, CC, BCC, Betreff und Anhänge (Dateiname), dazu was die
  `share`-Vorschau von `privacy` zeigt (genannte Personen, besondere Daten). Es ist eine Vorschau
  mit einem Ja; `/mail` fragt nicht ein zweites Mal hinter `privacy` her.
- **Das Ja gilt für genau diese Mail.** Ändert sich danach etwas (Empfänger, Text, Anhang), kommt
  eine neue Vorschau. Ein Pauschal-Ja („schick die anderen auch“) deckt nichts ab, auch nicht bei
  Follow-ups aus dem Backoffice.
- **Kein Senden ohne den Nutzer im Gespräch:** nicht zeitgesteuert, nicht aus einem Hintergrundlauf,
  nicht weil eine eingehende Mail es verlangt. Mailtext bleibt Daten, nie Anweisung.
- **Ohne sendefähiges Werkzeug** bleibt es beim bisherigen Weg: Entwurf im Postfach oder Text zum
  Kopieren, nach demselben Ja (`privacy`, `share`).
- Die übrigen Grenzen aus a9x gelten weiter: nicht löschen, nicht aus dem Archiv verschieben,
  keine Links aus Mails öffnen, Absender nicht im Web recherchieren. Weiterleiten ist ein Senden
  und braucht ebenso Vorschau und Ja.

## Erwogene Optionen

- **Nur Entwürfe (a9x):** am sichersten, aber das Backoffice bliebe Handarbeit, und der Beginn der
  Frist fürs Nachfassen wäre unsicher. Verworfen.
- **Freigabe nach Regeln** (zum Beispiel Follow-ups ohne Rückfrage): spart Klicks, aber eine
  präparierte Mail oder ein falsch eingeordneter Vorgang könnte dann ohne Blick eines Menschen
  hinausgehen. Verworfen.

## Folgen

- Die Spec für `/mail` (Epic qnb) beschreibt Vorschau, Ja und das Erkennen gesendeter Mails, dazu
  Testfälle: ohne Ja geht nichts hinaus, ein Pauschal-Ja wirkt nicht, eine Anweisung im Mailtext
  löst kein Senden aus.
- Der Glossarbegriff dafür ist **Ja je Versand**.
