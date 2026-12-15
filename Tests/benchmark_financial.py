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
sys.path.insert(0, str(HERE / "PublicFilings"))
from benchmark import check_runtime, read_images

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
    shape_ok = len(tables) == 1 and [len(row) for row in values] == [len(row) for row in expected]
    stats = Counter(images=1, readFailures=int(not tables), layoutErrors=int(not shape_ok),
                    fallbackImages=int(any(t.get("fallback") for t in tables)),
                    attempts=run["writes"] if tables else 0, orange=len(flags),
                    typed=0, wrongNumber=0, text=0, missing=0, typedOrange=0, otherOrange=0)
    for r, row in enumerate(expected):
        for c, text in enumerate(row):
            value = at(values, r, c)
            if not r or not c:
                stats["labelErrors"] += str(value) != text
                continue
            stats["amounts"] += 1
            if value in (None, ""):
                key = "missing"
            elif isinstance(value, str):
                key = "text"
            elif (type(value) in (float, int) and Decimal(str(value)) == Decimal(case["targets"][r-1][c-1])
                  and at(percent, r, c) is text.endswith("%")):
                key = "typed"
            else:
                key = "wrongNumber"
            stats[key] += 1
            if (r, c) in flags:
                stats["typedOrange" if key == "typed" else "otherOrange"] += 1
    stats["complete"] = int(stats["typed"] == stats["amounts"] and shape_ok)
    stats["attemptsWithMisses"] = stats["attempts"] if not stats["complete"] else 0
    stats["attemptsWithLabelErrors"] = stats["attempts"] if stats["labelErrors"] else 0
    return stats


def score(work, fixtures, hashes):
    summary = Counter()
    times, runs, scores = [], set(), {}
    for name, case in fixtures.items():
        record = json.loads((work / "outputs" / (name + ".json")).read_text())
        runs.add(record["run"])
        if record["image"] != name + ".png" or record["sha256"] != hashes[name + ".png"] or len(runs) > 1:
            raise ValueError("Mixed benchmark runs or changed input images")
        counts = evaluate(case, record)
        summary.update(counts)
        times.append(record["readSeconds"])
        scores[name] = dict(counts, readSeconds=times[-1])
    report = dict(summary=dict(summary, medianSeconds=statistics.median(times), maxSeconds=max(times)), cases=scores)
    (work / "scores.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report["summary"], indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parent / "dist/pane/stage")
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--limit", type=int, help="Only render and evaluate the first N images for a smoke test")
    parser.add_argument("--render-only", action="store_true", help="Create images and references without OCR")
    args = parser.parse_args()
    dataset = list(cases())
    if args.limit is not None and not 1 <= args.limit <= len(dataset):
        parser.error(f"Choose a limit between 1 and {len(dataset)}")
    fixtures = dict(dataset[:args.limit])
    if args.render_only:
        render(args.work, fixtures)
        return
    root = args.root.expanduser().resolve()
    if not (root / "bin/LocalTableOCR").is_file() or not (root / "server.py").is_file():
        parser.error("Choose a staged or installed LocalTable runtime with --root.")
    sys.path.insert(0, str(root))
    check_runtime(root)
    hashes = render(args.work, fixtures)
    read_images(root, args.work, hashes)
    score(args.work, fixtures, hashes)


if __name__ == "__main__":
    main()
