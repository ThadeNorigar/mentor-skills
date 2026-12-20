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
