import copy
import json
import tempfile
import unittest
from pathlib import Path
import film

class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.spec=json.loads((film.ROOT/"templates"/"timeline.json").read_text(encoding="utf-8"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_valid(self):
        self.assertEqual(film.validate(self.root,self.spec,False)["duration"],10)

    def test_wrong_duration(self):
        self.spec["target_duration"]=9
        with self.assertRaises(ValueError):
            film.validate(self.root,self.spec,False)

    def test_duplicate_id(self):
        self.spec["shots"][1]["id"]=self.spec["shots"][0]["id"]
        with self.assertRaises(ValueError):
            film.validate(self.root,self.spec,False)

    def test_escape_path(self):
        self.spec["shots"][0]["source"]="../outside.png"
        with self.assertRaises(ValueError):
            film.validate(self.root,self.spec,False)

    def test_missing_asset(self):
        with self.assertRaises(ValueError):
            film.validate(self.root,self.spec)

    def test_init_non_destructive(self):
        film.init(self.root)
        (self.root/"brief.md").write_text("keep",encoding="utf-8")
        film.init(self.root)
        self.assertEqual((self.root/"brief.md").read_text(encoding="utf-8"),"keep")

if __name__=="__main__":
    unittest.main()
