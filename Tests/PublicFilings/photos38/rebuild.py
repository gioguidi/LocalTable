"""Rebuild the photos38 test from TabRecSet and CORD v2 without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photos27.rebuild import CameraSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "f43ff064cca45219ba68c088d13bc8fb79259e690c1536affae289ffc19e8144"}
LOCKS = {"photos-test": "e580a494740f268070ecda651db4a5ea7182e330d6f132386abd781303cdcf18"}

datasets = CameraSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
