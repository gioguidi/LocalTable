"""Rebuild the accounting and finance teaching set from sixteen pinned local PDF snapshots without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
    from textbooks29.rebuild import Textbooks
finally:
    sys.path.pop(0)

MANIFESTS = {"textbook": "d617e9510c9e26bec3d1900ede0f531a9891a7cb23f7bee405a33f43ee8cc0ba"}
LOCKS = {"textbook-test": "9c6ac996ba0c93ada5e994d0fb01eac1649b44b5cccff4c777b98a9c91fbdfa1"}
manifest = PinnedSets(HERE, MANIFESTS, LOCKS).manifest


def prepare(group, sources, work):
    return Textbooks(HERE, MANIFESTS, LOCKS).prepare(group, sources, work)


if __name__ == "__main__":
    Textbooks(HERE, MANIFESTS, LOCKS).main()
