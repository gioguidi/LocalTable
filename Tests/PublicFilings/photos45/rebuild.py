"""Rebuild the photos45 test from TabRecSet without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "f82b4aa8b9d5c6011ead04d1a59fab8eb28da3357b02df1d7d498d95670d445b"}
LOCKS = {"photos-test": "95f07ab6e39bc5bc5c4041ac1104cf56298abc78d21a63256a842e7dba95b30e"}

datasets = PinnedSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
