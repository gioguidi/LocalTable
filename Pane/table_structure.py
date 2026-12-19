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


def _period_rows(lines, rects):
    """Group text baselines independently of Vision's table cells."""
    height = median(b - t for _, t, _, b in rects)
    rows = []
    for text, x, y in sorted(lines, key=lambda entry: entry[2]):
        if not rows or y - rows[-1][0][2] > .5 * height:
            rows.append([])
        rows[-1].append((text, x, y))
    return [sorted(row, key=lambda v: v[1]) for row in rows]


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


def aligned_periods(image, request, tables):
    """Compare the chosen grid to repeated year anchors and printed numeric rows.

    Only split dates when the printed month and day sit above each year.
    Only remove extra columns when the body fits one value per year.
    """
    lines, rects = request.get("lines", []), request.get("lineRects", [])
    if (len(tables) != 1 or len(request["tables"]) != 1 or request.get("factor", 1) != 1
            or not 8 <= len(lines) <= 500 or len(lines) != len(rects)
            or image.width * image.height > 4_000_000 or tables[0].get("fallback")):
        return
    old = tables[0]["cells"]
    if not old or len(old) > 105 or not 2 <= len(old[0]) <= 13:
        return
    rows = _period_rows(lines, rects)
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
            figures = _intact_figures(values)
            expected = sum(s not in ("", "-", "—", "–") and not (len(row) == 1 and scale.fullmatch(s))
                           for s in values[1:])
            if sum(figures.values()) != expected:
                return
            # Preserve each intact value in its original body row. A higher
            # total cannot compensate for losing a sign or shifting a row.
            prior = old[r - int(dates)]
            if any(v.strip() in ("−", "+", "(", ")", "%") for v in prior[1:]):
                return
            if _intact_figures(prior) - figures:
                return
        cells.append(values)
    xs, ys = [0, *xcuts, image.width], [0, *ycuts, image.height]
    bounds = [[[l, t, r, b] for l, r in zip(xs, xs[1:])] for t, b in zip(ys, ys[1:])]
    for grid in (tables[0].get("boxes") or [], request["tables"][0].get("boxes") or [], bounds):
        boxes = [box for row in grid for box in row if box]
        if (len(boxes) > 500 or sum((r-l)*(b-t) for l,t,r,b in boxes) > 2*image.width*image.height
                or any(fast_layout.redacted(image, box) for box in boxes)):
            return
    return dict(cells=cells, boxes=bounds, estimated=True, recovered=True, fallback=False,
                layoutWarning=True, _statement=True)
