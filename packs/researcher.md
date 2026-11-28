---
title: Researcher
blurb: Sources, quotes and small notes that link to each other.
folders: [sources, notes]
---
# Researcher

## Capture
- source · Source · What is it? A link, book or paper. · match paper|book|article|arxiv|https?://
- quote · Quote · The quote, and where it's from. · match quote|said|wrote

## Tiles
- reading-list · Reading list · doc · from: sources · view: table · columns: [author, year, type, read] · sort: -year · where: read!=yes
- sources · Sources · doc · from: sources · view: table · columns: [author, year, type] · sort: author

## Filing
- A source becomes `sources/<author>-<year>-<short-title>.md` with `author`, `year`, `type` (paper, book, article,
  video), `link` and `read: no` (set `yes` once read).
- A quote goes into its source's note under `## Quotes`, with the page or timestamp.
- Ideas become small notes in `notes/`, one idea each, linking with `[[...]]` to the sources and notes they build on.
