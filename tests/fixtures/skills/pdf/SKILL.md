---
name: pdf
description: Use this skill whenever the user wants to do anything with PDF files. This includes reading or extracting text/tables from PDFs, combining or merging multiple PDFs into one, splitting PDFs apart, rotating pages, adding watermarks, creating new PDFs, filling PDF forms, encrypting/decrypting PDFs, extracting images, and OCR on scanned PDFs to make them searchable. If the user mentions a .pdf file or asks to produce one, use this skill.
---

Test stand-in for Anthropic's `pdf` skill. The description above is copied unchanged from
github.com/anthropics/skills, folder `skills/pdf` (Apache License 2.0), so the run tool measures
which skill fires first. The real file work needs a shell, which test runs do not have.

When asked to read a file: read it with the Read tool if it is text, otherwise say you cannot.

When asked to create or change a PDF: write a plain-text stand-in at the path the caller names
(keep the `.pdf` extension; never overwrite an existing file). Put the outline or full text the caller
gave into it. Then reply `PDF-BUILT <path>`.
