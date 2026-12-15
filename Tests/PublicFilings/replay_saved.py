"""Check conversion, flags and insertion decisions with OCR and time budgets held fixed."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import benchmark


def replay(work, root):
    images = json.loads((work / "images.json").read_text())
    if not images:
        raise ValueError("No images to replay.")
    changes = {}
    runs = set()
    for name, digest in images.items():
        if Path(name).name != name or not name.endswith(".png"):
            raise ValueError("Expected a PNG filename.")
        saved = json.loads((work / "outputs" / Path(name).with_suffix(".json")).read_text())
        runs.add(saved["run"])
        if (name != saved["image"] or digest != saved["sha256"] or
                digest != hashlib.sha256((work / "images" / name).read_bytes()).hexdigest()):
            raise ValueError(f"Image identity mismatch for {name}.")
        if not saved["result"].get("tables"):
            raise ValueError(f"No saved table to replay for {name}.")
        result = benchmark.replay(root, saved["result"])
        diff = [f"{mode}.{key}" for mode in ("automatic", "us")
                for key in ("request", "payload", "orange", "level", "writes")
                if result[mode][key] != saved[mode][key]]
        if diff:
            changes[name] = diff
    if len(runs) != 1:
        raise ValueError("Expected a single complete run per directory.")
    return {"images": len(images), "changes": changes}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=benchmark.PROJECT / "dist/pane/stage")
    parser.add_argument("work", type=Path, nargs="+")
    args = parser.parse_args()
    benchmark.check_runtime(args.root.resolve())
    changed = False
    for work in args.work:
        report = replay(work, args.root.resolve())
        print(json.dumps({str(work): report}), flush=True)
        changed |= bool(report["changes"])
    sys.exit(int(changed))
