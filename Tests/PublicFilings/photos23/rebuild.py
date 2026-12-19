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
    "photos": "29a81e471ed2d15c68c54060f4330ddc30a11ad759c8e61f148261df7bef9e79",
    "textbook": "ae45712d93ee9633000f1392e1e59ae5eb0c61ea3385c2e0d89cd277c5f4d2e2",
}
LOCKS = {
    "photos-dev": "20ae962cca4872559ee0329f70dc3b6ea38863717afdf8b3a4888a2ffa4e046b",
    "photos-test": "cd5ddf91d7d1a8bfd2503ea9594d9a0942314135234a5b778c3336dbdd150f3e",
    "textbook-dev": "6273585f6d4c2b3832029dbff84506f5af0656dda1053eebc5016b6d0dea030a",
    "textbook-test": "816cab8afc837800b650205cd9eccbf509a87afea02704c7b0a8e207a1507b6d",
}


def manifest(kind):
    path = HERE / (kind + ".json")
    if digest(path) != MANIFESTS[kind]:
        raise ValueError(f"{kind} reference manifest changed.")
    return json.loads(path.read_bytes())


def prepare(group, sources, work):
    kind, part = group.split("-")
    data = manifest(kind)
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
            item = case if kind == "photos" else data["books"][case["book"]]
            if Path(item["file"]).name != item["file"] or Path(name).name != name or name in refs:
                raise ValueError("Expected unique cases with plain filenames.")
            source = sources / item["file"]
            if source not in checked:
                checked[source] = digest(source)
            if checked[source] != item["sha256"]:
                raise ValueError(f"Source changed for {name}. Use the pinned edition.")
            image = out / "images" / (name + ".png")
            if kind == "photos":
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
        for filename, contents in (("references.json", refs), ("images.json", hashes)):
            (out / filename).write_text(json.dumps(contents, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        lock = out / "LOCK.sha256"
        inputs = ["images.json", "references.json"] + ["images/" + name for name in sorted(hashes)]
        lock.write_text("".join(f"{digest(out / name)}  {name}\n" for name in inputs))
        if digest(lock) != LOCKS[group]:
            raise ValueError(f"{group} differs from the original locked inputs.")
        out.rename(work)
    return hashes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=LOCKS)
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
