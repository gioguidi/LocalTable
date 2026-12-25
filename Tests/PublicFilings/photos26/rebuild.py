"""Prepare a fixed, offline set of public table images without invoking OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "a8abd3fe29c18ad67cf6953f5e4326c9cb9e3eeb3c7dc5b335328779ed7e6ad2"}
LOCKS = {
    "photos-dev": "1cca2792ab2fd97bc474b7f6f3f619260852995ed4d64c4b0e948f75f54d4098",
    "photos-test": "03d1cc53694059352e9b934fc73dbbab908d89720f3ff791844f26abdbb48528"
}

datasets = PinnedSets(HERE, MANIFESTS, LOCKS)
manifest = datasets.manifest
plan = datasets.plan
prepare = datasets.prepare

if __name__ == "__main__":
    datasets.main()
