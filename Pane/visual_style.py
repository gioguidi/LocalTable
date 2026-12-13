"""Conservative, pixel-only style hints. Never infer cell contents from styles."""
from collections import defaultdict
from functools import lru_cache
import re
from statistics import median

from PIL import Image, ImageChops

# Require uninterrupted dark ink. Faint spreadsheet gridlines do not count.
_STROKE = re.compile(b"[\x00-\xa8]{12,}")
_VISIBLE = [0] * 43 + [255] * 213


def _background(image, rect):
    # A bounded sample keeps the cost of finding the most frequent shade low.
    cell = image.crop(rect).resize((11, 7), Image.Resampling.NEAREST)
    support, tone = max(cell.getcolors(77))
    if support < 18:
        # Avoid picking up a letter as a background in a compressed screenshot.
        return (255, 255, 255)
    return tone if isinstance(tone, tuple) else (tone,) * 3


@lru_cache(maxsize=256)
def _contrast(light):
    if light < 118:
        return [max(0, level - light - 18) for level in range(256)]
    return [max(0, light - level - 18) for level in range(256)]


def _area(mask):
    return sum(i * count for i, count in enumerate(mask.histogram()))


def _printing(gray, rect, color):
    # Approximate glyph thickness by ink area divided by the length of its edges.
    # Absolute darkness alone would mistake all-black regular type for bold.
    light = round(.299 * color[0] + .587 * color[1] + .114 * color[2])
    ink = gray.crop(rect).point(_contrast(light))
    w, h = ink.size
    if ink.getextrema()[1] < 38:
        return None
    # Exclude long ruling at the perimeter from both weight and indent estimates.
    for axis in (0, 1):
        size = (w, 1) if axis == 0 else (1, h)
        profile = ink.resize(size, Image.Resampling.BOX).tobytes()
        edge = max(1, min(5, len(profile) // 4))
        for k in (*range(edge), *range(len(profile) - edge, len(profile))):
            if profile[k] >= (125 if axis == 0 else 65):
                ink.paste(0, (k, 0, k+1, h) if axis == 0 else (0, k, w, k+1))
    bounds = ink.point(_VISIBLE).getbbox()
    if not bounds:
        return None
    x0, y0, x1, y1 = bounds
    width, height = x1 - x0, y1 - y0
    if height < 4 or width < 4:
        return None
    area = _area(ink)
    density = area / (width * height * (max(light, 255 - light) - 18))
    if not .045 < density < .68:
        return None  # Rules, solid censor bars, and nearly empty crops.
    edges = sum(_area(ImageChops.difference(ink, ImageChops.offset(ink, dx, dy)))
                for dx, dy in ((0, 1), (1, 0)))
    if edges <= 0 or 4 * area > edges * height * .67:
        return None
    return rect[0] + x0, rect[0] + x1, height, 4 * area / edges, density


def _rule(pixels, width, height, left, right, y, radius):
    # Barely visible 1px antialiased rules can be gray. Require width and
    # isolation, so isolated glyphs and tall opaque rectangles never count.
    threshold = max(12, round((right - left) * .37))
    lines = []
    for k in range(max(0, y - radius - 1), min(height, y + radius + 2)):
        start = k * width
        if any(m.end() - m.start() >= threshold
               for m in _STROKE.finditer(pixels, start + left, start + right)):
            if lines and lines[-1][1] + 1 == k:
                lines[-1][1] = k
            else:
                lines.append([k, k])
    narrow = [(a, b) for a, b in lines
              if b - a <= min(3, radius // 2) and a >= y - radius and b <= y + radius]
    if any(1 < following[0] - prev[1] <= min(6, radius + 1)
           for prev, following in zip(narrow, narrow[1:])):
        return "double"
    return "single" if narrow else None


def _text_styles(metrics, styles, cells, blanks):
    if not metrics:
        return
    typical_height = median(m[2] for m in metrics.values())
    # Compare strokes within the same table. Real bold text is thicker than
    # body text across several letters. Short digit strings are noisy alone.
    weights = defaultdict(list)
    labels = defaultdict(list)
    for (r, c), (left, right, height, thickness, density) in metrics.items():
        if height < typical_height * .5 or height > typical_height * 1.85:
            continue
        if c == 0 and any(ch.isalpha() for ch in cells[r][c]):
            labels[c].append((r, left, right))
        if right - left >= 1.35 * typical_height:
            adjusted = thickness / max(typical_height * .95, height * .88)
            weights[r].append((adjusted, density))
    if len(weights) > 1:
        body = [row for r, row in weights.items() if r != 0] or list(weights.values())
        norm = median(median(s for s, _ in row) for row in body)
        darkness = median(median(d for _, d in row) for row in body)
        for r, row in weights.items():
            stroke = median(s for s, _ in row)
            dark = median(d for _, d in row)
            if ((stroke > norm * 1.20 and dark >= darkness * .97)
                    or (dark > darkness * 1.25 and stroke >= norm * 1.12)
                    or (r == 0 and (dark > darkness * 1.23 and stroke >= norm * 1.02
                                    or stroke > norm * 1.16 and dark > darkness))):
                for c, value in enumerate(cells[r]):
                    if value and (r, c) not in blanks:
                        styles[r, c]["bold"] = True
    # Only infer indentation for a left-aligned label column, never an
    # accounting amount. Use absolute image coordinates, as Vision boxes drift.
    for c, column in labels.items():
        if len(column) < 3:
            continue
        baseline = min(x for _, x, _ in column)
        step = max(5, typical_height * 1.1)
        # A centered title or a column of right-aligned dates isn't a hierarchy.
        if max(right for _, _, right in column) - min(right for _, _, right in column) < step * .5:
            continue
        for r, left, right in column:
            if r == 0 and all(x < left for _, x, _ in column[1:]):
                continue
            shift = left - baseline
            if step * .64 <= shift <= 4.4 * step:
                styles[r, c]["indent"] = min(4, max(1, round(shift / step)))


def detect(image, table):
    """Return per-cell formatting hints for trustworthy top-left pixel boxes."""
    grid, cells = table.get("boxes"), table.get("cells")
    if not grid or not cells or image.mode not in ("RGB", "L"):
        return []
    gray = image if image.mode == "L" else image.convert("L")
    pixels = gray.tobytes()
    styles = defaultdict(dict)
    metrics, skipped = {}, set()
    for r, (boxes, row) in enumerate(zip(grid, cells)):
        for c, (box, text) in enumerate(zip(boxes, row)):
            if not isinstance(box, (list, tuple)) or len(box) != 4 or not all(type(x) is int for x in box):
                skipped.add((r, c))
                continue
            left, top, right, bottom = box
            h, w = bottom - top, right - left
            if not (0 <= left < right <= image.width and 0 <= top < bottom <= image.height
                    and h >= 5 and w >= 6):
                skipped.add((r, c))
                continue
            rect = (left+1, top+1, right-1, bottom-1)
            color = _background(image, rect)
            if min(color) <= 247:
                styles[r, c]["fill"] = "#%02X%02X%02X" % color
            if text:
                measurement = _printing(gray, rect, color)
                if measurement:
                    metrics[r, c] = measurement
            # Draw each shared boundary once on the preceding cell. Fast
            # layout boxes hug the text, leaving some rules between boxes.
            radius = min(12, max(3, round(h * .36)))
            if r == 0:
                line = _rule(pixels, gray.width, gray.height, left, right, top, min(16, radius + 2))
                if line:
                    styles[r, c]["top"] = line
            center = bottom
            if r + 1 < len(grid) and c < len(grid[r+1]):
                following = grid[r+1][c]
                if isinstance(following, (list, tuple)) and len(following) == 4 and type(following[1]) is int:
                    gap = min(h, max(0, following[1] - bottom))
                    center += gap // 2
                    radius = min(20, radius + (gap+1)//2)
            line = _rule(pixels, gray.width, gray.height, left, right, center, radius)
            if line:
                styles[r, c]["bottom"] = line
    _text_styles(metrics, styles, cells, skipped)
    return [dict(r=r, c=c, **styles[r, c]) for r, c in sorted(styles) if styles[r, c]]
