"""Measure grid proposal coverage on a fresh native read of the locked images.

The native request and proposals stay in memory. There is no secondary OCR,
Excel conversion, or scoring of the proposal as if it were the final preview.
"""

import argparse
from base64 import b64decode
import csv
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "PublicFilings")]
from paired import GROUPS, check_data, digest, inventory
from independent import amount, at


def matched(ref, cells):
    """Count readable amounts in place before verification and Excel conversion."""
    positions = {
        (i, j): amount(text)
        for i, row in enumerate(ref["cells"])
        for j, text in enumerate(row)
        if i >= ref["headerRows"] and j >= ref["labelColumns"] and amount(text) is not None
    }
    correct = sum(amount(at(cells, i, j) or "") == target for (i, j), target in positions.items())
    return len(positions), correct


def measure(project, work):
    frozen = json.loads((work / "freeze.json").read_bytes())
    if inventory(project) != frozen["readers"][1]:
        raise ValueError("Use the frozen candidate checkout and staged runtime")
    root = project / "runtime"
    sys.path.insert(0, str(root))
    import second_reader as reader

    for group, n in GROUPS.items():
        folder = work / "datasets" / group
        if digest(folder / "LOCK.sha256") != frozen["datasets"][group]:
            raise ValueError("Changed input lock")
        images = check_data(folder, n)
        refs = json.loads((folder / "references.json").read_bytes())
        for name in sorted(images):
            data = (folder / "images" / name).read_bytes()
            raw = subprocess.run(
                [str(root / "bin/LocalTableOCR"), "read"],
                input=data,
                capture_output=True,
                check=True,
                timeout=60,
            )
            request = json.loads(raw.stdout)
            tables = request.get("tables", [])
            route, proposal = "no_single_grid", None
            if len(tables) == 1 and request.get("scanPNG"):
                image = reader.Image.open(BytesIO(b64decode(request["scanPNG"]))).convert("L")
                for kind, module in (("annual", reader.annual_grid), ("ruled", reader.body_grid)):
                    proposal = module.propose(image, request)
                    if proposal:
                        route = kind
                        break
                else:
                    route = "declined"
            case = Path(name).stem
            ref = refs[case]
            count, native = matched(ref, tables[0]["cells"] if len(tables) == 1 else [])
            draft = ""
            if proposal:
                if not (proposal["layoutWarning"] and proposal["recovered"]):
                    raise ValueError("Proposal lacks a mandatory review")
                _, draft = matched(ref, proposal["cells"])
            yield group, case, count, route, native if len(tables) == 1 else "", draft


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["group", "case", "targets", "proposal", "native_matches", "proposal_matches"])
    for row in measure(args.project.resolve(), args.work.resolve()):
        writer.writerow(row)
        sys.stdout.flush()
