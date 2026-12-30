[![Brain. You already told your AI that. Now it wrote it down.](docs/cover.png)](#try-it-30-seconds)

# Brain

Every new AI chat starts from zero. Brain is one folder of plain markdown notes that you and your AI both read and write, so it already knows. On top sits a front page, like a magazine about your week.

[![tests](https://github.com/zacfink/brain/actions/workflows/tests.yml/badge.svg)](https://github.com/zacfink/brain/actions/workflows/tests.yml)

## In this issue

![The Brain app on the example notes: a cover story headline, what's due and who's waiting](docs/screenshot.png)

**The cover story.** After real work, your AI writes a headline about your week.

**Today and ahead.** Reminders and dates in one list. Mark one done (there's confetti), snooze it, or say "Not doing this" and it never comes back.

**Letters.** Press ⌘K and type any thought. Your AI files it in the right note next time you talk.

**People.** A page each, linked to the projects you share, with a live preview while you edit.

![A person's page open beside the front page](docs/page.png)

**The rules column.** Habits your AI follows every session. It can suggest a new one, and only you can switch it on.

**The pocket edition.** The same front page on your phone, working even with your laptop closed.

There's more inside: [your own tiles, a map of your notes, stats, seven theme families and the rest](HOW-IT-WORKS.md#everything-it-does).

## How it remembers

```mermaid
flowchart LR
  you(["You"]) -- "type a thought" --> notes["~/Notes<br/>plain markdown"]
  notes -- "read at the start<br/>of every session" --> ai(["Your AI"])
  ai -- "writes back<br/>what happened" --> notes
  notes --> page["The front page<br/>Mac, browser, phone"] --> you
```

It works with [Claude Code](https://claude.com/claude-code) through a hook and [Codex](https://github.com/openai/codex) through `AGENTS.md`. They're plain files, so any agent that can open a folder can read them too. There's no database and no account to make. The app only uses Python's standard library and runs on macOS, Windows and Linux.

## Try it (30 seconds)

```bash
git clone https://github.com/zacfink/brain.git
cd brain
python3 app/server.py --notes example      # opens http://127.0.0.1:4747  (Windows: py app\server.py --notes example)
```

`example/` is a fictional student's notes. You need Python 3.9 or later and nothing else.

## Start

Paste one of these into Claude Code or Codex and answer its questions. It sets everything up and ends with a link to open on your phone. Prefer to do it by hand? [Every step is here](SETUP.md).

### Starting fresh

Your AI interviews you and writes your first notes.

<details>
<summary><b>Show the prompt</b></summary>

```text
Set up Brain (https://github.com/zacfink/brain) for me from scratch. Work through it step by step, tell me what
each step is for in one line, and ask me before anything that touches my accounts.

1. Clone https://github.com/zacfink/brain.git into ~/Notes/.brain (keep anything already in ~/Notes), link
   ~/Notes/.brain/bin/brain into ~/.local/bin (create it, and add it to my shell profile's PATH if it isn't
   there), and read ~/Notes/.brain/README.md, SETUP.md and FORMATS.md before going on.
2. Interview me briefly: my name, what I do, my active projects, people I work with, anything due in the next two
   weeks. Then write my first notes in the FORMATS.md shapes: me.md, now.md, one page per project, people pages,
   nudges.md, ideas.md, inbox.md and claude/habits.md (two or three habits from what I told you, status "proposed").
   If you can see my projects folder, calendar or email, use them to fill gaps, and say what you took from where.
3. Connect yourself: if you're Claude Code, add the SessionStart hook from SETUP.md to ~/.claude/settings.json
   (merge, don't overwrite) and SETUP.md's standing instructions to my CLAUDE.md; if you're Codex, run
   python3 ~/Notes/.brain/codex.py. Then run python3 ~/Notes/.brain/build.py.
4. Start the app with `brain` and check it opens at http://127.0.0.1:4747. On a Mac, ask me whether I want it as
   an app; if yes, run ~/Notes/.brain/mac/build.sh (needs Xcode's command line tools) to make ~/Applications/Brain.app.
5. Phone (ask me first): add ".brain/" to ~/Notes/.gitignore, create a PRIVATE GitHub repo "notes" with gh,
   add docs/notes-workflow.yml as .github/workflows/brain.yml plus phone/queue/.gitkeep, commit and push, and wait
   for the Action's first run to write phone/state.json.
6. Walk me through making the phone key (SETUP.md → On your phone, step 3); I paste it to you. Then give me my
   one-tap install link: https://brain.zacfinkelstein.ca/mobile/#c= followed by base64 of
   {"repo":"<me>/notes","token":"<key>"}. Tell me to open it in Safari, tap Share → Add to Home Screen, and treat
   the link like a password. Don't save the key anywhere.
7. Finish with a short list: what's set up, what I should try first, and anything that didn't work.
```

</details>

### From the notes you already have

For an Obsidian vault, a Notion or Apple Notes export, or any folder of markdown or text. It only reads that folder, and never moves, edits or deletes anything in it.

<details>
<summary><b>Show the prompt</b></summary>

```text
Set up Brain (https://github.com/zacfink/brain) for me from the notes I already have. Work through it step by step,
tell me what each step is for in one line, and ask me before anything that touches my accounts.

1. Ask me where my existing notes are (an Obsidian vault, a Notion or Apple Notes export, or any folder of markdown
   or text). Treat that folder as read-only: never move, rename, edit or delete anything in it. If it is ~/Notes
   itself, stop and ask me where Brain's notes should go instead.
2. Clone https://github.com/zacfink/brain.git into ~/Notes/.brain (keep anything already in ~/Notes), link
   ~/Notes/.brain/bin/brain into ~/.local/bin (create it, and add it to my shell profile's PATH if it isn't
   there), and read ~/Notes/.brain/README.md, SETUP.md and FORMATS.md before going on.
3. Skim my existing notes and tell me in a few lines what you found: active projects, people, anything due soon,
   recurring themes. Ask me at most 3 short questions to fill gaps.
4. Draft my Brain notes in the FORMATS.md shapes from what you found: me.md, now.md, one page per active project,
   people pages, nudges.md, ideas.md, inbox.md and claude/habits.md (two or three habits, status "proposed").
   After each fact, note which original file it came from. Leave out anything that looks private (passwords,
   health, money) unless I say to include it. Show me the list of pages before writing them.
5. Connect yourself: if you're Claude Code, add the SessionStart hook from SETUP.md to ~/.claude/settings.json
   (merge, don't overwrite) and SETUP.md's standing instructions to my CLAUDE.md; if you're Codex, run
   python3 ~/Notes/.brain/codex.py. Then run python3 ~/Notes/.brain/build.py.
6. Start the app with `brain` and check it opens at http://127.0.0.1:4747. On a Mac, ask me whether I want it as
   an app; if yes, run ~/Notes/.brain/mac/build.sh (needs Xcode's command line tools) to make ~/Applications/Brain.app.
7. Phone (ask me first): add ".brain/" to ~/Notes/.gitignore, create a PRIVATE GitHub repo "notes" with gh,
   add docs/notes-workflow.yml as .github/workflows/brain.yml plus phone/queue/.gitkeep, commit and push, and wait
   for the Action's first run to write phone/state.json. Then walk me through the phone key (SETUP.md → On your
   phone, step 3) and give me my one-tap install link, as in the from-scratch setup. Don't save the key anywhere.
8. Finish with a short list: what's set up, what came from which of my old notes, what I should try first, and
   anything that didn't work.
```

</details>

## From the editor

I've run every Claude Code session through this since May 2026. As of December 2026 that's 138 session notes, 28 project pages and 23 habits. It helped ship [qweb.dev](https://qweb.dev) and [zacfinkelstein.ca](https://zacfinkelstein.ca), and it handles the weekly admin of a full course load.

The habits are the part I'd copy. Each one exists because something went wrong once. I brought Claude a popular "LLM council" skill that runs 11 subagents per question, and it argued me out of it: same model, fake independence, and 10 to 20 times the tokens for an answer I can get by asking. That argument became a habit. **When I pitch a project, Claude argues against it first.** [See more of my setup](HOW-IT-WORKS.md#my-setup).

## Keep it private

Your notes will hold contacts and personal details, so keep that folder out of public repos. The app only listens on your own computer. [How it's locked down](HOW-IT-WORKS.md#security).

[MIT licensed](LICENSE).
