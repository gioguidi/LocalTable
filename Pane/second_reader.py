"""Read Vision's cell crops with the bundled Tesseract model, in memory only."""
import base64
from io import BytesIO
from itertools import accumulate, islice
import json
import os
from pathlib import Path
import re
import sys
import subprocess
from concurrent.futures import ThreadPoolExecutor
import time

HERE = Path(__file__).resolve().parent
VENDOR = HERE / "ocr-vendor"
sys.path.insert(0, str(HERE))
from choose_reading import choose, record_confirmation
# Runs in a short-lived, isolated Python process. No user site packages or downloads.
sys.path.insert(0, str(VENDOR))
from PIL import Image, ImageOps
import tesserocr
import fast_layout
import recover_layout as geometry
import finance
import visual_style
import third_reader

# Leave time for the service to return partial results on a very large scan.
TIME_BUDGET = 6.4
MAX_EDGE = 4096
SEPARATOR_LIMIT = 12
SEPARATOR_SECONDS = .30


def prepare(image, box):
    """Return a bounded grayscale crop, or None when the bounds can't be trusted."""
    if not isinstance(box, list) or len(box) != 4 or not all(type(n) is int for n in box):
        return None
    x, y, right, bottom = box
    if not (0 <= x < right <= image.width and 0 <= y < bottom <= image.height):
        return None
    if right - x < 5 or bottom - y < 5:
        return None
    # Suppress faint ruling and avoid the two-pixel border around each cell.
    cell = image.crop((x + 2, y + 2, right - 2, bottom - 2))
    if cell.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0)) < 100:
        cell = ImageOps.invert(cell)
    # Faint ink inside a pale cell may be genuine text. Reserve a narrow
    # perimeter for gridlines, which can drift inside the predicted bounds.
    border = min(6, cell.width // 6, cell.height // 6)
    inside = cell.crop((border, border, cell.width - border, cell.height - border))
    low, high = inside.getextrema()
    if cell.getextrema()[0] > 155 and high - low >= 16:
        cell = ImageOps.autocontrast(cell)
    else:
        cell = cell.point(lambda tone: 255 if tone > 155 else tone)
    factor = min(3, MAX_EDGE / max(cell.size), (3000000 / (cell.width * cell.height)) ** .5)
    size = tuple(max(1, round(side * factor)) for side in cell.size)
    if size != cell.size:
        cell = cell.resize(size, Image.Resampling.LANCZOS)
    return ImageOps.expand(cell, border=12, fill=255)


def gray_paper_crop(image, box, threshold=.65):
    """Suppress gray paper texture only on small, already validated cell crops."""
    x,y,right,bottom = box
    if not (8 <= right-x <= 768 and 8 <= bottom-y <= 128):
        return None
    cell = image.crop((x+2,y+2,right-2,bottom-2))
    median = next(i for i,n in enumerate(accumulate(cell.histogram())) if 2*n >= cell.width*cell.height)
    if not 130 <= median <= 215:
        return None
    cutoff = int(median * threshold)
    cell = cell.point(lambda p: 255 if p > cutoff else p)
    cell = cell.resize(tuple(2*d for d in cell.size), Image.Resampling.LANCZOS)
    return ImageOps.expand(cell, border=12, fill=255)


def paper_noise(text, confidence):
    """Low-confidence letter fragments. Never discard a digit, sign or currency."""
    return bool(confidence < 40 and re.fullmatch(r"[A-Za-z ]{5,80}",text)
                and len(text.split()) >= 2 and not finance._units(text))


def recognize(api, image):
    if image is None or image.getextrema()[0] > 200:
        return "", 0
    try:
        api.SetImage(image)
        api.SetSourceResolution(300)
        text = " ".join(api.GetUTF8Text().strip().splitlines()).replace("\t", " ").strip()
        return text, api.MeanTextConf()
    except (RuntimeError, ValueError, UnicodeError):
        return None, 0
    finally:
        api.Clear()


def native_digits(cell):
    """Keep large digits close to print size without losing tight margins."""
    cell.thumbnail((1200, 36), Image.Resampling.LANCZOS)
    return ImageOps.expand(cell, border=6, fill=255)


_INK = [255] * 158 + [0] * 98


def small_print(image, box, *, fallback_view=False):
    """Keep faint comma tails and parentheses in small, upright recovered cells."""
    x,y,right,bottom = box
    if not (12 <= right-x <= 600 and 12 <= bottom-y <= 30):
        return None
    cell = image.crop(tuple(box))
    # Estimate the ink height without counting horizontal rules. Use the
    # mask only for geometry. OCR gets the original antialiased pixels.
    mask = cell.point(_INK)
    pixels = mask.tobytes()
    # Two fallback views share one engine. In the less processed view,
    # estimate scale without discounting strokes inside the two-pixel trim.
    edge = 2 if fallback_view else 4
    for j in (*range(edge), *range(cell.height-edge,cell.height)):
        if pixels.count(255,j*cell.width,(j+1)*cell.width) >= cell.width*.23:
            mask.paste(0,(0,j,cell.width,j+1))
    ink = mask.getbbox()
    if ink is None:
        return None
    left, top, end, foot = ink
    height = foot-top
    if min(left, top, cell.width-end, cell.height-foot) < 2 or not 6 <= height <= 20:
        return None
    cell = cell.crop((2,2,cell.width-2,cell.height-2))
    if not sum(cell.histogram()[160:225]):
        return None
    if not fallback_view:
        cell = ImageOps.autocontrast(cell)
    # Only trim excess blank width. Above and below the dark strokes, a
    # single extra row of light pixels can distinguish a comma from a dot.
    sides = cell.point(_INK).getbbox()
    if sides is None:
        return None
    cell = cell.crop((max(0,sides[0]-2),0,min(cell.width,sides[2]+2),cell.height))
    target = 36
    if fallback_view:
        # Keep short counts closer to native size, enlarge longer groups.
        target = 24 if end-left < 4*height else 42
    scale = min(6, target/height, 1800/cell.width)
    size = tuple(round(side*scale) for side in cell.size)
    return ImageOps.expand(cell.resize(size, Image.Resampling.LANCZOS),8,255)


def short_retry(first, r, c, second, confidence, retry, retry_confidence):
    """Identify a strong tight crop after an unreadable full-width crop."""
    if (not r or not c or not retry or len(first) < 5
            or confidence >= 60 or retry_confidence < 90):
        return False
    text = first[r][c].translate(finance.SIGNS)
    if text:
        # The same number of vertical strokes in both bracketed readings.
        # Never change an observed digit, currency, sign, or annotation.
        if not (re.fullmatch(r"\([IlL]{1,3}\)", text)
                and re.fullmatch(r"\([1lI!]{1,3}\)", second)
                and re.fullmatch(r"\(1{1,3}\)", retry)
                and len(text) == len(second) == len(retry)):
            return False
    elif not (re.fullmatch(r"[A-Za-z]{1,3}", second) and not finance._units(second)
              and re.fullmatch(r"[1-9]", retry)):
        return False
    neighbors = first[max(1,r-4):r+5]
    return (sum(bool(finance.parse(row[c], finance.US)) for row in neighbors) >= 3
            and any(finance.parse(s,finance.US) for s in first[r][1:10]))


def digit_crop(image, box, text, grouped, recovered):
    """Choose a print scale from the ink, independent of the expected digits."""
    height = box[3] - box[1]
    native = not recovered and height >= 36 and not text.startswith("(")
    if not grouped and not (native and _PLAIN_COUNT.fullmatch(text)):
        return None
    cell = fast_layout.clean_crop(image, box)
    if cell is None:
        return None
    if native and 28 <= cell.height <= height:
        return native_digits(cell)
    # clean_crop adds 4px on each edge. Fivefold enlargement of medium
    # print can make the dollar sign look like S and a 5 look like 9.
    ink = cell.height - 8
    if grouped and 16 <= ink <= 20 and ink <= height-6 and cell.width <= 512:
        size = tuple(round(d * 36 / ink) for d in cell.size)
        return ImageOps.expand(cell.resize(size, Image.Resampling.LANCZOS), border=4, fill=255)
    return None


def right_margin(image, box):
    """Give a clipped end digit or parenthesis room in the last column only."""
    x,y,right,bottom = box
    height = bottom-y
    room = image.width-right
    if not (12 <= height <= 96 and 4 <= room <= 2*height and right-x >= 12):
        return box
    # Look only just outside the estimated edge. Require ink at the
    # boundary and a clear gap beyond it, leaving isolated marks alone.
    end = right + min(room, height//2, 16)
    strip = image.crop((right-2,y+2,end,bottom-2))
    ink = strip.point(lambda p: 255 if p < 170 else 0).getprojection()[0]
    if not any(ink[:2]) or not any(ink[2:4]):
        return box
    for i in range(4,len(ink)-2):
        if not any(ink[i:i+3]):
            return [x,y,right+i+1,bottom]
    return box


def check_fused_minus(api, image, box, printed):
    """Look for a thin horizontal prefix touching the first digit in small print."""
    if (box[2] - box[0] > 512 or box[3] - box[1] > 96
            or not re.fullmatch(r"[0-9]{1,6}[.,][0-9]{1,4}%?", printed)):
        return
    cell = image.crop(tuple(box))
    ink = cell.point(lambda p: 255 if p < 165 else 0)
    bounds = ink.getbbox()
    if not bounds:
        return
    x, top, end, bottom = bounds
    height = bottom - top
    if (not 9 <= height <= 24 or end - x < height * 2
            or min(x, top, cell.width - end, cell.height - bottom) < 2):
        return
    # A digit's own crossbar is too short. Look for a continuous stroke
    # spanning nearly a full character height, with a thin left shoulder.
    width = round(height * .34)
    prefix = ink.crop((x, top, x + width, bottom)).getbbox()
    if (not prefix or prefix[3] - prefix[1] > max(2, height // 5)
            or not .35 * height <= prefix[1] <= .72 * height):
        return
    rows = range(top + prefix[1], top + prefix[3])
    if not any(all(ink.getpixel((j, y)) for j in range(x, x + round(.88 * height))) for y in rows):
        return
    # A weak join bounded by darker pixels permits one pixel of extra
    # whitespace. Keep all source ink. Never synthesize a sign in the text.
    def shade(j):
        return min(cell.getpixel((j, y)) for y in rows)

    join = max(range(x + width, x + round(.53 * height)), key=shade)
    if shade(join) < max(shade(join - 1), shade(join + 1)) + 18:
        return
    split = join + 1
    spaced = Image.new("L", (cell.width + 1, cell.height), 255)
    spaced.paste(cell.crop((0, 0, split, cell.height)))
    spaced.paste(cell.crop((split, 0, cell.width, cell.height)), (split + 1, 0))
    probe, score = recognize(api, spaced.resize((spaced.width * 2, spaced.height * 2), Image.Resampling.LANCZOS))
    if score >= 85 and probe == "-" + printed:
        return probe, score


def alternate(image, box, *, grouped=False):
    cell = fast_layout.clean_crop(image, box)
    if cell is None:
        return None
    # In fallback mode both readings use Tesseract. Tripling already
    # large digits in both crops can turn a 5 into a 9 or 0 twice.
    # Keep one view near native size and the other enlarged as usual.
    if grouped and cell.height >= 28:
        return native_digits(cell)
    scale = min(5 if cell.height < 26 else 3, 2100/max(cell.size),
                (1200000 / (cell.width * cell.height)) ** .5)
    return cell.resize(tuple(max(1, round(d * scale)) for d in cell.size), Image.Resampling.LANCZOS)


def encode(image):
    data = BytesIO()
    image.save(data, "PNG", compress_level=1)
    return base64.b64encode(data.getvalue()).decode("ascii")


def check_crops(crops, deadline):
    """One bounded batch in Vision's fast text mode, skipping missing or slow results."""
    seconds = min(1.4, deadline - time.monotonic())
    if not crops or seconds < .15:
        return {}
    try:
        response = subprocess.run([str(HERE / "bin/LocalTableOCR"), "recheck"],
            input=json.dumps({"crops":list(crops.values())}).encode(),
            capture_output=True, check=True, timeout=seconds)
        texts = json.loads(response.stdout)["texts"]
        if len(texts) == len(crops):
            return {key: record["text"] for key, record in zip(crops, texts)
                    if isinstance(record, dict) and isinstance(record.get("text"), str)}
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        pass
    return {}


def redundant_column(existing, grids):
    """Allow an independent split to remove an empty gutter between years."""
    if len(existing) != 1 or len(grids) != 1:
        return False
    cells, grid = existing[0]["cells"], grids[0]
    if len(cells) != len(grid) or len(cells) < 4 or len(cells[0]) != len(grid[0])+1:
        return False
    empty = [i for i in range(1,len(cells[0])) if all(not row[i] for row in cells)]
    if len(empty) != 1 or not 1 < empty[0] < len(cells[0])-1:
        return False
    headings = [h for h in cells[0][1:] if h]
    return (len(headings) == len(grid[0])-1 and len(headings) >= 3
            and all(re.fullmatch(r"(?:19|20)[0-9]{2}",h) for h in headings)
            and all(int(y)-int(x) == int(headings[1])-int(headings[0])
                    for x,y in zip(headings,headings[1:]))
            and abs(int(headings[1])-int(headings[0])) == 1)


def recover_layout(image, request):
    """Rescue vertically stacked or missed tables, using positions from the original scan."""
    existing = request["tables"]
    lines = request.get("lines", [])
    factor = request.get("factor",1)
    if factor != 1:
        lines = [(text,round(x/factor),round(y/factor)) for text,x,y in lines]
    grids = fast_layout.detect(image)
    if not grids or sum(len(t)*len(t[0]) for t in grids) > 30000:
        return None
    gutter = bool(lines) and redundant_column(existing, grids)
    if existing and not gutter and all(not t.get("estimated") for t in existing):
        if len(grids) <= len(existing):
            return None
        # Don't split a good table solely because it contains a subtotal gap.
        if sum(len(t) for t in grids) < sum(len(t["cells"]) for t in existing) + 2:
            return None
    reconstructed = []
    for bounds in grids:
        cells = []
        for row in bounds:
            values = []
            for left,top,right,bottom in row:
                parts = sorted((x, text) for text,x,y in lines if left <= x < right and top <= y < bottom)
                # In accounting layouts Vision sometimes groups a currency
                # symbol with a neighboring amount or reads a detached $ as S.
                # Keep the actual amount, without guessing any missing digits.
                if len(parts) > 1 and any(any(ch.isdigit() for ch in t) for _,t in parts):
                    parts = [(x,t) for x,t in parts if t not in ("S","$","€","£")]
                text = " ".join(part for _,part in parts)
                if text.endswith(" $") and text[:-2].endswith(")"):
                    text = text[:-2]
                values.append(text)
            cells.append(values)
        if gutter and cells[0][1:] != [s for s in existing[0]["cells"][0][1:] if s]:
            return None
        reconstructed.append({"boxes":bounds, "cells":cells, "fallback":not lines, "layoutWarning":gutter,
                              "estimated":True, "recovered":True})
    return reconstructed


_GROUPED = re.compile(r"[1-9][0-9]{0,2}(?:,[0-9]{3}){1,4}")
_STATEMENT_INTEGER = re.compile(r"(\()?" + _GROUPED.pattern + r"(?(1)\))")
_PLAIN_COUNT = re.compile(r"[1-9][0-9]{1,8}")
_PRINTED = re.compile(r"(?:\$ *|S\$? +)?([1-9][0-9]{0,2}(?:[.,][0-9]{3}){1,4}|[1-9][0-9]{3,14})")


def separator_choice(a, b, chosen, crop, fallback):
    """Return a printed reading, never a string with inferred punctuation."""
    if not crop or chosen not in (a,b) or max(map(len, (a,b,chosen,crop))) > 64:
        return None
    # A right-clipped crop can corroborate the punctuation of an intact
    # independent reading. Never append a parenthesis to an OCR string.
    if chosen.startswith("("):
        if (not fallback and chosen == b and a.startswith("(") and a.endswith(")")
                and _GROUPED.fullmatch(a[1:-1]) and b == a[:-1].replace(",", ".")
                and crop in (a, a[:-1])):
            return a
        return None
    # Only a leading dollar mark is supported here. Reject other signs,
    # units, digit gaps, footnotes, split amounts and leading zeroes.
    reading = _PRINTED.fullmatch(crop)
    if not reading or "S" in crop or not _GROUPED.fullmatch(reading[1]):
        return None
    if ("$" in crop) != ("$" in a+b):
        return None
    if "S" in a+b and (fallback or "$" not in crop):
        return None
    for raw in (a,b):
        if not raw:
            continue
        original = _PRINTED.fullmatch(raw)
        if not original or re.sub("[.,]", "", original[1]) != reading[1].replace(",", ""):
            return None
        if "," in raw and "." in raw and finance.parse(raw, finance.US):
            return None  # An explicit decimal after thousands groups.
    # Keep the first two strings available for review whenever possible.
    for raw in (a,b):
        if raw.replace(" ", "") == crop.replace(" ", ""):
            return raw
    # Both original fallback strings come from Tesseract. A new grouping
    # must retain the exact amount and unit of an earlier whole number.
    if fallback and not any(finance.parse(raw, finance.AUTO) == finance.parse(crop, finance.US)
                            for raw in (a,b)):
        return None
    return crop


def separator_targets(first, decisions, snippets, deadline):
    """Use pre-retry column evidence, so corrections cannot reinforce one another."""
    if not first or len(first)*len(first[0]) > 4096:
        return
    candidates = []
    for key,item in decisions.items():
        value = item["value"]
        if (key in snippets and item["uncertain"] and len(value) <= 64
                and ("." in value or value.startswith("S "))
                and _PRINTED.fullmatch(value.removeprefix("("))):
            r,c = map(int,key.split(":"))
            if c:
                candidates.append((key,r,c))
                if len(candidates) >= 4*SEPARATOR_LIMIT:
                    break
    if not candidates:
        return
    rows = finance.selected(first,decisions)
    if not finance._us_context(rows):
        return
    headers = rows[finance._header_index(rows)]
    _,_,mixed = finance._context(rows)
    mixed_columns = {c for _,c in mixed}
    modes = finance.infer(rows, ())
    for key,r,c in candidates:
        if time.monotonic() >= deadline:
            break
        if c in mixed_columns:
            continue
        if modes[c] != finance.US and not (modes[c] == finance.AUTO and rows[r][c].startswith("(")):
            continue
        if any(finance.IDS.fullmatch(finance.label(s)) or finance._NOT_AMOUNT.search(s)
               or finance._units(s) - {"USD"} for s in (headers[c],rows[r][0])):
            continue
        groups, dots = set(), 0
        for i,row in enumerate(rows[:300]):
            if i == r or finance._NOT_AMOUNT.search(row[0]) or finance.IDS.fullmatch(finance.label(row[0])):
                continue
            peer = row[c].strip()
            if finance.parse(peer, finance.US):
                amount = peer.strip("$ ()")
                if _GROUPED.fullmatch(amount):
                    groups.add(amount)
                elif _GROUPED.fullmatch(amount.replace(".", ",")):
                    dots += 1
        if len(groups) >= max(2, 3*dots):
            yield key,r,c


def enlarged_preview(snippet):
    """Only disagreement previews made in this worker. The model sees no proposed value."""
    png = base64.b64decode(snippet.split(",",1)[1], validate=True)
    with Image.open(BytesIO(png),formats=["PNG"]) as source:
        if source.width > 384 or source.height > 96:
            raise ValueError("Oversized preview")
        cell = ImageOps.expand(source.convert("L"), 5, 255)
    return cell.resize((cell.width*4,cell.height*4), Image.Resampling.LANCZOS)


def retry_separators(first, checks, decisions, snippets, fallback, deadline, allowance):
    """One small batch per eligible table, sharing a cap across the whole picture."""
    start = time.monotonic()
    until = min(deadline, start+allowance[1])
    if not allowance[0] or until-start < .08:
        return
    try:
        targets = list(islice(separator_targets(first, decisions, snippets, until), allowance[0]))
        if not targets or time.monotonic() + .06 >= until:
            return
        with tesserocr.PyTessBaseAPI(path=str(VENDOR), lang="eng", psm=tesserocr.PSM.SINGLE_LINE) as api:
            for key,r,c in targets:
                if time.monotonic() >= until:
                    break
                allowance[0] -= 1
                text, score = recognize(api, enlarged_preview(snippets[key]))
                item = decisions[key]
                item["passes"] += 1
                if score < 70:
                    continue
                a,b = first[r][c],checks[r][c]
                value = separator_choice(a,b,item["value"],text,fallback)
                if not value or value == item["value"]:
                    continue
                if value != a:
                    checks[r][c] = value
                item.update(value=value, uncertain=True, separatorRetry=True, previousCheck=b,
                            reason="A larger crop supports this reading. Check the number against the image.")
    except (RuntimeError, OSError, ValueError):
        pass  # Preserve the original readings if the optional retry fails.
    finally:
        allowance[1] -= time.monotonic()-start


def repeated_heading(api, image, box, heading, first, second):
    """Retry a near-duplicate heading using the full crop, including thin strokes."""
    if (not 24 <= len(heading) <= 100 or first == heading or second == heading or
            not re.fullmatch(r"[A-Za-z (),.-]+", heading) or box[2]-box[0] > 600
            or box[3]-box[1] > 28):
        return
    for text in (first, second):
        if (len(text) != len(heading) or sum(x != y for x,y in zip(heading, text)) > 3
                or any(x != y and not (x.isalpha() and y.isalpha()) for x,y in zip(heading,text))):
            return
    crop = image.crop(tuple(box))
    probe, score = recognize(api, crop.resize((crop.width*2, crop.height*2), Image.Resampling.LANCZOS))
    if probe == heading and score >= 80:
        return probe


# One additional allowance across all tables. Repeated readings from the
# same model count as stability evidence only, never as independent votes.
VERIFY_CELLS = 24
VERIFY_SECONDS = .95


def hollow_glyph(glyph):
    """Reject a blank, dash, gridline, or solid mark before checking a possible zero."""
    mask = glyph.point(_INK)
    bounds = mask.getbbox()
    if not bounds:
        return False
    ink = mask.crop(bounds)
    w,h = ink.size
    if not (7 <= h <= 60 and .35*h <= w <= .90*h):
        return False
    # A zero should have ink on both sides and above and below a clear
    # center. The shape alone must never create or promote a number.
    x,y = w//2,h//2
    return (not ink.getpixel((x,y)) and all(ink.crop(region).getbbox() for region in (
        (0,y-1,x,y+2), (x+1,y-1,w,y+2), (x-1,0,x+2,y), (x-1,y+1,x+2,h))))


def verification_views(snippet, isolated=False, *, zero=False):
    """Generate up to three alternate views without hints about the answer."""
    png = base64.b64decode(snippet.split(",",1)[1], validate=True)
    with Image.open(BytesIO(png), formats=["PNG"]) as source:
        if not (10 <= source.width <= 384 and 10 <= source.height <= 96):
            return []
        image = source.convert("L")
    cell = image.crop((2,2,image.width-2,image.height-2))
    median = next(i for i,n in enumerate(accumulate(cell.histogram())) if 2*n >= cell.width*cell.height)
    if median < 130:
        return []
    # A tight crop can separate an isolated glyph from a nearby rule.
    # Preserve the unfiltered full crop for the preview and original OCR.
    if isolated:
        glyph = fast_layout.clean_crop(image,[0,0,*image.size])
        if glyph is None or glyph.width > 4*glyph.height or (zero and not hollow_glyph(glyph)):
            return []
        variants = [(glyph,24,1), (glyph,34,1), (glyph,42,1)]
    else:
        def suppress(fraction):
            threshold = int(fraction * median)
            return cell.point(lambda p: 255 if p > threshold else p)
        if median < 220:
            variants = [(suppress(.6),24,1), (suppress(.7),30,1.25), (suppress(.8),34,1)]
        else:
            variants = [(suppress(.85),24,1), (ImageOps.autocontrast(cell),34,1), (suppress(.85),42,1)]
    views = []
    for raw,target,stretch in variants:
        bounds = raw.point(lambda p: 255 if p < 164 else 0).getbbox()
        if bounds is None:
            continue
        x,y,end,bottom = bounds
        part = raw.crop((max(0,x-3),max(0,y-2),min(raw.width,end+3),min(raw.height,bottom+2)))
        factor = min(7,target/max(4,bottom-y),1100/part.width)
        size = round(part.width*factor*stretch), round(part.height*factor)
        view = ImageOps.expand(part.resize(size,Image.Resampling.LANCZOS),10,255)
        if all(view != previous for previous in views):
            views.append(view)
    return views


def read_variants(first, checks, snippets, queries, budget, allowance, deadline):
    """Add alternate OCR only for bounded, disputed amount cells."""
    start = time.monotonic()
    until = min(deadline-.15,start+allowance[1])
    if allowance[0] <= 0 or until-start < .10:
        return {}
    jobs = {}
    try:
        for key,snippet in snippets.items():
            if len(jobs)>=allowance[0] or time.monotonic()>=until:
                break
            r,c = map(int,key.split(":"))
            if not r or not c:
                continue
            a,b = first[r][c], checks[r][c]
            if max(len(a),len(b)) > 48 or a.strip() == b.strip():
                continue
            isolated = not a and (b=="0" or re.fullmatch(r"\([IiLl]{1,3}\)",b))
            if not isolated and (not any(ch.isdigit() for ch in a+b)
                    or (a.strip(" $€£")==b.strip(" $€£") and a.count("$")+b.count("$")<=1)):
                continue
            if isolated and b == "0" and (
                    not any(finance.parse(s,finance.US) for s in first[r][1:16])
                    or sum(bool(finance.parse(row[c],finance.US)) for row in first[:80])<3):
                continue
            views = verification_views(snippet,isolated,zero=b=="0")
            if len(views)<2:
                continue
            if a.count("$")==2 and " $ " in a:
                views.insert(0,enlarged_preview(snippet))
            jobs[key] = views
            if len(queries)<90 and budget[1]>0:
                # An independent pass on the same pixels. Share the existing
                # batch and byte budget, preserving the initial queries.
                png = encode(views[1 if isolated else 0])
                if len(png)<=budget[1]:
                    queries["variant/"+key] = png
                    budget[1] -= len(png)
        if not jobs or time.monotonic()>=until:
            return {}
        found = {}
        with tesserocr.PyTessBaseAPI(path=str(VENDOR), lang="eng", psm=tesserocr.PSM.SINGLE_LINE) as api:
            for key,views in jobs.items():
                if time.monotonic() >= until:
                    break
                allowance[0] -= 1
                r,c = map(int,key.split(":"))
                mode = (tesserocr.PSM.SINGLE_CHAR if not first[r][c] and checks[r][c]=="0"
                        else tesserocr.PSM.SINGLE_LINE)
                api.SetPageSegMode(mode)
                votes = []
                for view in views:
                    if time.monotonic() >= until:
                        break
                    votes.append(recognize(api,view))
                    if (len(votes)==2 and votes[0][0]==votes[1][0] and
                            min(votes[0][1],votes[1][1]) >= 85):
                        break
                found[key] = votes
        return found
    except (OSError,RuntimeError,ValueError,IndexError):
        return {}
    finally:
        allowance[1] -= time.monotonic()-start


def replace_check(checks, decisions, r, c, text, reason):
    key = f"{r}:{c}"
    decisions[key].update(value=text, previousCheck=checks[r][c], uncertain=True,
                          targetedRetry=True, reason=reason)
    checks[r][c] = text


def paired_currency(first, checks, decisions, readings):
    """Split two printed amounts only if the two independent boxes agree."""
    for key in readings:
        r,c = map(int,key.split(":"))
        other = f"{r}:{c+1}"
        if other not in readings or first[r][c+1] or key not in decisions or other not in decisions:
            continue
        pair = re.fullmatch(r"(\$ ?[1-9][0-9]{0,2},[0-9]{3}) +(\$ ?[1-9][0-9]{0,2},[0-9]{3})",first[r][c])
        if not pair or pair[1]==pair[2] or not finance._us_context(first):
            continue
        header = finance._header_index(first)
        if header >= r or not all(re.fullmatch(r"(?:19|20)[0-9]{2}",first[header][i]) for i in (c,c+1)):
            continue
        valid = True
        for i,k,amount in ((c,key,pair[1]),(c+1,other,pair[2])):
            token = amount.strip("$ ")
            view = checks[r][i]
            # No unit, sign, leading-zero or digit substitutions. Require
            # a cropped repeat of each printed comma in the proper column.
            if (not view or decisions[k].get("previousCheck") is not None
                    or not re.fullmatch(r"(?:\$|S\$?) +[1-9][0-9]{0,2}[.,]?[0-9]{3}",view)
                    or view.strip("S$ ").replace(".","").replace(",","")!=token.replace(",","")
                    or not any(v and v.strip("S$ ")==token and score>=70 for v,score in readings[k])):
                valid = False
        if valid:
            for i in (c,c+1):
                replace_check(checks,decisions,r,i,pair[i-c+1],
                              "Two printed amounts share one reading. Verify both columns against the image.")


def verify_disputes(first, checks, decisions, readings, extra, confidence):
    """Preserve differences and exact evidence for review after conversion."""
    for key,votes in readings.items():
        if key not in decisions:
            continue
        r,c = map(int,key.split(":"))
        item = decisions[key]
        if item.get("signRetry"):
            continue
        a,b = first[r][c],checks[r][c]
        independent = extra.get("variant/"+key)
        item["passes"] += len(votes)+int(independent is not None)
        repeated = next((text for text,score in votes if text and score>=85
                        and sum(v==text and s>=75 for v,s in votes)>=2
                        and not any(v and v!=text and s>=85 for v,s in votes)),None)
        if repeated and "previousCheck" not in item:
            if (a == repeated+" $" and b == repeated and
                    re.fullmatch(r"\$ ?[1-9][0-9]{0,2}(?:,[0-9]{3}){1,4}",b)):
                item.update(value=b,uncertain=True,targetedRetry=True,
                            reason="The crop shows a single dollar mark. Check the neighboring column.")
            elif (a == repeated == independent and _GROUPED.fullmatch(a)
                    and re.fullmatch(r"[1-9][0-9]{0,2}[,.][0-9]{2} [0-9]",b)
                    and b.replace(" ","").replace(".",",")==a):
                item.update(value=a,uncertain=True,targetedRetry=True,
                            reason="The enlarged crops agree on the final group. Check the separator.")
            elif (repeated == independent and a!=repeated and finance._us_context(first)
                    and any(finance.parse(v,finance.US) for i,v in enumerate(first[r]) if i and i!=c)
                    and sum(bool(finance.parse(row[c],finance.US)) for row in first[:100])>=3
                    and re.fullmatch(r"(?:\$ ?)?[1-9][0-9]{0,2}(?:,[0-9]{3}){0,3}\.[0-9]{1,2}",repeated)):
                # Only text fragments that cannot express a competing value.
                # Keep every surviving digit and reject any unit/sign conflict.
                dollar = (a.startswith("S ") and repeated=="$"+a[1:]
                          and paper_noise(b,confidence.get(key,100)))
                fragment = (not b and re.fullmatch(r"[a-zA-Z0-9]{1,3},[a-zA-Z0-9]{3}\.{1,2}",a)
                            and not finance._units(a) and not finance.parse(a,finance.US)
                            and not repeated.startswith("$") and a.count(",")==repeated.count(",")==1
                            and a.index(",")==repeated.index(",")
                            and any(ch.isdigit() for ch in a)
                            and all(ch==repeated[i] for i,ch in enumerate(a) if ch.isdigit()))
                if dollar or fragment:
                    replace_check(checks,decisions,r,c,repeated,
                                  "The clearer crop and Vision agree. Verify the amount on the scan.")
        chosen = item["value"]
        if repeated == chosen:
            item["cropRepeat"] = chosen
        if independent == chosen and chosen:
            item["crossCheck"] = chosen
    paired_currency(first,checks,decisions,readings)


def confirmed_dash(api,image,box):
    """Keep one observed dash only when the ink is one short, centered stroke."""
    x,y,right,bottom = box
    width,height = right-x,bottom-y
    if not (20 <= width <= 512 and 10 <= height <= 90):
        return None
    cell = image.crop((x+2,y+2,right-2,bottom-2))
    mask = cell.point(_INK)
    ink = mask.getbbox()
    if not ink:
        return None
    left,top,end,foot = ink
    w,h = end-left,foot-top
    if not (max(5*h,height*.25) <= w <= min(width*.33,height*1.5)
            and abs(top+foot-cell.height) <= height*.35
            and 0 < left < end < cell.width and mask.histogram()[255] >= .85*w*h):
        return None
    crop = fast_layout.clean_crop(image,box)
    if crop is None:
        return None
    value,confidence = recognize(api,crop.resize(tuple(3*d for d in crop.size),Image.Resampling.LANCZOS))
    return (value,confidence) if value in ("–","—") and confidence>=75 else None


def isolated_strokes(first,checks,decisions,readings,queries,extra,deadline):
    """A blank with narrow bracketed strokes needs two independent crop models."""
    jobs = {}
    for key in readings:
        r,c = map(int,key.split(":"))
        query = "variant/"+key
        printed = extra.get(query,"")
        remaining = checks[r][c]
        if (key not in decisions or first[r][c] or decisions[key]["value"] or not remaining
                or not re.fullmatch(r"\([iIlL]{1,3}\)",remaining)
                or not re.fullmatch(r"\(1{1,3}\)",printed)
                or len(remaining)!=len(printed) or query not in queries):
            continue
        # A footnote such as (ii) is not a usable accounting column.
        if (len(first)<5 or not any(finance.parse(s,finance.US) for s in first[r][1:])
                or not any(re.fullmatch(r"\([0-9,]+\)",row[c]) for row in first[:80])
                or sum(bool(re.fullmatch(r"\([0-9,]+\)",s)) for row in first[:80] for s in row[1:10])<3):
            continue
        jobs[key] = queries[query]
        if len(jobs)>=3:
            break
    if not jobs or deadline-time.monotonic()<.35:
        return
    for key,reading in third_reader.confirm(jobs,min(deadline,time.monotonic()+1.1)).items():
        decisions[key]["passes"]+=1
        if reading == extra["variant/"+key]:
            r,c = map(int,key.split(":"))
            replace_check(checks,decisions,r,c,reading,
                          "Two readers see a bracketed amount. Rule out a footnote before inserting.")


def scan_one(image, table, deadline, budget, mask_image=None, retry_budget=None, verification=None):
    bounds = table.get("boxes")
    if not bounds:
        return None
    first = table["cells"]
    fallback = table.get("fallback", False)
    recovered = table.get("recovered", False)
    checks = [[None for _ in row] for row in first]
    positions = [(r,c,box) for r,row in enumerate(bounds)
                 for c,box in enumerate(row) if box]
    sign_retries, heading_retries = {}, {}
    # Tesseract releases the GIL. Each thread owns its own OCR instance.
    def batch(items):
        details = []
        with tesserocr.PyTessBaseAPI(path=str(VENDOR), lang="eng", psm=tesserocr.PSM.SINGLE_LINE) as api:
            for r,c,box in items:
                if time.monotonic() > deadline:
                    break
                body = not fallback and r > 0 and c > 0 and not table.get("_textured")
                grouped = body and bool(_STATEMENT_INTEGER.fullmatch(first[r][c]))
                # Extending a crop can join a censor bar to nearby print.
                # A mask detected at either width must survive the change.
                source = mask_image if mask_image is not None else image
                masked = fast_layout.redacted(source, box)
                if not masked and grouped and not recovered and c == len(first[r])-1:
                    wider = right_margin(image, box)
                    if wider != box:
                        masked = fast_layout.redacted(source, wider)
                        bounds[r][c] = box = wider
                if masked:
                    first[r][c] = checks[r][c] = ""
                    details.append((r,c,None))
                    continue
                # Normal cells use line suppression. Very small print benefits from
                # preserving antialiasing, so start with a tighter, enlarged crop.
                # On a plain fallback table, read the enlarged crop first
                # so its punctuation can guide the scale of the tight crop.
                probe_grouping = fallback and recovered and c > 0 and not table.get("_textured")
                digits = None
                amount = first[r][c]
                small = (recovered and c and not fallback and not table.get("_textured")
                         and re.fullmatch(r"[$S() 0-9.,、]{1,32}", amount)
                         and any(ch.isdigit() for ch in amount))
                currency = body and amount.startswith("S ") and _GROUPED.fullmatch(amount[2:])
                if (probe_grouping and r > table.get("_captionRows",0)) or small or currency:
                    digits = small_print(image, box)
                if digits is None and body:
                    digits = digit_crop(image, box, first[r][c], grouped, recovered)
                if digits is not None:
                    crop = digits
                elif c and table.get("_textured"):
                    crop = geometry.printed_crop(image, box)
                elif recovered and not probe_grouping:
                    crop = alternate(image, box)
                else:
                    crop = prepare(image, box)
                    if crop is None and not probe_grouping:
                        continue
                second, conf = recognize(api, crop)
                if second is None and not probe_grouping:
                    if fallback:
                        first[r][c] = ""
                    continue
                rerun, retry_conf = None, 0
                if (first[r][c] != second or fallback) and time.monotonic() < deadline:
                    if probe_grouping:
                        other = small_print(image, box, fallback_view=True) if digits is not None else None
                        if other is None:
                            other = alternate(image, box, grouped=bool(_GROUPED.fullmatch(second or "")))
                    else:
                        other = prepare(image, box) if recovered else alternate(image, box)
                    rerun, retry_conf = recognize(api, other)
                # A blank or weak letter fragments can be paper texture.
                # Require the whole observed decimal amount, sign and currency.
                if (body and not recovered and (second == "" or paper_noise(second,conf))
                        and re.fullmatch(r"(\()?\$? ?(?:\d+|\d{1,3}(?:,\d{3})+)\.\d{1,2}(?(1)\))",first[r][c])
                        and (not rerun or rerun == first[r][c] or
                             (retry_conf < 40 and not re.search(r"\d",rerun)))
                        and time.monotonic() < deadline):
                    paper = gray_paper_crop(image, box)
                    if paper is not None:
                        probe, score = recognize(api, paper)
                        # A borderline exact match may benefit from retaining
                        # fainter ink. Never retry past a conflicting reading.
                        if (probe == first[r][c] and 60 <= score < 80
                                and time.monotonic() < deadline):
                            probe, score = recognize(api, gray_paper_crop(image,box,.70))
                        if score >= 80 and probe == first[r][c]:
                            second, conf = probe, score
                # Thin zeros sometimes read as a lone parenthesis. Verify the
                # actual glyph at a third scale before accepting it. Blank
                # space and masked cells must never become calculated zeros.
                if (not fallback and not first[r][c] and second in ("(",")","()","-",".","")
                        and (rerun=="0" or second=="-" or rerun=="-")
                        and time.monotonic() < deadline):
                    ink = fast_layout.clean_crop(image,box)
                    if ink is not None and max(ink.size)<128:
                        probe, score = recognize(api,ink.resize(tuple(3*d for d in ink.size),
                                                              Image.Resampling.LANCZOS))
                        if (probe=="0" and score>=85 and rerun==probe and retry_conf>=70
                                and second!="-"):
                            second,conf = probe,score
                        elif probe=="-" and score>=75 and "-" in (second,rerun):
                            second,rerun,conf = probe,probe,score
                if (not fallback and not first[r][c] and second in ("—-","–-")
                        and not any(ch.isdigit() for ch in (rerun or "")) and time.monotonic()<deadline):
                    dash = confirmed_dash(api,image,box)
                    if dash:
                        second,conf = dash
                if fallback:
                    # Keep the tight crop as the primary fallback reading.
                    if not probe_grouping or rerun is None:
                        second, rerun, conf, retry_conf = rerun, second, retry_conf, conf
                    first[r][c] = rerun or ""
                if (body and second and second == first[r][c] and conf < 86
                        and len(sign_retries) < 4 and time.monotonic() < deadline):
                    signed = check_fused_minus(api, image, box, second)
                    if signed:
                        sign_retries[f"{r}:{c}"] = second
                        rerun, retry_conf = second, conf
                        second, conf = signed
                if (not fallback and not c and r > 1 and second and second != first[r][c]
                        and not any(first[0][1:]) and any(first[r][1:]) and time.monotonic() < deadline):
                    probe = repeated_heading(api, image, box, first[0][0], first[r][c], second)
                    if probe:
                        heading_retries[f"{r}:{c}"] = probe
                checks[r][c] = second
                if second is not None and second != first[r][c]:
                    details.append((r, c, (conf,rerun,retry_conf)))
        return details

    count = min(3, max(1, (len(positions)+19)//20))
    if count == 1:
        details = batch(positions)
    else:
        with ThreadPoolExecutor(max_workers=count) as pool:
            details = [item for items in pool.map(batch, [positions[i::count] for i in range(count)]) for item in items]
    redacted, snippets, queries, short = [], {}, {}, set()
    for r,c,meta in details:
        key = f"{r}:{c}"
        if meta is None:
            redacted.append(key)
            continue
        box = bounds[r][c]
        if budget[0] > 0 and time.monotonic()<deadline:
            preview = (mask_image if mask_image is not None else image).crop(tuple(box))
            preview.thumbnail((384,96),Image.Resampling.LANCZOS)
            snippets[key] = "data:image/png;base64," + encode(preview)
            budget[0] -= len(snippets[key])
        if (len(queries)<60 and budget[1]>0 and time.monotonic()<deadline
                and (first[r][c] and checks[r][c] or meta[1] != checks[r][c])):
            if (not fallback and not recovered and
                    short_retry(first,r,c,checks[r][c],*meta)):
                short.add(key)
                cell = alternate(image, box)
            else:
                cell = prepare(image, box)
            if cell is not None:
                cell.thumbnail((720,180), Image.Resampling.LANCZOS)
                queries[key] = encode(cell)
                budget[1] -= len(queries[key])
    variants = {}
    if verification is not None and not fallback:
        variants = read_variants(first,checks,snippets,queries,budget,verification,deadline)
    extra = check_crops(queries, deadline)
    decisions = {}
    for r,c,meta in details:
        if meta is None:
            continue
        key = f"{r}:{c}"
        conf, rerun, retry_conf = meta
        # A blank requires independent confirmation. For bracketed strokes,
        # keep the original image reading and require explicit review.
        if key in short and (first[r][c] or extra.get(key) == rerun):
            checks[r][c], rerun, conf, retry_conf = rerun, checks[r][c], retry_conf, conf
        peers = [row[c] for idx,row in enumerate(first[:300]) if idx != r and row[c]]
        neighbors = [checks[r][i] for i in (c-1,c+1) if 0 <= i < len(checks[r])]
        decisions[key] = choose(first[r][c],checks[r][c],conf,rerun,retry_conf,extra.get(key),
                                peers,neighbors,fallback)
        if key in heading_retries and checks[0][0] == first[0][0] == heading_retries[key]:
            previous = checks[r][c]
            checks[r][c] = heading_retries[key]
            decisions[key].update(value=checks[r][c], uncertain=True, previousCheck=previous,
                                  passes=decisions[key]["passes"]+1,
                                  reason="A wider crop matches the printed section heading. Check this label.")
        if key in sign_retries:
            decisions[key].update(value=first[r][c], uncertain=True, signRetry=True,
                                  previousCheck=sign_retries[key],
                                  reason="A spaced crop shows a possible minus sign. Check the original.")
        if key in short and checks[r][c] == meta[1]:
            decisions[key].update(previousCheck=rerun, uncertain=True)

    retry_separators(first, checks, decisions, snippets, fallback, deadline,
                     retry_budget if retry_budget is not None else [SEPARATOR_LIMIT, SEPARATOR_SECONDS])

    if variants:
        confidence = {f"{r}:{c}":meta[0] for r,c,meta in details if meta}
        verify_disputes(first,checks,decisions,variants,extra,confidence)
        start = time.monotonic()
        isolated_strokes(first,checks,decisions,variants,queries,extra,min(start+verification[1]+.3,deadline-.20))
        verification[1] -= time.monotonic()-start

    def closeups(targets):
        # A shared time and crop allowance spans all tables in this screenshot.
        # The classifier sees only a crop. It is never given the expected sum.
        if not targets or budget[2] <= 0 or budget[3] < .03:
            return {}
        start = time.monotonic()
        until = min(deadline, start+budget[3])
        if until-start < .03:
            return {}
        readings = {}
        with tesserocr.PyTessBaseAPI(path=str(VENDOR), lang="eng", psm=tesserocr.PSM.SINGLE_WORD) as api:
            for r,c in targets:
                if time.monotonic() >= until or budget[2] <= 0:
                    break
                if checks[r][c] is None or f"{r}:{c}" in redacted:
                    continue
                crop = alternate(image,bounds[r][c])
                if crop is None:
                    continue
                # Restore thin edges (decimal points, parentheses and minus signs).
                crop = ImageOps.autocontrast(crop)
                readings[r,c] = recognize(api,crop)
                budget[2] -= 1
        budget[3] -= time.monotonic()-start
        return readings

    report = finance.reconcile(first, checks, decisions, closeups, redacted)
    # Require a repeat reading of the final value, including any change
    # made during reconciliation. A crop alone cannot resolve a unit conflict.
    if not fallback:
        for r,c,meta in details:
            if meta is None or decisions[f"{r}:{c}"].get("separatorRetry"):
                continue
            key = f"{r}:{c}"
            chosen = decisions[key]["value"]
            # Vision must support a Tesseract choice or vice versa. Repeating
            # the same engine on a contrast variant is not an independent vote.
            if chosen and ((chosen == checks[r][c] and chosen == extra.get(key)) or
                           (chosen == first[r][c] and chosen == meta[1] and meta[2] >= 70)):
                decisions[key]["cropConfirmed"] = True
    return {"checks":checks, "snippets":snippets, "decisions":decisions, "redacted":redacted,
            "arithmetic":report}


def fallback_disputes(tables, results, deadline):
    """Two grouped, unsigned integers, identical except for one digit."""
    for i,result in enumerate(results):
        if not result or not tables[i].get("fallback"):
            continue
        first = tables[i]["cells"]
        protected = None
        for key,decision in result["decisions"].items():
            if time.monotonic() >= deadline:
                return
            if (not decision["uncertain"] or decision.get("separatorRetry")
                    or key not in result["snippets"] or key in result.get("redacted",())):
                continue
            r,c = map(int,key.split(":"))
            a,b = first[r][c], result["checks"][r][c]
            if (not c or not _GROUPED.fullmatch(a) or not _GROUPED.fullmatch(b)
                    or len(a) != len(b) or sum(x!=y for x,y in zip(a,b)) != 1
                    or decision["value"] not in (a,b)):
                continue
            # This runs after reconciliation. Don't change a term in a
            # reported equation or silently invalidate a completed check.
            if protected is None:
                rows = finance.selected(first,result["decisions"])
                masks = {int(k.split(":")[0]) for k in result.get("redacted",())}
                protected = {(y,x) for eq in finance.relations(rows,masks) for y,x,_ in eq}
            if (r,c) not in protected:
                yield i,key


def retry_fallback(results, pending, deadline):
    """Only switch existing choices if an independent and a larger crop agree."""
    start = time.monotonic()
    until = min(deadline, start+.24)
    if not pending or until-start < .12:
        return
    try:
        with tesserocr.PyTessBaseAPI(path=str(VENDOR), lang="eng", psm=tesserocr.PSM.SINGLE_LINE) as api:
            for (i,key),reading in pending.items():
                if time.monotonic() >= until:
                    break
                item = results[i]["decisions"][key]
                text,score = recognize(api, enlarged_preview(results[i]["snippets"][key]))
                item["passes"] += 1
                if text == reading and score >= 90 and time.monotonic() < until:
                    item.update(value=reading, uncertain=True, fallbackDigitRetry=True,
                                reason="PP-OCRv5 and a larger crop agree. Verify the digit in the image.")
    except (RuntimeError, OSError, ValueError):
        pass  # Optional work cannot invalidate the original OCR.


def corroborate(tables, results, deadline):
    """One optional local batch for the entire picture, never a third answer."""
    if not third_reader.available():
        return
    jobs = {}
    for i,result in enumerate(results):
        if not result or tables[i].get("fallback"):
            continue
        for key, decision in result["decisions"].items():
            if (not decision["uncertain"] and decision.get("cropRepeat")!="0"
                    or decision.get("separatorRetry") or key not in result["snippets"]):
                continue
            r,c = map(int,key.split(":"))
            a,b = tables[i]["cells"][r][c],result["checks"][r][c]
            # Crops that differ only by a detached currency symbol provide
            # little information. Prioritize digits, signs and percentages.
            if not any(ch.isdigit() for ch in a+b) or a.strip(" $£€")==b.strip(" $£€"):
                continue
            snippet = result["snippets"][key]
            jobs[i,key] = snippet.split(",",1)[1]
            if not a and b == decision.get("cropRepeat") == "0":
                # A thin rule along a box edge can dominate a lone numeral.
                # The raw readings remain available in the draft.
                views = verification_views(snippet,isolated=True,zero=True)
                if views:
                    jobs[i,key] = encode(views[0])
            elif (decision.get("cropRepeat") and _GROUPED.fullmatch(a)
                    and b == a.replace(",", ".")):
                # Preserve antialiasing at the bottom of a small separator.
                # Use one neutral view regardless of which token won.
                views = verification_views(snippet)
                if views:
                    jobs[i,key] = encode(views[0])
            if len(jobs) == third_reader.MAX_CROPS:
                break
        if len(jobs) == third_reader.MAX_CROPS:
            break
    # Use spare capacity in the existing batch only. Preserve the original
    # deadline for ordinary jobs and leave time for the enlarged crop.
    spare = min(4, third_reader.MAX_CROPS-len(jobs))
    fallback = set(islice(fallback_disputes(tables,results,deadline-.75), spare))
    for i,key in sorted(fallback):
        jobs[i,key] = results[i]["snippets"][key].split(",",1)[1]
    pending = {}
    for (i,key),reading in third_reader.confirm(jobs,deadline-.16 if fallback else deadline).items():
        result = results[i]
        result["thirdChecks"] = result.get("thirdChecks",0)+1
        r,c = map(int,key.split(":"))
        first,second = tables[i]["cells"][r][c], result["checks"][r][c]
        item = result["decisions"][key]
        if (i,key) in fallback:
            item["passes"] += 1
            if reading in (first,second) and reading != item["value"]:
                pending[i,key] = reading
        else:
            if item.get("signRetry") and reading == second:
                # The unmodified crop must independently confirm every digit and sign.
                item.update(value=second, uncertain=True,
                            reason="An enlarged crop shows a minus sign. Verify the sign before inserting.")
            record_confirmation(item, first, second, reading)
            if item.get("targetedRetry"):
                item["uncertain"] = True
            if item.get("corroborated") and item.get("cropRepeat")==reading:
                item["crossCheck"] = reading
    retry_fallback(results,pending,deadline)


def check(request):
    cutoff = float(os.environ.get("LOCALTABLE_SCAN_DEADLINE", "inf"))
    deadline = time.monotonic() + min(TIME_BUDGET, cutoff - time.clock_gettime(time.CLOCK_MONOTONIC))
    with Image.open(BytesIO(base64.b64decode(request["scanPNG"], validate=True)), formats=["PNG"]) as source:
        if max(source.size) > MAX_EDGE:
            raise ValueError("Unexpected scan dimensions")
        if "A" in source.getbands() or "transparency" in source.info:
            background = Image.new("RGBA", source.size, "white")
            background.alpha_composite(source.convert("RGBA"))
            color = background.convert("RGB")
        else:
            color = source.convert("RGB")
        image = color.convert("L")
    recovered = None
    for recover in (geometry.recover, recover_layout):
        if time.monotonic() >= deadline:
            break
        try:
            recovered = recover(image,request)
        except (ValueError,IndexError,ArithmeticError):
            continue
        if recovered:
            break
    if recovered:
        geometry.restore_headings(image, request, recovered)
    tables = recovered or request["tables"]
    budget = [2_000_000, 5_000_000, 12, .35]
    retry_budget = [SEPARATOR_LIMIT, SEPARATOR_SECONDS]
    verification = [VERIFY_CELLS,VERIFY_SECONDS]
    results = [scan_one(table.pop("_image",image), table, deadline, budget, mask_image=image,
                        retry_budget=retry_budget,verification=verification) if time.monotonic()<deadline else None
               for table in tables]
    for table,result in zip(tables,results):
        if result and time.monotonic()<deadline:
            try:
                result["styles"] = visual_style.detect(color,table)
            except (ArithmeticError, ValueError, TypeError, IndexError):
                pass  # Incomplete geometry cannot invalidate the transcription.
    if deadline-time.monotonic() >= .25:
        corroborate(tables,results,deadline)
    if recovered:
        return {"grids":[{"cells":table["cells"], "fallback":bool(table.get("fallback")),
                         "layoutWarning":bool(table.get("layoutWarning"))} for table in tables],
                "readings":results}
    return results


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        for module in (Image, tesserocr):
            if not Path(module.__file__).resolve().is_relative_to(VENDOR):
                raise SystemExit("Local OCR requires its staged Python dependencies.")
        with tesserocr.PyTessBaseAPI(path=str(VENDOR), lang="eng") as api:
            assert "eng" in api.GetLoadedLanguages()
        print("Local Tesseract and English model ready.")
    else:
        json.dump(check(json.load(sys.stdin.buffer)), sys.stdout, separators=(",", ":"))
