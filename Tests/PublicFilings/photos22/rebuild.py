"""Prepare a fixed, offline set of public table images without invoking OCR."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "independent"))
try:
    from prepare import crop, digest, run
finally:
    sys.path.pop(0)

MANIFESTS = {
    "camera": "4a8f43c70cb4319412fa772c809e61365ae419d13c4730edd05c781732b4b8b2",
    "education": "16f53bbe3108882cad5b76b2082e5bee1011ec494ac859ceece576cb6707d451",
    "camera-final": "5e4b209fa70b0560cdd2972fd65b38265e54eef0cc1f355c9292c8936e8198ce",
    "education-final": "6f35247e838f55b0c3260931800147389abf042c6c44b0c57e889ec7aa2f3533",
}
GROUP_SIZES = {"dev": 16, "blind": 24, "final": 30}


def manifest(kind):
    path = HERE / (kind + ".json")
    if digest(path) != MANIFESTS[kind]:
        raise ValueError(f"{kind} reference manifest changed.")
    return json.loads(path.read_bytes())


def prepare(group, sources, work):
    kind, part = group.split("-")
    data = manifest(group if part == "final" else kind)
    if work.exists():
        raise ValueError("Use a new output directory.")
    work.parent.mkdir(parents=True, exist_ok=True)
    checked, hashes, refs = {}, {}, {}
    with TemporaryDirectory(dir=work.parent) as tmp:
        out = Path(tmp) / "prepared"
        (out / "images").mkdir(parents=True)
        for case in data["tables"]:
            if case["part"] != part:
                continue
            name = case["key"]
            item = case if kind == "camera" else data["books"][case["book"]]
            if Path(item["file"]).name != item["file"] or Path(name).name != name or name in refs:
                raise ValueError("Expected unique cases with plain filenames.")
            source = sources / item["file"]
            if source not in checked:
                checked[source] = digest(source)
            if checked[source] != item["sha256"]:
                raise ValueError(f"Source changed for {name}. Use the pinned edition.")
            image = out / "images" / (name + ".png")
            if kind == "camera":
                x, y, w, h = map(str, case["crop"])
                subprocess.run(["sips", "-s", "format", "png", "-c", h, w, "--cropOffset", y, x,
                                source, "--out", image], check=True, timeout=30, stdout=subprocess.DEVNULL)
                ref = dict(source=data["source"], file=source.name)
            else:
                crop(source, case, image)
                ref = dict(source=item["url"], page=case["page"])
            hashes[image.name] = digest(image)
            if hashes[image.name] != case["png"]:
                raise ValueError(f"Image differs for {name}. Check sips and Poppler versions.")
            refs[name] = dict(ref, headerRows=case["headerRows"], labelColumns=case["labelColumns"],
                              cells=case["cells"])
        if len(refs) != GROUP_SIZES[part]:
            raise ValueError("Incomplete case list.")
        for filename, contents in (("references.json", refs), ("images.json", hashes)):
            (out / filename).write_text(json.dumps(contents, indent=2, ensure_ascii=False) + "\n")
        out.rename(work)
    return hashes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=[f"{kind}-{part}" for kind in ("camera", "education")
                                          for part in GROUP_SIZES])
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--run", action="store_true", help="Also run the local reader and fixed-position scorer")
    parser.add_argument("--root", type=Path, default=HERE.parents[2] / "dist/pane/stage")
    args = parser.parse_args()
    try:
        files = prepare(args.group, args.sources.resolve(), args.work.resolve())
        print(f"Verified {len(files)} {args.group} images.")
        if args.run:
            run(args.root.resolve(), args.work.resolve(), files)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
