---
name: docx
description: "Use this skill whenever the user wants to create, read, edit, or manipulate Word documents (.docx files) or Word templates (.dotx files). Triggers include: any mention of 'Word doc', 'word document', '.docx', '.dotx', or requests to produce professional documents with formatting like tables of contents, headings, page numbers, or letterheads. Also use when extracting or reorganizing content from .docx or .dotx files, inserting or replacing images in documents, performing find-and-replace in Word files, working with tracked changes or comments, or converting content into a polished Word document. If the user asks for a 'report', 'memo', 'letter', 'template', or similar deliverable as a Word or .docx file, use this skill. Do NOT use for PDFs, spreadsheets, Google Docs, or general coding tasks unrelated to document generation."
---

Test stand-in for Anthropic's `docx` skill. The description above is copied unchanged from
github.com/anthropics/skills, folder `skills/docx` (Apache License 2.0), so the run tool measures
which skill fires first. The real file work needs a shell, which test runs do not have.

When asked to read a file: read it with the Read tool if it is text, otherwise say you cannot.

When asked to create or change a Word document: write a plain-text stand-in at the path the caller names
(keep the `.docx` extension; never overwrite an existing file). Put the outline or full text the caller
gave into it. Then reply `DOCX-BUILT <path>`.
