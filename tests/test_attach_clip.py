"""Attachments (paste/drop) and the web clipper."""
import base64
import os
import shutil
import sys
import tempfile
import unittest
os.environ["CODEX_HOME"] = tempfile.mkdtemp()

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import server  # noqa: E402
import build  # noqa: E402


class AttachClipTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.old = (server.NOTES, build.NOTES)
        server.NOTES = build.NOTES = self.dir
        os.makedirs(os.path.join(self.dir, "projects"))

    def tearDown(self):
        server.NOTES, build.NOTES = self.old
        shutil.rmtree(self.dir)

    def test_attach_saves_and_links_relative_to_the_note(self):
        png = base64.b64encode(b"\x89PNG fake").decode()
        a = server.act_attach({"name": "My Screen shot!.PNG", "data": png, "note": "projects/wall.md"})
        self.assertRegex(a["path"], r"^attachments/\d{4}-\d\d-\d\d-My-Screen-shot\.png$")
        self.assertEqual(a["markdown"], "![%s](../%s)" % (a["path"][23:-4], a["path"]))
        b = server.act_attach({"name": "My Screen shot!.PNG", "data": png, "note": "now.md"})  # same name: no overwrite
        self.assertNotEqual(a["path"], b["path"])
        self.assertTrue(b["markdown"].startswith("![") and "](attachments/" in b["markdown"])
        pdf = server.act_attach({"name": "syllabus.pdf", "data": png, "note": "now.md"})
        self.assertTrue(pdf["markdown"].startswith("[syllabus]("))  # a link, not an image

    def test_asset_paths_stay_inside_attachments(self):
        os.makedirs(os.path.join(self.dir, "attachments"))
        open(os.path.join(self.dir, "attachments", "a.png"), "wb").close()
        self.assertTrue(server.safe_asset("attachments/a.png"))
        for bad in ("attachments/../me.md", "../x.png", "projects/a.png", "attachments/.hidden/a.png", "attachments/a.svg", 7):
            self.assertIsNone(server.safe_asset(bad), bad)

    def test_readable_prefers_the_article(self):
        page = server.Readable()
        page.feed("<html><head><title> Big  News </title><script>x()</script></head><body><nav><p>Menu</p></nav>"
                  "<article><h1>Big News</h1><p>" + "Real text. " * 50 + "</p><ul><li>one</li></ul></article>"
                  "<footer><p>Cookies</p></footer></body></html>")
        md = page.markdown()
        self.assertEqual(" ".join(page.title.split()), "Big News")
        self.assertTrue(md.startswith("# Big News\n\nReal text."))
        self.assertIn("- one", md)
        self.assertNotIn("Menu", md)
        self.assertNotIn("Cookies", md)

    def test_clip_keeps_the_link_when_the_page_cant_be_fetched(self):
        out = server.act_clip({"url": "http://127.0.0.1:9/nothing", "title": "A page", "selection": "the  good bit"})
        text = open(os.path.join(self.dir, out["path"])).read()
        self.assertRegex(out["path"], r"^clips/\d{4}-\d\d-\d\d-a-page\.md$")
        self.assertIn("source: http://127.0.0.1:9/nothing", text)
        self.assertIn("> the good bit", text)
        self.assertIn("Couldn't fetch", text)
        with self.assertRaises(ValueError):
            server.act_clip({"url": "file:///etc/passwd"})


if __name__ == "__main__":
    unittest.main()
