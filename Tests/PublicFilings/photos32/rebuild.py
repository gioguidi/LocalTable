"""Rebuild the photos32 test from TabRecSet and CORD v2 without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photos27.rebuild import CameraSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "46fc7e2423200c3336113ac26fd99fe01a7a4d302a8112efc35e99efca36c7ab"}
LOCKS = {"photos-test": "357ff83b206cec3406efb26f3ba7572830e58ce8bf9adcacf0dda879e1c4760b"}

datasets = CameraSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
