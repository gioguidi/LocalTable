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

MANIFESTS = {"textbook": "156b339fd0c8e489e1663372912e264c54b78c927d94e2edc359cac0a5592f17"}
LOCKS = {"textbook-test": "7d9d7e3425516faed16e2916d96222f3b337efa4e4b422854da6bc62e95ca119"}
manifest = PinnedSets(HERE, MANIFESTS, LOCKS).manifest


def prepare(group, sources, work):
    return Textbooks(HERE, MANIFESTS, LOCKS).prepare(group, sources, work)


if __name__ == "__main__":
    Textbooks(HERE, MANIFESTS, LOCKS).main()
