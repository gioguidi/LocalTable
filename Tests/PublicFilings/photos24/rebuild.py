"""Prepare a fixed, offline set of public table images without invoking OCR."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "independent"))
try:
    from prepare import crop, digest
finally:
    sys.path.pop(0)

MANIFESTS = {
    "photos": "0b1e1cf0079a0248aac20f446e65d78201dd6bd01612e0797b72b15a574e7868",
    "textbook": "126c48ffd0f4d0ffbcc17bbd50b4ee0a38173dd017af8cba0133d319af53d6a4",
}
LOCKS = {
    "photos-dev": "32e0e49ad70a8a977e324d9cea4b438b51a61bbc1e0a7f0851c38113c90c5313",
    "photos-test": "e7214e457b8137d0fdf0bf186b4f3ec464f17f420d0da04e8c170c82958be438",
    "photos-reserve": "a1c84f46ab50891250c41726059505673d09aef0c03b651c1709aae06bcce86f",
    "textbook-dev": "51cc968cd5051fb5f9993c961845a4407360a36e529845c1155e39c0b9203031",
    "textbook-test": "14fd4812c1330eee16ca66bda4a27b34078482f59acc1015b34a8ec1a7f1301a",
    "textbook-reserve": "17371ae3ee804843a0a4afb35b9cd812e404cbf74bb7c129b33672fc9ef688cb",
}


def manifest(kind):
    expected = MANIFESTS[kind]
    raw = (HERE / (kind + ".json")).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"{kind} reference manifest changed.")
    return json.loads(raw)


def plan(group):
    """Recreate the pinned inputs without opening images, PDFs, or reader output."""
    expected = LOCKS[group]
    kind, part = group.split("-")
    data = manifest(kind)
    jobs, refs, hashes = [], {}, {}
    for case in data["tables"]:
        if case["part"] != part:
            continue
        name = case["key"]
        item = case if kind == "photos" else data["books"][case["book"]]
        if name in refs or any(Path(s).name != s or not s for s in (name, item["file"])):
            raise ValueError("Expected unique cases with plain filenames.")
        if kind == "photos":
            ref = dict(source=data["source"], file=item["file"])
        else:
            ref = dict(source=item["url"], page=case["page"])
        refs[name] = dict(ref, headerRows=case["headerRows"], labelColumns=case["labelColumns"],
                          cells=case["cells"])
        hashes[name + ".png"] = case["png"]
        jobs.append((item, case))

    metadata = {}
    for name, doc in (("images.json", hashes), ("references.json", refs)):
        metadata[name] = (json.dumps(doc, indent=2, ensure_ascii=False) + "\n").encode()
    lock = "".join(f"{hashlib.sha256(raw).hexdigest()}  {name}\n" for name, raw in metadata.items())
    lock += "".join(f"{hashes[name]}  images/{name}\n" for name in sorted(hashes))
    if hashlib.sha256(lock.encode()).hexdigest() != expected:
        raise ValueError(f"{group} differs from the original locked inputs.")
    metadata["LOCK.sha256"] = lock.encode()
    return jobs, metadata


def prepare(group, sources, work):
    if work.exists() or work.is_symlink():
        raise ValueError("Use a new output directory.")
    jobs, metadata = plan(group)
    checked = {}
    for item, case in jobs:
        source = sources / item["file"]
        if source not in checked:
            checked[source] = digest(source)
        if checked[source] != item["sha256"]:
            raise ValueError(f"Source changed for {case['key']}. Use the pinned edition.")

    work.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=work.parent) as tmp:
        out = Path(tmp) / "prepared"
        (out / "images").mkdir(parents=True)
        for item, case in jobs:
            source = sources / item["file"]
            image = out / "images" / (case["key"] + ".png")
            if "book" in case:
                crop(source, case, image)
            else:
                x, y, w, h = map(str, case["crop"])
                subprocess.run(["/usr/bin/sips", "-s", "format", "png", "-c", h, w, "--cropOffset", y, x,
                                source, "--out", image], check=True, timeout=30, stdout=subprocess.DEVNULL)
            if digest(image) != case["png"]:
                raise ValueError(f"Image differs for {case['key']}. Check sips and Poppler versions.")
        for name, raw in metadata.items():
            (out / name).write_bytes(raw)
        out.rename(work)
    return len(jobs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=LOCKS)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    try:
        count = prepare(args.group, args.sources.resolve(), args.work.absolute())
        print(f"Verified {count} {args.group} images.")
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
