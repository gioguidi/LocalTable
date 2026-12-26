"""Propose a single financial grid from pixels. Only Vision supplies its text."""
import base64
from bisect import bisect_right
from collections import Counter
import json
import os
import re
from statistics import median
import subprocess
import sys
import time

import fast_layout
from finance_amounts import SIGNS, _SCALE, _units
import statement_grid
import third_integrity
import third_reader

_YEAR = re.compile(r"\b(?:19|20)[0-9]{2}\b")
_AMOUNT = re.compile(r"[($£€¥+−–-]*\s*[0-9][0-9.,’']*\s*%?\)?")


def _count(grid):
    return sum(bool(_AMOUNT.fullmatch(s)) for row in grid for s in row)


def eligible(request, tables):
    lines = request.get("lines", [])
    if (not 8 <= len(lines) <= 600 or len(lines) != len(request.get("lineRects", []))
            or request.get("factor", 1) != 1 or not 1 <= len(tables) <= 3):
        return False
    # Preserve a native multilevel heading. In particular, a date caption
    # spanning several years isn't evidence that one of those years is missing.
    cells = tables[0]["cells"]
    observed = sum(bool(_AMOUNT.fullmatch(s)) for s, _, _ in lines)
    years = sum(bool(_YEAR.search(s)) for s, _, _ in lines)
    if not 2 <= years <= 12 or observed < 5:
        return False
    if (sum(bool(_YEAR.search(s)) for s in cells[0]) < 2
            and any(sum(bool(_YEAR.search(s)) for s in row) >= 2 for row in cells[1:3])
            and observed <= sum(_count(t["cells"]) for t in tables)):
        return False
    if (len(tables) == 1 and len(cells[0]) >= 3 and all(any(row) for row in cells)
            and any(all(_YEAR.search(s) for s in row[1:]) for row in cells[:3])):
        # Retry only on explicit evidence of merged figures, a lost label,
        # or a label split between otherwise empty bands.
        split = any(not any(a[1:]) and not any(b[1:]) for a, b in zip(cells, cells[1:]))
        merged = any(re.search(r"\d\s+[(+-]?\d[0-9]*,", s) for row in cells[1:] for s in row[1:])
        missing_label = (len(cells) > 1 and not cells[1][0].strip()
                         and all(_AMOUNT.fullmatch(s) for s in cells[1][1:]))
        return merged or split or missing_label
    return True


def _cuts(bands, limit):
    """Accept neighboring bands with a modest gap or overlap, never crossed cuts."""
    if any(not 0 <= a < b <= limit for a, b in bands):
        return
    cuts = []
    for (a, b), (c, d) in zip(bands, bands[1:]):
        cut = round((b + c) / 2)
        if not a + 2 < cut < d - 2 or abs(b - c) > .6 * min(b - a, d - c):
            return
        cuts.append(cut)
    return cuts


def _captions(top, lines, rects):
    """Keep printed title lines above the detected table, in reading order."""
    h = median(b - t for _, t, _, b in rects)
    levels = []
    for y in sorted(y for (_, _, y), (_, _, _, b) in zip(lines, rects) if y < top and b <= top + .15 * h):
        if not levels or y - levels[-1] > .55 * h:
            levels.append(y)
    if not levels:
        return []
    return [round((a + b) / 2) for a, b in zip(levels, levels[1:])] + [top]


def _year_cuts(ys, lines, rects):
    """Split a merged heading band only around an unambiguous year row."""
    pitch = median(b - t for _, t, _, b in rects)
    levels = []
    for text, _, y in sorted(lines, key=lambda v: v[2]):
        band = bisect_right(ys, y)
        if band > 2:
            break
        if not levels or levels[-1][0] != band or y - levels[-1][1] > .55 * pitch:
            levels.append([band, y, 0])
        if _YEAR.fullmatch(text.strip()):
            levels[-1][2] += 1
    years = [i for i, (_, _, count) in enumerate(levels) if count >= 2]
    if len(years) != 1:
        return ys
    index = years[0]
    band = levels[index][0]
    extra = [round((a + b) / 2) for i, ((r, a, _), (s, b, _)) in enumerate(zip(levels, levels[1:]))
             if r == band == s and i <= index and b - a > .7 * pitch]
    return sorted(ys + extra)


def project(image, request, tables, detections):
    """Refuse ambiguous geometry. A repair always retains a table-level warning."""
    rows = sorted((b[1], b[3]) for k, b, _ in detections if k == "row")
    cols = sorted((b[0], b[2]) for k, b, _ in detections if k == "column")
    lines, rects = request["lines"], request["lineRects"]
    if (not 3 <= len(rows) <= 100 or not 2 <= len(cols) <= 12
            or sum(k == "table" for k, _, _ in detections) != 1
            or any(not .80 <= p <= 1 for k, _, p in detections if k in ("row", "column"))):
        return
    xs, ys = _cuts(cols, image.width), _cuts(rows, image.height)
    if not xs or not ys:
        return
    captions = _captions(rows[0][0], lines, rects)
    if len(captions) > 3:
        return
    ys = _year_cuts(captions + ys, lines, rects)
    nr, nc = len(ys) + 1, len(xs) + 1
    if nr > len(rows) + len(captions) + 3 or nr * nc > 500:
        return
    if all(len(t["cells"][0]) == nc for t in tables):
        old_rows = sum(len(t["cells"]) for t in tables)
        # A wrapped header can look like two complete rows. Row predictions
        # alone cannot justify moving every value in a native grid.
        if len(tables) == 1:
            if old_rows == nr or not tables[0].get("estimated"):
                return
        elif old_rows > nr:
            return
    if any(fast_layout.redacted(image, box) for t in tables + request["tables"]
           for row in t.get("boxes", []) for box in row if box):
        return
    xedges = [0] + xs + [image.width]
    yedges = [0] + ys + [image.height]
    parts = [[[] for _ in range(nc)] for _ in range(nr)]
    # Account for each entire line once. Reject figures straddling a column cut.
    for (text, x, y), (left, _, right, _) in zip(lines, rects, strict=True):
        r, c = bisect_right(ys, y), bisect_right(xs, x)
        overlap = min(right, xedges[c + 1]) - max(left, xedges[c])
        if _AMOUNT.fullmatch(text) and overlap < .6 * (right - left):
            return
        parts[r][c].append((y, x, text))
    cells = []
    for row in parts:
        values = []
        for field in row:
            if sum(bool(_AMOUNT.fullmatch(s)) for _, _, s in field) > 1:
                return
            if any(s in "$£€¥%" for _, _, s in field):
                field.sort(key=lambda v: v[1])
            else:
                field.sort()
            values.append(" ".join(t for _, _, t in field))
        cells.append(values)
    if not all(any(row) for row in cells) or _count(cells) < sum(_count(t["cells"]) for t in tables):
        return
    if not any(sum(bool(_YEAR.search(s)) for s in row) >= 2 for row in cells[:len(captions) + 3]):
        return
    bounds = [[[l, t, r, b] for l, r in zip(xedges, xedges[1:])] for t, b in zip(yedges, yedges[1:])]
    return dict(cells=cells, boxes=bounds, estimated=True, recovered=True, fallback=False,
                layoutWarning=True, _statement=True)


def propose(image, request, tables, deadline):
    """Try one bounded repair, leaving the standard readers time to check the cells."""
    try:
        model = third_reader.HERE / third_integrity.LAYOUT_NAME
        if (image.width * image.height > 4_000_000 or max(image.size) > 4096
                or not model.is_file() or not third_reader.available() or not eligible(request, tables)):
            return
        seconds = min(2.3, deadline - time.monotonic() - 2)
        if seconds < .6:
            return
        job = subprocess.run(
            [sys.executable, "-IBS", str(third_reader.HERE / "structure_model.py")],
            input=base64.b64decode(request["scanPNG"], validate=True),
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True, timeout=seconds,
            env=third_reader.worker_environment())
        return project(image, request, tables, json.loads(job.stdout))
    except (OSError, subprocess.SubprocessError, ArithmeticError, ValueError, TypeError,
            KeyError, IndexError, RecursionError):
        return


def _year_anchors(rows, width):
    for index, row in enumerate(rows[:3]):
        years = [(int(s), x) for s, x, _ in row if _YEAR.fullmatch(s)]
        if not 2 <= len(years) <= 6:
            continue
        if {b - a for (a, _), (b, _) in zip(years, years[1:])} not in ({1}, {-1}):
            return
        centers = [x for _, x in years]
        pitch = median(b - a for a, b in zip(centers, centers[1:]))
        if (pitch < 30 or centers[0] - pitch / 2 < .2 * width
                or not .1 * pitch < width - centers[-1] < .8 * pitch
                or any(abs(b - a - pitch) > .12 * pitch for a, b in zip(centers, centers[1:]))):
            return
        return index, centers, pitch


def _intact_figures(row):
    # Compare signed digits and scale without making a currency decision.
    # Only the comparison ignores a detached S. Keep the actual OCR text.
    figures = Counter()
    for s in row[1:]:
        text = s.removeprefix("S ").removesuffix(" $")
        if _AMOUNT.fullmatch(text):
            figures[text.replace(" ", "").strip("$£€¥")] += 1
    return figures


_PERIOD_TITLE = re.compile(
    r"(?:(?:as of */ *)?(?:for (?:the )?)?(?:fiscal )?years? ended|as of)(?: +(.+))?", re.I)


def _printed_header(image, request, table, rows):
    """Recover printed header lines without re-projecting the body."""
    old, boxes = table["cells"], table.get("boxes") or []
    n = len(old[0]) - 1
    if (not 2 <= n <= 6 or len(rows) < 5 or len(boxes) != len(old)
            or len(old) < 3 or table.get("_headerParts")
            or any(len(row) != n+1 or len(band) != n+1 for row, band in zip(old, boxes))):
        return
    upper, lower = rows[:2]
    # A section title printed *below* adjacent years can be absorbed into the
    # empty upper-left corner. Require exact agreement on every word and year.
    if len(upper) == n and len(lower) == 1:
        label, x, _ = lower[0]
        if (len(label) <= 3 or not label[:1].isupper() or any(ch.isdigit() for ch in label)
                or re.search(r"\b(?:thousands?|millions?|billions?|dollars?|euros?|pounds?)\b", label, re.I)
                or _PERIOD_TITLE.fullmatch(label)
                or old[0] != [label] + [s for s, _, _ in upper]
                or not any(re.search(r"[0-9]", v) for v in old[1][1:])):
            return
        anchors = _year_anchors([upper], image.width)
        if not anchors or len(anchors[1]) != n or x >= anchors[1][0] - anchors[2]/2:
            return
        # Require a visible section break, either indentation or a change
        # from a capitalized heading to mixed-case detail labels.
        rects = {tuple(line): box for line, box in zip(request["lines"], request["lineRects"])}
        l, top, _, bottom = rects[lower[0]]
        item = rows[2][0]
        heading = label.isupper() and any(c.islower() for c in item[0])
        if (item[0] != old[1][0] or (not heading and rects[item][0] - l < .5*(bottom-top))
                or max(rects[t][3] for t in upper) >= top or rects[item][1] <= bottom):
            return
        title = [""] + old[0][1:]
        return _restore_header(image, request, table, rows, title, [label] + [""]*n, anchors, 1)
    if len(lower) not in (n, n+1):
        return
    periods = lower[-n:]
    full_dates = " " in periods[0][0]
    years = []
    for text, x, y in periods:
        date, _, year = text.rpartition(" ")
        if (not _YEAR.fullmatch(year) or bool(date) != full_dates
                or (date and not statement_grid.MONTH_DAY.fullmatch(date.replace(". ", " ")))):
            return
        years.append((year, x, y))
    anchors = _year_anchors([years], image.width)
    if not anchors:
        return
    _, centers, pitch = anchors
    unit = lower[0][0] if len(lower) > n else ""
    if unit and (lower[0][1] >= centers[0] - pitch/2 or any(c.isdigit() for c in unit)
                 or not any(c.isalpha() for c in unit)):
        return
    dates = [unit] + [s for s, _, _ in periods]
    first = 1
    if len(upper) == n:
        # Month/day and year can be grouped by column, or all headings
        # can be collapsed into one spanning cell with an optional unit.
        days = [s for s, _, _ in upper]
        stacked = [unit] + [s+" "+year for s, year in zip(days, dates[1:])]
        spanning = [" ".join(s for s in [unit, *days, *dates[1:]] if s)] + [""]*n
        if (full_dates or old[0] not in (stacked, spanning)
                or any(not statement_grid.MONTH_DAY.fullmatch(day) or abs(x-cx) > .2*pitch
                       for (day, x, _), cx in zip(upper, centers))):
            return
        title = [""] + days
    elif len(upper) == 1:
        text, x, _ = upper[0]
        match = _PERIOD_TITLE.fullmatch(text)
        if not match or (match[1] and not statement_grid.MONTH_DAY.fullmatch(match[1])):
            return
        # A spanning title is centered over the group, whose width grows
        # with the number of years. A left title needs a date and units.
        if abs(x - (centers[0]+centers[-1])/2) <= .2*(centers[-1]-centers[0]):
            col = 1
        elif (match[1] and statement_grid._SCALE.fullmatch(unit)
              and x < centers[0] - pitch and old[0] == dates):
            rects = {tuple(line): box for line, box in zip(request["lines"], request["lineRects"])}
            left, top, _, bottom = rects[upper[0]]
            if abs(left - rects[lower[0]][0]) > bottom-top:
                return
            col = 0
        elif abs(x-centers[-1]) <= .2*pitch:
            col = n
        else:
            return
        title = [""]*(n+1)
        title[col] = text
        # The draft may contain only the dates, one concatenated cell, or
        # neither line. In the latter case require both native lines too.
        printed = [s for s in dates if s]
        if old[0] != dates and [s for s in old[0] if s] != [" ".join([text, *printed])]:
            native = request["tables"][0]["cells"]
            if [[s for s in row if s] for row in native[:2]] != [[text], printed]:
                return
            first = 0
    else:
        return

    return _restore_header(image, request, table, rows, title, dates, anchors, first)


def _restore_header(image, request, table, rows, title, dates, anchors, first):
    old, boxes = table["cells"], table["boxes"]
    _, centers, pitch = anchors
    n = len(centers)
    cuts = [round((a+b)/2) for a, b in zip(centers, centers[1:])]
    edges = [0, round(centers[0] - pitch/2), *cuts, image.width]
    # Confirm the date centers actually correspond to the existing amounts.
    def aligned(row, band):
        return all(b and b[0] <= x < b[2] and re.search(r"[0-9]", v)
                   for b, x, v in zip(band[1:], centers, row[1:]))

    headers = [title, dates]
    if len(rows[2]) == 1 and statement_grid._SCALE.fullmatch(rows[2][0][0]):
        # A centered units line can be lost along with the period caption.
        # Require the original grid to corroborate all three printed lines.
        unit, x, _ = rows[2][0]
        if (abs(x - (centers[0]+centers[-1])/2) > .2*pitch
                or any(c.isdigit() for c in unit)):
            return
        headers.append(["", unit] + [""]*(n-1))
        if request["tables"][0]["cells"][:3] != headers or old[0] != dates:
            return

    if ((len(headers)+len(old)-first)*(n+1) > 500
            or sum(aligned(row, band) for row, band in zip(old[first:], boxes[first:])) < 3):
        return
    end = min((b[1] for b in boxes[first] if b), default=0)
    size = len(headers)
    if end > image.height or not max(y for _, _, y in rows[size-1]) < end <= min(y for _, _, y in rows[size]):
        return
    crops = _header_crops(image, rows[:size], end, edges, headers)
    if crops:
        return statement_grid.reviewed_grid(image, request, table, headers + old[first:], crops + boxes[first:])


def _header_crops(image, rows, end, edges, headers):
    """Require one distinct band of ink per heading, even on ruled scans."""
    region = (0, 0, image.width, end)
    if fast_layout.redacted(image, region):
        return
    _, mask = fast_layout._text_mask(image.crop(region))
    ink = [(a, b) for a, b in fast_layout._runs(mask.getprojection()[1]) if b-a >= 3]
    # Slightly sloping rules can leave short, widely separated fragments.
    # Ignore only sparse fragments outside verified lines.
    bands = [(a, b) for a, b in ink if any(a <= row[0][2] < b for row in rows)]
    if len(bands) != len(rows):
        return
    height = min(b-a for a, b in bands)
    for a, b in ink:
        if (a, b) not in bands:
            piece = mask.crop((0, a, image.width, b))
            left, _, right, _ = piece.getbbox()
            if (b-a > .4*height or right-left < .5*image.width
                    or piece.histogram()[255] > .25*piece.width*piece.height):
                return
    cuts = [0] + [(b+c)//2 for (_, b), (c, _) in zip(bands, bands[1:])] + [end]
    result = []
    for i, (row, fields, (a, b)) in enumerate(zip(rows, headers, bands)):
        if any(not a <= y < b for _, _, y in row):
            return
        top, bottom = cuts[i:i+2]
        boxes = [[l, top, r, bottom] for l, r in zip(edges, edges[1:])]
        # A shared period title or unit spans the amount columns.
        if len(row) == 1 and i in (0, 2):
            col = fields.index(row[0][0])
            if mask.crop((0, a, edges[col], b)).getbbox():
                return
            boxes = [None] * len(fields)
            boxes[col] = [edges[col], top, image.width, bottom]
        for text, box in zip(fields, boxes):
            if box and bool(text) != bool(mask.crop((box[0], a, box[2], b)).getbbox()):
                return
        result.append(boxes)
    return result


def _edge_rule(image, boxes, height):
    """Check that the cropped top edge contains only the table's ruling."""
    bottom = boxes[0][1]
    if not 0 < bottom <= height/2 or any(b[1] != bottom for b in boxes):
        return False
    # Stay clear of vertical rules. A horizontal rule, even slightly tilted,
    # crosses each column once. Gaps, thick marks or extra ink block deletion.
    margin = max(2, round(.2*height))
    for l, _, r, _ in boxes:
        if r-l < 3*margin:
            return False
        strip = image.crop((l+margin, 0, r-margin, bottom)).point(lambda p: int(p < 145))
        pixels = strip.tobytes()
        previous = None
        for x in range(strip.width):
            column = pixels[x::strip.width]
            stroke = column.strip(b"\0")
            top = column.find(b"\1")
            if (not 1 <= len(stroke) <= .15*height or 0 in stroke
                    or previous is not None and abs(top - previous) > 1):
                return False
            previous = top
    return True


def _blank_band(image, request, table, rows):
    """Discard a short empty band only when all its ink belongs elsewhere."""
    old, boxes = table["cells"], table.get("boxes") or []
    blanks = [i for i, row in enumerate(old) if not any(row)]
    if (len(blanks) != 1 or table.get("estimated") or table.get("recovered")
            or len(old) != len(boxes) or not 4 <= len(old) <= 100
            or any(len(row) != len(old[0]) or len(band) != len(row) for row, band in zip(old, boxes))):
        return
    i = blanks[0]
    if i+1 == len(old) or not all(boxes[i+1]):
        return
    band = boxes[i+1]
    if any(not (0 <= l < r <= image.width and 0 <= t < b <= image.height) for l, t, r, b in band):
        return
    height = median(b-t for _, t, _, b in band)
    if i == 0:
        if (not all(_AMOUNT.fullmatch(v) and not _YEAR.fullmatch(v) for v in old[1])
                or any(rect[1] < band[0][1] for rect in request["lineRects"])
                or not _edge_rule(image, band, height)):
            return
    else:
        # A heading can be cut in half, with the upper part in an empty
        # row. Require a single ink run *across* the cut and no amount ink.
        if (not _year_anchors(rows, image.width) or not all(boxes[i])
                or any(old[i-1][1:]) or any(old[i+1][1:]) or not old[i+1][0]):
            return
        left, cut, right, bottom = band[0]
        top = boxes[i][0][1]
        if (not 0 <= top < cut or cut-top > height or any(b[1] != top or b[3] != cut for b in boxes[i])):
            return
        ink = image.crop((0, top, image.width, bottom)).point(lambda p: int(p < 145))
        runs = fast_layout._runs(ink.getprojection()[1])
        hits = [s for s, _, y in request["lines"] if top <= y < bottom]
        bounds = ink.getbbox()
        if (hits != [old[i+1][0]] or len(runs) != 1 or not 0 < runs[0][0] < cut-top < runs[0][1]
                or bounds[0] < left or bounds[2] > right):
            return
        band = [[left, top, right, bottom], *band[1:]]
    return statement_grid.reviewed_grid(image, request, table, old[:i] + old[i+1:],
                                        boxes[:i] + [band] + boxes[i+2:])


def aligned_periods(image, request, tables):
    """Compare the chosen grid to repeated year anchors and printed numeric rows.

    Only remove extra columns when the body fits one value per year.
    If full reconstruction fails, check for a missing or collapsed header
    that can be restored independently of all body amounts.
    """
    lines, rects = request.get("lines", []), request.get("lineRects", [])
    if (len(tables) != 1 or len(request["tables"]) != 1 or request.get("factor", 1) != 1
            or not 8 <= len(lines) <= 500 or len(lines) != len(rects)
            or image.width * image.height > 4_000_000 or tables[0].get("fallback")):
        return
    old = tables[0]["cells"]
    if not old or len(old) > 105 or not 2 <= len(old[0]) <= 13:
        return
    rows = statement_grid.printed_rows(lines, rects)
    return (_realign(image, request, tables, rows)
            or _printed_header(image, request, tables[0], rows)
            or _blank_band(image, request, tables[0], rows))


def _realign(image, request, tables, rows):
    old = tables[0]["cells"]
    anchors = _year_anchors(rows, image.width)
    if not anchors:
        return
    index, centers, pitch = anchors
    count = len(centers)
    if not 3 <= len(rows) - index - 1 <= 100 or len(rows) * (count+1) > 500:
        return
    dates = (index == 1 and len(rows[0]) == count and all(
        statement_grid.MONTH_DAY.fullmatch(s) and abs(x - center) < .22 * pitch
        for (s, x, _), center in zip(rows[0], centers)))
    if len(rows) != len(old) + int(dates):
        return
    if not dates and not count + 1 < len(old[0]) <= 2 * count + 1:
        return
    # A repair can change boundaries, never the sequence of periods or
    # the association between a printed day and its year.
    years = [s for s, _, _ in rows[index] if _YEAR.fullmatch(s)]
    header = " ".join(" ".join(old[index - int(dates)]).split())
    if _YEAR.findall(header) != years:
        return
    if dates and any(day + " " + year not in header for (day, _, _), year in zip(rows[0], years)):
        return

    candidate = _project_annual(image, request, rows, anchors)
    if not candidate:
        return
    cells, bounds = candidate
    # Keep each intact figure in its original row on column-only repairs.
    for r in range(index + 1, len(cells)):
        prior = old[r - int(dates)]
        if (any(v.strip() in ("−", "+", "(", ")", "%") for v in prior[1:])
                or _intact_figures(prior) - _intact_figures(cells[r])):
            return
    for grid in (tables[0].get("boxes") or [], request["tables"][0].get("boxes") or [], bounds):
        boxes = [box for row in grid for box in row if box]
        if (len(boxes) > 500 or sum((r-l)*(b-t) for l,t,r,b in boxes) > 2*image.width*image.height
                or any(fast_layout.redacted(image, box) for box in boxes)):
            return
    return dict(cells=cells, boxes=bounds, estimated=True, recovered=True, fallback=False,
                layoutWarning=True, _statement=True)


def _project_annual(image, request, rows, anchors, *, accounting=False):
    """Project the transcript. Each caller must verify it against the earlier grids."""
    lines, rects = request["lines"], request["lineRects"]
    index, centers, pitch = anchors
    count = len(centers)
    xcuts = [round(centers[0] - pitch / 2)] + [round((a+b)/2) for a,b in zip(centers,centers[1:])]
    # Right-aligned years can put the midpoint inside the next accounting
    # column. Use the repeated amount edges to keep the currency with its value.
    end = [[] for _ in centers]
    header_bottom = max(t[2] for t in rows[index])
    for (text, x, y), (left, _, right, _) in zip(lines, rects):
        c = bisect_right(xcuts, x)
        if c and y > header_bottom and _AMOUNT.fullmatch(text):
            if left < xcuts[c-1] - pitch * .12 or right > centers[c-1] + .65 * pitch:
                return
            end[c-1].append(right)
    if any(len(v) < 2 for v in end):
        return
    for i in range(1, count):
        edge = max(end[i-1])
        if edge < xcuts[i] - .15 * pitch:
            xcuts[i] = round(edge + .06 * pitch)
    levels = [median(y for _, _, y in row) for row in rows]
    ycuts = [round((a+b)/2) for a,b in zip(levels,levels[1:])]
    cells = []
    scale = re.compile(r"\(?(?:in )?(?:millions|thousands)\)?", re.I)
    for r, row in enumerate(rows):
        fields = [[] for _ in range(count+1)]
        for s, x, y in row:
            if not 0 <= x < image.width or not 0 <= y < image.height or bisect_right(ycuts,y) != r:
                return
            c = bisect_right(xcuts, x)
            # A single spanning period or unit label starts in the first value column.
            if len(row) == 1 and c and (r < index or scale.fullmatch(s)):
                c = 1
            fields[c].append(s)
        values = [" ".join(f) for f in fields]
        if r > index:
            if (_AMOUNT.fullmatch(values[0])
                    or (any(values[1:]) and values[0].rstrip().endswith(statement_grid.LOOSE_MARKS))):
                return
            # A detached currency may precede a parenthesized loss. Preserve
            # the original spelling, including the space, in the returned cells.
            figures = _intact_figures([re.sub(r"^([$£€¥]) +(?=\()", r"\1", v)
                                       for v in values] if accounting else values)
            expected = sum(s not in ("", "-", "—", "–") and not (len(row) == 1 and scale.fullmatch(s))
                           for s in values[1:])
            if sum(figures.values()) != expected:
                return
        cells.append(values)
    xs, ys = [0, *xcuts, image.width], [0, *ycuts, image.height]
    bounds = [[[l, t, r, b] for l, r in zip(xs, xs[1:])] for t, b in zip(ys, ys[1:])]
    return cells, bounds


def _amount_bands(lines, rects):
    """Locate repeated numeric baselines and right edges independently of any grid."""
    points = sorted((y, x, s, box) for (s, x, y), box in zip(lines, rects)
                    if _AMOUNT.fullmatch(s))
    if len(points) < 6:
        return
    height = median(b - t for _, _, _, (_, t, _, b) in points)
    groups = []
    for point in points:
        if not groups or point[0] - groups[-1][0][0] > .5 * height:
            groups.append([])
        groups[-1].append(point)
    # A year row is evidence for a heading, never a vote for a body column.
    runs = [sorted(row, key=lambda p: p[1]) for row in groups
            if len(row) > 1 and not all(_YEAR.fullmatch(p[2]) for p in row)]
    if not runs:
        return
    width, support = Counter(map(len, runs)).most_common(1)[0]
    if not 2 <= width <= 6 or support < 3 or support * 2 <= len(runs):
        return
    complete = [row for row in runs if len(row) == width]
    edges = [median(p[3][2] for p in col) for col in zip(*complete)]
    aligned = [row for row in complete if all(abs(p[3][2] - edge) <= height
                                              for p, edge in zip(row, edges))]
    if (len(aligned) >= 3 and 2 * len(aligned) > len(runs)
            and all(b - a >= 2 * height for a, b in zip(edges, edges[1:]))):
        return height, aligned


def _match_bands(cells, boxes, bands):
    """Map each complete printed row to a distinct grid row, preserving column and sign."""
    def fits(value, crop, point):
        y, x, text, _ = point
        return (crop and crop[0] <= x < crop[2] and crop[1] <= y < crop[3]
                and value.strip(" $£€¥") == text.strip(" $£€¥"))

    matches = []
    for band in bands:
        hits = [i for i, (row, crops) in enumerate(zip(cells, boxes))
                if len(row) == len(crops) == 1 + len(band)
                and all(fits(value, crop, point)
                        for value, crop, point in zip(row[1:], crops[1:], band))]
        if len(hits) != 1 or (matches and matches[-1] >= hits[0]):
            return
        matches.append(hits[0])
    return matches


def _restore_scale(image, request, table, alternatives):
    """Borrow a missing unit only if another grid and the actual gap agree."""
    cells, boxes = table["cells"], table["boxes"]
    for i, row in enumerate(cells[:2], 1):
        if (not all(_YEAR.fullmatch(v) for v in row[1:])
                or not all(boxes[i-1][1:]) or not any(boxes[i])):
            continue
        top = max(b[3] for b in boxes[i-1] if b)
        bottom = min(b[1] for b in boxes[i] if b)
        left = boxes[i-1][1][0]
        seen = [(s, x) for s, x, y in request["lines"] if top <= y < bottom]
        if len(seen) != 1:
            return
        (unit, x), = seen
        if (not statement_grid._SCALE.fullmatch(unit) or any(c.isdigit() for c in unit)
                or abs(x - (left + image.width) / 2) > .2 * (image.width - left)
                or any(unit in s for line in cells for s in line)):
            return
        for other in alternatives:
            old = other["cells"]
            if (i < len(old) and list(filter(None, old[i-1])) == list(filter(None, row))
                    and list(filter(None, old[i])) == [unit]):
                label = ["", unit] + [""] * (len(row) - 2)
                band = [None, [left, top, image.width, bottom]] + [None] * (len(row) - 2)
                return cells[:i] + [label] + cells[i:], boxes[:i] + [band] + boxes[i:]


def _restore_bands(image, request, table, alternatives, height, bands):
    """Require one unambiguous layout retaining the signed numbers in each column."""
    old = table["cells"]
    rows = statement_grid.printed_rows(request["lines"], request["lineRects"], .6 * height)
    anchors = _year_anchors(rows, image.width)
    if (not anchors or len(anchors[1]) != len(bands[0]) or len(rows) > 100
            or len(rows) * len(old[0]) > 500):
        return
    index = anchors[0]
    years = [s for s, _, _ in rows[index] if _YEAR.fullmatch(s)]
    if not any(row[1:] == years for row in old[:3]):
        return
    options = [(t["cells"], t["boxes"]) for t in alternatives if t.get("boxes")
               and not (t.get("fallback") or t.get("_headerParts") or "_image" in t)]
    projected = _project_annual(image, request, rows, anchors)
    if projected:
        options.append(projected)

    def improves(candidate):
        # A split can use two rows for one baseline without losing any
        # print. Otherwise require strictly more intact numbers. In either
        # case keep every word, sign and amount in its original column order.
        increase = _count(candidate) - _count(old)
        if increase < 0 or (not increase and len(candidate) >= len(old)):
            return False
        for before, after in zip(zip(*old), zip(*candidate)):
            original, replacement = " ".join(before).split(), " ".join(after).split()
            parts = iter(replacement)
            if (not increase and original != replacement) or not all(word in parts for word in original):
                return False
        return True

    best = None
    for cells, boxes in options:
        if (len(cells) != len(boxes) or len(cells) > 100 or cells == old
                or any(len(row) != len(old[0]) or len(b) != len(row)
                       for row, b in zip(cells, boxes))
                or not improves(cells) or not _match_bands(cells, boxes, bands)
                or not statement_grid._covered(boxes, request["lines"])):
            continue
        if best and best[0] != cells:
            return
        if not best:
            best = cells, boxes
    if not best:
        return
    # Leave an unchanged row's verifier crop intact whenever the row is unique.
    cells, boxes = best
    original = table.get("boxes") or []
    counts = Counter(map(tuple, old))
    saved = {tuple(row): band for row, band in zip(old, original) if counts[tuple(row)] == 1}
    bounds = [saved.get(tuple(row), band) for row, band in zip(cells, boxes)]
    if not _match_bands(cells, bounds, bands):
        return
    # Every newly projected cell must contain just the characters printed
    # there. This includes sparse rows outside the repeated numeric frame.
    for row, crops in zip(cells, bounds):
        for value, box in zip(row, crops):
            if not box:
                if value:
                    return
                continue
            l, t, r, b = box
            words = [(y, x, s) for s, x, y in request["lines"] if l <= x < r and t <= y < b]
            if _AMOUNT.fullmatch(value):
                words.sort(key=lambda word: word[1])
            else:
                words.sort()
            if "".join(s for _, _, s in words).replace(" ", "") != value.replace(" ", ""):
                return
    return statement_grid.reviewed_grid(image, request, dict(table, boxes=original), cells, bounds)


def _grid_evidence(image, request, tables, *, annual=False):
    """Locate numeric edges and validate crops in the original image coordinates."""
    factor = request.get("factor", 1)
    lines, rects = request.get("lines", []), request.get("lineRects", [])
    native = request.get("tables", [])
    if (not 1 <= len(tables) <= 4 or len(native) > 1 or factor not in (1, 3)
            or (factor != 1 and native)
            or not 8 <= len(lines) <= 500 or len(lines) != len(rects)
            or image.width * image.height > 4_000_000
            or any(t.get("fallback") or t.get("_headerParts") or (len(tables) > 1 and "_image" in t) for t in tables)):
        return
    if factor != 1:
        lines = [(s, round(x/factor), round(y/factor)) for s, x, y in lines]
        rects = [[round(n/factor) for n in box] for box in rects]
        request = dict(request, lines=lines, lineRects=rects)
    if annual:
        # Rounded line centers must agree with the truncated edges. Allow a
        # single excess edge pixel, never an out-of-frame center or crop.
        if any(r > image.width+1 or b > image.height+1
               or abs((l+r)/2-x) > 1.5 or abs((t+b)/2-y) > 1.5
               for (_, x, y), (l, t, r, b) in zip(lines, rects)):
            return
        rects = [[l, t, min(r, image.width), min(b, image.height)] for l, t, r, b in rects]
        request = dict(request, lineRects=rects)
    if any(not (0 <= l <= x < r <= image.width and 0 <= t <= y < b <= image.height)
           for (_, x, y), (l, t, r, b) in zip(lines, rects)):
        return
    frame = _amount_bands(lines, rects)
    if not frame:
        return
    height, bands = frame
    cells = [row for t in tables for row in t["cells"]]
    boxes = [row for t in tables for row in (t.get("boxes") or [])]
    if (not cells or len(cells) > 100
            or sum(map(len, cells)) > 500 or len(boxes) > 100
            or any(box and not (0 <= box[0] < box[2] <= image.width and 0 <= box[1] < box[3] <= image.height)
                   for row in boxes for box in row)):
        return
    return request, height, bands, cells, boxes


def choose_grid(image, request, tables, prior):
    """Use a competing layout only when the printed amounts rule out the current one."""
    evidence = _grid_evidence(image, request, tables)
    if not evidence:
        return
    request, height, bands, cells, boxes = evidence
    if any(len(row) != 1 + len(bands[0]) for row in cells + boxes):
        return
    native = request.get("tables", [])
    # Include the pre-model crops in the mask guard when the model replaced them.
    extra = [t for t in prior if all(t is not old for old in tables + native)]
    if extra:
        request = dict(request, tables=native + extra)
    matches = _match_bands(cells, boxes, bands)
    if matches and len(boxes) == len(cells):
        if len(tables) > 1:
            if not statement_grid.shared_columns(image, request, tables, matches, height):
                return
        else:
            fixed = statement_grid.compact_rows(image, request, cells, boxes, matches, height)
            if not fixed:
                fixed = _restore_scale(image, request, tables[0], prior + native)
            if not fixed:
                return
            cells, boxes = fixed
        source = dict(boxes=boxes) if len(tables) > 1 else tables[0]
        return statement_grid.reviewed_grid(image, request, source, cells, boxes)
    if len(tables) == 1 and len(prior) <= 1:
        return _restore_bands(image, request, tables[0], prior + native, height, bands)


def _reflow_annual(image, request, table, rows, anchors, years, height):
    """Retry a native grid only when whole text lines contradict its boundaries."""
    old = table["cells"]
    index = anchors[0]
    count = len(years)
    if (not old[0] or table.get("recovered") or table.get("estimated")
            or len(rows) > 100 or len(rows)*(count+1) > 500
            or any(len(row) != len(old[0]) for row in old)
            or any(v in ("-", "−", "+", ")", "(", "%") for row in old for v in row[1:])):
        return
    # Some layouts count each currency symbol as its own column. Others
    # put a whole line of amounts in a label or stack a unit above a date.
    merged = any(sum(bool(_AMOUNT.fullmatch(v)) for v in row[0].split()) == count
                 for row in old[index+1:] if not any(row[1:]))
    stacked = (index == 1 and len(rows[0]) == 1 and len(rows[1]) == count+1
               and old[0][0] == rows[0][0][0] + " " + rows[1][0][0]
               and bool(_PERIOD_TITLE.fullmatch(rows[1][0][0])))
    paired = len(old[0]) == 2*count+1
    heading = old[index-int(stacked)]
    if (_YEAR.findall(" ".join(heading[1:])) != years
            or not (paired or (len(old[0]) == count+1 and (merged or stacked)))):
        return
    candidate = _project_annual(image, request, rows, anchors, accounting=True)
    if not candidate:
        return
    cells, boxes = candidate

    def transcript(grid):
        words = [v for row in grid for cell in row for v in cell.split()]
        return Counter(words), [v for v in words if _AMOUNT.fullmatch(v)]

    # No extra or missing words. Preserve the order and signs of all figures.
    if transcript(old) != transcript(cells):
        return
    labels = {row[0] for row in old}
    for i in reversed(range(index+1, len(cells)-1)):
        upper, lower = cells[i], cells[i+1]
        joined = upper[0] + " " + lower[0]
        if not any(upper[1:]) and joined in labels and lower[0][:1].islower():
            if not statement_grid._empty_value_region(image, boxes[i], height, False, annual=True):
                return
            lower[0], boxes[i+1][0][1] = joined, boxes[i][0][1]
            del boxes[i], cells[i]
    if len(cells) == len(old)+int(stacked) or (merged and len(cells) >= len(old)):
        return cells, boxes


def _fold_labels(image, request, cells, boxes, height, index):
    """Require full-width text, a close continuation and no intervening amount."""
    labels = {}
    for (text, x, y), box in zip(request["lines"], request["lineRects"]):
        labels.setdefault(text, []).append((x, y, box))

    def locate(label, box):
        l, t, r, b = box
        nearby = [(y, bb) for x, y, bb in labels.get(label, []) if l <= x < r and t <= y < b]
        return nearby[0] if len(nearby) == 1 else None

    grid, bounds = [], []
    for i, (row, crops) in enumerate(zip(cells, boxes)):
        if (i > index+1 and row[0] and crops[0] and not any(cells[i-1][1:])
                and cells[i-1][0] and boxes[i-1][0]):
            a, b = cells[i-1][0], row[0]
            prev = boxes[i-1][0]
            above, below = locate(a, prev), locate(b, crops[0])
            if (above and below and len(a.split()) >= 5 and not a.endswith((".", ":"))
                    and (b[0].islower() or a.endswith((" by", " of", " the", " to", " and")))
                    and 0 < below[0]-above[0] <= 1.5*height
                    and above[1][2]-above[1][0] >= .75*(prev[2]-prev[0])
                    and 0 <= below[1][0]-above[1][0] <= 2*height):
                # Verifier crops can overlap. Test the ink up to the midline.
                end = min(prev[3], (above[0]+below[0]+1)//2)
                if not statement_grid._empty_value_region(image, [[*prev[:3], end]], height, False, annual=True):
                    return
                prior, upper = grid.pop(), bounds.pop()[0]
                row = [prior[0] + " " + b, *row[1:]]
                l, _, r, d = crops[0]
                crops = [[min(l, upper[0]), upper[1], max(r, upper[2]), d], *crops[1:]]
        grid.append(row)
        bounds.append(crops)
    if len(grid) < len(cells):
        return grid, bounds


_NEW_UNIT = re.compile(r"%|\b(?:years?|months?|percent(?:ages?)?|per cent|euros?|dollars?|pounds?|yen)\b", re.I)


def _changes_units(label):
    """Treat a new unit heading between fragments as a possible table boundary."""
    text = label.translate(SIGNS)
    return bool(_SCALE.search(text) or _NEW_UNIT.search(text) or _units(text))


def _continuous_statement(image, tables, body, matches, height, detached):
    """Require consistent units and a small, clear gap between recovered fragments."""
    currencies = {v for row in body for text in row for v in text if v in "$£€¥"}
    if len(currencies) > 1:
        return False
    for row in body:
        values = [v for v in row[1:] if v and v not in ("—", "–", "-")]
        # A new scale, a different year run or a switch to ratios may
        # introduce a distinct schedule even with identical column edges.
        if not values and (not row[0].endswith(":")
                           or any(c.isdigit() for c in row[0]) or _changes_units(row[0])):
            return False
        if (any("%" in v for v in values) or all(_YEAR.fullmatch(v) for v in row[1:])
                or sum(_intact_figures(row).values()) != len(values)):
            return False
    start = 0
    for i, table in enumerate(tables):
        end = start + len(table["cells"])
        if (not (table.get("estimated") and table.get("recovered") and table.get("layoutWarning"))
                or end-start < 2 or end-start != len(table.get("boxes") or [])):
            return False
        if not (detached and i == 0) and not any(start <= m < end for m in matches):
            return False
        if i:
            top = max((b[3] for b in tables[i-1]["boxes"][-1] if b), default=image.height)
            bottom = min((b[1] for b in table["boxes"][0] if b), default=0)
            if not 0 < bottom-top <= 2*height or (not detached and start-1 not in matches):
                return False
            gap = image.crop((0, top, image.width, bottom)).point(lambda p: int(p < 145))
            if sum(gap.getprojection()[1]) > .2*height:
                return False
        start = end
    return True


def _stacked_periods(lines, rows, cells, boxes, height):
    """Join month, day, and year only beneath an explicit reporting period."""
    titles, dates, years = cells[:3]
    if (any(row[0] for row in cells[:3])
            or any([s for s, _, _ in rows[i]] != list(filter(None, cells[i])) for i in range(3))
            or not all(statement_grid.MONTH_DAY.fullmatch(s) for s in dates[1:])):
        return
    # Keep a spanning title separate. A duration printed per column
    # belongs with that column's date. Preserve every printed word.
    if not any(titles[2:]):
        caption = boxes[0][1]
        if (not re.fullmatch(r"(?:for (?:the )?)?(?:fiscal )?years? ended", titles[1], re.I)
                or not caption or not boxes[1][1] or not boxes[1][-1]
                or caption[0] > boxes[1][1][0] or caption[2] < boxes[1][-1][2]):
            return
        start = 1
    elif all(re.fullmatch(r"(?:(?:fiscal )?year|[a-z0-9]+ months) ended", s, re.I)
             for s in titles[1:]):
        start = 0
    else:
        return
    for i in range(start, 2):
        for j in range(1, len(years)):
            if not statement_grid._same_heading(lines, cells[i][j], cells[i+1][j],
                                               boxes[i][j], boxes[i+1][j], height):
                return
    heading = [" ".join(filter(None, parts)) for parts in zip(*cells[start:3])]
    crops = [[min(a[0], b[0]), a[1], max(a[2], b[2]), b[3]] if a and b else None
             for a, b in zip(boxes[start], boxes[2])]
    return cells[:start] + [heading] + cells[3:], boxes[:start] + [crops] + boxes[3:]


def _detached_header(rows, cells, boxes, anchors, bands, cut, matches):
    """Check a header separated from a complete block of aligned amounts."""
    index, centers, pitch = anchors
    count = len(centers)
    if (not 0 < index < cut <= matches[0] or cut > index+2
            or matches != list(range(matches[0], len(rows)))
            or any(abs(p[1]-c) > .25*pitch for band in bands for p, c in zip(band, centers))):
        return
    cells, boxes = cells.copy(), boxes.copy()
    for i in range(matches[0]):
        row, crops = cells[i], boxes[i]
        if not row or [s for s, _, _ in rows[i]] != list(filter(None, row)):
            return
        # The heading can lack a stub column. Pad only observed years
        # or a single left-hand label, never a row of amounts.
        if len(row) == count and i < cut:
            if i == index:
                row, crops = ["", *row], [None, *crops]
            else:
                row, crops = [*row, ""], [*crops, None]
            cells[i], boxes[i] = row, crops
        if i == index:
            if row[0]:
                period = _PERIOD_TITLE.fullmatch(row[0])
                unit = statement_grid._SCALE.fullmatch(row[0]) and not any(c.isdigit() for c in row[0])
                if not unit and not (period and (not period[1] or statement_grid.MONTH_DAY.fullmatch(period[1]))):
                    return
        elif len(rows[i]) == 1:
            if (not row[0] or rows[i][0][1] >= centers[0] - pitch/2 or any(c.isdigit() for c in row[0])
                    or (i > index and _changes_units(row[0]))):
                return
        elif (i > index or len(rows[i]) != count or row[0]
              or any(not statement_grid.MONTH_DAY.fullmatch(s) or abs(x-c) > .2*pitch
                     for (s, x, _), c in zip(rows[i], centers))):
            return
    return cells, boxes


def financial_grid(image, request, tables):
    """Repair annual statements for review only, preserving every observed line."""
    if (image.mode != "L" or any(t.get("redacted") or "_image" in t for t in tables)
            or any(t.get("redacted") for t in request.get("tables", []))):
        return
    evidence = _grid_evidence(image, request, tables, annual=True)
    if not evidence:
        return
    request, height, bands, cells, boxes = evidence
    rows = statement_grid.printed_rows(request["lines"], request["lineRects"])
    anchors = _year_anchors(rows, image.width)
    if (not anchors or len(anchors[1]) != len(bands[0]) or anchors[0] >= len(cells)
            or len(cells) != len(boxes) or any(len(row) != len(b) for row, b in zip(cells, boxes))):
        return
    index = anchors[0]
    years = [s for s, _, _ in rows[index] if _YEAR.fullmatch(s)]
    source = dict(boxes=boxes)
    reflow = len(tables) == 1 and (len(cells[0]) > len(years)+1 or len(rows) > len(cells))
    if reflow:
        result = _reflow_annual(image, request, tables[0], rows, anchors, years, height)
        if not result:
            return
        cells, boxes = result
    matches = _match_bands(cells, boxes, bands)
    if not matches or (not reflow and len(rows) != len(cells)):
        return
    cut = len(tables[0]["cells"])
    detached = len(tables) == 2 and cut <= matches[0]
    if detached:
        result = _detached_header(rows, cells, boxes, anchors, bands, cut, matches)
        if not result:
            return
        cells, boxes = result
    if any(len(row) != len(years)+1 for row in cells) or cells[index][1:] != years:
        return
    if len(tables) > 1:
        body = cells[matches[0] if detached else index+1:]
        if not _continuous_statement(image, tables, body, matches, height, detached):
            return
    elif not reflow:
        folded = _stacked_periods(request["lines"], rows, cells, boxes, height) if index == 2 else None
        if not folded:
            folded = _fold_labels(image, request, cells, boxes, height, index)
        if not folded:
            return
        cells, boxes = folded
    if fast_layout.solid_bar(image):
        return
    return statement_grid.reviewed_grid(image, request, source, cells, boxes)


def _rules(image):
    """Find thin rules across most of a photo, measuring each slope separately."""
    from PIL import Image, ImageChops

    width, height = image.size
    # Compare each strip to the paper above and below it so shadows don't
    # become borders. Allow one pixel of variation along a printed rule.
    strips = image.resize((48, height), Image.Resampling.BOX)
    light = ImageChops.darker(ImageChops.offset(strips, 0, 3), ImageChops.offset(strips, 0, -3))
    mask = ImageChops.subtract(light, strips).point(lambda p: 255 if p >= 11 else 0)
    mask = ImageChops.lighter(mask, ImageChops.offset(mask, 0, 1))
    # Work in the narrow strip image. Keep only the best slope per scanline
    # so dense texture cannot create an unbounded list of candidates.
    limit = min(round(width*.26), round(height*.45))
    peaks = {}
    for slope in range(-limit, limit+1, 2):
        sample = mask.transform(mask.size, Image.Transform.AFFINE,
                                (1, 0, 0, slope/mask.width, 1, -slope/2))
        projection = sample.resize((1, height), Image.Resampling.BOX).tobytes()
        for y, score in enumerate(projection):
            if score >= 170:
                peaks[y] = max(peaks.get(y, ()), (score, -abs(slope), y, slope))
    rules = []
    for _, _, y, slope in sorted(peaks.values(), reverse=True):
        if all(abs(y-v) > 6 for v, _ in rules):
            rules.append((y, slope))
            if len(rules) > 65:
                return []
    return sorted(rules)


def _rule_at(rule, fraction):
    return round(rule[0] + rule[1]*(fraction-.5))


def _ruled_boxes(image, xs, ys, height):
    """Evaluate cell edges at their local midpoint to follow perspective."""
    boxes = []
    for top, bottom in zip(ys, ys[1:]):
        band = []
        for left, right in zip(xs, xs[1:]):
            u = (left[0]+right[0])/2/image.width
            v = (_rule_at(top, u)+_rule_at(bottom, u))/2/image.height
            l, r = max(0, _rule_at(left, v)), min(image.width, _rule_at(right, v))
            u = (l+r)/2/image.width
            t, b = max(0, _rule_at(top, u)), min(image.height, _rule_at(bottom, u))
            if r-l < 12 or b-t < .6*height:
                return
            band.append([l, t, r, b])
        boxes.append(band)
    return boxes


def ruled_photo(image, request, tables):
    """Check a spurious top band or fragmented estimate against a closed printed grid."""
    from PIL import Image

    lines = request.get("lines", [])
    if (len(tables) != 1 or len(request.get("tables", [])) != 1 or request.get("factor", 1) != 1
            or not 5 <= len(lines) <= 250 or min(image.size) < 40 or max(image.size) > 1600):
        return
    table = tables[0]
    old = table["cells"]
    if (table.get("recovered") or table.get("fallback") or not 4 <= len(old) <= 100
            or not 2 <= len(old[0]) <= 16 or not (table.get("estimated") or not any(old[0]))):
        return
    ys = _rules(image)
    if not 4 <= len(ys) <= 65:
        return
    heights = [b[0]-a[0] for a, b in zip(ys, ys[1:])]
    h = median(heights)
    if (min(heights) < max(.7*h, 12) or max(heights) > 1.35*h
            or ys[0][0] > h or image.height-ys[-1][0] > 1.5*h):
        return
    trimmed = _clipped_margin(image, request, table, ys, h)
    if trimmed:
        return trimmed
    xs = _rules(image.transpose(Image.Transpose.TRANSPOSE))
    nr, nc = len(ys)-1, len(xs)-1
    if (not 2 <= nc <= 16 or nr*nc > 250 or xs[0][0] > .12*image.width
            or xs[-1][0] < .88*image.width):
        return
    extra_band = nr == len(old)-1 and nc == len(old[0]) and not any(old[0])
    fragmented = table.get("estimated") and nr < len(old) and nc > len(old[0])
    if not (extra_band or fragmented) or fast_layout.solid_bar(image):
        return
    boxes = _ruled_boxes(image, xs, ys, h)
    if not boxes:
        return
    rects = request.get("lineRects", [])
    if len(rects) != len(lines):
        return
    cells = [[""]*nc for _ in range(nr)]
    placed = []
    for (s, x, y), rect in zip(lines, rects):
        # A fragmented estimate may contain prose below the closing rule.
        if (fragmented and y > _rule_at(ys[-1], x/image.width) + .25*h and len(s.split()) >= 3
                and all(c.isalpha() or c in " .,‘’'-" for c in s)):
            continue
        hits = [(i, j) for i, band in enumerate(boxes) for j, (l, t, r, b) in enumerate(band)
                if l <= x < r and t <= y < b]
        if len(hits) != 1:
            return
        i, j = hits[0]
        # A rectangular crop may not follow the true slope at the text
        # itself. Require both readings of the geometry to agree.
        u, v = x/image.width, y/image.height
        if (cells[i][j] or not any(c.isalnum() for c in s)
                or not _rule_at(ys[i], u) <= y < _rule_at(ys[i+1], u)
                or not _rule_at(xs[j], v) <= x < _rule_at(xs[j+1], v)):
            return
        if fragmented and any(c.isdigit() for c in s):
            if rect[0] < _rule_at(xs[j], v) or rect[2] > _rule_at(xs[j+1], v):
                return
        cells[i][j] = s
        placed.append((s, x, y))

    # Preserve each cell if only the empty band changed. Regrouping must
    # preserve all original words, symbols, and duplicates.
    if extra_band and cells != old[1:]:
        return
    if (not all(any(row) for row in cells) or _count(cells) < .4*nr*nc
            or Counter(w for row in old for s in row for w in s.split())
            != Counter(w for s, _, _ in lines for w in s.split())):
        return
    return statement_grid.reviewed_grid(image, dict(request, lines=placed),
                                        dict(table, boxes=table.get("boxes") or []), cells, boxes)


def _clipped_margin(image, request, table, rules, height):
    """Keep the original column spans when only the top border was counted as a row."""
    rows, boxes = table["cells"], table.get("boxes") or []
    lines, rects = request["lines"], request.get("lineRects", [])
    if (table.get("estimated") or any(rows[0]) or len(rows) != len(rules)
            or len(rects) != len(lines) or len(boxes) != len(rows)
            or any(len(row) != len(rows[0]) or len(band) != len(row) for row, band in zip(rows, boxes))
            or not all(b and b[1] == 0 for b in boxes[0])):
        return
    edge = max(b[3] for b in boxes[0])
    if (not 0 < edge <= .6*height or abs(rules[0][0]-edge) > .25*height
            or edge >= median(b-t for _, t, _, b in rects)
            or any(y < edge or t < _rule_at(rules[0], x/image.width)
                   for (_, x, y), (_, t, _, _) in zip(lines, rects))):
        return
    # A dash above the border can be meaningful even when OCR misses it.
    ink = image.point(lambda p: 255 if p < 120 else 0)
    for x in range(image.width):
        y = max(0, _rule_at(rules[0], x/image.width)-2)
        ink.paste(0, (x, y, x+1, image.height))
    if any(r-l >= 4 for l, r in fast_layout._runs(ink.getprojection()[0])):
        return
    for row, band in zip(rows[1:], boxes[1:]):
        if not any(c.isdigit() for text in row for c in text):
            return
        for text, box in zip(row, band):
            if box:
                l, t, r, b = box
                parts = [s for s, x, y in lines if l <= x < r and t <= y < b]
                if parts != ([text] if text else []):
                    return
            elif text:
                return
    if not fast_layout.solid_bar(image):
        return statement_grid.reviewed_grid(image, request, table, rows[1:], boxes[1:])
