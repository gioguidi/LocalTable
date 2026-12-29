"""Reconstruct a single ruled table directly from its printed dividers.

Use a leveled mask only for measuring lines. All recognition, coverage and
redaction checks refer to the unmodified source image.
"""

from dataclasses import dataclass
import re
from statistics import median

from PIL import Image

import amount_rows
import fast_layout
import ink_grid
import statement_grid


def _strokes(mask):
    """Keep long horizontal runs. Letters and short dashes cannot vote as rules."""
    width, height = mask.size
    raw = mask.tobytes()
    stroke = re.compile(b"\xff{16,}")
    result = []
    for y in range(height):
        for run in stroke.finditer(raw, y * width, (y + 1) * width):
            left, right = run.start() - y * width, run.end() - y * width
            result.append((left, right, y))
            if len(result) > 4000:
                return []
    return result


def _tilt(rows, width):
    """Estimate page tilt from long lines at both sides of the sheet."""
    if not rows:
        return
    left = [(l, y) for l, r, y in rows if l < 0.15 * width]
    right = [(r, y) for l, r, y in rows if r > 0.85 * width]
    if len(left) * len(right) > 20000:
        return
    slopes = [(b - a) / (r - l) for l, a in left for r, b in right if abs(b - a) <= 0.035 * (r - l)]
    if slopes:
        return median(slopes)


def _rules(mask, fraction):
    """Combine neighboring scanlines before measuring continuous coverage."""
    lines = _strokes(mask)
    bands = [[] for _ in range(mask.height)]
    for l, r, y in lines:
        for i in range(max(y - 2, 0), min(y + 3, mask.height)):
            bands[i].append((l, r))
    active = []
    for band in bands:
        last = length = 0
        for l, r in sorted(band):
            length += max(0, r - max(l, last))
            last = max(last, r)
        active.append(length >= fraction * mask.width)
    return [round((a + b - 1) / 2) for a, b in fast_layout._runs(active, gap=4)]


@dataclass(frozen=True)
class Frame:
    width: int
    height: int
    slope: float

    def x(self, x, y):
        return x + self.slope * (y - self.height / 2)

    def y(self, x, y):
        return y - self.slope * (x - self.width / 2)

    def box(self, left, top, right, bottom):
        x, y = (left + right) / 2, (top + bottom) / 2
        dx, dy = self.slope * (y - self.height / 2), self.slope * (x - self.width / 2)
        return [
            max(0, round(left - dx)),
            max(0, round(top + dy)),
            min(self.width, round(right - dx)),
            min(self.height, round(bottom + dy)),
        ]


def _frame(image):
    mask = image.point(lambda p: 255 if p < 144 else 0)
    w, h = mask.size
    slope = _tilt(_strokes(mask), w)
    if slope is None:
        return
    frame = Frame(w, h, slope)
    flat = mask.transform(
        mask.size, Image.Transform.AFFINE, (1, -slope, slope * h / 2, slope, 1, -slope * w / 2)
    )
    horizontal = _rules(flat, 0.72)
    if len(horizontal) < 2:
        return
    top, base = horizontal[:2]
    if top > 0.4 * h or base > 0.7 * h or base - top < 14:
        return
    body = flat.crop((0, base, w, h))
    xs = [x for x in _rules(body.transpose(Image.Transpose.TRANSPOSE), 0.60) if 0.035 * w < x < 0.97 * w]
    if not 2 <= len(xs) <= 12 or xs[0] < 0.15 * w:
        return
    xs = [0, *xs, w]
    if min(b - a for a, b in zip(xs, xs[1:])) < 18:
        return
    return frame, flat, top, base, xs


def _body(flat, xs, base, marks):
    """Measure baselines in the amount area, independent of wrapped row labels."""
    body = flat.crop((xs[1] + 4, base + 4, flat.width, flat.height))
    for x in xs[2:-1]:
        body.paste(0, (x - xs[1] - 9, 0, x - xs[1] + 1, body.height))
    profile = ink_grid._counts(body)
    bands = fast_layout._runs([0.024 * body.width < n < 0.55 * body.width for n in profile])
    bands = [(a + base + 4, b + base + 4) for a, b in bands if b - a >= 5]
    if not 3 <= len(bands) <= 100:
        return
    size = median(b - a for a, b in bands)
    centers = [(a + b) / 2 for a, b in bands if b - a >= 0.55 * size]
    if len(centers) < 3 or any(b - a < size for a, b in zip(centers, centers[1:])):
        return
    # Preserve separate section labels. Only group adjacent fragments on a
    # single baseline. Never move a detached label into a following amount.
    extras = []
    for y, x, s in sorted(marks):
        if y <= base or min(abs(y - v) for v in centers) <= 0.74 * size:
            continue
        if x > xs[1]:
            return
        if not extras or y - extras[-1][0] > 0.74 * size:
            extras.append([])
        extras[-1].append(y)
    centers.extend(median(band) for band in extras)
    centers.sort()
    return [base, *(round((a + b) / 2) for a, b in zip(centers, centers[1:])), flat.height]


def _crosses(strip):
    """Does a thin divider cross most of a narrow horizontal strip?"""
    return sum(strip.getprojection()[0]) >= 0.75 * strip.width


def _header(frame, flat, top, base, xs, marks):
    """Follow partial rules across tiers. A span belongs at its top left."""
    width = len(xs) - 1
    sub = flat.crop((xs[1], top + 5, frame.width, base - 5))
    levels = [v + top + 5 for v in _rules(sub, 0.22) if 9 < v < sub.height - 9]
    if len(levels) > 5:
        return
    # Some tables number the columns on a separate line below their names.
    numbers = [
        (y, x) for y, x, s in marks if top < y < base and x > xs[1] and re.fullmatch(r"\([0-9]+\)", s)
    ]
    numbered = (
        not levels
        and len(numbers) == width - 1
        and all(
            sum(l <= x < r and y > (top + base) / 2 for y, x in numbers) == 1
            for l, r in zip(xs[1:], xs[2:])
        )
    )
    if numbered:
        levels = [round((top + base) / 2)]
    ys = [top, *levels, base]
    if any(b - a <= 10 for a, b in zip(ys, ys[1:])):
        return
    boxes = [[None] * width for _ in ys[1:]]
    for i, (a, b) in enumerate(zip(ys, ys[1:])):
        start = 0
        for j in range(1, len(xs)):
            if j < width:
                strip = flat.crop((xs[j] - 4, a + 4, xs[j] + 5, b - 4))
                if not _crosses(strip.transpose(Image.Transpose.TRANSPOSE)):
                    continue
            l, r = xs[start], xs[j]
            if i and not _crosses(flat.crop((l + 4, a - 5, r - 4, a + 6))) and not (numbered and start):
                prior = next((row[start] for row in reversed(boxes[:i]) if row[start]), None)
                if not prior or abs(prior[2] - r) > 8 + abs(frame.slope) * frame.height:
                    return
                prior[3] = frame.box(l, a, r, b)[3]
            else:
                boxes[i][start] = frame.box(l, a, r, b)
            start = j
    return boxes


def _titles(frame, top, xs, marks):
    titles = sorted((y, x, s) for y, x, s in marks if y < top)
    if not titles:
        return []
    breaks = [0]
    # Different OCR fragments on a tilted line need not be returned from
    # left to right. Only the leftmost piece can start a new caption.
    for i, (y, _, _) in enumerate(titles[1:], 1):
        prev = titles[i - 1][0]
        if y - prev >= 8:
            first = min((x, s) for level, x, s in titles[i:] if level - y < 8)
            if first[1].startswith("("):
                breaks.append(round((y + prev) / 2))
    breaks.append(top)
    return [
        [frame.box(0, a, frame.width, b)] + [None] * (len(xs) - 2) for a, b in zip(breaks, breaks[1:])
    ]


def _ordered(parts):
    # The OCR service may emit two pieces of the same line in either order.
    grouped = []
    for y, x, s in sorted(parts):
        if not grouped or y - grouped[-1][0] > 5:
            grouped.append((y, []))
        grouped[-1][1].append((x, s))
    return " ".join(s for _, row in grouped for x, s in sorted(row))


def _project(lines, bounds, header):
    cells = []
    for i, row in enumerate(bounds):
        cells.append([])
        for col, box in enumerate(row):
            parts = []
            if box:
                l, t, r, b = box
                parts = [(y, x, s) for s, x, y in lines if l <= x < r and t <= y < b]
            if i >= header and col and sum(any(c.isdigit() for c in s) for _, _, s in parts) > 1:
                return
            cells[-1].append(_ordered(parts))
    return cells


def _separate(request, frame, top, base, xs):
    """Reject ambiguous title fragments and digit observations crossing a rule."""
    rectangles = request.get("lineRects")
    if rectangles is None:
        return True
    if len(rectangles) != len(request["lines"]):
        return False
    captions = []
    for (text, x, y), (left, upper, right, lower) in zip(request["lines"], rectangles):
        if not (0 <= left <= x < right <= frame.width and 0 <= upper <= y < lower <= frame.height):
            return False
        level = frame.y(x, y)
        if level < top:
            captions.append((level, left, right, lower - upper, text))
        if level > base and any(c.isdigit() for c in text):
            padding = 0.35 * (lower - upper)
            if any(frame.x(left, y) + padding < cut < frame.x(right, y) - padding for cut in xs[1:-1]):
                return False
    # A parenthetical footnote may be split at punctuation. Require one
    # matched pair around the entire line, never two separate unit labels.
    for level, left, _, height, _ in captions:
        peers = sorted((l, r, s) for y, l, r, h, s in captions if abs(y - level) < 0.4 * min(h, height))
        if peers[0][0] != left:
            continue
        gaps = [b[0] - a[1] for a, b in zip(peers, peers[1:])]
        if gaps and max(gaps) > height:
            note = " ".join(s for _, _, s in peers)
            if (
                max(gaps) > 2 * height
                or not re.fullmatch(r"\([^()]+\)", note)
                or not any(c.isalpha() for c in note)
            ):
                return False
    return True


def propose(image, request):
    lines = request.get("lines", [])
    tables = request.get("tables", [])
    if (
        len(tables) != 1
        or tables[0].get("fallback")
        or tables[0].get("redacted")
        or request.get("factor", 1) != 1
        or not 12 <= len(lines) <= 500
        or image.width * image.height > 4_000_000
        or max(image.size) > 4096
        or image.width < 220
        or image.height < 100
    ):
        return
    info = _frame(image)
    if not info or fast_layout.solid_bar(image):
        return
    frame, flat, top, base, xs = info
    if not _separate(request, frame, top, base, xs):
        return
    marks = [(frame.y(x, y), frame.x(x, y), s) for s, x, y in lines]
    titles = _titles(frame, top, xs, marks)
    # A single-level native grid often already has the correct dimensions.
    # Require positive evidence for a new layout, not merely a different crop.
    original = tables[0]["cells"]
    if not original:
        return
    first = " ".join(original[0])
    if (
        titles
        and not tables[0].get("estimated")
        and not any(y < top and s.strip() and s not in first for y, x, s in marks)
    ):
        return
    header = _header(frame, flat, top, base, xs, marks)
    ys = _body(flat, xs, base, marks)
    if not header or not ys or len(titles) > 3:
        return
    bounds = titles + header
    start = len(bounds)
    bounds.extend([frame.box(l, a, r, b) for l, r in zip(xs, xs[1:])] for a, b in zip(ys, ys[1:]))
    if len(bounds) * len(bounds[0]) > 500:
        return
    cells = _project(lines, bounds, start)
    if not cells or any(not any(row) for row in cells):
        return
    if len(xs) == 4:
        # Wrapped prose can outnumber paired rows. Let the date-based
        # reader handle those layouts or retain the existing draft.
        if (
            not request.get("lineRects")
            or not all(cells[start - 1][1:])
            or any(not any(row[1:]) and not row[0].endswith(":") for row in cells[start:])
        ):
            return
    if not titles:
        # Without a caption, require an observed heading in every numeric
        # column and evidence that the first layout split or merged rows.
        if (
            not request.get("lineRects")
            or not all(cells[start - 1][1:])
            or len(original[0]) != len(cells[0])
            or len(original) == len(cells)
        ):
            return
        if any(not any(c.isalpha() or c.isdigit() for c in s) for s in cells[start - 1][1:]):
            return
    # Count distinct lines of amounts, independent of their values.
    dense = sum(
        sum(any(c.isdigit() for c in value) for value in row[1:]) >= max(2, (len(row) - 1) * 0.6)
        for row in cells[start:]
    )
    if dense < 3 or (len(cells), len(cells[0])) == (len(original), len(original[0])):
        return
    if not amount_rows.retains_printed_values(original, cells):
        return
    return statement_grid.reviewed_grid(image, request, {"boxes": []}, cells, bounds)
