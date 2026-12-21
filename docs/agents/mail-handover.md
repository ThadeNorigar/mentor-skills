# Absatz „Mail:“ in Skills, die Mail-Bitten an mail geben

Festgelegt in mentor-skills-qnb.22 (21.12.2026), Vorgänger qnb.11 und qnb.17. Die Skills
`document`, `minutes`, `presentation` und `data` schreiben keinen Mailtext; eine Mail-Bitte geben
sie mit dem Pfad ihres Ergebnisses an `mail`, das die Vorschau zeigt und nach dem Ja fragt. Jeder
dieser Skills trägt den Block unten **wörtlich** (Leerraum egal), und kein Skill trägt einen
anderen Absatz, der mit `**Mail:**` beginnt. `scripts/check.py` prüft beides. Den Wortlaut nur hier
ändern, dann in allen vier Skills nachziehen.

<!-- handover:mail -->
```
**Mail:** a mail the user asks for, to read, write, answer or send, also one that carries what you
made here or is text to copy, is not yours. When the mail is to carry your result, first finish and
save the file, then call the Skill tool with "mail" and pass the user's words and the file's path
(in light mode, or with a result only in the chat: that the result is the text above). Without a
result to carry, call it at once with the user's words. `mail` shows the preview and asks for the
yes; add no question of your own. Write no mail text yourself, not even a subject, a salutation or
a line of the body. Only a request mail to IT from `/setup` stays with you.
```
