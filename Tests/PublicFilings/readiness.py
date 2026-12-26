"""Measure unmarked output precision, coverage, and simulated write safety."""
import argparse
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare


def measure(ref, record, row):
    """Use the verified position score. Include extra numbers in precision."""
    auto = record.get("automatic", {})
    values = auto.get("payload", {}).get("values", [])
    marked = {tuple(p) for p in auto.get("orange", [])}
    emitted = sum(type(v) in (float, int) and (r, c) not in marked
                  for r, cells in enumerate(values) if r >= ref["headerRows"]
                  for c, v in enumerate(cells) if c >= ref["labelColumns"])
    exact = row["typed"] - row["typedOrange"]
    extra = emitted - exact - row["wrongAtPosition"] + row["wrongAtPositionOrange"]
    if not 0 <= extra <= row["extra"]:
        raise ValueError("Inconsistent marked output counts")
    return Counter(correct=exact, emitted=emitted, expected=row["amounts"], extra=extra,
                   attempts=row["attempts"], ready=row["attempts"] * row["fullTables"],
                   scans=1, missing=row["missing"], text=row["text"])


def rate(n, d):
    return f"{n}/{d} ({n/d:.1%})" if d else "n/a"


def show(label, s):
    compare.line(label, rate(s["correct"], s["emitted"]), rate(s["correct"], s["expected"]),
                 s["extra"], s["text"], s["missing"], rate(s["ready"], s["scans"]),
                 s["attempts"] - s["ready"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("groups", nargs="+")
    args = parser.parse_args()
    compare.header("Group Precision Coverage Unmarked-extras Text Missing Ready Erroneous-writes")
    total = Counter()
    for name in args.groups:
        folder = args.archive / name
        refs, _, rows = compare.load(folder)
        stats = Counter()
        for key, ref in refs.items():
            record = compare.read(folder / "outputs" / (key + ".json"))
            stats.update(measure(ref, record, rows[key]))
        show(name, stats)
        total.update(stats)
    show("All", total)


if __name__ == "__main__":
    main()
