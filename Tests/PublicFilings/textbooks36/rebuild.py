"""Rebuild the accounting and finance teaching set from twelve pinned local PDF snapshots without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
    from textbooks29.rebuild import Textbooks
finally:
    sys.path.pop(0)

MANIFESTS = {"textbook": "a6efd2e4b8c99f1eb4281863e14726ed3e96ee5af768bf824dd7d196014947e6"}
LOCKS = {"textbook-test": "44dec5eb293bc8688a04f31d08f6acab86e18b3e16437ca970b093487d2ea6ab"}
manifest = PinnedSets(HERE, MANIFESTS, LOCKS).manifest


def prepare(group, sources, work):
    return Textbooks(HERE, MANIFESTS, LOCKS).prepare(group, sources, work)


if __name__ == "__main__":
    Textbooks(HERE, MANIFESTS, LOCKS).main()
