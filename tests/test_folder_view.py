"""Folder views (Bases-style tiles): `from:` builds items from a folder's frontmatter; where/sort/columns/group apply."""
import os
import shutil
import sys
import tempfile
import unittest
os.environ["CODEX_HOME"] = tempfile.mkdtemp()

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import server  # noqa: E402
import build  # noqa: E402


class FolderViewTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.old = (server.NOTES, build.NOTES)
        server.NOTES = build.NOTES = self.dir
        for d in ("people", "tiles", "people/old"):
            os.makedirs(os.path.join(self.dir, d))
        notes = {
            "people/ana.md": "---\nname: Ana\ncircle: qweb\nfollow_up: 2026-12-01\nlinks: [a, b]\n---\n# Ana",
            "people/bo.md": "---\nname: Bo\ncircle: family\nfollow_up:\n---\n# Bo",
            "people/cy.md": "---\nname: Cy\ncircle: qweb\nfollow_up: 2026-11-20\n---\n# Cy",
            "people/old/dee.md": "---\nname: Dee\ncircle: qweb\n---\n# Dee",  # subfolder: not included
            "tiles/people.md": "---\ntitle: People board\nfrom: people\nview: board\ngroup: circle\ncolumns: [follow_up]\nsort: -follow_up\n---\n",
            "tiles/plain.md": "---\ntitle: Plain\n---\n- a · b\n",
        }
        for p, t in notes.items():
            with open(os.path.join(self.dir, p), "w", encoding="utf-8") as f:
                f.write(t)

    def tearDown(self):
        server.NOTES, build.NOTES = self.old
        shutil.rmtree(self.dir)

    def test_board(self):
        t = {x["slug"]: x for x in server.custom_tiles()}
        v = t["people"]["view"]
        self.assertEqual((v["kind"], v["group"], v["columns"]), ("board", "circle", ["follow_up"]))
        self.assertEqual([i["title"] for i in v["items"]], ["Ana", "Cy", "Bo"])  # newest follow-up first, blank last
        self.assertEqual(t["people"]["rows"][0], ["Ana", "2026-12-01"])
        self.assertIsNone(t["plain"]["view"])
        self.assertEqual(t["plain"]["rows"], [["a", "b"]])

    def test_where_and_default_columns(self):
        v = server.folder_view({"from": "people", "where": "circle=QWeb"})
        self.assertEqual(sorted(i["title"] for i in v["items"]), ["Ana", "Cy"])
        self.assertEqual(v["kind"], "table")
        self.assertEqual(v["columns"], ["circle", "follow_up", "links"])
        self.assertEqual(v["items"][0]["fields"]["links"] if v["items"][0]["title"] == "Ana" else v["items"][1]["fields"]["links"], "a, b")


if __name__ == "__main__":
    unittest.main()
