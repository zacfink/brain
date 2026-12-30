# How Brain works

[Everything it does](#everything-it-does) · [The files](#how-it-fits-together) · [Style packs](#style-packs) · [Security](#security) · [My setup](#my-setup)

## Everything it does

- **Cover story:** Claude writes a magazine-style headline about your week after real work.
- **Front page:** the cover story leads as the page's headline, notes to self and Up next share one Today list grouped by day, and the other tiles sit in a rail beside it (on the phone, below it). Settings → Layout switches to Tiles or Scroll.
- **Notes to self:** reminders Claude adds only when they help. You can mark them Done (with confetti), snooze them, or say "Not doing this", which retires them for good.
- **Projects:** hide the ones you're not working on; they wait under "Show hidden".
- **How Claude adapts to you:** habits Claude follows every session. Claude can *propose* a new one, and you switch each on or off. You can also brainstorm a habit in the app, and Claude talks it through with you next session. Past habits stay out of the way.
- **⌘K capture:** type a thought, idea, to-do or person. Claude files it into the right note next session.
- **Ideas board:** mark ideas done or dismiss them.
- **Images, PDFs and a web clipper:** paste or drop an image or PDF into a note and it's saved in `attachments/` and shown inline (on the phone too); `![[image.png]]` works like Obsidian. The "Clip to Brain" bookmark in Settings saves any web page you're on as a note in `clips/`.
- **History, diagrams and Canvas:** every note's History button lists its past versions (from git) and restores one. ```mermaid blocks draw as diagrams and `$x^2$` / `$$…$$` as math (on the phone too). Canvas boards (⌘K → New canvas…) are Obsidian-compatible `.canvas` files: text cards, note cards, links between them.
- **Search and links:** ⌘K finds words inside every note, `[[note name]]` links between notes, and each note lists what links to it and what mentions it.
- **Edit in place:** every note, person and project page opens in a side panel with a live markdown preview. ⌘S saves the file.
- **Reopen anything:** copy the command to resume a past Claude Code chat, open a project in VS Code, or open its live site.
- **Map of everything:** if you've run graphify (the Claude Code skill) on your notes (`graphify-out/graph.json`), a Map tile draws the knowledge graph in the app's colours. Hover a dot to see its links, click to open its note, use the legend to focus one cluster, or search it: type a few letters and it suggests matching ideas and clusters, then flies to the one you pick.
- **Themes:** seven families, each with its own modes: Classic and Brain (Light, Soft light, Dark, Soft dark, or Auto to follow your system), Glass (Light or Dark, see-through in the Mac app), Pride (Light or Dark), plus three unique ones, Phosphor, Riso and Swiss. Pick one in **Settings** on either device; with **Sync theme** on (the default, a switch on each) the other follows (shared through `claude/theme.json`), and off each keeps its own.
- **Your own tiles:** drop a markdown file in `tiles/` and it becomes a tile on the board that opens as its own page. An optional `refresh:` command keeps it live (see [Security](#security)). Hide any tile you don't use; the phone hides the same ones. Add `from: people` and `view: table` (or `view: board` with `group: circle`) and the tile becomes a live table or kanban board of that folder's notes, like an Obsidian Base; `columns:`, `sort: -field` and `where: field=value` shape it.
- **Everything we've done:** one self-contained note per session, in a full-width timeline.
- **People & me:** your profile and contacts, in the People tile on the board.
- **On your phone:** a home-screen app with the cover, Up next, Notes to self, projects, ideas, habits and capture. It works with your laptop off, using a private GitHub repo as the backend. [Set it up →](SETUP.md#on-your-phone)
- **Background agents:** anything you capture can start a headless Claude Code agent that files it or does it. [More →](SETUP.md#background-agents-optional)
- **Routines:** your Claude Code routines (scheduled cloud agents) with their schedule and last run; run, pause or resume one from the Mac, see which look unnecessary, and pick from suggested new ones in Capture (Routine). The phone shows them read-only.
- **Stats:** prompts sent, sessions, subagents, tool calls, tokens and storage, with 30-day charts, read straight from Claude Code's transcripts.
- **How well Claude knows you:** Claude logs each bet it makes about what you'll want (a recommended option, a guess, a draft), and Brain scores its calibration.

## How it fits together

```
~/Notes/                      your notes (keep private)
├── INDEX.md                  generated table of contents: Claude reads this first
├── me.md  now.md  nudges.md  ideas.md  inbox.md
├── claude/habits.md
├── projects/<slug>.md        current truth per project
├── people/<slug>.md
├── sessions/YYYY-MM-DD-*.md  one note per Claude Code session (history)
├── agents/                   optional: turns on background agents; one log file per run
├── phone/                    optional: turns on the phone app (queue/ + state.json)
└── .brain/                   this repo
    ├── app/server.py         stdlib HTTP server: reads/writes the notes, serves the app
    ├── app/index.html        the whole UI (vanilla JS, no build)
    ├── app/theme.css         every theme's tokens (colour, type, shape, texture), shared with the phone app
    ├── app/theme.js          theme picking (family/mode, auto), shared with the phone app
    ├── tools/frames/         60fps check: drives Chrome through each theme, reports dropped frames and marks stalls
    ├── app/tiles.js, tiles.css  the tile board, custom tiles included
    ├── app/stats.py          Stats: reads Claude Code's transcripts
    ├── app/routines.py       Routines tile
    ├── app/predictions.py    scores Claude's bets ("How well Claude knows you")
    ├── app/agents.py         background agent runner (queue, one at a time, status files)
    ├── app/sync.py           git pull/commit/push for the phone app
    ├── app/phone.py          applies phone actions on GitHub, writes phone/state.json
    ├── mobile/               the phone app (served from GitHub Pages)
    ├── build.py              regenerates INDEX.md
    ├── session_start.py      Claude Code SessionStart hook
    ├── codex.py              Codex adapter: keeps a brain block in ~/.codex/AGENTS.md
    ├── bin/brain, brain.cmd  launchers (macOS/Linux, Windows)
    ├── mac/                  optional Mac app (Brain.app)
    ├── FORMATS.md            file shapes the app parses
    ├── example/              fictional notes to try it with
    └── tests/                unit tests, run on every push by GitHub Actions
```

**Why markdown files instead of a database?** Claude reads and edits them with the tools it already has. Opening
a file costs nothing until it's needed, and you stay in control of your own data.

## Style packs

Brain can be shaped like the person using it. A **style pack** is a ready-made way to organise notes. It adds:
capture types to ⌘K and the phone, starter tiles (folder views), and rules for where Claude files things. Packs stack.
For example, a student who is job hunting turns on both of those packs.

| Pack | Folders | Capture types | Tiles |
|---|---|---|---|
| Student | courses/, deadlines/ | Assignment, Exam | Deadlines (open ones, by due date), Courses |
| Job seeker | applications/ | Application, Contact | Applications board by status |
| Builder | projects/, specs/, bugs/ | Spec, Bug | Projects table, Bugs board |
| Manager / founder | people/, decisions/ | 1:1, Decision | Follow-ups, Decisions to re-check |
| Creator | content/ | Draft, Post idea | Pipeline board (idea → draft → scheduled → posted) |
| Researcher | sources/, notes/ | Source, Quote | Reading list, Sources |
| Minimal (PARA) | projects/, areas/, resources/, archive/ | (none extra) | Areas, Resources |
| Journal-first | daily/ | Journal (goes straight into today's note) | Days |

You can turn them on in either of these places:
- Settings → **Style packs**, on the Mac or the phone.
- With `python3 .brain/app/packs.py on student`. Run it with no arguments to list the packs.

Turning a pack on does three things:
1. It creates its folders, plus any of its tiles you don't already have. It never overwrites a tile you've edited.
2. It adds the pack to `packs:` in `me.md`.
3. Claude gets the pack's filing rules, both at the start of each session and in each capture agent.

Turning a pack off keeps everything it made. A pack is one markdown file in [`packs/`](packs/), so making your own
is copying one and editing it.

## Security

The server binds to `127.0.0.1` only. Every API call needs a random per-run token embedded in the page, and requests
whose `Host` isn't local are rejected, which blocks DNS rebinding. Reads and writes are limited to `.md` files inside
the notes folder, never dot-folders. Saves detect edits made on disk since you opened a file, so you won't
overwrite Claude's changes.

Your notes folder will likely hold contacts and personal details. Keep it out of public repos, and keep the notes
repo private if you use the phone app. The phone's key can reach only that one repo.

A custom tile's `refresh:` command runs only if that exact command is a line in `~/.config/brain/refresh-allow` on
your Mac. That file is never synced: tiles arrive by git pull, so anyone who could push to your notes repo (the
phone's key can) could otherwise run commands on your computer. Any other tile shows "Not refreshing".

## Notes

The tests run on macOS, Windows and Linux on every push. The app is used daily on macOS with Chrome and Safari. Fonts load from Google Fonts, with system fallbacks when offline. Resume
buttons read session ids from `~/.claude/projects`.

## My setup

**Some of the habits Claude follows every session** (from `claude/habits.md`; each started as something that went wrong once):

| How we talk | How Claude works | What Claude never does |
|---|---|---|
| Lead with the answer, keep it short | Read the brain first, write it back after | Invent facts about my club; real content only |
| Pitch one practical thing, then move far | Check my notes before trawling email and calendar | Relitigate a decision I've already made |
| Argue against a new project idea before building it | Open a task list when work has 3+ steps | Reach me through the terminal (it's the calendar; my laptop stays home) |
| Let me pick more than one answer | Check both calendars before proposing times | Trust a branch other than `main` on the club site |
| Interested, not eager, in outreach | Open finished files for me, and commit + push notes after updating them | Treat an iCloud-synced Desktop like a normal folder |

**Skills I wrote:**
- [`/wild`](skills/wild/SKILL.md): the one exception to "argue first". When I say "go wild", Claude generates 40+ ideas across 8
  forced angles (absurd scale, wrong medium, flip the user, collide my projects, cog sci, startup-in-10-days,
  anti-idea, pure bit), pushes the 5 strangest further, then lands on exactly two: one doable this month and one pure
  fun. Tested against a no-skill baseline: 12 sensible ideas became 45 across every angle, 7 of them physical.
  **Make your own:** paste this into Claude Code and it builds a `/wild` around your projects, your field and your
  constraints, then test-runs it on one of your projects:

  ```text
  Make me a personal /wild skill for Claude Code: a mode I trigger by saying "go wild" that floods me with over-the-top ideas, then lands on the two worth doing.

  Use https://github.com/zacfink/brain/blob/main/skills/wild/SKILL.md as the template. Keep its shape exactly: the flood (40+ one-line ideas under forced lenses, at least 4 per lens), mutate (push the 5 strangest one level further), land it (exactly two picks: "wild but doable this month" with a first step, and "pure fun"), then stop. Keep its common-mistakes table.

  Personalize it to me:
  1. First look for context about me: a CLAUDE.md, a notes folder (like ~/Notes/INDEX.md), my repos. Then ask me at most 3 short questions to fill gaps: my projects, what I study or work on, and my real constraints (time, money, gear, where I usually am).
  2. Rewrite the "Collide projects" lens with my actual projects, and the "Cog sci mode" lens as the deep field I care about (swap it for mine, e.g. economics, biology, music).
  3. Replace one lens with one invented for me. For a designer that might be "make it ugly on purpose"; for a founder, "sell it to your harshest customer".
  4. Rewrite the Grounding section to point at wherever my context actually lives.
  5. Update the description's trigger phrases to include how I'd naturally ask.

  Save it to ~/.claude/skills/wild/SKILL.md. Then test it: run it once on one of my real projects and show me the result, so I can see it works before I rely on it.
  ```

**What I build on:** [Superpowers](https://github.com/obra/superpowers) (brainstorm, then spec, then plan, then
test-first for anything real), [graphify](https://github.com/safishamsi/graphify) (the Map), and the impeccable
design plugin for UI work. Brain is the glue: it's where the habits, the specs and every session's outcome live.

## A year in

I've run every Claude Code session through this since May 2026. As of December 2026 that's 138 session notes, 28 project pages and 23 habits. It helped ship [qweb.dev](https://qweb.dev) and [zacfinkelstein.ca](https://zacfinkelstein.ca), and it handles the weekly admin of a full course load.

The habits are the part I'd copy. Each one exists because something went wrong once. I brought Claude a popular "LLM council" skill that runs 11 subagents per question, and it argued me out of it: same model, fake independence, and 10 to 20 times the tokens for an answer I can get by asking. That argument became a habit. **When I pitch a project, Claude argues against it first.**
