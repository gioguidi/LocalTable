"""Conservative repair of damaged, upright tables using recurring ink edges.

This module supplies geometry for the existing readers. It does not recognize
characters or infer any value. Unconfirmed repairs always require review.
"""
import re
from statistics import median
import time

from PIL import Image, ImageFilter, ImageOps

import fast_layout
import statement_grid


def _bands(image):
    histogram = image.histogram()
    pixels = image.width * image.height
    # A textured, colored scan needs a lower cutoff than a white screenshot.
    background = next(v for v in range(256) if sum(histogram[:v+1]) * 2 >= pixels)
    if background < 145:
        return None
    threshold = min(137, round(background*.51)) if background >= 205 else round(background*.43)
    mask = image.point(lambda v: 255 if v < threshold else 0)
    width = image.width

    def counts():
        raw = mask.tobytes()
        return [raw.count(255,i,i+width) for i in range(0,len(raw),width)]

    # Long rules, even slightly skewed ones, must not act like entire rows.
    for y,count in enumerate(counts()):
        if count > .5*width:
            mask.paste(0,(0,y,width,y+1))
    mask = fast_layout._without_rules(mask)
    ranges = fast_layout._runs([n > .008*width for n in counts()],gap=2)
    ranges = [(a,b) for a,b in ranges if b-a >= 3]
    if not 5 <= len(ranges) <= 160:
        return None
    height = median(b-a for a,b in ranges)
    if not 7 <= height <= 75:
        return None
    bands = []
    for top,bottom in ranges:
        h = bottom-top
        if not .50*height <= h <= 1.9*height:
            continue
        # Require vertical support, ignoring the dotted leaders between a
        # description and its amount. Keep the full source crop for reading.
        strip = mask.crop((0,top,width,bottom)).transpose(Image.Transpose.TRANSPOSE).tobytes()
        bits = [strip.count(255,x,x+h) >= max(3,h*.16) for x in range(0,len(strip),h)]
        runs = fast_layout._runs(bits, gap=max(6,round(height*.75)))
        spans = [(a,b) for a,b in runs if b-a >= height*.28]
        if spans and max(b-a for a,b in spans) < width*.73:
            bands.append((top,bottom,spans))
    return bands, height, threshold


def _anchors(bands, height, width):
    # A genuine amount column usually ends in the same place despite some
    # variation for parentheses, commas, and the occasional symbol.
    ends = sorted(b for _,_,spans in bands for a,b in spans
                  if b > .35*width and height*.6 <= b-a <= width*.28)
    groups = []
    for x in ends:
        if not groups or x-groups[-1][0] > height*.90:
            groups.append([])
        groups[-1].append(x)
    anchors = [round(median(g)) for g in groups if len(g) >= max(4,len(bands)*.38)]
    if not 2 <= len(anchors) <= 8 or anchors[-1] < .75*width:
        return None
    strides = [b-a for a,b in zip(anchors,anchors[1:])]
    pitch = median(strides)
    if pitch < 4*height or any(abs(d-pitch) > pitch*.18 for d in strides):
        return None
    aligned = sum(all(any(abs(b-x) <= height*.75 for a,b in spans) for x in anchors)
                  for _,_,spans in bands)
    if aligned < max(4,len(bands)*.38):
        return None
    return anchors, pitch


def _restore_left_edge(image, floor, cut, top, bottom, height):
    """Keep a thin stroke lost to the minimum span width, e.g. the 1 in 1,234."""
    # Only reclaim previously discarded padding inside this column. Require
    # whitespace before the glyph and substantial ink just outside the cut.
    left = max(floor, cut - round(height))
    if cut - left < .6 * height:
        return cut
    strip = image.crop((left, top, cut, bottom)).point(lambda p: int(p < 140))
    raw = strip.transpose(Image.Transpose.TRANSPOSE).tobytes()
    h = bottom - top
    border = max(1, round(.2 * height))
    if raw[:border*h].count(1) > .12 * height:
        return cut
    for offset in range(h, min(len(raw), round(.35 * height) * h) + 1, h):
        if raw[len(raw)-offset:len(raw)-offset+h].count(1) >= .45 * height:
            return left
    return cut


def _boxes(image, bands, height, anchors, pitch):
    # Leave room after the final digit for a closing parenthesis. Preserve
    # detached currency marks at the left of each amount, not in a new column.
    gap = round(max(.85*height,.10*pitch))
    edges = [0,round(anchors[0]-pitch)+gap] + [x+gap for x in anchors[:-1]] + [image.width]
    if edges[1] < .25*image.width:
        return []
    grid = []
    for top,bottom,spans in bands:
        cuts = edges[:]
        # A wrapped description can extend into the nominal amount region
        # on a line containing no amounts. Keep it on the left.
        for left,right in spans:
            if left < cuts[1] < right and right < anchors[0]-.38*pitch:
                cuts[1] = min(cuts[2]-5,round(right+height*.4))
        y0,y1 = max(0,top-4), min(image.height,bottom+4)
        if (len(spans) == 1 and any(spans[0][0] < x < spans[0][1] for x in cuts[2:-1])):
            # Keep a spanning caption as a single crop. Its other cells
            # must stay blank, not become fragments of the caption.
            grid.append([[0,y0,image.width,y1]]+[None]*len(anchors))
            continue
        row = []
        for c,(a,b) in enumerate(zip(cuts,cuts[1:])):
            if c:
                inside = [(l,r) for l,r in spans if a <= (l+r)/2 < b]
                if inside:
                    # Only trim blank leader padding. Tiny punctuation and
                    # signs can be below the projection threshold.
                    pad = .35 if inside[0][1]-inside[0][0] < height*.65 else .7
                    cut = max(a,round(inside[0][0]-height*pad))
                    a = _restore_left_edge(image, a, cut, top, bottom, height)
            row.append([a,y0,b,y1])
        grid.append(row)
    return grid


def _damaged(existing, grid, bands):
    width = len(grid[0])
    if not existing:
        return True
    cells = existing[0]["cells"]
    current = len(cells[0])
    if current < width:
        return True
    if current > width:
        # Phantom columns contain only a year heading or detached currency
        # symbol. Never drop a populated data column to force the fit.
        active = sum(sum(bool(row[c].strip(" $£€¥")) for row in cells) >= 2
                     for c in range(1,current))
        return active <= width-1
    # Matching width alone is not proof of a complete table. Count rows
    # with separate ink in every amount region, including an unlabelled sum.
    full = sum(all(box and any(box[0] <= (l+r)/2 < box[2] for l,r in spans)
                   for box in row[1:]) for row,(_,_,spans) in zip(grid,bands))
    known = sum(any(any(ch.isdigit() for ch in v) for v in row[1:]) for row in cells)
    return len(grid) > len(cells) and full > known


def printed_crop(image, box):
    """Widen narrow printed glyphs without clipping tiny signs or terminal digits."""
    cell = ImageOps.expand(image.crop(tuple(box)), border=5, fill=255)
    scale = min(3, 2100 / (1.5*cell.width), 2100 / cell.height,
                (1200000 / (1.5*cell.width*cell.height)) ** .5)
    return cell.resize((max(1,round(cell.width*1.5*scale)), max(1,round(cell.height*scale))),
                       Image.Resampling.LANCZOS)


_PERIOD = re.compile(r"(?:19|20)[0-9]{2}")
_FIGURE = re.compile(r"[$€£¥]? *(?:[-+−]?[0-9][0-9,.]*|\([0-9][0-9,.]*\)) *(?:%|[$€£¥])?")


def _split_annual_grid(image, table, lines):
    """Repartition whole printed lines when a year shares a column with a label or another year."""
    cells, boxes = table["cells"], table.get("boxes")
    if (not boxes or len(boxes) != len(cells) or not 4 <= len(cells) <= 100
            or len(lines) > 600 or not 2 <= len(cells[0]) <= 8):
        return
    header = cells[0]
    if (not _PERIOD.fullmatch(header[0])
            and not any(len(_PERIOD.findall(field)) > 1 for field in header)):
        return
    # Trust the original row boundaries only when each row has one extent
    # and the complete transcript agrees, including punctuation and signs.
    if any(not s or len(s) > 512 for s, _, _ in lines):
        return
    grid, bounds = [], []
    full = 0
    used = 0
    for i, (row, crops) in enumerate(zip(cells, boxes)):
        spans = {(b[1], b[3]) for b in crops if b}
        if len(spans) != 1:
            return
        top, bottom = spans.pop()
        if not 0 <= top < bottom <= image.height or (i and top < bounds[-1][0][3]):
            return
        parts = sorted((x, s) for s, x, y in lines if top <= y < bottom)
        used += len(parts)
        if (not parts or not all(0 <= x < image.width for x, _ in parts)
                or " ".join(s for _, s in parts) != " ".join(s for s in row if s)):
            return
        if i == 0:
            years = [(x,int(s)) for x,s in parts if _PERIOD.fullmatch(s)]
            if not 2 <= len(years) <= 6:
                return
            steps = {b-a for (_,a),(_,b) in zip(years,years[1:])}
            gaps = [b-a for (a,_),(b,_) in zip(years,years[1:])]
            pitch = median(gaps)
            if steps not in ({1},{-1}) or pitch < 30 or any(abs(g-pitch)>.1*pitch for g in gaps):
                return
            cuts = [round(x - pitch/2) for x,_ in years]
            if cuts[0] < .2*image.width or abs(years[-1][0]+pitch/2-image.width)>.25*pitch:
                return
            edges = [0]+cuts+[image.width]
        fields = [" ".join(s for x,s in parts if a <= x < b) for a,b in zip(edges,edges[1:])]
        if i == 0:
            if fields[1:] != [str(y) for _,y in years]:
                return
        elif any(fields[1:]):
            # An isolated minus just left of a cut could belong to the
            # first amount. Never move it into the label or lose its sign.
            if (fields[0].rstrip().endswith(statement_grid.LOOSE_MARKS)
                    or not all(_FIGURE.fullmatch(s) for s in fields[1:])):
                return
            full += 1
        grid.append(fields)
        bounds.append([[l,top,r,bottom] for l,r in zip(edges,edges[1:])])
    if (used != len(lines) or full < 3 or grid == cells
            or not any(row[1] and any(c.isalpha() for c in row[0]) for row in grid[1:])):
        return
    return [{"cells":grid,"boxes":bounds,"recovered":True,"estimated":True,
             "layoutWarning":True,"fallback":False,"_statement":True}]


def separate_periods(table, lines):
    """Repair a native column containing two years and their merged amounts."""
    cells, boxes = table["cells"], table.get("boxes")
    if (not boxes or len(cells) != len(boxes) or not 4 <= len(cells) <= 150
            or len(cells[0]) < 2 or len(cells) * len(cells[0]) > 500):
        return
    years = cells[0][-1].split()
    if (len(years) != 2 or not all(re.fullmatch(r"(?:19|20)[0-9]{2}", y) for y in years)
            or abs(int(years[0]) - int(years[1])) != 1):
        return
    paired, grid, bounds = 0, [], []
    for index, (row, crops) in enumerate(zip(cells, boxes)):
        if not crops or len(crops) != len(row) or not crops[-1]:
            return
        left, top, right, bottom = crops[-1]
        parts = sorted((x, text) for text, x, y in lines if left <= x < right and top <= y < bottom)
        if index == 0:
            if [text for _, text in parts] != years:
                return
            a,b = [x for x,_ in parts]
            if b - a < .4 * (right - left):
                return
            split = (a + b) // 2
        if (min(split-left, right-split) < 15 or len(parts) > 2
                or " ".join(text for _,text in parts) != row[-1]):
            return
        amounts = ["", ""]
        for center,text in parts:
            side = int(center >= split)
            if (amounts[side] or abs(center - (a,b)[side]) > .32 * (b-a)
                    or not re.fullmatch(r"[$€£(+-]*[ ]*[0-9][0-9.,]*[)]?",text)):
                return
            amounts[side] = text
        paired += int(index > 0 and len(parts) == 2)
        grid.append(row[:-1] + amounts)
        bounds.append(crops[:-1] + [[left,top,split,bottom], [split,top,right,bottom]])
    if paired >= 3:
        return [{"cells":grid, "boxes":bounds, "recovered":True, "layoutWarning":True,
                 "estimated":True, "fallback":False}]


def _quantity_cut(image, box, *, tall=False):
    """Locate a visible gutter after an isolated single digit."""
    x,y,end,bottom = box
    h = bottom-y
    if not 10 <= h <= 160 or end-x < 2*h:
        return None
    # A thin 1 may only be wide enough to identify near its top.
    margin = h//10 if tall else h//5
    strip = image.crop((x,y+margin,x+2*h,bottom-margin))
    strip = ImageOps.autocontrast(strip, cutoff=2).transpose(Image.Transpose.TRANSPOSE)
    ink = strip.point(lambda v: 255 if v < 128 else 0).tobytes()
    width = strip.width
    runs = fast_layout._runs([ink.count(255,i,i+width) >= max(2,.07*h)
                              for i in range(0,len(ink),width)], gap=max(1,round(.12*h)))
    if len(runs) < 2:
        return None
    (start,right),(left,_) = runs[:2]
    if start <= .35*h and .06*h <= right-start <= .8*h and left-right >= .22*h:
        # A narrow opaque mark can be smaller than the normal censor-bar
        # detector. Check the digit itself, without its surrounding whitespace.
        digit = image.crop((x+start,y,x+right,bottom)).point(lambda v: 255 if v < 35 else 0)
        bounds = digit.getbbox()
        if bounds and right-start >= 4 and bounds[3]-bounds[1] > .6*h:
            block = digit.crop(bounds)
            if block.histogram()[255] >= .92*block.width*block.height:
                return None
        return x+(right+left)//2
    return None


def _line_box(image, box, line):
    """Clamp only a one-pixel rounding excess with a matching text midpoint."""
    l,t,r,b = box
    _,x,y = line
    # Swift truncates both edges and independently rounds the midpoint.
    if (r <= image.width+1 and b <= image.height+1
            and abs((l+r)/2-x) <= 1.5 and abs((t+b)/2-y) <= 1.5):
        return [l,t,min(r,image.width),min(b,image.height)]
    return None


def item_columns(image, request, tables):
    """Separate quantities fused to descriptions in a headerless list of items.

    Require agreement on every printed token between the native table and
    line boxes. Never infer a missing quantity or change a price.
    """
    lines, rects = request.get("lines",[]), request.get("lineRects",[])
    if (len(tables) != 1 or request.get("factor",1) != 1 or len(lines) != len(rects)
            or any(tables[0].get(k) for k in ("estimated","recovered","fallback","redacted"))):
        return None
    native = tables[0]["cells"]
    if (not 3 <= len(native) <= 80 or len(lines) != 2*len(native)
            or image.mode != "L" or image.width*image.height > 4_000_000):
        return None
    cells, boxes, cuts = [], [], []
    missing = None
    for i,row in enumerate(native):
        if len(row) != 2 and not (len(row) == 3 and not row[0]):
            return None
        (name,_,y),(price,_,py) = lines[2*i:2*i+2]
        qty,_,label = name.partition(" ")
        if name[:1].isalpha() and missing is None:
            # One quantity can be absent. Preserve the label and leave its count blank.
            qty, label, missing = "", name, i
        elif len(qty) != 1 or qty not in "123456789":
            return None
        if (not label.lstrip("([")[:1].isalpha()
                or not re.fullmatch(r"[$€£]? ?[1-9][0-9]{0,5}(?:[.,] ?[0-9]{2,3}){1,2}",price)
                or " ".join(filter(None,row)) != name+" "+price):
            return None
        item, amount = [_line_box(image, rects[j], lines[j]) for j in (2*i, 2*i+1)]
        if not item or not amount:
            return None
        x,top,right,bottom = item
        h = bottom-top
        if (not 0 <= x < right < amount[0] < amount[2] <= image.width
                or not 0 <= top < y < bottom <= image.height
                or not 0 <= amount[1] < py < amount[3] <= image.height
                or not .5*h <= amount[3]-amount[1] <= 2*h
                or abs(y-py) > .5*h or right+h*.5 > amount[0]
                or (i and y-lines[2*i-2][2] < .6*h)):
            return None
        cells.append([qty,label,price])
        if not qty:
            boxes.append([None,item,amount])
            continue
        cut = _quantity_cut(image,item)
        if cut:
            cuts.append(cut)
        elif qty == "1":
            cut = _quantity_cut(image,item,tall=True)
        if not cut:
            return None
        boxes.append([[x,top,cut,bottom],[cut,top,right,bottom],amount])
    if (len(cuts) < 3 or len({c[0] for c in cells}) == len(cells)
            or len({c[1] for c in cells}) < 2 or len({c[2].replace(" ", "") for c in cells}) < 2):
        return None
    height = median(row[1][3]-row[1][1] for row in boxes)
    if missing is not None and abs(boxes[missing][1][0]-median(cuts)) > .5*height:
        return None
    for col,edge in ((0,0),(0,2),(2,2)):
        anchors = [row[col][edge] for row in boxes if row[col]]
        if max(anchors)-min(anchors) > height:
            return None
    if fast_layout.solid_bar(image):
        return None
    return statement_grid.reviewed_grid(image, request, tables[0], cells, boxes)


def recover(image, request):
    """Return replacement grids only for a single demonstrably damaged layout."""
    existing = request.get("tables",[])
    lines = request.get("lines",[])
    if (image.mode != "L" or not 250 <= image.width <= 4096 or not 60 <= image.height <= 4096
            or image.width*image.height > 4_000_000 or len(existing)>1 or len(lines)>2000
            or request.get("factor",1) != 1):
        return None
    if existing and not existing[0].get("estimated") and lines:
        periods = _split_annual_grid(image, existing[0], lines)
        if not periods and image.height >= 100:
            periods = separate_periods(existing[0], lines)
        if periods:
            # A split could otherwise hide part of a masked cell from the crop reader.
            for table in existing + periods:
                if any(fast_layout.redacted(image, box) for row in table["boxes"] for box in row):
                    return None
            return periods
    if image.height < 100:
        return None
    # Limit CPU spent probing geometry. The reader separately enforces a
    # wall-clock deadline, including any delays from simultaneous scans.
    start = time.process_time()
    detected = _bands(image)
    if not detected:
        return None
    bands,height,threshold = detected
    layout = _anchors(bands,height,image.width)
    if not layout or time.process_time()-start > .25:
        return None
    bounds = _boxes(image,bands,height,*layout)
    if not bounds or len(bounds)*len(bounds[0]) > 500:
        return None
    if existing and lines:
        statement = statement_grid.rebuild(image,existing[0],lines,bands,height,*layout,bounds)
        if statement:
            if threshold < 100:
                statement["_textured"] = True
                statement["_image"] = image.filter(ImageFilter.GaussianBlur(.5)).point(
                    lambda p: max(0,min(255,round((p-threshold*.9)*255/(threshold*1.1)))))
            return [statement]
    # A line-only estimate has no crop boxes. If the measured amount edges
    # independently agree with its row count and width, keep that geometry
    # when the ordinary splitter would merge a column or drop lines.
    estimate = existing[0]["cells"] if existing and existing[0].get("estimated") else []
    matches = (len(estimate) == len(bounds) and len(estimate[0]) >= len(bounds[0]))
    damaged = _damaged(existing, bounds, bands)
    if not damaged and not (matches and len(estimate[0]) == len(bounds[0])):
        return None
    # The ordinary splitter may already have separated two stacked tables
    # or located every amount under a spanning caption. Never sacrifice that
    # layout merely because Vision merged headings or omitted the caption.
    # Compare independent ink columns before combining accounting gutters.
    # A repaired projection cannot itself confirm the same repair.
    prior = fast_layout.detect(image, repair=False)
    if len(prior)>1:
        return None
    if prior and len(prior[0][0]) >= len(bounds[0]):
        # The ordinary splitter can omit a single spanning title.
        missing_rows = (matches and len(prior[0][0]) == len(bounds[0])
                        and len(prior[0]) + 1 < len(bounds))
        if not existing or (estimate and not missing_rows):
            return None
        if len(prior[0][0]) > len(bounds[0]) and len(prior[0][0]) == len(existing[0]["cells"][0]):
            return None
    if time.process_time()-start > .40:
        return None
    cells = []
    for row in bounds:
        values = []
        for box in row:
            if box is None:
                values.append("")
                continue
            a,top,b,bottom = box
            parts = sorted((x,t) for t,x,y in lines if a <= x < b and top <= y < bottom)
            values.append(" ".join(text for x,text in parts))
        cells.append(values)
    # Keep dark text and antialiasing while suppressing paper texture. Never
    # replace the original image used for redaction checks or presentation.
    textured = threshold < 100
    if textured:
        # Reduce the fine dot pattern in halftone printing before stretching
        # contrast. OCR still gets the complete area including edge marks.
        image = image.filter(ImageFilter.GaussianBlur(.5))
        black,white = round(threshold*.9),threshold*2
    else:
        black,white = 0,round(threshold*1.52)
    clean = image.point(lambda v: max(0,min(255,round((v-black)*255/(white-black)))))
    return [{"boxes":bounds,"cells":cells,"fallback":not lines,"estimated":True,
             "recovered":True,"layoutWarning":True,"_image":clean,"_textured":textured}]


_YEAR = re.compile(r"(?:19|20)[0-9]{2}")


def _split_dates(row, bounds, lines):
    """Two tightly stacked lines in one crop can put a year before its date."""
    if row[0] or any(not b for b in bounds):
        return
    dates, years = [], []
    for existing,(left,top,right,bottom) in zip(row[1:], bounds[1:]):
        pair = sorted((y,s) for s,x,y in lines if left <= x < right and top <= y < bottom)
        if (len(pair) != 2 or not statement_grid.MONTH_DAY.fullmatch(pair[0][1])
                or not _YEAR.fullmatch(pair[1][1])):
            return
        date, year = pair[0][1], pair[1][1]
        if existing not in (date + " " + year, year + " " + date):
            return
        dates.append(pair[0])
        years.append(pair[1])
    split = (max(y for y,_ in dates) + min(y for y,_ in years)) // 2
    if (any(abs(y-split) < 5 for y,_ in dates+years)
            or max(y for y,_ in dates) >= min(y for y,_ in years)
            or any(not (a+9 <= split <= b-9) for _,a,_,b in bounds)):
        return
    # Keep the two full readings, not a guessed year or a generated date.
    return ([[""]+[s for _,s in values] for values in (dates, years)],
            [[[x,a,r,split] for x,a,r,_ in bounds], [[x,split,r,b] for x,_,r,b in bounds]])


def _caption_boxes(image, top, bottom, x, y, columns):
    """Locate a single line of ink without slicing it at unrelated amount boundaries."""
    if bottom-top < 6 or bottom-top > 256:
        return
    if fast_layout.redacted(image,[0,top,image.width,bottom]):
        return
    _, mask = fast_layout._text_mask(image.crop((0,top,image.width,bottom)))
    # Ignore isolated horizontal rules outside the caption.
    runs = [(a,b) for a,b in fast_layout._runs(mask.getprojection()[1], gap=2) if b-a > 2]
    if len(runs) != 1:
        return
    a,b = runs[0]
    if b-a < 5 or (y is not None and not a <= y-top < b):
        return
    band = mask.crop((0,a,mask.width,b))
    left,_,right,_ = band.getbbox()
    if (right-left < 2*(b-a) or (x is not None and abs((left+right)/2-x) > max(b-a,.12*(right-left)))
            or (x is None and (left < .35*image.width or right-left < 4*(b-a)))
            or len(fast_layout._runs(band.getprojection()[0], gap=b-a)) != 1):
        return
    # Keep a crop of actual blank paper for each remaining position. If the
    # margin is too small to verify, a missing crop still forces review.
    edge = min(image.width,right+4)
    edges = [0] + [edge + i*(image.width-edge)//(columns-1) for i in range(columns)]
    return [[l,max(top,top+a-3),r,min(bottom,top+b+3)] if r-l >= 6 else None
            for l,r in zip(edges,edges[1:])]


def restore_headings(image, request, recovered):
    """Restore omitted captions near a year row in the first reconstructed block."""
    table = recovered[0]
    if table.get("_statement"):
        return
    cells, boxes = table["cells"],table["boxes"]
    lines = request.get("lines", [])
    if (len(lines)>2000 or not 3 <= len(cells[0]) <= 10
            or len(cells) < 3 or len(cells)*len(cells[0]) > 500
            or any(not any(row) for row in boxes[:3])
            or sum(len(t["cells"])*len(t["cells"][0]) for t in recovered) + 3*len(cells[0]) > 30000):
        return
    if not lines:
        # After a Vision timeout the ink splitter may have skipped a spanning
        # first line. Give it to the remaining reader, still in fallback mode.
        if table.get("fallback") and boxes[0][0]:
            crops = _caption_boxes(image,0,boxes[0][0][1],None,None,len(cells[0]))
            if crops:
                boxes.insert(0,crops)
                cells.insert(0,[""]*len(crops))
                # Keep the original header crop separate from body amounts.
                table["_captionRows"] = 1
        return
    factor = request.get("factor",1)
    if factor > 1:
        lines = [(s,round(x/factor),round(y/factor)) for s,x,y in lines]
    split = _split_dates(cells[0], boxes[0], lines)
    if split and not any(fast_layout.redacted(image,box) for box in boxes[0]):
        cells[:1], boxes[:1] = split
    year = next((r for r,row in enumerate(cells[:2])
                 if all(_YEAR.fullmatch(v) for v in row[1:])),None)
    if year is None:
        return
    original_count = len(cells)
    # A period heading may span the numeric columns above the years, or
    # a centered section title may lie between the years and the first row.
    for index in (year+1,0):
        top = 0 if index == 0 else max(b[3] for b in boxes[index-1] if b)
        bottom = min(b[1] for b in boxes[index] if b)
        replace = index == 0 and year == 1 and sum(bool(v) for v in cells[0]) == 1
        if replace:
            if any(fast_layout.redacted(image,box) for box in boxes[0]):
                continue
            bottom = min(b[1] for b in boxes[1] if b)
        candidates = [(s,x,y) for s,x,y in lines if top <= y < bottom]
        if len(candidates) != 1:
            continue
        text,x,y = candidates[0]
        if (not re.fullmatch(r"[^\W\d_][\w .,:'’-]{2,79}",text) or re.search(r"\d{3}",text)
                or (replace and text not in cells[0])):
            continue
        crops = _caption_boxes(image,top,bottom,x,y,len(cells[0]))
        if crops:
            boxes[index:index+int(replace)] = [crops]
            cells[index:index+int(replace)] = [[text]+[""]*(len(crops)-1)]
    if (table.get("layoutWarning") and len(recovered) == 1 and not split
            and original_count == len(cells) and _confirmed_grid(request,table,year,lines)):
        table["layoutWarning"] = False


def _confirmed_grid(request, table, year, lines):
    """Require the ink grid, transcript lines and original grid to agree exactly.

    This only removes a geometry warning. Every cell must still pass the
    independent crop reader, number conversion and all normal review gates.
    """
    original = request.get("tables", [])
    cells, boxes = table["cells"], table["boxes"]
    if len(original) != 1 or table.get("fallback") or len(cells) < year+5:
        return False
    prior = original[0]["cells"]
    if (len(prior) != len(cells) or len(prior[0]) > 20
            or any(len(row) != len(prior[0]) for row in prior)):
        return False
    # The native reader sometimes models padding as a column. It must be
    # entirely empty, even on rows with currency signs or isolated titles.
    keep = [i for i in range(len(prior[0])) if any(row[i] for row in prior[year:])]
    if len(keep) != len(cells[0]) or keep[0] != 0:
        return False
    if year and ([t for t in prior[0] if t] != [cells[0][0]] or any(cells[0][1:])):
        return False
    periods = [int(v) for v in cells[year][1:]]
    step = periods[1]-periods[0]
    if abs(step) != 1 or any(b-a != step for a,b in zip(periods,periods[1:])):
        return False
    full = 0
    for old,new in zip(prior[year:],cells[year:]):
        if [old[i] for i in keep] != new:
            return False
        if any(new[1:]):
            if not all(re.fullmatch(r"(\()?[$€£¥]? ?[−+-]?[0-9]+(?:[,.][0-9]+)*(?(1)\))%?",s)
                       for s in new[1:]):
                return False
            full += 1
    if full < 5 or len(lines) != sum(bool(s) for row in cells for s in row):
        return False
    # Every line must have exactly one destination. Nonempty cells with
    # multiple fragments (including loose signs) cannot be auto-confirmed.
    used = set()
    for row,bounds in zip(cells,boxes):
        for text,box in zip(row,bounds):
            if not box:
                return False
            x,a,r,b = box
            matches = [i for i,(_,u,v) in enumerate(lines) if x <= u < r and a <= v < b]
            if len(matches) != int(bool(text)):
                return False
            if text:
                i = matches[0]
                if i in used or text != lines[i][0]:
                    return False
                used.add(i)
    return len(used) == len(lines)


def read_header(api, image, parts, recognize, prepare):
    """Read a stacked heading from bounded, independently checked line crops."""
    if (not isinstance(parts,list) or len(parts) != 2
            or any(not isinstance(b,list) or len(b) != 4 or any(type(v) is not int for v in b)
                   for b in parts)):
        return None,0
    if (parts[0][::2] != parts[1][::2] or parts[0][3] > parts[1][1]+2
            or parts[1][3]-parts[0][1] > 300):
        return None,0
    for left,top,right,bottom in parts:
        if (not 0 <= left < right <= image.width or not 0 <= top < bottom <= image.height
                or not 5 <= right-left <= 1024 or not 5 <= bottom-top <= 150
                or fast_layout.redacted(image,[left,top,right,bottom])):
            return None,0
    # Vertical clipping can turn the comma after a day into a period.
    # Use the complete ink mask above and the tighter digit crop below.
    upper = recognize(api, fast_layout.clean_crop(image,parts[0]))
    lower = recognize(api, prepare(image,parts[1]))
    if not upper[0] or not lower[0]:
        return None,0
    return upper[0] + " " + lower[0], min(upper[1],lower[1])


def prefer_header(decision, first, second):
    """Use a full observed date only when no earlier day or year contradicts it."""
    if not first or not second or first == second:
        return
    month_day,_,year = second.rpartition(" ")
    if not _YEAR.fullmatch(year) or not statement_grid.MONTH_DAY.fullmatch(month_day):
        return
    # Permit damage within the month word, not a different date, a note
    # marker, an account code, or an ambiguous printed numeric value.
    original = re.fullmatch(r"([A-Za-z]{3}[A-Za-z0-9]*) +([0-9]{1,2})[.,]?(?: +([0-9]{4}))?",first)
    if not original or original[1][:3].casefold() != month_day[:3].casefold():
        return
    if original[2] != month_day.split()[-1].rstrip(".,") or (original[3] and original[3] != year):
        return
    decision.update(value=second, uncertain=True,
                    reason="The two header lines show a complete date. Check the reporting period.")


def _title_groups(bands):
    """Distinguish complete captions from wraps of a single title."""
    groups = []
    for band in bands:
        if len(band) != 1:
            return
        text, x, y = band[0]
        if not (any(ch.isalpha() for ch in text) or re.fullmatch(r"\([$£€]?0+\)", text)):
            return
        if groups:
            previous = groups[-1][-1][0]
            if (previous.count("(") > previous.count(")") or re.search(r"\b(?:of|and|the|ended)$", previous, re.I)
                    or re.match(r"^(?:and|or|in|of) ", text, re.I)):
                groups[-1].append((text, x, y))
                continue
        groups.append([(text, x, y)])
    return groups


def _heading_label(row, crops, band):
    """Match the value columns to printed marks before splitting any label."""
    values = [(s, box) for s, box in zip(row[1:], crops[1:]) if s]
    if not values or len(band) not in (len(values), len(values)+1):
        return
    for (s, box), (word, x, y) in zip(values, band[-len(values):]):
        if not box or word != s or not (box[0] <= x < box[2] and box[1] <= y < box[3]):
            return
    if len(band) == len(values):
        return ""
    label, x, y = band[0]
    box = crops[0]
    if box and box[0] <= x < box[2] and box[1] <= y < box[3]:
        return label


def _detached_scale(bands, year, source, old, bounds, index):
    """A missing unit must have its own native row and a clear gap in the draft."""
    after = year+1
    if (after >= len(source) or after >= len(bands) or len(bands[after]) != 1
            or source[year] != [s for s, _, _ in bands[year]] or index+1 >= len(bounds)):
        return
    text, x, y = bands[after][0]
    count = len(old[index])-1
    anchors = bands[year][-count:]
    if (source[after] != [text] or not re.fullmatch(r"\([^()\d]+\)", text)
            or not statement_grid._SCALE.search(text)
            or any(statement_grid._SCALE.search(s) for row in old for s in row)
            or any(statement_grid._SCALE.search(s) for band in bands[:year+1] for s, _, _ in band)
            or not anchors[0][1] < x < anchors[-1][1]):
        return
    top = max(box[3] for box in bounds[index] if box)
    bottom = min((box[1] for box in bounds[index+1] if box), default=0)
    if top <= y < bottom and abs(x-(anchors[0][1]+anchors[-1][1])/2) < bottom-top:
        return text, top, bottom


def _leading_captions(request, old, bounds, index, bands, actual, height):
    """Match the draft calendar at index to the printed calendar at actual."""
    years = old[index][1:]
    calendar_label = _heading_label(old[index], bounds[index], bands[actual])
    if calendar_label is None:
        return
    native = request.get("tables", [])
    if len(native) > 1:
        return
    source = [[s for s in row if s] for row in native[0]["cells"][:actual+2]] if native else []
    scale = _detached_scale(bands, actual, source, old, bounds, index)
    if actual == index and not scale:
        return

    # Repeated period groups need their own aligned subheadings.
    groups = [i for i, s in enumerate(years) if s == years[0]]
    span = len(years) // len(groups)
    periods = years[:span]
    if (periods * len(groups) != years
            or {int(b[:4])-int(a[:4]) for a, b in zip(periods, periods[1:])} not in ({1}, {-1})):
        return
    # Keep a verified row of column headings intact, including any
    # headings spanning separate groups of the same annual periods.
    first, heading, label = index, actual, calendar_label
    if index and len(bands[actual-1]) > 1 and any(old[index-1][1:]):
        if (calendar_label != old[index][0]
                or any(s and not any(ch.isalpha() for ch in s) for s in old[index-1][1:])):
            return
        first, heading = index-1, actual-1
        label = _heading_label(old[first], bounds[first], bands[heading])
    if len(groups) > 1:
        labels = {j: s for j, s in enumerate(old[first][1:]) if s}
        if first == index or list(labels) != groups or len(set(labels.values())) != len(groups):
            return
    if label is None or not old[first][0].endswith(label):
        return
    titles = _title_groups(bands[:heading])
    if titles is None or len(titles) < first or (len(titles) == first and not scale):
        return

    # Preserve the old wording. A caption tucked into the label column
    # can only be detached at a verified line break.
    prefix = old[first][0].removesuffix(label).strip()
    existing = " ".join(text for row in old[:first] for text in row if text)
    printed = " ".join(text for group in titles for text, _, _ in group)
    prior = " ".join((existing+" "+prefix).split())
    if ((prefix+" "+label).split() != old[first][0].split()
            or prior and f" {prior} " not in " " + " ".join(printed.split()) + " "):
        return
    edge = min(box[1] for box in bounds[first] if box)
    if prefix:
        if not titles or prefix != titles[-1][-1][0]:
            return
        _, x, y = titles[-1][-1]
        box = bounds[first][0]
        if not box or not (box[0] <= x < box[2] and box[1] <= y < box[3]):
            return
        below = min(v for _, _, v in bands[heading])
        if below-y < height:
            # Close lines can also be one staggered heading. Require
            # an isolated unit and an independently matching native grid.
            if (not any(statement_grid._schedule_unit(s) for s in (prefix, label))
                    or source[:actual+1] != [[s for s, _, _ in band] for band in bands[:actual+1]]):
                return
        edge = (y+below)//2
    elif titles and titles[-1][-1][0] not in existing:
        _, x, y = titles[-1][-1]
        # Compare nearby columns so a sloping scan cannot close the gap.
        if min(bands[heading], key=lambda mark: abs(mark[1]-x))[2] - y < height:
            return
    return first, label, titles, edge, scale


def _clear_section(image, right, top, bottom, height, above):
    """Only allow narrow vertical rules that continue well beyond the heading."""
    strip = image.crop((right, top, image.width, bottom)).point(lambda p: int(p < 140))
    # Exclude only the printed marks above this heading. A short dash
    # at the same height in another column still blocks the split.
    for _, _, _, (l, t, r, b) in above:
        strip.paste(0, (l-right, t-top, r-right, b-top))
    for l, r in fast_layout._runs(strip.getprojection()[0]):
        if r-l > .2*height:
            return False
        rule = image.crop((right+l, max(0, top-int(height)), right+r, min(image.height, bottom+int(height))))
        if rule.height < 2*height or not all(rule.point(lambda p: int(p < 140)).getprojection()[1]):
            return False
    return True


def _reconcile_sections(image, request, table, year, height):
    """Separate an annual section from a row only when two indented items agree."""
    rows, boxes = table["cells"], table["boxes"]
    marks = [(*line, rect) for line, rect in zip(request["lines"], request["lineRects"])]
    periods = rows[year][1:3]
    if (len(request.get("tables", [])) > 1 or any(not any(row) for row in rows)
            or abs(int(periods[0][:4])-int(periods[1][:4])) != 1
            or any([s for s, *_ in statement_grid._marks(box, marks)] != [date]
                   for box, date in zip(boxes[year][1:3], periods))):
        return

    def aligned(i, y):
        """Every populated value must be printed on the item line, signs included."""
        if not any(rows[i][1:]):
            return False
        for value, box in zip(rows[i][1:], boxes[i][1:]):
            hits = sorted(statement_grid._marks(box, marks), key=lambda mark: mark[1])
            if (value != " ".join(s for s, *_ in hits)
                    or value and not _FIGURE.fullmatch(value)
                    or any(abs(v-y) > .5*height for _, _, v, _ in hits)):
                return False
        return True

    def item(i):
        if i < len(rows):
            parts = statement_grid._marks(boxes[i][0], marks)
            if len(parts) == 1 and parts[0][0] == rows[i][0]:
                return parts[0]

    candidate = None
    for i in range(year, len(rows)-1):
        row, box = rows[i], boxes[i][0]
        if not box or not row[0][:1].isupper():
            continue
        parts = statement_grid._marks(box, marks)
        if not 1 <= len(parts) <= 2 or " ".join(s for s, *_ in parts) != row[0]:
            continue
        title, _, y, a = parts[0]
        left, top, right, bottom = box
        if (right >= image.width or a[2]+height > right or title.endswith(("-", ",", "/"))
                or any(c and c[0] < right for c in boxes[i][1:])):
            continue
        # A heading may be above the first item, or below the preceding
        # row's values. A detached unit belongs to neither amount line.
        merged = len(parts) == 2
        if not any(row[1:]) and not (merged and title.isupper() and statement_grid._schedule_unit(parts[1][0])):
            continue
        j = i if merged and any(row[1:]) else i+1
        first = parts[1] if j == i else item(j)
        peer = item(j+1)
        if (not first or not peer or not first[0][:1].isupper() or not peer[0][:1].isupper()
                or first[3][0]-a[0] < .5*height or abs(first[3][0]-peer[3][0]) > .25*height
                or not aligned(j, first[2]) or not aligned(j+1, peer[2])):
            continue
        if merged:
            second = parts[1]
            phrases = _title_groups([[p[:3]] for p in parts])
            # If the two labels wouldn't fit on one line, a normal wrap
            # is plausible unless punctuation separates them.
            if j == i and not title.endswith(":") and a[2]+second[3][2]-second[3][0] > right:
                continue
            if (a[3] > second[3][1] or not phrases or len(phrases) != 2
                    or statement_grid._continuation(title, second[0], True)):
                continue
            cut = (a[3] + second[3][1])//2
            label, text, area = [left, top, right, cut], second[0], [left, cut, right, bottom]
            above = []
        else:
            if not (title.endswith(":") or title.isupper()):
                continue
            above = [m for b in boxes[i][1:] for m in statement_grid._marks(b, marks)]
            if (not above or [m[0] for m in above] != [s for s in row[1:] if s]
                    or y-max(m[2] for m in above) <= .5*height):
                continue
            if i != year and not all(s.startswith("(") and s.endswith(")") and any(c.isalpha() for c in s)
                                     for s, *_ in above):
                continue
            if any(m[3][3] >= y for m in above):
                continue
            label, text, area = box, "", None
        start, stop = max(a[1], top), min(a[3], bottom)
        if (candidate or stop-start < .5*height or not _clear_section(image, right, start, stop, height, above)
                or fast_layout.solid_bar(image)):
            return
        cells, areas = rows[:], boxes[:]
        cells[i] = [text, *row[1:]]
        areas[i] = [area, *boxes[i][1:]]
        insert = i if merged else i+1
        cells.insert(insert, [title]+[""]*(len(row)-1))
        areas.insert(insert, [label]+[None]*(len(row)-1))
        candidate = cells, areas
    if candidate:
        return statement_grid.reviewed_grid(image, request, table, *candidate)


def leading_rows(image, request, tables):
    """Restore captions around intact, independently located year columns."""
    if len(tables) != 1 or request.get("factor", 1) != 1:
        return
    table = tables[0]
    old = table["cells"]
    bounds = table.get("boxes") or []
    lines, rects = request.get("lines", []), request.get("lineRects", [])
    if (table.get("fallback") or table.get("_schedule") or table.get("_headerParts")
            or not 8 <= len(lines) <= 500 or len(rects) != len(lines)
            or not 5 <= len(old) <= 100 or not 3 <= len(old[0]) <= 13 or len(bounds) != len(old)
            or any(len(row) != len(old[0]) or len(row) != len(band) for row, band in zip(old, bounds))):
        return
    index = next((i for i, row in enumerate(old[:6])
                  if all(statement_grid._YEAR.fullmatch(s) for s in row[1:])), None)
    if index is None:  # Annual columns can be followed by e.g. a change column.
        index = next((i for i, row in enumerate(old[:6])
                      if all(statement_grid._YEAR.fullmatch(s) for s in row[1:3])), None)
    if index is None or not all(bounds[index][1:]):
        return
    years = old[index][1:]
    # A hanging continuation below a missing title can make the shift
    # ambiguous. Wait until both breaks can be verified.
    for a, b in zip(old[index+1:], old[index+2:]):
        if (not any(a[1:]) and len(a[0].split()) >= 4 and b[0][:1].islower()
                and any(b[1:]) and not a[0].endswith(":")):
            return
    if any(not (0 <= l <= x < r <= image.width and 0 <= t <= y < b <= image.height)
           for (_, x, y), (l, t, r, b) in zip(lines, rects)):
        return
    height = median(b-t for _, t, _, b in rects)
    bands = statement_grid.printed_rows(lines, rects)
    actual = next((i for i, band in enumerate(bands[:7])
                   if [s for s, x, y in band[-len(years):]] == years), None)
    if actual is None or actual < index:
        return
    header = (all(statement_grid._YEAR.fullmatch(s) for s in years)
              and _leading_captions(request, old, bounds, index, bands, actual, height))
    if not header:
        if actual == index:
            return _reconcile_sections(image, request, table, index, height)
        return
    first, label, titles, edge, scale = header
    if (titles and not 0 < edge <= image.height) or fast_layout.solid_bar(image):
        return
    top = 0
    rows, boxes = [], []
    for i, group in enumerate(titles):
        bottom = edge if i+1 == len(titles) else (group[-1][2]+titles[i+1][0][2])//2
        if bottom <= group[-1][2]:
            return
        col = int(min(x for _, x, y in group) >= bounds[index][1][0])
        row, areas = [""]*len(old[0]), [None]*len(old[0])
        row[col] = " ".join(s for s, _, _ in group)
        areas[col] = [0, top, image.width, bottom]
        rows.append(row)
        boxes.append(areas)
        top = bottom
    # A fused pair of rows or a missed section break makes a uniform
    # shift unsafe. Require two independently positioned amounts near
    # the top of the body before moving it.
    if any(not any(row) for row in old):
        return
    for band in bounds[index+1:index+4]:
        supported = []
        for box in band[1:]:
            if box:
                l, t, r, b = box
                hits = [y for s, x, y in lines if l <= x < r and t <= y < b and re.search(r"[0-9]", s)]
                if len(hits) > 1:
                    return
                supported.extend(hits)
        if len(supported) >= 2 and max(supported)-min(supported) < height:
            break
    else:
        return
    n = len(rows)
    if n == first and rows != old[:first]:
        return
    start = n + (index-first) + 1
    rows += [row[:] for row in old[first:]]
    boxes += [[b[:] if b else None for b in band] for band in bounds[first:]]
    if rows[n][0] != label:
        rows[n][0] = label
        for box in boxes[n]:
            if box:
                box[1] = max(box[1], edge)
    if scale:
        text, top, bottom = scale
        rows.insert(start, ["", text]+[""]*(len(years)-1))
        boxes.insert(start, [None, [0, top, image.width, bottom]]+[None]*(len(years)-1))
        start += 1
    statement_grid._split_sections(image, rows, boxes, start, request, leading=True)
    if ": " in rows[start][0]:
        return
    return statement_grid.reviewed_grid(image, request, table, rows, boxes)
