"""Rebuild the photos43 test from TabRecSet without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "fa29c5efac0f036f97880697b29bb77adb92d871f50d367776f3f3816ab3a1b1"}
LOCKS = {"photos-test": "67542847bc9a75ca51dae518fa907dd63fdb74a3ae82db491460a0d84071d3a3"}

datasets = PinnedSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
