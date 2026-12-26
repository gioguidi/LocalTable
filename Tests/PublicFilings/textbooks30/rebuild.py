"""Rebuild the replication set from seven pinned local PDF snapshots without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
    from textbooks29.rebuild import Textbooks
finally:
    sys.path.pop(0)

MANIFESTS = {"textbook": "cee1a8f649dceb195502ca089639f8d0521fe3c902ab24a939ce2ae4dd1d51ee"}
LOCKS = {"textbook-test": "44db11a6068409ead3f7e5a988840c0ff7bb41999375d96ad5b07edec1304903"}
manifest = PinnedSets(HERE, MANIFESTS, LOCKS).manifest


def prepare(group, sources, work):
    return Textbooks(HERE, MANIFESTS, LOCKS).prepare(group, sources, work)


if __name__ == "__main__":
    Textbooks(HERE, MANIFESTS, LOCKS).main()
