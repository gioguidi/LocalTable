"""Score typed financial amounts at reviewed grid coordinates, independently of OCR."""
import argparse
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import re
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
MODES = ("automatic", "us")
FIELDS = ("amounts", "typed", "rightText", "wrongNumber", "otherText", "missing",
          "complete", "attempts", "attemptsWithMisses", "readFailures", "fallbackImages")
REVIEW_FIELDS = ("orange", "typedOrange", "otherOrange")


def matches_text(value, expected):
    value = unicodedata.normalize("NFKC", value).strip().replace("−", "-")
    if value.startswith("(") and value.endswith(")"):
        value = "-" + value[1:-1].strip()
    value = re.sub(r"^([-+]?)\$\s*", r"\1", value)
    if value.endswith("$"):
        value = value[:-1].strip()
    return bool(re.fullmatch(r"[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?", value)
                and Decimal(value.replace(",", "")) == Decimal(str(expected)))


def validate_axis(axis, size, limit):
    present = [i for i in axis if i is not None]
    if (len(axis) != size or any(type(i) is not int or not 1 <= i <= limit for i in present)
            or present != sorted(set(present))):
        raise ValueError(f"Invalid coordinates {axis} for {size} entries in a grid axis of {limit}")


def classify(value, percent, expected):
    if type(value) in (float, int):
        return "typed" if value == expected and percent is False else "wrongNumber"
    if value in ("", None):
        return "missing"
    return "rightText" if matches_text(value, expected) else "otherText"


def evaluate(case, mapping, record, mode):
    stats = Counter()
    rows, cols = mapping["rows"], mapping["columns"]
    amounts = case["amounts"]
    stats["amounts"] = sum(v is not None for row in amounts for v in row)
    if not record["result"].get("tables"):
        stats["readFailures"] = 1
        stats["missing"] = stats["amounts"]
        return stats
    stats["fallbackImages"] = int(any(t.get("fallback") for t in record["result"]["tables"]))
    run = record[mode]
    stats["attempts"] = run["writes"]
    cells = run["request"]["cells"]
    values, percent = run["payload"]["values"], run["payload"]["percent"]
    height, width = len(cells), len(cells[0])
    blocks = [[len(t["cells"]), len(t["cells"][0])] for t in record["result"]["tables"]]
    if mapping["shape"] != [height, width] or mapping["blocks"] != blocks:
        raise ValueError(f"New layout, shape {[height, width]}, blocks {blocks}. Review the map.")
    if any(len(grid) != height or any(len(row) != width for row in grid)
           for grid in (cells, values, percent)):
        raise ValueError("The input grid and typed output shapes disagree.")
    validate_axis(rows, len(amounts), height)
    validate_axis(cols, len(case["columns"]), width)
    flagged = set()
    if "orange" in run:
        points = run["orange"]
        if not isinstance(points, list):
            raise ValueError("Invalid preview warnings")
        for p in points:
            if (not isinstance(p, list) or len(p)!=2 or
                    any(type(i) is not int or i<0 for i in p) or p[0]>=height or p[1]>=width
                    or tuple(p) in flagged):
                raise ValueError("Invalid or repeated preview coordinate")
            flagged.add(tuple(p))
        stats["orange"] = len(flagged)
    for row, targets in zip(rows, amounts, strict=True):
        for col, target in zip(cols, targets, strict=True):
            if target is None:
                continue  # A printed dash is outside the numeric denominator.
            if row is None or col is None:
                stats["missing"] += 1
            else:
                kind = classify(values[row-1][col-1], percent[row-1][col-1], target)
                stats[kind] += 1
                if (row-1, col-1) in flagged:
                    stats["typedOrange" if kind == "typed" else "otherOrange"] += 1
    stats["complete"] = int(stats["typed"] == stats["amounts"])
    stats["attemptsWithMisses"] = stats["attempts"] if not stats["complete"] else 0
    return stats


def score(work, layout=None, *, holdout=False, issuers=False, check_table=None):
    if holdout and issuers:
        raise ValueError("Choose one of --holdout or --issuers.")
    fixtures = HERE / ("holdout" if holdout else "issuers" if issuers else "")
    maps = json.loads((layout or fixtures / "layout.json").read_text())
    cases = json.loads((fixtures / "cases.json").read_text())
    hashes = json.loads((work / "images.json").read_text())
    expected = {name + ".png" for name in cases}
    expected.update(f"low-{name}.png" for name, case in cases.items() if "rect" in case)
    if set(hashes) != expected:
        raise ValueError("Use the same --work and dataset (--holdout, --issuers, or neither) as prepare.py.")
    results, failures, runs = {}, [], set()
    for name, case in cases.items():
        variants = [(name, "scan")] if "crop" in case else [(name, "150dpi"), ("low-" + name, "85dpi")]
        for slug, group in variants:
            try:
                record = json.loads((work / "outputs" / (slug + ".json")).read_text())
                if record["image"] != slug + ".png":
                    raise ValueError("Unexpected image name")
                runs.add(record.get("run"))  # 1.5.0 records predate run IDs and input digests.
                if record.get("run") and record["sha256"] != hashes[record["image"]]:
                    raise ValueError("Images have changed. Rerun benchmark.py.")
                if record["result"].get("tables"):
                    if record["automatic"]["request"]["cells"] != record["us"]["request"]["cells"]:
                        raise ValueError("Modes received different input cells")
                results[slug] = {"group": group, "readSeconds": record["readSeconds"]}
                for mode in MODES:
                    stats = evaluate(case, maps[slug], record, mode)
                    # Prior runs did not record preview flags. Missing data
                    # must not be reported as a run with zero warnings.
                    fields = FIELDS + REVIEW_FIELDS if "orange" in stats else FIELDS
                    results[slug][mode] = {key: stats[key] for key in fields}
                    if check_table:
                        results[slug][mode].update(check_table(name, case, maps[slug], record, mode, stats))
            except (ValueError, OSError, KeyError, TypeError, IndexError) as error:
                failures.append(f"{slug} {error}")
    if len(runs) > 1:
        failures.append("Mixed benchmark runs. Rerun benchmark.py to completion.")
    if failures:
        raise ValueError("\n".join(failures))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    sets = parser.add_mutually_exclusive_group()
    sets.add_argument("--holdout", action="store_true", help="Score only the seven holdout images")
    sets.add_argument("--issuers", action="store_true", help="Use only the Amazon and Microsoft excerpts")
    parser.add_argument("--layout", type=Path, help="Override the selected set's default layout")
    parser.add_argument("--json", type=Path, help="Optional per-image scores file")
    args = parser.parse_args()
    try:
        results = score(args.work, args.layout, holdout=args.holdout, issuers=args.issuers)
    except (OSError, ValueError) as error:
        sys.exit(f"{error}\nNo aggregate scores. Compare affected images with the outputs before remapping.")
    measured = all("orange" in v[m] for v in results.values() for m in MODES)
    fields = FIELDS + REVIEW_FIELDS if measured else FIELDS
    print("group mode images", *fields)
    for group in ("150dpi", "85dpi", "scan"):
        for mode in MODES:
            subset = [v[mode] for v in results.values() if v["group"] == group]
            print(group, mode, len(subset), *(sum(s[k] for s in subset) for k in fields))
    if args.json:
        args.json.write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
