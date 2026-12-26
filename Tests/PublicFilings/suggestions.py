"""Audit proposed separator changes separately from the primary position score."""
import argparse
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare
from impact import correct_cells


def measure(ref, record):
    auto = record.get("automatic", {})
    data = auto.get("payload", {})
    correct, flags = correct_cells(ref, record)
    proposed = set()
    reports = data.get("reports", [])
    values = data.get("values", [])
    if reports:
        heights = auto.get("request", {}).get("blockHeights") or [len(values)]
        if len(reports) != len(heights) or sum(heights) + len(heights) - 1 != len(values):
            raise ValueError("Inconsistent stacked table heights")
        offset = 0
        for report, height in zip(reports, heights):
            for r, c in report.get("groupingReview", []):
                if not 0 <= r < height or not 0 <= c < len(values[offset+r]):
                    raise ValueError("Grouping suggestion outside its table")
                proposed.add((offset+r, c))
            offset += height + 1
    return Counter(tables=bool(proposed), suggestions=len(proposed),
                   matched=len(proposed & correct), marked=len(proposed & flags),
                   correct=len(correct), clear=len(correct - flags - proposed),
                   writes=bool(proposed and auto.get("writes")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("groups", nargs="+")
    args = parser.parse_args()
    compare.header("Group Tables Suggestions Matched Marked Correct Clear Writes")
    total = Counter()
    for name in args.groups:
        folder = args.archive / name
        refs, _, rows = compare.load(folder)
        stats = Counter()
        for key, ref in refs.items():
            entry = measure(ref, compare.read(folder / "outputs" / (key + ".json")))
            if entry["correct"] != rows[key]["typed"]:
                raise ValueError("Fixed-position scores differ")
            stats.update(entry)
        total.update(stats)
        compare.line(name, *stats.values())
    compare.line("All", *total.values())


if __name__ == "__main__":
    main()
