"""Rebuild one financial sample from pinned, local PDFs without running OCR."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
GROUPS = ("financial-dev", "financial-test", "financial-reserve")
sys.path.insert(0, str(HERE.parent))
from expansion import rebuild as annual


def split_heading(words, lengths, columns):
    if len(lengths) != columns or sum(lengths) != len(words) or any(n < 0 for n in lengths):
        raise ValueError("Period heading differs from the manifest")
    row = []
    for count in lengths:
        row.append(" ".join(words[:count]))
        words = words[count:]
    return row


def grid(lines, spec):
    """Keep printed period and unit lines separate from the row of years."""
    cells = annual.grid(lines, spec)
    headers = 1
    if "years" in spec:
        # A footnote marker after a year belongs with that year.
        cells[0] = split_heading(lines[spec["start"]], spec["years"], len(cells[0]))
    if "unit" in spec:
        # A unit legend below the years can span the amount columns.
        if spec["unit"] == 1:
            cells[1][1], cells[1][0] = cells[1][0], ""
        headers += 1
    if "before" in spec:
        cells.insert(0, split_heading(lines[spec["start"] - 1], spec["before"], len(cells[0])))
        headers += 1
    return cells, headers


def rebuild(group, sources, work, *, manifests=HERE):
    data = json.loads((manifests / (group + ".json")).read_text())
    if work.exists() or work.is_symlink():
        raise ValueError("Choose a fresh output folder")
    for key, report in data["reports"].items():
        pdf = sources / (key + ".pdf")
        if not pdf.is_file() or annual.prior.digest(pdf) != report["sha256"]:
            raise ValueError(f"Missing or changed {pdf.name}. Check {report['url']}")
    work.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=work.parent) as tmp:
        stage = Path(tmp) / "prepared"
        (stage / "images").mkdir(parents=True)
        hashes, refs = {}, {}
        for spec in data["cases"]:
            key, page = spec["issuer"], spec["page"]
            name = f"{key.lower()}-p{page:03}"
            pdf = sources / (key + ".pdf")
            cells, headers = grid(annual.page_lines(pdf, page), spec)
            annual.verify_grid(pdf, spec, cells, data["dpi"])
            refs[name] = dict(source=data["reports"][key]["url"], page=page,
                              headerRows=headers, labelColumns=1, cells=cells)
            png = stage / "images" / (name + ".png")
            annual.prior.crop(pdf, dict(spec, dpi=data["dpi"]), png)
            hashes[png.name] = annual.prior.digest(png)
            if hashes[png.name] != spec["pngSha256"]:
                raise ValueError(f"Different rendering for {png.name}. Check Poppler and fonts.")
        for filename, content in (("images.json", hashes), ("references.json", refs)):
            path = stage / filename
            path.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            if annual.prior.digest(path) != data["files"][filename]:
                raise ValueError(f"Changed output for {filename}")
        lock = "".join(f"{digest}  {name}\n" for name, digest in data["files"].items())
        (stage / "LOCK.sha256").write_text(lock)
        stage.rename(work)
    return len(hashes)


def main(*, manifests=HERE):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--set", choices=GROUPS, required=True)
    cli.add_argument("--sources", type=Path, required=True)
    cli.add_argument("--work", type=Path, required=True)
    args = cli.parse_args()
    count = rebuild(args.set, args.sources, args.work, manifests=manifests)
    print(f"Verified {count} {args.set} images and reference grids.")


if __name__ == "__main__":
    main()
