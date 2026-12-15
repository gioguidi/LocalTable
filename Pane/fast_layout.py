"""Locate clean, upright table screenshots by ink and whitespace, without a model."""
import re
from statistics import median

if __name__ == "__main__":
    # Tiny PNGs only need Pillow and geometry for the initial pass. Avoid
    # launching the OCR libraries twice or loading them into the service.
    from io import BytesIO
    from pathlib import Path
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent / "ocr-vendor"))

from PIL import Image, ImageOps


def _runs(bits, gap=1):
    """Occupied intervals [lo, hi), joining gaps smaller than gap pixels."""
    groups = []
    for i, value in enumerate(bits):
        if not value:
            continue
        if not groups or i - groups[-1][1] >= gap:
            groups.append([i, i + 1])
        else:
            groups[-1][1] = i + 1
    return groups


def _without_rules(mask):
    # Remove long solid strokes before projection. A count of dark pixels would
    # also suppress densely printed rows. Require contiguous ink instead.
    width, height = mask.size
    pattern = re.compile(b"\xff{%d,}" % max(24, width // 13))
    pixels = mask.tobytes()
    clean = bytearray(pixels)
    for run in pattern.finditer(pixels):
        start, end = run.span()
        if start // width == (end - 1) // width:
            clean[start:end] = bytes(end - start)
    return Image.frombytes("L", (width, height), bytes(clean))


def _row_bands(mask):
    occupied = _runs(mask.getprojection()[1])
    if not occupied:
        return
    height = median(b - a for a, b in occupied)
    # Ignore partial lines clipped at a picture edge and surviving rule fragments.
    rows = [(a, b) for a, b in occupied if b - a >= max(3, height * .34)]
    if len(rows) < 2:
        return
    height = median(b - a for a, b in rows)
    space = median(a - prev for (_, prev), (a, _) in zip(rows, rows[1:]))
    split = max(1.45 * height, 1.6 * space)
    block = []
    for a, b in rows:
        if block and a - block[-1][1] >= split:
            if len(block) >= 2:
                yield block
            block = []
        block.append((a, b))
    if len(block) >= 2:
        yield block


def _grid(mask, rows, source):
    height = median(b - a for a, b in rows)
    gap = max(4, round(.8 * height))
    # Single uninterrupted lines are often captions or section headings. Do
    # not let their spans bridge the numeric columns below.
    projection = [0] * mask.width
    bands = []
    for top, bottom in rows:
        bits = mask.crop((0, top, mask.width, bottom)).getprojection()[0]
        spans = _runs(bits, gap)
        if not spans:
            continue
        bands.append((top, bottom, spans))
        if len(spans) > 1:
            for left, right in spans:
                projection[left:right] = [1] * (right - left)
    columns = _runs(projection, gap)
    # A currency glyph separated by accounting padding belongs to the amount
    # on its right. Preserve narrow single digits in otherwise narrow columns.
    merged = []
    for left, right in reversed(columns):
        if (merged and right - left < height * .8 and merged[-1][0] - right < 5 * height
                and merged[-1][1] - merged[-1][0] > 1.2 * height):
            merged[-1][0] = left
        else:
            merged.append([left, right])
    columns = merged[::-1]
    if len(columns) < 2 or len(columns) > 100:
        return []
    breaks = [(left[1] + right[0]) // 2 for left, right in zip(columns, columns[1:])]
    edges = [max(0, columns[0][0] - gap)] + breaks + [min(mask.width, columns[-1][-1] + gap)]
    grid = []
    for top, bottom, spans in bands:
        if len(spans) == 1 and any(spans[0][0] < divider < spans[0][1] for divider in breaks):
            continue
        if not grid and len(spans) == 1 and spans[0][0] > columns[0][1]:
            continue
        # The reader trims two pixels per side. Leave one additional pixel
        # for antialiased glyph edges but avoid adjoining ruled lines.
        y0, y1 = max(0, top - 3), min(mask.height, bottom + 3)
        row = [[x0, y0, x1, y1] for x0, x1 in zip(edges, edges[1:])]
        # Section headings may be outdented relative to the data rows
        # used to locate columns. Include the full heading in its own
        # crop without moving a divider or widening neighboring rows.
        if source is not None and len(spans) == 1 and spans[0][1] <= breaks[0]:
            left = max(0, spans[0][0] - gap)
            # Preserve an existing censor bar even if extending the crop
            # would connect it to other ink. The reader checks the new box.
            if left < edges[0] and not redacted(source, row[0]):
                row[0][0] = left
        grid.append(row)
    return grid if len(grid) >= 2 else []


def _dark_background(image):
    return image.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0)) < 100


def _text_mask(image):
    if _dark_background(image):
        image = ImageOps.invert(image)
    mask = image.point(lambda v: 255 if v < 158 else 0)
    mask = _without_rules(mask)
    transpose = Image.Transpose.TRANSPOSE
    mask = _without_rules(mask.transpose(transpose)).transpose(transpose)
    return image, mask


def _tables(mask, source=None):
    for rows in _row_bands(mask):
        grid = _grid(mask, rows, source)
        if grid:
            yield rows, grid


def detect(image):
    """Return nested tables, rows and cell rectangles in source-pixel space."""
    if image.width < 20 or image.height < 10 or max(image.size) > 4096:
        return []
    _, mask = _text_mask(image)
    return [grid for _, grid in _tables(mask, image)]


def enlargement(image):
    """Choose an OCR scale for a small grayscale screenshot, before recognition."""
    if image.width < 20 or image.height < 10 or max(image.size) > 800:
        return 1
    image, mask = _text_mask(image)
    tables = _tables(mask)
    first = next(tables, None)
    if first is None:
        return 1
    if next(tables, None) is not None:
        return 3  # Multi-table recovery maps Vision lines back to original pixels.
    # Use ink bands, not padded crops or row spacing. At 11–12 px the
    # extra interpolation can damage already crisp accounting punctuation.
    rows, _ = first
    height = median(bottom - top for top, bottom in rows)
    if height <= 10:
        return 2
    if height <= 12:
        ink = image.histogram(mask)
        if 3 * sum(ink[:40]) < sum(ink):
            return 2
    return 1


def redacted(image, box):
    """Detect an opaque horizontal censor bar, including a detached currency sign."""
    if not box:
        return False
    region = image.crop(tuple(box))
    if region.width < 10 or region.height < 6:
        return False
    dark = region.point(lambda v: 255 if v < 35 else 0)
    for x0, x1 in _runs(dark.getprojection()[0]):
        width = x1 - x0
        if width < 10:
            continue
        part = dark.crop((x0, 0, x1, dark.height))
        for y0, y1 in _runs(part.getprojection()[1]):
            height = y1 - y0
            if height < 6 or width < 1.1 * height:
                continue
            area = width * height
            if part.crop((0, y0, width, y1)).histogram()[255] >= area * .92:
                return True
    return False


def clean_crop(image, box):
    """Return source-size grayscale ink with 4px padding, or None for blank ink."""
    if not box:
        return None
    cell = image.crop(tuple(box))
    if _dark_background(cell):
        cell = ImageOps.invert(cell)
    mask = cell.point(lambda v: 255 if v < 158 else 0)
    width, height = cell.size
    # Remove table rules crossing an otherwise blank cell.
    for x in range(min(4, width)):
        for j in (x, width - 1 - x):
            if mask.crop((j, 0, j + 1, height)).histogram()[255] >= height * .86:
                mask.paste(0, (j, 0, j + 1, height))
    for y in range(min(4, height)):
        for j in (y, height - 1 - y):
            if mask.crop((0, j, width, j + 1)).histogram()[255] >= width * .23:
                mask.paste(0, (0, j, width, j + 1))
    bounds = mask.getbbox()
    if bounds is None:
        return None
    left, top, right, bottom = bounds
    # Grey tones at text boundaries are important for numbers below 10px tall.
    crop = cell.crop((max(0, left - 1), top, min(right + 1, width), bottom))
    low, high = crop.getextrema()
    if high - low < 25:
        return None
    light = min(228, high)
    crop = crop.point(lambda v: (v - low) * 255 / max(1, light - low))
    return ImageOps.expand(crop, border=4, fill=255)


if __name__ == "__main__" and sys.argv[1:] == ["--enlarge"]:
    # A tiny single grid benefits from larger text in both readers.
    # Multi-table recovery maps the enlarged lines to the original crops.
    with Image.open(BytesIO(sys.stdin.buffer.read()),formats=["PNG"]) as img:
        if max(img.size) <= 800 and img.getexif().get(274,1) == 1:
            factor = enlargement(img.convert("L"))
            if factor > 1:
                img.convert("RGBA").resize((factor*img.width,factor*img.height),
                    Image.Resampling.LANCZOS).save(sys.stdout.buffer,format="PNG",compress_level=1)
