"""Recreate one frozen set from local PDFs. Only --run invokes the OCR benchmark."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unicodedata
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "independent"))
import prepare as prior

# Keep a final period in initials when removing the decorative leader that follows.
LEADERS = re.compile(r"(?<![A-Z]\.[A-Z])(?:[.·…]\s*){3,}")
FIGURE = re.compile(r"(?:\$ ?)?(?:[-+−(]?[0-9][\d,.]*\)?%?|[—–-])")


def page_lines(pdf, page):
    """Group native word boxes by vertical center and sort each line left to right."""
    number = str(page)
    raw = subprocess.check_output(
        ["pdftotext", "-bbox", "-f", number, "-l", number, pdf, "-"], timeout=60)
    raw = re.sub(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]", b"", raw)
    words = []
    for item in ET.fromstring(raw).iterfind(".//{*}word"):
        if item.text and item.text.strip():
            y = (float(item.get("yMin")) + float(item.get("yMax"))) / 2
            words.append((y, float(item.get("xMin")), item.text))
    lines = []
    for y, x, word in sorted(words, key=lambda p: p[0]):
        if not lines or y - top > 3.6:
            top = y
            lines.append([])
        lines[-1].append((x, word))
    return [[word for _, word in sorted(line, key=lambda p: p[0])] for line in lines]


def label(words):
    return LEADERS.sub("", " ".join(words)).strip()


def header(words):
    # Each annual heading takes one, two ("Fiscal YYYY") or three date words.
    years = ["2024", "2023", "2022"] if words[-1] == "2022" else ["2024", "2023"]
    for size in (1, 2, 3):
        start = len(words) - size * len(years)
        if start >= 0 and words[start + size - 1::size] == years:
            return [label(words[:start]), *(" ".join(words[i:i + size])
                                            for i in range(start, len(words), size))]
    raise ValueError("Expected consecutive annual headings")


def body(words, columns):
    # Account for detached currency signs and percent symbols. A section heading
    # contributes a label and blanks. No dash, missing amount, or year becomes zero.
    queue = words.copy()
    values = []
    for _ in range(columns):
        value = queue.pop() if queue else ""
        if queue and value in ("%", ")"):
            value = queue.pop() + value
        if not FIGURE.fullmatch(value):
            # A label may end in a parenthesized footnote marker.
            return [label(words)] + [""] * columns
        if queue and queue[-1] == "$":
            value = queue.pop() + " " + value
        values.append(value)
    return [label(queue), *reversed(values)]


def grid(lines, spec):
    start = spec["start"]
    rows = lines[start:start + spec["lineCount"]]
    cells = [header(rows[0])]
    cells.extend(body(words, len(cells[0]) - 1) for words in rows[1:])
    for index in reversed(spec["joins"]):
        if index < 2 or any(cells[index - 1][1:]):
            raise ValueError("Invalid label continuation")
        cells[index][0] = cells[index - 1][0] + " " + cells[index][0]
        cells.pop(index - 1)
    return cells


def compact(text):
    return "".join(LEADERS.sub("", unicodedata.normalize("NFKC", text)).split())


def verify_grid(pdf, spec, cells, dpi):
    canonical = json.dumps(cells, ensure_ascii=False, separators=(",", ":")).encode()
    if hashlib.sha256(canonical).hexdigest() != spec["gridSha256"]:
        raise ValueError(f"Different native grid for {pdf.name} page {spec['page']}")
    # Cross-check the complete clip with a second layout mode of the same parser.
    number = str(spec["page"])
    x, y, width, height = map(str, spec["crop"])
    raw = subprocess.check_output(
        ["pdftotext", "-layout", "-r", str(dpi), "-f", number, "-l", number,
         "-x", x, "-y", y, "-W", width, "-H", height, pdf, "-"], timeout=60)
    if compact(raw.decode()) != compact(" ".join(cell for row in cells for cell in row)):
        raise ValueError(f"Clipped text differs for {pdf.name} page {number}")


def rebuild(group, sources, work, *, manifests=HERE):
    data = json.loads((manifests / (group + ".json")).read_text())
    if work.exists() or work.is_symlink():
        raise ValueError("Use a fresh --work directory")
    for key, report in data["reports"].items():
        pdf = sources / (key + ".pdf")
        if not pdf.is_file() or prior.digest(pdf) != report["sha256"]:
            raise ValueError(f"Missing or changed {pdf.name}. Check {report['url']}")
    hashes, refs = {}, {}
    work.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=work.parent) as tmp:
        stage = Path(tmp) / "prepared"
        (stage / "images").mkdir(parents=True)
        for spec in data["cases"]:
            key, page = spec["issuer"], spec["page"]
            pdf = sources / (key + ".pdf")
            name = f"{key.lower()}-p{page:03}"
            cells = grid(page_lines(pdf, page), spec)
            verify_grid(pdf, spec, cells, data["dpi"])
            refs[name] = dict(source=data["reports"][key]["url"], page=page,
                              headerRows=1, labelColumns=1, cells=cells)
            png = stage / "images" / (name + ".png")
            prior.crop(pdf, dict(spec, dpi=data["dpi"]), png)
            hashes[png.name] = prior.digest(png)
            if hashes[png.name] != spec["pngSha256"]:
                raise ValueError(f"Different rendering for {png.name}. Check Poppler and fonts.")
        lock = []
        for filename, content in (("images.json", hashes), ("references.json", refs)):
            path = stage / filename
            path.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            digest = prior.digest(path)
            if digest != data["files"][filename]:
                raise ValueError(f"Changed output for {filename}")
            lock.append(f"{digest}  {filename}\n")
        (stage / "LOCK.sha256").write_text("".join(lock))
        stage.rename(work)
    return hashes


def main(*, manifests=HERE, choices=("main", "sealed")):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--set", dest="group", choices=choices, required=True)
    parser.add_argument("--sources", type=Path, required=True, help="Directory of pinned PDFs")
    parser.add_argument("--work", type=Path, required=True, help="New output directory")
    parser.add_argument("--run", action="store_true", help="Run local OCR and the fixed-grid scorer")
    parser.add_argument("--root", type=Path, default=HERE.parents[2] / "dist/pane/stage")
    args = parser.parse_args()
    work = args.work.expanduser().resolve()
    root = args.root.expanduser().resolve()
    if args.run and not all((root / name).is_file() for name in ("bin/LocalTableOCR", "server.py")):
        parser.error("Choose a staged or installed runtime with --root")
    try:
        hashes = rebuild(args.group, args.sources.expanduser().resolve(), work, manifests=manifests)
        print(f"Verified {len(hashes)} {args.group} images and references.")
        if args.run:
            prior.run(root, work, hashes)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
