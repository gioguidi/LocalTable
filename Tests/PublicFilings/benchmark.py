"""Run the offline reader, then replay the pane against a simulated Excel host."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
from uuid import uuid4

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]


def read(root, work, *, holdout=False, issuers=False):
    images = json.loads((work / "images.json").read_text())
    if holdout and issuers:
        raise ValueError("Choose one of --holdout or --issuers.")
    fixtures = HERE / ("holdout" if holdout else "issuers" if issuers else "")
    expected = {name + ".png" for name in json.loads((fixtures / "layout.json").read_text())}
    if set(images) != expected:
        sys.exit("Unexpected image list. Use the same --work and dataset (--holdout, --issuers, or neither) as prepare.py.")
    read_images(root, work, images)


def read_images(root, work, images):
    """Send only image bytes to recognition. Replay the same pane for every dataset."""
    import server

    output = work / "outputs"
    output.mkdir(exist_ok=True)
    run = uuid4().hex
    for name, sha in images.items():
        body = (work / "images" / name).read_bytes()
        if not body.startswith(b"\x89PNG\r\n\x1a\n") or hashlib.sha256(body).hexdigest() != sha:
            sys.exit(f"Modified image {name}. Run prepare.py again.")
        # A timed-out image still counts, including its fallback. Don't let
        # its model warmup force the rest of the suite into fallback too.
        if not server._preparing.acquire(timeout=185):
            raise TimeoutError("Vision did not finish preparing between images.")
        server._preparing.release()
        start = time.monotonic()
        try:
            result = server.execute(root, "read", body, 8)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            result = {"error": type(error).__name__}
        seconds = round(time.monotonic() - start, 3)
        result.pop("preview", None)
        result.pop("pagePreviews", None)
        record = {"run": run, "image": name, "sha256": sha, "readSeconds": seconds, "result": result}
        if result.get("tables"):
            record.update(replay(root, result))
        (output / Path(name).with_suffix(".json")).write_text(json.dumps(record, ensure_ascii=False))
        print(name, seconds, result.get("error", record.get("automatic", {}).get("level", "no table")),
              flush=True)


def replay(root, result):
    response = subprocess.run(["node", HERE / "replay.cjs", sys.executable, root],
                              input=json.dumps(result).encode(), check=True,
                              stdout=subprocess.PIPE, timeout=60)
    return json.loads(response.stdout)


def check_runtime(root):
    sys.path.insert(1, str(PROJECT / "Pane"))
    import integrity
    for name in integrity.MODULES:
        if (PROJECT / "Pane" / name).read_bytes() != (root / name).read_bytes():
            sys.exit(f"Runtime {name} differs from this checkout. Restage or use the matching release.")
    for script in (*integrity.SCRIPTS, "taskpane.html"):
        source = integrity.pane_html() if script == "taskpane.html" else (PROJECT / "Pane/public" / script).read_bytes()
        if source != (root / "public" / script).read_bytes():
            sys.exit(f"Runtime {script} differs from this checkout. Restage or use the matching release.")
    print("Third reader enabled:", (root / "third-vendor/.ready").is_file())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path)
    sets = parser.add_mutually_exclusive_group()
    sets.add_argument("--holdout", action="store_true", help="Read the seven holdout images only")
    sets.add_argument("--issuers", action="store_true", help="Use only the Amazon and Microsoft excerpts")
    parser.add_argument("--root", type=Path, default=PROJECT / "dist/pane/stage")
    parser.add_argument("--convert", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    root = args.root.expanduser().resolve()
    if not (root / "bin/LocalTableOCR").is_file() or not (root / "server.py").is_file():
        parser.error("Choose a staged or installed LocalTable runtime with --root.")
    sys.path.insert(0, str(root))
    if args.convert:
        import server
        print(json.dumps(server.execute(root, "convert", sys.stdin.buffer.read(), 5)))
        return
    if not args.work:
        parser.error("Missing --work. Use the same directory as prepare.py.")
    check_runtime(root)
    read(root, args.work, holdout=args.holdout, issuers=args.issuers)


if __name__ == "__main__":
    main()
