"""Retake docs/screenshot.png and docs/page.png (Mac) and docs/phone.png on the example notes, dated as if today were the demo's day.

    python3 docs/shots.py

Copies example/ to /Users/Shared/Notes (removed after), shifts every date in it so the demo's "today" (Sept 14) becomes today, then renders
the desktop app (app/server.py) and the phone app (mobile/, fed the same notes through phone.py, no GitHub) in
headless Chrome. The copy keeps example/.demo, so the server never shows the Mac's real routines or calls Claude.
"""
import datetime, json, os, re, shutil, socket, subprocess, sys, time

BRAIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO_TODAY = datetime.date(2026, 9, 14)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def shift_text(text, days):
    move = lambda d: d + datetime.timedelta(days=days)
    text = re.sub(r"\b(20\d\d)-(\d\d)-(\d\d)\b", lambda m: move(datetime.date(*map(int, m.groups()))).isoformat(), text)
    def month_day(m):  # "Sept 12" / "Sep 12" -> "Nov 2"
        d = move(datetime.date(DEMO_TODAY.year, MONTHS.index(m.group(1)[:3]) + 1, int(m.group(2))))
        return f"{MONTHS[d.month - 1]} {d.day}"
    return re.sub(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\.? (\d{1,2})\b", month_day, text)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


def shot(url, out, w, h, scale=1, phone=False):
    ua = ["--user-agent=Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148"] if phone else []
    subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", f"--window-size={w},{h}", f"--force-device-scale-factor={scale}",
                    "--virtual-time-budget=8000", *ua, f"--screenshot={out}", url], stderr=subprocess.DEVNULL, check=True)


def main():
    days = (datetime.date.today() - DEMO_TODAY).days
    notes = "/Users/Shared/Notes"  # the app shows /Users/<name>/ as ~/, so the pictures read ~/Notes/...
    assert not os.path.exists(notes), notes + " already exists; move it first"
    shutil.copytree(os.path.join(BRAIN, "example"), notes)
    for root, _, files in os.walk(notes):
        for f in files:
            if f.endswith((".md", ".json")):
                p = os.path.join(root, f)
                with open(p, encoding="utf-8") as fh: t = fh.read()
                with open(p, "w", encoding="utf-8") as fh: fh.write(shift_text(t, days))

    # Mac
    port = free_port()
    srv = subprocess.Popen([sys.executable, os.path.join(BRAIN, "app", "server.py"), "--port", str(port), "--no-open", "--notes", notes],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(2.5)
        shot(f"http://127.0.0.1:{port}/", os.path.join(BRAIN, "docs", "screenshot.png"), 1440, 913)
        shot(f"http://127.0.0.1:{port}/#people/priya-shah.md", os.path.join(BRAIN, "docs", "page.png"), 1440, 813)
    finally:
        srv.terminate()

    # Phone: phone.py writes phone/state.json; a copy of the page answers its GitHub reads from that file
    subprocess.run([sys.executable, os.path.join(BRAIN, "app", "phone.py"), notes], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with open(os.path.join(notes, "phone", "state.json"), encoding="utf-8") as f: state = f.read()
    shim = ("<script>localStorage.setItem('brain.cfg', JSON.stringify({repo:'demo/notes', token:'demo'}));"
            f"const DEMO_STATE = {json.dumps(state)}; const realFetch = window.fetch;"
            "window.fetch = (u, o) => String(u).startsWith('https://api.github.com/') ? Promise.resolve(new Response("
            "String(u).includes('phone/state.json') ? DEMO_STATE : '{}', {status: String(u).includes('phone/state.json') ? 200 : 404}))"
            " : realFetch(u, o);</script>")
    page = os.path.join(BRAIN, "mobile", "_shot.html")
    with open(os.path.join(BRAIN, "mobile", "index.html"), encoding="utf-8") as f: html = f.read()
    with open(page, "w", encoding="utf-8") as f: f.write(html.replace("<head>", "<head>" + shim, 1))
    # headless Chrome won't make a window narrower than ~500px, so the phone page sits in a 390px frame, then gets cropped
    frame = os.path.join(BRAIN, "mobile", "_frame.html")
    with open(frame, "w") as f: f.write('<body style="margin:0"><iframe src="_shot.html" style="width:390px;height:844px;border:0;display:block"></iframe>')
    out = os.path.join(BRAIN, "docs", "phone.png")
    try:
        shot("file://" + frame, out, 520, 844, scale=2, phone=True)
        from PIL import Image  # sips crops from the centre, not the corner
        Image.open(out).crop((0, 0, 780, 1688)).save(out)
    finally:
        os.remove(page); os.remove(frame)
    shutil.rmtree(notes)
    print("docs/screenshot.png, docs/page.png and docs/phone.png updated")


if __name__ == "__main__":
    assert shift_text("due 2026-09-14, told her Sept 12", 49) == "due 2026-11-02, told her Oct 31", shift_text("due 2026-09-14, told her Sept 12", 49)
    main()
