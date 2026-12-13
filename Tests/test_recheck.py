"""Run /usr/bin/python3 -I -B Tests/test_recheck.py after building the worker and OCR vendor."""
import base64
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKER = ROOT / ".build/debug/LocalTableOCR"
sys.path.insert(0, str(ROOT / "dist/pane/ocr-vendor"))
from PIL import Image, ImageOps


def encode(image):
    data = io.BytesIO()
    image.save(data, "PNG")
    return base64.b64encode(data.getvalue()).decode("ascii")


def recheck(crops):
    job = subprocess.run([str(WORKER), "recheck"], input=json.dumps({"crops": crops}).encode(),
                         capture_output=True, timeout=15, check=True)
    return json.loads(job.stdout)


class CropTests(unittest.TestCase):
    def test_empty_and_oversized_batches(self):
        self.assertEqual(recheck([]), {"texts": []})
        self.assertIn("error", recheck([""] * 101))

    def test_input_order_and_unreadable_cells(self):
        sample = ROOT / "Tests/ReaderFixtures/us-grid.png"
        layout = json.loads(sample.with_suffix(".json").read_bytes())
        x = layout["margin"]
        y = x + layout["height"]
        with Image.open(sample) as grid:
            word = grid.crop((x + 2, y + 2, x + layout["widths"][0] - 2,
                              y + layout["height"] - 2)).convert("L")
        word = encode(ImageOps.expand(word, border=24, fill=255))
        invalid = [None, "malformed", encode(Image.new("L", (4201, 16), 255)),
                   encode(Image.new("L", (128, 64), 255))]
        texts = recheck([word, *invalid, word])["texts"]
        self.assertEqual(texts[1:-1], [None] * len(invalid))
        for item in (texts[0], texts[-1]):
            self.assertEqual(item["text"], layout["cells"][1][0])
            self.assertTrue(0 <= item["confidence"] <= 1)


if __name__ == "__main__":
    unittest.main()
