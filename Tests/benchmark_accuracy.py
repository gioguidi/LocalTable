"""Measure local OCR and automatic Excel conversion using synthetic screenshots only.

Run with /usr/bin/python3 -I -B Tests/benchmark_accuracy.py [dist/pane/stage] [--details].
No network, clipboard access, live workbook, or persisted images. Times exclude resizing
the stress fixtures. Each case runs once, including the first call with no warm-up.
"""
import argparse
from collections import Counter
from decimal import Decimal
import io
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS.parent / "Pane"))
import verify_readers as vr

NORMAL = vr.NAMES + ("budget", "invoices", "financing", "spreads", "trains")
SMALL = ("budget", "invoices", "financing", "spreads", "pnl", "fx", "fund", "cash")
PARENS = str.maketrans("（）", "()")


def reference(name, row, col, text):
    """Independent reference from the printed data and known source convention."""
    if (row == 0 or name == "trains" or (name == "invoices" and col == 0)
            or (name == "sparse" and col == 1) or (name == "it-grid" and row == 6)
            or not vr.NUMBER.fullmatch(text) or text.endswith(("x", "X", "×"))):
        return None
    number = text.replace("CHF ", "").strip("()$€%")
    if name in ("it-grid", "invoices"):
        number = number.replace(".", "").replace(",", ".")
    else:
        number = number.replace(",", "")
    value = Decimal(number)
    if text.startswith("("):
        value = -value
    return value / 100 if "%" in text else value


def select(table):
    """Mirror the pane's eligibility checks without passing expected strings to OCR."""
    cells = [row[:] for row in table.get("cells", [])]
    masks = set(table.get("redacted", []))
    for r, row in enumerate(cells):
        for c, first in enumerate(row):
            key = f"{r}:{c}"
            second = vr.cell_at(table.get("checks"), r, c)
            decision = table.get("decisions", {}).get(key)
            if key in masks:
                row[c] = ""
            elif second is not None and first != second and vr.valid_decision(decision, first, second):
                row[c] = decision["value"]
    return cells


def at(grid, r, c):
    if isinstance(grid, list) and r < len(grid) and isinstance(grid[r], list) and c < len(grid[r]):
        return grid[r][c]
    return None


def compare(name, expected, result, cells, payload, details):
    counts = vr.score(expected, result)
    tables = result.get("tables", [])
    counts["fallback"] = int(any(t.get("fallback") for t in tables))
    counts["converted"] = int(vr.shape(payload.get("values")) == vr.shape(expected)
                              and vr.shape(payload.get("percent")) == vr.shape(expected))
    for r, row in enumerate(expected):
        for c, printed in enumerate(row):
            chosen = at(cells, r, c)
            if vr.NUMBER.fullmatch(printed) and isinstance(chosen, str):
                counts["normalized"] += chosen.translate(PARENS) == printed
            target = reference(name, r, c, printed)
            actual = at(payload.get("values"), r, c)
            issue = ""
            if target is not None:
                counts["financial"] += 1
                if actual is None or actual == "":
                    issue = "missing"
                elif isinstance(actual, str):
                    issue = "text"
                elif type(actual) not in (int, float) or Decimal(str(actual)) != target:
                    issue = "wrong"
                elif at(payload.get("percent"), r, c) is not ("%" in printed):
                    issue = "format"
                counts[issue or "typed"] += 1
            if details and (printed != chosen or issue):
                message = f"  R{r+1}C{c+1} expected {printed!r}, selected {chosen!r}"
                if issue:
                    message += f", Excel {issue} {actual!r} (expected {target})"
                print(message)
    return counts


def report(name, t, read, total):
    print(f"{name:12} read {read:.2f}s incl. convert {total:.2f}s"
          f" | grid {t['layout']}/{t['tables']} checked {t['checked']}/{t['cells']} fallback {t['fallback']}"
          f" | exact {t['auto']}/{t['cells']} numeric {t['numbers']-t['numeric_errors']}/{t['numbers']}"
          f" normalized {t['normalized']}/{t['numbers']}"
          f" | typed {t['typed']}/{t['financial']} text {t['text']} wrong {t['wrong']}"
          f" missing {t['missing']} format {t['format']}", flush=True)


def benchmark(root, group, details):
    import server
    from PIL import Image

    totals = Counter()
    read_times, total_times = [], []
    for name in NORMAL if group == "normal" else SMALL:
        folder = "ReaderFixtures" if name in vr.NAMES else "AutomaticFixtures"
        path = TESTS / folder / (name + ".png")
        source = path.read_bytes()
        if group == "small":
            with Image.open(io.BytesIO(source)) as original:
                size = tuple(round(d * .60) for d in original.size)
                buffer = io.BytesIO()
                original.resize(size, Image.Resampling.LANCZOS).save(buffer, "PNG")
                source = buffer.getvalue()
        if details:
            print(group, name, flush=True)
        result, cells, payload = {}, [], {}
        start = time.monotonic()
        try:
            result = server.execute(root, "read", source, 5)
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            print(name, "read failed", type(exc).__name__)
        read = time.monotonic() - start
        tables = result.get("tables", [])
        if len(tables) == 1:
            cells = select(tables[0])
            body = json.dumps({"cells": cells, "numbers": "automatic"}).encode()
            try:
                payload = server.execute(root, "convert", body, 5)
            except (OSError, subprocess.SubprocessError, ValueError) as exc:
                print(name, "conversion failed", type(exc).__name__)
        total = time.monotonic() - start
        expected = json.loads(path.with_suffix(".json").read_bytes())["cells"]
        counts = compare(name, expected, result, cells, payload, details)
        totals.update(counts)
        read_times.append(read)
        total_times.append(total)
        report(name, counts, read, total)
    report(group + " median", totals, statistics.median(read_times), statistics.median(total_times))
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?",
                        default=Path.home() / "Library/Application Support/LocalTable")
    parser.add_argument("--group", choices=["normal", "small", "all"], default="all")
    parser.add_argument("--details", action="store_true", help="Show each OCR or conversion mismatch")
    args = parser.parse_args()
    root = args.root.expanduser().resolve()
    for file in ("server.py", "second_reader.py", "bin/LocalTableOCR", "ocr-vendor/eng.traineddata"):
        if not (root / file).is_file():
            parser.error(f"Missing {file} in helper directory")
    sys.path[:0] = [str(root), str(root / "ocr-vendor")]
    print("OCR compares printed strings. Normalized changes only full-width parentheses.")
    print("Typed counts financial values and percent flags, excluding headers, IDs, multiples and the timetable.")
    print("Group rows show median seconds and aggregate counts. No Excel write is performed.")
    failed = False
    for group in ("normal", "small") if args.group == "all" else (args.group,):
        counts = benchmark(root, group, args.details)
        if (counts["layout_errors"] or counts["invalid_decisions"] or counts["missing_decisions"]
                or counts["checked"] != counts["cells"] or counts["converted"] != counts["tables"]):
            print(group, "had incomplete readings, invalid decisions, or unscored layouts. Denominators include every source cell.")
            failed = True
    sys.exit(int(failed))
