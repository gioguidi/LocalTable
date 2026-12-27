"""Rebuild the photos35 test from TabRecSet and CORD v2 without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photos27.rebuild import CameraSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "bebd1d77db525b1a86ce1a38f98e579de447bada350baa89fe4bda5cc5a2f475"}
LOCKS = {"photos-test": "25773e11de87e53abbe2092a5a8cf42d8fbf5902e522ecc0f5b665a39b7997ac"}

datasets = CameraSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
