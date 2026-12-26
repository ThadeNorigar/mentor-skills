# Third-party notices

mentor-skills is MIT-licensed (see `LICENSE`). Foreign skills are linked and installed,
never copied into this repository. Where text from another project flows into a skill,
it is listed here with source, license and the skill that uses it.

| Source | License | Used in | What |
|---|---|---|---|
| [magnus919/agent-skills › life-coach](https://github.com/magnus919/agent-skills/tree/main/life-coach) | MIT | `skills/base/escalation` | Idea of graded escalation stages and of a referral that names the limit and the kind of help. No text copied; rewritten in our own words from the spec. |
| [Chartist 1.3.0](https://github.com/chartist-js/chartist) | MIT (or WTFPL), Copyright (c) 2013 Gion Kunz | `skills/assistant/data` | Chart library embedded unchanged in `assets/dashboard-template.html`, so the dashboard works offline. Notice kept in the file head. |
| [anthropics/skills](https://github.com/anthropics/skills) › `pptx`, `docx`, `pdf`, `xlsx` | Apache-2.0 | `tests/fixtures/skills/` (tests only) | The four `description` lines copied unchanged into test stand-ins, to measure which skill fires first. The skills themselves are linked and installed, never copied. |
| [anasahmed07/Outlook-Classic-MCP](https://github.com/anasahmed07/Outlook-Classic-MCP), commit `6e76438` | MIT, Copyright (c) 2026 Anas Ahmed Shaikh | `skills/base/mail` | Patterns in `scripts/outlook_com.py`: path check with `resolve()` and `relative_to()`, date format for `Restrict`, reading a draft before `Send()`, folder by path, SMTP address of Exchange users. Rewritten, no file copied; origin named in the script head. |
| [Montserrat](https://github.com/JulietaUla/Montserrat) | SIL Open Font License 1.1, Copyright 2011 The Montserrat Project Authors | `docs/landkarte.html` | Variable font, Latin subset (weights 300 to 700), embedded unchanged as base64 in the page style, so the standalone map loads nothing from outside. Same file as in Mentor (`static/fonts/montserrat-latin.woff2`). License text: `docs/fonts/LICENSE-montserrat.txt`. |

## Checked and kept out

Limits that hold for every change to the skills named. Moved here from the spec attachments when
they were cut back to pointers (mentor-skills-h9m.11); the full reasoning is in
`git show 1a95d69:docs/specs/2026-11-26-mentor-skills-v1/<skill>.md`.

| Source | License | Skill | Rule |
|---|---|---|---|
| Anthropic course “AI Fluency” (Dakan, Feller) | CC BY-NC-SA 4.0 (read from a search result and a PDF excerpt, 75 %) | `skills/assistant/talk-to-ai` | Background only. Not MIT-compatible: no text taken over, and the names “AI Fluency”, “4D” and “CLEAR” never appear in the skill text. |
| Optimizely “markademy-coach” SKILL.md | none stated | `skills/assistant/talk-to-ai` | Evidence only that learning skills start on request; nothing taken over. |
| Obsidian Kanban (`community-archive/obsidian-kanban`) | GPL-3.0 | `skills/assistant/tasks` | Only the file format is used (`kanban-plugin: board`, `##` per column, `- [ ]` per card). No code. |
| `ioniks/MarkdownTaskManager` | MPL-2.0 | `skills/assistant/tasks` | Checked and rejected (no Safari, no time in column, no .ics, dormant). Not shipped, not recommended. |
