"""Bounded image crops and Tesseract input for the isolated OCR worker."""
import base64
from io import BytesIO
from itertools import accumulate
from pathlib import Path
import re

from PIL import Image, ImageOps
import tesserocr

import fast_layout

VENDOR = Path(__file__).resolve().parent / "ocr-vendor"
MAX_EDGE = 4096
_PLAIN_COUNT = re.compile(r"[1-9][0-9]{1,8}")
_INK = [255] * 158 + [0] * 98


def line_reader():
    return tesserocr.PyTessBaseAPI(path=str(VENDOR), lang="eng", psm=tesserocr.PSM.SINGLE_LINE)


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


def _median(cell):
    return next(i for i,n in enumerate(accumulate(cell.histogram())) if 2*n >= cell.width*cell.height)


def gray_paper_crop(image, box, threshold=.65):
    """Suppress gray paper texture only on small, already validated cell crops."""
    x,y,right,bottom = box
    if not (8 <= right-x <= 768 and 8 <= bottom-y <= 128):
        return None
    cell = image.crop((x+2,y+2,right-2,bottom-2))
    median = _median(cell)
    if not 130 <= median <= 215:
        return None
    cutoff = int(median * threshold)
    cell = cell.point(lambda p: 255 if p > cutoff else p)
    cell = cell.resize(tuple(2*d for d in cell.size), Image.Resampling.LANCZOS)
    return ImageOps.expand(cell, border=12, fill=255)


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
    if not any(ink[:2]):
        return box
    # The standard crop trims two pixels on each side. Leave space even
    # when the final stroke ends exactly at the predicted right edge.
    if not any(ink[2:5]):
        return [x,y,right+3,bottom]
    if not any(ink[2:4]):
        return box
    for i in range(4,len(ink)-2):
        if not any(ink[i:i+3]):
            return [x,y,right+i+1,bottom]
    return box


def accounting_edges(image, boxes):
    """Move a shared edge into clear paper in a previously screened row."""
    if not (2 <= len(boxes) <= 8 and all(boxes)):
        return None
    _, top, _, bottom = boxes[0]
    height = bottom - top
    if not 12 <= height <= 72:
        return None
    aligned = [box[:] for box in boxes]
    for i, (x, y, right, foot) in enumerate(boxes):
        if (y != top or foot != bottom or not 24 <= right-x <= 512 or
                (i and boxes[i-1][2] != x)):
            return None
        if i == len(boxes)-1:
            break
        # Disregard thin lines between rows. Require a narrow, isolated
        # glyph close to each boundary and roughly half a line of space.
        cell = image.crop((x,top+3,right,bottom-3))
        ink = cell.point(_INK).getprojection()[0]
        runs = list(re.finditer(b"\x01+", bytes(ink)))
        if len(runs) < 2:
            return None
        symbol, end = runs[-1].span()
        prior = runs[-2].end()
        if (not .14*height <= end-symbol <= .7*height
                or not 2 <= len(ink)-end <= height or symbol-prior < .38*height):
            return None
        aligned[i][2] = aligned[i+1][0] = x + (prior+symbol)//2
    return aligned


def masked_header(source, box, parts):
    """A mask on either original line protects the entire stacked cell."""
    if not isinstance(parts,list) or len(parts) != 2:
        return True
    for part in parts:
        if (not isinstance(part,list) or len(part) != 4 or not all(type(v) is int for v in part)
                or not box[0] <= part[0] < part[2] <= box[2]
                or not box[1] <= part[1] < part[3] <= box[3]
                or fast_layout.redacted(source,part)):
            return True
    return False


def minus_prefix(image, box, *, fused=False):
    """Look for a thin horizontal prefix, with full margins and no gridlines."""
    if box[2] - box[0] > 512 or box[3] - box[1] > 96:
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
    # A fused digit must have an unusually long crossbar. For a currency
    # sign only measure the separate short stroke preceding it.
    width = round(height * .34)
    prefix = ink.crop((x, top, x + width, bottom)).getbbox()
    if (not prefix or prefix[3] - prefix[1] > max(2, height // 5)
            or not .35 * height <= prefix[1] <= .72 * height):
        return
    rows = range(top + prefix[1], top + prefix[3])
    length = round(.88 * height) if fused else width
    if not any(all(ink.getpixel((j, y)) for j in range(x, x + length)) for y in rows):
        return
    return cell, x, height, width, rows


def check_fused_minus(api, image, box, printed):
    """Look for a thin horizontal prefix touching the first digit in small print."""
    if not re.fullmatch(r"[0-9]{1,6}[.,][0-9]{1,4}%?", printed):
        return
    stroke = minus_prefix(image, box, fused=True)
    if not stroke:
        return
    cell, x, height, width, rows = stroke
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


def enlarged_preview(snippet):
    """Only disagreement previews made in this worker. The model sees no proposed value."""
    png = base64.b64decode(snippet.split(",",1)[1], validate=True)
    with Image.open(BytesIO(png),formats=["PNG"]) as source:
        if source.width > 384 or source.height > 96:
            raise ValueError("Oversized preview")
        cell = ImageOps.expand(source.convert("L"), 5, 255)
    return cell.resize((cell.width*4,cell.height*4), Image.Resampling.LANCZOS)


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


def _ruled_views(image, token, *, shadow=False):
    """Require a near-full-height rule and clear space on every side of the ink."""
    w, h = image.size
    median = _median(image)
    if w < 20 or h < 15 or median < (110 if shadow else 130) or (shadow and median > 235):
        return []
    mask = image.point(lambda p: 255 if p < .75 * median else 0)
    columns = mask.resize((w, 1), Image.Resampling.BOX).tobytes()
    rows = mask.resize((1, h), Image.Resampling.BOX).tobytes()

    def edge(profile, limit):
        # On gray paper a blurred line can have a fringe of weaker ink.
        # Only follow it from a measured rule and stop at the first gap.
        reach = len(profile) // 5
        cut = max((i+1 for i, p in enumerate(profile[:reach]) if p >= limit), default=0)
        if shadow and cut:
            for p in profile[cut:min(reach, cut+2)]:
                if p < 24:
                    break
                cut += 1
        return cut

    # The projections are ink coverage on a 0–255 scale. Only search
    # the outer fifth, so an interior separator cannot split two figures.
    left, right = edge(columns, 215), edge(columns[::-1], 215)
    if (not (left or right) or (token.startswith(("|", "[")) and not left)
            or (token.endswith("|") and not right)):
        return []
    top, bottom = edge(rows, 135), edge(rows[::-1], 135)
    box = (left, top, w-right, h-bottom)
    bounds = mask.crop(box).getbbox()
    if not bounds:
        return []
    x, y, end, base = bounds
    if min(x, y, w-left-right-end, h-top-bottom-base) < 1 or not 7 <= base-y <= .85*h:
        return []
    ink = image.crop((left+x-1, top+y-1, left+end+1, top+base+1))
    if ink.width > 20 * ink.height or (token.strip("| ") == "0" and not hollow_glyph(ink)):
        return []
    ink = ImageOps.autocontrast(ink)
    return [ImageOps.expand(ink.resize((round(ink.width*size/ink.height), size),
                                       Image.Resampling.LANCZOS), 10, 255) for size in (32, 42)]


def verification_views(snippet, isolated=False, *, zero=False, detached=False, ruled="", shadow=False):
    """Generate up to three alternate views without hints about the answer."""
    png = base64.b64decode(snippet.split(",",1)[1], validate=True)
    with Image.open(BytesIO(png), formats=["PNG"]) as source:
        if not (10 <= source.width <= 384 and 10 <= source.height <= 96):
            return []
        image = source.convert("L")
    if ruled:
        return _ruled_views(image, ruled, shadow=shadow)
    cell = image.crop((2,2,image.width-2,image.height-2))
    median = _median(cell)
    if median < 130:
        return []
    if detached and cell.width <= 340 and cell.height <= 48:
        # A detached dollar and the comma tail can both disappear under
        # thresholding. Keep the full grayscale row at different scales.
        return [ImageOps.expand(cell.resize((cell.width*k,cell.height*k),
                                            Image.Resampling.LANCZOS),8,255)
                for k in (2,3,4)]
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
    size = tuple(3*d for d in crop.size)
    value,confidence = recognize(api,crop.resize(size,Image.Resampling.LANCZOS))
    if value in ("–","—") and 40 <= confidence < 75:
        # Faint one-pixel strokes can break up at high magnification.
        # Accept the same glyph only after a confident binary re-read.
        binary = crop.point(lambda p: 0 if p < 158 else 255)
        retry,confidence = recognize(api,binary.resize(size,Image.Resampling.LANCZOS))
        if retry != value:
            return None
    return (value,confidence) if value in ("–","—") and confidence>=75 else None
