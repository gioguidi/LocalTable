"""Rebuild the accounting and finance teaching set from ten pinned local PDF snapshots without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
    from textbooks29.rebuild import Textbooks
finally:
    sys.path.pop(0)

MANIFESTS = {"textbook": "dc7ebbb00372961e017277acca411ca37631a5c19c137e73904d301e549f78b5"}
LOCKS = {"textbook-test": "f00872779a4c7fcad3abb276208a317f538ec69d37bc91fcee10d5a80771946a"}
manifest = PinnedSets(HERE, MANIFESTS, LOCKS).manifest


def prepare(group, sources, work):
    return Textbooks(HERE, MANIFESTS, LOCKS).prepare(group, sources, work)


if __name__ == "__main__":
    Textbooks(HERE, MANIFESTS, LOCKS).main()
