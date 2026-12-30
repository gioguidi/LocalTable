"""Frozen three-reader comparison and reverse-order repeat on collections 45–48."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import anchor_repeat
import anchor_report
import anchors
import paired

GROUPS = dict.fromkeys(("financial-test", "history-test", "textbook-test", "banks-test",
                        "international-test", "photos-test"), 16)
TARGETS = dict(zip(GROUPS, (315, 605, 303, 226, 472, 182), strict=True))
SOURCES = dict(zip(GROUPS, (8, 16, 10, 8, 16, 1), strict=True))


def manifest(work, readers):
    return dict(anchors.manifest(work, readers), runner=paired.digest(Path(__file__)),
                sampling=paired.digest(HERE / "anchor_repeat.py"))


def run(work, readers, *, collection=45, reverse=False):
    # Reuse the frozen collection 44 scorer in this process only.
    anchors.GROUPS = dict.fromkeys(GROUPS, 2) if reverse else GROUPS
    frozen = manifest(work, readers)
    with (work / "freeze.json").open("x") as stream:
        json.dump(frozen, stream, sort_keys=True, indent=2)
    for i, group in enumerate(GROUPS):
        source = work / "datasets" / group
        for offset in ((2, 1, 0) if reverse else (0, 1, 2)):
            k = (i+offset) % 3
            slot = anchors.NAMES[k]
            print(work.name, slot, group, flush=True)
            if (paired.digest(source / "LOCK.sha256") != frozen["datasets"][group]
                    or paired.inventory(readers[k]) != frozen["readers"][k]):
                raise ValueError("Changed inputs or reader")
            subprocess.run([sys.executable, "-IBS", __file__, "--collection", str(collection),
                            "--repeat-batch" if reverse else "--batch",
                            readers[k], source, work / slot / group], check=True)
    if frozen != manifest(work, readers):
        raise ValueError("Experiment changed")
    anchors.write_scores(work)


def audit(primary, repeat):
    sample = dict(groups=GROUPS, targets=TARGETS, sources=SOURCES)
    rows = anchor_report.published(primary, **sample)
    anchor_report.summary(rows, groups=GROUPS)
    anchor_report.check_repeat(rows, anchor_report.published(repeat, repeat=True, **sample))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--collection", type=int, choices=(45, 46, 47, 48), default=45)
    mode = parser.add_mutually_exclusive_group()
    for flag in ("batch", "repeat-batch", "report"):
        mode.add_argument("--"+flag, action="store_true")
    parser.add_argument("paths", type=Path, nargs="+")
    args = parser.parse_args()
    if args.collection == 46:
        GROUPS = dict.fromkeys(GROUPS, 8)
        TARGETS = dict(zip(GROUPS, (172, 275, 213, 120, 286, 100), strict=True))
        SOURCES = dict(zip(GROUPS, (6, 8, 8, 4, 8, 1), strict=True))
    elif args.collection == 47:
        GROUPS = dict.fromkeys(GROUPS, 8)
        TARGETS = dict(zip(GROUPS, (120, 279, 201, 130, 375, 177), strict=True))
        SOURCES = dict(zip(GROUPS, (8, 8, 7, 4, 8, 1), strict=True))
    elif args.collection == 48:
        GROUPS = dict.fromkeys(GROUPS, 8)
        TARGETS = dict(zip(GROUPS, (149, 318, 200, 143, 351, 97), strict=True))
        SOURCES = dict(zip(GROUPS, (8, 8, 8, 4, 8, 1), strict=True))
    paths = [p.resolve() for p in args.paths]
    if args.batch or args.repeat_batch:
        paired.batch(*paths, groups=dict.fromkeys(GROUPS, 2) if args.repeat_batch else GROUPS)
    elif args.report and len(paths) == 2:
        audit(*paths)
    elif not args.report and len(paths) == 4:
        work = paths[-1]
        repeat = work / "repeat"
        for name, count in GROUPS.items():
            anchor_repeat.sample(repeat / "datasets" / name, work / "datasets" / name, count)
        run(work, paths[:3], collection=args.collection)
        run(repeat, paths[:3], collection=args.collection, reverse=True)
        audit(work / "results.csv", repeat / "results.csv")
    else:
        parser.error("Provide BASE PREVIOUS CANDIDATE WORK or --report PRIMARY.csv REPEAT.csv")
