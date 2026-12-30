"""Reproduce the 47th collection with the decimal-comma extractor from collection 45."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from international45.rebuild import digest, encode, grid_digest, render

MANIFEST = HERE / "international-test.json"


def rebuild(sources, work, manifest=MANIFEST):
    data = json.loads(manifest.read_bytes())
    if work.exists() or work.is_symlink():
        raise ValueError("Choose a fresh output folder")
    for key, report in data["reports"].items():
        pdf = sources / (key + ".pdf")
        if not pdf.is_file() or digest(pdf) != report["sha256"]:
            raise ValueError(f"Missing or changed {pdf.name}. Check {report['url']}")
    work.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=work.parent) as tmp:
        stage = Path(tmp) / "prepared"
        (stage / "images").mkdir(parents=True)
        hashes, refs = {}, {}
        for spec in data["cases"]:
            key = spec["issuer"]
            pdf = sources / (key + ".pdf")
            name, ref, sha = render(pdf, data["reports"][key], spec, stage, data["dpi"])
            if grid_digest(ref["printedCells"]) != spec["gridSha256"]:
                raise ValueError(f"Different source grid for {name}")
            if sha != spec["pngSha256"]:
                raise ValueError(f"Different rendering for {name}. Check Poppler and fonts.")
            refs[name] = ref
            hashes[name + ".png"] = sha
        for filename, content in (("images.json", hashes), ("references.json", refs)):
            path = stage / filename
            path.write_bytes(encode(content))
            if digest(path) != data["files"][filename]:
                raise ValueError(f"Changed output for {filename}")
        lock = "".join(f"{sha}  {name}\n" for name, sha in data["files"].items())
        (stage / "LOCK.sha256").write_text(lock)
        stage.rename(work)
    return len(hashes)


def main(manifest=MANIFEST):
    cli = argparse.ArgumentParser(description=f"Rebuild {manifest.parent.name} from public PDFs.")
    cli.add_argument("--set", choices=("international-test",), default="international-test")
    cli.add_argument("--sources", type=Path, required=True)
    cli.add_argument("--work", type=Path, required=True)
    args = cli.parse_args()
    print(f"Verified {rebuild(args.sources, args.work, manifest)} public tables.")


if __name__ == "__main__":
    main()
