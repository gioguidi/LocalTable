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

MANIFESTS = {"textbook": "826fa24a8744daffecf708307b7625db0fdc24dae8a28f1c279967fecb022bcc"}
LOCKS = {"textbook-test": "4e38b60fba976bc9465cb0c4004eba6a8522c7609f490e3eb1a360e53b95b4de"}
manifest = PinnedSets(HERE, MANIFESTS, LOCKS).manifest


def prepare(group, sources, work):
    return Textbooks(HERE, MANIFESTS, LOCKS).prepare(group, sources, work)


if __name__ == "__main__":
    Textbooks(HERE, MANIFESTS, LOCKS).main()
