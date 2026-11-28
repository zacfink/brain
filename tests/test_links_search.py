"""Obsidian-style links and search: [[wikilinks]] resolve by file name or title, backlinks find both link kinds,
and full-text search needs every word and ranks title hits first."""
import os
import shutil
import sys
import tempfile
import unittest
os.environ["CODEX_HOME"] = tempfile.mkdtemp()

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import server  # noqa: E402
import build  # noqa: E402


class LinksSearchTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.old = (server.NOTES, build.NOTES)
        server.NOTES = build.NOTES = self.dir
        os.makedirs(os.path.join(self.dir, "projects"))
        files = {
            "projects/wall.md": "---\ntitle: Wall HUD\n---\n# Wall\nApple TV app. Reinstall weekly.",
            "now.md": "# Now\nSee [[wall]] and [[Wall HUD|the wall]] and [[missing]].",
            "ideas.md": "# Ideas\nMore on the [wall](projects/wall.md#top). reinstall reinstall",
            "people.md": "# People\nNothing here.",
        }
        for p, t in files.items():
            with open(os.path.join(self.dir, p), "w") as f:
                f.write(t)

    def tearDown(self):
        server.NOTES, build.NOTES = self.old
        shutil.rmtree(self.dir)

    def test_wiki_and_backlinks(self):
        f = server.file_get({"path": ["now.md"]})
        self.assertEqual(f["wiki"], {"wall": "projects/wall.md", "Wall HUD": "projects/wall.md", "missing": None})
        back = server.file_get({"path": ["projects/wall.md"]})["backlinks"]
        self.assertEqual([b["path"] for b in back if not b.get("mention")], ["now.md", "ideas.md"])
        with open(os.path.join(self.dir, "people.md"), "a") as f:
            f.write(" Zac built the Wall HUD.")  # names it without a link
        back = server.file_get({"path": ["projects/wall.md"]})["backlinks"]
        self.assertEqual([b["path"] for b in back if b.get("mention")], ["people.md"])
        self.assertEqual(server.file_get({"path": ["ideas.md"]})["backlinks"], [])

    def test_search(self):
        hits = server.search_notes("reinstall")
        self.assertEqual([h["path"] for h in hits][:2], ["ideas.md", "projects/wall.md"])  # 2 mentions beat 1
        self.assertEqual([h["path"] for h in server.search_notes("wall hud")], ["projects/wall.md", "now.md"])  # title hit first; ideas.md lacks "hud"
        self.assertIn("Reinstall weekly", server.search_notes("weekly")[0]["snippet"])
        self.assertEqual(server.search_notes("   "), [])


if __name__ == "__main__":
    unittest.main()
