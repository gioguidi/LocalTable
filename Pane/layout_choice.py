"""Compare layouts after verification. An edit must keep the original amount evidence."""
from collections import defaultdict, deque
import re
from statistics import median
import time
import unicodedata

import amount_rows
import annual_grid
import fast_layout
import ocr_crops
import row_alignment
import row_anchors
import statement_grid as grid


# A date, unit or currency can't migrate to a neighbouring column. New
# captions may add these cues but may never replace the ones already read.
_CUE = re.compile(r"\d+(?:[.,]\d+)*|[$€£¥₹%‰]|\b(?:USD|CAD|EUR|GBP|thousands?|millions?|"
                  r"billions?|trillions?|dollars?|percent(?:age)?|basis points?|per share|"
                  r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
                  r"aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b", re.I)


def _amounts(rows):
    return [i for i, row in enumerate(rows) if any(amount_rows._number(s) for s in row[1:])]


def _match(before, after):
    """Match by amount row first, then by unique unchanged text between anchors."""
    if not after or any(len(row) != len(before[0]) for row in after):
        return
    offset = len(after) - len(before)
    if offset > 0 and after[offset:] == before:
        if _amounts(after[:offset]):
            return
        return {(r, c): r+offset for r, row in enumerate(before) for c in range(len(row))}
    old, new = _amounts(before), _amounts(after)
    if len(old) < 3 or len(old) != len(new):
        return
    if any(before[a][1:] != after[b][1:] for a, b in zip(old, new)):
        return
    # A wrap can add words on the same row. Never move an existing amount
    # label to a different amount, including across identical amount vectors.
    for a, b in zip(old, new):
        words = iter(after[b][0].split())
        if any(word not in words for word in before[a][0].split()):
            return
    for c in range(len(before[0])):
        cues = iter(_CUE.findall(" ".join(row[c] for row in after)))
        if any(cue not in cues for row in before for cue in _CUE.findall(row[c])):
            return
    # Match each nonnumeric band separately. Repeated blank or identical
    # headings cannot transfer a decision to a different occurrence.
    mapping = {}
    for left, right, i, j in zip([-1]+old, [-1]+new, old+[len(before)], new+[len(after)]):
        a, b = before[left+1:i], after[right+1:j]
        for c in range(len(before[0])):
            src, dst = [r[c] for r in a], [r[c] for r in b]
            for k, s in enumerate(src):
                if src == dst:
                    mapping[left+1+k,c] = right+1+k
                elif s and src.count(s) == dst.count(s) == 1:
                    mapping[left+1+k,c] = right+1+dst.index(s)
        if i < len(before):
            for c, s in enumerate(before[i]):
                if after[j][c] == s:
                    mapping[i,c] = j
    return mapping


def _transfer(before, after, reading, mapping=None):
    """Keep disputed figures, their crops, and all financial warnings together."""
    if mapping is None:
        mapping = _match(before, after)
    if not mapping:
        return
    checks = [[None]*len(row) for row in after]
    for i, row in enumerate(reading["checks"]):
        for c, check in enumerate(row):
            dest = mapping.get((i, c))
            if dest is not None:
                checks[dest][c] = check
            elif check is not None and check != before[i][c]:
                return
    result = dict(reading, checks=checks)
    for field in ("decisions", "snippets"):
        result[field] = {}
        for key, value in reading.get(field, {}).items():
            r, c = map(int, key.split(":"))
            dest = mapping.get((r, c))
            if dest is None:
                return
            result[field][f"{dest}:{c}"] = value
    if report := reading.get("arithmetic"):
        result["arithmetic"] = dict(report)
        for key in ("issues", "caution"):
            if any((r,c) not in mapping for r,c in report.get(key, [])):
                return
            result["arithmetic"][key] = [[mapping[r,c],c] for r,c in report.get(key, [])]
    return result


def detached_caption(image, request, table, reading, deadline):
    """Verify one unplaced line above an otherwise unchanged native grid."""
    rows, boxes = table["cells"], table.get("boxes") or []
    lines, rects = request.get("lines", []), request.get("lineRects", [])
    if (not table.get("layoutWarning") or table.get("estimated") or table.get("fallback")
            or table.get("redacted") or table.get("recovered") or table.get("_headerParts")
            or not reading or reading.get("redacted") or reading.get("titleOption")
            or request.get("factor", 1) != 1 or len(request.get("tables", [])) != 1
            or request["tables"][0] is not table or image.width*image.height > 4_000_000
            or not 4 <= len(rows) == len(boxes) == len(reading.get("checks", [])) < 100
            or not 3 <= len(rows[0]) <= 16 or (len(rows)+1)*len(rows[0]) > 500
            or not 1 <= len(lines) == len(rects) <= 500 or sum(map(bool, rows[0])) < 2
            or any(len(row) != len(rows[0]) or len(b) != len(row) or len(check) != len(row)
                   for row, b, check in zip(rows, boxes, reading["checks"]))):
        return
    first = row_alignment.first_amount(rows)
    if not first or first > 8:
        return
    last = len(rows)-1-row_alignment.first_amount(rows[::-1])
    if last-first < 2:
        return
    top = min((b[1] for band in boxes for b in band if b), default=0)
    outside = [(text, box) for (text, _, y), box in zip(lines, rects) if box[1] < top or y < top]
    if len(outside) != 1:
        return
    title, box = outside[0]
    left, start, right, end = box
    if (not (0 <= left < image.width/2 < right <= image.width and 0 <= start < end < top)
            or right-left < image.width/2 or not .15*(end-start) <= top-end <= 4*(end-start)
            or len(title) > 200 or not title[:1].isalpha() or not title.isprintable()
            or len(title.split()) < 3 or sum(c.isalpha() for c in title) < 12
            or title.casefold() in " ".join(s for row in rows for s in row).casefold()
            or time.monotonic() >= deadline or fast_layout.solid_bar(image) or fast_layout.redacted(image, box)):
        return
    # English Tesseract often drops accents. Require every digit, unit,
    # punctuation mark and word to agree. Keep the two original readings.
    def normalized(text):
        return "".join(c for c in unicodedata.normalize("NFD", text.casefold())
                       if not unicodedata.combining(c))

    with ocr_crops.line_reader() as api:
        check, confidence = ocr_crops.recognize(api, ocr_crops.prepare(image, box))
    if (not check or confidence < 80 or normalized(title) != normalized(check)
            or time.monotonic() >= deadline):
        return
    cells = [[title]+[""]*(len(rows[0])-1)]+rows
    bounds = [[box]+[None]*(len(rows[0])-1)]+boxes
    checked = _transfer(rows, cells, reading)
    if checked:
        checked["checks"][0][0] = check
        return dict(table, cells=cells, boxes=bounds, recovered=True), checked


def _leading(image, request, table):
    """An isolated caption above an intact grid can be added without reflow."""
    boxes, rows = table["boxes"], table["cells"]
    for row in rows[:4]:
        # A period folded into the label, or a full caption in the middle
        # of year columns, suggests the grid itself is already displaced.
        if (any(grid._YEAR.fullmatch(s) for s in row[1:])
                and (re.search(r"\b(?:19|20)\d\d\b", row[0])
                     or any(len(s.split()) > 1 and _CUE.search(s) for s in row[1:]))):
            return
    top = min(b[1] for band in boxes for b in band if b)
    points = [(*line, rect) for line, rect in zip(request["lines"], request["lineRects"])
              if line[2] < top]
    if not 1 <= len(points) <= 5 or not (table.get("layoutWarning") or table.get("recovered")):
        return
    height = median(p[3][3]-p[3][1] for p in points)
    bands = amount_rows._bands(points, height)
    if (len(bands) > 2 or any(p[3][3] > top+.25*height for p in points)
            or top-max(p[3][3] for p in points) > 5*height):
        return
    header, bounds = [], []
    for band in bands:
        text = " ".join(p[0] for p in band)
        if (len(band) != 1 or not any(c.isalpha() for c in text)
                or any(amount_rows._number(p[0]) for p in band)
                or any(text in cell for row in rows[:4] for cell in row)):
            return
        header.append([text]+[""]*(len(rows[0])-1))
        bounds.append([amount_rows._span(band)]+[None]*(len(rows[0])-1))
    # A second line may continue the first. Only a separate scale can
    # justify an extra row without stronger evidence about the columns.
    if (len(header) == 2 and not re.fullmatch(
            r"\(?(?:in |amounts in )?(?:thousands|millions|billions)(?: of dollars)?\)?",
            header[1][0], re.I)):
        return
    if len(header[0][0].split()) < 2 or not re.search(
            r"\b(?:statements?|balance sheets?|table|report|schedule|income|earnings)\b",
            header[0][0], re.I):
        return
    return grid.reviewed_grid(image, request, {"boxes": boxes}, header+rows, bounds+boxes)


def _title(before, after):
    """Offer two readings of the same words, without silently changing grid depth."""
    if len(before) > len(after):
        short, long, count = after, before, 2
    else:
        short, long, count = before, after, 1
    if (len(long) != len(short)+1 or len(short) < 3 or any(short[0][1:])
            or any(long[0][1:]) or any(long[1][1:])):
        return
    parts = [row[0].strip() for row in long[:2]]
    title = short[0][0].strip()
    if (not all(v and v[0].isalpha() and len(v) <= 512 for v in parts)
            or _CUE.search(title) or title.split() != " ".join(parts).split()):
        return
    return {"count": count, "lines": parts if count == 1 else [title]}


def _offer(table, reading, option):
    """The preview cannot replace a title with a disputed cell or warning."""
    count = option["count"]
    if (not table.get("layoutWarning")
            or any(check is not None and check != table["cells"][r][c]
                   for r, row in enumerate(reading["checks"][:count]) for c, check in enumerate(row))
            or any(int(key.split(":")[0]) < count for field in ("decisions", "snippets")
                   for key in reading.get(field, {}))
            or any(r < count for field in ("issues", "caution")
                   for r, c in reading.get("arithmetic", {}).get(field, []))):
        return
    return table, dict(reading, titleOption=option)


_UNIT = re.compile(r"(\()?(?:[$€£¥₹]|USD|CAD|EUR|GBP|R)(?:\s*(?:000|millions?|thousands?))?(?(1)\))")
_QUALIFIER = re.compile(r"[-−+]|\b(?:[A-Z]{2,4}|(?i:shares?|units?|tons?|kg|basis|points?))\b")


def _stacked(image, request, table, reading, deadline):
    """Check merged top cells as separate printed lines, keeping the body intact."""
    rows, boxes = table["cells"], table["boxes"]
    title = bool(rows[0][0])
    if title and (not table.get("layoutWarning") or any(rows[0][1:])):
        return
    if not title and not all(rows[0][1:]):
        return
    marks = [(*line, rect) for line, rect in zip(request["lines"], request["lineRects"])]
    pairs = [grid._marks(box, marks) for box in boxes[0]]
    active = [p for p in pairs if p]
    if not active or any(len(pair) != 2 for pair in active):
        return
    for value, pair in zip(rows[0], pairs):
        if value.split() != " ".join(p[0] for p in pair).split():
            return
    top, bottom = zip(*active)
    if max(p[2] for p in top) >= min(p[2] for p in bottom):
        return
    # The first row contains the exact text of both lines. Leave any
    # competing period, amount or scale for review on the original grid.
    replaced = {f"0:{c}" for c, pair in enumerate(pairs) if pair}
    for c, (s, check) in enumerate(zip(rows[0], reading["checks"][0])):
        key = f"0:{c}"
        if key not in replaced:
            continue
        decision = reading.get("decisions", {}).get(key, {})
        cues = iter(_CUE.findall(s))
        words = iter(s.split())
        if (decision.get("value", s) != s or decision.get("reviewConflict") or decision.get("contested")
                or not title and any(word not in words for word in (check or "").replace("|", " ").split())
                or set(_QUALIFIER.findall(check or "")) - set(_QUALIFIER.findall(s))
                or any(cue not in cues for cue in _CUE.findall(check or ""))):
            return
    cells = [[pair[i][0] if pair else "" for pair in pairs] for i in range(2)]
    bounds = [[pair[i][3] if pair else None for pair in pairs] for i in range(2)]
    start = 1 if any(rows[1]) else 2
    if title:
        option = _title(rows, cells + rows[1:])
        if not option or not bottom[0][0][:1].islower():
            return
        start = 1
    else:
        units = set(cells[1][1:])
        if (len(units) != 1 or not _UNIT.fullmatch(units.pop())
                or any(amount_rows._number(s) for s in cells[0][1:])):
            return
        bounds[0][0] = boxes[0][0]
    draft = grid.reviewed_grid(image, request, table, cells + rows[start:], bounds + boxes[start:])
    if not draft:
        return
    with ocr_crops.line_reader() as api:
        for pair in active:
            for value, _, _, rect in pair:
                if time.monotonic() >= deadline:
                    return
                text, confidence = ocr_crops.recognize(api, ocr_crops.prepare(image, rect))
                if confidence < 80 or text != value:
                    return
    # Supersede only the unsuitable joined crop with exact independent
    # line reads. Body conflicts and arithmetic warnings remain mandatory.
    confirmed = [s if pair else check for s, pair, check in zip(rows[0], pairs, reading["checks"][0])]
    verified = dict(reading, checks=[confirmed] + reading["checks"][1:])
    for field in ("decisions", "snippets"):
        verified[field] = {k:v for k,v in reading.get(field, {}).items() if k not in replaced}
    if title:
        return _offer(table, verified, option)
    mapping = {(r,c):r+2-start for r in range(start,len(rows)) for c in range(len(rows[0]))}
    mapping[0,0] = 0
    updated = _transfer(rows, draft["cells"], verified, mapping)
    if updated:
        updated["checks"][:2] = [[s or None for s in row] for row in cells]
        updated["checks"][0][0] = confirmed[0]
        return draft, updated


def choose(image, request, tables, reading, deadline):
    """Return one verified revision or leave the first reading unchanged."""
    if (len(tables) != 1 or len(request.get("tables", [])) > 1 or not reading
            or reading.get("redacted") or request.get("factor", 1) != 1
            or not 1 <= len(request.get("lines", [])) == len(request.get("lineRects", [])) <= 500
            or image.mode != "L" or image.width*image.height > 6_000_000 or time.monotonic() >= deadline):
        return
    table = tables[0]
    rows = table["cells"]
    if (not 4 <= len(rows) <= 100 or not 3 <= len(rows[0]) <= 9 or len(table.get("boxes") or []) != len(rows)
            or len(reading.get("checks", [])) != len(rows)
            or any(len(row) != len(rows[0]) or len(b) != len(row) or len(check) != len(row)
                   for row, b, check in zip(rows, table["boxes"], reading["checks"]))
            or any(not (0 <= l <= x < r <= image.width and 0 <= t <= y < b <= image.height)
                   for (_, x, y), (l,t,r,b) in zip(request["lines"], request["lineRects"]))
            or any(t.get("redacted") or t.get("_image") or t.get("fallback") or t.get("_headerParts")
                   for t in tables+request.get("tables", [])) or fast_layout.solid_bar(image)):
        return
    large = image.width*image.height > 4_000_000
    split = None if large else _stacked(image, request, table, reading, deadline)
    if split and time.monotonic() < deadline:
        return split
    candidates = []
    methods = (_leading,) if large else (row_alignment.reflow_heading, amount_rows.propose, _leading)
    for method in methods:
        if time.monotonic() >= deadline:
            break
        draft = (method(image, request, table) if method is _leading
                 else method(image, request, tables, deadline))
        if not draft:
            continue
        cells = draft["cells"]
        if (len(cells) > len(rows) and cells[-len(rows):] == rows
                and not amount_rows.supports_heading(image, request, tables)):
            continue
        if option := _title(rows, cells):
            if time.monotonic() < deadline:
                return _offer(table, reading, option)
            return
        # The corrected grid needs positive evidence. An extra break in a
        # heading or an empty row alone is insufficient to displace the draft.
        added = sum((amount_rows._tokens(cells)-amount_rows._tokens(rows)).values())
        blank = sum(not any(row) for row in rows)-sum(not any(row) for row in cells)
        wrapped = len(cells) < len(rows) and blank == 0
        if not (added >= 2 or blank > 0 or wrapped or method is row_alignment.reflow_heading):
            continue
        checked = _transfer(rows, cells, reading)
        if checked:
            score = (method is row_alignment.reflow_heading, added, blank, method is _leading)
            candidates.append((score, draft, checked))
    if candidates and time.monotonic() < deadline:
        _, draft, checked = max(candidates, key=lambda x: x[0])
        return draft, checked
    if not large and time.monotonic() < deadline and not reading.get("titleOption"):
        draft = row_anchors.propose(image, request, table)
        if draft and time.monotonic() < deadline:
            checked = _transfer(rows, draft["cells"], reading)
            if checked:
                if option := _title(draft["cells"], rows):
                    return _offer(draft, checked, option)
                return draft, checked


def _native_bounds(image, request, rows):
    """Match every cell to one observed line, without borrowing another row's box."""
    lines, rects = request.get("lines", []), request.get("lineRects", [])
    if not 8 <= len(lines) == len(rects) <= 500:
        return
    by_text = defaultdict(deque)
    height = median(b - t for l, t, r, b in rects)
    for (text, x, y), box in sorted(zip(lines, rects), key=lambda p: (p[0][2], p[0][1])):
        l, t, r, b = box
        if not text or not (0 <= l <= x < r <= image.width and 0 <= t <= y < b <= image.height):
            return
        by_text[text].append((x, y, box))
    result = []
    previous = None
    for row in rows:
        band, centers = [], []
        for text in row:
            if not text:
                band.append(None)
                continue
            if not by_text[text]:
                return
            x, y, box = by_text[text].popleft()
            if centers and x <= centers[-1][0]:
                return
            centers.append((x, y))
            band.append(box)
        ys = [y for _, y in centers]
        if (not ys or max(ys) - min(ys) > .65 * height
                or previous is not None and min(ys) - previous < .35 * height):
            return
        previous = max(ys)
        result.append(band)
    if not any(by_text.values()):
        return result


def preserve_rows(image, request, recovered):
    """Veto lost headings and spurious breaks only on physically corroborated drafts."""
    native = request.get("tables", [])
    if (len(native) != 1 or not native[0].get("estimated") or not 1 <= len(recovered) <= 3
            or request.get("factor", 1) != 1 or image.width * image.height > 4_000_000
            or any(t.get("redacted") or t.get("fallback") or t.get("_image") or t.get("_headerParts")
                   for t in native + recovered)):
        return
    rows = native[0]["cells"]
    current = [row for table in recovered for row in table["cells"]]
    if (not 5 <= len(rows) <= 100 or not 2 <= len(rows[0]) <= 8 or len(rows)*len(rows[0]) > 500
            or any(len(row) != len(rows[0]) for row in rows)
            or sum(map(len, current)) > 500 or any(len(s) > 512 for row in rows+current for s in row)):
        return
    data = _amounts(rows)
    if not data or not 1 <= data[0] <= 9 or len(data) < 3:
        return
    first = data[0]
    # Require the entire body, including labels, blanks and signs, in order.
    # An empty column in the fallback may be a phantom gutter.
    body = rows[first:]
    if len(current) < len(body):
        return
    head, tail = current[:-len(body)], current[-len(body):]
    if tail != body:
        return
    header = rows[:first]
    # Two distinct consecutive years, or a repeated unit row in the same lanes.
    # Multi-level headings with different units must retain their own spans.
    def axis(row):
        years = [annual_grid._year(s) for s in row[1:]]
        return (len(years) > 1 and all(years) and abs(years[0] - years[1]) == 1
                and all(b-a == years[1]-years[0] for a, b in zip(years, years[1:])))

    if len(recovered) == 1:
        if (len(head) >= first or sum(map(axis, header)) != 1
                or not amount_rows._tokens(head) <= amount_rows._tokens(header)
                or not any(any(c.isalpha() for c in s) for r in header for s in r)):
            return
    else:
        units = any(len(r) >= 3 and len(set(r[1:])) == 1
                    and re.fullmatch(r"[$£€][’' ]?000s?", r[1]) for r in header)
        if head != header or not (units or any(map(axis, header))):
            return
        # A continuation has no new headings and uses the same columns.
        for prev, following in zip(recovered, recovered[1:]):
            if (not re.match(r"^total\b", prev["cells"][-1][0], re.I)
                    or not following["cells"][0][0]
                    or any(following["cells"][0][1:])
                    or any(any(r[1:]) and not any(amount_rows._number(s) for s in r[1:])
                           for r in following["cells"])):
                return
    bounds = _native_bounds(image, request, rows)
    if not bounds or fast_layout.solid_bar(image):
        return
    # Reject crossed lanes or an apparent column with too few aligned amounts.
    height = median(b-t for _, t, _, b in request["lineRects"])
    right = 0
    for c in range(1, len(rows[0])):
        boxes = [bounds[i][c] for i in data if amount_rows._number(rows[i][c])]
        if (len(boxes) < 3 or min(b[0] for b in boxes) <= right
                or max(b[2] for b in boxes) - min(b[2] for b in boxes) > 1.5 * height):
            return
        right = max(b[2] for b in boxes)
    original_boxes = [band for t in recovered for band in t.get("boxes", [])]
    return grid.reviewed_grid(image, request, {"boxes": original_boxes}, rows, bounds)
