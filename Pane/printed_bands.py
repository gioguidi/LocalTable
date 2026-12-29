"""Reconcile printed strips and cell boundaries before running the crop readers."""
from statistics import median

import amount_rows
import fast_layout
import ink_grid
import statement_grid as grid


def _strips(image, height):
    # Horizontal rules often contribute one or two pixels over a wide area.
    # Require a substantial run of dark text, measured without OCR coordinates.
    counts = ink_grid._counts(ink_grid._mask(image))
    rows = fast_layout._runs([n >= max(2, image.width*.006) for n in counts], gap=1)
    return [(t, b) for t, b in rows if b-t >= max(4, .30*height)]


def _accounting(image, rows, marks, height):
    """A detached currency sign can look like a column of its own."""
    cols = len(rows[0])
    if (cols < 5 or cols % 2 == 0 or any(rows[0][2::2]) or not all(rows[0][1::2])
            or not all(any(ch.isalpha() for ch in s) for s in rows[0][1::2])):
        return
    symbols = {v for row in rows[1:] for v in row[1:] if v in ("$", "£", "€", "¥")}
    if len(symbols) != 1:
        return
    symbol = symbols.pop()
    bands = amount_rows._bands(marks, height)
    strips = _strips(image, height)
    if len(strips) != len(rows) or len(bands) != len(rows):
        return
    cells, bounds = [], []
    for i, (row, band, (top, bottom)) in enumerate(zip(rows, bands, strips)):
        if (not row[0] or [s for s in row if s] != [p[0] for p in band]
                or any(not top <= p[2] < bottom for p in band)):
            return
        values, rectangles = [row[0]], [band[0][3]]
        j = 1
        for c in range(1, cols, 2):
            pair = [s for s in row[c:c+2] if s]
            if not pair:
                return
            text = " ".join(pair)
            if i and (not text.startswith(symbol) or sum(text.count(c) for c in "$€£¥") != 1
                      or "%" in text
                      or not amount_rows._number(text) or len(pair) == 2 and pair[0] != symbol):
                return
            values.append(text)
            rectangles.append(amount_rows._span(band[j:j+len(pair)]))
            j += len(pair)
        cells.append(values)
        bounds.append(rectangles)
    # The number endpoints must line up across rows. Every column needs
    # several separated signs, and the original heading must cover its lane.
    for j in range(1, len(cells[0])):
        x = bands[0][j][1]
        left, _, right, _ = zip(*(band[j] for band in bounds[1:]))
        if (sum(row[2*j-1] == symbol for row in rows[1:]) < 3
                or max(right)-min(right) > height or not min(left)-height <= x <= min(right)):
            return
        if max(band[j-1][2] for band in bounds[1:]) >= min(left):
            return
    return cells, bounds


def _wrapped(rows, boxes, marks, height, strips):
    # A hanging indent on two adjacent printed lines. Leave independent
    # section labels alone, even if they have no numbers on the same row.
    for i in range(len(rows)-1):
        lead, tail = rows[i][0], rows[i+1][0]
        if (any(rows[i][1:]) or len(lead.split()) < 2 or not lead.endswith(",")
                or not tail[:1].islower() or len(tail.split()) < 2
                or sum(amount_rows._number(s) for s in rows[i+1][1:]) < 2):
            continue
        a, b = boxes[i][0], boxes[i+1][0]
        first, second = grid._marks(a, marks), grid._marks(b, marks)
        if (len(first) != 1 or len(second) != 1 or first[0][0] != lead or second[0][0] != tail
                or not .35*height < second[0][3][0]-first[0][3][0] < 2*height):
            continue
        y, z = first[0][2], second[0][2]
        if not (0 < z-y < 1.6*height and any(t <= y < u <= v <= z < w
                for (t,u),(v,w) in zip(strips, strips[1:]))):
            continue
        # A standalone label can have a page-wide native box. Carry its
        # printed extent into the label lane without widening across amounts.
        box = [min(a[0], b[0]), a[1], max(first[0][3][2], b[2]), b[3]]
        if any(other and other[0] < box[2] for other in boxes[i+1][1:]):
            continue
        yield (rows[:i]+[[lead+" "+tail]+rows[i+1][1:]]+rows[i+2:],
               boxes[:i]+[[box]+boxes[i+1][1:]]+boxes[i+2:])


def _section(rows, boxes, marks, height, strips):
    # A standalone section name far above the first figures may have been
    # absorbed by a multiline label. Split only along a verified blank gap.
    if len(strips) < 2 or sum(amount_rows._number(v) for v in rows[0][1:]) < 2:
        return
    parts = grid._marks(boxes[0][0], marks)
    if (len(parts) < 2 or rows[0][0].split() != " ".join(p[0] for p in parts).split()
            or not parts[0][0].isalpha() or not parts[1][0][:1].isupper()):
        return
    end, start = strips[0][1], strips[1][0]
    if (start-end < 1.25*height or parts[0][2] >= end or parts[1][2] < start
            or sum(p[2] < start for p in marks) != 1):
        return
    cut = (end+start)//2
    if (parts[0][3][3] > cut or any(p[3][1] < cut for p in marks if p != parts[0])
            or any(b and not b[1] < cut < b[3] for b in boxes[0])):
        return
    updated = [[b[0],cut,b[2],b[3]] if b else None for b in boxes[0]]
    first = [[parts[0][0]]+[""]*(len(rows[0])-1), [" ".join(p[0] for p in parts[1:])]+rows[0][1:]]
    return first+rows[1:], [[parts[0][3]]+[None]*(len(rows[0])-1),updated]+boxes[1:]


def propose(image, request, tables):
    """Accept one physical correction. Require every source observation exactly once."""
    if len(tables) != 1 or len(request.get("tables", [])) != 1 or request.get("factor",1) != 1:
        return
    table = tables[0]
    rows, boxes = table["cells"], table.get("boxes") or []
    lines, rects = request.get("lines", []), request.get("lineRects", [])
    if (image.mode != "L" or image.width*image.height > 4_000_000
            or not 4 <= len(rows) <= 100 or not 3 <= len(rows[0]) <= 13 or len(rows)*len(rows[0]) > 500
            or not 10 <= len(lines) == len(rects) <= 500 or any(not p[0] for p in lines)
            or any(len(row) != len(rows[0]) for row in rows)
            or any(t.get(flag) for t in (table,request["tables"][0])
                   for flag in ("redacted","fallback","_image","_headerParts"))
            or any(not (0 <= l <= x < r <= image.width and 0 <= t <= y < b <= image.height)
                   for (_,x,y),(l,t,r,b) in zip(lines,rects))):
        return
    height = median(b-t for _,t,_,b in rects)
    marks = [(*line, rect) for line, rect in zip(lines, rects)]
    if not boxes and table.get("estimated"):
        change = _accounting(image, rows, marks, height)
    elif (len(boxes) == len(rows) and all(len(band) == len(rows[0]) for band in boxes)
          and (any(row[0].endswith(",") and not any(row[1:]) for row in rows)
               or boxes[0][0] and len(grid._marks(boxes[0][0],marks)) >= 2)):
        strips = _strips(image, height)
        options = [*_wrapped(rows, boxes, marks, height, strips), _section(rows, boxes, marks, height, strips)]
        changes = [pair for pair in options if pair]
        change = changes[0] if len(changes) == 1 else None
    else:
        return
    if change and not fast_layout.solid_bar(image):
        return grid.reviewed_grid(image, request, {"boxes": boxes}, *change)
