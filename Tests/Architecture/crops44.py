"""Development only. Measure a bounded extra read of disputed numeric crops."""
from argparse import ArgumentParser
import base64
from collections import Counter
import io
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "PublicFilings")]
import compare
from independent import amount, at
from impact import correct_cells
from paired import check_data
from selection import GROUPS


def crops(record):
    auto = record.get("automatic", {})
    cells = auto.get("request", {}).get("cells", [])
    tables = record["result"].get("tables", [])
    if len(tables) != 1:
        return
    table = tables[0]
    for r, c in sorted(auto.get("orange", [])):
        name = f"{r}:{c}"
        raw = at(cells, r, c) or ""
        url = table.get("snippets", {}).get(name, "")
        if (name not in table.get("redacted", []) and re.search("[0-9]", raw)
                and url.startswith("data:image/png;base64,") and len(url) <= 150000):
            yield r, c, url.split(",")[1]


def audit(work, root, mode):
    sys.path[:0] = [str(root), str(root / "ocr-vendor")]
    from PIL import Image, ImageOps
    import ocr_crops
    import tesserocr

    stats = Counter()
    with ocr_crops.line_reader() as api:
        api.SetPageSegMode(getattr(tesserocr.PSM, mode))
        for group, n in GROUPS.items():
            folder = work / group
            check_data(folder, n)
            refs, _, _ = compare.load(folder)
            for key, ref in sorted(refs.items()):
                record = compare.read(folder / "outputs" / (key+".json"))
                correct, _ = correct_cells(ref, record)
                selected = list(crops(record))[:6]
                stats.update(images=1, eligible=int(bool(selected)), reads=len(selected))
                # Decide which crops to read and finish recognition before checking the key.
                for r, c, png in selected:
                    with Image.open(io.BytesIO(base64.b64decode(png, validate=True)), formats=["PNG"]) as source:
                        if max(source.size) > 4096:
                            raise ValueError("Invalid crop")
                        im = source.convert("L")
                    im = ImageOps.autocontrast(im, cutoff=1)
                    im = im.resize((min(1200, max(1, round(48*im.width/im.height))), 48),
                                   Image.Resampling.LANCZOS)
                    text, confidence = ocr_crops.recognize(api, ImageOps.expand(im, 10, fill=255))
                    proposed = amount(text or "")
                    expected = amount(at(ref["cells"], r, c) or "") if (
                        r >= ref["headerRows"] and c >= ref["labelColumns"]) else None
                    if proposed is None:
                        continue
                    stats["numeric"] += 1
                    right = proposed == expected
                    prior = (r, c) in correct
                    stats["possibleGains"] += int(right and not prior)
                    if confidence >= 90:
                        stats["confirmed" if right and prior else "gain" if right else
                              "lost" if prior else "otherWrong"] += 1
    return stats


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, help="Collection 43 candidate outputs")
    parser.add_argument("runtime", type=Path)
    args = parser.parse_args()
    start = time.monotonic()
    for mode in ("SINGLE_WORD", "SINGLE_LINE"):
        print(mode, audit(args.work.resolve(), args.runtime.resolve(), mode))
    print("Seconds including archived file checks", round(time.monotonic()-start, 3))
