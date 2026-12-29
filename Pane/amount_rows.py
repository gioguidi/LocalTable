"""Reconstruct one statement from repeated amount edges, independently of cell OCR.

Each draft accounts for every positioned observation. Only whitespace and
existing words can be combined. Numbers are never synthesized from a total.
"""
from bisect import bisect_right
from collections import Counter
import re
from statistics import median
import time

import fast_layout
import ocr_crops
import statement_grid as grid


# A space can separate a currency sign from its amount. Never accept two
# adjacent observations containing digits as parts of the same number.
FIGURE = re.compile(r"[$€£¥(−+ -]*[0-9][0-9,.'’]*[%)]?")
PREFIX = re.compile(r"[$€£¥(−+ -]+")


def _number(text):
    return bool(FIGURE.fullmatch(text) and not grid._YEAR.fullmatch(text)
                and text.count("(") == text.count(")") and not text.endswith((",", ".")))


def _bands(marks, height):
    rows = []
    for mark in sorted(marks, key=lambda x: x[2]):
        if not rows or mark[2] - rows[-1][0][2] > .62 * height:
            rows.append([])
        rows[-1].append(mark)
    return [sorted(row, key=lambda x: x[1]) for row in rows]


def _lanes(rows, height, width):
    """Estimate right edges from distinct rows. Require two complete baselines."""
    hits = sorted((box[2], i, box[0]) for i, row in enumerate(rows)
                  for s, x, _, box in row if x > .22 * width and _number(s))
    groups = []
    for hit in hits:
        if not groups or hit[0] - groups[-1][0][0] > height:
            groups.append([])
        groups[-1].append(hit)
    lanes = [group for group in groups if len(set(i for _, i, _ in group)) >= 3]
    if not 2 <= len(lanes) <= 8:
        return
    complete = set.intersection(*({i for _, i, _ in group} for group in lanes))
    if len(complete) < 2:
        return
    edges = [median(r for r, _, _ in group) for group in lanes]
    starts = [min(l for _, _, l in group) for group in lanes]
    if any(b-a < 1.8*height or l <= a for a,b,l in zip(edges, edges[1:], starts[1:])):
        return
    # The first amount may carry a detached currency symbol. Include it when
    # finding the gutter between the row labels and the first numeric column.
    first = min(i for group in lanes for _, i, _ in group)
    label_end = 0
    for row in rows[first:]:
        for text, _, _, box in row:
            if box[2] <= starts[0]:
                if PREFIX.fullmatch(text) and starts[0]-box[2] < 2 * height:
                    starts[0] = box[0]
                elif any(c.isalpha() for c in text):
                    label_end = max(label_end, box[2])
    if not 0 < label_end < starts[0]:
        return
    cuts = [(a+b)/2 for a,b in zip([label_end]+edges, starts)]
    return first, edges, cuts


def _span(group):
    left, top, right, bottom = zip(*(m[3] for m in group))
    return [min(left), min(top), max(right), max(bottom)]


def _project(rows, height, lanes):
    """Assign figures first. Label-only lines and shared headings stay separate."""
    first, edges, cuts = lanes
    cells, bounds = [], []
    for i, marks in enumerate(rows):
        groups = [[] for _ in range(len(edges)+1)]
        for mark in marks:
            text, x, _, (left, _, right, _) = mark
            col = bisect_right(cuts, x)
            if i < first:
                # A spanning title is stored once at its leading column.
                if right - left > edges[0] - cuts[0] or any(
                        left + height < cut < right - height for cut in cuts):
                    col = bisect_right(cuts, left + .25*height)
                if len(marks) == 1 and (right-left > edges[0]-cuts[0] or left < cuts[0]):
                    col = 0
            elif _number(text) and right >= cuts[0]:
                col = min(range(len(edges)), key=lambda j: abs(right-edges[j])) + 1
                if abs(right-edges[col-1]) > height:
                    return
            groups[col].append(mark)
        row, boxes = [], []
        for j, group in enumerate(groups):
            if j and i >= first and len(group) > 1:
                if (len(group) != 2 or not PREFIX.fullmatch(group[0][0])
                        or not _number(group[1][0]) or group[0][3][2] > group[1][3][0]):
                    return
            row.append(" ".join(m[0] for m in group))
            boxes.append(_span(group) if group else None)
        if i >= first and any(row[1:]) and not any(_number(v) for v in row[1:]):
            return
        cells.append(row)
        bounds.append(boxes)
    return cells, bounds


def _wrap(cells, bounds, first, height):
    """A continuation needs an unfinished phrase or a long line and a hanging indent."""
    rows, boxes = [], []
    for i, (row, band) in enumerate(zip(cells, bounds)):
        if i and i >= first and row[0] and any(row[1:]) and not any(rows[-1][1:]):
            label = rows[-1][0]
            prev, curr = boxes[-1][0], band[0]
            if (label and not label.endswith((':', '.', '—')) and
                    0 < curr[1]-prev[1] < 1.8 * height and
                    (label.count('(') > label.count(')') and ')' in row[0]
                     or len(label.split()) >= 4 and .35*height < curr[0]-prev[0] < 2*height
                     and (row[0][:1].islower() or label.endswith((',', ' and', ' of'))))):
                rows.pop()
                boxes.pop()
                row = [label+' '+row[0], *row[1:]]
                band = [[min(prev[0],curr[0]),prev[1],max(prev[2],curr[2]),curr[3]], *band[1:]]
        rows.append(row)
        boxes.append(band)
    if len(rows) < len(cells):
        return rows, boxes


def _tokens(cells):
    return Counter(t for row in cells for v in row for t in re.findall(r"\w+|[$€£¥%()−+-]", v))


def _quality(cells):
    amounts = labels = 0
    for row in cells:
        n = sum(bool(_number(v)) for v in row[1:])
        amounts += n
        labels += n > 0 and any(c.isalpha() for c in row[0])
    return amounts, labels


def _series(rows, column):
    return [v.replace(" ", "").lstrip("$€£¥") for row in rows
            if _number(v := row[column]) or grid._YEAR.fullmatch(v)]


def _preserved(prior, cells):
    """Keep every previously separate amount, in order, within its column."""
    for column in range(1, len(prior[0])):
        before = _series(prior, column)
        if column >= len(cells[0]):
            if before:
                return False
            continue
        after = iter(_series(cells, column))
        if any(value not in after for value in before):
            return False
    return True


def _restores_heading(prior, cells):
    """Prefer a complete heading tier over a stub containing column text."""
    def header(rows):
        bands = []
        for row in rows:
            if any(_number(value) for value in row[1:]):
                break
            bands.append(row)
        return bands

    before, after = header(prior), header(cells)
    if not before or len(after) <= len(before) or len(after) > 12:
        return False
    return (any(all(row[1:]) for row in after) and not any(all(row[1:]) for row in before)
            and _tokens(before) == _tokens(after))


def _confirm_split(image, prior, cells, bounds, deadline):
    """Check up to two newly separated values against their own enlarged crops."""
    seen = Counter(v for row in prior for v in row[1:] if _number(v))
    added = []
    for row, band in zip(cells, bounds):
        for value, box in zip(row[1:], band[1:]):
            if _number(value):
                if seen[value]:
                    seen[value] -= 1
                else:
                    added.append((value, box))
    if not added:
        return False
    with ocr_crops.line_reader() as api:
        for value, box in (added[:1] + added[-1:] if len(added) > 1 else added):
            if time.monotonic() >= deadline:
                return False
            text, _ = ocr_crops.recognize(api, ocr_crops.prepare(image, box))
            if not text or text.replace(" ", "") != value.replace(" ", ""):
                return False
    return time.monotonic() < deadline


def drafts(image, request, tables):
    """Produce at most two alternatives with the same signed amount order."""
    lines = request.get('lines', [])
    rects = request.get('lineRects', [])
    if (len(tables) != 1 or len(request.get('tables', [])) > 1
            or request.get('factor', 1) != 1 or image.width*image.height > 4_000_000
            or not 10 <= len(lines) == len(rects) <= 500 or image.mode != 'L'
            or any(t.get('redacted') or t.get('_image') or t.get('_headerParts')
                   or t.get('fallback') for t in [*tables,*request.get('tables', [])])
            or any(not (0 <= l <= x < r <= image.width and 0 <= t <= y < b <= image.height)
                   for (_, x, y), (l,t,r,b) in zip(lines, rects))):
        return
    height = median(b-t for _, t, _, b in rects)
    marks = [(*p, b) for p,b in zip(lines,rects)]
    rows = _bands(marks, height)
    lanes = _lanes(rows, height, image.width)
    if not lanes or not 1 <= lanes[0] <= 12 or len(rows) > 100:
        return
    first, edges, cuts = lanes
    # A vertically centered label over the stub can be higher than all of the
    # period headings. Group the headings first, then attach just this stub.
    for i in range(first-1):
        left, right = rows[i], rows[i+1]
        if (len(left) > 1 and left[0][3][2] < cuts[0] and right[0][1] > cuts[0]
                and left[1][1] > cuts[0] and len(left)+len(right) == len(edges)+1
                and abs(median(p[2] for p in left[1:]) - median(p[2] for p in right)) < .4*height):
            rows[i:i+2] = [sorted(left+right, key=lambda x: x[1])]
            lanes = first-1, edges, cuts
            break
    proposal = _project(rows, height, lanes)
    if not proposal or fast_layout.solid_bar(image):
        return
    yield proposal
    wrapped = _wrap(*proposal, lanes[0], height)
    if wrapped:
        yield wrapped


def propose(image, request, tables, deadline):
    if time.monotonic() >= deadline:
        return
    options = list(drafts(image, request, tables))
    if not options:
        return
    original = tables[0]
    prior = original['cells']
    amounts, labels = _quality(prior)
    tokens = _tokens(prior)
    best = None
    for cells, bounds in options:
        if time.monotonic() >= deadline or cells == prior:
            continue
        figures, named = _quality(cells)
        if (figures < amounts or named < labels or tokens - _tokens(cells)
                or not _preserved(prior, cells)):
            continue
        if len(cells[0]) != len(prior[0]) and figures < amounts + 2:
            continue
        extra = sum((_tokens(cells)-tokens).values())
        # A supported wrap or a line with no surviving text in the draft is
        # positive evidence. More rows by itself is not.
        empty = any(not any(row) for row in prior)
        wrap = len(cells) < len(options[0][0])
        if not (figures > amounts or named > labels or extra >= 2 and len(cells) > len(prior)
                or wrap or empty and len(cells) < len(prior)
                or len(cells[0]) == len(prior[0]) and _restores_heading(prior, cells)):
            continue
        # Both drafts have the same figures. Prefer the shorter version only
        # when the line break and indentation support a wrap.
        score = figures, named, -len(cells)
        if not best or score > best[0]:
            best = score, cells, bounds
    if best and time.monotonic() < deadline:
        _, cells, bounds = best
        verified = grid.reviewed_grid(image, request, {'boxes':original.get('boxes', [])}, cells, bounds)
        if (verified and time.monotonic() < deadline
                and (best[0][0] == amounts or _confirm_split(image, prior, cells, bounds, deadline))):
            return verified
