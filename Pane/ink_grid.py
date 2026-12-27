"""Find the printed grid before assigning words to cells.

Build a horizontal projection and vote on gutters across individual strips.
A spanning caption can close a gutter on one strip without removing it from
the whole table. No recognition results, dates, or document templates enter
the boundary search.
"""
from bisect import bisect_right
import re
from statistics import median

from PIL import Image, ImageChops, ImageFilter

import fast_layout
import statement_grid


# Support measurements only. Excel conversion still uses the normal parser.
_AMOUNT = re.compile(r"[$€£(−+ -]*[0-9][0-9,.' ]*[%)]?")


def _counts(mask):
    data = mask.tobytes()
    width = mask.width
    return [data.count(255, i, i+width) for i in range(0, len(data), width)]


def _mask(image):
    # Local contrast keeps faded ink on shaded or yellowed paper.
    mean = image.filter(ImageFilter.BoxBlur(max(4, image.width/100)))
    mask = ImageChops.subtract(mean, image).point(lambda v: 255 if v >= 52 else 0)
    # Aligned short figures often repeat at the same x on many lines.
    # Reserve the lower coverage threshold for horizontal rules.
    for threshold in (.68, .60):
        mask = fast_layout._without_rules(mask.transpose(Image.Transpose.TRANSPOSE))
        for y, count in enumerate(_counts(mask)):
            if count > mask.width * threshold:
                mask.paste(0, (0, y, mask.width, y+1))

    return mask


def _lines(mask):
    # Estimate baselines independently on narrow vertical slices. A skewed
    # row can overlap its neighbor on a page-wide horizontal projection.
    step = max(24, mask.width//24)
    marks = []
    for x in range(0, mask.width, step):
        slab = mask.crop((x, 0, min(mask.width, x+step), mask.height))
        profile = _counts(slab)
        for a, b in fast_layout._runs([n >= max(2, step*.045) for n in profile], gap=2):
            if 5 <= b-a <= 96:
                marks.append((a+b, b-a))
    if len(marks) < 14:
        return
    height = median(h for _, h in marks)
    centers = []
    for y, h in sorted(marks):
        if not .56*height <= h <= 1.65*height:
            continue
        if not centers or y-centers[-1][0] > height*1.72:
            centers.append([])
        centers[-1].append(y)
    peaks = [round(median(items)/2) for items in centers if len(items) >= 2]
    if not 5 <= len(peaks) <= 100:
        return
    rows = [(max(0, round(y-height*.52)), min(mask.height, round(y+height*.52))) for y in peaks]
    yield height, rows
    # Page-wide valleys are more reliable for sparse lines without skew.
    active = [v >= max(5, mask.width*.012) for v in _counts(mask)]
    bands = [(a, b) for a, b in fast_layout._runs(active) if b-a >= 4]
    if 5 <= len(bands) <= 100:
        yield median(b-a for a, b in bands), bands


def _strips(mask, height, rows):
    strips = []
    for a, b in rows:
        if b-a < .45*height:
            continue
        band = mask.crop((0, a, mask.width, b)).transpose(Image.Transpose.TRANSPOSE)
        spans = fast_layout._runs([v >= max(2, (b-a)*.16) for v in _counts(band)],
                                  gap=max(3, round(height*.60)))
        spans = [(l, r) for l, r in spans if r-l >= height*.24]
        if spans:
            strips.append((a, b, spans))
    return strips


def _columns(strips, height, width):
    # Count the rows that contain ink on both sides of each clear channel.
    votes = [0]*(width+1)
    margin = round(height*.4)
    for _, _, spans in strips:
        for (_, right), (left, _) in zip(spans, spans[1:]):
            if left-right > 2*margin:
                votes[right+margin] += 1
                votes[left-margin] -= 1
    count = 0
    for i, delta in enumerate(votes):
        count += delta
        votes[i] = count
    channels = fast_layout._runs([v >= max(3, .39*len(strips)) for v in votes],
                                 gap=round(height*1.5))
    edges = [0]
    for a, b in channels:
        best = max(votes[a:b])
        lo, hi = max(fast_layout._runs([n == best for n in votes[a:b]]),
                     key=lambda run: run[1]-run[0])
        x = a+(lo+hi)//2
        if x >= width*.22 and x-edges[-1] >= 2.5*height and x <= width-1.6*height:
            edges.append(x)
    return edges+[width]


def detect(image):
    mask = _mask(image)
    for height, rows in _lines(mask):
        strips = _strips(mask, height, rows)
        xs = _columns(strips, height, image.width)
        if 4 <= len(xs) <= 13 and 5 <= len(strips) <= 500//(len(xs)-1):
            ys = [0]+[(a+b)//2 for (_, a, _), (b, _, _) in zip(strips, strips[1:])]+[image.height]
            yield xs, ys, height


def _project(request, xs, ys, height):
    # A title may straddle several columns. Suppress the internal cuts on
    # that strip only, leaving the other rows and their crops unchanged.
    lines = request["lines"]
    rects = request["lineRects"]
    groups = [[] for _ in ys[1:]]
    for (s, x, y), (l, t, r, b) in zip(lines, rects):
        if not (0 <= l <= x < r <= xs[-1] and 0 <= t <= y < b <= ys[-1]):
            return
        i = bisect_right(ys, y)-1
        groups[i].append((x, s, l, r))
    # A centered stub can lie between two tiers of a spanning heading.
    # Combine only disjoint lanes, before any populated body row.
    for i in range(1, len(groups)-1):
        above, here, below = groups[i-1:i+2]
        if not here:
            continue
        if max(x for x, *_ in here) >= xs[1]:
            if (min(x for x, *_ in here) < xs[1] and
                    sum(bool(_AMOUNT.fullmatch(s.strip())) for _, s, _, _ in here) >= 2):
                break
            continue
        if (above and below and max(x for x, *_ in above) >= xs[1]
                and all(left >= xs[1] for _, _, left, _ in below)
                and max(right for _, _, _, right in here) <= xs[1]
                and ys[i+1]-ys[i] < 2*height
):
            below.extend(here)
            here.clear()
            ys[i+1] = ys[i]
    rows, boxes = [], []
    for top, bottom, group in zip(ys, ys[1:], groups):
        if bottom == top:
            continue
        if not group:
            return  # Do not silently drop a printed strip missing from OCR.
        row = [""]*(len(xs)-1)
        bounds = [None]*len(row)
        start = 0
        for end in range(1, len(xs)):
            if end < len(row) and any(l+3 < xs[end] < r-3 for _, _, l, r in group):
                continue
            left, right = xs[start], xs[end]
            row[start] = " ".join(s for x, s, _, _ in sorted(group) if left <= x < right)
            bounds[start] = [left, top, right, bottom]
            start = end
        rows.append(row)
        boxes.append(bounds)
    return rows, boxes


def _metrics(cells):
    occupied = figures = full = 0
    for row in cells:
        occupied += sum(bool(s.strip()) for s in row)
        count = sum(bool(_AMOUNT.fullmatch(s.strip())) for s in row[1:] if s)
        figures += count
        full += count == len(row)-1
    words = sum(len(re.findall(r"\w+", s)) for row in cells for s in row)
    return figures, full, occupied, words


def propose(image, request, tables):
    """Prefer the original unless we recover content in a supported grid."""
    lines = request.get("lines", [])
    if (len(tables) != 1 or len(request.get("tables", [])) > 1
            or not 10 <= len(lines) <= 500 or len(lines) != len(request.get("lineRects", []))
            or request.get("factor", 1) != 1 or image.width*image.height > 4_000_000
            or max(image.size) > 4096 or image.width < 220):
        return
    table = tables[0]
    prior = table["cells"]
    if (not prior or "_image" in table or (table.get("fallback") and not table.get("recovered"))
            or table.get("redacted") or any(t.get("redacted") for t in request.get("tables", []))):
        return
    old, dense, filled, words = _metrics(prior)
    best = None
    for xs, ys, height in detect(image):
        grid = _project(request, xs, ys, height)
        if not grid:
            continue
        cells, bounds = grid
        if not cells or (len(prior) == len(cells) and len(prior[0]) == len(cells[0])):
            continue
        figures, full, occupied, count = _metrics(cells)
        if full < 3 or figures < old or occupied < filled:
            continue
        # Reflow alone is insufficient. Look for an additional complete
        # row's worth of figures or genuinely missing text across rows.
        if not (figures-old >= len(cells[0])-1 and full > dense
                or count >= words+3 and occupied >= filled+2 and len(cells) > len(prior)):
            continue
        score = figures, full, occupied, -len(cells)
        if best is None or score > best[0]:
            best = score, cells, bounds
        elif score == best[0] and cells != best[1]:
            return
    if not best or fast_layout.solid_bar(image):
        return
    _, cells, bounds = best
    return statement_grid.reviewed_grid(image, request, {"boxes": table.get("boxes") or []}, cells, bounds)
