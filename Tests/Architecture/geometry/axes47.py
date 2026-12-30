"""Measure four combinations of automatic and annotated cuts on collection 47.

This diagnostic runs one fixed Tesseract pass on full rectangular grids.
It never chooses a layout from its scores or sends references to the add-in.
"""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "PublicFilings"
sys.path[:0] = [str(HERE), str(HERE.parent), str(DATA)]
import compare_boxes
import diagnose
import impact
import paired

GROUPS = {"financial": "filings", "international": "international", "textbook": "textbooks",
          "history": "history", "banks": "banks", "photos": "photos"}


def boxes(xs, ys):
    if not xs or not ys:
        return {}
    if any(type(n) is not int or n < 0 for n in xs+ys) or any(
            axis[0] or len(axis) < 2 or any(a >= b for a,b in zip(axis, axis[1:]))
            for axis in (xs, ys)):
        raise ValueError("Invalid boundaries")
    return {(r, c): [l, t, right, bottom] for r, (t, bottom) in enumerate(zip(ys, ys[1:]))
            for c, (l, right) in enumerate(zip(xs, xs[1:]))}


def predict(image, grid):
    """First pixel projection on the input PNG. Never consult the annotations."""
    mask = grid.ink_grid._mask(image)
    for height, bands in grid.ink_grid._lines(mask):
        strips = grid.ink_grid._strips(mask, height, bands)
        if len(strips) < 3:
            continue
        xs = grid._lanes(strips, height, image.width)
        ys = [0]+[(a+b)//2 for (_,a,_), (b,_,_) in zip(strips, strips[1:])]+[image.height]
        return xs, ys
    return None, None


def read(image, regions, reader, server):
    if not regions:
        return {}
    texts = diagnose.read(image, regions, reader.crops)
    last_row, last_column = max(regions)
    cells = [[texts[r, c] for c in range(last_column+1)] for r in range(last_row+1)]
    body = json.dumps(dict(cells=cells, numbers="automatic", redacted=[[]])).encode()
    payload = server.execute(reader.HERE, "convert", body, 5)
    if not payload.get("values") or not payload.get("percent"):
        raise ValueError("Conversion failed")
    return {"automatic": {"payload": payload, "orange": []}}


def evaluate(image, ref, cuts, grid, reader, server):
    x, y = predict(image, grid)
    mx, my = [0, *cuts["x"], image.width], [0, *cuts["y"], image.height]
    if len(my)-1 != len(ref["cells"]) or any(len(row) != len(mx)-1 for row in ref["cells"]):
        raise ValueError("Annotation shape differs from reference")
    regions = dict(pixel=boxes(x, y), manualRows=boxes(x, my),
                   manualColumns=boxes(mx, y), manualBoth=boxes(mx, my))
    records = {name: read(image, cells, reader, server) for name, cells in regions.items()}
    numeric = {(i, j) for i, row in enumerate(ref["cells"]) for j, v in enumerate(row)
               if i >= ref["headerRows"] and j >= ref["labelColumns"] and diagnose.amount(v) is not None}
    result = compare_boxes.counts(regions["manualBoth"], regions["pixel"], numeric)
    result.update(foundRows=int(bool(y)), foundColumns=int(bool(x)),
                  rowCountMatch=int(bool(y) and len(y) == len(my)),
                  columnCountMatch=int(bool(x) and len(x) == len(mx)))
    correct = {key: impact.correct_cells(ref, rec)[0] for key, rec in records.items()}
    result.update({key: len(slots) for key, slots in correct.items()})
    for key in ("manualRows", "manualColumns", "manualBoth"):
        result[key+"Lost"] = len(correct["pixel"]-correct[key])
    return result


def run(datasets, runtime):
    sys.path[:0] = [str(runtime)]
    import second_reader as reader
    import physical_grid
    import server
    if reader.HERE != runtime or Path(physical_grid.__file__).parent != runtime:
        raise ValueError("Use the frozen trial runtime")
    frozen = json.loads((datasets.parent / "freeze.json").read_bytes())["readers"][2]
    if paired.inventory(runtime.parent) != frozen:
        raise ValueError("Reader differs from the comparison")
    for group, name in GROUPS.items():
        folder = datasets / (group+"-test")
        labels = json.loads((HERE / "cuts47" / (name+".json")).read_bytes())
        paired.check_data(folder, 8)
        refs = json.loads((folder / "references.json").read_bytes())
        if (labels["lockSha256"] != paired.digest(folder / "LOCK.sha256")
                or refs.keys() != labels["tables"].keys()):
            raise ValueError("Mismatched geometry labels")
        for key in sorted(refs):
            with reader.Image.open(folder / "images" / (key+".png")) as png:
                if "A" in png.getbands() or "transparency" in png.info:
                    raise ValueError("Expected opaque images")
                im = png.convert("L")
            scores = evaluate(im, refs[key], labels["tables"][key], physical_grid, reader, server)
            yield dict(group=group, case=key, **scores)
    if paired.inventory(runtime.parent) != frozen:
        raise ValueError("Reader changed during the experiment")


def report(path):
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    for group, name in GROUPS.items():
        ids = json.loads((HERE / "cuts47" / (name+".json")).read_bytes())["tables"]
        if Counter(row["case"] for row in rows if row["group"] == group) != Counter(ids.keys()):
            raise ValueError(f"Missing or duplicate cases for {group}")
    if len(rows) != 48 or sum(int(r["targets"]) for r in rows) != 1282:
        raise ValueError("Unexpected sample")
    keys = list(rows[0])[2:]
    print("Group", "images", *keys)
    for group in [*GROUPS, "all", "both-axes", "missing-axis"]:
        subset = [r for r in rows if group == r["group"] or group == "all"
                  or group == ("both-axes" if r["foundColumns"] == r["foundRows"] == "1"
                               else "missing-axis")]
        print(group, len(subset), *(sum(int(r[k]) for r in subset) for k in keys))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--report", type=Path)
    cli.add_argument("paths", type=Path, nargs="*")
    args = cli.parse_args()
    if args.report and not args.paths:
        report(args.report)
        sys.exit(0)
    if args.report or len(args.paths) != 2:
        cli.error("Supply DATASETS TRIAL_RUNTIME or --report CSV")
    for i, row in enumerate(run(*(p.resolve() for p in args.paths))):
        if i == 0:
            writer = csv.DictWriter(sys.stdout, fieldnames=row, lineterminator="\n")
            writer.writeheader()
        writer.writerow(row)
        sys.stdout.flush()
