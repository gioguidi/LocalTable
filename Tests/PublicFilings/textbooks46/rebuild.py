"""Rebuild the accounting and finance teaching set from pinned local PDF snapshots without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
    from textbooks29.rebuild import Textbooks
finally:
    sys.path.pop(0)

MANIFESTS = {"textbook": "893a46e4c605503974985c65f751d2e9c928db7cb7d2012d65719d0eefe77748"}
LOCKS = {"textbook-test": "1c24661d00d90888160889f7779325d2d4aae7fe67331dbfe444b1696be454b2"}
manifest = PinnedSets(HERE, MANIFESTS, LOCKS).manifest


def prepare(group, sources, work):
    return Textbooks(HERE, MANIFESTS, LOCKS).prepare(group, sources, work)


if __name__ == "__main__":
    Textbooks(HERE, MANIFESTS, LOCKS).main()
