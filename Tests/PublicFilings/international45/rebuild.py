"""Reproduce the 45th collection with the decimal-comma extractor from collection 43."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from international43.rebuild import crop, digest, encode, grid_digest, normalize, projected, words


def numeric(text):
    """Retain accounting negatives, including a percent sign inside or outside the parentheses."""
    if text.startswith("("):
        inner, end, extra = text[1:].partition(")")
        if not end or extra.strip() not in ("", "%") or not inner.strip()[:1].isdigit():
            raise ValueError(f"Unexpected accounting token {text!r}")
        return normalize("-" + inner.strip() + extra.strip())
    return normalize(text)


def render(pdf, report, spec, stage, dpi):
    page = spec["page"]
    name = f"{spec['issuer'].lower()}-p{page:03}"
    printed = projected(words(pdf, page), spec)
    headers, labels = spec["headerRows"], spec["labelColumns"]
    cells = [[numeric(v) if r >= headers and c >= labels else v for c, v in enumerate(row)]
             for r, row in enumerate(printed)]
    ref = dict(source=report["url"], page=page, headerRows=headers, labelColumns=labels,
               cells=cells, printedCells=printed)
    png = stage / "images" / (name + ".png")
    left, top, right, bottom = spec["points"]
    pixels = [round(v * dpi / 72) for v in (left, top, right - left, bottom - top)]
    crop(pdf, dict(crop=pixels, page=page, dpi=dpi), png)
    return name, ref, digest(png)


def rebuild(sources, work):
    data = json.loads((HERE / "international-test.json").read_bytes())
    if work.exists() or work.is_symlink():
        raise ValueError("Choose a fresh output folder")
    for key, report in data["reports"].items():
        pdf = sources / (key + ".pdf")
        if not pdf.is_file() or digest(pdf) != report["sha256"]:
            raise ValueError(f"Missing or changed {pdf.name}. Check {report['url']}")
    work.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=work.parent) as tmp:
        stage = Path(tmp) / "prepared"
        (stage / "images").mkdir(parents=True)
        hashes, refs = {}, {}
        for spec in data["cases"]:
            key = spec["issuer"]
            pdf = sources / (key + ".pdf")
            name, ref, sha = render(pdf, data["reports"][key], spec, stage, data["dpi"])
            if grid_digest(ref["printedCells"]) != spec["gridSha256"]:
                raise ValueError(f"Different source grid for {name}")
            if sha != spec["pngSha256"]:
                raise ValueError(f"Different rendering for {name}. Check Poppler and fonts.")
            refs[name] = ref
            hashes[name + ".png"] = sha
        for filename, content in (("images.json", hashes), ("references.json", refs)):
            path = stage / filename
            path.write_bytes(encode(content))
            if digest(path) != data["files"][filename]:
                raise ValueError(f"Changed output for {filename}")
        lock = "".join(f"{sha}  {name}\n" for name, sha in data["files"].items())
        (stage / "LOCK.sha256").write_text(lock)
        stage.rename(work)
    return len(hashes)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--set", choices=("international-test",), default="international-test")
    cli.add_argument("--sources", type=Path, required=True)
    cli.add_argument("--work", type=Path, required=True)
    args = cli.parse_args()
    print(f"Verified {rebuild(args.sources, args.work)} public tables.")
