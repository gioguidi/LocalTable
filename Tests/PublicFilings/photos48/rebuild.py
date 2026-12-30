"""Rebuild the photos48 test from TabRecSet without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "ca8a84debd0ab8c634460ba0b6a84eb1ffa09b9fdea292bec227740351b3c902"}
LOCKS = {"photos-test": "6ef58fffc1358ca9dc6faea702daee65c8b72dd0e5370fa1788f819e3a00305c"}

datasets = PinnedSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
