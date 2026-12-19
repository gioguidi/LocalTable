"""Compare two archived independent.py runs and print a paired Markdown report."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
from random import Random
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import independent

DRAWS = 10_000
SEED = 220

# Only these two pinned reports in the source manifests share this issuer.
ATT_REPORTS = (
    "https://investors.att.com/~/media/Files/A/ATT-IR-V2/financial-reports/t-2024-12-31-10k-final.pdf",
    "https://archive.org/download/americantelephoneandtelegraphannualreports/att1929.pdf",
)


def read(path):
    return json.loads(path.read_bytes())


def load(group):
    refs, images = read(group / "references.json"), read(group / "images.json")
    if set(refs) != {p.stem for p in (group / "outputs").glob("*.json")}:
        raise ValueError(f"{group}: missing or surplus archived outputs")
    # Reuse the original hash, single-run, and signed position checks.
    scores = independent.score(group)
    if scores != read(group / "scores.json"):
        raise ValueError(f"{group}: scores differ from the archived readings")
    rows = {}
    for name, ref in refs.items():
        record = read(group / "outputs" / (name + ".json"))
        row = Counter(scores["cases"][name])
        if not math.isfinite(row["seconds"]) or row["seconds"] < 0:
            raise ValueError(f"{group}/{name}: invalid recognition time")
        values = record.get("automatic", {}).get("payload", {}).get("values", [])
        # Count extra numeric body cells even when automatic insertion paused.
        numbers = sum(type(v) in (int, float) for r in values[ref["headerRows"]:]
                      for v in r[ref["labelColumns"]:])
        row["extra"] = numbers - row["typed"] - row["wrongAtPosition"]
        row["missed"] = row["text"] + row["missing"]
        row["unmarked"] = row["wrongAtPosition"] - row["wrongAtPositionOrange"]
        row["grid"] = 1 - row["layoutErrors"]
        tables = record.get("result", {}).get("tables", [])
        row["fallback"] = int(any(t.get("fallback") for t in tables))
        rows[name] = row
    return refs, images, rows


def line(*cells):
    print("| " + " | ".join(str(c).replace("|", "\\|") for c in cells) + " |")


def header(names):
    cols = names.split()
    line(*cols)
    line("---", *(["---:"] * (len(cols) - 1)))


def summary(label, pairs, side):
    stats, times = Counter(), []
    for _, _, versions in pairs:
        row = versions[side]
        stats.update(row)
        times.append(row["seconds"])
    times.sort()
    latency = "/".join(f"{v:.3f}" for v in (median(times), times[math.ceil(.95 * len(times)) - 1], times[-1]))
    rate = f"{stats['typed']}/{stats['amounts']}"
    if stats["amounts"]:
        rate += f" ({stats['typed'] / stats['amounts']:.1%})"
    counts = ("wrongAtPosition", "unmarked", "missed", "extra", "typedOrange", "grid",
              "complete", "fullTables", "attempts", "attemptsWithTableErrors")
    line(label, stats["images"], rate, *(stats[k] for k in counts), latency, stats["fallback"], stats["readFailures"])


def cluster(source, file, source_only):
    # AT&T appears under both the issuer's site and a historical archive.
    if source in ATT_REPORTS:
        return ("AT&T", "")
    return (source, "" if source_only else file)


def delta(blocks):
    typed, complete, full, amounts, images = map(sum, zip(*blocks))
    return (100 * typed / amounts if amounts else None, 100 * complete / images, 100 * full / images)


def interval(value, draws):
    if value is None:
        return "n/a"
    if len(draws) < DRAWS:
        return f"{value:+.2f} [n/a]"
    draws.sort()
    lo, hi = (draws[math.ceil(p * len(draws)) - 1] for p in (.025, .975))
    return f"{value:+.2f} [{lo:+.2f}, {hi:+.2f}]"


def paired(label, pairs, source_only=False):
    # Resample whole documents together. Pool counts before dividing so a
    # large document retains its original weight in every paired draw.
    units = defaultdict(Counter)
    new_bad = 0
    for source, file, (a, b) in pairs:
        unit = units[cluster(source, file, source_only)]
        for key in ("typed", "complete", "fullTables"):
            unit[key] += b[key] - a[key]
        unit.update(amounts=a["amounts"], images=1)
        new_bad += b["attemptsWithTableErrors"] > a["attemptsWithTableErrors"]
    blocks = [(u["typed"], u["complete"], u["fullTables"], u["amounts"], u["images"]) for u in units.values()]
    samples = [[], [], []]
    if len(blocks) > 1:
        rng = Random(SEED)
        for _ in range(DRAWS):
            change = delta(rng.choices(blocks, k=len(blocks)))
            for bucket, value in zip(samples, change):
                if value is not None:
                    bucket.append(value)
    line(label, len(blocks), *(interval(d, dist) for d, dist in zip(delta(blocks), samples)), new_bad)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("baseline", type=Path)
    cli.add_argument("results", type=Path)
    cli.add_argument("groups", nargs="+")
    args = cli.parse_args(argv)
    if len(set(args.groups)) != len(args.groups) or any(Path(g).name != g or g in ("", "..") for g in args.groups):
        cli.error("Pass unique group directory names")
    groups, all_pairs, fingerprints = [], [], Counter()
    for group in args.groups:
        refs, images, baseline = load(args.baseline / group)
        refs2, images2, results = load(args.results / group)
        if refs != refs2 or images != images2:
            raise ValueError(f"{group}: references or images differ across runs")
        fingerprints.update(images.values())
        pairs = []
        for name in sorted(refs):
            ref = refs[name]
            source = ref.get("source")
            if not isinstance(source, str) or not source:
                raise ValueError(f"{group}/{name}: missing source for clustering")
            pairs.append((source, str(ref.get("file", "")), (baseline[name], results[name])))
        groups.append((group, pairs))
        all_pairs.extend(pairs)
    groups.append(("Total", all_pairs))

    print("### Automatic number mode\n")
    for side, title in enumerate(("Baseline", "Results")):
        print(f"**{title}**\n")
        header("Group Images Correct Wrong Unmarked Missed Extra Correct-flag Grid Complete Full "
               "Auto Bad-auto p50/p95/max(s) Fallback Failed")
        for label, pairs in groups:
            summary(label, pairs, side)
        print()
    print("### Paired change in percentage points with 95% bootstrap intervals\n")
    header("Group Clusters Correct Complete Full New-bad-auto")
    for label, pairs in groups:
        paired(label, pairs)
    if any(file for _, file, _ in all_pairs):
        paired("Total by source", all_pairs, True)
    print()
    print("Correct and wrong count typed amounts at fixed printed positions, including sign and percent scale. "
          "Missed combines text and blank or absent targets. Extra counts numeric body cells outside amount targets. "
          "Unmarked counts wrong target values without an orange OCR flag. Correct-flag counts correct targets with that flag. "
          "The archive omits separate numeric highlights and table warnings.\n")
    print("Grid counts exact row and column dimensions. Complete also requires every target amount. Full also checks "
          "headers, labels, other cells, and printed dollar signs under the frozen independent scorer. "
          "Auto counts simulated writes. Bad-auto counts writes failing Full. New-bad-auto counts cases failing this "
          "test only in Results. No real workbook is exercised. Fallback counts images with any fallback table. "
          "Failed counts absent results or empty conversions. Latency uses all recorded recognition times, "
          "including failed reads, with the median, nearest-rank 95th percentile, and maximum in seconds.\n")
    print(f"Results minus baseline, paired by identical image. Resampled source documents with replacement "
          f"{DRAWS:,} times (seed {SEED}), preserving every table per document. Correct pools all targets, "
          "Complete and Full pool images. Named files within collections count separately in the primary analysis. "
          "The source-only sensitivity groups collections together. Small samples, related documents, and development "
          "reuse limit inference. Identical results produce zero-width intervals without proving equivalence. "
          "Intervals are unavailable with one cluster or an empty resampled denominator. Zero attempts cannot establish safety.")
    repeats = sum(v - 1 for v in fingerprints.values())
    if repeats:
        print(f"\n**Caution** The pooled set includes {repeats} repeated image hashes.")


if __name__ == "__main__":
    main()
