"""Reproduce the decimal-comma stress test locally from public PDF text and pixels."""
import argparse
from bisect import bisect_right
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "independent"))
from prepare import crop, digest

NUMBER = re.compile(
    r"(?P<sign>[+−–-]?) *(?P<whole>[0-9]{1,3}(?P<sep>[. ])[0-9]{3}(?:(?P=sep)[0-9]{3})*|[0-9]+)"
    r"(?:,(?P<frac>[0-9]+))? *(?P<pct>%?)"
)


def normalize(text):
    """Translate punctuation using the issuer's printed convention, never a scanner result."""
    if text in ("", "-", "–", "—"):
        return text
    match = NUMBER.fullmatch(text)
    if not match:
        raise ValueError(f"Unrecognized numeric reference {text!r}")
    whole = match["whole"].replace(".", ",").replace(" ", ",")
    fraction = "." + match["frac"] if match["frac"] else ""
    sign = "-" if match["sign"] in ("-", "−", "–") else match["sign"]
    return sign + whole + fraction + match["pct"]


def projected(words, spec):
    """Positions are PDF points. Assign an entire word to one physical cell."""
    left, top, right, bottom = spec["points"]
    columns = spec["cuts"]
    rows = spec["rowCuts"]
    grid = [[[] for _ in range(len(columns) + 1)] for _ in range(len(rows) + 1)]
    for text, x0, y0, x1, y1 in words:
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        if not (left <= x < right and top <= y < bottom):
            continue
        row = bisect_right(rows, y)
        col = 0 if row in spec.get("titles", []) else bisect_right(columns, x)
        for header, first, last in spec.get("spans", []):
            if row == header and first <= col <= last:
                col = first
        # The Deutsche Börse PDF encodes the printed euro sign as U+0080.
        grid[row][col].append((y, x0, text.replace("\x80", "€").replace("\xad", "-")))

    def cell(parts):
        groups = []
        for y, x, text in sorted(parts):
            if not groups or y - groups[-1][0] > 4:
                groups.append((y, []))
            groups[-1][1].append((x, text))
        return " ".join(text for _, group in groups for _, text in sorted(group))

    return [[cell(parts) for parts in row] for row in grid]


def words(pdf, page):
    """Use embedded characters and word rectangles without running any recognition."""
    raw = subprocess.check_output(["pdftotext", "-bbox", "-f", str(page), "-l", str(page), pdf, "-"],
                                  timeout=60)
    root = ET.fromstring(re.sub(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]", b"", raw))
    return [(v.text, *(float(v.get(k)) for k in ("xMin", "yMin", "xMax", "yMax")))
            for v in root.iterfind(".//{*}word") if v.text and v.text.strip()]


def score_cells(printed, headers, labels):
    return [[normalize(value) if r >= headers and c >= labels else value
             for c, value in enumerate(row)] for r, row in enumerate(printed)]


def grid_digest(cells):
    raw = json.dumps(cells, ensure_ascii=False, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def render(pdf, report, spec, stage, dpi):
    key, page = spec["issuer"], spec["page"]
    name = f"{key.lower()}-p{page:03}"
    printed = projected(words(pdf, page), spec)
    headers, labels = spec["headerRows"], spec["labelColumns"]
    cells = score_cells(printed, headers, labels)
    ref = dict(source=report["url"], page=page, headerRows=headers, labelColumns=labels,
               cells=cells, printedCells=printed)
    png = stage / "images" / (name + ".png")
    left, top, right, bottom = spec["points"]
    pixels = [round(v * dpi / 72) for v in (left, top, right - left, bottom - top)]
    crop(pdf, dict(crop=pixels, page=page, dpi=dpi), png)
    return name, ref, digest(png)


def encode(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()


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
