"""Rebuild the photos44 test from TabRecSet and CORD v2 without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photos27.rebuild import CameraSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "1aa4fe8ab319b0893673a3359d857489fe9109d612d42c7c984c2550f41f2c8d"}
LOCKS = {"photos-test": "d45152a4f06c74b35b7569edc52935d208d8af168932b8729542c12a4fb874d4"}

datasets = CameraSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
