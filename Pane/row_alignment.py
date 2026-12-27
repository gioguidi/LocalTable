"""Reconcile printed label lines between fixed numeric rows of one statement.

Only label crops may be combined or divided. Keep every observed amount and
its crop, including empty cells on sparse rows. Ambiguous changes abstain.
"""
import re

import fast_layout
import recover_layout
import statement_grid as grid
import table_structure


def _wraps(parts, height):
    """Require a visible hanging indent or a phrase spanning the line break."""
    a, _, _, top = parts[0]
    b, _, _, bottom = parts[-1]
    if (a.endswith((".", ":")) or len(a.split()) < 2
            or any(not .55*height < q[2]-p[2] < 1.65*height for p, q in zip(parts, parts[1:]))
            or any(abs(p[3][0]-bottom[0]) > .45*height for p in parts[1:])):
        return False
    tail = " ".join(p[0] for p in parts[1:])
    if a.count("(") > a.count(")") and a.count("(")-a.count(")") == tail.count(")")-tail.count("("):
        return True
    if not .3*height <= bottom[0]-top[0] <= 2*height:
        return False
    if "," in a and b.startswith(("and ", "or ")):
        return True
    if len(a.split()) < 3:
        return False
    if (b[:1].islower() or len(a.split()) >= 5) and a.lower().endswith(
            (" of", " and", " to", " for", " by", " the", " into", " from", " before", " after",
             " on", " in", " a", " an")):
        return True
    return (len(a.split()) >= 4 and b[:1].islower() and len(b.split()) >= 2
            and not a.isupper() and not b.endswith(":"))


def _blank(image, right, top, bottom, height):
    if not (0 < right < image.width and 0 <= top < bottom <= image.height
            and bottom-top >= .45*height):
        return False
    if recover_layout._clear_section(image, right, top, bottom, height, []):
        return True
    # Some statements have a shaded period column. Verify a continuous
    # fill byte-for-byte, including the margins, without masking any mark.
    margin = max(1, int(height/4))
    if top < margin or bottom+margin > image.height:
        return False
    region = image.crop((right, top-margin, image.width, bottom+margin))
    return (region.getextrema()[0] >= 100
            and region.tobytes() == region.crop((0, 0, region.width, 1)).tobytes()*region.height)


def _wrap(start, end, labels, boxes, height, image):
    """Check all short suffixes of a label-only run ending on a fixed amount."""
    candidates = []
    for first in range(max(start, end-2), end):
        lines = labels[first:end+1]
        if any(len(part) != 1 for part in lines):
            continue
        parts = [line[0] for line in lines]
        if not _wraps(parts, height):
            continue
        following = labels[end+1] if end+1 < len(labels) else []
        if (following and abs(following[0][3][0]-parts[-1][3][0]) < .3*height
                and parts[0][0].count("(") == parts[0][0].count(")")):
            continue
        right = boxes[end][0][2]
        if any(p[3][2] > right for p in parts[:-1]):
            continue
        if all(_blank(image, right, max(p[3][1], boxes[i][0][1]),
                      min(p[3][3], boxes[i][0][3]), height)
               for i, p in enumerate(parts[:-1], first)):
            candidates.append(first)
    return candidates[0] if len(candidates) == 1 else end


def _section(i, rows, boxes, labels, height, image, marks):
    """A heading below an amount line may have been attached to its label."""
    if len(labels[i]) != 2:
        return
    (text, _, y, a), (title, _, z, b) = labels[i]
    if (not title[:1].isupper() or not text[:1].isupper() or not .65*height < z-y < 1.65*height
            or abs(a[0]-b[0]) > .35*height or grid._continuation(text, title, False)):
        return
    children = labels[i+1:i+3]
    if any(len(line) != 1 or not line[0][0][:1].isupper() for line in children):
        return
    first, second = (line[0][3][0] for line in children)
    if first-b[0] < .45*height or abs(second-first) > .3*height:
        return
    left, top, right, bottom = boxes[i][0]
    cut = (y+z)//2
    above = [m for crop in boxes[i][1:] for m in grid._marks(crop, marks)]
    start, stop = max(b[1], cut), min(b[3], bottom)
    if (not 0 < b[2] < right < image.width or stop-start < .45*height
            or any(m[2] >= cut for m in above)
            or not recover_layout._clear_section(image, right, start, stop, height, above)):
        return
    return ([text, *rows[i][1:]], [[left, top, right, cut], *boxes[i][1:]]), (
            [title]+[""]*(len(rows[i])-1), [[left, cut, right, bottom]]+[None]*(len(rows[i])-1))


def _below_periods(i, rows, boxes, labels, marks, height, image, anchored):
    """Separate a section title below the period or repeated unit line."""
    row, crops = rows[i], boxes[i]
    if (len(labels[i]) != 1 or not row[0][:1].isupper() or not all(row[1:])
            or not (all(grid._YEAR.fullmatch(s) for s in row[1:])
                    or len(set(row[1:])) == 1 and grid._schedule_unit(row[1]))):
        return False
    label = labels[i][0]
    following = labels[i+1] if i+1 < len(rows) else []
    if len(following) != 1:
        return False
    child = following[0]
    if i+1 in anchored and i+2 in anchored:
        if (child[3][0]-label[3][0] < .45*height
                or abs(anchored[i+2][3][0]-child[3][0]) > .3*height):
            return False
    elif any(rows[i+1][1:]) or not row[0].isupper() or i+2 not in anchored:
        return False
    dates = [grid._marks(c, marks) for c in crops[1:]]
    if any(len(part) != 1 or not .9*height < label[2]-part[0][2] < 2.5*height for part in dates):
        return False
    _, top, right, bottom = label[3]
    return (right < crops[0][2] and _blank(image, crops[0][2], top, bottom, height))


def _header(rows, boxes, year, labels, marks, height):
    # A parenthetical title can wrap over multiple lines above the years.
    merged = []
    for i in range(year):
        row, box = rows[i], boxes[i]
        if not any(row[1:]) and len(labels[i]) > 1:
            return
        if i and not any(rows[i-1][1:]) and not any(row[1:]) and row[0]:
            prior, current = labels[i-1:i+1]
            if (len(prior) == len(current) == 1 and _wraps(prior+current, height)
                    and rows[i-1][0].count("(") > rows[i-1][0].count(")")):
                before, areas = merged.pop()
                crop = [min(areas[0][0], box[0][0]), areas[0][1], max(areas[0][2], box[0][2]), box[0][3]]
                row, box = [before[0]+" "+row[0], *row[1:]], [crop, *box[1:]]
        merged.append((row, box))
    parts = labels[year]
    row, box = rows[year], boxes[year]
    if len(parts) == len(row) and re.search(r"\b(?:thousands?|millions?|billions?)\b", parts[-1][0], re.I):
        dates = [p for b in box[1:] for p in grid._marks(b, marks)]
        if (len(dates) == len(row)-1 and max(abs(p[2]-parts[-1][2]) for p in dates) < .5*height
                and all(abs(p[3][0]-parts[0][3][0]) < .4*height for p in parts)
                and all(q[2]-p[2] > .6*height for p, q in zip(parts, parts[1:]))
                and all(re.findall(r"\b(?:19|20)[0-9]{2}\b", p[0]) == [value]
                        for p, value in zip(parts[:-1], row[1:]))):
            left, top, right, bottom = box[0]
            for p, q in zip(parts, parts[1:]):
                cut = (p[2]+q[2])//2
                merged.append(([p[0]]+[""]*(len(row)-1), [[left, top, right, cut]]+[None]*(len(row)-1)))
                top = cut
            row, box = [parts[-1][0], *row[1:]], [[left, top, right, bottom], *box[1:]]
    return merged+[(row, box)]


def _anchors(rows, boxes, year, labels, marks, height, matches, amounts):
    """Match printed baselines to a unique label line without moving any amount."""
    anchored = {}
    for i, band in zip(matches, amounts):
        aligned = [p for p in labels[i] if all(abs(p[2]-v[0]) < .50*height for v in band)]
        if len(aligned) == 1:
            anchored[i] = aligned[0]
    # Currency prefixes can prevent a complete baseline vote. Accept an
    # extra anchor only if every period has a single co-linear observation.
    for i in range(year + 1, len(rows)):
        if i in matches or not labels[i] or not all(rows[i][1:]):
            continue
        printed = [grid._marks(b, marks) for b in boxes[i][1:]]
        if not all(len(m) == 1 and m[0][0] == value and re.search(r"\d", value)
                   for m, value in zip(printed, rows[i][1:])):
            continue
        aligned = [p for p in labels[i] if all(abs(p[2]-m[0][2]) < .5*height for m in printed)]
        if len(aligned) == 1:
            anchored[i] = aligned[0]
    return anchored


def align(image, request, tables):
    """Refine one statement while the caller still reserves a second for verification."""
    if (len(tables) != 1 or len(request.get("tables", [])) > 1 or request.get("factor", 1) != 1
            or image.mode != "L" or image.width*image.height > 4_000_000):
        return
    table = tables[0]
    rows = table["cells"]
    boxes = table.get("boxes") or []
    lines, rects = request.get("lines", []), request.get("lineRects", [])
    if (not 8 <= len(lines) == len(rects) <= 500 or not 4 <= len(rows) == len(boxes) <= 100
            or not 3 <= len(rows[0]) <= 7 or len(rows)*len(rows[0]) > 500
            or any(len(row) != len(rows[0]) or len(row) != len(crops) or not any(row)
                   for row, crops in zip(rows, boxes))
            or table.get("fallback") or table.get("_headerParts")
            or any(t.get("redacted") for t in [table, *request.get("tables", [])])):
        return
    years = [i for i, row in enumerate(rows[:7]) if all(grid._YEAR.fullmatch(s) for s in row[1:])]
    bands = table_structure._amount_bands(lines, rects)
    if len(years) != 1 or not bands:
        return
    year = years[0]
    if len(set(rows[year][1:])) != len(rows[year])-1:
        return
    height, amounts = bands
    matches = table_structure._match_bands(rows, boxes, amounts)
    if not matches or matches[0] <= year:
        return
    if (any(not (0 <= l <= x < r <= image.width and 0 <= t <= y < b <= image.height)
            for (_, x, y), (l, t, r, b) in zip(lines, rects))
            or any(not (0 <= l < r <= image.width and 0 <= t < b <= image.height)
                   for row in boxes for l, t, r, b in filter(None, row))):
        return
    units = {s.lower() for row in rows[:matches[0]] for s in row if grid._schedule_unit(s)}
    if len(units) > 1:
        return
    marks = [(*line, rect) for line, rect in zip(lines, rects)]
    labels = []
    for row, crops in zip(rows, boxes):
        parts = grid._marks(crops[0], marks)
        labels.append(parts if " ".join(p[0] for p in parts) == row[0] else [])
    anchored = _anchors(rows, boxes, year, labels, marks, height, matches, amounts)
    result = _header(rows, boxes, year, labels, marks, height)
    if not result:
        return
    start = year+1
    for i in range(year, min(year+2, matches[0])):
        if not _below_periods(i, rows, boxes, labels, marks, height, image, anchored):
            continue
        if i == year:
            result.pop()
        gaps = len(rows[i])-1
        result.append((["", *rows[i][1:]], [None, *boxes[i][1:]]))
        result.append(([rows[i][0]]+[""]*gaps, [boxes[i][0]]+[None]*gaps))
        start = i+1
        break
    body = len(result)
    for i in range(start, len(rows)):
        if not any(rows[i][1:]):
            continue
        first, split = i, None
        if i in anchored:
            if i > start:
                first = _wrap(start, i, labels, boxes, height, image)
            if (i+1 in anchored and i+2 in anchored and first == i
                    and anchored[i] == labels[i][0]):
                split = _section(i, rows, boxes, labels, height, image, marks)
        result.extend(zip(rows[start:first], boxes[start:first]))
        if split:
            result.extend(split)
        elif first < i:
            label = " ".join(row[0] for row in rows[first:i+1])
            crop = [min(b[0][0] for b in boxes[first:i+1]), boxes[first][0][1], *boxes[i][0][2:]]
            result.append(([label, *rows[i][1:]], [crop, *boxes[i][1:]]))
        else:
            result.append((rows[i], boxes[i]))
        start = i+1
    result.extend(zip(rows[start:], boxes[start:]))
    cells, bounds = map(list, zip(*result))
    if cells == rows:
        return
    # A partially repaired sequence can shift later figures to a different
    # wrong row. Leave the entire draft alone on an unresolved continuation.
    for a, b in zip(cells[body:], cells[body+1:]):
        if not any(a[1:]) and b[0][:1].islower() and not a[0].endswith(":"):
            return
    if not fast_layout.solid_bar(image):
        return grid.reviewed_grid(image, request, table, cells, bounds)
