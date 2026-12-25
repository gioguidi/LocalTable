"""Measure review changes on the same correct amounts and sensitivity to one source."""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare
from independent import amount, at


def correct_cells(case, record):
    """Match the fixed-position scorer. Decimal digits returned as text do not qualify."""
    auto = record.get("automatic", {})
    data = auto.get("payload", {})
    values, percent = data.get("values", []), data.get("percent", [])
    correct = set()
    for r, row in enumerate(case["cells"]):
        if r < case["headerRows"]:
            continue
        for c in range(case["labelColumns"], len(row)):
            x = at(values, r, c)
            if type(x) in (int, float) and amount(row[c]) == (Decimal(str(x)), at(percent, r, c)):
                correct.add((r, c))
    if values and "orange" not in auto:
        raise ValueError("Missing review flags")
    # All unresolved marks, including the red priority subset, use the same DOM flag.
    return correct, {tuple(p) for p in auto.get("orange", [])}


def impact(case, before, after):
    a, flags_a = correct_cells(case, before)
    b, flags_b = correct_cells(case, after)
    same = a & b
    return Counter(kept=len(same), gained=len(b-a), lost=len(a-b),
                   cleared=len((same & flags_a)-flags_b), added=len((same & flags_b)-flags_a),
                   gainedMarked=len((b-a) & flags_b), lostMarked=len((a-b) & flags_a))


def sensitivity(documents):
    """Exclude the document contributing the largest net count, including all its tables."""
    total = sum((d["amounts"] for d in documents.values()), 0)
    net = sum(d["net"] for d in documents.values())
    top = max(documents.values(), key=lambda d: (d["net"], d["amounts"]), default=Counter())
    if top["net"] <= 0 or total == top["amounts"]:
        return None
    return 100 * (net-top["net"]) / (total-top["amounts"])


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("baseline", type=Path)
    cli.add_argument("results", type=Path)
    cli.add_argument("groups", nargs="+")
    args = cli.parse_args(argv)
    if len(set(args.groups)) != len(args.groups) or any(Path(g).name != g or g in ("", "..") for g in args.groups):
        cli.error("Pass unique group directory names")
    seen, totals = set(), Counter()
    sources = defaultdict(Counter)
    fields = ("kept", "gained", "lost", "cleared", "added", "gainedMarked", "lostMarked")
    compare.header("Group Kept Gained Lost Cleared Added Gained-marked Lost-marked")
    for group in args.groups:
        a, b = args.baseline / group, args.results / group
        refs, images, before = compare.load(a)
        refs2, images2, after = compare.load(b)
        if refs != refs2 or images != images2:
            raise ValueError(f"{group}: inputs differ across runs")
        if len(set(images.values()) - seen) != len(images):
            raise ValueError(f"{group}: repeated images")
        seen.update(images.values())
        stats = Counter()
        for name, case in refs.items():
            pos = Path("outputs") / (name + ".json")
            changes = impact(case, compare.read(a / pos), compare.read(b / pos))
            x, y = before[name], after[name]
            if ((changes["kept"]+changes["lost"], changes["kept"]+changes["gained"]) !=
                    (x["typed"], y["typed"])):
                raise ValueError(f"{group}/{name}: fixed-position scores disagree")
            stats.update(changes)
            src = compare.cluster(case["source"], str(case.get("file", "")), False)
            sources[src].update(net=y["typed"]-x["typed"], amounts=x["amounts"])
        compare.line(group, *(stats[key] for key in fields))
        totals.update(stats)
    compare.line("Total", *(totals[key] for key in fields))
    result = sensitivity(sources)
    value = f"{result:+.2f} pp" if result is not None else "not applicable"
    print(f"\nRemoving the largest positive source by net placement count gives {value}.")
    print("Cleared and added count only cells correct in both versions. Kept includes flagged cells.")


if __name__ == "__main__":
    main()
