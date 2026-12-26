"""Rebuild the photos33 test from TabRecSet and CORD v2 without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photos27.rebuild import CameraSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "f8cce615f37eb73ec8463bfd63cf37946624de22bbeae0945e180f1431d7b26c"}
LOCKS = {"photos-test": "af8fe21cbc58d8fcedfeacd80f159e3f059c0fa5593c2178bb15421b5519eeba"}

datasets = CameraSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
