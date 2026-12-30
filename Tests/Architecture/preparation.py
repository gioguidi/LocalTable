"""Replay public images while Vision preparation finishes or stays busy.

Run once per archived reader. Only the preparation lock is simulated. Never
read the clipboard, start Excel, or mix these cases into accuracy estimates.
"""
import argparse
import json
from pathlib import Path
import sys
import threading
import time


def main(project, datasets):
    root = project / "runtime"
    sys.path[:0] = [str(root), str(project / "Tests/PublicFilings"), str(Path(__file__).parent)]
    import benchmark
    import independent
    import paired
    import server

    benchmark.check_runtime(root)
    sample = server.execute(root, "read", (root / "public/example.png").read_bytes(), 8)
    if not sample.get("tables"):
        raise RuntimeError("Unable to warm reader")
    for folder in sorted(datasets.glob("*-test")):
        hashes = paired.check_data(folder, 8)
        name = min(hashes, key=hashes.get)
        ref = json.loads((folder / "references.json").read_bytes())[Path(name).stem]
        body = (folder / "images" / name).read_bytes()
        for mode in ("finishing", "busy"):
            if not server._preparing.acquire(timeout=185):
                raise TimeoutError("Reader still preparing")
            timer = threading.Timer(.30, server._preparing.release) if mode == "finishing" else None
            try:
                if timer:
                    timer.start()
                start = time.monotonic()
                result = server.execute(root, "read", body, 8)
                seconds = round(time.monotonic()-start, 3)
            finally:
                if timer:
                    timer.join()
                else:
                    server._preparing.release()
            result.pop("preview", None)
            tables = result.get("tables", [])
            record = {"result": result}
            if tables:
                record.update(benchmark.replay(root, result))
            stats = independent.evaluate(ref, record)
            print(json.dumps(dict(mode=mode, image=name, seconds=seconds, tables=len(tables),
                                  fallback=sum(bool(t.get("fallback")) for t in tables),
                                  typed=stats["typed"], targets=stats["amounts"],
                                  writes=stats["attempts"], flags=stats["typedOrange"])), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("datasets", type=Path)
    args = parser.parse_args()
    main(args.project.resolve(), args.datasets.resolve())
