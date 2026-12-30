"""Rebuild the accounting and finance teaching set from pinned local PDF snapshots without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
    from textbooks47.rebuild import ClassroomTables
finally:
    sys.path.pop(0)

MANIFESTS = {"textbook": "58bde924624fea2b47eaf5a8e8f60b79ab91a69718f7cce3b591eb1b262a72f6"}
LOCKS = {"textbook-test": "2fbd8012463dc3165e271dbeebccdc311bd169ce83bdbfb825672acfb59c4dd1"}
manifest = PinnedSets(HERE, MANIFESTS, LOCKS).manifest


def prepare(group, sources, work):
    return ClassroomTables(HERE, MANIFESTS, LOCKS).prepare(group, sources, work)


if __name__ == "__main__":
    ClassroomTables(HERE, MANIFESTS, LOCKS).main()
