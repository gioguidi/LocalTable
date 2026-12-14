"""Render only SHA-256 verified reports. Network access requires --download."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(path, info, download):
    if download and not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=path.parent) as temp:
            candidate = Path(temp) / "download.pdf"
            subprocess.run(["curl", "-q", "-fsSL", "--proto", "=https", "--proto-redir", "=https",
                            "--max-time", "120", "--max-filesize", "67108864", "--output",
                            str(candidate), info["url"]], check=True)
            verify(candidate, info, False)
            candidate.replace(path)
    if not path.is_file():
        raise SystemExit(f"Missing {path}. Supply the pinned file or opt in with --download.")
    if digest(path) != info["sha256"]:
        raise SystemExit(f"Wrong SHA-256 for {path}. Check the original source before continuing.")


def render(pdf, spec, target, dpi):
    page = spec["page"]
    if "crop" in spec:
        x, y, width, height = map(str, spec["crop"])
        subprocess.run(["pdftoppm", "-png", "-singlefile", "-r", str(dpi), "-f", str(page),
                        "-l", str(page), "-x", x, "-y", y, "-W", width, "-H", height,
                        str(pdf), str(target.with_suffix(""))], check=True)
    else:
        import pymupdf

        with pymupdf.open(pdf) as document:
            pixmap = document[page-1].get_pixmap(clip=pymupdf.Rect(spec["rect"]), dpi=dpi, alpha=False)
            pixmap.save(str(target))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", required=True, type=Path)
    sets = parser.add_mutually_exclusive_group()
    sets.add_argument("--holdout", action="store_true", help="Render the five additional excerpts only")
    sets.add_argument("--issuers", action="store_true", help="Use only the Amazon and Microsoft excerpts")
    parser.add_argument("--sources", type=Path, help="PDF cache, defaults to WORK/sources")
    parser.add_argument("--download", action="store_true", help="Fetch missing public reports over HTTPS")
    args = parser.parse_args()
    cache = args.sources or args.work / "sources"
    fixtures = HERE / ("holdout" if args.holdout else "issuers" if args.issuers else "")
    cases = json.loads((fixtures / "cases.json").read_text())
    sources = json.loads((HERE / "sources.json").read_text())
    for name in dict.fromkeys(spec["pdf"] for spec in cases.values()):
        verify(cache / name, sources[name], args.download)

    images = args.work / "images"
    images.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for name, spec in cases.items():
        variants = [(name, spec["dpi"])]
        if "rect" in spec:
            variants.append(("low-" + name, 85))
        for slug, dpi in variants:
            target = images / (slug + ".png")
            render(cache / spec["pdf"], spec, target, dpi)
            hashes[target.name] = digest(target)
    (args.work / "images.json").write_text(json.dumps(hashes, indent=2) + "\n")
    print(f"Rendered {len(hashes)} PNG files in {images}.")
    expected = json.loads((fixtures / "image-hashes.json").read_text())
    if hashes != expected:
        print("Rendering differs from the reference set. Check the PDF tools and images before comparing scores.")
    else:
        print("Every PNG matches the reference set byte for byte.")


if __name__ == "__main__":
    main()
