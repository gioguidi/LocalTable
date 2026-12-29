"""Measure the best possible global and piecewise row shifts with the answer key.

Diagnostic only. Keep the scorer, headers, label boundaries, and printed
columns fixed. Never import this in the reader or use it to choose a draft.
"""
from collections import Counter
from decimal import Decimal
from pathlib import Path
import argparse
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare
import quality
from independent import amount, at


def limits(case, record):
    stats, _, _ = quality.evaluate(case, record)
    top, left = case["headerRows"], case["labelColumns"]
    payload = record.get("automatic", {}).get("payload", {})
    percent = payload.get("percent", [])
    observed = [{c:(Decimal(str(v)), at(percent, r, c))
                 for c, v in enumerate(row[left:], left) if type(v) in (int, float)}
                for r, row in enumerate(payload.get("values", [])[top:], top)]
    shifts = Counter()
    best = [0] * (len(observed)+1)
    for i, row in enumerate(case["cells"][top:]):
        expected = {c:a for c, v in enumerate(row[left:], left) if (a := amount(v)) is not None}
        previous, best = best, [0]
        for j, values in enumerate(observed):
            hits = sum(values.get(c) == a for c, a in expected.items())
            shifts[i-j] += hits
            # Match both rows together or skip one. No reordering, reusing
            # rows, or selecting different offsets in different columns.
            best.append(max(previous[j]+hits, previous[j+1], best[-1]))
    single = max(shifts.values(), default=0)
    if not (shifts[0] == stats["fixed"] <= single <= best[-1] <= stats["anywhere"] <= stats["amounts"]):
        raise ValueError("Answer-key diagnostic disagrees with placement scoring")
    return Counter(targets=stats["amounts"], fixed=stats["fixed"], single=single,
                   ordered=best[-1], anywhere=stats["anywhere"])


def group_counts(folder):
    refs, _, scored = compare.load(folder)
    total = Counter()
    for name, case in refs.items():
        stats = limits(case, compare.read(folder / "outputs" / (name + ".json")))
        if (stats["fixed"], stats["targets"]) != (scored[name]["typed"], scored[name]["amounts"]):
            raise ValueError(f"{name} disagrees with the fixed-position scorer")
        total.update(stats)
    return total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("groups", nargs="+", type=Path, help="scored group directories for one reader and pass")
    fields = "targets fixed single ordered anywhere".split()
    print("Group", *fields)
    overall = Counter()
    for directory in parser.parse_args().groups:
        row = group_counts(directory)
        print(directory.name, *(row[f] for f in fields))
        overall.update(row)
    print("All", *(overall[f] for f in fields))
