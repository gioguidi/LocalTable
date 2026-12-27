"""Rebuild the accounting and finance teaching set from fifteen pinned local PDF snapshots without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
    from textbooks29.rebuild import Textbooks
finally:
    sys.path.pop(0)

MANIFESTS = {"textbook": "23ec93cdb0e9f9e698cb0a407779c9689c1f1ee3bcf9be16767f261535eac687"}
LOCKS = {"textbook-test": "b520d51bc156eb4ec7147438bf031236f5f34c2a524b19fdef2371cb787de8bc"}
manifest = PinnedSets(HERE, MANIFESTS, LOCKS).manifest


def prepare(group, sources, work):
    return Textbooks(HERE, MANIFESTS, LOCKS).prepare(group, sources, work)


if __name__ == "__main__":
    Textbooks(HERE, MANIFESTS, LOCKS).main()
