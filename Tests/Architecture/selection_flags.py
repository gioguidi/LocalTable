"""Audit saved .flag (OCR) and reconstructed .numericWarning (Either includes both).
Wrong counts typed fixed-body errors including extras. --details adds one-based positions on stderr."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "PublicFilings")]
from selection import GROUPS
from paired import check_data, digest
from report import PAIRS
import compare
from impact import correct_cells
from independent import at

# Both builds use these same rules. No manual edits or learned labels in the replay.
MARKS = """import {readFileSync} from "node:fs";
const {joinedAmounts, warningCells} = await import("data:text/javascript;base64,"+readFileSync(process.argv[1],"base64"));
console.log(JSON.stringify(JSON.parse(readFileSync(0,"utf8")).map(t => {
  const joined = joinedAmounts({...t, masks:new Set(t.redacted)});
  return [...warningCells(t.report,joined)].map(s=>s.split(":").map(Number));
})));"""


def warnings(records):
    policy = HERE.parents[1] / "Pane/public/policy.js"
    code = policy.read_bytes()
    rules = code[code.index(b"export const numericWarnings"):code.index(b"const groupedInteger")]
    if hashlib.sha256(rules).hexdigest() != "8edfee86ac0ed6903e6c8702d9c70ae2766737d75f110fb21ccec291c645846d":
        raise ValueError("Warning definitions changed")
    blocks, indices = [], []
    result = {key: set() for key in records}
    for key, record in records.items():
        auto = record.get("automatic", {})
        printed = auto.get("request", {}).get("cells", [])
        reports = auto.get("payload", {}).get("reports", [])
        offset = 0
        for t, report in zip(record["result"].get("tables", []), reports, strict=True):
            cells = [printed[offset+i][:len(row)] for i, row in enumerate(t["cells"])]
            # As in validation.applyReports, keep the separate scan's caution.
            blocks.append(dict(cells=cells, source=t.get("source"), redacted=t.get("redacted", []),
                               report=dict(report, caution=(t.get("arithmetic") or {}).get("caution", []))))
            indices.append((key, offset))
            offset += len(cells) + 1
        if printed and len(printed) != offset - 1:
            raise ValueError("Stacked table offsets changed")
    raw = subprocess.check_output(["node", "--input-type=module", "-e", MARKS, policy], input=json.dumps(blocks).encode())
    for (key, offset), marks in zip(indices, json.loads(raw), strict=True):
        result[key].update((r+offset, c) for r, c in marks)
    return result


def audit(folder):
    check_data(folder, GROUPS[folder.name])
    refs, _, scores = compare.load(folder)
    records = {k: compare.read(folder / "outputs" / (k+".json")) for k in refs}
    marks = warnings(records)
    counts, wrong, outputs = Counter(), {}, {}
    for key, ref in refs.items():
        correct, flags = correct_cells(ref, records[key])
        either = flags | marks[key]
        data = outputs[key] = records[key].get("automatic", {}).get("payload", {})
        errors = {(r, c): (v, data["percent"][r][c]) for r, row in enumerate(data.get("values", []))
                  for c, v in enumerate(row) if r >= ref["headerRows"] and c >= ref["labelColumns"]
                  and type(v) in (float, int) and (r, c) not in correct}
        stats = scores[key]
        if len(correct) != stats["typed"] or len(errors) != stats["wrongAtPosition"] + stats["extra"]:
            raise ValueError("Fixed-position counts differ")
        counts.update(images=1, targets=stats["amounts"], placed=len(correct),
                      markedOCR=len(correct & flags), markedEither=len(correct & either),
                      wrong=len(errors), unmarkedOCR=len(errors.keys()-flags), unmarkedEither=len(errors.keys()-either))
        wrong.update({(key, r, c): (value, (r, c) in either) for (r, c), value in errors.items()})
    return counts, wrong, outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("groups", nargs="*")
    parser.add_argument("--repeat", action="store_true")
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    if len(set(args.groups) & GROUPS.keys()) != len(args.groups):
        parser.error("Pass distinct collection 43 groups")
    pair = PAIRS[1] if args.repeat else PAIRS[0]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    locks = compare.read(args.work / "freeze.json")["datasets"]
    fields = "images targets placed markedOCR markedEither wrong unmarkedOCR unmarkedEither".split()
    changes = "newWrong newWrongUnmarked changedWrong lostWarning".split()
    batches = {g: [args.work / name / g for name in pair] for g in args.groups or GROUPS}
    for group, folders in batches.items():
        if not all((f / "scores.json").is_file() and digest(f / "LOCK.sha256") == locks[group] for f in folders):
            parser.error(f"Missing completed pair or changed lock for {group}")
    writer.writerow(["group", "build", *fields, *changes])
    for group, folders in batches.items():
        (a, old, outputs), (b, new, _) = map(audit, folders)
        refs = compare.read(folders[0] / "references.json")
        writer.writerow([group, pair[0], *(a[k] for k in fields), *([""] * len(changes))])
        for pos, (value, marked) in sorted(new.items()):
            before, prior_mark = old.get(pos, (None, False))
            change = "newWrong" if before is None else "changedWrong" if value != before else None
            b["newWrongUnmarked"] += change == "newWrong" and not marked
            b["lostWarning"] += prior_mark and not marked
            if change:
                b[change] += 1
            if args.details and (change or prior_mark and not marked):
                key, r, c = pos
                previous = tuple(at(outputs[key].get(k, []), r, c) for k in ("values", "percent"))
                print(key, r+1, c+1, at(refs[key]["cells"], r, c), previous, value, change or "lostWarning",
                      "marked" if marked else "unmarked", file=sys.stderr)
        writer.writerow([group, pair[1], *(b[k] for k in fields+changes)])


if __name__ == "__main__":
    main()
