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

MANIFESTS = {"textbook": "89f5b453c3497759c69977eac0d7245864831226a85cff4bf029ea8b5e232382"}
LOCKS = {"textbook-test": "555b888db6dc0ec9ae51f7fbfaf613feeefdb74307633d9c05dcfe39ca537a40"}
manifest = PinnedSets(HERE, MANIFESTS, LOCKS).manifest


class ClassroomTables(Textbooks):
    def manifest(self, kind):
        """Restore printed currency glyphs lost in the NCERT and ICAN text layers."""
        data = super().manifest(kind)
        for case in data["tables"]:
            for row in case["cells"][:case["headerRows"]]:
                if case["book"] == "n1":
                    row[:] = [s.replace("`", "₹") for s in row]
                elif case["book"] == "i1":
                    row[:] = [s.replace("N'", "₦'") for s in row]
        return data


def prepare(group, sources, work):
    return ClassroomTables(HERE, MANIFESTS, LOCKS).prepare(group, sources, work)


if __name__ == "__main__":
    ClassroomTables(HERE, MANIFESTS, LOCKS).main()
