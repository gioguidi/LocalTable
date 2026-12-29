"""Compare two untrimmed pre-verification layouts on manually annotated public images."""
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
from unittest.mock import patch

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


def history_sample(datasets):
    """Use every historical scan in collection 41, without selecting on success."""
    folder = datasets / "history-test"
    raw = (folder / "references.json").read_bytes()
    if (sha256(raw).hexdigest() != "9f7256318cb90b5b5831907365b90ebf22184d2e8f5926708f15cef42e4da286"
            or sha256((folder / "images.json").read_bytes()).hexdigest() !=
            "f090312d2b3d8d810f79a99394b3817601298d42ec5e58942b20f0130b3ecc71"):
        raise ValueError("Expected collection 41 Census images and references")
    for key, ref in json.loads(raw).items():
        yield folder, key, ref


def locate(png, reader):
    """Record whether the detector's proposal supplied the measured boxes."""
    if not hasattr(reader, "body_grid"):
        return (*d.detect(png, reader), 0)
    proposal = None
    original = reader.body_grid.propose

    def track(*args):
        nonlocal proposal
        proposal = original(*args)
        return proposal

    with patch.object(reader.body_grid, "propose", track):
        image, detected = d.detect(png, reader)
    used = bool(proposal and detected and detected == {
        (i,j): box for i,row in enumerate(proposal["boxes"]) for j,box in enumerate(row) if box
    })
    return image, detected, int(used)


def measure(datasets, runtime, history=False):
    sys.path.insert(0, str(runtime.resolve()))
    import third_integrity
    os.environ[third_integrity.STAMP_ENV] = third_integrity.DISABLED
    import second_reader as reader

    raw = (d.HERE / ("cuts41.json" if history else "cuts.json")).read_bytes()
    if history and sha256(raw).hexdigest() != "ac4443a12ee4a923f1e3fe446a640096506d5ff58fe789600950439c9d1316a9":
        raise ValueError("Changed collection 41 manual annotations")
    cuts = json.loads(raw)
    sample = history_sample if history else d.sample
    for folder, key, ref in sample(datasets):
        path = folder / "images" / (key + ".png")
        png = path.read_bytes()
        if sha256(png).hexdigest() != json.loads((folder / "images.json").read_bytes())[path.name]:
            raise ValueError("Changed source image")
        image, detected, used = locate(png, reader)
        size = reader.Image.open(BytesIO(png)).size
        scale = image.width // size[0]
        if scale < 1 or tuple(v * scale for v in size) != image.size:
            raise ValueError("Non-uniform scan scaling")
        manual = {p: [v * scale for v in b]
                  for p, b in d.annotated(ref, cuts.pop(key), size).items()}
        numeric = {(i, j) for i, row in enumerate(ref["cells"]) for j, text in enumerate(row)
                   if i >= ref["headerRows"] and j >= ref["labelColumns"] and d.amount(text) is not None}
        yield key, dict(counts(manual, detected, numeric), ruled=used)
    if cuts:
        raise ValueError("Unused annotations")


def run(datasets, runtime, history):
    command = [sys.executable, "-IBS", str(Path(__file__).resolve()),
               str(datasets), str(runtime), "--worker"]
    if history:
        command.append("--history41")
    return json.loads(subprocess.check_output(command, timeout=600))


def paired(datasets, base, candidate, history=False):
    if sha256((base / "second_reader.py").read_bytes()).hexdigest() != (
            "46533234d2c83fb9eac9bf88e245bbaaa3107c8d6970073b361bb7eaa1ff6717"):
        raise ValueError("Expected the 2.12.0 baseline")
    first = run(datasets, base, history)
    second = run(datasets, candidate, history)
    if first.keys() != second.keys() or len(first) != (7 if history else 12):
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
    cli.add_argument("--history41", action="store_true", help="Score all seven Census tables from collection 41")
    args = cli.parse_args()
    if args.worker:
        json.dump(dict(measure(args.datasets, args.base, args.history41)), sys.stdout)
    elif not args.candidate:
        cli.error("Pass both staged runtime directories")
    else:
        results = list(paired(args.datasets, args.base, args.candidate, args.history41))
        writer = csv.DictWriter(sys.stdout, fieldnames=results[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
