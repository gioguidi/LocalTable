"""Prepare a fixed, offline set of public table images without invoking OCR."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "independent"))
try:
    from prepare import crop, digest
finally:
    sys.path.pop(0)


class PinnedSets:
    """Rebuild one release from its manifests and locked output hashes."""

    def __init__(self, directory, manifests, locks):
        self.directory = directory
        self.manifests = manifests
        self.locks = locks

    def manifest(self, kind):
        expected = self.manifests[kind]
        raw = (self.directory / (kind + ".json")).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f"{kind} reference manifest changed.")
        return json.loads(raw)

    def plan(self, group):
        """Recreate the pinned inputs without opening images, PDFs, or reader output."""
        expected = self.locks[group]
        kind, part = group.split("-")
        data = self.manifest(kind)
        jobs, refs, hashes = [], {}, {}
        for case in data["tables"]:
            if case["part"] != part:
                continue
            name = case["key"]
            item = case if kind == "photos" else data["books"][case["book"]]
            if item.get("directory", "") not in ("", "english_all-line", "chinese_all-line"):
                raise ValueError("Unknown photograph directory.")
            if name in refs or any(not s or s == ".." or Path(s).name != s for s in (name, item["file"])):
                raise ValueError("Expected unique cases with plain filenames.")
            if kind == "photos":
                ref = dict(source=item.get("source", data["source"]), file=item["file"])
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

    def prepare(self, group, sources, work):
        if work.exists() or work.is_symlink():
            raise ValueError("Use a new output directory.")
        jobs, metadata = self.plan(group)
        inputs = [(sources / item.get("directory", "") / item["file"], item, case) for item, case in jobs]
        checked = {}
        for source, item, case in inputs:
            if source not in checked:
                checked[source] = digest(source)
            if checked[source] != item["sha256"]:
                raise ValueError(f"Source changed for {case['key']}. Use the pinned edition.")

        work.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=work.parent) as tmp:
            out = Path(tmp) / "prepared"
            (out / "images").mkdir(parents=True)
            for source, _, case in inputs:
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

    def main(self):
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("group", choices=self.locks)
        parser.add_argument("--sources", type=Path, required=True)
        parser.add_argument("--work", type=Path, required=True)
        args = parser.parse_args()
        try:
            count = self.prepare(args.group, args.sources.resolve(), args.work.absolute())
            print(f"Verified {count} {args.group} images.")
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            sys.exit(str(error))
