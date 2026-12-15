"""Score fresh public tables using signed amounts at fixed coordinates.

References describe the printed grid, not the OCR output. Keep the source list,
annotations and engine digest frozen before computing the first score.
"""
import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import statistics
import unicodedata

HERE = Path(__file__).resolve().parent


def norm(value):
    text = unicodedata.normalize("NFKC", str(value)).translate(
        str.maketrans("’‘−–—‐‑", "''-----"))
    return " ".join(text.split())


def amount(text):
    # Reference convention for US financial statements only. A printed dash
    # is a separate text target, never an observed zero.
    s = norm(text).replace(" ", "").replace("$", "")
    if s.startswith("(") and s.endswith(")"):
        s = "-" + s[1:-1]
    if not re.fullmatch(r"[+-]?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?%?", s):
        return None
    percent = s.endswith("%")
    return Decimal(s.rstrip("%").replace(",", "")) / (100 if percent else 1), percent


def at(matrix, r, c):
    if r<len(matrix) and c<len(matrix[r]):
        return matrix[r][c]
    return None


def evaluate(case, record):
    cells = case["cells"]
    assert cells and cells[0] and all(len(row) == len(cells[0]) for row in cells)
    headers = case["headerRows"]
    labels = case["labelColumns"]
    assert 0 <= headers < len(cells) and 0 <= labels < len(cells[0])
    auto = record.get("automatic", {})
    payload = auto.get("payload", {})
    values = payload.get("values", [])
    displayed = auto.get("request", {}).get("cells", [])
    flags = {tuple(p) for p in auto.get("orange", [])}
    stats = Counter(images=1, readFailures=int(not values), attempts=int(bool(auto.get("writes"))))
    stats["layoutErrors"] = int(len(values) != len(cells) or any(len(row) != len(cells[0]) for row in values))
    for r,row in enumerate(cells):
        for c,expected in enumerate(row):
            value = at(values, r, c)
            target = amount(expected) if r >= headers and c >= labels else None
            if target is not None:
                stats["amounts"] += 1
                stats["negatives"] += int(target[0] < 0)
                if type(value) not in (int, float):
                    stats["missing" if value in (None, "") else "text"] += 1
                elif (Decimal(str(value)), at(payload.get("percent", []),r,c)) == target:
                    stats["typed"] += 1
                    stats["typedNegatives"] += int(target[0] < 0)
                    stats["typedOrange"] += int((r,c) in flags)
                else:
                    # This also counts a correct amount in the wrong slot.
                    stats["wrongAtPosition"] += 1
                    stats["wrongAtPositionOrange"] += int((r,c) in flags)
                if "$" in str(expected) and "$" not in str(at(displayed,r,c)):
                    stats["currencyOmissions"] += 1
            else:
                bucket = "headers" if r < headers else "labels" if c < labels else "other"
                stats[bucket] += 1
                stats[bucket+"Errors"] += int(value is None or norm(expected) != norm(value))
    # Score every numeric write, including extra grid cells and a digit
    # replacing a printed dash. Years in the header aren't financial amounts.
    if stats["attempts"]:
        written = sum(type(v) in (int, float) for row in values[headers:] for v in row[labels:])
        stats["writtenAmounts"] = written
        stats["wrongWrittenAmounts"] = written - stats["typed"]
    stats["complete"] = int(stats["typed"] == stats["amounts"] and not stats["layoutErrors"])
    stats["fullTables"] = int(stats["complete"] and not any(stats[k] for k in
                             ("headersErrors", "labelsErrors", "otherErrors", "currencyOmissions")))
    stats["attemptsWithMisses"] = stats["attempts"] * (1-stats["complete"])
    stats["attemptsWithTableErrors"] = stats["attempts"] * (1-stats["fullTables"])
    return stats


def score(work):
    refs = json.loads((work / "references.json").read_text())
    images = json.loads((work / "images.json").read_text())
    if not refs or {key+".png" for key in refs} != set(images):
        raise ValueError("Every image needs exactly one reference.")
    stats = Counter()
    cases, times, runs = {}, [], set()
    for name,case in refs.items():
        record = json.loads((work / "outputs" / (name+".json")).read_text())
        image = name+".png"
        if (record["image"] != image or record["sha256"] != images[image]
            or hashlib.sha256((work / "images" / image).read_bytes()).hexdigest() != images[image]):
            raise ValueError("Image identity mismatch.")
        runs.add(record["run"])
        summary = evaluate(case, record)
        stats.update(summary)
        times.append(record["readSeconds"])
        cases[name] = dict(summary, seconds=times[-1])
    if len(runs)!=1:
        raise ValueError("Compare a single complete run at a time.")
    return dict(summary=dict(stats, medianSeconds=statistics.median(times), maxSeconds=max(times)), cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", required=True, type=Path)
    args = parser.parse_args()
    report = score(args.work)
    (args.work / "scores.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report["summary"]))
