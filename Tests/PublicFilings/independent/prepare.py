"""Rebuild one independent set from local PDFs. Only --run invokes OCR."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def crop(pdf, spec, target):
    """Use the original scale and color. No enhancement or OCR."""
    page = str(spec["page"])
    x, y, width, height = map(str, spec["crop"])
    if "dpi" in spec:
        resolution = ["-r", str(spec["dpi"])]
    elif "matrixPoints" in spec:
        # Ford's one-bit page stencils need their original horizontal and
        # vertical scales. Rendering also retains the archive's red highlights.
        rx, ry = [f"{72 * n / p:.12f}" for n, p in zip(spec["native"], spec["matrixPoints"], strict=True)]
        resolution = ["-rx", rx, "-ry", ry]
    else:
        # Each color scan has one full-page image. Crop at its native size.
        with TemporaryDirectory() as tmp:
            prefix = Path(tmp) / "page"
            subprocess.run(["pdfimages", "-png", "-f", page, "-l", page, pdf, prefix],
                           check=True, timeout=60)
            subprocess.run(["sips", "-c", height, width, "--cropOffset", y, x,
                            prefix.with_name("page-000.png"), "--out", target],
                           check=True, timeout=60, stdout=subprocess.DEVNULL)
        return
    subprocess.run(["pdftoppm", "-f", page, "-l", page, "-singlefile", *resolution, "-png",
                    "-x", x, "-y", y, "-W", width, "-H", height, pdf, target.with_suffix("")],
                   check=True, timeout=60)


def cells(pdf, spec):
    if "dpi" not in spec:
        return spec["cells"]  # Scanned labels were transcribed manually.
    page = str(spec["page"])
    # Word offsets cover only the label column. No figure or year is inferred.
    raw = subprocess.check_output(["pdftotext", "-layout", "-f", page, "-l", page, pdf, "-"], timeout=60)
    words = raw.decode("utf-8").split()
    return [[" ".join(words[start:end]), *rest] for (start, end), *rest in spec["cells"]]


def prepare(group, sources, work):
    dataset = json.loads((HERE / (group + ".json")).read_text())
    reports = dataset["reports"]
    for key, report in reports.items():
        pdf = sources / f"{key}.pdf"
        if not pdf.is_file() or digest(pdf) != report["sha256"]:
            raise ValueError(f"Missing or changed {pdf.name}. Check {report['url']}")
    refs, hashes = {}, {}
    work.parent.mkdir(parents=True, exist_ok=True)
    if work.exists():
        raise ValueError("Choose a new --work directory for each run.")
    with TemporaryDirectory(dir=work.parent) as tmp:
        staged = Path(tmp) / "prepared"
        (staged / "images").mkdir(parents=True)
        for name, spec in dataset["tables"].items():
            key = name.split("-")[0]
            pdf = sources / f"{key}.pdf"
            target = staged / "images" / (name + ".png")
            crop(pdf, spec, target)
            hashes[target.name] = digest(target)
            if hashes[target.name] != spec["pngSha256"]:
                raise ValueError(f"Unexpected image digest for {target.name}. Check the rendering tools.")
            refs[name] = dict(source=reports[key]["url"], page=spec["page"], headerRows=spec["headerRows"],
                              labelColumns=1, cells=cells(pdf, spec))
        # Check all labels, headings, blank positions, and figures against
        # the original references independently of JSON indentation.
        canonical = json.dumps(refs, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
        if hashlib.sha256(canonical).hexdigest() != dataset["referenceSha256"]:
            raise ValueError("References differ from the locked set. Check the pdftotext version.")
        if group == "scans":
            # Match the original run order as well as the image digests.
            hashes = dict(sorted(hashes.items()))
        for filename, data in (("images.json", hashes), ("references.json", refs)):
            (staged / filename).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        staged.rename(work)
    return hashes


def run(root, work, hashes):
    sys.path.insert(0, str(HERE.parent))
    import benchmark
    import independent
    sys.path.insert(0, str(root))
    benchmark.check_runtime(root)
    benchmark.read_images(root, work, hashes)
    result = independent.score(work)
    (work / "scores.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["summary"], indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--set", dest="group", choices=("filings", "scans"), required=True)
    parser.add_argument("--sources", type=Path, required=True, help="Directory of pinned PDFs")
    parser.add_argument("--work", type=Path, required=True, help="New output directory")
    parser.add_argument("--run", action="store_true", help="Run the local benchmark and fixed-grid scorer")
    parser.add_argument("--root", type=Path, default=HERE.parents[2] / "dist/pane/stage")
    args = parser.parse_args()
    work = args.work.expanduser().resolve()
    root = args.root.expanduser().resolve()
    if args.run and not all((root / name).is_file() for name in ("bin/LocalTableOCR", "server.py")):
        parser.error("Choose a staged or installed runtime with --root.")
    try:
        hashes = prepare(args.group, args.sources.expanduser().resolve(), work)
        print(f"Verified {len(hashes)} {args.group} images and their references.")
        if args.run:
            run(root, work, hashes)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
