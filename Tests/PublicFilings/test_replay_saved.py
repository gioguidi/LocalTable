"""A saved-case comparison must detect changed evidence and refuse mixed inputs."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay_saved


class ReplayTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        (self.work / "images").mkdir()
        (self.work / "outputs").mkdir()
        self.reply = {
            mode: dict(writes=0, request={}, payload={"values": [[125]]}, orange=[], level="ready")
            for mode in ("automatic", "us")
        }
        self.images = {}
        self.add("a")

    def add(self, name, run="1"):
        image = name + ".png"
        data = image.encode()
        (self.work / "images" / image).write_bytes(data)
        self.images[image] = hashlib.sha256(data).hexdigest()
        (self.work / "images.json").write_text(json.dumps(self.images))
        record = dict(image=image, sha256=self.images[image], result={"tables":[{"cells":[["125"]]}]},
                      run=run, **self.reply)
        (self.work / "outputs" / (name + ".json")).write_text(json.dumps(record))

    def replay(self):
        with patch.object(replay_saved.benchmark, "replay", return_value=self.reply):
            return replay_saved.replay(self.work, self.work)

    def test_mode_and_warning_changes_are_reported(self):
        self.assertEqual(self.replay(), {"images":1, "changes":{}})
        self.reply["automatic"].update(writes=1, orange=[[0,0]])
        self.reply["us"]["payload"]["values"] = [["125"]]
        self.assertEqual(self.replay()["changes"], {
            "a.png": ["automatic.orange", "automatic.writes", "us.payload"]})

    def test_changed_image_or_mixed_runs_cannot_pass(self):
        self.add("b", run="2")
        with self.assertRaisesRegex(ValueError,"single complete run"):
            self.replay()
        (self.work / "images/a.png").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError,"identity mismatch"):
            self.replay()


if __name__=="__main__":
    unittest.main()
