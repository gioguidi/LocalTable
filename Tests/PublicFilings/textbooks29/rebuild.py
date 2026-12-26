"""Rebuild the frozen table crops and references from local PDF snapshots without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets, digest
    from textbooks28.rebuild import recover
finally:
    sys.path.pop(0)

MANIFESTS = {"textbook": "8e0bdc73e6492eca51335842a2b39d5ac41a80a0f08af448ce05f4c62de6b5f5"}
LOCKS = {"textbook-test": "79e29866c654a65c3a06f96d98c089a0894f248ea6b3c1c5128e26f3da863d63"}
manifest = PinnedSets(HERE, MANIFESTS, LOCKS).manifest


def join_lines(rows, continuations):
    """Merge wrapped physical lines, keeping distinct header tiers and sections."""
    result = []
    for index, row in enumerate(rows):
        if index in continuations:
            row = [" ".join(filter(None, pair)) for pair in zip(result.pop(), row, strict=True)]
        result.append(row)
    return result


class Textbooks(PinnedSets):
    def prepare(self, group, sources, work):
        self.sources = sources.resolve()
        return super().prepare(group, self.sources, work)

    def manifest(self, kind):
        data = super().manifest(kind)
        for key, book in data["books"].items():
            pdf = self.sources / book["file"]
            if digest(pdf) != book["sha256"]:
                raise ValueError(f"Source changed for {pdf.name}. Use the pinned edition.")
            cases = [t for t in data["tables"] if t["book"] == key]
            recover(pdf, cases)
            for case in cases:
                case["cells"] = join_lines(case["cells"], case["continuations"])
        return data


def prepare(group, sources, work):
    return Textbooks(HERE, MANIFESTS, LOCKS).prepare(group, sources, work)


if __name__ == "__main__":
    Textbooks(HERE, MANIFESTS, LOCKS).main()
