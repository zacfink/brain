---
title: Builder
blurb: Projects, specs and bugs for people who make software.
folders: [projects, specs, bugs]
---
# Builder

## Capture
- spec · Spec · What should it do, and for whom? · match spec|feature|should let|should be able to
- bug · Bug · What broke, and where? · match bug|broke|broken|crash|crashes|error|doesn't work|not working

## Tiles
- projects-table · Projects · fold · from: projects · view: table · columns: [status, updated, summary] · sort: -updated
- bugs · Bugs · bell · from: bugs · view: board · group: status · columns: [status, project, found] · sort: -found

## Filing
- A spec becomes `specs/<short-name>.md` with `project`, `status: draft` and sections Goal, Not doing, Done when.
  Link it from the project page.
- A bug becomes `bugs/<short-name>.md` with `project`, `found` (YYYY-MM-DD) and `status` (open, fixing, fixed).
- An idea that's really a feature for an existing project goes on that project's page, not `ideas.md`.
