"""Read Vision's cell crops with the bundled Tesseract model, in memory only."""
import base64
from io import BytesIO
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
from choose_reading import choose
# Runs in a short-lived, isolated Python process. No user site packages or downloads.
sys.path.insert(0, str(VENDOR))
from PIL import Image, ImageOps
import tesserocr
import fast_layout
import amount_rows
import annual_grid
import body_grid
import ink_grid
import physical_grid
import layout_choice
import source_layout
import statement_grid
import table_structure
import row_alignment
import recover_layout as geometry
import finance
import visual_style
import ocr_crops as crops
import ocr_verification as verify

# Leave time for the service to return partial results on a very large scan.
TIME_BUDGET = 6.4


def check_crops(queries, deadline):
    """One bounded batch in Vision's fast text mode, skipping missing or slow results."""
    seconds = min(1.4, deadline - time.monotonic())
    if not queries or seconds < .15:
        return {}
    try:
        response = subprocess.run([str(HERE / "bin/LocalTableOCR"), "recheck"],
            input=json.dumps({"crops":list(queries.values())}).encode(),
            capture_output=True, check=True, timeout=seconds)
        texts = json.loads(response.stdout)["texts"]
        if len(texts) == len(queries):
            return {key: record["text"] for key, record in zip(queries, texts)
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
    # Ink alone cannot distinguish a heading from a wrapped row label.
    headings = [(x,y) for text,x,y in lines if text.rstrip().endswith(":")
                and any(ch.isalpha() for ch in text)] if len(lines) <= 2000 else []
    grids = fast_layout.detect(image, headings=headings)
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
        # Agreement on individual crops cannot verify a reconstructed grid.
        # Only restore_headings can certify the complete geometry.
        reconstructed.append({"boxes":bounds, "cells":cells, "fallback":not lines, "layoutWarning":True,
                              "estimated":True, "recovered":True})
    return reconstructed


def _read_cells(image, table, deadline, source):
    """Collect original and alternate readings, withholding masked cells."""
    bounds = table["boxes"]
    first = table["cells"]
    fallback = table.get("fallback", False)
    recovered = table.get("recovered", False)
    checks = [[None for _ in row] for row in first]
    if not fallback and not recovered and source is image:
        for r,row in enumerate(first):
            if verify.accounting_amounts(row) and time.monotonic() < deadline:
                # No edge may move across a mask. Screen the original row,
                # then check the adjusted bounds again before recognition.
                if any(fast_layout.redacted(source,box) for box in bounds[r][1:]):
                    continue
                aligned = crops.accounting_edges(source, bounds[r][1:])
                if aligned:
                    bounds[r][1:] = aligned
    positions = [(r,c,box) for r,row in enumerate(bounds)
                 for c,box in enumerate(row) if box]
    sign_retries, heading_retries = {}, {}

    # Tesseract releases the GIL. Each thread owns its own OCR instance.
    def batch(items):
        details = []
        with crops.line_reader() as api:
            for r,c,box in items:
                if time.monotonic() > deadline:
                    break
                body = not fallback and r > 0 and c > 0 and not table.get("_textured")
                grouped = body and bool(verify.STATEMENT_INTEGER.fullmatch(first[r][c]))
                # Extending a crop can join a censor bar to nearby print.
                # A mask detected at either width must survive the change.
                masked = fast_layout.redacted(source, box)
                parts = None
                if r == 0 and c and table.get("_headerParts"):
                    headers = table["_headerParts"]
                    if isinstance(headers,list) and c <= len(headers):
                        parts = headers[c-1]
                    masked = masked or crops.masked_header(source, box, parts)
                if (not masked and body and not recovered and c == len(first[r])-1
                        and re.fullmatch(r"[(+−-]?(?:[$£€¥·] ?)?[0-9][0-9.,'’ ]{0,28}[0-9]%?\)?", first[r][c])):
                    wider = crops.right_margin(image, box)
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
                currency = body and amount.startswith("S ") and verify.GROUPED.fullmatch(amount[2:])
                if (probe_grouping and r > table.get("_captionRows",0)) or small or currency:
                    digits = crops.small_print(image, box)
                if digits is None and body:
                    digits = crops.digit_crop(image, box, first[r][c], grouped, recovered)
                if digits is not None:
                    crop = digits
                elif c and table.get("_textured"):
                    crop = geometry.printed_crop(image, box)
                elif recovered and not probe_grouping:
                    crop = crops.alternate(image, box)
                else:
                    crop = crops.prepare(image, box)
                    if crop is None and not probe_grouping:
                        continue
                if parts:
                    # A date can span two lines. Keep it in one header cell.
                    second, conf = geometry.read_header(api, image, parts, crops.recognize, crops.prepare)
                else:
                    second, conf = crops.recognize(api, crop)
                if second is None and not probe_grouping:
                    if fallback:
                        first[r][c] = ""
                    continue
                rerun, retry_conf = None, 0
                if (first[r][c] != second or fallback) and time.monotonic() < deadline:
                    if probe_grouping:
                        other = crops.small_print(image, box, fallback_view=True) if digits is not None else None
                        if other is None:
                            other = crops.alternate(image, box, grouped=bool(verify.GROUPED.fullmatch(second or "")))
                    else:
                        other = crops.prepare(image, box) if recovered else crops.alternate(image, box)
                    rerun, retry_conf = crops.recognize(api, other)
                # A blank or weak letter fragments can be paper texture.
                # Require the whole observed decimal amount, sign and currency.
                if (body and not recovered and (second == "" or verify.paper_noise(second,conf))
                        and re.fullmatch(r"(\()?\$? ?(?:\d+|\d{1,3}(?:,\d{3})+)\.\d{1,2}(?(1)\))",first[r][c])
                        and (not rerun or rerun == first[r][c] or
                             (retry_conf < 40 and not re.search(r"\d",rerun)))
                        and time.monotonic() < deadline):
                    paper = crops.gray_paper_crop(image, box)
                    if paper is not None:
                        probe, score = crops.recognize(api, paper)
                        # A borderline exact match may benefit from retaining
                        # fainter ink. Never retry past a conflicting reading.
                        if (probe == first[r][c] and 60 <= score < 80
                                and time.monotonic() < deadline):
                            probe, score = crops.recognize(api, crops.gray_paper_crop(image,box,.70))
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
                        probe, score = crops.recognize(api,ink.resize(tuple(3*d for d in ink.size),
                                                              Image.Resampling.LANCZOS))
                        if (probe=="0" and score>=85 and rerun==probe and retry_conf>=70
                                and second!="-"):
                            second,conf = probe,score
                        elif probe=="-" and score>=75 and "-" in (second,rerun):
                            second,rerun,conf = probe,probe,score
                if (not fallback and not first[r][c]
                        and (second in ("—-","–-","——") or (second in ("—","–") and conf < 72))
                        and not any(ch.isdigit() for ch in (rerun or "")) and time.monotonic()<deadline):
                    dash = crops.confirmed_dash(api,image,box)
                    if dash:
                        second,conf = dash
                if fallback:
                    # Keep the tight crop as the primary fallback reading.
                    if not probe_grouping or rerun is None:
                        second, rerun, conf, retry_conf = rerun, second, retry_conf, conf
                    first[r][c] = rerun or ""
                if (body and second == rerun == "-" + first[r][c] and conf >= 70 and retry_conf >= 85
                        and re.fullmatch(r"[$€£¥][0-9]{1,8}[.,][0-9]{2}", first[r][c])
                        and crops.minus_prefix(image, box)):
                    sign_retries[f"{r}:{c}"] = second
                elif (body and second and second == first[r][c] and conf < 86
                        and len(sign_retries) < 4 and time.monotonic() < deadline):
                    signed = crops.check_fused_minus(api, image, box, second)
                    if signed:
                        sign_retries[f"{r}:{c}"] = second
                        rerun, retry_conf = second, conf
                        second, conf = signed
                if (not fallback and not c and r > 1 and second and second != first[r][c]
                        and not any(first[0][1:]) and any(first[r][1:]) and time.monotonic() < deadline):
                    probe = verify.repeated_heading(api, image, box, first[0][0], first[r][c], second)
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
    return checks, details, sign_retries, heading_retries


def _decisions(table, checks, details, extra, short, sign_retries, heading_retries):
    """Reconcile disagreements, retaining any earlier reading for review."""
    first = table["cells"]
    fallback = table.get("fallback", False)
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
                                peers,neighbors,fallback,heading=first[0][0] if r and c else "")
        verify.check_review_conflict(decisions[key], first[r][c], checks[r][c], extra.get(key),
                                     rerun if retry_conf >= 85 else None)
        if r == 0 and c and table.get("_headerParts"):
            geometry.prefer_header(decisions[key], first[r][c], checks[r][c])
        if key in heading_retries and checks[0][0] == first[0][0] == heading_retries[key]:
            previous = checks[r][c]
            checks[r][c] = heading_retries[key]
            decisions[key].update(value=checks[r][c], uncertain=True, previousCheck=previous,
                                  passes=decisions[key]["passes"]+1,
                                  reason="A wider crop matches the printed section heading. Check this label.")
        if key in sign_retries and sign_retries[key] == checks[r][c]:
            decisions[key].update(value=checks[r][c], uncertain=True, signRetry=True,
                                  reason="Both crops show a leading minus stroke. Check the sign.")
        elif key in sign_retries:
            decisions[key].update(value=first[r][c], uncertain=True, signRetry=True,
                                  previousCheck=sign_retries[key],
                                  reason="A spaced crop shows a possible minus sign. Check the original.")
        if key in short and checks[r][c] == meta[1]:
            decisions[key].update(previousCheck=rerun, uncertain=True)
    if not fallback:
        verify.confirm_accounting(first, checks, decisions, details)
        verify.prefer_grid_amount(table, checks, decisions, extra)
    return decisions


def scan_one(image, table, deadline, budget, mask_image=None, retry_budget=None, verification=None):
    bounds = table.get("boxes")
    if not bounds:
        return None
    first = table["cells"]
    fallback = table.get("fallback", False)
    recovered = table.get("recovered", False)
    source = mask_image if mask_image is not None else image
    checks, details, sign_retries, heading_retries = _read_cells(image, table, deadline, source)
    redacted, snippets, queries, short = [], {}, {}, set()
    for r,c,meta in details:
        key = f"{r}:{c}"
        if meta is None:
            redacted.append(key)
            continue
        box = bounds[r][c]
        if budget[0] > 0 and time.monotonic()<deadline:
            preview = source.crop(tuple(box))
            preview.thumbnail((384,96),Image.Resampling.LANCZOS)
            snippets[key] = "data:image/png;base64," + crops.encode(preview)
            budget[0] -= len(snippets[key])
        if (len(queries)<60 and budget[1]>0 and time.monotonic()<deadline
                and (first[r][c] and checks[r][c] or meta[1] != checks[r][c])):
            if (not fallback and not recovered and
                    verify.short_retry(first,r,c,checks[r][c],*meta)):
                short.add(key)
                cell = crops.alternate(image, box)
            else:
                cell = crops.prepare(image, box)
            if cell is not None:
                cell.thumbnail((720,180), Image.Resampling.LANCZOS)
                queries[key] = crops.encode(cell)
                budget[1] -= len(queries[key])
    variants = {}
    if verification is not None and not fallback:
        variants = verify.read_variants(first, checks, snippets, queries, budget, verification, deadline,
                                        ruled=not (recovered or table.get("estimated") or table.get("layoutWarning")))
    extra = check_crops(queries, deadline)
    decisions = _decisions(table, checks, details, extra, short, sign_retries, heading_retries)

    if retry_budget is None:
        retry_budget = [verify.SEPARATOR_LIMIT, verify.SEPARATOR_SECONDS]
    verify.retry_separators(first, checks, decisions, snippets, fallback, deadline, retry_budget)

    if variants:
        confidence = {f"{r}:{c}":meta[0] for r,c,meta in details if meta}
        verify.verify_disputes(first,checks,decisions,variants,extra,confidence)
        start = time.monotonic()
        verify.isolated_strokes(first,checks,decisions,variants,queries,extra,min(start+verification[1]+.3,deadline-.20))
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
                crop = crops.alternate(image,bounds[r][c])
                if crop is None:
                    continue
                # Restore thin edges (decimal points, parentheses and minus signs).
                crop = ImageOps.autocontrast(crop)
                readings[r,c] = crops.recognize(api,crop)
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


def _review_row(image, table, result, budget):
    """Keep a single comparison anchored at the two ends of the amount block."""
    rows = table["cells"]
    first = row_alignment.first_amount(rows)
    if first is None:
        return
    last = len(rows) - 1 - row_alignment.first_amount(rows[::-1])
    _preview_row(image, table, result, budget, first, "reviewRow")
    if last > first:
        _preview_row(image, table, result, budget, last, "reviewLastRow")


def _preview_row(image, table, result, budget, i, name):
    result[name] = i
    if result.get("redacted") or table.get("redacted") or budget[0] <= 0:
        return
    boxes = table.get("boxes") or []
    if i >= len(boxes) or not boxes[i] or not all(boxes[i]):
        return
    left, top, right, bottom = zip(*boxes[i])
    rect = [min(left), min(top), max(right), max(bottom)]
    if (not (0 <= rect[0] < rect[2] <= image.width and 0 <= rect[1] < rect[3] <= image.height)
            or fast_layout.redacted(image, rect)):
        return
    preview = image.crop(tuple(rect))
    if fast_layout.solid_bar(preview):
        return
    preview.thumbnail((960, 128), Image.Resampling.LANCZOS)
    encoded = "data:image/png;base64," + crops.encode(preview)
    if len(encoded) <= min(budget[0], 200_000):
        budget[0] -= len(encoded)
        result[name + "Crop"] = encoded


def _layout(image, request, deadline):
    """Use one supported physical grid or fall back to the existing proposals."""
    if time.monotonic() + 1.4 < deadline:
        try:
            physical = annual_grid.propose(image, request) or body_grid.propose(image, request)
            if physical and time.monotonic() + 1 < deadline:
                return [physical], None, False
        except (ValueError, TypeError, IndexError, KeyError, ArithmeticError, OSError):
            pass
    # Capture positioned text and spans before any legacy repair can change them.
    evidence = None
    if time.monotonic() + 1.4 < deadline:
        try:
            evidence = source_layout.observe(image, request)
        except (ValueError, TypeError, IndexError, KeyError, ArithmeticError, OSError):
            pass
    recovered = None
    for recover in (geometry.recover, recover_layout):
        if time.monotonic() >= deadline:
            break
        try:
            recovered = recover(image,request)
        except (ValueError,IndexError,ArithmeticError):
            continue
        if not recovered:
            continue
        if len(recovered) == 1 and recovered[0].get("_headerParts"):
            # Each stacked date has two mask and verification crops tied
            # to row zero. A new layout would invalidate those coordinates.
            return recovered, None, False
        if (recover is recover_layout and len(recovered) == 1
                and len(recovered[0]["cells"][0]) == 2 and time.monotonic() + 1.4 < deadline):
            try:
                preserved = annual_grid.propose(image, request, collapsed=recovered[0]["cells"])
                if preserved and time.monotonic() + 1 < deadline:
                    return [preserved], None, False
            except (ValueError, TypeError, IndexError, KeyError, ArithmeticError, OSError):
                pass
        break
    if recovered:
        geometry.restore_headings(image, request, recovered)
    if image.width * image.height <= 4_000_000 and time.monotonic() + 1 < deadline:
        tables = recovered or request["tables"]
        candidate = statement_grid.single_period(image, request, tables)
        if not candidate:
            candidate = table_structure.propose(image, request, tables, deadline)
        if candidate:
            recovered = [candidate]
        # Only refine a supported draft. Each refinement keeps a review
        # requirement and can fail independently without losing the grid.
        def compare_grids(image, request, current):
            return table_structure.choose_grid(image, request, current, tables)

        for refine in (table_structure.aligned_periods, statement_grid.refine_periods,
                       statement_grid.align_rows, compare_grids, geometry.item_columns,
                       statement_grid.restore_rows, table_structure.ruled_photo,
                       table_structure.financial_grid, statement_grid.reconstruct_schedule,
                       geometry.leading_rows, row_alignment.align, ink_grid.propose):
            if time.monotonic() + 1 >= deadline:
                break
            try:
                adjusted = refine(image, request, recovered or tables)
            except (ValueError, TypeError, IndexError, KeyError, ArithmeticError):
                continue
            if adjusted:
                recovered = [adjusted]
    # Rebuild only before verification. When a column changes, every crop
    # and financial check must run against the new coordinates.
    rebuilt = None
    if time.monotonic() + 1.4 < deadline:
        try:
            rebuilt = amount_rows.rebuild(image, request, recovered or request["tables"])
        except (ValueError, TypeError, IndexError, KeyError, ArithmeticError, OSError):
            pass
        if rebuilt and time.monotonic() + 1 < deadline:
            recovered = [rebuilt]
    if recovered and time.monotonic() + 1.4 < deadline:
        try:
            preserved = layout_choice.preserve_rows(image, request, recovered)
            if preserved and time.monotonic() + 1 < deadline:
                return [preserved], None, False
        except (ValueError, TypeError, IndexError, KeyError, ArithmeticError, OSError):
            pass
    tables = recovered or request["tables"]
    original_pixels = len(tables) == 1 and "_image" not in tables[0] and tables[0] is not rebuilt
    return recovered, evidence, original_pixels


def check(request):
    cutoff = float(os.environ.get("LOCALTABLE_SCAN_DEADLINE", "inf"))
    deadline = time.monotonic() + min(TIME_BUDGET, cutoff - time.clock_gettime(time.CLOCK_MONOTONIC))
    with Image.open(BytesIO(base64.b64decode(request["scanPNG"], validate=True)), formats=["PNG"]) as source:
        if max(source.size) > crops.MAX_EDGE:
            raise ValueError("Unexpected scan dimensions")
        if "A" in source.getbands() or "transparency" in source.info:
            background = Image.new("RGBA", source.size, "white")
            background.alpha_composite(source.convert("RGBA"))
            color = background.convert("RGB")
        else:
            color = source.convert("RGB")
        image = color.convert("L")
    recovered, evidence, original_pixels = _layout(image, request, deadline)
    tables = recovered or request["tables"]
    if original_pixels and time.monotonic() + 1.4 < deadline:
        try:
            proposal = physical_grid.propose(image, request, tables, time.monotonic()+.4)
            if proposal and time.monotonic()+1 < deadline:
                recovered = tables = [proposal]
                original_pixels = False  # Do not layer a second heading revision on this grid.
        except (ValueError, TypeError, IndexError, KeyError, ArithmeticError, RuntimeError, OSError):
            pass
    budget = [2_000_000, 5_000_000, 12, .35]
    retry_budget = [verify.SEPARATOR_LIMIT, verify.SEPARATOR_SECONDS]
    verification = [verify.VERIFY_CELLS,verify.VERIFY_SECONDS]
    results = [scan_one(table.pop("_image",image), table, deadline, budget, mask_image=image,
                        retry_budget=retry_budget,verification=verification) if time.monotonic()<deadline else None
               for table in tables]
    if deadline-time.monotonic() >= .25:
        verify.corroborate(tables,results,deadline)
        verify.review_grid_amounts(tables, results, deadline, verification)
    if original_pixels and time.monotonic() + .65 < deadline:
        # A heading revision cannot suppress a digit check or change its crop.
        until = time.monotonic()+.35
        revision = None
        try:
            revision = source_layout.choose(image, request, tables, evidence, results[0], until)
        except (ValueError, TypeError, IndexError, KeyError, ArithmeticError, RuntimeError, OSError):
            pass
        if not revision:
            try:
                revision = layout_choice.choose(image, request, tables, results[0], until)
            except (ValueError, TypeError, IndexError, KeyError, ArithmeticError, RuntimeError, OSError):
                pass
        if revision:
            table, checked = revision
            if table is not tables[0]:
                recovered = tables = [table]
            results = [checked]
    for table,result in zip(tables,results):
        if result and time.monotonic()<deadline:
            if table.get("recovered") or table.get("layoutWarning"):
                try:
                    _review_row(image, table, result, budget)
                except (ArithmeticError, TypeError, ValueError, IndexError, OSError):
                    pass  # Keep the checked cells and masks even if a preview fails.
            try:
                result["styles"] = visual_style.detect(color,table)
            except (ArithmeticError, ValueError, TypeError, IndexError):
                pass  # Incomplete geometry cannot invalidate the transcription.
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
