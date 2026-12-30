"""Measure the upper bound of a perfect manual choice, after the blind UI replay."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "PublicFilings"))
from impact import correct_cells


def moved(payload, r, c, up):
    for field in ("values", "percent"):
        rows = [row.copy() for row in payload[field]]
        if up:
            for i in range(r, len(rows)-1):
                rows[i][c] = rows[i+1][c]
            rows[-1][c] = payload[field][r][c]
        else:
            rows[r].append(rows[r].pop(c))
        yield field, rows


def heading(payload, add, row):
    for field in ("values", "percent"):
        rows = payload[field].copy()
        if add:
            rows.insert(row, (["Sample heading"] + [""]*(len(rows[0])-1) if field == "values"
                            else [False]*len(rows[0])))
        else:
            if any(rows[row]):
                raise ValueError("Nonempty row")
            rows.pop(row)
        yield field, rows


def report(root, replay):
    choices = {}
    for row in replay.read_text().splitlines():
        case = json.loads(row)
        key = case["group"], case["key"]
        if key in choices:
            raise ValueError("Duplicate replay")
        choices[key] = case["options"]
    counts = Counter()
    for folder in sorted(root.glob("*-test")):
        refs = json.loads((folder / "references.json").read_bytes())
        for name, ref in refs.items():
            options = choices.pop((folder.name, name))
            counts.update(images=1, eligible=int(bool(options)), options=len(options))
            if not options:
                continue
            record = json.loads((folder / "outputs" / (name+".json")).read_bytes())
            before = correct_cells(ref, record)[0]
            best = safe = 0
            for option in options:
                data = record["automatic"]["payload"]
                if isinstance(option, dict):
                    payload = dict(heading(data, **option))
                    counts["add" if option["add"] else "remove"] += 1
                else:
                    payload = dict(moved(data, *option))
                after = correct_cells(ref, dict(automatic=dict(payload=payload, orange=[])))[0]
                delta = len(after)-len(before)
                best = max(best, delta)
                if before <= after:
                    safe = max(safe, delta)
                counts.update(better=int(delta>0), worse=int(delta<0), tied=int(delta==0))
            counts.update(improvable=int(best>0), bestGain=best, gainWithoutLoss=safe)
    if choices or not counts["images"]:
        raise ValueError("Unexpected cases")
    print(dict(counts))


if __name__ == "__main__":
    report(Path(sys.argv[1]), Path(sys.argv[2]))
