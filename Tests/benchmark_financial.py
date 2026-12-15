"""Render and score synthetic financial tables with the public benchmark's offline reader."""
import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from random import Random
import statistics
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "PublicFilings")]
from benchmark import check_runtime, read_images
from financial_holdout import holdout_cases

BATCH_SIZE = 50
BATCHES = range(1, 8)

# Vary both the source figures and the rendering. Do not reuse one set of
# amounts across 10 near-duplicate images.
STYLES = [
    ("ArialMT", 20, "grid"), ("TimesNewRomanPSMT", 23, "rules"),
    ("HelveticaNeue", 18, "bands"), ("Georgia", 21, "plain"),
    ("Verdana", 15, "grid"), ("TimesNewRomanPSMT", 16, "bands"),
    ("ArialMT", 17, "jpeg"), ("HelveticaNeue", 16, "tilt"),
    ("TimesNewRomanPSMT", 18, "jpeg"), ("Georgia", 18, "tilt"),
]
FAMILIES = {
    "income": ("Net sales", "Cost of sales", "Gross profit", "Operating expenses", "Operating income"),
    "balance": ("Current assets", "Noncurrent assets", "Total assets", "Total liabilities", "Total equity"),
    "cash": ("Opening balance", "Receipts", "Payments", "Net movement", "Closing balance"),
    "allowance": ("Beginning balance", "Additions", "Bad debt write-offs", "Other adjustments", "Ending balance"),
    "expenses": ("Wages", "Rent", "Freight", "Software", "Travel", "Total"),
    "regional": ("Milano", "Torino", "Bologna", "Napoli", "Genova", "Totale"),
    "yields": ("Treasury", "Municipal", "Corporate", "High yield", "Floating rate"),
    "production": ("Units produced", "Units sold", "Unit price", "Unit cost", "Unit margin"),
    "equity": ("Net income", "Shares outstanding", "Earnings per share", "Dividend per share"),
    "rounded": ("Retail", "Wholesale", "Services", "Licensing", "Total revenue"),
    "returns": ("Equities", "Real estate", "Bonds", "Commodities", "Cash"),
    "leases": ("Buildings", "Equipment", "Vehicles", "Total payments", "Interest", "Present value"),
}


def column(family, rng):
    """Integer inputs in whole units, cents, or scaled percent units, before formatting."""
    a, b, c, d, e = (rng.randint(1200, 48000) for _ in range(5))
    if family == "income":
        return [a+b+c, b, a+c, d, a+c-d], ["whole"] * 5
    if family == "balance":
        return [a+b, c, a+b+c, a+c, b], ["whole"] * 5
    if family == "cash":
        return [a+c, b, -c, b-c, a+b], ["dollar"] * 5
    if family == "allowance":
        delta = rng.randint(-50, 50)
        return [a+c, b, -c, delta, a+b+delta], ["tenth"] * 5
    if family in ("expenses", "regional"):
        parts = [a * 23, b * 5, c, d * 7, e * 2]
        return [*parts, sum(parts)], ["euro" if family == "regional" else "dollar"] * 6
    if family == "yields":
        return [rng.randint(50, 9500) for _ in range(5)], ["yield"] * 5
    if family == "production":
        return [a+b, a, c+d, d, c], ["whole"] * 2 + ["dollar"] * 3
    if family == "equity":
        return [a+b, a, round(100 * (a+b) / a), rng.randint(0, 90)], ["whole"] * 2 + ["dollar"] * 2
    if family == "rounded":
        # All figures are independently rounded from thousands to millions.
        parts = [a*1000+400, b*1000+350, c*1000+100, d*1000+50]
        return [round(x/1000) for x in (*parts, sum(parts))], ["whole"] * 5
    if family == "returns":
        return [rng.randint(-1200, 1800) for _ in range(4)] + [0], ["percent"] * 5
    if family == "leases":
        total = a + b + c
        interest = -total // 8
        return [a, b, c, total, interest, total + interest], ["whole"] * 6
    raise ValueError(family)


def figure(value, fmt):
    digits = {"whole": 0, "tenth": 1, "yield": 3}.get(fmt, 2)
    percent = fmt in ("yield", "percent")
    target = Decimal(value).scaleb(-digits)
    text = format(abs(target), f",.{digits}f")
    if fmt == "euro":
        text = "€" + text.translate(str.maketrans(".,", ",."))
    elif fmt == "dollar":
        text = "$" + text
    elif percent:
        text += "%"
        target /= 100
    if value < 0:
        text = "-" + text if percent else "(" + text + ")"
    return text, str(target)


def cases():
    for style, (font, size, effect) in enumerate(STYLES):
        for index, (family, labels) in enumerate(FAMILIES.items()):
            name = f"{style:02}-{family}"
            rng = Random(name)
            years = [str(2025-i) for i in range(2 + (style + index) % 3)]
            if style % 2:
                years.reverse()
            heading = {"regional": "Sede", "rounded": "In millions"}.get(family, family.title())
            cells = [[heading, *years], *[[label] for label in labels]]
            targets = [[] for _ in labels]
            periods = {year: column(family, rng) for year in years}
            if family in ("cash", "allowance"):
                # Carry balances across years, regardless of the displayed order.
                balance = sum(-values[2] for values, _ in periods.values())
                for year in sorted(years):
                    values, _ = periods[year]
                    change = values[-1] - values[0]
                    values[0] = balance
                    balance += change
                    values[-1] = balance
            for values, formats in periods.values():
                for row, amounts, value, fmt in zip(cells[1:], targets, values, formats, strict=True):
                    text, target = figure(value, fmt)
                    row.append(text)
                    amounts.append(target)
            yield name, dict(cells=cells, targets=targets, font=font, size=size, effect=effect)


def render(work, fixtures):
    images = work / "images"
    images.mkdir(parents=True, exist_ok=True)
    subprocess.run(["xcrun", "swift", HERE / "render_financial.swift", images],
                   input=json.dumps(fixtures).encode(), check=True, timeout=90)
    hashes = {name + ".png": hashlib.sha256((images / (name + ".png")).read_bytes()).hexdigest()
              for name in fixtures}
    if len(set(hashes.values())) != len(hashes):
        raise ValueError("Duplicate synthetic images")
    (work / "images.json").write_text(json.dumps(hashes, indent=2) + "\n")
    (work / "references.json").write_text(json.dumps(fixtures, indent=2) + "\n")
    return hashes


def at(grid, r, c):
    if r < len(grid) and c < len(grid[r]):
        return grid[r][c]


def evaluate(case, record):
    """Use printed coordinates even on shifted layouts. Never search for a matching number."""
    expected = case["cells"]
    tables = record["result"].get("tables", [])
    run = record["automatic"] if tables else {}
    payload = run["payload"] if tables else {"values": [], "percent": []}
    values, percent = payload["values"], payload["percent"]
    if [len(row) for row in values] != [len(row) for row in percent]:
        raise ValueError("Numbers and percent flags have different dimensions")
    flags = {tuple(p) for p in run["orange"]} if tables else set()
    if len(flags) != len(run.get("orange", [])) or any(
            type(r) is not int or type(c) is not int or not 0 <= r < len(values) or not 0 <= c < len(values[r])
            for r, c in flags):
        raise ValueError("Invalid or duplicate preview coordinates")
    shape_ok = len(tables) == 1 and [len(row) for row in values] == [len(row) for row in expected]
    stats = Counter(images=1, readFailures=int(not tables), layoutErrors=int(not shape_ok),
                    fallbackImages=int(any(t.get("fallback") for t in tables)),
                    attempts=run["writes"] if tables else 0, orange=len(flags),
                    typed=0, wrongNumber=0, text=0, missing=0, typedOrange=0, otherOrange=0,
                    blanks=0, blankErrors=0, correctLabelOrange=0)
    for r, row in enumerate(expected):
        for c, text in enumerate(row):
            value = at(values, r, c)
            if not r or not c:
                # Exact header and label checks are separate from amount accuracy.
                # A numeric year can display identically to its printed heading.
                mismatch = str(value) != text or at(percent, r, c) is not False
                stats["headers" if not r else "rowLabels"] += 1
                stats["headerErrors" if not r else "rowLabelErrors"] += mismatch
                stats["labelErrors"] += mismatch
                stats["correctLabelOrange"] += not mismatch and (r, c) in flags
                continue
            if case["targets"][r-1][c-1] is None:
                stats["blanks"] += 1
                stats["blankErrors"] += value != "" or at(percent, r, c) is not False
                continue
            stats["amounts"] += 1
            if value in (None, ""):
                key = "missing"
            elif isinstance(value, str):
                key = "text"
            elif (type(value) in (float, int) and Decimal(str(value)) == Decimal(case["targets"][r-1][c-1])
                  and at(percent, r, c) is text.endswith(("%", "%)"))):
                key = "typed"
            else:
                key = "wrongNumber"
            stats[key] += 1
            if (r, c) in flags:
                stats["typedOrange" if key == "typed" else "otherOrange"] += 1
    stats["complete"] = int(stats["typed"] == stats["amounts"] and shape_ok)
    stats["attemptsWithMisses"] = stats["attempts"] if not stats["complete"] else 0
    stats["attemptsWithLabelErrors"] = stats["attempts"] if stats["labelErrors"] else 0
    stats["attemptsWithWrongNumber"] = stats["attempts"] if stats["wrongNumber"] else 0
    stats["allCorrect"] = int(stats["complete"] and not stats["labelErrors"] and not stats["blankErrors"])
    # Count each attempt once, even when several cells or categories are wrong.
    stats["unsafeAttempts"] = stats["attempts"] if not stats["allCorrect"] else 0
    return stats


def read_scores(work, fixtures, hashes):
    runs, scores = set(), {}
    for name, case in fixtures.items():
        record = json.loads((work / "outputs" / (name + ".json")).read_text())
        runs.add(record["run"])
        if record["image"] != name + ".png" or record["sha256"] != hashes[name + ".png"] or len(runs) > 1:
            raise ValueError("Mixed benchmark runs or changed input images")
        scores[name] = dict(evaluate(case, record), readSeconds=record["readSeconds"])
    return scores, runs.pop()


def report_scores(work, scores):
    summary = Counter()
    times = []
    for counts in scores.values():
        times.append(counts["readSeconds"])
        summary.update({key: value for key, value in counts.items() if key != "readSeconds"})
    report = dict(summary=dict(summary, medianSeconds=statistics.median(times), maxSeconds=max(times)), cases=scores)
    (work / "scores.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report["summary"], indent=2))


def score(work, fixtures, hashes):
    scores, run = read_scores(work, fixtures, hashes)
    report_scores(work, scores)
    return run


def batch_cases(dataset, batch):
    if len(dataset) != len(BATCHES) * BATCH_SIZE or batch not in BATCHES:
        raise ValueError("Expected seven holdout batches of fifty")
    return dict(dataset[(batch-1)*BATCH_SIZE:batch*BATCH_SIZE])


def reader_digest(root):
    """Bind concurrent batches to the same OCR runtime, pane, and replay host."""
    sources = [root / "bin/LocalTableOCR", root / "public/taskpane.html",
               *sorted(root.glob("*.py")), *sorted(root.glob("public/*.js")),
               HERE.parent / "Pane/test_pane.js", HERE / "PublicFilings/replay.cjs",
               HERE / "PublicFilings/benchmark.py", HERE / "render_financial.swift"]
    for path in (root / "release-manifest.json", root / "third-vendor/.ready"):
        if path.is_file():
            sources.append(path)
    digest = hashlib.sha256()
    for path in sources:
        digest.update(path.name.encode())
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def combine(work, dataset):
    """Rescore source records, never sum stale summaries or average batch medians."""
    scores, readers, runs, digests = {}, set(), set(), set()
    for batch in BATCHES:
        folder = work / f"batch-{batch:02}"
        fixtures = batch_cases(dataset, batch)
        metadata = json.loads((folder / "batch.json").read_text())
        readers.add(metadata["reader"])
        if len(readers) != 1 or fixtures != json.loads((folder / "references.json").read_text()):
            raise ValueError("Holdout references or reader changed between batches")
        hashes = {name + ".png": hashlib.sha256((folder / "images" / (name + ".png")).read_bytes()).hexdigest()
                  for name in fixtures}
        if hashes != json.loads((folder / "images.json").read_text()):
            raise ValueError("Changed holdout image")
        records, run = read_scores(folder, fixtures, hashes)
        if not run or run != metadata["run"] or run in runs:
            raise ValueError("Stale or repeated holdout run")
        runs.add(run)
        digests.update(hashes.values())
        scores.update(records)
    if len(scores) != len(dataset) or len(digests) != len(dataset):
        raise ValueError("Duplicate or incomplete holdout images")
    report_scores(work, scores)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parent / "dist/pane/stage")
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--limit", type=int, help="Only render and evaluate the first N images for a smoke test")
    parser.add_argument("--render-only", action="store_true", help="Create images and references without OCR")
    parser.add_argument("--holdout", action="store_true", help="Use the 350-image international holdout")
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--batch", type=int, choices=BATCHES, help="One holdout batch of 50 under --work")
    options.add_argument("--combine", action="store_true", help="Check and rescore all seven holdout batches")
    args = parser.parse_args()
    if (args.batch or args.combine) and (not args.holdout or args.limit is not None or args.render_only):
        parser.error("--batch and --combine require --holdout without --limit or --render-only")
    dataset = list(holdout_cases() if args.holdout else cases())
    if args.combine:
        combine(args.work, dataset)
        return
    if args.limit is not None and not 1 <= args.limit <= len(dataset):
        parser.error(f"Choose a limit between 1 and {len(dataset)}")
    fixtures = batch_cases(dataset, args.batch) if args.batch else dict(dataset[:args.limit])
    if args.render_only:
        render(args.work, fixtures)
        return
    root = args.root.expanduser().resolve()
    if not (root / "bin/LocalTableOCR").is_file() or not (root / "server.py").is_file():
        parser.error("Choose a staged or installed LocalTable runtime with --root.")
    sys.path.insert(0, str(root))
    check_runtime(root)
    work = args.work / f"batch-{args.batch:02}" if args.batch else args.work
    if args.batch:
        (work / "batch.json").unlink(missing_ok=True)
        reader = reader_digest(root)
    hashes = render(work, fixtures)
    read_images(root, work, hashes)
    run = score(work, fixtures, hashes)
    if args.batch:
        if reader != reader_digest(root):
            sys.exit("Reader changed during the batch. Rerun with the same build.")
        (work / "batch.json").write_text(json.dumps(dict(reader=reader, run=run)) + "\n")


if __name__ == "__main__":
    main()
