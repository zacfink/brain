"""Style packs: every pack file parses; turning one on makes its folders, tiles and me.md entry; captures of its
types are accepted (Journal-first's go straight into today's note); `where: field!=value` filters tiles."""
import datetime
import os
import shutil
import sys
import tempfile
import unittest
os.environ["CODEX_HOME"] = tempfile.mkdtemp()

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import server  # noqa: E402
import build  # noqa: E402
import packs  # noqa: E402


class PacksTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.old = (server.NOTES, build.NOTES)
        server.NOTES = build.NOTES = self.dir
        self.addCleanup(lambda: (setattr(server, "NOTES", self.old[0]), setattr(build, "NOTES", self.old[1])))
        with open(os.path.join(self.dir, "me.md"), "w") as f:
            f.write("---\nname: Ada\n---\n# Ada\n")
        self.submitted = []
        old_submit = server.AGENTS.submit
        server.AGENTS.submit = lambda kind, text: self.submitted.append(kind)
        self.addCleanup(setattr, server.AGENTS, "submit", old_submit)

    def test_all_eight_packs_parse(self):
        p = packs.load()
        self.assertEqual(sorted(p), ["builder", "creator", "job-seeker", "journal", "manager", "minimal", "researcher", "student"])
        for name, pack in p.items():
            self.assertTrue(pack["title"] and pack["blurb"] and pack["folders"] and pack["filing"], name)
            self.assertTrue(pack["tiles"], name)
            for t in pack["tiles"]:
                self.assertIn("from", t["fields"], name)
                self.assertIn(t["fields"]["from"], pack["folders"] + ["people"], name)  # a tile reads a folder the pack uses
        self.assertEqual([k["key"] for k in p["student"]["kinds"]], ["exam", "assignment"])
        for pack in p.values():
            for k in pack["kinds"]:
                self.assertTrue(k["match"], k["key"])  # every pack type can be guessed from the text

    def test_turning_packs_on_and_off(self):
        written = packs.turn_on(self.dir, "student")
        self.assertIn("tiles/deadlines.md", written)
        self.assertTrue(os.path.isdir(os.path.join(self.dir, "deadlines")))
        meta, _ = build.parse_frontmatter(open(os.path.join(self.dir, "tiles", "deadlines.md")).read())
        self.assertEqual((meta["from"], meta["where"], meta["columns"]), ("deadlines", "status!=done", ["due", "course", "weight", "status"]))
        packs.turn_on(self.dir, "job-seeker")
        self.assertEqual(packs.active(self.dir), ["student", "job-seeker"])
        self.assertEqual(build.parse_frontmatter(open(os.path.join(self.dir, "me.md")).read())[0]["name"], "Ada")  # me.md kept
        self.assertEqual([k["key"] for k in packs.kinds(self.dir)], ["exam", "assignment", "application", "contact"])
        self.assertIn("Job seeker pack", packs.rules(self.dir))
        with open(os.path.join(self.dir, "tiles", "deadlines.md"), "w") as f:
            f.write("---\ntitle: Mine\n---\n")
        packs.turn_on(self.dir, "student")  # again: an edited tile is never overwritten
        self.assertIn("Mine", open(os.path.join(self.dir, "tiles", "deadlines.md")).read())
        packs.turn_off(self.dir, "student")
        self.assertEqual(packs.active(self.dir), ["job-seeker"])
        self.assertTrue(os.path.exists(os.path.join(self.dir, "tiles", "deadlines.md")))  # off keeps what it made

    def test_pack_capture_types(self):
        server.act_capture({"kind": "assignment", "text": "Lab 3"})  # not on yet: falls back to a note
        packs.turn_on(self.dir, "student")
        server.act_capture({"kind": "assignment", "text": "Lab 4 due Friday"})
        inbox = open(os.path.join(self.dir, "inbox.md"), encoding="utf-8").read()
        self.assertIn("· note · Lab 3", inbox)
        self.assertIn("· assignment · Lab 4 due Friday", inbox)
        self.assertEqual(self.submitted, ["note", "assignment"])
        packs.turn_on(self.dir, "journal")
        server.act_capture({"kind": "journal", "text": "Good run this morning"})
        day = open(os.path.join(self.dir, "daily", datetime.date.today().isoformat() + ".md")).read()
        self.assertIn("Good run this morning", day)
        self.assertEqual(self.submitted, ["note", "assignment"])  # straight into the note, no agent
        self.assertNotIn("Good run", open(os.path.join(self.dir, "inbox.md")).read())

    def test_state_and_not_equal_filter(self):
        server.act_pack({"name": "student", "on": True})
        self.assertNotIn("deadlines", [t["slug"] for t in server.state()["tiles"]])  # empty: hidden until it has something
        for name, status in (("lab1", "done"), ("lab2", "open"), ("lab3", "")):
            with open(os.path.join(self.dir, "deadlines", name + ".md"), "w") as f:
                f.write("---\ncourse: CISC 360\ndue: 2026-12-0%s\nstatus: %s\n---\n# %s\n" % (name[-1], status, name))
        st = server.state()
        self.assertEqual(st["packs"]["on"], ["student"])
        self.assertEqual(len(st["packs"]["all"]), 8)
        tile = next(t for t in st["tiles"] if t["slug"] == "deadlines")
        self.assertEqual([i["title"] for i in tile["view"]["items"]], ["lab2", "lab3"])  # done is filtered out
        with self.assertRaises(ValueError):
            server.act_pack({"name": "nope", "on": True})


if __name__ == "__main__":
    unittest.main()
