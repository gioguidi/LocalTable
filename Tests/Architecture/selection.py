"""Frozen paired comparison for collection 43 using the existing independent scorer."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paired
import report

GROUPS = {"financial-test": 30, "scans-test": 20, "textbook-test": 40, "history-test": 20,
          "international-test": 10, "banks-test": 20, "photos-test": 20}
EVERYDAY = ("financial-test", "textbook-test")


def manifest(work, readers):
    hashes = [paired.inventory(r) for r in readers]
    def assets(lookup):
        return {k: v for k, v in lookup.items() if k.startswith(
            ("runtime/bin/", "runtime/ocr-vendor/", "runtime/third-vendor/")) or k.endswith(".onnx")}
    if hashes[0] == hashes[1] or assets(hashes[0]) != assets(hashes[1]):
        raise ValueError("Expected distinct readers with identical assets")
    scoring = paired.analysis_files()
    if any(h['Tests/PublicFilings/independent.py'] != scoring['PublicFilings/independent.py'] for h in hashes):
        raise ValueError("Mismatched position scorer")
    locks, seen, cases = {}, set(), set()
    for group, n in GROUPS.items():
        folder = work / "datasets" / group
        files = paired.check_data(folder, n)
        keys = set(files.values())
        if len(keys) != n or seen & keys or cases.intersection(files):
            raise ValueError("Duplicate images or names")
        seen.update(keys)
        cases.update(files)
        locks[group] = paired.digest(folder / "LOCK.sha256")
    return dict(readers=hashes, scoring=scoring, datasets=locks,
                tools={k: paired.digest(HERE / k) for k in ("report.py", "selection.py")})


def compare(work, readers):
    frozen = manifest(work, readers)
    with (work / "freeze.json").open("x") as stream:
        json.dump(frozen, stream, sort_keys=True, indent=2)

    def lane(index):
        # Each lane alternates the order of the readers across groups.
        # Lanes never share a dataset or runtime process at the same time.
        for repeat, names in enumerate(report.PAIRS):
            for i, group in enumerate(GROUPS):
                if i % 2 != index:
                    continue
                source = work / "datasets" / group
                for j in range(2):
                    k = (repeat + i + j) % 2
                    if paired.digest(source / "LOCK.sha256") != frozen["datasets"][group]:
                        raise ValueError("Input lock changed")
                    print(names[k], group, flush=True)
                    subprocess.run([sys.executable, "-IBS", __file__, "--batch", readers[k],
                                    source, work / names[k] / group], check=True)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lane, (0, 1)))
    if frozen != manifest(work, readers):
        raise ValueError("Experiment changed")


def write_scores(work):
    rows = []
    for versions in report.PAIRS:
        rows.extend(report.collect(work, versions, groups=GROUPS))
    with (work / "results.csv").open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--batch", action="store_true")
    parser.add_argument("paths", type=Path, nargs=3)
    args = parser.parse_args()
    base, candidate, work = (p.resolve() for p in args.paths)
    if args.batch:
        paired.batch(base, candidate, work, groups=GROUPS)
    else:
        compare(work, (base, candidate))
        write_scores(work)
