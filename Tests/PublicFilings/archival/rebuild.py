"""Rebuild the archived scans from local reports. OCR requires explicit --run."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SCAN_SETS = ("paper-dev", "paper-held", "rail-dev", "rail-held", "signed-held", "paper-final")
SCAN_SETS_23 = ("scans-dev", "scans-test")
SCAN_SETS_24 = ("scans24-dev", "scans24-test", "scans24-reserve")
SCAN_SETS_25 = ("scans25-dev", "scans25-test")
SCAN_SETS_26 = ("scans26-dev", "scans26-test")
SCAN_SETS_27 = ("scans27-dev", "scans27-test")
SCAN_SETS_28 = ("scans28-test",)
SCAN_SETS_29 = ("scans29-test",)
SCAN_SETS_30 = ("scans30-test",)
SCAN_SETS_31 = ("scans31-test",)
SCAN_SETS_32 = ("scans32-test",)
SCAN_SETS_33 = ("scans33-test",)
SCAN_SETS_34 = ("scans34-test",)
MANIFESTS = {group: HERE.parent / directory / (group + ".json")
             for directory, groups in (("scans22", SCAN_SETS), ("scans23", SCAN_SETS_23))
             for group in groups}
for directory, groups in (("scans24", SCAN_SETS_24), ("scans25", SCAN_SETS_25),
                          ("scans26", SCAN_SETS_26), ("scans27", SCAN_SETS_27),
                          ("scans28", SCAN_SETS_28), ("scans29", SCAN_SETS_29),
                          ("scans30", SCAN_SETS_30), ("scans31", SCAN_SETS_31),
                          ("scans32", SCAN_SETS_32), ("scans33", SCAN_SETS_33),
                          ("scans34", SCAN_SETS_34)):
    MANIFESTS.update({group: HERE.parent / directory / (group.replace(directory, "scans") + ".json")
                      for group in groups})
MANIFESTS["banks34-test"] = HERE.parent / "banks34" / "banks-test.json"
MANIFESTS["banks35-test"] = HERE.parent / "banks35" / "banks-test.json"
MANIFESTS["history34-test"] = HERE.parent / "history34" / "history-test.json"
MANIFESTS["history35-test"] = HERE.parent / "history35" / "history-test.json"
MANIFESTS["scans35-test"] = HERE.parent / "scans35" / "scans-test.json"
for collection in range(36, 49):
    for series in (("banks", "history") if collection >= 45 else ("banks", "history", "scans")):
        MANIFESTS[f"{series}{collection}-test"] = HERE.parent / f"{series}{collection}" / f"{series}-test.json"
sys.path.insert(0, str(HERE.parent / "independent"))
try:
    from prepare import crop, digest, run
finally:
    sys.path.pop(0)


def references(data):
    cases = {}
    for name, spec in data["tables"].items():
        report = data["reports"][name.split("-")[0]]
        cases[name] = dict(source=report["url"], page=spec["page"], headerRows=spec["headerRows"],
                           labelColumns=spec.get("labelColumns", 1), cells=spec["cells"])
    canonical = json.dumps(cases, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    if hashlib.sha256(canonical).hexdigest() != data["referenceSha256"]:
        raise ValueError("Reference grid differs from the locked transcription.")
    return cases


def prepare(sources, work, *, field=False, group=None):
    if work.exists():
        raise ValueError("Use a new --work directory.")
    if group is None:
        manifest = HERE / ("field.json" if field else "scans.json")
    elif group in MANIFESTS and not field:
        manifest = MANIFESTS[group]
    else:
        raise ValueError("Choose a single known set of scans.")
    data = json.loads(manifest.read_text())
    refs = references(data)
    for key, report in data["reports"].items():
        path = sources / (key + ".pdf")
        if not path.is_file() or digest(path) != report["sha256"]:
            raise ValueError(f"Missing or changed {path.name}. Check {report['url']}")
    hashes = {}
    work.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=work.parent) as tmp:
        staged = Path(tmp) / "prepared"
        (staged / "images").mkdir(parents=True)
        for name, spec in data["tables"].items():
            source = sources / (name.split("-")[0] + ".pdf")
            target = staged / "images" / (name + ".png")
            crop(source, spec, target)
            hashes[target.name] = digest(target)
            if hashes[target.name] != spec["pngSha256"]:
                raise ValueError(f"Image mismatch for {name}. Check the Poppler and sips versions.")
        for filename, obj in [("images.json", hashes), ("references.json", refs)]:
            (staged / filename).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")
        if "lockSha256" in data:
            files = ["images.json", "references.json"] + ["images/" + name for name in sorted(hashes)]
            lock = staged / "LOCK.sha256"
            lock.write_text("".join(f"{digest(staged / name)}  {name}\n" for name in files))
            if digest(lock) != data["lockSha256"]:
                raise ValueError("Prepared dataset differs from the locked scan set.")
        staged.rename(work)
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True, help="Directory containing the pinned PDFs")
    parser.add_argument("--work", type=Path, required=True, help="New directory for the images and references")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--field", action="store_true", help="Use the later income and cash flow scans")
    selection.add_argument("--set", dest="group", choices=MANIFESTS, help="Use a named paper scan set")
    parser.add_argument("--run", action="store_true", help="Run the local reader and fixed-grid scorer")
    parser.add_argument("--root", type=Path, default=HERE.parents[2] / "dist/pane/stage")
    args = parser.parse_args()
    work, root = args.work.resolve(), args.root.resolve()
    if args.run and not all((root / path).is_file() for path in ("bin/LocalTableOCR", "server.py")):
        parser.error("Choose a staged or installed runtime with --root.")
    try:
        hashes = prepare(args.sources.resolve(), work, field=args.field, group=args.group)
        print(f"Verified {len(hashes)} archival images and their references.")
        if args.run:
            run(root, work, hashes)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
