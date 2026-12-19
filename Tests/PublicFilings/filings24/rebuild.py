"""Render the 2.4 financial sample with the shared 2.3 extractor."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings23 import rebuild as annual

if __name__ == "__main__":
    annual.main(manifests=HERE)
