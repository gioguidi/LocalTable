"""Prepare a fixed, offline set of public table images without invoking OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
finally:
    sys.path.pop(0)

MANIFESTS = {
    "photos": "eb8499bbda491fe460dabc3c8ec8f64bb141017c5eab53e471a80d15b86dce2e",
    "textbook": "5508877d6fc38769a6c2d2a9bf403a53aa0f1ee0781098d8eea3b6a38882d8a3",
}
LOCKS = {
    "photos-dev": "24bf9cb58736361103a49dc48598473a371659fa806ae3196a8ae8f34c564aaa",
    "photos-test": "5de47f35bc3fb08b2bb650a32b73720315a3e590670af7a3db777d663b01d1c7",
    "textbook-dev": "7c1ec1de7078bd799ab2d36a13ed6fae734b53f82a0597c8884d9074ad6b6c29",
    "textbook-test": "0c9fdf7d92c2b278cbc549b5e8e0fd53a1787b1458798b87198d8ea4cffd705c",
}

datasets = PinnedSets(HERE, MANIFESTS, LOCKS)
manifest = datasets.manifest
plan = datasets.plan
prepare = datasets.prepare

if __name__ == "__main__":
    datasets.main()
