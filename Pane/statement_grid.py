"""Recover a damaged annual statement from repeated ink edges and positioned print.

This is a geometric fallback. A different layout always remains in review.
No amount or year is inferred from neighboring cells or arithmetic.
"""
from collections import Counter
import re
from statistics import median

from PIL import Image

import fast_layout
import finance_amounts

_YEAR = re.compile(r"(?:19|20)[0-9]{2}[*†]?")
_SCALE = re.compile(r"\(?(?:in )?(?:thousands?|millions?|billions?)\b[^()]*\)?", re.I)
MONTH_DAY = re.compile(
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|"
    r"sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|gennaio|febbraio|marzo|aprile|"
    r"maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre) +(?:0?[1-9]|[12][0-9]|3[01])[.,]?",
    re.IGNORECASE | re.ASCII,
)
LOOSE_MARKS = ("-", "−", "–", "—", "+", "(", "$", "€", "£", "¥", "%")
_CURRENCY_ROW = re.compile(r"[$€£¥] *[0-9][0-9,.]*")


def printed_rows(lines, rects, tolerance=None):
    """Group text baselines independently of Vision's table cells."""
    tolerance = tolerance or .5 * median(b - t for _, t, _, b in rects)
    rows = []
    for mark in sorted(lines, key=lambda entry: entry[2]):
        if not rows or mark[2] - rows[-1][0][2] > tolerance:
            rows.append([])
        rows[-1].append(tuple(mark))
    return [sorted(row, key=lambda v: v[1]) for row in rows]


def _periods(lines, anchors, pitch, height):
    """Require a one-to-one correspondence between year marks and amount columns."""
    years = []
    for end in anchors:
        found = [(s,x,y) for s,x,y in lines if end-.78*pitch < x < end+.08*pitch
                 and _YEAR.fullmatch(s)]
        if len(found) != 1:
            return
        years.append(found[0])
    numbers = [int(s[:4]) for s,_,_ in years]
    step = numbers[1] - numbers[0]
    if abs(step) != 1 or any(y-x != step for x,y in zip(numbers,numbers[1:])):
        return
    mid = median(y for _,_,y in years)
    if all(abs(y-mid) <= .45*height for _,_,y in years):
        return years,mid


def _stacked(first,second,left,right,combined):
    centers = []
    for row in (first,second):
        pieces = [(l,r) for l,r in row[2] if left <= (l+r)/2 < right]
        if not pieces:
            return False
        lo,hi = pieces[0][0],pieces[-1][1]
        centers.append(((lo+hi)/2,hi-lo))
    (x,w),(y,h) = centers
    return abs(x-y) < .20*(right-left) and (not combined or h < .8*w)


def _heading(lines, bands, anchors, pitch, height, edges, width):
    """Find a single annual header, including stacked dates and separate unit rows."""
    first,second = bands[:2]
    top = [tuple(line) for line in lines if line[2] <= first[0]+3.2*height]
    periods = _periods(top,anchors,pitch,height)
    above = [(s,x,y) for s,x,y in top if first[0]-2 <= y <= second[1]+2]
    labels = [(s,x,y) for s,x,y in above if x < edges[1]]
    heads = [(s,x,y) for s,x,y in above if x >= edges[1]]
    # A word or month/day over each year, alongside a single units label.
    # Split the crops as Tesseract otherwise tends to discard the second line.
    if (len(labels)==1 and _SCALE.fullmatch(labels[0][0])
            and not any(y<first[0]-2 for _,_,y in top)
            and first[2][0][0] >= edges[1] and 2 <= second[0]-first[1] <= height):
        groups = [sorted((y,s) for s,x,y in heads if a <= x < b)
                  for a,b in zip(edges[1:],edges[2:])]
        # When the document reader overlaps both lines it can miss the
        # years. Only re-read this shape if every upper cell looks like a
        # month and day, directly over a shorter centered run of digits.
        separated = periods and all(len(g)==2 and g[0][1][:1].isalpha()
                                    and _YEAR.fullmatch(g[1][1]) for g in groups)
        combined = not periods and all(len(g)==1 and re.fullmatch(
            r"[A-Za-z]{3}[A-Za-z0-9]{0,10} +[0-9]{1,2}[.,]?",g[0][1]) for g in groups)
        if ((separated or combined)
                and all(_stacked(first,second,l,r,combined) for l,r in zip(edges[1:],edges[2:]))):
            fields = [labels[0][0]] + [" ".join(t for _,t in g) for g in groups]
            a0,a1 = max(0,first[0]-3), first[1]+2
            b0,b1 = second[0]-2,second[1]+3
            boxes = [[l,a0,r,b1] for l,r in zip(edges,edges[1:])]
            parts = [[[l,a0,r,a1],[l,b0,r,b1]] for l,_,r,_ in boxes[1:]]
            return [fields], [boxes], parts, 2
    if not periods:
        return
    years,mid = periods
    # A line spanning two amount columns directly below the years is a
    # unit label, not an amount or a second independent table.
    scales = [(s,x,y) for s,x,y in top if _SCALE.fullmatch(s)
              and x>=edges[1] and mid+.65*height < y < mid+2.6*height]
    if len(scales)>1:
        return
    limit = scales[0][2] if scales else mid
    # In skewed scans, the label may sit below the year baseline, but it
    # must fall above the scale line. Never drop a title above the years.
    cutoff = limit-.2*height if scales else mid+.55*height
    lead = [(s,x,y) for s,x,y in top if x < edges[1] and y <= cutoff]
    if len(lead)>1 or (lead and lead[0][2] < mid-height):
        return
    chosen = set(lead+years+scales)
    if any(line not in chosen and line[2] <= limit+.3*height for line in top):
        return
    h = round(.78*height)
    consumed = sum((a+b)/2 <= limit+.35*height for a,b,_ in bands)
    if consumed>2 or consumed>=len(bands):
        return
    lo = max(0,round(mid)-h)
    hi = min(round(mid)+h,bands[consumed][0])
    if scales:
        hi = min(hi, round((mid+limit)/2))
    if hi-lo < 6:
        return
    head = [lead[0][0] if lead else ""] + [s for s,_,_ in years]
    boxes = [[l,lo,r,hi] for l,r in zip(edges,edges[1:])]
    if lead:
        y = lead[0][2]
        boxes[0][1] = max(0,y-h)
        boxes[0][3] = min(y+h,bands[consumed][0])
    if not scales:
        return [head],[boxes],None,consumed
    unit = ["",scales[0][0]] + [""]*(len(years)-1)
    crops = [None,[edges[1],hi,width,limit+h]]+[None]*(len(years)-1)
    return [head,unit],[boxes,crops],None,consumed


def _leader(image, box):
    """Distinguish a dotted leader or a long underline from terminal punctuation."""
    l,t,r,b = box
    h = b-t
    if h < 10 or r-l < 10*h or fast_layout.redacted(image,box):
        return
    region = image.crop(tuple(box)).point(lambda v: 255 if v < 132 else 0)
    raw = region.transpose(Image.Transpose.TRANSPOSE).tobytes()
    # The label ends at the last tall stem. Dots or an underline must exist
    # on a single baseline in the long interval following that stem.
    stem = next((i//h for i in range(len(raw)-h,-1,-h)
                 if raw.count(255,i,i+h) > max(4,h*.20)),None)
    pad = max(4,round(.15*h))
    if stem is None or stem+pad+3*h > r-l:
        return
    tail = region.crop((stem+pad,0,r-l,h))
    rect = tail.getbbox()
    if not rect or rect[1] < .4*h or rect[3]-rect[1] > .30*h or rect[2]<.8*tail.width:
        return
    bits = tail.getprojection()[0]
    if sum(bits)>.65*len(bits) and rect[1]>=.63*h:
        return "rule",l+stem+pad
    dots = fast_layout._runs(bits)
    if len(dots) < 4 or any(b-a > .25*h for a,b in dots):
        return
    strides = [right[0]-left[0] for left,right in zip(dots,dots[1:])]
    pitch = median(strides)
    if pitch>.5*h and max(abs(d-pitch) for d in strides)<.2*pitch:
        return "dots",l+stem+pad


def _trim_leaders(image,rows,bounds):
    # Never change a figure, a footnote marker, or a lone trailing period.
    # Require recurring print on the page, not merely a matching text suffix.
    confirmed = []
    for i,(row,boxes) in enumerate(zip(rows,bounds)):
        if any(row[1:]) and any(ch.isalpha() for ch in row[0]):
            leader = _leader(image,boxes[0])
            if leader:
                confirmed.append((i,*leader))
    for i,kind,cut in confirmed:
        if sum(k==kind for _,k,_ in confirmed) < 3:
            continue
        text = rows[i][0]
        if kind=="dots":
            trimmed = text.rstrip(" .…")
            if text[len(trimmed):].startswith(" "):
                text = trimmed
        else:
            text = text.rstrip(" _…—–-")
        if text and (text[-1].isalpha() or text.endswith(")")):
            rows[i][0] = text
            bounds[i][0][2] = cut


def _empty_value_region(image, previous, height, hyphen, *, annual=False, section=False):
    """A missed digit on the preceding line must not disappear into a label."""
    _,top,left,bottom = previous[0]
    if fast_layout.redacted(image,[left,top,image.width,bottom]):
        return False
    strip = image.crop((left,top,image.width,bottom)).point(lambda p: int(p<140))
    rect = strip.getbbox()
    if not rect:
        return True
    # An underlined year can leave a thin rule on the upper edge
    # of the following section. A separate mark or a short minus is not a rule.
    if (section and rect[1] == 0 and rect[3] <= max(1, .1*height)
            and sum(strip.getprojection()[0]) > strip.width/2):
        return True
    # A crop can start on the last pixel or two of the preceding line.
    # Require every tiny fragment to continue directly from above. A
    # separate dot, sign or horizontal rule still blocks the merge.
    if annual and top >= 2 and rect[1] == 0 and rect[3] <= min(2, .1*height):
        above = image.crop((left, top-2, image.width, top)).point(lambda p: int(p < 140))
        return all(r-l < .25*height and all(above.crop((l, 0, r, 2)).getprojection()[1])
                   for l, r in fast_layout._runs(strip.getprojection()[0]))
    # A wide dash in the label can extend a few pixels across the boundary.
    return (hyphen and rect[0]==0 and rect[2]<.45*height and rect[3]-rect[1] < .20*height
            and image.crop((left-1,top+rect[1],left,top+rect[3])).getextrema()[0]<140)


def _continuation(first, second, has_amount):
    """A lower-case line alone is not evidence of a wrapped label."""
    unclosed = first.count("(") - first.count(")")
    if unclosed > 0 and second.count(")") - second.count("(") == unclosed:
        return True
    # A long sentence broken after an article or preposition can resume
    # with a capitalized noun. Keep headings and class designations apart.
    words = len(first.split())
    if (has_amount and words >= 4 and not first.isupper()
            and first.endswith((" a", " an", " the", " of", " in", " including", " Including", " for", " to"))
            and second[:1].isalpha() and not second.isupper() and not second.endswith(":")
            and (words >= 5 or second[:1].islower())):
        return True
    return (words >= 4 and not first.isupper() and not first.endswith((".", ":"))
            and second.lstrip("(")[:1].islower()
            and (first.endswith((",", "-", "—", "–")) or second.endswith(":")
                 or second.startswith(("of ", "and ", "for ", "to ", "in ", "by "))
                 or (has_amount and second.startswith("into "))))


def _join_wrapped(image, rows, bounds, original, height, *, annual=False):
    """Merge a hanging continuation only with textual and spatial evidence."""
    result, boxes = [], []
    for row, crops in zip(rows, bounds):
        if (result and result[-1][0] and row[0] and not any(result[-1][1:])
                and crops[0][1] - boxes[-1][0][3] < height):
            a, b = result[-1][0], row[0]
            hyphen = a.endswith(("-", "—", "–"))
            joined = a+b if hyphen else a+" "+b
            if annual:
                continues = _continuation(a, b, any(re.search(r"[0-9]", s) for s in row[1:]))
            else:
                continues = b[:1].islower() and (hyphen or a.count("(") > a.count(")")
                                                 or any(joined == old[0] for old in original))
            if (continues and _empty_value_region(image, boxes[-1], height, hyphen, annual=annual)
                    and not fast_layout.redacted(image, boxes[-1][0])
                    and not fast_layout.redacted(image, crops[0])):
                row[0] = joined
                result.pop()
                previous = boxes.pop()
                if annual:
                    crops[0][0] = min(crops[0][0], previous[0][0])
                crops[0][1] = previous[0][1]
                crops[0][2] = max(crops[0][2], previous[0][2])
        result.append(row)
        boxes.append(crops)
    return result, boxes


def _project(bounds,lines,bands):
    rows = []
    for row,(_,_,spans) in zip(bounds,bands):
        fields = []
        for l,t,r,b in row:
            parts = sorted((x,s) for s,x,y in lines if l<=x<r and t<=y<b)
            fields.append(" ".join(s for x,s in parts))
        # Vision can describe an entire line of currency amounts as one
        # region. Require a literal currency prefix on every token.
        values = [s for s in fields[1:] if s]
        if (len(values)==1 and all(any(l <= (a+b)/2 < r for a,b in spans)
                                   for l,_,r,_ in row[1:])):
            amounts = _CURRENCY_ROW.findall(values[0])
            if len(amounts)==len(row)-1 and " ".join(amounts)==values[0]:
                fields[1:]=amounts
        rows.append(fields)
    return rows


def _covered(boxes, lines):
    """Every observed line must have exactly one destination in the proposed grid."""
    visits = [0]*len(lines)
    for row in boxes:
        for crop in row:
            if not crop:
                continue
            l,t,r,b = crop
            for i,(_,x,y) in enumerate(lines):
                if l<=x<r and t<=y<b:
                    visits[i] += 1
    return all(n==1 for n in visits)


def rebuild(image, original, lines, bands, height, anchors, pitch, bounds):
    """Reconstruct only where a complete annual header contradicts the existing grid."""
    if (not original or not lines or not 5 <= len(bands) <= 120 or not bounds
            or not original.get("cells") or not original["cells"][0]
            or len(original["cells"])>240 or len(original["cells"][0]) > 20 or len(lines)>1200
            or any(not text or len(text)>512 for text,_,_ in lines)
            or any(b-y>4*height for (_,y,_),(b,_,_) in zip(bands,bands[1:]))):
        return
    gap = round(max(.85*height,.10*pitch))
    edges = [0,round(anchors[0]-pitch)+gap] + [x+gap for x in anchors[:-1]] + [image.width]
    heading = _heading(lines,bands,anchors,pitch,height,edges,image.width)
    if not heading:
        return
    headers, crops, parts, consumed = heading
    old = original["cells"]
    # Preserve a valid native table. Estimated tables with a single grid
    # are left to the ordinary recovery path unless the header is stacked.
    if not parts and len(headers)==1:
        if not headers[0][0]:
            return
        if original.get("estimated"):
            if len(fast_layout.detect(image)) < 2:
                return
        elif (len(old[0])==len(edges)-1 and old[0][1:]==headers[0][1:]
              and all(any(row) for row in old)):
            return
    # Trimming leaders and merging labels adjust crop edges. Never mutate
    # the ordinary reader's boxes when abandoning a proposal.
    body = [[box[:] if box else None for box in row] for row in bounds[consumed:]]
    old_boxes = [box for row in original.get("boxes") or [] for box in row if box]
    if (any(not b for row in body for b in row) or not _covered(crops+body,lines)
            or sum((r-l)*(b-t) for l,t,r,b in old_boxes) > 2*image.width*image.height
            or any(fast_layout.redacted(image,box) for box in old_boxes)):
        return
    start = min(box[1] for box in body[0])
    body_lines = [(s,x,y) for s,x,y in lines if y >= start]
    # Do not flatten a second statement or invent a number from an annual caption.
    years = sorted(y for text,x,y in body_lines if x >= edges[1] and _YEAR.fullmatch(text))
    if any(b-a<.5*height for a,b in zip(years,years[1:])):
        return
    rows = _project(body,lines,bands[consumed:])
    _trim_leaders(image,rows,body)
    rows,body = _join_wrapped(image,rows,body,old,height)
    proposal = headers + rows
    if not original.get("estimated") and len(old) == len(proposal) and len(old[0]) == len(edges)-1:
        if all(old[0][1:]) and all(any(row) for row in old):
            return  # Prefer a complete native grid with populated headings.
    # The native table and transcript come from separate observations. A
    # proposal can split merged amounts, but cannot discard native digits.
    def digits(grid):
        return Counter(ch for row in grid[1:] for cell in row[1:] for ch in cell if ch.isdigit())
    if digits(old) - digits(proposal):
        return
    return {"cells":proposal,"boxes":crops+body,"_headerParts":parts,
            "_statement":True,"recovered":True,"estimated":True,
            "fallback":False,"layoutWarning":True}


_MONEY = re.compile(r"[$€£¥]? *(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)\.[0-9]{2}")


def single_period(image, request, tables):
    """Recover detail and total columns on one undated accounting schedule.

    Use only complete OCR amounts. Keep the original text, the observed crop
    of each printed field, and a layout warning even when all amounts agree.
    """
    lines, rects = request.get("lines", []), request.get("lineRects", [])
    if (len(tables) != 1 or len(request.get("tables", [])) != 1 or request.get("factor", 1) != 1
            or not 8 <= len(lines) <= 300 or len(lines) != len(rects)):
        return
    edges = []
    for (text, x, y), (l, t, r, b) in zip(lines, rects):
        if not (0 <= l <= x < r <= image.width and 0 <= t <= y < b <= image.height
                and 0 < len(text) <= 512):
            return
        if _MONEY.fullmatch(text) and r > .5 * image.width:
            edges.append(r)
        elif any(c.isdigit() for c in text) or not any(c.isalpha() for c in text):
            return  # No year headers, merged figures, or isolated signs.
    if len(edges) < 4 or max(edges) < .8 * image.width:
        return
    h = median(b-t for _, t, _, b in rects)
    groups = []
    for edge in sorted(edges):
        if not groups or edge - groups[-1][0] > h:
            groups.append([])
        groups[-1].append(edge)
    if (len(groups) > 2 or min(map(len, groups)) < 2
            or (len(groups) == 2 and groups[1][0] - groups[0][-1] < 4*h)):
        return
    columns = {edge: i for i, group in enumerate(groups, 1) for edge in group}
    rows = []
    for (text, x, y), box in sorted(zip(lines, rects), key=lambda p: p[0][2]):
        if rows and y - rows[-1][0] > 4*h:
            return
        if not rows or y - rows[-1][0] > .55*h:
            rows.append((y, [[] for _ in range(1 + len(groups))]))
        col = columns[box[2]] if _MONEY.fullmatch(text) else 0
        if (col and rows[-1][1][col]) or (not col and x >= min(edges)):
            return
        rows[-1][1][col].append((x, text, box))
    cells, bounds, pending = [], [], []
    for y, fields in rows:
        if any(fields[1:]) and not fields[0] and y != rows[-1][0]:
            return  # Only a final total may stand alone.
        fields[0].sort()
        label = " ".join(s for _, s, _ in fields[0])
        pending.extend(fields[0])
        if not any(fields[1:]) and not label.isupper() and not label.endswith(":"):
            continue  # Carry the first part of a wrapped label to its amount.
        fields[0], pending = pending, []
        cells.append([" ".join(s for _, s, _ in field) for field in fields])
        bounds.append([])
        for field in fields:
            if not field:
                bounds[-1].append(None)
                continue
            l, t, r, b = zip(*(box for _, _, box in field))
            bounds[-1].append([max(0, min(l)-3), max(0, min(t)-3),
                               min(image.width, max(r)+3), min(image.height, max(b)+3)])
        present = [box for box in bounds[-1] if box]
        if any(a[2] >= b[0] for a, b in zip(present, present[1:])):
            return
    old = tables[0]["cells"]
    # Indentation cannot distinguish a section title from a wrapped label.
    # Only regroup when there is evidence that the column count is wrong.
    if pending or len(cells) > 100 or len(cells[0]) == len(old[0]):
        return
    # Reject even a sign, currency, or decimal conflict with either earlier reading.
    def figures(grid):
        return Counter(token for row in grid for s in row
                       for token in re.findall(r"[($€£¥+−–-]{0,3}[0-9][0-9.,]*[%)]?", "".join(s.split())))

    prior = tables + request["tables"]
    crops = [box for grid in [bounds] + [t.get("boxes", []) for t in prior]
             for row in grid for box in row if box]
    if (not _covered(bounds, lines) or any(figures(t["cells"]) - figures(cells) for t in prior)
            or sum((r-l)*(b-t) for l,t,r,b in crops) > 6*image.width*image.height
            or any(fast_layout.redacted(image, box) for box in crops)):
        return
    return {"cells": cells, "boxes": bounds, "_statement": True, "recovered": True,
            "estimated": True, "fallback": False, "layoutWarning": True}


def _shared_caption(rows, boxes, lines):
    """Reunite a single spanning period caption above an aligned row of years."""
    first, second = ([s for s in row if s] for row in rows[:2])
    if len(first) != 1 or len(second) != 1:
        return
    a, b = first[0], second[0]
    if re.fullmatch(r"(?:for (?:the )?)?(?:fiscal )?years? ended", a, re.I) and MONTH_DAY.fullmatch(b):
        unit, title = "", a + " " + b
    elif (not any(c.isdigit() for c in a)
          and _SCALE.fullmatch(re.sub(r"^dollars +", "", a, flags=re.I))
          and (date := re.fullmatch(r"(?:fiscal )?years? ended +(.+)", b, re.I))
          and MONTH_DAY.fullmatch(date[1])):
        unit, title = a, b
    else:
        return
    top = min(box[1] for box in boxes[0] if box)
    bottom = max(box[3] for box in boxes[1] if box)
    left, _, edge, _ = boxes[2][0]
    right = boxes[2][-1][2]
    seen = sorted((y, s, x) for s, x, y in lines if top <= y < bottom)
    if [(s, x < edge) for y, s, x in seen] != [(a, bool(unit)), (b, False)]:
        return
    rest = len(rows[0]) - 2
    return [unit, title] + [""] * rest, [[left, top, edge, bottom], [edge, top, right, bottom]] + [None] * rest


def _split_unit(image, rows, boxes, start, lines):
    """Separate a centered unit from a section label printed below it."""
    label, *values = rows[start]
    unit = [v for v in values if v]
    if (not label.endswith(":") or len(unit) != 1 or not _SCALE.fullmatch(unit[0])
            or any(c.isdigit() for c in unit[0]) or not all(boxes[start])):
        return
    band = boxes[start]
    label_left, top, left, bottom = band[0]
    right = band[-1][2]
    if (not 0 <= top < bottom <= image.height or not 0 <= label_left < left < right <= image.width
            or any(b[1] != top or b[3] != bottom for b in band)):
        return
    printed = sorted((y, x, s) for s, x, y in lines if top <= y < bottom)
    if ([s for _, _, s in printed] != [unit[0], label] or printed[1][1] >= left
            or abs(printed[0][1] - (left+right)/2) > .15*(right-left)):
        return

    # The paper of an old scan may itself be gray. Check ink against
    # local contrast and allow a small overlap from antialiasing.
    def ink(box):
        region = image.crop(tuple(box))
        threshold = sum(region.getextrema()) / 2
        return region.point(lambda p: int(p < threshold)).getbbox()

    heading = ink(band[0])
    scale = ink((left, top, right, bottom))
    if (not heading or not scale or scale[3] > heading[1] + .1*(bottom-top)
            or not scale[1] <= printed[0][0]-top < scale[3]
            or not heading[1] <= printed[1][0]-top < heading[3]):
        return
    rows[start] = [label] + [""]*len(values)
    boxes[start] = [band[0]] + [None]*len(values)
    rows.insert(start, ["", unit[0]] + [""]*(len(values)-1))
    boxes.insert(start, [None, [left, top, right, bottom]] + [None]*(len(values)-1))


def _split_sections(image, rows, boxes, start, request, *, leading=False):
    """A section ending in a colon can share a native cell with its first item."""
    lines, rects = request["lines"], request.get("lineRects", [])
    if len(lines) != len(rects):
        return
    for i in reversed(range(start, len(rows))):
        row, band = rows[i], boxes[i]
        if ": " not in row[0] or not all(band) or not all(re.search(r"[0-9]", s) for s in row[1:]):
            continue
        left, top, right, bottom = band[0]
        parts = sorted((y, s, rect) for (s, x, y), rect in zip(lines, rects)
                       if left <= x < right and top <= y < bottom)
        if len(parts) != 2:
            continue
        (cy, title, a), (y, item, b) = parts
        height = b[3] - b[1]
        if (title + " " + item != row[0] or not title.endswith(":") or not title[:1].isupper()
                or not item[:1].isupper() or a[3] >= b[1]
                or b[0]-a[0] < (0 if leading and i == start else .5*height)):
            continue
        cut = (a[3] + b[1]) // 2
        # Every value belongs to the item line. Keep those crops exactly
        # as they were and give only the printed heading its own new cell.
        heading = [left, top, right, cut]
        if (not cy < cut < y or not _empty_value_region(image, [heading], height, False, section=True)
                or image.crop(tuple(heading)).getextrema()[0] >= 140):
            continue

        def on_item_line(value, crop):
            l, t, r, end = crop
            hits = [(s, sy) for s, x, sy in lines if l <= x < r and t <= sy < end]
            return len(hits) == 1 and hits[0][0] == value and abs(hits[0][1]-y) < .5*height

        if not all(on_item_line(value, crop) for value, crop in zip(row[1:], band[1:])):
            continue
        row[0], band[0][1] = item, cut
        rows.insert(i, [title] + [""]*(len(row)-1))
        boxes.insert(i, [heading] + [None]*(len(row)-1))


def refine_periods(image, request, tables):
    """Repair labels only on one annual statement with repeated populated columns."""
    lines = request.get("lines", [])
    if (len(tables) != 1 or len(request.get("tables", [])) > 1 or request.get("factor", 1) != 1
            or not 8 <= len(lines) <= 600 or tables[0].get("fallback") or tables[0].get("_headerParts")):
        return
    table = tables[0]
    rows, boxes = table["cells"], table.get("boxes", [])
    if (not 5 <= len(rows) <= 100 or not 3 <= len(rows[0]) <= 6 or not boxes or len(rows) != len(boxes)
            or any(len(row) != len(rows[0]) or not band or len(band) != len(row)
                   for row, band in zip(rows, boxes))):
        return
    year = next((i for i, row in enumerate(rows[:3]) if all(_YEAR.fullmatch(s) for s in row[1:])), None)
    if year is None or not all(boxes[year][1:]):
        return
    # A blank native corner may span both a caption row and its years.
    if any(not band[0] and not (i == year == 1 and not rows[i][0] and boxes[0][0]
                                and boxes[0][0][3] >= boxes[i][1][3]) for i, band in enumerate(boxes)):
        return
    years = [int(s[:4]) for s in rows[year][1:]]
    step = years[1] - years[0]
    if abs(step) != 1 or any(b - a != step for a, b in zip(years, years[1:])):
        return

    # A month and day over each year are distinct column headers.
    start = year + 1
    if year and all(any(c.isdigit() for c in v) for v in rows[year-1][1:]):
        return
    if sum(all(re.search(r"[0-9]", v) and not re.search(r"[A-Za-z]", v)
               for v in row[1:]) for row in rows[start:]) < 3:
        return
    height = median(row[0][3] - row[0][1] for row in boxes[start:])
    cells = [row[:] for row in rows]
    bounds = [[b[:] if b else None for b in row] for row in boxes]
    cells[start:], bounds[start:] = _join_wrapped(image, cells[start:], bounds[start:], [], height, annual=True)
    _split_sections(image, cells, bounds, start, request)
    _split_unit(image, cells, bounds, start, lines)
    caption = _shared_caption(cells, bounds, lines) if year == 2 else None
    if caption:
        cells[:2], bounds[:2] = [caption[0]], [caption[1]]
    if len(cells) == len(rows):
        return
    return reviewed_grid(image, request, table, cells, bounds)


def reviewed_grid(image, request, table, cells, bounds):
    """Verify that the replacement still accounts for every observation and mask."""
    boxes, lines = table["boxes"], request["lines"]
    # No OCR line may disappear or move into two cells. Check the original
    # masks too, since a larger crop can join a censor bar to adjacent ink.
    grids = [boxes, bounds] + [t.get("boxes") or [] for t in request.get("tables", [])]
    areas = [b for grid in grids for row in grid for b in row if b]

    # A bar that touches a rule can evade the rectangular mask detector.
    # Also abstain on crops whose pixels are predominantly black.
    def masked(box):
        l, t, r, b = box
        return (fast_layout.redacted(image, box)
                or sum(image.crop(tuple(box)).histogram()[:35]) >= .7*(r-l)*(b-t))

    if (len(cells) > 100 or sum(map(len, cells)) > 500 or not _covered(bounds, lines)
            or any(not (0 <= l < r <= image.width and 0 <= t < b <= image.height) for l, t, r, b in areas)
            or sum((r-l)*(b-t) for l, t, r, b in areas) > 6*image.width*image.height
            or any(masked(b) for b in areas)):
        return
    return dict(table, cells=cells, boxes=bounds, recovered=True, estimated=True,
                layoutWarning=True, _statement=True)


def _aligned_amounts(mask, rows, boxes, symbol, tolerance):
    """Require at least three populated rows with a stable right edge per column."""
    edges = [[] for _ in rows[0][1:]]
    for row, band in zip(rows, boxes):
        if not any(row[1:]) and row[0]:
            continue
        for s, box, col in zip(row[1:], band[1:], edges):
            value = s.removeprefix(symbol).strip()
            if (value.startswith("(") != value.endswith(")") or _YEAR.fullmatch(value)
                    or not re.fullmatch(r"[-(]?[0-9]+(?:[.,][0-9]+)*[)]?", value)):
                return
            ink = mask.crop(tuple(box)).getbbox()
            if not ink:
                return
            col.append(box[0] + ink[2])
    if all(len(col) >= 3 and max(col)-min(col) <= tolerance for col in edges):
        return [median(col) for col in edges]


def _subtotal_chain(tables):
    """Require each later block to reconcile to the previous printed subtotal.

    Test a single operation across all years, allowing half a printed unit
    per term for rounding. This can only reject a join, never change a value.
    """
    for upper, lower in zip(tables, tables[1:]):
        bridge = [upper["cells"][-1]] + lower["cells"]
        operations = {1, -1}
        for column in list(zip(*bridge))[1:]:
            amounts = [finance_amounts.parse(s, finance_amounts.AUTO) for s in column]
            if not all(amounts):
                return False
            values, errors, _ = zip(*amounts)
            delta = values[-1] - values[0]
            change = sum(values[1:-1])
            operations = {sign for sign in operations if abs(delta-sign*change) <= sum(errors)}
        if len(operations) != 1:
            return False
    return True


def align_rows(image, request, tables):
    """Reconnect annual sections without changing observed cells or crops.

    Two blocks require identical closing amounts. A run of shorter blocks
    requires a continuous chain of subtotals under one set of years.
    """
    factor = request.get("factor", 1)
    lines = request.get("lines", [])
    chain = len(tables) > 2
    if (not 2 <= len(tables) <= 6 or factor not in (1, 3) or len(request.get("tables", [])) > 1
            or not 8 <= len(lines) <= 500 or image.width * image.height > 4_000_000):
        return
    for table in tables:
        if (not table.get("recovered") or not table.get("layoutWarning")
                or not table.get("estimated") or "_image" in table
                or table.get("fallback") or len(table["cells"]) < (2 if chain else 4)
                or len(table["cells"]) != len(table.get("boxes") or [])):
            return
    first = tables[0]
    rows = [row for t in tables for row in t["cells"]]
    boxes = [row for t in tables for row in t["boxes"]]
    width = len(rows[0])
    if (not 3 <= width <= 6 or len(rows) > 100 or any(len(row) != width or len(band) != width
            or not all(band) for row, band in zip(rows, boxes))):
        return
    years = rows[0][1:]
    if (rows[0][0] or not all(_YEAR.fullmatch(s) for s in years)
            or {int(b[:4])-int(a[:4]) for a, b in zip(years, years[1:])} not in ({1}, {-1})):
        return
    totals = rows[-1][1:]
    if chain:
        currencies = {c for s, _, _ in lines for c in s if c in "$€£¥"}
        if (len(first["cells"]) < 3 or len(currencies) > 1
                or any(not all(row) or not any(c.isalpha() for c in row[0]) for row in rows[1:])
                or not _subtotal_chain(tables)):
            return
    elif (totals != first["cells"][-1][1:]
            or len({re.sub(r"[^0-9]", "", s) for s in totals}) != len(totals)
            or not all(re.fullmatch(r"[$€£¥] *[1-9][0-9,.]*", s) for s in totals)
            or len({s[0] for s in totals}) != 1 or first["cells"][1:] == tables[1]["cells"]):
        return

    if factor != 1:
        # Multi-grid recovery cuts original pixels after Vision reads an enlargement.
        request = dict(request, lines=[(s, round(x/factor), round(y/factor)) for s, x, y in lines])
    candidate = reviewed_grid(image, request, first, rows, boxes)
    if not candidate:
        return
    height = median(row[0][3]-row[0][1] for row in boxes)
    for a, b in zip(tables, tables[1:]):
        top, bottom = a["boxes"][-1][0][3], b["boxes"][0][0][1]
        if not 0 < bottom-top <= 2*height:
            return
        # Thin accounting rules can occupy the gap. A missed line or bar cannot.
        gap = image.crop((0, top, image.width, bottom)).point(lambda p: int(p < 145))
        if any(end-start > .15*height for start, end in fast_layout._runs(gap.getprojection()[1])):
            return
    if chain:
        # Subtotal rules cross the amount crops. Measure the digits without them.
        _, mask = fast_layout._text_mask(image)
        symbol = next(iter(currencies), "")
        if _aligned_amounts(mask, rows[1:], boxes[1:], symbol, .5*height):
            return candidate
        return
    symbol = totals[0][0]
    mask = image.point(lambda p: int(p < 145))
    upper = _aligned_amounts(mask, first["cells"][1:], first["boxes"][1:], symbol, .25*height)
    lower = _aligned_amounts(mask, tables[1]["cells"], tables[1]["boxes"], symbol, .25*height)
    if upper and lower and all(abs(x-y) <= .25*height for x, y in zip(upper, lower)):
        return candidate


def shared_columns(image, request, tables, matches, height):
    """Recognize a section break under one set of period headings.

    Independent tables can have the same columns. Require the same printed
    amount edges on both sides, a section title, and no intervening ink.
    """
    if any(not (t.get("estimated") and t.get("recovered") and t.get("layoutWarning"))
           or len(t["cells"]) < 2 for t in tables):
        return False
    rows = [row for t in tables for row in t["cells"]]
    periods = [i for i, row in enumerate(rows) if all(_YEAR.fullmatch(s) for s in row[1:])]
    currencies = {c for s, _, _ in request["lines"] for c in s if c in "$€£¥"}
    currencies.update(c for row in rows for s in row for c in s if c in "$€£¥")
    if len(periods) != 1 or periods[0] > 1 or periods[0] >= matches[0] or len(currencies) > 1:
        return False
    years = rows[periods[0]][1:]
    body = rows[periods[0]+1:]
    if ({int(b[:4])-int(a[:4]) for a, b in zip(years, years[1:])} not in ({1}, {-1})
            or any(not any(row) for row in body)):
        return False
    values = [v for row in body for v in row[1:] if v]
    if not any(all(finance_amounts.parse(v, mode) for v in values)
               for mode in (finance_amounts.US, finance_amounts.IT)):
        return False
    start = 0
    for i, table in enumerate(tables):
        end = start + len(table["cells"])
        if not any(start <= m < end for m in matches):
            return False
        if i:
            # The next section starts with a printed label, never a new
            # heading row or a second set of numbers at the same x positions.
            heading = rows[start][0]
            if (start - 1 not in matches or any(rows[start][1:]) or not any(rows[start+1][1:])
                    or not any(c.isalpha() for c in heading) or not table["boxes"][0][0]
                    or re.search(r"\d|[$£€¥%]|\b(?:thousands?|millions?|billions?|units?|dollars?|"
                                 r"euros?|pounds?|years?|months?|quarters?|periods?)\b", heading, re.I)):
                return False
            top = max(b[3] for b in tables[i-1]["boxes"][-1] if b)
            bottom = min(b[1] for b in table["boxes"][0] if b)
            if not 0 < bottom-top <= 2*height:
                return False
            if image.crop((0, top, image.width, bottom)).getextrema()[0] < 145:
                return False
        start = end
    return True


def _empty_band(image, crops, height):
    """Only paper or the thin edge of a long ruling can be discarded."""
    if not crops[0]:
        return False
    _, top, _, bottom = crops[0]
    if not 0 <= top < bottom <= image.height or bottom-top > 2*height:
        return False
    strip = image.crop((0, top, image.width, bottom)).point(lambda p: int(p < 140))
    ink = strip.getbbox()
    return not ink or (ink[3] <= .15*height and sum(strip.getprojection()[0]) > .4*image.width)


def _qualifier(a, b, first):
    """A date split from its prefix or footnote, or a single wrapped unit."""
    def consecutive(row):
        return (all(_YEAR.fullmatch(s) for s in row[1:])
                and {int(y[:4])-int(x[:4]) for x, y in zip(row[1:], row[2:])} in ({1}, {-1}))

    if not a[0] and all(s.lower() == "fiscal" for s in a[1:]):
        return consecutive(b)
    if b[0]:
        return False
    values = [s for s in b[1:] if s]
    if len(values) != 1:
        return False
    # A note below a multi-level date can be a separate caption.
    if first and consecutive(a):
        return re.fullmatch(r"\((?:unaudited|note\s+\d+[a-z]?(?:\([a-z]\))?)\)", values[0], re.I)
    index = b.index(values[0])
    return (sum(map(bool, a)) == 1 and a[index].startswith("(")
            and a[index].count("(") > a[index].count(")") and values[0].endswith(")")
            and _SCALE.fullmatch(a[index] + " " + values[0]))


def _same_heading(lines, a, b, top, bottom, height):
    """Check that the two lines really are stacked in one column."""
    def locate(word, box):
        return [(x, y) for s, x, y in lines if s == word and box[0] <= x < box[2]
                and box[1] <= y < box[3]]

    if not top or not bottom:
        return False
    first, second = locate(a, top), locate(b, bottom)
    return (len(first) == len(second) == 1
            and abs(first[0][0] - second[0][0]) <= 1.5 * height
            and 0 < second[0][1] - first[0][1] <= 1.7 * height)


def compact_rows(image, request, rows, boxes, matches, height):
    """Keep the original amounts and crops. Reunite only visibly broken labels."""
    lines = request["lines"]
    counts = Counter(s for s, _, _ in lines)
    labels = {s: (box[0], y) for (s, _, y), box in zip(lines, request["lineRects"]) if counts[s] == 1}
    result, bounds = [], []
    for i, (row, crops) in enumerate(zip(rows, boxes)):
        if len(crops) != len(row):
            return
        # The ink checks use the label's vertical span. No part of a
        # supposedly empty amount crop can extend beyond that span.
        if not any(row[1:]) and (not crops[0] or any(
                b and (b[1] < crops[0][1] or b[3] > crops[0][3]) for b in crops[1:])):
            return
        if not any(row):
            after_years = i > 0 and all(_YEAR.search(s) for s in rows[i-1][1:])
            before_title = i+1 < len(rows) and rows[i+1][0] and not any(rows[i+1][1:])
            if (i+1 == len(rows) or not (after_years or before_title)
                    or not _empty_band(image, crops, height)):
                return
            continue
        if result and i < matches[0] and _qualifier(result[-1], row, i == 1):
            previous, upper = result.pop(), bounds.pop()
            if not all(_same_heading(lines, a, b, top, bottom, height)
                       for a, b, top, bottom in zip(previous, row, upper, crops) if a and b):
                return
            row = [" ".join(filter(None, pair)) for pair in zip(previous, row)]
            crops = [[min(a[0], b[0]), a[1], max(a[2], b[2]), b[3]] if a and b else a or b
                     for a, b in zip(upper, crops)]
        if (result and i in matches and not any(result[-1][1:]) and row[0] and crops[0]
                and result[-1][0] and bounds[-1][0]):
            first, second = result[-1][0], row[0]
            continuation = second[:1].islower() or (second.startswith("(") and second.endswith(")")
                                                    and len(second.split()) > 1)
            # A sibling at the same indent suggests a list under a heading.
            following = rows[i+1][0] if i+1 < len(rows) else ""
            returns = (following in labels and second in labels
                       and labels[second][0] - labels[following][0] >= .3*height)
            if (continuation and (returns or not following and len(first.split()) >= 5)
                    and first in labels and second in labels and len(first.split()) >= 3
                    and not first.endswith((":", ".")) and not first.isupper()
                    and 0 < labels[second][1] - labels[first][1] < 1.6*height
                    and labels[second][0] - labels[first][0] >= .35*height
                    and _empty_value_region(image, bounds[-1], height, False, annual=True)):
                row = [first + " " + second, *row[1:]]
                result.pop()
                l, t, r, _ = bounds.pop()[0]
                x, _, right, bottom = crops[0]
                crops = [[min(l, x), t, max(r, right), bottom], *crops[1:]]
        result.append(row)
        bounds.append(crops)
    if len(result) < len(rows):
        return result, bounds


def _marks(box, lines):
    """Positioned observations in one crop, in vertical order."""
    if not box:
        return []
    l, t, r, b = box
    return sorted((mark for mark in lines if l <= mark[1] < r and t <= mark[2] < b),
                  key=lambda mark: mark[2])


def _schedule_unit(text):
    return (re.fullmatch(r"\([$€£¥]?000(?:['’]s)?\)", text, re.I)
            or _SCALE.fullmatch(text) and not any(c.isdigit() for c in text))


def _missing_headings(cells, bounds, year, lines, height, anchors):
    """Reinstate isolated lines between bands, preserving the original print."""
    left, right = anchors[0][1], anchors[-1][1]
    for text, x, y, rect in sorted(lines, key=lambda p: p[2], reverse=True):
        if any(c and c[0] <= x < c[2] and c[1] <= y < c[3] for row in bounds for c in row):
            continue
        before = next((i for i, band in enumerate(bounds)
                       if all(not c or c[1] > y for c in band)), len(bounds))
        if (before == len(cells) or any(c and c[3] > y for band in bounds[:before] for c in band)
                or any(text in s for row in cells for s in row) or rect[3]-rect[1] > 2*height
                or sum(rect[1] <= v < rect[3] for _, _, v, _ in lines) != 1):
            return False
        section = text.endswith(":") and text[:1].isupper() and rect[2] < left
        if section and before > year:
            items = _marks(bounds[before][0], lines)
            if (len(items) != 1 or items[0][3][0]-rect[0] < .5*height
                    or not 0 < items[0][2]-y <= 2*height):
                return False
            col = 0
        else:
            scale = _schedule_unit(text)
            if scale and any(_schedule_unit(s) for row in cells for s in row):
                return False
            caption = re.fullmatch(r"(?:for (?:the )?)?(?:fiscal )?years? ended +(.+)", text, re.I)
            if not (left < x < right and abs(y-anchors[0][2]) <= 2*height
                    and (scale or caption and MONTH_DAY.fullmatch(caption[1]) and before <= year)):
                return False
            col = 1
        row, boxes = [""]*len(cells[0]), [None]*len(cells[0])
        row[col], boxes[col] = text, rect
        cells.insert(before, row)
        bounds.insert(before, boxes)
    return True


def _empty_above(image, upper, lower, height):
    """Check all ink that would disappear, including margins of overlapping crops."""
    if not all(upper+lower) or upper[0][2] != lower[0][2] or len({box[1] for box in lower}) != 1:
        return False
    l, t, r, _ = upper[0]
    cut, bottom = lower[0][1], max(box[3] for box in upper)
    if (not 0 <= t < cut <= image.height or not 0 < r < image.width or bottom > image.height
            or any(box[1] < t or box[0] < r for box in upper[1:]+lower[1:])
            or not _empty_value_region(image, [[l, t, r, cut]], height, False, annual=True)):
        return False
    if bottom <= cut:
        return True
    # Only pixels already retained by a lower figure are exempt.
    overlap = image.crop((r, cut, image.width, bottom))
    for x, _, right, b in lower[1:]:
        overlap.paste(255, (x-r, 0, right-r, min(b, bottom)-cut))
    return overlap.getextrema()[0] >= 140


def _restore_wraps(image, cells, bounds, year, lines, height):
    """Require a hanging indent followed by a return to the margin."""
    for i in reversed(range(year+1, len(cells)-2)):
        a, b = cells[i], cells[i+1]
        if (any(a[1:]) or len(a[0].split()) < 4 or a[0].endswith((":", ".")) or a[0].isupper()
                or not b[0][:1].islower() or len(b[0].split()) < 2):
            continue
        upper, lower = bounds[i], bounds[i+1]
        first, follow = _marks(upper[0], lines), _marks(lower[0], lines)
        after = _marks(bounds[i+2][0], lines)
        if (not first or len(follow) != 1 or follow[0][0] != b[0]
                or len(after) != 1 or after[0][0] != cells[i+2][0]):
            continue
        if not any(s == value and abs(y-follow[0][2]) <= .5*height
                   for value, box in zip(b[1:], lower[1:]) if finance_amounts.parse(value, finance_amounts.US)
                   for s, _, y, _ in _marks(box, lines)):
            continue
        if first[-1][2]-first[0][2] < .5*height:
            first.sort(key=lambda mark: mark[1])
        if (" ".join(p[0] for p in first) != a[0] or not 0 < follow[0][2]-max(p[2] for p in first) < 1.6*height
                or follow[0][3][0]-max(first[0][3][0], after[0][3][0]) < .4*height
                or not _empty_above(image, upper, lower, height)):
            continue
        b[0] = a[0] + " " + b[0]
        lower[0] = [min(upper[0][0], lower[0][0]), upper[0][1], lower[0][2], lower[0][3]]
        del cells[i], bounds[i]


def restore_rows(image, request, tables):
    """Check one annual schedule without changing an amount or its crop."""
    lines, rects = request.get("lines", []), request.get("lineRects", [])
    if (len(tables) != 1 or len(request.get("tables", [])) > 1 or request.get("factor", 1) != 1
            or not 8 <= len(lines) <= 500 or len(lines) != len(rects) or image.width*image.height > 4_000_000):
        return
    table = tables[0]
    old, boxes = table["cells"], table.get("boxes") or []
    if (not 4 <= len(old) == len(boxes) <= 100 or not 3 <= len(old[0]) <= 6 or table.get("fallback")
            or table.get("_headerParts") or any(not any(row) or len(row) != len(old[0]) or len(row) != len(band)
                                                for row, band in zip(old, boxes))):
        return
    calendars = [i for i, row in enumerate(old) if all(_YEAR.fullmatch(s) for s in row[1:])]
    if len(calendars) != 1 or calendars[0] >= 4 or sum(map(len, old)) > 500:
        return
    year = calendars[0]
    years = [int(s[:4]) for s in old[year][1:]]
    counts = [sum(bool(finance_amounts.parse(s, finance_amounts.US)) for s in row[1:]) for row in old]
    if (any(counts[:year]) or any(abs(a-b) > 1 for a, b in zip(years, years[1:]))
            or sum(n >= 2 for n in counts[year+1:]) < 3):
        return
    height = median(b-t for _, t, _, b in rects)
    marks = [(*word, box) for word, box in zip(lines, rects)]
    headers = [_marks(box, marks) for box in boxes[year][1:]]
    if any(len(part) != 1 or part[0][0] != s for part, s in zip(headers, old[year][1:])):
        return
    anchors = [part[0] for part in headers]
    if (height <= 0 or max(p[2] for p in anchors)-min(p[2] for p in anchors) > .5*height
            or any(b[1]-a[1] < 2*height for a, b in zip(anchors, anchors[1:]))):
        return
    cells, bounds = [row[:] for row in old], [band[:] for band in boxes]
    _restore_wraps(image, cells, bounds, year, marks, height)
    if not _missing_headings(cells, bounds, year, marks, height, anchors):
        return
    if cells != old:
        return reviewed_grid(image, request, table, cells, bounds)


def _schedule_columns(rows, year, years, width, height):
    """Use the years to find candidate columns, then require clear vertical gutters."""
    xs = [x for _, x, _, _ in years]
    pitch = median(b-a for a, b in zip(xs, xs[1:]))
    if (pitch < 3*height or xs[0]-pitch/2 < .2*width or width-xs[-1] > 1.25*pitch
            or any(abs(b-a-pitch) > .15*pitch for a, b in zip(xs, xs[1:]))):
        return
    centers = [xs[0]-pitch/2] + [(a+b)/2 for a, b in zip(xs, xs[1:])]
    columns = [[] for _ in range(len(xs)+1)]
    for row in rows[year:]:
        for _, x, _, rect in row:
            columns[sum(x >= c for c in centers)].append(rect)
    if not all(columns):
        return
    gaps = [(max(a[2] for a in left), min(b[0] for b in right))
            for left, right in zip(columns, columns[1:])]
    if all(b-a >= .2*height for a, b in gaps):
        return [0] + [round((a+b)/2) for a, b in gaps] + [width]


def _printed_schedule(image, rows, year, years, edges, height):
    """Verify repeated numeric baselines against ink edges, independently of table OCR."""
    ink = image.point(lambda p: int(p < 140))
    right = [[] for _ in years]
    full = 0
    cells, bounds = [], []
    ys = [median(p[2] for p in row) for row in rows]
    if any(b-a > 3*height for a, b in zip(ys[year:], ys[year+1:])):
        return
    cuts = [0] + [round((a+b)/2) for a, b in zip(ys, ys[1:])] + [image.height]
    for i, marks in enumerate(rows):
        line = [""]*(len(years)+1)
        if i < year:
            s, x, _, _ = marks[0]
            if len(marks) != 1 or not any(c.isalpha() for c in s) or MONTH_DAY.fullmatch(s):
                return
            j = int(x > years[0][1])
            line[j] = s
            band = [None]*len(line)
            band[j] = [0, cuts[i], image.width, cuts[i+1]]
        else:
            band = [[l, cuts[i], r, cuts[i+1]] for l, r in zip(edges, edges[1:])]
            groups = [_marks(box, marks) for box in band]
            if any(len(group) > 1 for group in groups) or sum(map(len, groups)) != len(marks):
                return
            line = [g[0][0] if g else "" for g in groups]
            # Preserve a printed symbol row verbatim, including an OCR 'S'.
            unit = i == year+1 and not line[0] and all(s in ("$", "S", "£", "€", "¥") for s in line[1:])
            if i > year and not unit:
                if line[0] and not any(c.isalpha() for c in line[0]):
                    return
                full += all(line[1:])
                for g, col in zip(groups[1:], right):
                    if not g:
                        continue
                    s, _, _, box = g[0]
                    occupied = ink.crop(tuple(box)).getbbox()
                    if (not occupied or not finance_amounts.parse(s, finance_amounts.US)
                            or fast_layout.redacted(image, box)):
                        return
                    col.append(box[0] + occupied[2])
        cells.append(line)
        bounds.append(band)
    if full >= 3 and all(max(col)-min(col) <= height for col in right):
        return cells, bounds


def _schedule_continuations(image, rows, cells, bounds, year, height):
    """Allow a tightly wrapped label only if its entire value region is empty."""
    for i in reversed(range(year+1, len(cells)-1)):
        a, b = cells[i][0], cells[i+1][0]
        if any(cells[i][1:]) or not a or not b or a.endswith(":"):
            continue
        _, _, y, upper = rows[i][0]
        _, _, z, lower = rows[i+1][0]
        hanging = lower[0]-upper[0] >= .45*height
        near_edge = upper[2]-upper[0] > .8*bounds[i][0][2]
        if (len(a.split()) >= 4 and any(cells[i+1][1:]) and 0 < z-y < 1.6*height
                and hanging and (near_edge or _continuation(a, b, True))):
            # Two indented siblings can be a list under a section title.
            if (i+2 < len(cells) and cells[i+2][0] and not a.endswith("-")
                    and abs(rows[i+2][0][3][0]-lower[0]) < .4*height):
                return False
            if not _empty_value_region(image, bounds[i], height, False, annual=True):
                return False
            cells[i+1][0] = a+" "+b
            bounds[i+1][0][1] = bounds[i][0][1]
            del cells[i], bounds[i]
        elif b[:1].islower():
            return False
    # A two-line period caption at the left of the years.
    if year and MONTH_DAY.fullmatch(cells[year][0]):
        _, _, y, upper = rows[year-1][0]
        _, _, z, lower = rows[year][0]
        if (not cells[year-1][0] or abs(upper[0]-lower[0]) > .5*height
                or z-y > 1.6*height or upper[2] >= bounds[year][0][2]
                or not _empty_value_region(image, [[0, bounds[year-1][0][1], bounds[year][0][2],
                                                    bounds[year-1][0][3]]], height, False)):
            return False
        cells[year][0] = cells[year-1][0] + " " + cells[year][0]
        bounds[year][0][1] = bounds[year-1][0][1]
        del cells[year-1], bounds[year-1]
    return True


def reconstruct_schedule(image, request, tables):
    """Replace a broken annual grid only when every printed amount has a unique home."""
    lines, rects = request.get("lines", []), request.get("lineRects", [])
    if (not 1 <= len(tables) <= 4 or len(request.get("tables", [])) != 1 or request.get("factor", 1) != 1
            or not 8 <= len(lines) == len(rects) <= 400 or image.width*image.height > 4_000_000
            or any(t.get("fallback") or t.get("_headerParts") or "_image" in t for t in tables)):
        return
    marks = [(*w, rect) for w, rect in zip(lines, rects)]
    if any(not (0 <= l <= x < r <= image.width and 0 <= t <= y < b <= image.height)
           for s, x, y, (l, t, r, b) in marks):
        return
    height = median(b-t for _, t, _, b in rects)
    rows = printed_rows(marks, rects)
    dates = [[p for p in row if _YEAR.fullmatch(p[0])] for row in rows]
    indices = [i for i, axis in enumerate(dates) if len(axis) >= 2]
    if len(indices) != 1 or indices[0] > 5:
        return
    year = indices[0]
    years = dates[year]
    if (len(years) > 6 or len(rows)*(len(years)+1) > 500
            or {int(b[0][:4])-int(a[0][:4]) for a, b in zip(years, years[1:])} not in ({1}, {-1})):
        return
    old = [row for table in tables for row in table["cells"]]
    boxes = [row for table in tables for row in table.get("boxes", [])]
    if (not old or len(old) != len(boxes) or sum(map(len, old)) > 500
            or any(len(row) != len(band) for row, band in zip(old, boxes))):
        return
    # Respect intact year grids and additional label or note columns.
    if len(tables) == 1:
        labels = [p[0] for p in years]
        for row in old:
            if [s for s in row if _YEAR.fullmatch(s)] != labels:
                continue
            if len(row) > len(labels)+1:
                return
            if row[1:] == labels and year+1 < len(rows):
                units = [m[0] for m in rows[year+1]]
                if (len(units) != len(labels) or not all(s in ("$", "£", "€", "¥") for s in units)
                        or [""]+units in old):
                    return
    edges = _schedule_columns(rows, year, years, image.width, height)
    if not edges:
        return
    projected = _printed_schedule(image, rows, year, years, edges, height)
    if not projected:
        return
    cells, bounds = projected
    if not _schedule_continuations(image, rows, cells, bounds, year, height):
        return
    if len(cells) == len(old) and all(len(row) == len(years)+1 for row in old):
        return
    # Counts alone miss a pair of swapped amounts. Compare in reading
    # order, accounting for an earlier cell that spanned multiple rows.
    ordered = [point for row in rows for point in row]
    words = [word for s, _, _, _ in ordered for word in s.split()]
    original = request["tables"][0]
    for grid, areas in ((old, boxes), (original.get("cells", []), original.get("boxes") or [])):
        if sum(map(len, grid)) > 500:
            return
        previous = [word for row in grid for value in row for word in value.split()]
        if Counter(previous) - Counter(words):
            return
        transcript = iter(words)
        if grid is not old and all(word in transcript for word in previous):
            continue
        if len(grid) != len(areas):
            return
        for row, band in zip(grid, areas):
            if len(row) != len(band):
                return
            for s, box in zip(row, band):
                if not s:
                    continue
                if not box:
                    return
                l, t, r, b = box
                printed = (w for text, x, y, _ in ordered if l <= x < r and t <= y < b for w in text.split())
                if not all(word in printed for word in s.split()):
                    return
    if fast_layout.solid_bar(image):
        return
    return reviewed_grid(image, request, dict(boxes=boxes, _schedule=True), cells, bounds)
