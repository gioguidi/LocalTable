"""Rebuild the photos34 test from TabRecSet and CORD v2 without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photos27.rebuild import CameraSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "e31e021e5f09d0a8bdf1960c7ad875e533bc7cb9c9bede34217d0802ed0089c6"}
LOCKS = {"photos-test": "6442a0782aaa84e4f9bfeec66453ecfe6d8187375c7d7424aab3353d86f32d9c"}

datasets = CameraSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
