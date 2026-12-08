#!/usr/bin/env python3
"""brain find: the notes most likely to answer a question, by meaning, with memory of what worked before.

    brain find "where's my resume"          top 5: path · title · one line
    brain find --json "q"                   same, as JSON
    brain find --won "q" path/to/note.md     remember that this note answered q (tried first next time a similar q comes)
    brain find --index                      embed new/changed notes now
    brain find --seen                       Claude PostToolUse hook (Read/Edit): a note opened for the question = a win
    brain find --scan [--backfill]          log wins from Codex + Antigravity logs (--backfill: past Claude sessions too)
    brain find --hook                       Claude UserPromptSubmit hook: first prompt of a session only, prints likely notes

Meaning = a local embedding model (Ollama `qwen3-embedding:0.6b`, ~20 ms per question, nothing leaves the Mac) plus a
little word matching (BM25). No Ollama? Falls back to word matching alone. Vectors and memory live in
~/.cache/brain-find/ (re-embedded only when a note changes). Bench: ~/Notes/explainers/real-bench/.
"""
import glob
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

CACHE = os.path.expanduser(os.environ.get("BRAIN_FIND_CACHE") or "~/.cache/brain-find")
OLLAMA = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
OLLAMA = OLLAMA if OLLAMA.startswith(("http://", "https://")) else "http://" + OLLAMA  # OLLAMA_HOST is often bare host:port
DOWN = (OSError, ValueError, KeyError)  # Ollama off, bad host, missing model: fall back, never crash
MODEL = os.environ.get("BRAIN_FIND_MODEL", "qwen3-embedding:0.6b")  # beat nomic-embed-text on reworded questions (real-bench/bench2.py)
DOC_P, QUERY_P = ("search_document: ", "search_query: ") if MODEL.startswith("nomic") else \
                 ("", "Instruct: Given a personal question, retrieve the note that answers it\nQuery: ")
SKIP_TOP = {"chats", "archive", "graphify-out", "explainers"}
WORD_WEIGHT, MEMORY_SIM, HOOK_MIN = 0.01, 0.7, 0.56  # picked on the real-notes bench for qwen3-embedding
STOP = set("a an the is are do does i we to of for in on at it my and or be can how what when where who why which should did was with this that me".split())


def toks(s):
    return [w[:-1] if len(w) > 4 and w.endswith("s") else w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP]


def embed(texts, timeout=10):
    out = []
    for i in range(0, len(texts), 8):
        req = urllib.request.Request(OLLAMA + "/api/embed", json.dumps({"model": MODEL, "input": texts[i:i + 8], "truncate": True, "options": {"num_ctx": 2048}}).encode())
        out += json.load(urllib.request.urlopen(req, timeout=timeout))["embeddings"]
    return [[x / (math.sqrt(sum(y * y for y in v)) or 1) for x in v] for v in out]


def load(name, default):
    try:
        with open(os.path.join(CACHE, name)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(name, data):
    os.makedirs(CACHE, exist_ok=True)
    tmp = os.path.join(CACHE, "%s.%d.tmp" % (name, os.getpid()))  # concurrent hooks must not share a tmp file
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.replace(tmp, os.path.join(CACHE, name))


def per_root(name):
    """Cache file for this notes folder (tests and other vaults never touch ~/Notes's cache)."""
    tag = hashlib.sha1((os.path.realpath(build.NOTES) + "|" + MODEL).encode()).hexdigest()[:10]
    return name.replace(".json", "-%s.json" % tag)


def ready():
    """True once this notes folder has been indexed (brain find --index, or any brain find run)."""
    return os.path.exists(os.path.join(CACHE, per_root("vectors.json")))


def notes():
    docs = [d for d in build.load_notes() if d["path"].split("/")[0] not in SKIP_TOP]
    for d in docs:
        d["text"] = d["path"].replace("/", " ").replace("-", " ") + "\n" + str(d["title"]) + "\n" + d["body"]
        d["mtime"] = os.path.getmtime(os.path.join(build.NOTES, d["path"]))
    return docs


def vectors(docs, fresh=True):
    """{path: vector}, embedding only notes that are new or changed (fresh=False: cached ones only, never slow).
    None if Ollama isn't reachable."""
    cache = load(per_root("vectors.json"), {})
    stale = [d for d in docs if cache.get(d["path"], {}).get("mtime") != d["mtime"]]
    if not fresh:
        return {p: c["v"] for p, c in cache.items()}
    if stale:
        try:
            vs = embed([DOC_P + d["text"][:6000] for d in stale], timeout=120)
        except DOWN:
            return None
        for d, v in zip(stale, vs):
            cache[d["path"]] = {"mtime": d["mtime"], "v": v}
    live = {d["path"] for d in docs}
    if stale or set(cache) - live:
        save(per_root("vectors.json"), {p: c for p, c in cache.items() if p in live})
    return {p: cache[p]["v"] for p in live}


def bm25(q, docs):
    tf = [{} for _ in docs]
    for i, d in enumerate(docs):
        for w in toks(d["text"]):
            tf[i][w] = tf[i].get(w, 0) + 1
    n, dl = len(docs), [sum(t.values()) or 1 for t in tf]
    avg, qw = sum(dl) / max(n, 1), set(toks(q))
    df = {w: sum(w in t for t in tf) for w in qw}
    return [sum(math.log(1 + (n - df[w] + .5) / (df[w] + .5)) * t[w] * 2.2 / (t[w] + 1.2 * (.25 + .75 * dl[i] / avg))
                for w in qw if w in t) for i, t in enumerate(tf)]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def find(q, n=5, fresh=True):
    """[(path, title, score, why)] best first. why: 'memory' | 'meaning' | 'words'."""
    docs = notes()
    words = bm25(q, docs)
    vs, qv = None, None
    try:
        if fresh or ready():  # hook path on a never-indexed folder: words only, no slow first embed
            qv = embed([QUERY_P + q], timeout=3)[0]
            vs = vectors(docs, fresh)
    except DOWN:
        pass
    if vs and qv:
        cos = [dot(qv, vs[d["path"]]) if d["path"] in vs else 0 for d in docs]
        scores, why = [c + WORD_WEIGHT * w for c, w in zip(cos, words)], "meaning"
    else:
        scores, cos, why = words, words, "words"
    order = sorted(range(len(docs)), key=lambda i: -scores[i])
    hits = [(docs[i]["path"], docs[i]["title"], round(cos[i], 3), why) for i in order if scores[i] > 0][:n]
    if qv:  # memory: answers to similar past questions go first (newest first), if the note still exists
        by_path = {d["path"]: d for d in docs}
        past = sorted(((dot(qv, m["v"]), m) for m in load(per_root("memory.json"), [])), key=lambda x: -x[0])
        first = [p for s, m in past if s >= MEMORY_SIM for p in m["answers"] if p in by_path]
        if first:
            first = list(dict.fromkeys(first))
            hits = [(p, by_path[p]["title"], 1.0, "memory") for p in first] + [h for h in hits if h[0] not in first]
    return hits[:n]


def won(q, path, source="manual", first=None):
    path = note_rel(path, build.NOTES)  # '~/Notes/x.md', '/abs/x.md' or 'x.md' -> 'x.md'; '' if not a countable note
    if not path:
        return
    os.makedirs(CACHE, exist_ok=True)
    with open(os.path.join(CACHE, "wins.jsonl"), "a") as f:  # every win, kept: future training data (explainers/train)
        f.write(json.dumps({"ts": int(time.time()), "q": q, "path": path, "source": source, "first": first}) + "\n")
    mem = load(per_root("memory.json"), [])
    m = next((m for m in mem if m["q"] == q), None)
    if not m:
        try:
            m = {"q": q, "v": embed([QUERY_P + q], timeout=5)[0], "answers": []}
        except DOWN:  # Ollama off: the win is still in wins.jsonl, memory catches up next time
            return
        mem.append(m)
    m["answers"] = [path] + [p for p in m["answers"] if p != path][:4]
    save(per_root("memory.json"), mem[-2000:])


def real_question(q):
    """Worth remembering: not a follow-up like "go for it" / "could we fix it?" that only makes sense in context."""
    return len(q) >= 20 and len(toks(q)) >= 2


def hook():
    """UserPromptSubmit. Every prompt: remember it per session (so --seen can log wins). First prompt of a session:
    name the notes that likely matter. Silent on any error."""
    try:
        data = json.load(sys.stdin)
        q, sid = (data.get("prompt") or "").split("\n\n(brain find:")[0].strip(), data.get("session_id") or ""
        if sid:
            seen = load("hook-seen.json", [])
            save("prompt-%s.json" % re.sub(r"[^\w-]", "", sid)[:80],
                 {"q": q if real_question(q) else "", "logged": [], "first": sid not in seen})
        seen = load("hook-seen.json", [])
        if os.environ.get("BRAIN_FIND_NOHOOK") or not q or sid in seen or not real_question(q):  # Scout adds its own notes
            return
        save("hook-seen.json", (seen + [sid])[-500:])
        hits = [h for h in find(q, 3, fresh=False) if h[3] == "memory" or (h[3] == "meaning" and h[2] >= HOOK_MIN)]
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "--index"], start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # embed new/changed notes for next time
        if hits:
            print("[brain find] Notes that may answer this (check before trusting): "
                  + " | ".join(f"~/Notes/{p} ({t})" for p, t, _, _ in hits))
    except Exception:
        pass


ALWAYS_READ = {"INDEX.md", "README.md", "now.md", "nudges.md", "waiting.md", "inbox.md", "claude/habits.md", "models.md"}


def note_rel(path, cwd=None):
    """'deadlines/x.md' if path is a note worth counting as a win (absolute, ~, or relative to cwd), else ''."""
    path = os.path.expanduser(path.strip("'\"`"))
    if not os.path.isabs(path):
        if not cwd:
            return ""
        path = os.path.join(cwd, path)
    path, root = os.path.realpath(path), os.path.realpath(build.NOTES) + os.sep
    rel = path[len(root):] if path.startswith(root) else ""
    ok = rel.endswith(".md") and rel not in ALWAYS_READ and rel.split("/")[0] not in SKIP_TOP | build.SKIP_DIRS
    return rel if ok and os.path.exists(path) else ""


NOTE_PATH = re.compile(r"(?:~|/Users/[^/\s]+)/Notes/[\w./ -]*?\.md|(?<![\w/~.-])[\w-][\w./-]*\.md")


def scan_turns(turns, source, start=0):
    """turns: [(question, [(text, cwd), ...tool steps in order])]. First 2 notes touched per real question = wins."""
    n, first = 0, start == 0  # first: the session's opening question (stands on its own; follow-ups need context)
    for q, steps in turns:
        q = q.split("(brain find:")[0].strip()
        if not real_question(q) or q.startswith(("<", "#", "[", "Caveat:", "You ", "You're ")) or len(q) >= 500:
            continue  # program-written prompts (Roundtable seats, README writers, injected context) aren't Zac's questions
        got = []
        for text, cwd in steps:
            for m in NOTE_PATH.findall(text):
                rel = note_rel(m, cwd)
                if rel and rel not in got:
                    got.append(rel)
                    break  # first note per step: later ones are usually inside its output
            if len(got) >= 2:
                break
        for rel in got:
            won(q, rel, source, first)
            n += 1
        first = False
    return n


def codex_turns(path, start):
    turns, cwd, lines = [], None, open(path, encoding="utf-8", errors="replace").read().splitlines()
    for line in lines[start:]:
        try:
            d = json.loads(line)
        except ValueError:
            continue
        p = d.get("payload") or {}
        cwd = p.get("cwd") or cwd
        if p.get("type") == "message" and p.get("role") == "user":
            text = " ".join(c.get("text", "") for c in p.get("content") or [] if isinstance(c, dict))
            turns.append([text, []])
        elif p.get("type") in ("function_call", "custom_tool_call", "local_shell_call") and turns:
            turns[-1][1].append((json.dumps(p.get("arguments") or p.get("input") or p.get("action") or ""), cwd))
    return turns, len(lines)


def agy_turns(db, start, prompts):
    import sqlite3
    turns, last, todo = [], start, list(prompts)
    con = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
    try:
        for idx, kind, blob in con.execute("select idx, step_type, step_payload from steps where idx >= ? order by idx", (start,)):
            text, last = (blob or b"").decode("utf-8", "replace"), idx + 1
            if kind == 14:  # a user message; its text is in history.jsonl (taken in order, so repeats map right)
                k = next((k for k, q in enumerate(todo) if q[:40] and q[:40] in text), None)
                if k is not None:
                    turns.append([todo[k], []])
                    del todo[:k + 1]
            elif kind == 132 and turns:  # tool calls only (15 = the model's own reply text)
                turns[-1][1].append((text, None))
    finally:
        con.close()
    return turns, last


def claude_turns(path, start):
    turns, lines = [], open(path, encoding="utf-8", errors="replace").read().splitlines()
    for line in lines[start:]:
        try:
            d = json.loads(line)
        except ValueError:
            continue
        c = (d.get("message") or {}).get("content")
        if d.get("type") == "user" and not d.get("isMeta"):
            if isinstance(c, list) and not any(b.get("type") == "tool_result" for b in c if isinstance(b, dict)):
                c = " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
            if isinstance(c, str) and c.strip():
                turns.append([c, []])
        elif d.get("type") == "assistant" and isinstance(c, list) and turns:
            for b in c:
                if b.get("type") == "tool_use" and b.get("name") in ("Read", "Edit", "MultiEdit"):
                    turns[-1][1].append(((b.get("input") or {}).get("file_path", ""), None))
                elif b.get("type") == "tool_use" and b.get("name") == "Bash":  # cat/sed/grep on notes count too
                    turns[-1][1].append(((b.get("input") or {}).get("command", ""), d.get("cwd")))
    return turns, len(lines)


def scan(backfill_claude=False):
    """Log wins from Codex and Antigravity (Gemini) session logs, picking up where the last scan stopped.
    backfill_claude: also read past Claude Code transcripts once (live Claude wins come from the --seen hook)."""
    state, total = load("scan.json", {}), {}
    sources = [("codex", sorted(glob.glob(os.path.expanduser("~/.codex/sessions/*/*/*/rollout-*.jsonl"))), codex_turns)]
    agy = os.path.expanduser("~/.gemini/antigravity-cli")
    try:
        hist = [json.loads(l) for l in open(os.path.join(agy, "history.jsonl"), encoding="utf-8")]
    except (OSError, ValueError):
        hist = []
    by_conv = {}
    for h in hist:
        if h.get("conversationId") and h.get("type") != "slash_command":
            by_conv.setdefault(h["conversationId"], []).append(h.get("display", ""))
    sources.append(("gemini", sorted(glob.glob(os.path.join(agy, "conversations", "*.db"))),
                    lambda f, st: agy_turns(f, st, by_conv.get(os.path.basename(f)[:-3], []))))
    if backfill_claude:
        sources.append(("claude-history", sorted(glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl"))), claude_turns))
    for source, files, reader in sources:
        for f in files:
            key, mtime = source + ":" + f, os.path.getmtime(f)
            old = state.get(key, {})
            if old.get("mtime") == mtime:
                continue
            try:
                turns, upto = reader(f, old.get("upto", 0))
                total[source] = total.get(source, 0) + scan_turns(turns, source, old.get("upto", 0))
            except Exception:
                continue
            state[key] = {"mtime": mtime, "upto": upto}
    save("scan.json", state)
    return total


def seen():
    """PostToolUse (Read/Edit/Bash): a note opened while answering the session's last real question = a win for it.
    At most 2 per question; skips notes read every session. Logs in the background, never blocks."""
    try:
        data = json.load(sys.stdin)
        ti = data.get("tool_input") or {}
        if "command" in ti:  # Bash: first note the command names (cat/sed/head on a note)
            rel = next((r for r in (note_rel(m, data.get("cwd")) for m in NOTE_PATH.findall(ti["command"])) if r), "")
        else:
            rel = note_rel(ti.get("file_path") or "")
        if not rel:
            return
        name = "prompt-%s.json" % re.sub(r"[^\w-]", "", data.get("session_id") or "")[:80]
        st = load(name, {})
        if not st.get("q") or rel in st["logged"] or len(st["logged"]) >= 2:
            return
        st["logged"].append(rel)
        save(name, st)
        won(st["q"], rel, "claude", st.get("first"))
    except Exception:
        pass


def main(argv):
    if argv[:1] == ["--hook"]:
        return hook()
    if argv[:1] == ["--seen"]:
        return seen()
    if argv[:1] == ["--index"]:  # the Claude hook runs this in the background: embed changed notes, then scan logs
        for f in glob.glob(os.path.join(CACHE, "prompt-*.json")):  # one per Claude session; keep 3 days
            if time.time() - os.path.getmtime(f) > 3 * 86400:
                os.remove(f)
        ok = vectors(notes()) is not None
        ok and scan()
        return 0 if ok else 1
    if argv[:1] == ["--scan"]:
        print(json.dumps(scan(backfill_claude="--backfill" in argv)))
        return 0
    if argv[:1] == ["--won"] and len(argv) == 3:
        return won(argv[1], argv[2])
    as_json = "--json" in argv
    q = " ".join(a for a in argv if a != "--json").strip()
    if not q:
        print(__doc__.strip().split("\n\n")[1])
        return 1
    hits = find(q)
    if as_json:
        print(json.dumps([{"path": p, "title": t, "score": s, "why": w} for p, t, s, w in hits]))
    else:
        for p, t, s, w in hits:
            print(f"{p}  ·  {t}  ({w} {s})")


def selfcheck():
    assert toks("The printers jammed") == ["printer", "jammed"]
    docs = [{"text": "bike parking code"}, {"text": "coffee beans order"}]
    s = bm25("where do I park my bike", docs)
    assert s[0] > s[1] == 0


if __name__ == "__main__":
    selfcheck()
    sys.exit(main(sys.argv[1:]))
