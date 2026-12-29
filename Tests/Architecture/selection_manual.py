"""Simulate explicit column and spacer choices on the first candidate pass only."""
import csv
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "PublicFilings")]
from selection import GROUPS
import benchmark
import compare
import impact


def assess(ref, payload):
    preview = {"automatic": {"orange": [], "payload": payload}}
    correct, _ = impact.correct_cells(ref, preview)
    typed = {(r, c) for r, row in enumerate(payload["values"]) for c, x in enumerate(row)
             if r >= ref["headerRows"] and c >= ref["labelColumns"] and type(x) in (float, int)}
    return correct, typed - correct


def choices(root, work):
    benchmark.check_runtime(root)
    for group in GROUPS:
        folder = work / "candidate" / group
        refs, _, scores = compare.load(folder)
        for key, ref in sorted(refs.items()):
            d = compare.read(folder / "outputs" / (key+".json"))
            payload = d.get("automatic", {}).get("payload", {})
            widths = [len(t["cells"][0]) for t in d["result"].get("tables", [])]
            if not (len(widths) > 1 and len(set(widths)) == 1) and not any(
                    r.get("ambiguous") or r.get("groupingReview") for r in payload.get("reports", [])):
                continue
            result = json.loads(subprocess.check_output(
                ["node", HERE / "choices.cjs", sys.executable, root],
                input=json.dumps(d["result"]).encode(), timeout=90))
            orig, wrong = assess(ref, payload)
            if len(orig) != scores[key]["typed"]:
                raise ValueError("Original placement count changed")
            for mode, choice in result.items():
                new, errors = assess(ref, choice["payload"])
                points = choice.get("cells", [])
                if mode != "join" and (len(points) < choice["actions"] or any(p[2] != mode for p in points)):
                    raise ValueError("Missing or inconsistent explicit choice")
                yield [key, mode, choice["actions"], len(points), len(orig), len(new-orig),
                       len(orig-new), len(errors-wrong), len(wrong-errors)]


if __name__ == "__main__":
    root, work, output = (Path(arg).resolve() for arg in sys.argv[1:])
    with output.open("x", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow("case choice actions selected original gained lost newWrong errorsRemoved".split())
        for row in choices(root, work):
            writer.writerow(row)
            stream.flush()
