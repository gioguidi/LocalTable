"""Rebuild the mixed teaching set from twelve pinned local PDF snapshots without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
    from textbooks29.rebuild import Textbooks
finally:
    sys.path.pop(0)

MANIFESTS = {"textbook": "b1be5e65dbc7eb3f3ce806d3a9026d8f3fca1280c0900bdf1da4c6d6decaf5dd"}
LOCKS = {"textbook-test": "9cdd5d3e9a2e88cc7328bcc50bf26a25c79368063ecac56c2b02a834888bf647"}
manifest = PinnedSets(HERE, MANIFESTS, LOCKS).manifest


def prepare(group, sources, work):
    return Textbooks(HERE, MANIFESTS, LOCKS).prepare(group, sources, work)


if __name__ == "__main__":
    Textbooks(HERE, MANIFESTS, LOCKS).main()
