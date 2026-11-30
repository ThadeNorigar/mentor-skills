# Building the HTML dashboard

The file is one complete HTML page that opens by double-click, offline, with everything embedded.

## Content rules

- One sentence of conclusion on top, taken from the analysis.
- Three to five key figures, each with its period and source.
- Two to four charts, chosen by the question: a course over time as a line, a comparison as bars,
  a share as bars (not a pie) when there are more than four parts.
- One or two filters, only on columns that come along aggregated.
- Company colours when `setup/templates.md` names a template with colours; otherwise the neutral
  colours of the template.
- Only the aggregated numbers the charts show. No raw rows, no names of individuals.

## With a shell: copy the template

1. Copy [assets/dashboard-template.html](assets/dashboard-template.html) to the target path with a
   shell command. It carries the chart library Chartist (MIT) embedded.
2. Replace only the JSON block `<script id="dashboard-data" type="application/json">` with the
   Edit tool. Leave the rest of the file as it is.

Schema of the block:

```json
{
  "lang": "de",
  "title": "Kosten 2026",
  "summary": "Production costs jumped in July; all other months stay within 3 %.",
  "source": "kosten.csv",
  "period": "2026-01 to 2026-08",
  "kpis": [{"label": "Total costs", "value": "1.62 m EUR", "note": "2026-01 to 2026-08, kosten.csv"}],
  "filters": [{"key": "dept", "label": "Department", "all": "All", "values": ["Sales", "Production"]}],
  "charts": [
    {"title": "Costs per month", "type": "line", "labels": ["Jan", "Feb"],
     "series": [{"name": "Sales", "values": [52000, 51000], "tags": {"dept": "Sales"}}],
     "note": "EUR"}
  ]
}
```

- `type`: `line`, `bar` or `hbar` (horizontal bars, for long labels).
- `values`: plain numbers, one per label.
- `tags`: which filter value a series belongs to. A filter hides series whose tag differs; a
  series without the tag always shows.
- Texts in the user's language; set `lang` to it.

## Without a shell

Copying 50 KB of library code by hand is slow and error-prone, so draw the charts yourself as
inline SVG instead: simple bars and lines with axis labels, a `<title>` on
each bar or point for hover, the filters as a small script that shows and hides series. Same
content rules, same layout (conclusion, key figures, charts). Everything inline, light and dark
colours, readable on a phone.
