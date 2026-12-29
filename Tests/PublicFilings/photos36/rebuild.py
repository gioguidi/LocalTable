"""Rebuild the photos36 test from TabRecSet and CORD v2 without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photos27.rebuild import CameraSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "f68518d1d641f507ed090c659dec459e95fde1dd0084d76851af71287fd24436"}
LOCKS = {"photos-test": "6293bd4aa8e0d7eb7fb44d9992782355deee392b6ca0411661d2ce39c5d6eb88"}

datasets = CameraSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
