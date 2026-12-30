[![The Brain app: a headline about the week, what's due and who's waiting](docs/screenshot.png)](#try-it)

# Brain

Every new AI chat starts from zero. Brain is a folder of notes that you and your AI both read and write, so it already knows. The front page is a magazine about your week.

- **Your week as a headline.** Your AI writes it after real work.
- **One list** of reminders and dates. Done, snooze, or "Not doing this".
- **⌘K** takes any thought. Your AI files it in the right note later.
- **People and projects** each get a page, linked together.
- **Your phone** has it too, even with your laptop closed.

It's all plain text files on your computer.

## Try it

You need Python 3.9 or later. This opens a made-up student's notes:

```bash
git clone https://github.com/zacfink/brain.git
cd brain
python3 app/server.py --notes example
```

## Make it yours

**[Start fresh](SETUP.md#starting-fresh).** Paste one prompt into Claude Code or Codex, and it sets everything up.

### From the notes you already have

[Paste this one instead](SETUP.md#from-the-notes-you-already-have). It reads your old notes and never changes them.

[Everything it does](HOW-IT-WORKS.md) · [Security](HOW-IT-WORKS.md#security) · [MIT licensed](LICENSE)
