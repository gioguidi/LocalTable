"""Rebuild the mixed textbook set from nine pinned local PDF snapshots without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
    from textbooks29.rebuild import Textbooks
finally:
    sys.path.pop(0)

MANIFESTS = {"textbook": "9a00b3e02680980d8d7e843fc2bd8cddd7aeab8fefe99fb22813a244c6a17c9c"}
LOCKS = {"textbook-test": "46dc0b06f572fbc2202adba8072a0a1dd16a59394cb65c541cf60e422471a0d2"}
manifest = PinnedSets(HERE, MANIFESTS, LOCKS).manifest


def prepare(group, sources, work):
    return Textbooks(HERE, MANIFESTS, LOCKS).prepare(group, sources, work)


if __name__ == "__main__":
    Textbooks(HERE, MANIFESTS, LOCKS).main()
