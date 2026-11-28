"""Canvas: .canvas files (JSON Canvas) are listed, read and written, and paths stay inside the notes."""
import json
import os
import shutil
import sys
import tempfile
import unittest
os.environ["CODEX_HOME"] = tempfile.mkdtemp()

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import server  # noqa: E402
import build  # noqa: E402


class CanvasTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.old = (server.NOTES, build.NOTES)
        server.NOTES = build.NOTES = self.dir

    def tearDown(self):
        server.NOTES, build.NOTES = self.old
        shutil.rmtree(self.dir)

    def test_round_trip_and_listing(self):
        c = {"nodes": [{"id": "a", "type": "text", "text": "hi", "x": 0, "y": 0, "width": 100, "height": 50}], "edges": []}
        server.canvas_put({"path": "canvas/Plan.canvas", "canvas": c})
        self.assertEqual(server.canvas_get({"path": ["canvas/Plan.canvas"]})["canvas"], c)
        self.assertEqual(json.load(open(os.path.join(self.dir, "canvas/Plan.canvas")))["nodes"][0]["text"], "hi")
        self.assertEqual(server.canvases(), ["canvas/Plan.canvas"])
        self.assertEqual(server.canvas_get({"path": ["new.canvas"]})["canvas"], {"nodes": [], "edges": []})

    def test_rejects_bad_paths_and_shapes(self):
        for bad in ("../x.canvas", ".brain/x.canvas", "x.md", "x.json"):
            with self.assertRaises(PermissionError):
                server.canvas_put({"path": bad, "canvas": {"nodes": [], "edges": []}})
        with self.assertRaises(ValueError):
            server.canvas_put({"path": "x.canvas", "canvas": {"nodes": "nope"}})


if __name__ == "__main__":
    unittest.main()
