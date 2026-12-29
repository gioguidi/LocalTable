"""Replay a pair of staged checkouts against the locked public pilot, without Excel."""
from argparse import ArgumentParser, SUPPRESS
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

GROUPS = {"financial-test": 8, "scans-test": 8, "banks-test": 8, "history-test": 7, "textbook-test": 8}


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(project):
    source = project / "Tests/PublicFilings"
    root = project / "runtime"
    paths = [source / "benchmark.py", source / "independent.py", source / "replay.cjs",
             project / "Pane/test_pane.js", *root.rglob("*")]
    return {str(p.relative_to(project)): digest(p) for p in paths if p.is_file()}


def analysis_files():
    tests = Path(__file__).resolve().parents[1]
    paths = ("Architecture/paired.py", "PublicFilings/association.py",
             "PublicFilings/compare.py", "PublicFilings/independent.py")
    return {name: digest(tests / name) for name in paths}


def check_data(folder, n):
    hashes = json.loads((folder / "images.json").read_bytes())
    refs = json.loads((folder / "references.json").read_bytes())
    lock = {name: key for key, name in (line.split("  ", 1) for line in
            (folder / "LOCK.sha256").read_text().splitlines())}
    if (len(hashes) != n or set(hashes) != {key+".png" for key in refs}
            or any(Path(name).name != name or not name.endswith(".png") for name in hashes)):
        raise ValueError(f"Incomplete group {folder}")
    files = {"images/"+name: key for name, key in hashes.items()}
    for name in ("images.json", "references.json"):
        files[name] = digest(folder / name)
    manifests = {key: files[key] for key in ("images.json", "references.json")}
    if lock not in (files, manifests) or any(digest(folder / name) != key for name, key in files.items()):
        raise ValueError(f"Changed pilot input in {folder}")
    return hashes


def batch(project, source, out, *, groups=GROUPS):
    # Each reader has its own process and imports its own pane, verifier and converter.
    root = project / "runtime"
    sys.path[:0] = [str(root), str(project / "Tests/PublicFilings")]
    import benchmark
    import server
    import independent
    benchmark.check_runtime(root)
    if server.SCAN_SECONDS != 8:
        raise ValueError("Unexpected reader budget")
    hashes = check_data(source, groups[source.name])
    out.mkdir(parents=True)
    for name in ("images.json", "references.json", "LOCK.sha256"):
        shutil.copyfile(source / name, out / name)
    shutil.copytree(source / "images", out / "images")
    start = time.monotonic()
    sample = server.execute(root, "read", (root / "public/example.png").read_bytes(), 8)
    print("Preparation", round(time.monotonic()-start, 3), bool(sample.get("tables")), flush=True)
    benchmark.read_images(root, out, hashes)
    (out / "scores.json").write_text(json.dumps(independent.score(out), indent=2)+"\n")


def paired(base, candidate, work):
    readers = (base, candidate)
    before = list(map(inventory, readers))
    scoring = analysis_files()
    if any(r.get("Tests/PublicFilings/independent.py") != scoring["PublicFilings/independent.py"]
           for r in before):
        raise ValueError("Placement scorers differ")

    def assets(manifest):
        return {name: sha for name, sha in manifest.items()
                if name.startswith(("runtime/bin/", "runtime/ocr-vendor/", "runtime/third-vendor/"))
                or name.endswith(".onnx")}
    if before[0] == before[1] or assets(before[0]) != assets(before[1]):
        raise ValueError("Expected distinct readers with identical model and binary assets")
    locks = {}
    seen = set()
    for group, n in GROUPS.items():
        source = work / "datasets" / group
        hashes = set(check_data(source, n).values())
        if len(hashes) != n or seen & hashes:
            raise ValueError("Duplicate images")
        seen.update(hashes)
        locks[group] = digest(source / "LOCK.sha256")
    with (work / "freeze.json").open("x") as stream:
        json.dump({"datasets": locks, "readers": before, "scoring": scoring}, stream, sort_keys=True, indent=2)
    for repeat, names in enumerate((("baseline", "candidate"), ("reverse-a", "reverse-b"))):
        for i, group in enumerate(GROUPS):
            for j in range(2):
                k = (repeat+i+j) % 2
                print(names[k], group, flush=True)
                source = work / "datasets" / group
                if digest(source / "LOCK.sha256") != locks[group]:
                    raise ValueError("Pilot lock changed")
                subprocess.run([sys.executable, "-IBS", __file__, "--batch", readers[k],
                                source, work / names[k] / group], check=True)
        if before != list(map(inventory, readers)) or scoring != analysis_files():
            raise ValueError("Readers or scorers changed during run")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--batch", action="store_true", help=SUPPRESS)
    parser.add_argument("paths", type=Path, nargs=3, metavar="PATH",
                        help="Baseline checkout, candidate checkout, and work directory")
    args = parser.parse_args()
    (batch if args.batch else paired)(*(p.resolve() for p in args.paths))
