"""Validate the public collection 43 CSV and report both comparisons separately."""
from collections import Counter
import csv
import math
from pathlib import Path
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report
from selection import EVERYDAY, GROUPS

# Same order as the registered groups, counting the photo archive once.
SOURCES = dict(zip(GROUPS, (30, 5, 16, 20, 10, 10, 1), strict=True))
TARGETS = dict(zip(GROUPS, (456, 371, 776, 602, 291, 221, 239), strict=True))


def published(path):
    with path.open(newline="") as stream:
        data = [{k: v if k in ("build", "group", "case") else float(v) if k == "seconds" else int(v)
                 for k, v in row.items()} for row in csv.DictReader(stream)]
    n = sum(GROUPS.values())
    if len(data) != 4*n:
        raise ValueError("Missing or repeated readings")
    identities = None
    comparisons = []
    for i, pair in enumerate(report.PAIRS):
        rows = data[2*i*n:2*(i+1)*n]
        keys = [(r["group"], r["case"], r["source"], r["amounts"]) for r in rows]
        if (any(r["build"] != pair[j % 2] for j, r in enumerate(rows))
                or keys[::2] != keys[1::2] or (identities is not None and identities != keys)
                or len({k[1] for k in keys}) != n or len({k[2] for k in keys}) != sum(SOURCES.values())
                or Counter(k[0] for k in keys[::2]) != GROUPS):
            raise ValueError("Unpaired cases or sources")
        identities = keys
        for group in GROUPS:
            cases = [k for k in keys[::2] if k[0] == group]
            if len({k[2] for k in cases}) != SOURCES[group] or sum(k[3] for k in cases) != TARGETS[group]:
                raise ValueError("Unexpected group composition")
        for r in rows:
            if (not math.isfinite(r["seconds"]) or r["seconds"] < 0
                    or not 0 <= r["linked"] <= r["covered"] <= r["amounts"]
                    or not 0 <= r["markedCorrect"] <= r["placed"] <= r["amounts"]
                    or r["rebuilt"] and (r["auto"] or r["usAuto"])):
                raise ValueError("Inconsistent scores")
        comparisons.append(rows)
    return comparisons


def summary(rows):
    for batch in (rows[::2], rows[1::2]):
        counts = report.total(batch)
        print(batch[0]["build"], dict(counts))
        times = sorted(r["seconds"] for r in batch)
        print("warm median, p95, max", statistics.median(times), times[math.ceil(.95*len(times))-1], times[-1])
        for name, scope in [("everyday", EVERYDAY), ("paper", report.PAPER)] + [(k, [k]) for k in GROUPS]:
            subset = report.total(r for r in batch if r["group"] in scope)
            print(name, *(subset[k] for k in ("placed", "amounts", "linked", "hidden", "complete", "markedCorrect")))
    for name, scope in (("all", GROUPS), ("everyday", EVERYDAY), ("paper", report.PAPER)):
        print(name, "placed pp, linked pp, hidden per 1000, complete pp",
              *report.changes([r for r in rows if r["group"] in scope]))
    old, new = rows[::2], rows[1::2]
    for group in GROUPS:
        a, b = [report.total(r for r in batch if r["group"] != group) for batch in (old, new)]
        print("without", group, "placed pp", round(100*(b["placed"]-a["placed"])/a["amounts"], 3))
    for a, b in zip(old, new, strict=True):
        diff = {k: b[k]-v for k, v in a.items() if isinstance(v, int) and b[k] != v}
        if diff:
            print("Changed", a["case"], diff)


def common_reads(comparisons):
    """Secondary sensitivity only. Exclude the same cases across all four reads."""
    omitted = {r["case"] for rows in comparisons for r in rows if r["failed"] or r["fallback"]}
    return [[r for r in rows if r["case"] not in omitted] for rows in comparisons]


if __name__ == "__main__":
    comparisons = published(Path(sys.argv[1]))
    for comparison in comparisons:
        summary(comparison)
    for subset in common_reads(comparisons):
        a, b = report.total(subset[::2]), report.total(subset[1::2])
        print("Common reads without fallback", len(subset)//2, "images, placed",
              a["placed"], b["placed"], "of", a["amounts"])
