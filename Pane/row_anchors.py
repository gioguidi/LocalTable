"""One local heading revision above verified amount rows. Called by layout_choice."""
import re
from itertools import combinations
from statistics import median

import amount_rows
import statement_grid as grid


_SCALE = re.compile(r"(?:(?:Mrd|Mio|bn|mn)\.?\s*[$€£¥]|[$€£¥]\s*(?:million|billion|thousand)s?)", re.I)
_CAPTION = re.compile(r"(?:table|exhibit|schedule)\s+[A-Z0-9]+[.: ]", re.I)


def _body(rows, boxes, marks):
    """Locate the first and last independently observed baselines across two lanes."""
    bands = []
    for i, (row, bounds) in enumerate(zip(rows, boxes)):
        columns = [c for c, s in enumerate(row) if c and amount_rows._number(s)]
        if len(columns) < 2:
            continue
        if not i:
            return
        centers = {}
        for c in columns:
            parts = grid._marks(bounds[c], marks)
            if len(parts) == 1 and parts[0][0] == row[c]:
                centers[c] = parts[0][3]
        if len(centers) >= 2 and max(b[1] for b in centers.values()) < min(b[3] for b in centers.values()):
            bands.append((i, min(b[1] for b in centers.values()), set(centers)))
    if (len(bands) < 3 or bands[0][0] > 9
            or any(a[1] >= b[1] for a, b in zip(bands, bands[1:]))):
        return
    for pair in combinations(bands[0][2], 2):
        if sum(cols.issuperset(pair) for _, _, cols in bands) >= 3:
            return bands[0][0]


def _prefix(rows, boxes, marks, height):
    top = min(b[1] for band in boxes for b in band if b)
    above = [p for p in marks if p[2] < top]
    if len(above) != 1 or sum(bool(s) for s in rows[0]) < 2:
        return
    title, _, _, box = above[0]
    left = min(b[0] for band in boxes for b in band if b)
    right = max(b[2] for band in boxes for b in band if b)
    labels = [band[0] for band in boxes if band[0]]
    spanning = (_CAPTION.match(title) and box[2]-box[0] > (right-left)/2
                and box[0] < (left+right)/2 < box[2])
    if not spanning and (not labels or box[0] >= median(b[2] for b in labels) or box[2] <= left):
        return  # A unit aligned only with an amount column may be column-specific.
    if (box[3] > top or top-box[3] > 4*height or len(title) > 256
            or any(title.casefold() in s.casefold() for row in rows[:3] for s in row)):
        return
    # A long standalone caption must be aligned with the label edge and
    # visually separate from all data lanes. A date alone is not a title.
    standalone = (boxes[0][0] and title.isalpha() and len(title) >= 10 and abs(left-box[0]) < height
                  and box[2] < boxes[0][0][2] and top-box[3] >= .6*height)
    if not (_CAPTION.match(title) or _SCALE.fullmatch(title) or standalone):
        return
    return [[title]+[""]*(len(rows[0])-1)]+rows, [[box]+[None]*(len(rows[0])-1)]+boxes


def _wrap(rows, boxes, start, height, marks):
    # A continuation below an unfinished phrase must remain in the same
    # label lane. Never join two amount rows, section names or period rows.
    for i in range(start):
        label, tail = rows[i][0], rows[i+1][0]
        if (any(rows[i][1:]) or not label or not tail or len(label.split()) < 2
                or not re.search(r"\b(?:of|and|for|including(?: \w+)?|from|with|in|to)$", label, re.I)
                or not (tail[0].islower() or label.isupper() and tail.isupper())
                or any(ch.isdigit() for ch in tail) or tail.endswith(":")):
            continue
        a, b = boxes[i][0], boxes[i+1][0]
        first, second = grid._marks(a, marks), grid._marks(b, marks)
        if (len(first) != 1 or len(second) != 1 or first[0][0] != label or second[0][0] != tail
                or abs(first[0][3][0]-second[0][3][0]) > 2*height
                or not 0 < second[0][2]-first[0][2] < 2*height
                or any(rows[i+1][1:]) and i+1 != start):
            continue
        box = [min(a[0], b[0]), a[1], max(a[2], b[2]), b[3]]
        if any(other and other[0] < box[2] for other in boxes[i+1][1:]):
            continue
        yield (rows[:i]+[[label+" "+tail]+rows[i+1][1:]]+rows[i+2:],
               boxes[:i]+[[box]+boxes[i+1][1:]]+boxes[i+2:])


def propose(image, request, table):
    """Return one corroborated change or keep the current layout intact."""
    rows, boxes = table["cells"], table.get("boxes") or []
    lines, rects = request.get("lines", []), request.get("lineRects", [])
    if len(request.get("tables", [])) != 1 or len(rows)*len(rows[0]) > 500:
        return
    marks = [(*line, rect) for line, rect in zip(lines, rects)]
    start = _body(rows, boxes, marks)
    if not start:
        return
    height = median(b[3]-b[1] for b in rects)
    options = [_prefix(rows, boxes, marks, height), *_wrap(rows, boxes, start, height, marks)]
    changes = [pair for pair in options if pair]
    if len(changes) == 1:
        return grid.reviewed_grid(image, request, table, *changes[0])
