"""Rebuild two-column annual report crops, including original titles when present."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings23 import rebuild as filings


def grid(lines, spec):
    """Prepend shared titles and unit lines above the ordinary annual headings."""
    rows, headers = filings.grid(lines, spec)
    first = spec["start"] - int("before" in spec)
    prefix = spec["prefixRows"]
    if not 0 <= prefix <= first or len(rows[0]) != 3:
        raise ValueError("Invalid title range or number of columns")
    titles = [[" ".join(words), "", ""] for words in lines[first - prefix:first]]
    return titles + rows, headers + prefix


def rebuild(group, sources, work, *, manifests=HERE):
    if group != "financial-test":
        raise ValueError("This collection contains only financial-test")
    annual = filings.annual
    data = json.loads((manifests / "financial-test.json").read_bytes())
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


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--set", choices=("financial-test",), default="financial-test")
    cli.add_argument("--sources", type=Path, required=True)
    cli.add_argument("--work", type=Path, required=True)
    args = cli.parse_args()
    count = rebuild(args.set, args.sources, args.work)
    print(f"Verified {count} annual report images and reference grids.")
