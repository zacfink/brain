#!/usr/bin/env python3
"""brain find: the notes most likely to answer a question, by meaning, with memory of what worked before.

    brain find "where's my resume"          top 5: path · title · one line
    brain find --json "q"                   same, as JSON
    brain find --won "q" path/to/note.md     remember that this note answered q (tried first next time a similar q comes)
    brain find --index                      embed new/changed notes now
    brain find --hook                       Claude UserPromptSubmit hook: first prompt of a session only, prints likely notes

Meaning = a local embedding model (Ollama `nomic-embed-text`, ~12 ms per question, nothing leaves the Mac) plus a
little word matching (BM25). No Ollama? Falls back to word matching alone. Vectors and memory live in
~/.cache/brain-find/ (re-embedded only when a note changes). Bench: ~/Notes/explainers/real-bench/.
"""
import json
import math
import os
import re
import subprocess
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

CACHE = os.path.expanduser(os.environ.get("BRAIN_FIND_CACHE") or "~/.cache/brain-find")
OLLAMA = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
MODEL, SKIP_TOP = "nomic-embed-text", {"chats", "archive", "graphify-out", "explainers"}
WORD_WEIGHT, MEMORY_SIM, HOOK_MIN = 0.01, 0.8, 0.6  # picked on the real-notes bench
STOP = set("a an the is are do does i we to of for in on at it my and or be can how what when where who why which should did was with this that me".split())


def toks(s):
    return [w[:-1] if len(w) > 4 and w.endswith("s") else w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP]


def embed(texts, timeout=10):
    out = []
    for i in range(0, len(texts), 32):
        req = urllib.request.Request(OLLAMA + "/api/embed", json.dumps({"model": MODEL, "input": texts[i:i + 32], "truncate": True}).encode())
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


def notes():
    docs = [d for d in build.load_notes() if d["path"].split("/")[0] not in SKIP_TOP]
    for d in docs:
        d["text"] = d["path"].replace("/", " ").replace("-", " ") + "\n" + str(d["title"]) + "\n" + d["body"]
        d["mtime"] = os.path.getmtime(os.path.join(build.NOTES, d["path"]))
    return docs


def vectors(docs, fresh=True):
    """{path: vector}, embedding only notes that are new or changed (fresh=False: cached ones only, never slow).
    None if Ollama isn't reachable."""
    cache = load("vectors.json", {})
    stale = [d for d in docs if cache.get(d["path"], {}).get("mtime") != d["mtime"]]
    if not fresh:
        return {p: c["v"] for p, c in cache.items()}
    if stale:
        try:
            vs = embed(["search_document: " + d["text"][:6000] for d in stale], timeout=120)
        except OSError:
            return None
        for d, v in zip(stale, vs):
            cache[d["path"]] = {"mtime": d["mtime"], "v": v}
    live = {d["path"] for d in docs}
    if stale or set(cache) - live:
        save("vectors.json", {p: c for p, c in cache.items() if p in live})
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
        qv = embed(["search_query: " + q], timeout=3)[0]
        vs = vectors(docs, fresh)
    except OSError:
        pass
    if vs and qv:
        scores = [(dot(qv, vs[d["path"]]) if d["path"] in vs else 0) + WORD_WEIGHT * w for d, w in zip(docs, words)]
        why = "meaning"
    else:
        scores, why = words, "words"
    order = sorted(range(len(docs)), key=lambda i: -scores[i])
    hits = [(docs[i]["path"], docs[i]["title"], round(scores[i], 3), why) for i in order if scores[i] > 0][:n]
    if qv:  # memory: answers to similar past questions go first (newest first), if the note still exists
        by_path = {d["path"]: d for d in docs}
        past = sorted(((dot(qv, m["v"]), m) for m in load("memory.json", [])), key=lambda x: -x[0])
        first = [p for s, m in past if s >= MEMORY_SIM for p in m["answers"] if p in by_path]
        if first:
            first = list(dict.fromkeys(first))
            hits = [(p, by_path[p]["title"], 1.0, "memory") for p in first] + [h for h in hits if h[0] not in first]
    return hits[:n]


def won(q, path):
    mem = load("memory.json", [])
    m = next((m for m in mem if m["q"] == q), None)
    if not m:
        m = {"q": q, "v": embed(["search_query: " + q], timeout=5)[0], "answers": []}
        mem.append(m)
    m["answers"] = [path] + [p for p in m["answers"] if p != path][:4]
    save("memory.json", mem[-2000:])


def hook():
    """First prompt of a Claude session: name the notes that likely matter. Silent otherwise, and on any error."""
    if os.environ.get("BRAIN_FIND_NOHOOK"):  # caller (e.g. Scout) already added notes
        return
    try:
        data = json.load(sys.stdin)
        q, sid = (data.get("prompt") or "").strip(), data.get("session_id") or ""
        seen = load("hook-seen.json", [])
        if not q or sid in seen or len(q) < 12:
            return
        save("hook-seen.json", (seen + [sid])[-500:])
        hits = [h for h in find(q, 3, fresh=False) if h[3] == "memory" or (h[3] == "meaning" and h[2] >= HOOK_MIN)]
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "--index"], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # embed new/changed notes for next time
        if hits:
            print("[brain find] Notes that may answer this (check before trusting): "
                  + " | ".join(f"~/Notes/{p} ({t})" for p, t, _, _ in hits)
                  + '. If one is right: brain find --won "<question>" <path>')
    except Exception:
        pass


def main(argv):
    if argv[:1] == ["--hook"]:
        return hook()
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
