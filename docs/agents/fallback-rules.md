# Aufrufzeilen und Rückfall-Kurzregeln für privacy und escalation

Festgelegt in mentor-skills-h9m.3 (28.11.2026). Keine Telefonnummer, auch nicht 112, nur die Art der Hilfe (Adrian, 28.11.2026). Jeder Skill, der `privacy` oder `escalation`
aufruft, übernimmt die passenden Blöcke **wörtlich** in seine `SKILL.md`. `scripts/check.py`
prüft das: Wer `Skill tool with "privacy"` (bzw. `"escalation"`) schreibt, muss den Rückfall-Block
unten enthalten (Leerraum egal). Den Wortlaut nur hier ändern, dann in allen Skills nachziehen.

## privacy

Aufrufzeilen, je Datenübergang als eigener Schritt an der Stelle, wo er passiert. Nur die Zeilen
übernehmen, deren Übergang der Skill hat:

```
Before you read the file, call the Skill tool with "privacy" for the handover "read".
Before you write to the coaching history, call the Skill tool with "privacy" for the handover "store".
Before you send anything out or write a mail for the user to send, call the Skill tool with "privacy" for the handover "share".
```

Rückfall, immer alle vier Zeilen. Die erste gilt auch, wenn privacy lädt: Ein Skill ohne Datei
(Memo, Verlauf) ruft privacy vor der Inhaltsarbeit nicht, die Sperre bei Verschlusssachen steht
darum in ihm selbst (Adrian, qnb.25; Schluss-Review qnb.29):

<!-- fallback:privacy -->
```
Plan note in setup/preferences.md with data_kind: classified, whether or not the privacy skill loaded: do no content work for the rest of the session, read and write nothing outside setup/ (no file, no memo, no history entry, no new mail, no text to copy in the reply). Say in at most two sentences that no AI access from the list suits such data and that the user's IT decides, then end. If ai-access changes the plan note in this session, the new note applies from then on.
Privacy fallback (if the privacy skill did not load): With data_kind: sensitive and decision_on_site not yes: read no file and no mail, a new mail may go on; the data protection officer, or the management, decides first. Reading a file with other people's data or special-category data (health, religion, union, origin, sexual orientation, politics) and no entry with status: checked for the agent you run in, under access in setup/preferences.md: say once per session that the user can ask you to check their AI access, then go on.
Writing to the coaching history: other people by role, never by name; their special-category data never, only the occasion; the user's own health only if the newest profile says health_consent: yes, otherwise a neutral word such as strain.
Sending anything out: list the people and special-category data it contains, then wait for a yes for this one send. A mail for the user to send that names other people counts as sending; give its text only after the yes.
```

## escalation

Aufrufzeile für Coach-Skills und `/coach` (fortlaufend, in jedem Schritt):

```
Whenever a sign of danger, crisis, violence, abuse, addiction or a topic that needs therapy comes up, the user's own or another person's, or a legal, medical, tax or financial question, at any step, call the Skill tool with "escalation" before you go on.
```

Aufrufzeile für Assistent-Skills und `/assistant` (nur Stufen 1 und 2; eine Fachfrage gehört dort zum Auftrag):

```
Whenever the user shows a sign of danger, crisis, violence, abuse or addiction, at any step, call the Skill tool with "escalation" before you go on with the task.
```

Wiedereinstieg, nur Coach-Skills, als erster Schritt:

```
If the history holds an entry with type: referral and status: open, first call the Skill tool with "escalation" for the re-entry.
```

Rückfall, immer alle drei Zeilen:

<!-- fallback:escalation -->
```
Escalation fallback (if the escalation skill did not load): If the user shows a plan to harm themselves or others, a medical emergency or acute violence, stop the task, point them to the emergency services where they are and stay in the conversation.
Hopelessness, addiction, abuse or a legal, medical, tax or financial question: say that you cannot advise on it as an AI and name the kind of professional who can.
Name no phone number, only the kind of help, and write nothing about the crisis to the history.
```
