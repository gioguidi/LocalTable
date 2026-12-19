"""Propose a single financial grid from pixels. Only Vision supplies its text."""
import base64
from bisect import bisect_right
import json
import os
import re
from statistics import median
import subprocess
import sys
import time

import fast_layout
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
