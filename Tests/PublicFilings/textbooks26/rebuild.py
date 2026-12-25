"""Prepare a fixed, offline set of public table images without invoking OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
finally:
    sys.path.pop(0)

MANIFESTS = {"textbook": "f62b1b1266ea344c80c4ee389c00929a6643eadd215e17267ea3cbf5d2e21b0c"}
LOCKS = {
    "textbook-dev": "8449cd2fe40b7b5a36b3f9e4b0e9781f586701999e43cbad14bb68ac990b82f5",
    "textbook-test": "de06bd1ddd4d1f57eb96cf1f1cf981af61088a883c93b160b9ef44a385918e50"
}

datasets = PinnedSets(HERE, MANIFESTS, LOCKS)
manifest = datasets.manifest
plan = datasets.plan
prepare = datasets.prepare

if __name__ == "__main__":
    datasets.main()
