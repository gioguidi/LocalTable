"""Offline assertions shared by the public photo and textbook reference tests."""
import json
from pathlib import Path

from independent import amount


def read_manifests(*folders):
    return [json.loads(path.read_bytes()) for folder in folders
            for path in (Path(__file__).parent / folder).glob("*.json")]


def targets(case):
    return tuple(n for row in case["cells"][case["headerRows"]:]
                 for cell in row[case["labelColumns"]:] if (n := amount(cell)) is not None)


def numeric_rows(case):
    rows = (tuple(n for cell in row if (n := amount(cell)) is not None) for row in case["cells"])
    return {row for row in rows if len(row) >= 2}


def check_group(test, cases, plan, group, expected):
    """Check the lock digest, then count grids, numeric targets, negatives, and percentages."""
    jobs, metadata = plan(group)
    numbers = [n for _, case in jobs for n in targets(case)]
    test.assertEqual((len(jobs), len(numbers), sum(v < 0 for v, _ in numbers),
                      sum(p for _, p in numbers)), expected, group)
    part = group.rsplit("-", 1)[1]
    test.assertEqual(set(json.loads(metadata["references.json"])),
                     {t["key"] for t in cases if t["part"] == part})


def check_grid(test, case):
    x, y, w, h = case["crop"]
    test.assertTrue(min(x, y) >= 0 and min(w, h) > 0)
    rows = case["cells"]
    test.assertTrue(0 <= case["headerRows"] < len(rows))
    test.assertTrue(0 <= case["labelColumns"] < len(rows[0]))
    test.assertTrue(all(len(row) == len(rows[0]) for row in rows))
    test.assertTrue(all(isinstance(cell, str) and "###" not in cell for row in rows for cell in row))
    test.assertGreaterEqual(len(targets(case)), 4)


def check_overlap(test, prior, new):
    cases = prior + new
    for field in ("key", "png"):
        test.assertEqual(len({t[field] for t in cases}), len(cases), field)
    test.assertEqual(len(set(map(targets, cases))), len(cases))
    # Keep the 2.5 rule for detecting excerpts with different crops or source hashes.
    seen = [(t["key"], numeric_rows(t)) for t in prior]
    for case in new:
        rows = numeric_rows(case)
        for key, old in seen:
            test.assertLess(len(rows & old), max(2, .65 * min(len(rows), len(old))), (key, case["key"]))
        seen.append((case["key"], rows))
