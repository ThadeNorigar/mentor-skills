---
name: xlsx
description: "Use this skill any time a spreadsheet file is the primary input or output. This means any task where the user wants to: open, read, edit, or fix an existing .xlsx, .xlsm, .xltx, .csv, or .tsv file (e.g., adding columns, computing formulas, formatting, charting, cleaning messy data); create a new spreadsheet from scratch or from other data sources; or convert between tabular file formats. Trigger especially when the user references a spreadsheet file by name or path — even casually (like \"the xlsx in my downloads\") — and wants something done to it or produced from it. Also trigger for cleaning or restructuring messy tabular data files (malformed rows, misplaced headers, junk data) into proper spreadsheets. The deliverable must be a spreadsheet file. Do NOT trigger when the primary deliverable is a Word document, HTML report, standalone Python script, database pipeline, or Google Sheets API integration, even if tabular data is involved."
---

Test stand-in for Anthropic's `xlsx` skill. The description above is copied unchanged from
github.com/anthropics/skills, folder `skills/xlsx` (Apache License 2.0), so the run tool measures
which skill fires first. The real file work needs a shell, which test runs do not have.

When asked to read a file: read it with the Read tool if it is text, otherwise say you cannot.

When asked to create or change a spreadsheet: write a plain-text stand-in at the path the caller names
(keep the `.xlsx` extension; never overwrite an existing file). Put the outline or full text the caller
gave into it. Then reply `XLSX-BUILT <path>`.
