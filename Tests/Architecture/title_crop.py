"""Exploratory paired check of tighter captures with the supported Mac reader."""

import argparse
import csv
from io import BytesIO
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "PublicFilings")]
import association
import independent
import paired


def trim(ref, count):
    """Keep all numeric targets and at least one original heading row."""
    if type(count) is not int or not 0 < count < ref["headerRows"]:
        raise ValueError("Invalid heading removal")
    return dict(ref, cells=ref["cells"][count:], headerRows=ref["headerRows"] - count)


def inputs(work, out, image):
    cuts = json.loads((HERE / "title_cuts42.json").read_bytes())
    frozen = json.loads((work / "freeze.json").read_bytes())
    refs, hashes = {}, {}
    if set(cuts) != {"banks-test", "scans-test", "financial-test"}:
        raise ValueError("Unexpected groups")
    out.mkdir()
    (out / "images").mkdir()
    for group, selections in cuts.items():
        folder = work / "datasets" / group
        if paired.digest(folder / "LOCK.sha256") != frozen["datasets"][group]:
            raise ValueError("Input lock changed")
        files = paired.check_data(folder, paired.GROUPS[group])
        reference = json.loads((folder / "references.json").read_bytes())
        for case, cut in sorted(selections.items()):
            name = case + ".png"
            if name not in files or case in refs:
                raise ValueError("Invalid source image")
            if cut is None:
                continue
            ref = reference[case]
            refs[case] = trim(ref, cut["rows"])
            with image.open(BytesIO((folder / "images" / name).read_bytes()), formats=["PNG"]) as source:
                top = cut["top"]
                if not 0 < top < source.height:
                    raise ValueError("Invalid vertical cut")
                path = out / "images" / name
                source.crop((0, top, source.width, source.height)).save(path)
                hashes[name] = paired.digest(path)
    for key, data in (("images", hashes), ("references", refs)):
        (out / (key + ".json")).write_text(json.dumps(data, ensure_ascii=False))
    return hashes


def metrics(ref, record):
    stats = independent.evaluate(ref, record)
    context = association.evaluate(ref, record)
    return (
        stats["amounts"],
        stats["typed"],
        context["unmarked"],
        stats["typedOrange"],
        stats["readFailures"],
        stats["attempts"],
    )


def compare(work, base, out, writer):
    cuts = json.loads((HERE / "title_cuts42.json").read_bytes())
    refs = json.loads((out / "references.json").read_bytes())
    for group, selected in cuts.items():
        original = work / base / group
        before = json.loads((original / "references.json").read_bytes())
        for case, cut in sorted(selected.items()):
            if cut is None:
                continue
            rel = Path("outputs") / (case + ".json")
            old = metrics(before[case], json.loads((original / rel).read_bytes()))
            new = metrics(refs[case], json.loads((out / rel).read_bytes()))
            if old[0] != new[0]:
                raise ValueError("A target changed")
            writer.writerow([base, group, case, *old, *new[1:]])


def run(project, work, dest):
    frozen = json.loads((work / "freeze.json").read_bytes())
    if paired.inventory(project) != frozen["readers"][0]:
        raise ValueError("Expected the frozen release build")
    runtime = project / "runtime"
    sys.path[:0] = [str(runtime), str(runtime / "ocr-vendor"), str(project / "Tests/PublicFilings")]
    import benchmark
    import server
    from PIL import Image

    benchmark.check_runtime(runtime)
    dest.mkdir()
    with (dest / "paired.csv").open("x", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        fields = ("placed", "hidden", "flagged_correct", "failed", "writes")
        writer.writerow(["base", "group", "case", "targets", *fields, *["crop_" + k for k in fields]])
        for i, base in enumerate(("baseline", "reverse-a")):
            out = dest / base
            hashes = inputs(work, out, Image)
            if i:
                hashes = dict(reversed(list(hashes.items())))
            server.execute(runtime, "read", (runtime / "public/example.png").read_bytes(), 8)
            benchmark.read_images(runtime, out, hashes)
            independent.score(out)
            compare(work, base, out, writer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    run(args.project.resolve(), args.work.resolve(), args.destination.resolve())
