"""Rebuild the photos39 test from TabRecSet and CORD v2 without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photos27.rebuild import CameraSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "0ff14dddb9a7307a86445aae6fed79a54479e2a67411f18c93b18b818c09ae7f"}
LOCKS = {"photos-test": "077ae65cca365853ccd2af6a1a6184d9e2dc1e774ca72bad295bd5009003da8a"}

datasets = CameraSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
