"""Reproduce the 48th collection with the shared decimal-comma renderer."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from international47.rebuild import main, rebuild as rebuild_collection

MANIFEST = HERE / "international-test.json"


def rebuild(sources, work):
    return rebuild_collection(sources, work, MANIFEST)


if __name__ == "__main__":
    main(MANIFEST)
