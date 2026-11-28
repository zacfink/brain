"""Style packs: ready-made ways to organise a brain, one markdown file each in ../packs/.

A pack names the folders it uses, extra capture types (each with its own prompt, and optionally a note it goes
straight into), starter tiles (folder views) and filing rules Claude follows. Turning a pack on creates its folders
and any missing tiles and adds it to `packs:` in me.md; turning it off only removes it from that list, so nothing
the pack made is lost. Packs stack: a student who is job hunting turns on both.

    python3 packs.py                 list packs (* = on)
    python3 packs.py on|off NAME     turn one on or off
    python3 packs.py rules           the filing rules of every pack that's on
"""
import datetime
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import build  # noqa: E402

DIR = os.path.join(os.path.dirname(HERE), "packs")
BASE_KINDS = ("note", "idea", "todo", "person", "routine")


def _section(body, name):
    m = re.search(r"^## %s\n(.*?)(?=^## |\Z)" % name, body, re.M | re.S)
    return m.group(1).strip() if m else ""


def _items(text):
    return [[p.strip() for p in line[2:].split(" · ")] for line in text.splitlines() if line.startswith("- ")]


def load():
    """{name: pack} for every file in packs/, in name order."""
    out = {}
    for f in sorted(os.listdir(DIR)) if os.path.isdir(DIR) else []:
        if not f.endswith(".md"):
            continue
        meta, body = build.parse_frontmatter(open(os.path.join(DIR, f), encoding="utf-8").read())
        # "- key · Label · prompt · to daily/{date}.md · match due|lab": `to` and `match` are optional, any order
        kinds = [{"key": p[0], "label": p[1], "prompt": p[2] if len(p) > 2 else "",
                  "to": next((x[3:] for x in p[3:] if x.startswith("to ")), ""),
                  "match": next((x[6:] for x in p[3:] if x.startswith("match ")), "")}
                 for p in _items(_section(body, "Capture"))]
        tiles = []
        for p in _items(_section(body, "Tiles")):
            fields = dict(x.split(": ", 1) for x in p[3:] if ": " in x)
            tiles.append({"slug": p[0], "title": p[1], "icon": p[2], "fields": fields})
        out[f[:-3]] = {"name": f[:-3], "title": meta.get("title", f[:-3]), "blurb": meta.get("blurb", ""),
                       "folders": build.as_list(meta.get("folders")), "kinds": kinds, "tiles": tiles,
                       "filing": _section(body, "Filing")}
    return out


def _me(notes):
    path = os.path.join(notes, "me.md")
    return path, (open(path, encoding="utf-8").read() if os.path.exists(path) else "")


def active(notes):
    """Names of the packs that are on (me.md `packs:`), skipping any that no longer exist."""
    meta, _ = build.parse_frontmatter(_me(notes)[1])
    have = load()
    return [n for n in build.as_list(meta.get("packs")) if n in have]


def _set_active(notes, names):
    path, text = _me(notes)
    line = "packs: [%s]" % ", ".join(names)
    if re.search(r"^packs:.*$", text, re.M):
        text = re.sub(r"^packs:.*$", line, text, count=1, flags=re.M)
    elif text.startswith("---\n"):
        text = "---\n" + line + "\n" + text[4:]
    else:
        text = "---\n%s\n---\n%s" % (line, text)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return ["me.md"]


def turn_on(notes, name):
    """Create the pack's folders and missing tiles, and add it to me.md. Returns the files it wrote."""
    pack = load()[name]
    written = []
    for folder in pack["folders"]:
        os.makedirs(os.path.join(notes, folder), exist_ok=True)
    os.makedirs(os.path.join(notes, "tiles"), exist_ok=True)
    for t in pack["tiles"]:
        rel = "tiles/%s.md" % t["slug"]
        if os.path.exists(os.path.join(notes, rel)):  # never overwrite a tile someone has edited
            continue
        lines = ["title: " + t["title"], "icon: " + t["icon"]] + ["%s: %s" % kv for kv in t["fields"].items()]
        with open(os.path.join(notes, rel), "w", encoding="utf-8") as f:
            f.write("---\n%s\n---\n" % "\n".join(lines))
        written.append(rel)
    on = active(notes)
    if name not in on:
        written += _set_active(notes, on + [name])
    return written


def turn_off(notes, name):
    on = active(notes)
    return _set_active(notes, [n for n in on if n != name]) if name in on else []


def kinds(notes):
    """Capture types from the packs that are on, in pack order, without repeats."""
    seen, out = set(BASE_KINDS), []
    packs = load()
    for n in active(notes):
        for k in packs[n]["kinds"]:
            if k["key"] not in seen:
                seen.add(k["key"])
                out.append(dict(k, pack=n))
    return out


def target(notes, kind):
    """The note a capture of this kind goes straight into ("daily/2026-11-28.md"), or "" for the inbox."""
    k = next((k for k in kinds(notes) if k["key"] == kind), None)
    return k["to"].replace("{date}", datetime.date.today().isoformat()) if k and k["to"] else ""


def rules(notes):
    """Filing rules for Claude, one block per pack that's on ("" when none are)."""
    packs = load()
    return "\n\n".join("%s pack:\n%s" % (packs[n]["title"], packs[n]["filing"]) for n in active(notes))


if __name__ == "__main__":
    notes = os.environ.get("BRAIN_NOTES") or os.path.dirname(os.path.dirname(HERE))
    args = sys.argv[1:]
    if args[:1] in (["on"], ["off"]) and len(args) == 2:
        print("\n".join((turn_on if args[0] == "on" else turn_off)(notes, args[1])) or "nothing to change")
    elif args == ["rules"]:
        print(rules(notes) or "No packs on.")
    else:
        on = active(notes)
        for p in load().values():
            print("%s %-12s %s" % ("*" if p["name"] in on else " ", p["name"], p["blurb"]))
