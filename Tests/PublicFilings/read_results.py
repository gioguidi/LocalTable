"""Reproduce the two public image comparisons from a primary CSV and its siblings."""
import argparse
from collections import Counter, defaultdict
import csv
import math
from pathlib import Path
from random import Random
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare

PAPER = {"scans-test", "banks-test", "history-test"}


def rows(path):
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError(f"{path}: missing or duplicate header")
        for row in reader:
            if None in row or not all(row.values()):
                raise ValueError(f"{path}:{reader.line_num}: incomplete row")
            yield row


def counts(r, context):
    fields = "amounts placed markedCorrect unmarkedWrong unmarkedExtra extra allAmountsAndDimensions"
    s = Counter({k: int(r[k]) for k in fields.split()})
    s.update(images=1, correct=int(context["correct"]), covered=int(context["covered"]))
    s["strict"] = int(s["allAmountsAndDimensions"] and not s["extra"])
    s["unmarked"] = s["unmarkedWrong"] + s["unmarkedExtra"]
    if (min(s.values()) < 0 or s["allAmountsAndDimensions"] != int(r["exactDimensions"] == "1" and s["placed"] == s["amounts"])
            or not s["markedCorrect"] <= s["placed"] <= s["amounts"]
            or not s["correct"] <= s["covered"] <= s["amounts"]
            or s["unmarkedExtra"] > s["extra"] or s["unmarkedWrong"] > s["amounts"] - s["placed"]
            or int(r.get("strictComplete", s["strict"])) != s["strict"]
            or any(int(context[k]) != s[k] for k in ("unmarkedWrong", "unmarkedExtra", "unmarked"))):
        raise ValueError(f"{r['case']}: inconsistent counts")
    seconds = float(r["seconds"])
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError(f"{r['case']}: invalid time")
    return s, seconds


def load(path):
    context, cases = {}, {}
    for c in rows(path.with_stem(path.stem + "-context")):
        key = c["pass"], c["case"], c["build"]
        if key in context:
            raise ValueError(f"Duplicate context row {key}")
        context[key] = c
    builds = set()
    for run, source in [("primary", path), ("repeat", path.with_stem(path.stem + "-repeat"))]:
        for r in rows(source):
            name, build = r["case"], r["build"]
            builds.add(build)
            key = run, name, build
            c = context.pop(key, None)
            meta = r["group"], r["cluster"], r["amounts"]
            case, values = cases.setdefault(name, (meta, {}))
            if not c or case != meta or any(c[k] != r[k] for k in ("group", "cluster", "amounts")):
                raise ValueError(f"Duplicate or mismatched row {key}")
            values[run, build] = counts(r, c)
    if context or len(builds) != 2 or any(len(values) != 4 for _, values in cases.values()):
        raise ValueError("Expected identical cases for two builds and both passes")
    return sorted(builds, key=lambda v: tuple(map(int, v.removeprefix("v").split(".")))), cases


def interval(blocks, field):
    # Pool paired counts in each source draw before dividing by its target count.
    pairs = [(s[field], s["amounts"]) for s in blocks.values()]

    def change(sample):
        gain, n = map(sum, zip(*sample))
        return 100 * gain / n if n else None

    if not pairs:
        return "n/a"
    rng = Random(compare.SEED)
    draws = [change(rng.choices(pairs, k=len(pairs))) for _ in range(compare.DRAWS)] if len(pairs) > 1 else []
    return compare.interval(change(pairs), [x for x in draws if x is not None])


def rate(n, d):
    return f"{n}/{d} ({n/d:.1%})" if d else "n/a"


def report(path):
    builds, cases = load(path)
    print(f"Paired change in percentage points, {builds[1]} minus {builds[0]}."
          f" 95% intervals from {compare.DRAWS:,} source draws, seed {compare.SEED}.")
    for run in ("primary", "repeat"):
        blocks, paper = defaultdict(Counter), defaultdict(Counter)
        print(run)
        for build, sign in zip(builds, (-1, 1)):
            total, scans, times = Counter(), Counter(), []
            for (group, cluster, _), values in cases.values():
                s, seconds = values[run, build]
                total.update(s)
                times.append(seconds)
                delta = dict(placed=sign*s["placed"], correct=sign*s["correct"],
                             amounts=s["amounts"] if sign == 1 else 0)
                blocks[cluster].update(delta)
                if group in PAPER:
                    scans.update(s)
                    paper[cluster].update(delta)
            times.sort()
            n, errors = total["amounts"], total["unmarked"]
            print(build, "context", rate(total["correct"], n), "covered", rate(total["covered"], n),
                  "placed", rate(total["placed"], n), "paper", rate(scans["placed"], scans["amounts"]))
            print("  strict tables", rate(total["strict"], total["images"]),
                  "correct flagged", rate(total["markedCorrect"], total["placed"]),
                  "unmarked including extras", errors, f"({1000*errors/n:.1f} per 1,000)" if n else "n/a")
            print(f"  seconds median/p95/max {median(times):.3f}/{times[math.ceil(.95*len(times))-1]:.3f}/{times[-1]:.3f}")
        print("  context", interval(blocks, "correct"), "placed", interval(blocks, "placed"),
              "paper", interval(paper, "placed"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("primary", type=Path)
    try:
        report(cli.parse_args().primary)
    except (OSError, KeyError, ValueError, csv.Error) as error:
        cli.error(str(error))
