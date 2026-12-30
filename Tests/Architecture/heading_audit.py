"""Score recorded heading choices against the actions the actual sidebar offered."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from shift_report import correct_cells, heading


def index(path):
    records = {}
    for line in path.read_text().splitlines():
        item = json.loads(line)
        if item["key"] in records:
            raise ValueError("Repeated case")
        records[item["key"]] = item
    return records


def audit(root, replay, decisions):
    available = index(replay)
    actions = index(decisions)
    totals = Counter()
    for folder in sorted(root.glob("*-test")):
        refs = json.loads((folder / "references.json").read_bytes())
        for key, ref in refs.items():
            case = available.pop(key)
            action = actions.pop(key)["action"]
            if case["group"] != folder.name or action not in ("keep", "add", "remove"):
                raise ValueError("Unexpected group or action")
            record = json.loads((folder / "outputs" / (key+".json")).read_bytes())
            old = correct_cells(ref, record)[0]
            totals.update(images=1, initial=len(old))
            totals[action] += 1
            if action == "keep":
                continue
            options = [opt for opt in case["options"] if opt["add"] == (action == "add")]
            if not options:
                print(key, action, "unavailable")
                totals["blocked"] += 1
                continue
            option, = options
            payload = dict(heading(record["automatic"]["payload"], **option))
            new = correct_cells(ref, dict(automatic=dict(payload=payload, orange=[])))[0]
            totals.update(applied=1, gained=len(new-old), lost=len(old-new),
                          improved=int(len(new)>len(old)), worse=int(len(new)<len(old)))
            print(key, action, len(old), len(new))
    if actions or available or not totals["images"]:
        raise ValueError("Unexpected replay or decisions")
    totals["final"] = totals["initial"]+totals["gained"]-totals["lost"]
    print(dict(totals))


if __name__ == "__main__":
    audit(*(Path(p) for p in sys.argv[1:]))
