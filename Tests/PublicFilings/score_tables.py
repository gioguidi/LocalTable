"""Check public filing headers, labels, currency, and placement alongside the numeric score."""
import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import HERE, MODES, score

CATEGORIES = ("year", "date", "period", "unit", "section", "label", "note", "dash", "currency", "layout")
FIELDS = ("complete", "fullTables", "attempts", "attemptsWithMisses", "attemptsWithTableErrors",
          "readFailures") + tuple(key + "Errors" for key in CATEGORIES)
PUNCTUATION = str.maketrans("’‘−–—‑‐", "''-----")


def normalized(value):
    text = unicodedata.normalize("NFKC", str(value)).translate(PUNCTUATION).casefold()
    return " ".join(text.split())


def label_text(text, ref):
    text = re.sub(r" *- *", "-", normalized(text))
    if ref.get("dotLeaders"):
        text = text.rstrip(". ")
    return text


def check_table(ref, case, mapping, record, mode, numeric):
    """Count each distinct mismatch. A failed read always fails the whole-table check."""
    problems = {key: [] for key in CATEGORIES}
    rows, cols = mapping["rows"], mapping["columns"]
    if len(ref["labels"]) != len(rows) or len(ref.get("notes", rows)) != len(rows):
        raise ValueError("Each reference label and note must correspond to one source amount row")
    if not record["result"].get("tables"):
        problems["layout"].append("no table")
    elif None in rows or None in cols:
        problems["layout"].append("missing source row or column")
    else:
        run = record[mode]
        check_grid(ref, case, rows, cols, run["payload"], run["request"]["cells"], problems)
    full = int(numeric["complete"] and not any(problems.values()))
    return {"fullTables": full, "attemptsWithTableErrors": (1 - full) * numeric["attempts"],
            **{name + "Errors": len(items) for name, items in problems.items()},
            "problems": {name: items for name, items in problems.items() if items}}


def check_grid(ref, case, rows, cols, payload, raw, problems):
    # Coordinates throughout are one-based, matching the reviewed numeric maps.
    # Consume only the expected cells, so duplicates and other stray text cannot pass.
    remaining = {(r, c): normalized(value)
                 for r, row in enumerate(payload["values"], 1)
                 for c, value in enumerate(row, 1) if value is not None and normalized(value)}
    first = rows[0]
    year_row = None
    if ref.get("yearsVisible", True):
        year_row = next((r for (r, c), text in remaining.items()
                         if r < first and re.search(r"\b(?:19|20)[0-9]{2}\b", text)), None)
        for c, expected in zip(cols, case["columns"], strict=True):
            if (not year_row or remaining.pop((year_row, c), "") != str(expected)
                    or payload["percent"][year_row-1][c-1] is not False):
                problems["year"].append(f"{expected} in column {c}")
    if "dates" in ref:
        for c, date in zip(cols, ref["dates"], strict=True):
            if not year_row or remaining.pop((year_row-1, c), "") != normalized(date):
                problems["date"].append(f"{date} in column {c}")
    for key, category in (("period", "period"), ("units", "unit")):
        if key not in ref:
            continue
        found = next((point for point, value in remaining.items()
                      if point[0] < first and (not year_row or point[0] <= year_row)
                      and value == normalized(ref[key])), None)
        if found:
            del remaining[found]
        else:
            problems[category].append(ref[key])

    label_col = 2 if "notes" in ref else 1
    # A currency symbol can occupy a dedicated column immediately left of the amount.
    extra_cols = set(range(label_col+1, len(raw[0])+1)) - set(cols)
    prev = year_row or 0
    for index, (r, amounts, label) in enumerate(zip(rows, case["amounts"], ref["labels"], strict=True), 1):
        # A wrapped caption or label may use multiple physical lines. Never join
        # text across a mapped amount row or pull a label from an adjacent column.
        lead = [remaining.pop((i, label_col)) for i in range(prev+1, r) if (i, label_col) in remaining]
        actual = remaining.pop((r, label_col), "")
        expected = ref.get("sections", {}).get(str(index), [])
        if expected:
            if normalized(" ".join(lead)) != normalized(" ".join(expected)):
                problems["section"].append(f"before row {r}: {' / '.join(expected)}")
        elif lead:
            joined = normalized(" ".join(lead + [actual]))
            if actual and label_text(joined, ref) == label_text(label, ref):
                actual = joined
            else:
                problems["layout"].append(f"unexpected text before row {r}")
        if label_text(actual, ref) != label_text(label, ref):
            problems["label"].append(f"row {r}: {label}")
        if "notes" in ref and remaining.pop((r, 1), "") != normalized(ref["notes"][index-1]):
            problems["note"].append(f"row {r}")
        for c, amount in zip(cols, amounts, strict=True):
            value = remaining.pop((r, c), "")
            if amount is None and value != "-":
                problems["dash"].append(f"R{r}C{c}")
            # Conversion strips dollar signs. Inspect the pane input for those,
            # independently of the signed number and type in the Excel payload.
            text = normalized(raw[r-1][c-1])
            if c-1 in extra_cols and remaining.get((r, c-1)) == "$":
                text = remaining.pop((r, c-1)) + text
            symbols = "".join(ch for ch in text if unicodedata.category(ch) == "Sc")
            if symbols != ("$" if index in ref["dollars"] else ""):
                problems["currency"].append(f"R{r}C{c}")
        prev = r
    problems["layout"].extend(f"unexpected R{r}C{c}" for r, c in remaining)


def score_tables(work, layout=None, *, holdout=False, issuers=False):
    fixtures = HERE / ("holdout" if holdout else "issuers" if issuers else "")
    refs = json.loads((fixtures / "references.json").read_text())

    def check(name, *args):
        return check_table(refs[name], *args)

    return score(work, layout, holdout=holdout, issuers=issuers, check_table=check)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    sets = parser.add_mutually_exclusive_group()
    sets.add_argument("--holdout", action="store_true")
    sets.add_argument("--issuers", action="store_true")
    parser.add_argument("--layout", type=Path, help="Override the selected set's reviewed layout")
    parser.add_argument("--json", type=Path, help="Optional per-image scores and mismatch locations")
    args = parser.parse_args()
    try:
        results = score_tables(args.work, args.layout, holdout=args.holdout, issuers=args.issuers)
    except (OSError, ValueError) as error:
        sys.exit(f"{error}\nNo aggregate scores. Inspect images and outputs before remapping.")
    print("group mode images", *FIELDS)
    for group in ("150dpi", "85dpi", "scan", "all"):
        for mode in MODES:
            subset = [v[mode] for v in results.values() if group == "all" or v["group"] == group]
            if subset:
                print(group, mode, len(subset), *(sum(s[k] for s in subset) for k in FIELDS))
    if args.json:
        args.json.write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
