"""Rebuild the accounting and finance teaching set from fourteen pinned local PDF snapshots without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
    from textbooks29.rebuild import Textbooks
finally:
    sys.path.pop(0)

MANIFESTS = {"textbook": "553861bb5887d015737a1f5b6a4986698e1259071035421d5ad6ad051a1266ce"}
LOCKS = {"textbook-test": "8dfcbe1069c1a7c8c1dd2acd4e736b6713a53a57bcfe7e2cbd8f9fbc112c8cf0"}
manifest = PinnedSets(HERE, MANIFESTS, LOCKS).manifest


def prepare(group, sources, work):
    return Textbooks(HERE, MANIFESTS, LOCKS).prepare(group, sources, work)


if __name__ == "__main__":
    Textbooks(HERE, MANIFESTS, LOCKS).main()
