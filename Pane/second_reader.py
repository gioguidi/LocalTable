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
TIME_BUDGET = 5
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
    if existing and all(not t.get("estimated") for t in existing):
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
        reconstructed.append({"boxes":bounds, "cells":cells, "fallback":not lines,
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


def scan_one(image, table, deadline, budget, mask_image=None, retry_budget=None):
    bounds = table.get("boxes")
    if not bounds:
        return None
    first = table["cells"]
    fallback = table.get("fallback", False)
    recovered = table.get("recovered", False)
    checks = [[None for _ in row] for row in first]
    positions = [(r,c,box) for r,row in enumerate(bounds)
                 for c,box in enumerate(row) if box]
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
                digits = digit_crop(image, box, first[r][c], grouped, recovered) if body else None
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
                if fallback:
                    # Keep the tight crop as the primary fallback reading.
                    if not probe_grouping or rerun is None:
                        second, rerun, conf, retry_conf = rerun, second, retry_conf, conf
                    first[r][c] = rerun or ""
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
    redacted, snippets, queries = [], {}, {}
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
            cell = prepare(image, box)
            if cell is not None:
                cell.thumbnail((720,180), Image.Resampling.LANCZOS)
                queries[key] = encode(cell)
                budget[1] -= len(queries[key])
    extra = check_crops(queries, deadline)
    decisions = {}
    for r,c,meta in details:
        if meta is None:
            continue
        key = f"{r}:{c}"
        conf, rerun, retry_conf = meta
        peers = [row[c] for idx,row in enumerate(first[:300]) if idx != r and row[c]]
        neighbors = [checks[r][i] for i in (c-1,c+1) if 0 <= i < len(checks[r])]
        decisions[key] = choose(first[r][c],checks[r][c],conf,rerun,retry_conf,extra.get(key),
                                peers,neighbors,fallback)

    retry_separators(first, checks, decisions, snippets, fallback, deadline,
                     retry_budget if retry_budget is not None else [SEPARATOR_LIMIT, SEPARATOR_SECONDS])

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
            if not decision["uncertain"] or decision.get("separatorRetry") or key not in result["snippets"]:
                continue
            r,c = map(int,key.split(":"))
            a,b = tables[i]["cells"][r][c],result["checks"][r][c]
            # Crops that differ only by a detached currency symbol provide
            # little information. Prioritize digits, signs and percentages.
            if not any(ch.isdigit() for ch in a+b) or a.strip(" $£€")==b.strip(" $£€"):
                continue
            jobs[i,key] = result["snippets"][key].split(",",1)[1]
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
            record_confirmation(item, first, second, reading)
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
    tables = recovered or request["tables"]
    budget = [2_000_000, 5_000_000, 12, .35]
    retry_budget = [SEPARATOR_LIMIT, SEPARATOR_SECONDS]
    results = [scan_one(table.pop("_image",image), table, deadline, budget, mask_image=image,
                        retry_budget=retry_budget) if time.monotonic()<deadline else None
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
    if sys.argv[1:] == ["--enlarge"]:
        # A tiny single grid benefits from larger text in both readers.
        # Multi-table recovery maps the enlarged lines to the original crops.
        with Image.open(BytesIO(sys.stdin.buffer.read()),formats=["PNG"]) as img:
            if max(img.size) <= 800 and img.getexif().get(274,1) == 1:
                factor = fast_layout.enlargement(img.convert("L"))
                if factor > 1:
                    img.convert("RGBA").resize((factor*img.width,factor*img.height),
                        Image.Resampling.LANCZOS).save(sys.stdout.buffer,format="PNG",compress_level=1)
    elif sys.argv[1:] == ["--self-test"]:
        for module in (Image, tesserocr):
            if not Path(module.__file__).resolve().is_relative_to(VENDOR):
                raise SystemExit("Local OCR requires its staged Python dependencies.")
        with tesserocr.PyTessBaseAPI(path=str(VENDOR), lang="eng") as api:
            assert "eng" in api.GetLoadedLanguages()
        print("Local Tesseract and English model ready.")
    else:
        json.dump(check(json.load(sys.stdin.buffer)), sys.stdout, separators=(",", ":"))
