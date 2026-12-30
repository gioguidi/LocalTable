"""Reconcile printed bands with a single draft, using repeated ink edges."""
from statistics import median
import time

import amount_rows
import fast_layout
import ink_grid
import ocr_crops
import statement_grid


def _lanes(strips, height, width):
    """Vote on aligned right edges. Dotted leaders lack a following gutter."""
    votes = [0] * (width + 1)
    margin = max(2, round(.42 * height))
    for _, _, spans in strips:
        for i, (_, end) in enumerate(spans):
            if end < margin or end < .34 * width or (i+1 < len(spans) and spans[i+1][0]-end < 1.35*height):
                continue
            votes[end-margin] += 1
            if end+margin < width:
                votes[end+margin+1] -= 1
    total = 0
    for i, n in enumerate(votes):
        total += n
        votes[i] = total
    peaks = []
    for a, b in fast_layout._runs([n >= max(3, len(strips)*.23) for n in votes], gap=margin):
        best = max(votes[a:b])
        peak = round(median(x for x in range(a, b) if votes[x] == best))
        if not peaks or peak-peaks[-1] > 3*height:
            peaks.append(peak)
    if not 2 <= len(peaks) <= 10 or peaks[-1] < .75*width:
        return
    # Use only strips with multiple matching endpoints to locate the body.
    hits = [[any(abs(r-x) <= 1.4*margin for _, r in spans) for x in peaks]
            for _, _, spans in strips]
    body = [spans for (_, _, spans), hit in zip(strips, hits) if sum(hit) >= 2]
    if len(body) < 3:
        return
    cuts = []
    for i, end in enumerate(peaks):
        prev = peaks[i-1] if i else 0
        starts = []
        for spans in body:
            lefts = [l for l,r in spans if prev+margin < l and r <= end+2*margin]
            if lefts:
                starts.append(min(lefts))
        if not starts:
            return
        if i:
            cut = (prev + min(starts))//2
        else:
            # Search back from the first aligned edge for a gap in each row.
            gaps = []
            for spans in body:
                for j in range(len(spans)-1, 0, -1):
                    l, r = spans[j]
                    if r <= end+2*margin and l-spans[j-1][1] > 1.1*height:
                        gaps.append((spans[j-1][1], l))
                        break
            if len(gaps) < 3:
                return
            left, right = max(a for a, _ in gaps), min(b for _, b in gaps)
            cut = (left+right)//2 if left < right else right-margin
        cuts.append(cut)
    return [0, *cuts, width]


def _vacant(image, mask, table, height):
    """Allow a narrow fringe of neighbouring ink, never an occupied strip."""
    cells, bounds = table["cells"], table["boxes"]
    empty = [i for i, row in enumerate(cells) if not any(row)]
    if len(empty) != 1 or not 0 < empty[0] < len(cells)-1:
        return
    i = empty[0]
    row = bounds[i]
    if not all(row):
        return
    _, top, _, bottom = row[0]
    if (not 0 <= top < bottom <= mask.height or not height <= bottom-top <= 3*height
            or any(t != top or b != bottom for _, t, _, b in row)):
        return
    fringe = round(height*.25)
    strip = mask.crop((0, top+fringe, mask.width, bottom-fringe))
    if max(ink_grid._counts(strip)) > max(2, mask.width*.005):
        return
    # A thin "1" can fit under that limit. Only ignore residual strokes
    # next to an actual column rule extending above and below this band.
    edges = [box[0] for box in row]+[row[-1][2]]
    for x, ink in enumerate(strip.getprojection()[0]):
        if not ink:
            continue
        if min(abs(x-edge) for edge in edges) > .3*height:
            return
        rule = image.crop((max(x-3, 0), top-3, min(x+4, image.width), bottom+3))
        if not all(rule.point(lambda v: 255 if v < 150 else 0).getprojection()[1]):
            return
    return cells[:i]+cells[i+1:], bounds[:i]+bounds[i+1:]


def _prefix(request, table, xs, ys, height, first):
    """Rebuild heading tiers down to the first numeric baseline only."""
    cells, bounds = table["cells"], table["boxes"]
    row, boxes = cells[first], bounds[first]
    top = boxes[-1][1]
    near = [i for i, y in enumerate(ys) if abs(y-top) < .75*height]
    if len(near) != 1 or not first < near[0] <= min(8, first+3):
        return
    end = near[0]
    # Select one printing of the grid, with the original body crops below it.
    start = min(b[1] for b in boxes[1:] if b)
    prefix = dict(lines=[], lineRects=[])
    for line, rect in zip(request["lines"], request["lineRects"], strict=True):
        if line[2] < start:
            prefix["lines"].append(line)
            prefix["lineRects"].append(rect)
    if not prefix["lines"] or ys[end-1] >= start:
        return
    draft = ink_grid._project(prefix, xs, ys[:end]+[start], height)
    if not draft:
        return
    head, crops = draft
    # A parenthetical spanning two printed lines occupies a single band.
    for i in reversed(range(1, len(head))):
        for j, text in enumerate(head[i-1]):
            if (text.startswith("(") and ")" not in text and head[i][j].endswith(")")
                    and sum(map(bool, head[i-1]+head[i])) == 2):
                head[i-1][j] += " "+head[i][j]
                for box in crops[i-1]:
                    if box:
                        box[3] = crops[i][j][3]
                del head[i], crops[i]
                break
    if (len(head) <= first or head[-first:] == cells[:first]
            or any(amount_rows._number(s) for r in head for s in r)):
        return
    # Keep a spanning title in its original cell when it covers the same
    # strip. Never displace a field, figure, or unit between existing lanes.
    if (sum(map(bool, head[0])) == sum(map(bool, cells[0])) == 1
            and "".join(head[0]) == "".join(cells[0])):
        head[0], crops[0] = cells[0], bounds[0]
    for col in range(len(row)):
        words = iter(" ".join(r[col] for r in head).split())
        if any(word not in words for r in cells[:first] for word in r[col].split()):
            return
    body = cells[first:]
    body_boxes = bounds[first:]
    if boxes[0] and boxes[0][1] < start:
        # A heading and the first label can share a crop. Require separate
        # printed lines and an indent into the body or a section delimiter.
        marks = [(y, rect[0]) for (_, x, y), rect in zip(request["lines"], request["lineRects"])
                 if boxes[0][0] <= x < boxes[0][2] and boxes[0][1] <= y < boxes[0][3]]
        if len(marks) != 2:
            return
        (y1, left), (y2, indent) = sorted(marks)
        if y2-y1 < 1.35*height or (indent-left < .55*height and not head[-1][0].endswith(":")):
            return
        label = " ".join(s for s,x,y in request["lines"]
                         if boxes[0][0] <= x < boxes[0][2] and start <= y < boxes[0][3])
        title = head[-1][0]
        if (not label or not title or any(head[-1][1:]) or title+" "+label != row[0]
                or label[:1].islower() or title.endswith((",", "-", " and", " of"))):
            return
        body = [[label, *row[1:]], *body[1:]]
        body_boxes = [[[boxes[0][0], start, *boxes[0][2:]], *boxes[1:]], *body_boxes[1:]]
    return head+body, crops+body_boxes


def _confirmed(image, table, xs, ys, rows, deadline):
    """Check up to six physical crops on two columns and three rows."""
    samples = []
    for i in rows:
        a, b = table["boxes"][i][-2:]
        if not a or not b:
            continue
        center = (a[1]+a[3])//2
        for top, bottom in zip(ys, ys[1:]):
            if top <= center < bottom and top <= (b[1]+b[3])//2 < bottom:
                samples.append((i, top, bottom))
                break
    if len(samples) < 3:
        return False
    if len(set((a, b) for _, a, b in samples)) != len(samples):
        return False
    matches = set()
    with ocr_crops.line_reader() as api:
        for k in (len(samples)//4, len(samples)//2, 3*len(samples)//4):
            i, top, bottom = samples[k]
            for j in (-2, -1):
                if time.monotonic() >= deadline:
                    return False
                value = table["cells"][i][j]
                if not amount_rows._number(value):
                    continue
                box = [xs[j-1], top, xs[j], bottom]
                crop = ocr_crops.small_print(image, box) or ocr_crops.prepare(image, box)
                text, confidence = ocr_crops.recognize(api, crop)
                # A column rule on the edge can survive as an isolated bar.
                if (text and confidence >= 55
                        and value.replace(" ", "") == text.strip("| ").replace(" ", "")):
                    matches.add((i, j))
    return len(matches) >= 3 and len({j for _,j in matches}) == 2 and time.monotonic() < deadline


def propose(image, request, tables, deadline):
    if (len(tables) != 1 or len(request.get("tables", [])) != 1 or request.get("factor",1) != 1
            or image.width*image.height > 4_000_000 or image.width < 220
            or not 10 <= len(request.get("lines", [])) <= 500
            or len(request["lines"]) != len(request.get("lineRects", []))):
        return
    table = tables[0]
    cells, bounds = table["cells"], table.get("boxes")
    if (not cells or not bounds or len(bounds) != len(cells) or "_image" in table
            or table.get("fallback") or any(t.get("redacted") for t in (table, *request["tables"]))
            or not 3 <= len(cells[0]) <= 11 or len(cells)*len(cells[0]) > 500
            or any(len(row) != len(cells[0]) for row in cells+bounds)
            or time.monotonic() >= deadline):
        return
    # A sparse first row can have only one recognizable figure. Stop the
    # heading search there, even when it cannot supply a pair of checks.
    first = next((i for i, row in enumerate(cells)
                  if any(amount_rows._number(s) for s in row[1:])), None)
    rows = [i for i, row in enumerate(cells) if all(amount_rows._number(s) for s in row[-2:])]
    if len(rows) < 3 or not first or not bounds[first][-1]:
        return
    mask = ink_grid._mask(image)
    for height, bands in ink_grid._lines(mask):
        strips = ink_grid._strips(mask, height, bands)
        xs = _lanes(strips, height, image.width)
        if not xs or time.monotonic() >= deadline:
            continue
        ys = [0]+[(a+b)//2 for (_,a,_),(b,_,_) in zip(strips,strips[1:])]+[image.height]
        grid = _vacant(image, mask, table, height)
        if not grid and len(xs) >= len(cells[0])+1:
            # Drop extra gutters in the label only when the printed columns
            # remain distinct and every heading stays in its original lane.
            grid = _prefix(request, table, [0]+xs[-len(cells[0]):], ys, height, first)
        if not grid or not amount_rows.retains_printed_values(cells, grid[0]):
            continue
        if fast_layout.solid_bar(image):
            return
        result = statement_grid.reviewed_grid(image, request, table, *grid)
        if result:
            if _confirmed(image, table, xs, ys, rows, deadline):
                return result
            return  # Keep the six-crop limit even if a second split exists.
