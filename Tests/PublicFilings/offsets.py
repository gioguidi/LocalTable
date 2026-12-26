"""Diagnose misplaced Excel amounts on completed benchmarks without rescoring them."""
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
import argparse
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare
import quality
from independent import amount, at


def displacements(case, record):
    """Match only amounts that occur exactly once in each body, preserving signs and units."""
    top, left = case["headerRows"], case["labelColumns"]
    payload = record.get("automatic", {}).get("payload", {})
    percent = payload.get("percent", [])
    expected, actual = defaultdict(list), defaultdict(list)
    for r, row in enumerate(case["cells"][top:], top):
        for c, text in enumerate(row[left:], left):
            key = amount(text)
            if key is not None:
                expected[key].append((r, c))
    for r, row in enumerate(payload.get("values", [])[top:], top):
        for c, value in enumerate(row[left:], left):
            if type(value) in (int, float):
                actual[Decimal(str(value)), at(percent, r, c)].append((r, c))

    scores, _, _ = quality.evaluate(case, record)
    counts = Counter(targets=scores["amounts"], correct=scores["fixed"],
                     absent=scores["amounts"] - scores["anywhere"])
    for key in expected.keys() & actual.keys():
        if len(expected[key]) != 1 or len(actual[key]) != 1:
            continue
        (r, c), (y, x) = expected[key][0], actual[key][0]
        if (r, c) == (y, x):
            continue
        if c == x:
            counts["oneRow" if abs(y-r) == 1 else "moreRows"] += 1
        else:
            counts["columns" if r == y else "both"] += 1
    # Match repeated amounts only by count. Assigning a distance would
    # presume we knew which copy had moved.
    located = counts["oneRow"] + counts["moreRows"] + counts["columns"] + counts["both"]
    counts["ambiguous"] = scores["anywhere"] - scores["fixed"] - located
    if counts["ambiguous"] < 0:
        raise ValueError("Displacement counts disagree with value recovery")
    return counts


def group_counts(folder):
    refs, _, scored = compare.load(folder)
    total = Counter()
    for name, case in refs.items():
        stats = displacements(case, compare.read(folder / "outputs" / (name + ".json")))
        if (stats["correct"], stats["targets"]) != (scored[name]["typed"], scored[name]["amounts"]):
            raise ValueError(f"{name} disagrees with the fixed-position scorer")
        total.update(stats)
    return total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("groups", nargs="+", type=Path, help="scored group directories for one reader and pass")
    fields = "targets correct absent oneRow moreRows columns both ambiguous".split()
    print("Group", *fields)
    overall = Counter()
    for directory in parser.parse_args().groups:
        row = group_counts(directory)
        print(directory.name, *(row[f] for f in fields))
        overall.update(row)
    print("Total", *(overall[f] for f in fields))
