"""Compare two untrimmed pre-verification layouts on collection 39 development data."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import diagnose as d


def iou_links(manual, detected):
    """Require intersection over union >= 0.5 and reject ambiguity in either direction."""
    pairs = []
    for pos, (x, y, end, foot) in manual.items():
        area = (end - x) * (foot - y)
        for slot, (l, t, r, b) in detected.items():
            overlap = max(0, min(end, r) - max(x, l)) * max(0, min(foot, b) - max(y, t))
            union = area + (r-l)*(b-t) - overlap
            if overlap and 2 * overlap >= union:
                pairs.append((pos, slot))
    left = Counter(k for k, _ in pairs)
    right = Counter(s for _, s in pairs)
    return {k: s for k, s in pairs if left[k] == right[s] == 1}


def counts(manual, detected, numeric):
    if not numeric or not numeric <= manual.keys():
        raise ValueError("Missing annotated numeric regions")
    result = {"targets": len(numeric)}
    for name, match in (("physical", d.match), ("iou", iou_links)):
        pairs = match(manual, detected)
        present = numeric.intersection(pairs)
        result[name] = len(present)
        result[name + "Column"] = sum(p[1] == pairs[p][1] for p in present)
        result[name + "Cell"] = sum(p == pairs[p] for p in present)
    return result


def measure(datasets, runtime):
    sys.path.insert(0, str(runtime.resolve()))
    import third_integrity
    os.environ[third_integrity.STAMP_ENV] = third_integrity.DISABLED
    import second_reader as reader

    cuts = json.loads((d.HERE / "cuts.json").read_bytes())
    for folder, key, ref in d.sample(datasets):
        path = folder / "images" / (key + ".png")
        png = path.read_bytes()
        if sha256(png).hexdigest() != json.loads((folder / "images.json").read_bytes())[path.name]:
            raise ValueError("Changed source image")
        image, detected = d.detect(png, reader)
        size = reader.Image.open(BytesIO(png)).size
        scale = image.width // size[0]
        if scale < 1 or tuple(v * scale for v in size) != image.size:
            raise ValueError("Non-uniform scan scaling")
        manual = {p: [v * scale for v in b]
                  for p, b in d.annotated(ref, cuts.pop(key), size).items()}
        numeric = {(i, j) for i, row in enumerate(ref["cells"]) for j, text in enumerate(row)
                   if i >= ref["headerRows"] and j >= ref["labelColumns"] and d.amount(text) is not None}
        yield key, counts(manual, detected, numeric)
    if cuts:
        raise ValueError("Unused annotations")


def run(datasets, runtime):
    command = [sys.executable, "-IBS", str(Path(__file__).resolve()),
               str(datasets), str(runtime), "--worker"]
    return json.loads(subprocess.check_output(command, timeout=600))


def paired(datasets, base, candidate):
    if sha256((base / "second_reader.py").read_bytes()).hexdigest() != (
            "46533234d2c83fb9eac9bf88e245bbaaa3107c8d6970073b361bb7eaa1ff6717"):
        raise ValueError("Expected the 2.12.0 baseline")
    first = run(datasets, base)
    second = run(datasets, candidate)
    if first.keys() != second.keys() or len(first) != 12:
        raise ValueError("Different samples")
    for case, before in first.items():
        after = second[case]
        if before["targets"] != after["targets"]:
            raise ValueError("Different target counts")
        row = {"case": case, "targets": before["targets"]}
        for metric in before:
            if metric != "targets":
                row["base_" + metric] = before[metric]
                row["candidate_" + metric] = after[metric]
        yield row


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("datasets", type=Path)
    cli.add_argument("base", type=Path)
    cli.add_argument("candidate", type=Path, nargs="?")
    cli.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.worker:
        json.dump(dict(measure(args.datasets, args.base)), sys.stdout)
    elif not args.candidate:
        cli.error("Pass both staged runtime directories")
    else:
        results = list(paired(args.datasets, args.base, args.candidate))
        writer = csv.DictWriter(sys.stdout, fieldnames=results[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
