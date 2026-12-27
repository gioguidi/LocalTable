"""Offline checks for the collection 34 public paper samples."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rebuild import MANIFESTS

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from independent import amount
finally:
    sys.path.pop(0)


def image_hashes(data):
    return {name + ".png": table["pngSha256"] for name, table in data["tables"].items()}


def check_lock(test, data, cases):
    """Recreate the lock from the pinned grid and crop digests alone."""
    images = image_hashes(data)
    lines = []
    for name, obj in (("images.json", images), ("references.json", cases)):
        raw = (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode()
        lines.append(f"{sha256(raw).hexdigest()}  {name}\n")
    lines.extend(f"{images[name]}  images/{name}\n" for name in sorted(images))
    test.assertEqual(sha256("".join(lines).encode()).hexdigest(), data["lockSha256"])


def check_distinct(test, data, group):
    """Reject duplicate scans and overlap with other public paper manifests."""
    reports = data["reports"]
    issuers = {report["issuer"].casefold() for report in reports.values()}
    pdfs = {report["sha256"] for report in reports.values()}
    urls = {report["url"] for report in reports.values()}
    images = set(image_hashes(data).values())
    test.assertEqual(len(pdfs), len(reports))
    test.assertEqual(len(urls), len(reports))
    test.assertEqual(len(images), len(data["tables"]))
    others = [HERE / "scans.json", HERE / "field.json"]
    others.extend(path for key, path in MANIFESTS.items() if key != group)
    for path in others:
        old = json.loads(path.read_text())
        test.assertTrue(reports.keys().isdisjoint(old["reports"]), path)
        for report in old["reports"].values():
            test.assertNotIn(report["sha256"], pdfs, path)
            test.assertNotIn(report["url"], urls, path)
            test.assertNotIn(report.get("issuer", "").casefold(), issuers, path)
        test.assertTrue(images.isdisjoint(image_hashes(old).values()), path)


def signature(case):
    """Match earlier numeric sequences and rows even if formatting differs."""
    rows = []
    for row in case["cells"][case["headerRows"]:]:
        figures = [amount(text) for text in row[case["labelColumns"]:]]
        rows.append(tuple(value[0] for value in figures if value and value[0]))
    sequence = tuple(n for row in rows for n in row)
    magnitudes = {tuple(map(abs, row)) for row in rows if len(row) >= 2}
    return sequence, magnitudes


def check_prior_inputs(test, data, cases, prior_root):
    """Check all archived image manifests and available printed grids through 2.10."""
    roots = ["2.2.0/release", *(f"2.{i}.0/datasets" for i in range(3, 8)),
             "accuracy-27/datasets", "accuracy-28/datasets", "accuracy-28/replication",
             "accuracy-29/datasets", "accuracy-210/datasets", "accuracy-210/replication"]
    hashes, prior = [], []
    for root in roots:
        pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
        for path in (prior_root / root).glob(pattern):
            hashes.extend(json.loads(path.read_bytes()).values())
            ref = path.with_name("references.json")
            if ref.is_file():
                prior.extend((k, v) for k, v in json.loads(ref.read_bytes()).items()
                             if "headerRows" in v)
    test.assertEqual((len(hashes), len(set(hashes)), len(prior)), (4490, 4490, 3979))
    test.assertTrue(set(hashes).isdisjoint(image_hashes(data).values()))
    sources = {case["source"] for case in cases.values()}
    test.assertTrue(sources.isdisjoint(case["source"] for _, case in prior))

    earlier = [(key, *signature(case)) for key, case in prior]
    for name, case in cases.items():
        seq, rows = signature(case)
        for key, old_seq, old_rows in earlier:
            test.assertLess(len(rows & old_rows), 2, (name, key))
            if len(seq) == len(old_seq):
                matches = sum(x == y for x, y in zip(seq, old_seq, strict=True))
                test.assertLessEqual(matches * 5, len(seq) * 4, (name, key))
