"""Sequential, frozen, three-reader comparison. Reference tables never enter OCR."""
from argparse import ArgumentParser
import csv
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "PublicFilings")]
import alignment_limits
import association
import compare
from impact import correct_cells, impact
from independent import amount, at
import paired
import report
from selection_flags import warnings

GROUPS = {"financial-test": 60, "scans-test": 30, "textbook-test": 70, "history-test": 40,
          "international-test": 30, "banks-test": 30, "photos-test": 40}
NAMES = ("baseline", "previous", "candidate")


def tool_hashes():
    scripts = [Path(__file__), HERE / "report.py", HERE / "selection_flags.py",
               HERE.parents[1] / "Pane/public/policy.js"]
    scripts.extend(HERE.parent / "PublicFilings" / (f+".py") for f in ("alignment_limits", "impact", "quality"))
    return {p.name: paired.digest(p) for p in scripts}


def manifest(work, readers):
    inventories = list(map(paired.inventory, readers))
    scoring = paired.analysis_files()
    assets = [{k: v for k, v in files.items() if k.startswith(
        ("runtime/bin/", "runtime/ocr-vendor/", "runtime/third-vendor/")) or k.endswith(".onnx")}
        for files in inventories]
    if (len(inventories) != 3 or not assets[0] or not assets[0] == assets[1] == assets[2]
            or len({r["runtime/release-manifest.json"] for r in inventories}) != 3
            or any(r["Tests/PublicFilings/independent.py"] != scoring["PublicFilings/independent.py"]
                   for r in inventories)):
        raise ValueError("Require three distinct readers, identical assets and one placement scorer")
    seen, keys, locks = set(), set(), {}
    for group, n in GROUPS.items():
        folder = work / "datasets" / group
        files = paired.check_data(folder, n)
        images = set(files.values())
        if len(images) != n or seen & images or keys.intersection(files):
            raise ValueError("Duplicate images or names")
        seen.update(images)
        keys.update(files)
        locks[group] = paired.digest(folder / "LOCK.sha256")
    return dict(readers=inventories, datasets=locks, scoring=scoring, tools=tool_hashes())


def run(work, readers):
    frozen = manifest(work, readers)
    with (work / "freeze.json").open("x") as stream:
        json.dump(frozen, stream, sort_keys=True, indent=2)
    for i, group in enumerate(GROUPS):
        source = work / "datasets" / group
        for offset in range(3):
            k = (i+offset) % 3
            print(NAMES[k], group, flush=True)
            if (paired.digest(source / "LOCK.sha256") != frozen["datasets"][group]
                    or paired.inventory(readers[k]) != frozen["readers"][k]):
                raise ValueError("Changed inputs or reader")
            subprocess.run([sys.executable, "-IBS", __file__, "--batch", readers[k],
                            source, work / NAMES[k] / group], check=True)
    if frozen != manifest(work, readers):
        raise ValueError("Experiment changed")


def details(ref, record, marks):
    auto = record.get("automatic", {})
    data = auto.get("payload", {})
    values = data.get("values", [])
    positions, flags = correct_cells(ref, record)
    errors = {(r, c) for r, row in enumerate(values) for c, v in enumerate(row)
              if r >= ref["headerRows"] and c >= ref["labelColumns"]
              and type(v) in (float, int) and (r, c) not in positions}
    both = flags | marks
    ceiling = alignment_limits.limits(ref, record)
    if ceiling["fixed"] != len(positions):
        raise ValueError("Mismatched placement score")
    labels, *_ = association.match(ref, record, values)
    labeled = 0
    for target, observed in labels.items():
        for c, s in enumerate(ref["cells"][target]):
            v = at(values, observed, c)
            if (c >= ref["labelColumns"] and type(v) in (float, int)
                    and amount(s) == (Decimal(str(v)), at(data["percent"], observed, c))):
                labeled += 1
    axes = bool(ref["headerRows"] and ref["labelColumns"])
    return dict(axesTargets=ceiling["targets"] if axes else 0,
                anywhere=ceiling["anywhere"], single=ceiling["single"], ordered=ceiling["ordered"],
                labeled=labeled, wrong=len(errors), hiddenEither=len(errors-both),
                markedEither=len(positions & both), reviewCells=len(both), flaggedCells=len(flags))


def write_scores(work):
    if compare.read(work / "freeze.json")["tools"] != tool_hashes():
        raise ValueError("Scoring tools changed")
    rows = report.collect(work, NAMES, groups=GROUPS)
    by_key = {(r["build"], r["case"]): r for r in rows}
    for group in GROUPS:
        refs = compare.read(work / "datasets" / group / "references.json")
        previous = {k: compare.read(work / "previous" / group / "outputs" / (k+".json")) for k in refs}
        for build in NAMES:
            root = work / build / group / "outputs"
            records = previous if build == "previous" else {k: compare.read(root / (k+".json")) for k in refs}
            marked = warnings(records)
            for k, ref in refs.items():
                row = by_key[build, k]
                row.update(details(ref, records[k], marked[k]))
                # The default risk counts compare to the release. Separately
                # measure transitions relative to the preceding experiment.
                prior = previous[k]
                risks = association.assess(ref, records[k])[1]
                old = association.assess(ref, prior)[1]
                for kind in ("sign", "scale", "period"):
                    row["vsPrior"+kind.title()] = len(risks[kind] - old[kind])
                delta = impact(ref, prior, records[k])
                for field in ("gained", "lost", "cleared", "added"):
                    row["vsPrior"+field.title()] = delta[field]
    with (work / "results.csv").open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--batch", action="store_true")
    mode.add_argument("--score", action="store_true")
    parser.add_argument("paths", type=Path, nargs="+")
    args = parser.parse_args()
    paths = [p.resolve() for p in args.paths]
    if args.batch:
        paired.batch(*paths, groups=GROUPS)
    elif args.score and len(paths) == 1:
        write_scores(paths[0])
    elif not args.score and len(paths) == 4:
        run(paths[-1], paths[:3])
        write_scores(paths[-1])
    else:
        parser.error("Provide BASE PREVIOUS CANDIDATE WORK or --score WORK")
