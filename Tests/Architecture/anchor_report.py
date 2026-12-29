"""Audit published scores without rebuilding the OCR models or accessing documents."""
from collections import Counter
import csv
import math
from pathlib import Path
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report
from anchors import GROUPS, NAMES

TARGETS = dict(zip(GROUPS, (1033, 590, 1268, 1034, 702, 497, 550), strict=True))
SOURCES = dict(zip(GROUPS, (35, 8, 18, 29, 30, 15, 2), strict=True))
PRIOR_YEARS = ("min1953-", "atl1959-", "min1957-", "ny1955-", "kc1939-")
FIELDS = ("placed", "amounts", "linked", "complete", "hidden", "markedCorrect", "fallback", "failed")


def published(path, *, repeat=False, groups=GROUPS, targets=TARGETS, sources=SOURCES):
    with path.open(newline="") as stream:
        rows = [{k: v if k in ("build", "group", "case") else float(v) if k == "seconds" else int(v)
                 for k, v in row.items()} for row in csv.DictReader(stream)]
    for group, n in groups.items():
        subset = [r for r in rows[::3] if r["group"] == group]
        if (len(subset) != (2 if repeat else n) or not repeat and (
                len({r["source"] for r in subset}) != sources[group]
                or sum(r["amounts"] for r in subset) != targets[group])):
            raise ValueError(f"Unexpected sample for {group}")
    count = 2*len(groups) if repeat else sum(groups.values())
    if len(rows) != 3*count or len({r["case"] for r in rows}) != count:
        raise ValueError("Missing or repeated cases")
    for a, b, c in zip(rows[::3], rows[1::3], rows[2::3], strict=True):
        if (tuple(r["build"] for r in (a, b, c)) != NAMES
                or any(len({r[k] for r in (a, b, c)}) != 1 for k in (
                    "case", "group", "source", "amounts", "axesTargets"))):
            raise ValueError("Mismatched triplet")
        for r in (a, b, c):
            if (not math.isfinite(r["seconds"]) or any(v < 0 for v in r.values() if not isinstance(v, str))
                    or not r["linked"] <= r["covered"] <= r["axesTargets"] <= r["amounts"]
                    or not r["markedCorrect"] <= r["markedEither"] <= r["placed"] <= r["single"]
                    <= r["ordered"] <= r["anywhere"] <= r["amounts"]
                    or not r["hiddenEither"] <= r["hidden"] <= r["wrong"]
                    or r["rebuilt"] and (r["auto"] or r["usAuto"])
                    or r["placed"]-b["placed"] != r["vsPriorGained"]-r["vsPriorLost"]):
                raise ValueError(f'Inconsistent scores for {r["case"]}')
    return rows


def summary(rows, *, groups=GROUPS):
    for i, version in enumerate(NAMES):
        batch = rows[i::3]
        times = sorted(r["seconds"] for r in batch)
        print(version, dict(report.total(batch)))
        print("warm median, p95, max", statistics.median(times), times[math.ceil(.95*len(times))-1], times[-1])
        scopes = {name: [r for r in batch if r["group"] == name] for name in groups}
        scopes["paper"] = [r for r in batch if r["group"] in report.PAPER]
        if groups == GROUPS:
            scopes["banks excluding recurring years"] = [r for r in scopes["banks-test"]
                                                         if not r["case"].startswith(PRIOR_YEARS)]
            scopes["photographed tables"] = [r for r in scopes["photos-test"] if r["case"] < "photo44-036"]
            scopes["receipts"] = [r for r in scopes["photos-test"] if r["case"] >= "photo44-036"]
        print("Group", "images", *FIELDS)
        for group, selected in scopes.items():
            totals = report.total(selected)
            print(group, len(selected), *(totals[f] for f in FIELDS))
    for control in NAMES[:2]:
        pair = [r for r in rows if r["build"] in (control, "candidate")]
        print(control, "to candidate", "placed pp, linked pp, hidden per 1000, complete pp", *report.changes(pair))
        for key in ("group", "source"):
            effects = Counter()
            for old, new in zip(pair[::2], pair[1::2], strict=True):
                effects[old[key]] += new["placed"] - old["placed"]
            best, gain = effects.most_common(1)[0]
            n = sum(r["amounts"] for r in pair[::2] if r[key] != best)
            print("excluding strongest", key, best, "net", sum(effects.values())-gain, "of", n)
        changes = [b["placed"]-a["placed"] for a, b in zip(pair[::2], pair[1::2], strict=True)]
        print("improved, tied, worse", sum(d > 0 for d in changes), changes.count(0), sum(d < 0 for d in changes))
    # Post-run sensitivity only. Keep failures and fallback in all primary results.
    matched = [group for group in zip(rows[::3], rows[1::3], rows[2::3], strict=True)
               if not any(r["failed"] or r["fallback"] for r in group)]
    for i, name in enumerate(NAMES):
        subset = report.total(group[i] for group in matched)
        print("without any fallback or failure", name, len(matched), *(subset[k] for k in FIELDS))
    for _, prior, candidate in matched:
        if prior["placed"] != candidate["placed"]:
            print("changed vs prior", candidate["case"], prior["placed"], candidate["placed"])


def check_repeat(rows, sample):
    for name in NAMES:
        primary = {r["case"]: r for r in rows if r["build"] == name}
        pairs = [(primary[r["case"]], r) for r in sample if r["build"] == name]
        if any(a["amounts"] != b["amounts"] or a["group"] != b["group"] for a, b in pairs):
            raise ValueError("Different repeat composition")
        print(name, "primary and repeat correct, changed images, targets",
              sum(a["placed"] for a, _ in pairs), sum(b["placed"] for _, b in pairs),
              sum(a["placed"] != b["placed"] for a, b in pairs), sum(a["amounts"] for a, _ in pairs))


if __name__ == "__main__":
    primary = published(Path(sys.argv[1]))
    summary(primary)
    if len(sys.argv) > 2:
        check_repeat(primary, published(Path(sys.argv[2]), repeat=True))
