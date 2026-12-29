"""Development only. Run python3 -IBS Tests/Architecture/confidence44.py from a checkout
with the saved collection 43 candidate. Rows overlap. Wrong includes misplaced and
extra typed numbers. The cropRepeat and crossCheck fields can share evidence.
Neither establishes placement. "noCropMatch" means neither cropRepeat nor
cropConfirmed matched. It does not imply the crop was never checked.
No OCR, policy changes, held-out data, or predictions of improvement.
"""
from collections import Counter, defaultdict
import csv
from decimal import Decimal
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / "dist/benchmarks/selection43/candidate"
sys.path[:0] = [str(HERE), str(HERE.parent / "PublicFilings")]
from selection import GROUPS
from selection_flags import warnings
from impact import correct_cells
from independent import amount, at
import compare


def label(text):
    return any(x.isalpha() for x in text) or re.fullmatch(r"(?:19|20)[0-9]{2}", text.strip())


def plain(text):
    # Allow only plain numbers, an optional percent, equivalent minus glyphs,
    # and decimals with at most two places. No grouping or sign inference.
    text = re.sub(r"^[−–—]", "-", text.strip())
    text = re.sub(r"^([+-])\s+", r"\1", text)
    if re.fullmatch(r"[+-]?[0-9]+(?:[.,][0-9]{1,2})?%?", text):
        return text.replace(",", ".")


def evidence(table, r, c, chosen, typed, marked, warning, d, report):
    first = table["cells"][r][c]
    checks = table.get("checks", [])
    second = at(checks, r, c)
    yield "typed"
    if first == second == chosen:
        yield "identical readers"
    if not marked and not warning:
        yield "no cell mark"
        if table.get("layoutWarning"):
            yield "layout warning without cell mark"
        return
    yield "either cell mark"
    if warning:
        yield "number warning"
        if not marked:
            for name in ("scaleRisk", "groupingReview", "mixedPercent"):
                if [r, c] in report.get(name, []):
                    yield "numeric only " + name
    if not marked:
        return
    yield "review flag"
    if warning:
        return
    yield "review flag only"
    if d.get("value") != chosen or any(d.get(k) for k in (
            "contested", "reviewConflict", "targetedRetry", "signRetry", "separatorRetry")):
        return
    yield "no contest, reviewConflict or retry recorded"
    if (table.get("checkStatus") not in {"complete", "partial"} or table.get("reviewRow") is not None
            or table.get("reviewLastRow") is not None or any(table.get(k) for k in (
                "estimated", "recovered", "fallback", "redacted", "layoutWarning", "titleOption"))):
        return
    yield "also no layout or mask risk recorded"
    # Structural proxies only. The saved outputs do not retain all image bounds.
    cells = table["cells"]
    if not (r and c and chosen == first and second and label(cells[0][c]) and label(cells[r][0])
            and all(row[c].strip() for row in cells[1:r])):
        return
    yield "also heading, label and continuous column"
    aligned = cells[0][c] == at(checks, 0, c) and cells[r][0] == at(checks, r, 0)
    if aligned:
        yield "both readers agree on heading and label"
    value = plain(chosen)
    if not value or amount(value) != typed:
        return
    yield "plain and matches Excel value with visible heading and label"
    if value == plain(second):
        yield "same visible digits, sign, scale and unit"
    elif value == plain(re.sub(r"^\|\s*|\s*\|$", "", second)):
        yield "same except a possible edge bar"
    else:
        return
    if aligned:
        yield "matching amount or possible bar plus agreed heading and label"


def body(record, ref):
    """Keep local coordinates for OCR metadata and stacked offsets for Excel."""
    auto = record.get("automatic", {})
    data = auto.get("payload", {})
    offset = 0
    for table, report in zip(record["result"].get("tables", []), data.get("reports", []), strict=True):
        for i, row in enumerate(table["cells"]):
            r = i + offset
            if r < ref["headerRows"]:
                continue
            for c in range(ref["labelColumns"], len(row)):
                value = data["values"][r][c]
                if type(value) in (int, float):
                    typed = Decimal(str(value)), data["percent"][r][c]
                    yield (r, c), table, report, i, auto["request"]["cells"][r][c], typed
        offset += len(table["cells"]) + 1


def run():
    totals = defaultdict(Counter)
    docs = defaultdict(set)
    for group, n in GROUPS.items():
        folder = ROOT / group
        refs, _, scores = compare.load(folder)
        if len(refs) != n:
            raise ValueError(f"Incomplete group {group}")
        records = {k: compare.read(folder / "outputs" / (k + ".json")) for k in refs}
        marks = warnings(records)
        for key, ref in refs.items():
            record = records[key]
            correct, flags = correct_cells(ref, record)
            doc = compare.cluster(ref["source"], ref.get("file", ""), False)
            count = 0
            for pos, t, report, i, chosen, typed in body(record, ref):
                count += 1
                c = pos[1]
                status = "correct" if pos in correct else "wrong"
                d = t.get("decisions", {}).get(f"{i}:{c}", {})
                crop = d.get("cropRepeat") == chosen
                cross = d.get("crossCheck") == chosen
                support = {status: 1, "cropRepeat_" + status: crop, "crossCheck_" + status: cross,
                           "both_" + status: crop and cross,
                           "noCropMatch_" + status: not (crop or d.get("cropConfirmed"))}
                for kind in evidence(t, i, c, chosen, typed, pos in flags, pos in marks[key], d, report):
                    totals[kind].update(support)
                    docs[kind].add(doc)
            s = scores[key]
            if len(correct) != s["typed"] or count != s["typed"] + s["wrongAtPosition"] + s["extra"]:
                raise ValueError(f"Fixed-position counts differ for {key}")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    fields = [p + s for p in ("", "cropRepeat_", "crossCheck_", "both_", "noCropMatch_")
              for s in ("correct", "wrong")]
    writer.writerow(["evidence", "documents", *fields])
    for name in sorted(totals, key=lambda x: x.startswith("numeric only")):
        row = totals[name]
        writer.writerow([name, len(docs[name]), *(int(row[f]) for f in fields)])


if __name__ == "__main__":
    run()
