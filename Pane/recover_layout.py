"""Conservative repair of damaged, upright tables using recurring ink edges.

This module supplies geometry for the existing readers. It does not recognize
characters or infer any value. Every repaired table requires review.
"""
import re
from statistics import median
import time

from PIL import Image, ImageFilter, ImageOps

import fast_layout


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


def recover(image, request):
    """Return replacement grids only for a single demonstrably damaged layout."""
    existing = request.get("tables",[])
    lines = request.get("lines",[])
    if (image.mode != "L" or not 250 <= image.width <= 4096 or not 100 <= image.height <= 4096
            or image.width*image.height > 4_000_000 or len(existing)>1 or len(lines)>2000
            or request.get("factor",1) != 1):
        return None
    if existing and not existing[0].get("estimated") and lines:
        periods = separate_periods(existing[0], lines)
        if periods:
            return periods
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
    prior = fast_layout.detect(image)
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
