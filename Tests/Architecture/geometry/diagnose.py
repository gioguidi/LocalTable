"""Measure geometry effects with one fixed crop reader on twelve public tables."""
import argparse
from base64 import b64decode
from collections import Counter
import csv
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
from random import Random
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "Tests/PublicFilings"))
from independent import amount
sys.path.insert(0, str(HERE))
from trim import trimmed

# Ordered groups and digests of the two frozen manifests, references followed by images.
GROUPS = {
    "banks": "42ad7670de4b2e41d23301f56e7023bbf2f54376e17d05fa4caa3026e1055fbb",
    "financial": "ca37e07b07df73f5c9c37ed1c28284a11ca2a23aeb8f9a3192d7264cc368528b",
    "history": "0cc378d28a1a3da796eb5cdd4f5bec7f580c57f1ea9e776ec93f0f14523b60a4",
    "photos": "648d9d7c7c380cccda98b8a9605c642be17fea03dcc9d9d5942afc26105b1089",
    "scans": "d6a163738ea109cd1fc7ff8970cafdd645236cf9ae9215383f484aff28f9eb3b",
    "textbook": "4992b5c7d518335ec987f3b15cf8335f28636d3585e6fab491b5b2556d03090b",
}


def sample(datasets):
    rng = Random(300)
    for group in GROUPS:
        folder = datasets / (group + "-test")
        raw = (folder / "references.json").read_bytes()
        if sha256(raw + (folder / "images.json").read_bytes()).hexdigest() != GROUPS[group]:
            raise ValueError(f"{group} does not match the two collection 39 manifests")
        refs = json.loads(raw)
        for key in rng.sample(sorted(refs), 2):
            yield folder, key, refs[key]


def annotated(ref, cuts, size):
    """Expand manually labelled pixels. Coordinates link to reference row and heading."""
    w, h = size
    cols = cuts["columns"]
    offsets = cuts.get("columnDY", [0] * len(cols))
    labels = ref["labelColumns"]
    if len(cols) != len(cuts["headings"]) or len(cols) + labels != len(ref["cells"][0]):
        raise ValueError("Missing annotated column")
    boxes = {}
    for row, (top, bottom) in cuts["rows"].items():
        for j, ((left, right), dy) in enumerate(zip(cols, offsets, strict=True), labels):
            if not (0 <= left < right <= w and 0 <= top + dy < bottom + dy <= h
                    and ref["headerRows"] <= int(row) < len(ref["cells"])):
                raise ValueError("Invalid manual crop")
            boxes[int(row), j] = [left, top + dy, right, bottom + dy]
    return boxes


def match(manual, detected):
    """Keep only one-to-one physical overlaps. Text, digits, and indices play no role."""
    pairs = []
    for key, (x, y, end, foot) in manual.items():
        for slot, (l, t, r, b) in detected.items():
            overlap = max(0, min(end, r) - max(x, l)) * max(0, min(foot, b) - max(y, t))
            if 2 * overlap > (end - x) * (foot - y):
                pairs.append((key, slot))
    left = Counter(k for k, _ in pairs)
    right = Counter(s for _, s in pairs)
    return {k: s for k, s in pairs if left[k] == right[s] == 1}


def detect(png, reader):
    """Collect the 2.12 layout immediately before digit checks discard crop boxes."""
    job = subprocess.run([str(reader.HERE / "bin/LocalTableOCR"), "read"], input=png,
                         capture_output=True, check=True, timeout=60)
    data = json.loads(job.stdout)
    image = reader.Image.open(BytesIO(b64decode(data["scanPNG"]))).convert("L")
    tables = []

    def collect(source, table, *args, **kwargs):
        if source.size != image.size:
            raise ValueError("Unexpected coordinate system")
        tables.append(table.get("boxes") or [])

    with (patch.object(reader, "scan_one", collect),
          patch.object(reader.verify, "corroborate", return_value=None),
          patch.object(reader.verify, "review_grid_amounts", return_value=None)):
        reader.check(data)
    detected = {}
    if len(tables) == 1:
        detected = {(i, j): b for i, row in enumerate(tables[0]) for j, b in enumerate(row) if b}
    return image, detected


def read(image, boxes, crops):
    """Run the same Tesseract English single-line pass, without hints or retries."""
    with crops.line_reader() as api:
        result = {}
        for slot in sorted(boxes):
            crop = crops.prepare(image, boxes[slot])
            raw, _ = crops.recognize(api, crop)
            result[slot] = raw or ""
        return result


def digits(text):
    return "".join(c for c in text if c in "0123456789")


def compare(targets, links, automatic, manual, cropped):
    stats = Counter(targets=len(targets))
    for pos, target in targets.items():
        located = links.get(pos)
        paired = located is not None
        expected = amount(target)
        if expected is None:
            raise ValueError("Non-numeric target")
        fixed = amount(automatic.get(pos, "")) == expected
        physical = paired and amount(automatic[located]) == expected
        direct = amount(manual[pos]) == expected
        narrow = paired and amount(cropped[located]) == expected
        stats.update(fixed=fixed, paired=paired, linked=physical, manual=direct,
                     pairedManual=paired and direct, shifted=physical and located != pos,
                     gained=paired and direct and not physical, lost=physical and not direct,
                     manualDigits=digits(manual[pos]) == digits(target),
                     pairedAutoDigits=paired and digits(automatic[located]) == digits(target),
                     pairedManualDigits=paired and digits(manual[pos]) == digits(target),
                     pairedTrim=narrow, trimGained=narrow and not physical,
                     trimLost=physical and not narrow, trimFixed=amount(cropped.get(pos, "")) == expected,
                     pairedTrimDigits=paired and digits(cropped[located]) == digits(target))
    return stats


def evaluate(datasets, reader):
    cuts = json.loads((HERE / "cuts.json").read_bytes())
    with (ROOT / "docs/ACCURACY-2.16.csv").open(newline="") as stream:
        baseline = {r["case"]: r for r in csv.DictReader(stream) if r["build"] == "v2.12"}
    for folder, key, ref in sample(datasets):
        path = folder / "images" / (key + ".png")
        png = path.read_bytes()
        if sha256(png).hexdigest() != json.loads((folder / "images.json").read_bytes())[path.name]:
            raise ValueError("Image identity mismatch")
        image, detected = detect(png, reader)
        size = reader.Image.open(BytesIO(png)).size
        scale = image.width // size[0]
        if scale < 1 or tuple(v * scale for v in size) != image.size:
            raise ValueError("Non-uniform scan scaling")
        automatic = read(image, detected, reader.crops)
        cropped = read(image, {p: trimmed(image, b) for p, b in detected.items()}, reader.crops)
        manual = {pos: [v * scale for v in box]
                  for pos, box in annotated(ref, cuts.pop(key), size).items()}
        links = match(manual, detected)
        direct = read(image, manual, reader.crops)
        targets = {(i, j): t for i, row in enumerate(ref["cells"])
                   for j, t in enumerate(row) if i >= ref["headerRows"]
                   and j >= ref["labelColumns"] and amount(t) is not None}
        if not targets.keys() <= manual.keys() or len(targets) != int(baseline[key]["amounts"]):
            raise ValueError("Reference mismatch")
        stats = compare(targets, links, automatic, direct, cropped)
        stats["released"] = int(baseline[key]["placed"])
        yield {"case": key, **stats}
    if cuts:
        raise ValueError("Unused annotations")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("datasets", type=Path)
    cli.add_argument("--runtime", type=Path, default=ROOT / "dist/pane/stage")
    args = cli.parse_args()
    if sha256((args.runtime / "second_reader.py").read_bytes()).hexdigest() != (
            "46533234d2c83fb9eac9bf88e245bbaaa3107c8d6970073b361bb7eaa1ff6717"):
        cli.error("Use a staged v2.12.0 reader")
    sys.path.insert(0, str(args.runtime.resolve()))
    import third_integrity
    os.environ[third_integrity.STAMP_ENV] = third_integrity.DISABLED
    import second_reader

    rows = list(evaluate(args.datasets, second_reader))
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
