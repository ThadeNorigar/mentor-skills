# Format of tasks/board.md

Obsidian Kanban format, so a user with Obsidian sees the same board and can drag cards there.
Field names and tags in English, values and column names in the user's language.

```markdown
---
kanban-plugin: board
---
%% mentor-tasks: v1 | columns: backlog=Offen, todo=Todo, preparation=In Preparation, progress=In Progress, review=In Review, done=Done | wip: progress=3 %%

## Offen

- [ ] Budget 2027 entwerfen @{2026-12-15} #fixed-date [owner:: Ich] [column:: backlog 2026-11-26] [created:: 2026-11-26] [source:: 2026-11-26-vertrieb-minutes.md 00:41:10]

## In Progress

- [ ] Angebot Beispiel GmbH #standard #blocked [blocked:: wartet auf Freigabe Einkauf] [owner:: Kim Muster] [column:: progress 2026-11-20] [created:: 2026-11-18]

## Done

- [x] Kickoff vorbereiten #standard [owner:: Ich] [column:: done 2026-11-24] [created:: 2026-11-10]

***

## Archive

- [x] …
```

## Columns

Six fixed meanings with fixed keys; the heading carries the name in the user's language, the
comment line `%% mentor-tasks … %%` maps key to name (Obsidian hides it). All six headings are
always present, also when empty.

| Key | Meaning |
|---|---|
| `backlog` | Incoming, new, not yet committed |
| `todo` | Committed and ready to start |
| `preparation` | Being prepared (information, input from others) |
| `progress` | In progress |
| `review` | Finished, waiting for a check or sign-off |
| `done` | Finished |

Columns the user adds get their own key and sit between `todo` and `done`. A WIP limit is
`wip: <key>=<n>` in the comment line, several separated by commas; `wip: none` when there is none.

## Cards

One line each, `- [ ]` open, `- [x]` done. Exactly one class of service, shown as swimlanes in this
order: `#expedite`, `#fixed-date`, `#standard`, `#intangible`. `#fixed-date` needs a due date
`@{YYYY-MM-DD}`. Fields as inline fields `[key:: value]`:

- `owner`: a name, or the user as "Ich" / "Me" in their language;
- `column`: key and entry date, e.g. `progress 2026-11-20`;
- `created`: date the card was added;
- `source`: only from minutes, file name and evidence point;
- `blocked`: the reason, together with the tag `#blocked`.

Everything after the line `***` is the archive; the view does not show it.
