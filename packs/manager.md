---
title: Manager / founder
blurb: People, 1:1s and the decisions you've made.
folders: [people, decisions]
---
# Manager / founder

## Capture
- one-on-one · 1:1 · Who, and what came up? · match 1:1|one on one|1on1|catch up with
- decision · Decision · What did you decide, and why? · match decided|decision|going with

## Tiles
- follow-ups · Follow-ups · ppl · from: people · view: table · columns: [follow_up, last_contact, relation] · sort: follow_up
- decisions · Decisions · aim · from: decisions · view: table · columns: [date, check_by, status] · sort: check_by

## Filing
- A 1:1 adds a dated bullet to that person's note in `people/` and updates `last_contact`; anything they're owed
  goes in their `follow_up`.
- A decision becomes `decisions/<date>-<short-name>.md` with `date`, `check_by` (when to look at it again) and
  `status: active`, plus the why and what was ruled out. Replaced decisions get `status: superseded`.
