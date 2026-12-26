"""Rebuild the teaching replication set from seven pinned local PDF snapshots without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
    from textbooks29.rebuild import Textbooks
finally:
    sys.path.pop(0)

MANIFESTS = {"textbook": "1b5d388d2c5f701326ff916c011c5becef0849d44cc0a52ac92057048aaeeee5"}
LOCKS = {"textbook-test": "632bbb43f18c6258330ce780956a335810826979f0f6c54f0697d09a2d63a747"}
manifest = PinnedSets(HERE, MANIFESTS, LOCKS).manifest


def prepare(group, sources, work):
    return Textbooks(HERE, MANIFESTS, LOCKS).prepare(group, sources, work)


if __name__ == "__main__":
    Textbooks(HERE, MANIFESTS, LOCKS).main()
