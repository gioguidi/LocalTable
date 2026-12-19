"""Render the 2.2 public filing sets with the frozen 2.1 table extractor."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from expansion import rebuild as extractor

GROUPS = ("us-dev", "us-held", "intl-dev", "intl-held", "extra-dev", "extra-held")

if __name__ == "__main__":
    extractor.main(manifests=HERE, choices=GROUPS)
