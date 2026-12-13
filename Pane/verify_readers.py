"""Score both local readers and their automatic choices on generated tables. Never request the clipboard or Excel."""
import argparse
from collections import Counter
from http.client import HTTPSConnection, HTTPException
import json
from pathlib import Path
import re
import ssl
import sys

FIXTURES = Path(__file__).resolve().parents[1] / "Tests/ReaderFixtures"
NAMES = ("cash", "fund", "fx", "it-grid", "pnl", "sparse", "tickers",
         "us-borderless", "us-grid", "us-small")


class CheckFailed(Exception):
    """Only fixed diagnostics, never tokens, URLs, or response data."""


def public_fields(obj):
    if "scanPNG" in obj or "boxes" in obj:
        raise CheckFailed("internal scan image or geometry exposed to the sidebar")
    return obj


def request(image, port, token, tls):
    client = HTTPSConnection("localhost", port, context=tls, timeout=300)
    try:
        client.request("POST", "/api/read", image, {
            "Origin": "https://localhost:%d" % port, "Content-Type": "image/png",
            "X-LocalTable-Token": token,
        })
        response = client.getresponse()
        if response.status != 200:
            raise CheckFailed("unexpected HTTP status %d" % response.status)
        return json.loads(response.read(), object_hook=public_fields)
    finally:
        client.close()


def cell_at(grid, r, c):
    """Missing, unchecked and malformed cells cannot match a printed blank."""
    if isinstance(grid, list) and r < len(grid):
        row = grid[r]
        if isinstance(row, list) and c < len(row) and isinstance(row[c], str):
            return row[c]
    return None


def shape(grid):
    if not isinstance(grid, list) or not all(isinstance(row, list) for row in grid):
        return None
    return [len(row) for row in grid]


def valid_decision(item, vision, tess):
    return (isinstance(item, dict) and item.get("value") in (vision, tess)
            and isinstance(item.get("reason"), str) and bool(item["reason"].strip())
            and type(item.get("uncertain")) is bool
            and type(item.get("passes")) is int and item["passes"] >= 0)


# Exclude blank cells, standalone dashes and alphanumeric labels. Include
# accounting negatives, currency, decimal commas, percentages and multiples.
NUMBER = re.compile(r"(?:[A-Z]{3}\s+)?[+−\-($€£¥\s]*\d[\d.,'’\s]*(?:[%xX×$€£¥])?\)?")


def score(expected, result):
    tables = result.get("tables") if isinstance(result, dict) else None
    single = isinstance(tables, list) and len(tables) == 1 and isinstance(tables[0], dict)
    table = tables[0] if single else {}
    vision, checks = table.get("cells"), table.get("checks")
    target = shape(expected)
    primary, secondary = shape(vision), shape(checks)
    matched = single and target == primary == secondary
    counts = Counter(layout=int(matched), layout_errors=int(not matched), tables=1)
    # Report surplus predictions separately from correctness at source coordinates.
    for label, widths in (("vision_extra", primary), ("tess_extra", secondary)):
        counts[label] = sum(max(0, width - (target[i] if i < len(target) else 0))
                            for i, width in enumerate(widths or []))
    decisions = table.get("decisions", {})
    if not isinstance(decisions, dict):
        counts["invalid_decisions"] += 1
        decisions = {}

    # Score every original position. An omitted row or column never shrinks
    # the denominator, and surplus cells also disqualify a perfect layout.
    required = set()
    for r, row in enumerate(expected):
        for c, text in enumerate(row):
            v, t = cell_at(vision, r, c), cell_at(checks, r, c)
            counts["cells"] += 1
            counts["vision"] += v == text
            counts["tess"] += t == text
            counts["checked"] += t is not None and v is not None
            counts["shared"] += v is not None and v == t != text
            counts["vision_zero"] += text == "0" and v != text
            counts["tess_zero"] += text == "0" and t != text
            counts["unflagged_zero"] += text == "0" and v != text and (v == t or t is None)
            counts["vision_text"] += bool(text) and v == text
            counts["tess_text"] += bool(text) and t == text

            chosen = v  # The sidebar keeps the Vision draft for unchecked cells.
            if v is not None and t is not None and v != t:
                key = f"{r}:{c}"
                required.add(key)
                item = decisions.get(key)
                chosen = None
                if key not in decisions:
                    counts["missing_decisions"] += 1
                elif not valid_decision(item, v, t):
                    counts["invalid_decisions"] += 1
                else:
                    chosen = item["value"]
                    counts["decisions"] += 1
                    counts["uncertain"] += item["uncertain"]
                    counts["uncertain_errors"] += item["uncertain"] and chosen != text
                    counts["passes"] += item["passes"]
            counts["auto"] += chosen == text
            counts["errors"] += chosen != text
            counts["auto_zero"] += text == "0" and chosen != text
            if NUMBER.fullmatch(text.strip()):
                counts["numbers"] += 1
                counts["numeric_errors"] += chosen != text

    counts["flags"] = len(required)
    counts["invalid_decisions"] += len(decisions.keys() - required)
    counts["perfect"] = int(matched and counts["errors"] == 0
                            and counts["checked"] == counts["cells"]
                            and counts["invalid_decisions"] == 0)
    return counts


def summary(name, totals):
    t = totals
    print(f"{name:14s} checked {t['checked']}/{t['cells']}  Vision {t['vision']}  "
          f"Tesseract {t['tess']}  auto {t['auto']}/{t['cells']}  errors {t['errors']}  "
          f"numeric errors {t['numeric_errors']}/{t['numbers']}  "
          f"decisions {t['decisions']}/{t['flags']}  uncertain {t['uncertain']}  "
          f"uncertain errors {t['uncertain_errors']}  extra passes {t['passes']}  "
          f"missing {t['missing_decisions']}  "
          f"invalid {t['invalid_decisions']}  shared errors {t['shared']}  "
          f"missed zeros (V/T/auto) {t['vision_zero']}/{t['tess_zero']}/{t['auto_zero']}  "
          f"unflagged zeros {t['unflagged_zero']}  perfect {t['perfect']}/{t['tables']}  "
          f"layout failures {t['layout_errors']}  "
          f"extra cells (V/T) {t['vision_extra']}/{t['tess_extra']}", flush=True)


def fixture_names(fixtures):
    # Keep the baseline suite intact, even if a test pair is removed by mistake.
    if fixtures.resolve() == FIXTURES.resolve():
        return NAMES
    images = {path.stem for path in fixtures.glob("*.png")}
    labels = {path.stem for path in fixtures.glob("*.json")}
    if not images or images != labels:
        raise CheckFailed("expected matching PNG and JSON fixture pairs")
    return sorted(images)


def run(root, port, fixtures=FIXTURES):
    names = fixture_names(fixtures)
    token = (root / "token").read_text("ascii").strip()
    if not re.fullmatch(r"[a-f0-9]{64}", token):
        raise CheckFailed("invalid helper token")
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    # macOS Python 3.9 lacks the named constant for trusting the pinned leaf.
    tls.verify_flags |= getattr(ssl, "VERIFY_X509_PARTIAL_CHAIN", 0x80000)
    tls.load_verify_locations(cafile=str(root / "localhost.pem"))
    totals = Counter()
    failed = False
    for name in names:
        expected = json.loads((fixtures / (name + ".json")).read_bytes())["cells"]
        target = shape(expected)
        if (not target or not all(target)
                or not all(isinstance(cell, str) for row in expected for cell in row)):
            raise CheckFailed("invalid expected table in fixture")
        try:
            result = request((fixtures / (name + ".png")).read_bytes(), port, token, tls)
        except CheckFailed as error:
            result = None
            print(name, "FAILED", error, file=sys.stderr)
        except (OSError, HTTPException, ValueError, RecursionError):
            result = None
            print(name, "FAILED to read the fixture with the pinned helper", file=sys.stderr)
        counts = score(expected, result)
        summary(name, counts)
        totals.update(counts)
        if counts["layout_errors"]:
            failed = True
            print(name, "FAILED missing table or mismatched grid dimensions", file=sys.stderr)
        if counts["missing_decisions"] or counts["invalid_decisions"]:
            failed = True
            print(name, "FAILED missing or invalid automatic choices", file=sys.stderr)
        if (counts["checked"] != counts["cells"] or counts["unflagged_zero"]
                or not counts["vision_text"] or not counts["tess_text"]):
            failed = True
            print(name, "FAILED incomplete reading, no matching text, or unflagged missed zero",
                  file=sys.stderr)
    summary("Scored cells", totals)
    print("Matched layouts %d/%d" % (totals["layout"], len(names)))
    return int(failed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="LocalTable install directory")
    parser.add_argument("--port", type=int, default=43827)
    parser.add_argument("--fixtures", type=Path, default=FIXTURES,
                        help="directory of paired .png images and .json labels")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    try:
        sys.exit(run(args.root, args.port, args.fixtures))
    except CheckFailed as error:
        sys.exit(str(error))
    except (OSError, HTTPException, ValueError, RecursionError, KeyError):
        sys.exit("Could not load fixtures or reach the pinned LocalTable helper. Check the install directory and port.")
