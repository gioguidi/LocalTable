"""Compare fixed placements with typed value availability in two scored archives.

Run paired_placement.py BASELINE CANDIDATE. Each root contains the same *-test
groups. Only signed, typed amounts at the reference percent scale qualify.
Use the printed body boundaries for both runs, even if a heading moved. Include
extra output rows and columns. A match elsewhere shows availability, not that
the reader moved the right source cell or understood labels or currencies.
"""
import argparse
from collections import Counter
from decimal import Decimal
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare
from impact import correct_cells
from independent import amount


def available(case, record):
    """Count typed copies in one image body. Incomplete evidence invalidates the pair."""
    auto = record.get("automatic", {})
    data = auto.get("payload") or {}
    values, percent = data.get("values"), data.get("percent")
    if not values or not percent or len(percent) != len(values) or not isinstance(auto.get("orange"), list):
        raise ValueError("Missing values, percent metadata or review marks")
    for r, c in auto["orange"]:
        if type(r) is not int or type(c) is not int or not (0 <= r < len(values) and 0 <= c < len(values[r])):
            raise ValueError("Invalid review mark coordinate")
    counts = Counter()
    for r, (row, units) in enumerate(zip(values, percent)):
        if len(row) != len(units) or any(type(p) is not bool for p in units):
            raise ValueError("Invalid percent metadata")
        if r >= case["headerRows"]:
            for c, value in enumerate(row[case["labelColumns"]:], case["labelColumns"]):
                if type(value) in (int, float):
                    counts[Decimal(str(value)), units[c]] += 1
    return counts


def paired(case, before, after):
    """Reserve retained correct copies first. Never lend a copy to two new slots."""
    ref = case["cells"]
    targets = Counter(key for row in ref[case["headerRows"]:] for v in row[case["labelColumns"]:]
                      if (key := amount(v)) is not None)
    old, new = (available(case, record) & targets for record in (before, after))
    a, flags_a = correct_cells(case, before)
    b, flags_b = correct_cells(case, after)
    kept, gained, lost = a & b, b - a, a - b

    def copies(positions):
        return Counter(amount(ref[r][c]) for r, c in positions)

    # Among equal copies, allocate formerly misplaced ones first. Any balance
    # already seen requires trading one formerly correct position for another.
    prior = copies(gained) & (old - copies(kept))
    displaced = prior & (old - copies(a))
    return Counter(images=1, targets=sum(targets.values()), baseline=len(a), candidate=len(b),
                   kept=len(kept), gained=len(gained), lost=len(lost),
                   prior=sum(prior.values()), traded=sum((prior - displaced).values()),
                   fresh=len(gained) - sum(prior.values()),
                   cleared=len((kept & flags_a) - flags_b), added=len((kept & flags_b) - flags_a),
                   preserved=sum((old & new).values()), recovered=sum((new - old).values()),
                   dropped=sum((old - new).values()))


def summarize(baseline, candidate):
    groups = {p.name for p in baseline.glob("*-test") if p.is_dir()}
    if not groups or groups != {p.name for p in candidate.glob("*-test") if p.is_dir()}:
        raise ValueError("Expected identical nonempty sets of *-test groups")
    seen, report, total = set(), {}, Counter()
    for group in sorted(groups):
        left, right = baseline / group, candidate / group
        refs, images, a = compare.load(left)
        other, hashes, b = compare.load(right)
        if refs != other or images != hashes:
            raise ValueError(f"{group}: references or images differ")
        if len(set(images.values()) - seen) != len(images):
            raise ValueError(f"{group}: repeated images")
        seen.update(images.values())
        stats = Counter()
        for key, case in refs.items():
            output = Path("outputs") / (key + ".json")
            changes = paired(case, compare.read(left / output), compare.read(right / output))
            if (changes["baseline"], changes["candidate"]) != (a[key]["typed"], b[key]["typed"]):
                raise ValueError(f"{group}/{key}: fixed placements disagree with archived scores")
            stats.update(changes)
        report[group] = stats
        total.update(stats)
    return {**report, "Total": total}


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("baseline", type=Path)
    cli.add_argument("candidate", type=Path)
    args = cli.parse_args(argv)
    report = summarize(args.baseline, args.candidate)
    for fields in ("Images Targets Baseline Candidate Kept Gained Prior Traded Fresh Lost Cleared Added",
                   "Targets Preserved Recovered Dropped"):
        compare.header("Group " + fields)
        for group, row in report.items():
            compare.line(group, *(row[f.lower()] for f in fields.split()))
        print()
    print("Baseline and Candidate count correctly placed amounts. Gained = Prior + Fresh. "
          "Prior matches a typed copy elsewhere in the previous body "
          "after reserving Kept. Traded is the subset requiring a lost correct copy. "
          "Cleared and Added count archived OCR marks only on Kept positions, excluding table warnings.\n")
    print("Preserved, Recovered and Dropped count matching signed amount copies anywhere in each "
          "printed body, capped at reference multiplicity. Text and wrong percent scales do not count. "
          "Moving a header can move amounts across the fixed body boundary. These matches cannot "
          "establish source identity, placement, or the cause of a change.")


if __name__ == "__main__":
    main()
