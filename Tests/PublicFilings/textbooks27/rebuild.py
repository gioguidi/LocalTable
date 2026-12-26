"""Prepare a fixed, offline set of public table images without invoking OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
finally:
    sys.path.pop(0)

MANIFESTS = {"textbook": "d2604b22643245950435f86fe4fb62804842cac1851b6099e5db9c223f697dcd"}
LOCKS = {
    "textbook-dev": "68cb3424245fba968840f956cc9339049dc64ba30a998dd45856b917f5eebab1",
    "textbook-test": "c4ae2a4923f566f8db2d29bcd00d6bdd54af83cf9e8ea83e8b5d42ea526c5bd0"
}

datasets = PinnedSets(HERE, MANIFESTS, LOCKS)
manifest = datasets.manifest
plan = datasets.plan
prepare = datasets.prepare

if __name__ == "__main__":
    datasets.main()
