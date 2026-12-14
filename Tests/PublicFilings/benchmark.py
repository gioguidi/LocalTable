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


def read(root, work):
    import server

    images = json.loads((work / "images.json").read_text())
    expected = {name + ".png" for name in json.loads((HERE / "layout.json").read_text())}
    if set(images) != expected:
        sys.exit("Unexpected image list. Run prepare.py again.")
    output = work / "outputs"
    output.mkdir(exist_ok=True)
    run = uuid4().hex
    for name, sha in images.items():
        body = (work / "images" / name).read_bytes()
        if not body.startswith(b"\x89PNG\r\n\x1a\n") or hashlib.sha256(body).hexdigest() != sha:
            sys.exit(f"Modified image {name}. Run prepare.py again.")
        start = time.monotonic()
        try:
            result = server.execute(root, "read", body, 5)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            result = {"error": type(error).__name__}
        seconds = round(time.monotonic() - start, 3)
        result.pop("preview", None)
        result.pop("pagePreviews", None)
        record = {"run": run, "image": name, "sha256": sha, "readSeconds": seconds, "result": result}
        if result.get("tables"):
            response = subprocess.run(["node", HERE / "replay.cjs", sys.executable, root],
                                      input=json.dumps(result).encode(), check=True,
                                      stdout=subprocess.PIPE, timeout=60)
            record.update(json.loads(response.stdout))
        (output / Path(name).with_suffix(".json")).write_text(json.dumps(record, ensure_ascii=False))
        print(name, seconds, result.get("error", record.get("automatic", {}).get("level", "no table")),
              flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path)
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
    for script in ("pane.js", "taskpane.html", "policy.js", "validation.js"):
        if (PROJECT / "Pane/public" / script).read_bytes() != (root / "public" / script).read_bytes():
            sys.exit(f"Runtime {script} differs from this checkout. Restage or use the matching release.")
    print("Third reader enabled:", (root / "third-vendor/.ready").is_file())
    read(root, args.work)


if __name__ == "__main__":
    main()
