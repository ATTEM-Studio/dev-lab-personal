import json
import os
import tempfile
import unittest
from pathlib import Path
from wsgiref.util import setup_testing_defaults

TEMP = tempfile.TemporaryDirectory()
os.environ["DEVLAB_DB"] = str(Path(TEMP.name) / "test.sqlite3")
import server

class Personal(unittest.TestCase):
    def get(self, path, method="GET"):
        env = {}
        setup_testing_defaults(env)
        env.update(PATH_INFO=path, REQUEST_METHOD=method)
        status = []
        body = b"".join(server.application(env, lambda s,h: status.append(s)))
        return status[0].split()[0], body
    def test_three_tracks_and_tool_workshop(self):
        status, payload = self.get("/personal/courses.json")
        self.assertEqual(status, "200")
        bank = json.loads(payload)
        self.assertEqual(set(bank["tracks"]), {"automation", "fullstack", "ax"})
        self.assertEqual([len(bank["tracks"][k]["weeks"]) for k in ("automation","fullstack","ax")], [8,24,12])
        self.assertGreaterEqual(len(bank["tools"]), 9)
        for track in bank["tracks"].values():
            for week in track["weeks"]:
                self.assertEqual(len(week), 5)
                self.assertTrue(all(week))
    def test_only_published_resources_are_served(self):
        for path in ("/personal", "/personal/personal.js","/personal/personal.css"):
            self.assertEqual(self.get(path)[0], "200")
        self.assertEqual(self.get("/personal","POST")[0], "404")
        self.assertEqual(self.get("/personal/labs/test_labs.py")[0], "404")
        self.assertEqual(self.get("/data/devlab.sqlite3")[0], "404")
if __name__ == "__main__":
    unittest.main()
