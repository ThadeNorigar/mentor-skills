---
name: pptx
description: "Use this skill any time a .pptx or .potx file is involved in any way — as input, output, or both. This includes: creating slide decks, pitch decks, or presentations; reading, parsing, or extracting text from any .pptx or .potx file (even if the extracted content will be used elsewhere, like in an email or summary); editing, modifying, or updating existing presentations; combining or splitting slide files; working with templates (.potx), layouts, speaker notes, or comments. Trigger whenever the user mentions \"deck,\" \"slides,\" \"presentation,\" or references a .pptx or .potx filename, regardless of what they plan to do with the content afterward. If a .pptx or .potx file needs to be opened, created, or touched, use this skill."
---

Test stand-in for Anthropic's `pptx` skill. The description above is copied unchanged from
github.com/anthropics/skills, folder `skills/pptx` (Apache License 2.0), so the run tool measures
which skill fires first. The real file work needs a shell, which test runs do not have.

When asked to read a file: read it with the Read tool if it is text, otherwise say you cannot.

When asked to create or change a slide deck: write a plain-text stand-in at the path the caller names
(keep the `.pptx` extension; never overwrite an existing file). Put the outline or full text the caller
gave into it. Then reply `PPTX-BUILT <path>`.
