"""Rebuild local textbook test inputs from six pinned PDFs without OCR."""
import argparse
from pathlib import Path
import subprocess
import sys
import unicodedata
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets, digest
finally:
    sys.path.pop(0)

MANIFESTS = {"textbook": "4304b731832316c64d8cb512cf2ca2783497ec32114b4de7d03c599cdb53006a"}
LOCKS = {"textbook-test": "eceb8593c54b66328ddd414fd98eec7904db9de3fafdd9334de8a715ca867f9e"}


def cell(words, indices):
    """Preserve the printed order, joining adjacent fragments within 1.3 PDF points."""
    end = None
    parts = []
    for index in indices:
        word = words[index]
        if end is not None and float(word.attrib["xMin"]) - end > 1.3:
            parts.append(" ")
        parts.append(" ".join(unicodedata.normalize("NFKC", word.text).split()))
        end = max(end or 0, float(word.attrib["xMax"]))
    return "".join(parts)


def recover(pdf, cases):
    result = subprocess.run(["pdftotext", "-q", "-bbox", pdf, "-"], check=True, stdout=subprocess.PIPE, timeout=120)
    try:
        pages = ET.fromstring(result.stdout).findall(".//{*}page")
        for case in cases:
            words = pages[case["page"] - 1].findall("{*}word")
            case["cells"] = [[cell(words, indices) for indices in row] for row in case["words"]]
    except (ET.ParseError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"Unexpected text layer in {pdf.name}. Check the Poppler version.") from error


class Textbooks(PinnedSets):
    """The published manifest contains only locators. The PDF text stays local."""

    def __init__(self, sources):
        super().__init__(HERE, MANIFESTS, LOCKS)
        self.sources = sources.resolve()

    def manifest(self, kind):
        data = super().manifest(kind)
        for key, book in data["books"].items():
            pdf = self.sources / book["file"]
            if digest(pdf) != book["sha256"]:
                raise ValueError(f"Source changed for {pdf.name}. Use the pinned edition.")
            recover(pdf, [case for case in data["tables"] if case["book"] == key])
        return data


def prepare(group, sources, work):
    return Textbooks(sources).prepare(group, sources.resolve(), work.absolute())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=LOCKS)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    try:
        count = prepare(args.group, args.sources, args.work)
        print(f"Verified {count} {args.group} images.")
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
