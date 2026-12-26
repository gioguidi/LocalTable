"""Rebuild the photos31 test from TabRecSet and CORD v2 without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photos27.rebuild import CameraSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "a5a5cfbd13cfc26aa880cd4b7af89fd660dc9a694b83cae6bab553877e785002"}
LOCKS = {"photos-test": "e69962b2e0ed1d81be3d0acbf93b5ac03da77f37248f0e18c047699aa5f26fae"}

datasets = CameraSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
