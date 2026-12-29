"""Rebuild the accounting and finance teaching set from pinned local PDF snapshots without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
    from textbooks29.rebuild import Textbooks
finally:
    sys.path.pop(0)

MANIFESTS = {"textbook": "686daa8be1d9db1553b5f7a0d28518ee0e643ca997920fb02f1523fd3e977d20"}
LOCKS = {"textbook-test": "7eb58307720a19473d87f3def05f889d4a3b0cc128aaa13a485db0444cafd15c"}
manifest = PinnedSets(HERE, MANIFESTS, LOCKS).manifest


def prepare(group, sources, work):
    return Textbooks(HERE, MANIFESTS, LOCKS).prepare(group, sources, work)


if __name__ == "__main__":
    Textbooks(HERE, MANIFESTS, LOCKS).main()
