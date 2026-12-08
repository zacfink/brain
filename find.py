#!/usr/bin/env python3
"""brain find: the notes most likely to answer a question, by meaning, with memory of what worked before.

    brain find "where's my resume"          top 5: path · title · one line
    brain find --json "q"                   same, as JSON
    brain find --won "q" path/to/note.md     remember that this note answered q (tried first next time a similar q comes)
    brain find --index                      embed new/changed notes now
    brain find --seen                       Claude PostToolUse hook (Read/Edit): a note opened for the question = a win
    brain find --hook                       Claude UserPromptSubmit hook: first prompt of a session only, prints likely notes

Meaning = a local embedding model (Ollama `qwen3-embedding:0.6b`, ~20 ms per question, nothing leaves the Mac) plus a
little word matching (BM25). No Ollama? Falls back to word matching alone. Vectors and memory live in
~/.cache/brain-find/ (re-embedded only when a note changes). Bench: ~/Notes/explainers/real-bench/.
"""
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
    tmp = os.path.join(CACHE, name + ".tmp")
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
        except OSError:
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
        qv = embed([QUERY_P + q], timeout=3)[0]
        vs = vectors(docs, fresh)
    except OSError:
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


def won(q, path, source="manual"):
    os.makedirs(CACHE, exist_ok=True)
    with open(os.path.join(CACHE, "wins.jsonl"), "a") as f:  # every win, kept: future training data (explainers/train)
        f.write(json.dumps({"ts": int(time.time()), "q": q, "path": path, "source": source}) + "\n")
    mem = load(per_root("memory.json"), [])
    m = next((m for m in mem if m["q"] == q), None)
    if not m:
        m = {"q": q, "v": embed([QUERY_P + q], timeout=5)[0], "answers": []}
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
            save("prompt-%s.json" % re.sub(r"[^\w-]", "", sid)[:80], {"q": q if real_question(q) else "", "logged": []})
        seen = load("hook-seen.json", [])
        if os.environ.get("BRAIN_FIND_NOHOOK") or not q or sid in seen or not real_question(q):  # Scout adds its own notes
            return
        save("hook-seen.json", (seen + [sid])[-500:])
        hits = [h for h in find(q, 3, fresh=False) if h[3] == "memory" or (h[3] == "meaning" and h[2] >= HOOK_MIN)]
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "--index"], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # embed new/changed notes for next time
        if hits:
            print("[brain find] Notes that may answer this (check before trusting): "
                  + " | ".join(f"~/Notes/{p} ({t})" for p, t, _, _ in hits))
    except Exception:
        pass


ALWAYS_READ = {"INDEX.md", "now.md", "nudges.md", "waiting.md", "inbox.md", "claude/habits.md", "models.md"}


def seen():
    """PostToolUse (Read/Edit): a note opened while answering the session's last real question = a win for it.
    At most 2 per question; skips notes read every session. Logs in the background, never blocks."""
    try:
        data = json.load(sys.stdin)
        path = os.path.realpath(os.path.expanduser((data.get("tool_input") or {}).get("file_path") or ""))
        root = os.path.realpath(build.NOTES) + os.sep
        rel = path[len(root):] if path.startswith(root) else ""
        if not rel.endswith(".md") or rel in ALWAYS_READ or rel.split("/")[0] in SKIP_TOP | build.SKIP_DIRS:
            return
        name = "prompt-%s.json" % re.sub(r"[^\w-]", "", data.get("session_id") or "")[:80]
        st = load(name, {})
        if not st.get("q") or rel in st["logged"] or len(st["logged"]) >= 2:
            return
        st["logged"].append(rel)
        save(name, st)
        won(st["q"], rel, "claude")
    except Exception:
        pass


def main(argv):
    if argv[:1] == ["--hook"]:
        return hook()
    if argv[:1] == ["--seen"]:
        return seen()
    if argv[:1] == ["--index"]:
        return 0 if vectors(notes()) is not None else 1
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
