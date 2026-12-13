"""Exercise cold-start checks without a certificate, model load, or network."""
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_install import sample, Busy


class PreparationTests(unittest.TestCase):
    def run_case(self, results, budget=60):
        self.calls = []
        self.seconds = 0
        outcomes = iter(results)
        def request(path, body):
            self.calls.append(path)
            self.assertEqual(body, b"example" if path == "/api/read" else b"")
            value = next(outcomes)
            if isinstance(value, Exception):
                raise value
            return json.dumps(value)
        def pause(seconds):
            self.seconds += seconds
        return sample(request,b"example",budget,clock=lambda: self.seconds,pause=pause)

    def test_warm(self):
        self.assertEqual(self.run_case([{"tables":[{"ok":1}]}]),{"ok":1})
        self.assertEqual(self.calls,["/api/read"])

    def test_only_one_retry(self):
        result = self.run_case([{"tables":[{"fallback":True}]}, Busy(), {"preparing":True},
                                {"preparing":False}, {"tables":[{"ok":1}]}])
        self.assertEqual(result,{"ok":1})
        self.assertEqual(self.calls,["/api/read"]+["/api/status"]*3+["/api/read"])

    def test_deadline(self):
        with self.assertRaisesRegex(ValueError,"localtable check"):
            self.run_case([Busy(), {"preparing":True}, {"preparing":True}],budget=5)
        self.assertEqual(self.seconds,5)
        self.assertEqual(self.calls.count("/api/read"),1)

    def test_bad_retry(self):
        with self.assertRaisesRegex(ValueError,"Apple Vision"):
            self.run_case([{"tables":[]},{"preparing":False},{"error":"not ready"}])
        self.assertEqual(self.calls.count("/api/read"),2)


if __name__ == "__main__":
    unittest.main()
