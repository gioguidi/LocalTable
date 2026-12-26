"""Rebuild the photos29 test from TabRecSet and CORD v2 without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photos27.rebuild import CameraSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "717aea9690084d3256e94f5041d037be093f0538b01cce5d8c0975b389969381"}
LOCKS = {"photos-test": "30832cfcedbf1234e987920b78b07f8dad1d062daba377e0ee7457264433a7ae"}

datasets = CameraSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
