"""Recount the development comparison, including invalid proposals as misses."""
import csv
import math
from pathlib import Path
import statistics

RESULTS = Path(__file__).resolve().parents[2] / "docs/ACCURACY-2.15-models.csv"


def load():
    with RESULTS.open() as f:
        rows = [{key: value if key in ("group", "case", "sha", "rawsha")
                 else float(value) if key.endswith("_ms") else int(value)
                 for key, value in row.items()} for row in csv.DictReader(f)]
    if not all(len({row[key] for row in rows}) == len(rows) == 360 for key in ("case", "sha", "rawsha")):
        raise ValueError("Expected three complete, distinct sets of 120 images")
    rows[0]["cold"] = True
    return rows


def best_gain(row, corrected_only):
    choices = [row["typed"]]
    for model in ("classic", "sla"):
        different = (row[model+"_rows"], row[model+"_cols"]) != (row["rows"], row["cols"])
        if not different or not row[model+"_valid"]:
            continue
        if corrected_only and (row["shape"] or not row[model+"_shape"]):
            continue
        choices.append(row[model+"_exact"])
    return max(choices) - row["typed"]


def report(label, rows):
    print(label, len(rows), "2.12 shape / typed / targets",
          *(sum(row[key] for row in rows) for key in ("shape", "typed", "amounts")))
    for name in ("classic", "sla", "fin"):
        times = sorted(r[name+"_ms"] for r in rows if not r["size_guard"] and not r.get("cold"))
        print(name, "valid / shape / proxy",
              *(sum(r[name+"_"+k] for r in rows) for k in ("valid", "shape", "exact")),
              "median / p95 ms", round(statistics.median(times), 2), times[math.ceil(.95*len(times))-1])
        for gate in ("valid", "high", "gated"):
            selected = [r for r in rows if r[name+"_"+gate]]
            print(gate, len(selected), "fixed / broken",
                  sum(r[name+"_shape"] and not r["shape"] for r in selected),
                  sum(r["shape"] and not r[name+"_shape"] for r in selected))
    both = [r for r in rows if r["classic_valid"] and r["sla_valid"]]
    agree = [r for r in both if (r["classic_rows"], r["classic_cols"]) == (r["sla_rows"], r["sla_cols"])]
    changed = [r for r in agree if (r["rows"], r["cols"]) != (r["sla_rows"], r["sla_cols"])]
    print("both valid / agree / agree and wrong", len(both), len(agree), sum(1-r["sla_shape"] for r in agree))
    print("agreement changes shape / fixed / broken", len(changed),
          sum(r["sla_shape"] for r in changed), sum(r["shape"] for r in changed))
    for strict in (False, True):
        print("corrected shape" if strict else "different shape", "best possible extra proxy matches",
              sum(best_gain(row, strict) for row in rows))


if __name__ == "__main__":
    data = load()
    report("All", data)
    report("Paper", [r for r in data if r["group"] in ("banks-test", "scans-test", "history-test")])
