"""Supplement compare.py with value recovery, exact label matching, and review burden."""
import argparse
from collections import Counter
from decimal import Decimal
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare
from independent import amount, at


def unique(rows, start, width):
    """Index unambiguous labels, preserving every level, punctuation, and case."""
    keys = {}
    for index, row in enumerate(rows):
        if index < start or len(row) < width:
            continue
        key = tuple(" ".join(str(v).split()) if v is not None else "" for v in row[:width])
        if any(key):
            keys[key] = None if key in keys else index
    return {key: i for key, i in keys.items() if i is not None}


def align(reference, output, start, width):
    expected = unique(reference, start, width)
    observed = unique(output, start, width)
    return {i: observed[key] for key, i in expected.items() if key in observed}


def evaluate(case, record):
    ref = case["cells"]
    headers, labels = case["headerRows"], case["labelColumns"]
    auto = record.get("automatic", {})
    payload = auto.get("payload", {})
    values, percent = payload.get("values", []), payload.get("percent", [])
    if values and "orange" not in auto:
        raise ValueError("Missing orange preview evidence")
    flags = {tuple(p) for p in auto.get("orange", [])}
    targets = {(r, c): target for r, row in enumerate(ref[headers:], headers)
               for c, v in enumerate(row[labels:], labels) if (target := amount(v)) is not None}
    numbers = {(r, c): (Decimal(str(v)), at(percent, r, c)) for r, row in enumerate(values[headers:], headers)
               for c, v in enumerate(row[labels:], labels) if type(v) in (int, float)}
    correct = {p for p, target in targets.items() if numbers.get(p) == target}
    wrong = (targets.keys() & numbers.keys()) - correct
    # Intersect within one image. A single recovered 100 cannot cover two 100s.
    recovered = Counter(targets.values()) & Counter(numbers.values())
    stats = Counter(images=1, amounts=len(targets), fixed=len(correct), anywhere=sum(recovered.values()),
                    orange=len(flags), flagged=len(correct & flags), unmarked=len(wrong - flags))

    # A split output cannot safely lend its first header to a later table.
    # Match the two axes before checking any values at their intersections.
    if headers and labels and len(record.get("result", {}).get("tables", [])) <= 1:
        rows = align(ref, values, headers, labels)
        columns = align(zip(*ref[:headers]), zip(*values[:headers]), labels, headers)
        for (r, c), target in targets.items():
            if r in rows and c in columns:
                stats["covered"] += 1
                stats["semantic"] += numbers.get((rows[r], columns[c])) == target
    return stats, flags, wrong


def paired(case, before, after):
    baseline, old_flags, old_wrong = evaluate(case, before)
    results, flags, wrong = evaluate(case, after)
    # Compare the same printed coordinates, regardless of changes to the grid.
    hidden = wrong - flags
    results["newUnmarked"] = len(hidden - (old_wrong - old_flags))
    results["lostFlag"] = len(hidden & old_flags)
    results["lostWrongFlag"] = len(hidden & old_flags & old_wrong)
    return baseline, results


def cohort(base, results):
    refs, images, _ = compare.load(base)
    refs2, images2, _ = compare.load(results)
    if refs != refs2 or images != images2:
        raise ValueError(f"{base.name}: references or images differ across runs")
    totals = Counter(), Counter()
    for name, case in refs.items():
        path = Path("outputs") / (name + ".json")
        for total, row in zip(totals, paired(case, compare.read(base / path), compare.read(results / path))):
            total.update(row)
    return totals, images.values()


def share(n, d):
    return f"{n}/{d} ({n/d:.1%})" if d else "n/a"


def summary(group, stats):
    n = stats["amounts"]
    compare.line(group, stats["images"], *(share(stats[key], n) for key in ("fixed", "anywhere", "covered", "semantic")),
                 share(stats["flagged"], stats["fixed"]), f"{stats['unmarked'] * 1000/n:.2f}" if n else "n/a",
                 f"{stats['orange']/stats['images']:.2f}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("results", type=Path)
    parser.add_argument("groups", nargs="+")
    args = parser.parse_args(argv)
    if len(set(args.groups)) != len(args.groups) or any(Path(g).name != g or g in ("", "..") for g in args.groups):
        parser.error("Pass unique group directory names")
    groups, totals, hashes = [], (Counter(), Counter()), Counter()
    for name in args.groups:
        rows, images = cohort(args.baseline / name, args.results / name)
        hashes.update(images)
        groups.append((name, rows))
        for total, row in zip(totals, rows):
            total.update(row)
    groups.append(("Total", totals))
    for i, label in enumerate(("Baseline", "Results")):
        print(f"**{label}**\n")
        compare.header("Group Images Fixed Anywhere Coverage Label+header+value Correct-flagged Unmarked/1k Orange/table")
        for name, rows in groups:
            summary(name, rows[i])
        print()
    print("**Wrong numeric positions without an orange flag in Results**\n")
    compare.header("Group Unmarked Newly-unmarked Previously-orange Previously-wrong-and-orange")
    for name, (_, row) in groups:
        compare.line(name, row["unmarked"], row["newUnmarked"], row["lostFlag"], row["lostWrongFlag"])
    print("\nFixed, Anywhere, Coverage, and Label+header+value use all printed amount targets. "
          "Anywhere matches typed values within each image body, with sign, percent scale, and multiplicity. "
          "It ignores placement. Coverage requires unique, exact row labels and column headers on both sides, "
          "allowing whitespace normalization. Split outputs receive no coverage. Label+header+value also "
          "requires the amount at that intersection. These measures do not check currencies or replace fixed scoring.\n")
    print("Correct-flagged is the orange share of correct fixed amounts. Orange/table counts distinct orange "
          "preview cells, including labels, per reference image. Unmarked/1k counts wrong numeric positions without "
          "orange per 1,000 targets. Missing, text, and extra values are excluded from this error count. "
          "Newly-unmarked excludes positions already wrong without orange. The last two columns are nested subsets. "
          "Separate numeric and layout warnings can still prompt review.")
    if any(n > 1 for n in hashes.values()):
        print("\n**Caution** The pooled set includes repeated image hashes.")


if __name__ == "__main__":
    main()
