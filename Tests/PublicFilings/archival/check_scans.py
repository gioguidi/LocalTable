"""Offline checks for the public paper samples."""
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
    others = {"scans": HERE / "scans.json", "field": HERE / "field.json", **MANIFESTS}
    for key, path in others.items():
        if key == group:
            continue
        # The Census and Reserve Bank replications use new reports by the
        # same institutions. Only these pairs may share an issuer name.
        same_series = any({group, key} <= {f"{series}{i}-test" for i in range(34, 49)}
                          for series in ("history", "banks"))
        old = json.loads(path.read_text())
        test.assertTrue(reports.keys().isdisjoint(old["reports"]), path)
        for report in old["reports"].values():
            test.assertNotIn(report["sha256"], pdfs, path)
            test.assertNotIn(report["url"], urls, path)
            if not same_series:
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


def check_prior_inputs(test, data, cases, prior_root, *, collection=34):
    """Compare with the inputs that preceded this collection, excluding itself."""
    test.assertIn(collection, range(34, 49))
    roots = ["2.2.0/release", *(f"2.{i}.0/datasets" for i in range(3, 8)),
             "accuracy-27/datasets", "accuracy-28/datasets", "accuracy-28/replication",
             "accuracy-29/datasets", "accuracy-210/datasets", "accuracy-210/replication"]
    expected = (4490, 4490, 3979)
    if collection >= 35:
        roots.append("accuracy-211/datasets")
        expected = (4730, 4730, 4219)
    if collection >= 36:
        roots.append("accuracy-212/datasets")
        expected = (4850, 4850, 4339)
    if collection >= 37:
        roots.append("accuracy-213/datasets")
        expected = (4970, 4970, 4459)
    if collection >= 38:
        roots.append("accuracy-214/datasets")
        expected = (5090, 5090, 4579)
    if collection >= 39:
        roots.append("accuracy-215/datasets")
        expected = (5210, 5210, 4699)
    if collection >= 40:
        roots.append("accuracy-216/datasets")
        expected = (5330, 5330, 4819)
    if collection >= 41:
        roots.append("architecture-30/datasets")
        expected = (5369, 5369, 4858)
    if collection >= 42:
        roots.append("body-grid/datasets")
        expected = (5408, 5408, 4897)
    if collection >= 43:
        roots.append("row-layout/datasets")
        expected = (5447, 5447, 4936)
    if collection >= 44:
        roots.append("selection43/datasets")
        expected = (5607, 5607, 5096)
    if collection >= 45:
        roots.append("anchors44/datasets")
        expected = (5907, 5907, 5396)
    if collection >= 46:
        roots.append("geometry45/datasets")
        expected = (6003, 6003, 5492)
    if collection >= 47:
        roots.append("alignment46/datasets")
        expected = (6051, 6051, 5540)
    if collection >= 48:
        roots.append("grid47/datasets")
        expected = (6099, 6099, 5588)
    hashes, prior = [], []
    for root in roots:
        pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
        for path in (prior_root / root).glob(pattern):
            hashes.extend(json.loads(path.read_bytes()).values())
            ref = path.with_name("references.json")
            if ref.is_file():
                prior.extend((k, v) for k, v in json.loads(ref.read_bytes()).items()
                             if "headerRows" in v)
    test.assertEqual((len(hashes), len(set(hashes)), len(prior)), expected)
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
