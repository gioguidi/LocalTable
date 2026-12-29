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

MANIFESTS = {"textbook": "f8d99921653e919c1e3b6a14fd8a46c9c0a558c2a49e161a41fe77f233039f62"}
LOCKS = {"textbook-test": "3e139ff9f8b0db8880798ec1a15f16a61562e9fe1f10b7e16c8c7ce0414b5616"}
manifest = PinnedSets(HERE, MANIFESTS, LOCKS).manifest


def prepare(group, sources, work):
    return Textbooks(HERE, MANIFESTS, LOCKS).prepare(group, sources, work)


if __name__ == "__main__":
    Textbooks(HERE, MANIFESTS, LOCKS).main()
