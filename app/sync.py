"""Keeps the notes folder in step with its GitHub repo, for the phone app (docs/specs/2026-09-27-phone-app.md).

On only when the notes folder is a git repo with a phone/ folder. Pulls when Brain starts and when the page
asks for fresh state (at most once a minute). Commits only the files Brain itself wrote, then pushes in the
background. A pull that can't rebase cleanly is aborted and reported, never auto-resolved.
"""
import os
import subprocess
import threading
import time

GAP = 60  # seconds between pulls triggered by page loads


class Sync:
    def __init__(self, notes, on_pulled=None):
        self.notes = notes
        self.on_pulled = on_pulled or (lambda: None)
        self.last = 0.0
        self.error = None
        self.lock = threading.Lock()
        self.push_lock = threading.Lock()  # one push at a time: a racing second push gets rejected and rebases mid-edit

    def enabled(self):
        return os.path.isdir(os.path.join(self.notes, "phone")) and os.path.isdir(os.path.join(self.notes, ".git"))

    def _git(self, *args, timeout=30):
        return subprocess.run(["git", "-C", self.notes, *args], capture_output=True, text=True, timeout=timeout)

    def pull(self, gap=GAP):
        """Returns True if it pulled cleanly (or had nothing to do)."""
        if not self.enabled() or time.time() - self.last < gap:
            return True
        self.last = time.time()  # throttle before fetch so offline polls back off for `gap` and don't overlap
        try:
            f = self._git("fetch", "--quiet")  # the slow, network part, outside the lock so saves don't wait on it
        except subprocess.TimeoutExpired:
            self.error = "Pull timed out. Offline?"
            return False
        if f.returncode != 0:
            msg = (f.stderr or f.stdout).strip().splitlines()
            self.error = "Pull failed: " + (msg[-1] if msg else "offline?")
            return False
        with self.lock:
            try:
                p = self._git("rebase", "--autostash", "--quiet", "@{u}")
            except subprocess.TimeoutExpired:
                self.error = "Pull timed out. Offline?"
                return False
            if p.returncode != 0:
                self._git("rebase", "--abort")  # leave the folder exactly as it was
                msg = (p.stderr or p.stdout).strip().splitlines()
                self.error = "Sync paused: " + (msg[-1] if msg else "git pull failed") + ". Fix it in a terminal or ask Claude."
                return False
            self.error = None
        self.on_pulled()
        return True

    def commit(self, files, message):
        """Commit just these notes files (paths relative to the notes folder), then push in the background.
        Returns False if git refused (say another git holds .git/index.lock), so the caller can keep them for next time."""
        files = sorted({f for f in files if f and os.path.exists(os.path.join(self.notes, f))})
        if not self.enabled() or not files:
            return True
        with self.lock:
            try:
                add = self._git("add", "--", *files)
                if add.returncode == 0 and self._git("diff", "--cached", "--quiet", "--", *files).returncode == 0:
                    return True  # nothing actually changed
                done = add if add.returncode else self._git("commit", "--quiet", "-m", message, "--", *files)
            except subprocess.TimeoutExpired:
                self.error = "Brain couldn't save your change to git (it timed out). It will retry on the next change."
                return False
            if done.returncode:
                msg = (done.stderr or done.stdout).strip().splitlines()
                self.error = "Brain couldn't save your change to git: " + (msg[0] if msg else "git failed") + ". It will retry on the next change."
                return False
            self.error = None
        threading.Thread(target=self.push, daemon=True).start()
        return True

    def dirty(self, *dirs):
        """Changed or new files under these folders (paths relative to the notes folder)."""
        if not self.enabled():
            return []
        out = self._git("status", "--porcelain", "-uall", "--", *dirs).stdout
        return [l[3:].strip('"') for l in out.splitlines()]

    def push(self):
        with self.push_lock:
            return self._push()

    def _push(self):
        # Network calls run outside the lock (a push only reads commits); only the rebase after a rejection holds it.
        for _ in range(3):
            try:
                if self._git("push", "--quiet").returncode == 0:
                    return True
                # Rejected: the phone (or GitHub) pushed first. Take theirs, replay ours, try again.
                self._git("fetch", "--quiet")
                with self.lock:
                    p = self._git("rebase", "--autostash", "--quiet", "@{u}")
                    if p.returncode != 0:
                        self._git("rebase", "--abort")
            except subprocess.TimeoutExpired:
                self.error = "Push timed out. Offline? It will retry on the next change."
                return False
            if p.returncode != 0:
                self.error = "Sync paused: your Mac and GitHub both changed the same note. Fix it in a terminal or ask Claude."
                return False
        self.error = "Push kept failing. It will retry on the next change."
        return False
