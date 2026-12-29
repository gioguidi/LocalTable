"""Bounded OCR retries and independent confirmations for disputed cells."""
from itertools import islice
import re
import time

from PIL import Image
import tesserocr

from choose_reading import record_confirmation
import finance
import ocr_crops as crops
import third_reader

SEPARATOR_LIMIT = 12
SEPARATOR_SECONDS = .30

# One additional allowance across all tables. Repeated readings from the
# same model count as stability evidence only, never as independent votes.
VERIFY_CELLS = 24
VERIFY_SECONDS = .95

GROUPED = re.compile(r"[1-9][0-9]{0,2}(?:,[0-9]{3}){1,4}")
STATEMENT_INTEGER = re.compile(r"(\()?" + GROUPED.pattern + r"(?(1)\))")
_PRINTED = re.compile(r"(?:\$ *|S\$? +)?([1-9][0-9]{0,2}(?:[.,][0-9]{3}){1,4}|[1-9][0-9]{3,14})")


def paper_noise(text, confidence):
    """Low-confidence letter fragments. Never discard a digit, sign or currency."""
    return bool(confidence < 40 and re.fullmatch(r"[A-Za-z ]{5,80}",text)
                and len(text.split()) >= 2 and not finance._units(text))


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


def accounting_amounts(row):
    """Recognize a run of detached dollar signs grouped with the preceding amounts."""
    if not (3 <= len(row) <= 9 and row[1].startswith("$") and row[1].endswith(" $")
            and all(s.endswith(" $") for s in row[1:-1])):
        return None
    amounts = [s.removesuffix(" $") for s in row[1:-1]] + [row[-1]]
    amounts[0] = amounts[0][1:].lstrip()
    return amounts if all(GROUPED.fullmatch(s) for s in amounts) else None


def confirm_accounting(first, checks, decisions, details):
    """Require the entire row to retain its printed digits and dollar marks."""
    scores = None
    for r, row in enumerate(first):
        amounts = accounting_amounts(row)
        if not amounts or not all(s and s.startswith("$") and s[1:].lstrip() == value
                                  for s,value in zip(checks[r][1:], amounts)):
            continue
        if scores is None:
            scores = {(i,c):meta[0] for i,c,meta in details if meta}
        if any(scores.get((r,c),0) < 80 for c in range(1,len(row))):
            continue
        for c in range(1,len(row)):
            decisions[f"{r}:{c}"].update(value=checks[r][c], uncertain=True, targetedRetry=True,
                reason="The crops show a dollar sign before each amount. Check the column edges.")


def prefer_grid_amount(table, checks, decisions, extra):
    """Two readers of the same crop can both include a vertical table rule."""
    if any(table.get(flag) for flag in ("fallback", "estimated", "recovered", "layoutWarning")):
        return
    first = table["cells"]

    def amount(text):
        return finance.parse(text, finance.US) or finance.parse(text, finance.IT)

    for key, item in decisions.items():
        crop = item["value"]
        if "|" not in crop or extra.get(key) != crop:
            continue
        r, c = map(int, key.split(":"))
        original = first[r][c]
        # A leading currency symbol may touch the first digit in the crop.
        # Compare both spacings, but select only the original printed reading.
        attached = re.sub(r"^([$€£¥]) (?=[0-9])", r"\1", original)
        if (not r or not c or crop != checks[r][c]
                or not any(crop in ("| " + v, v + " |") for v in (original, attached))
                or not amount(original) or finance.IDS.fullmatch(finance.label(first[0][c]))
                or finance.IDS.fullmatch(finance.label(first[r][0]))):
            continue
        peers = [row[c] for i, row in enumerate(first[1:301], 1) if i != r and row[c]]
        if sum(bool(amount(p)) for p in peers) >= max(2, .6 * len(peers)):
            item.update(value=original, uncertain=True, targetedRetry=True,
                        reason="Both crops include a possible gridline. Check the number against the picture.")


def separator_choice(a, b, chosen, crop, fallback):
    """Return a printed reading, never a string with inferred punctuation."""
    if not crop or chosen not in (a,b) or max(map(len, (a,b,chosen,crop))) > 64:
        return None
    # A right-clipped crop can corroborate the punctuation of an intact
    # independent reading. Never append a parenthesis to an OCR string.
    if chosen.startswith("("):
        if (not fallback and chosen == b and a.startswith("(") and a.endswith(")")
                and GROUPED.fullmatch(a[1:-1]) and b == a[:-1].replace(",", ".")
                and crop in (a, a[:-1])):
            return a
        return None
    # Only a leading dollar mark is supported here. Reject other signs,
    # units, digit gaps, footnotes, split amounts and leading zeroes.
    reading = _PRINTED.fullmatch(crop)
    if not reading or "S" in crop or not GROUPED.fullmatch(reading[1]):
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
                if GROUPED.fullmatch(amount):
                    groups.add(amount)
                elif GROUPED.fullmatch(amount.replace(".", ",")):
                    dots += 1
        if len(groups) >= max(2, 3*dots):
            yield key,r,c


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
        with crops.line_reader() as api:
            for key,r,c in targets:
                if time.monotonic() >= until:
                    break
                allowance[0] -= 1
                text, score = crops.recognize(api, crops.enlarged_preview(snippets[key]))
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
    probe, score = crops.recognize(api, crop.resize((crop.width*2, crop.height*2), Image.Resampling.LANCZOS))
    if probe == heading and score >= 80:
        return probe


def detached_mark(first, second):
    """A bare grouped number and the same digits under a separate symbol."""
    if not second or not GROUPED.fullmatch(first):
        return False
    prefix, _, amount = second.partition(" ")
    return prefix in ("$", "S", "S$") and amount in (first, first.replace(",", "."))


def _ruled_amount(first, r, c, crop):
    """Only retry a single amount that is already visible between possible rules."""
    if ("|" not in crop or not r or finance.IDS.fullmatch(finance.label(first[0][c]))
            or finance.IDS.fullmatch(finance.label(first[r][0]))):
        return None
    original = first[r][c]
    amount = crop.removeprefix("|").removesuffix("|").strip()
    if original:
        # The ordinary detached-gridline case is already handled by prefer_grid_amount.
        if (amount != original.replace("$ ", "$", 1) or crop in ("| " + original, original + " |")
                or not re.fullmatch(r"[$€£¥]?[0-9][0-9.,]*", amount)
                or not (finance.parse(amount, finance.US) or finance.parse(amount, finance.IT))):
            return None
    elif not re.fullmatch("[0-9]", amount):
        return None
    peers = [row[c] for i, row in enumerate(first[1:81], 1) if i != r and row[c]]
    if len(peers) >= (1 if original else 2) and all(
            finance.parse(p, finance.US) or finance.parse(p, finance.IT) for p in peers):
        return amount
    return None


def _dollar_pair(a, b):
    # The only tolerated difference is the stroke through the leading S.
    return (a.startswith("S ") and b == "$" + a[1:] and len(a) <= 24
            and re.fullmatch(r"S (?:0|[1-9][0-9]{0,2}(?:,[0-9]{3}){0,3})(?:\.[0-9]{1,2})?", a))


def read_variants(first, checks, snippets, queries, budget, allowance, deadline, *, ruled=False):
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
            a,b = first[r][c], checks[r][c]
            if max(len(a),len(b)) > 48 or a.strip() == b.strip():
                continue
            grid = ruled and _ruled_amount(first, r, c, b)
            if not r or (not c and not grid):
                continue
            isolated = not a and (b=="0" or re.fullmatch(r"\([IiLl]{1,3}\)",b))
            if not isolated and (not any(ch.isdigit() for ch in a+b)
                    or (a.strip(" $€£")==b.strip(" $€£") and a.count("$")+b.count("$")<=1)):
                continue
            if isolated and b == "0" and (
                    not any(finance.parse(s,finance.US) for s in first[r][1:16])
                    or sum(bool(finance.parse(row[c],finance.US)) for row in first[:80])<3):
                continue
            views = crops.verification_views(snippet, ruled=b) if grid else []
            if not views:
                if not c:
                    continue
                grid = False
                views = crops.verification_views(snippet,isolated,zero=b=="0",detached=detached_mark(a,b))
            if len(views)<2:
                continue
            if a.count("$")==2 and " $ " in a:
                views.insert(0,crops.enlarged_preview(snippet))
            elif _dollar_pair(a, b):
                # If the first two crops disagree, also keep the full height
                # of a faint currency stroke. The shared retry budget applies.
                views.append(crops.enlarged_preview(snippet))
            jobs[key] = views
            if len(queries)<90 and budget[1]>0:
                # An independent pass on the same pixels. Share the existing
                # batch and byte budget, preserving the initial queries.
                png = crops.encode(views[1 if isolated else 0])
                if len(png)<=budget[1]:
                    queries[("ruled/" if grid else "variant/")+key] = png
                    budget[1] -= len(png)
        if not jobs or time.monotonic()>=until:
            return {}
        found = {}
        with crops.line_reader() as api:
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
                    votes.append(crops.recognize(api,view))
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
        ruled = extra.get("ruled/"+key)
        independent = extra.get("variant/"+key)
        item["passes"] += len(votes)+int(independent is not None or ruled is not None)
        check_review_conflict(item, a, b, independent, ruled,
                              *(text for text, score in votes if score >= 85))
        repeated = next((text for text,score in votes if text and score>=85
                        and sum(v==text and s>=75 for v,s in votes)>=2
                        and not any(v and v!=text and s>=85 for v,s in votes)),None)
        if repeated and "previousCheck" not in item:
            if ruled == repeated == _ruled_amount(first, r, c, b):
                reason = "Two readers agree inside the gridlines. Check the amount against the picture."
                if not a:
                    replace_check(checks, decisions, r, c, repeated, reason)
                elif item["value"] != a:
                    item.update(value=a, uncertain=True, targetedRetry=True, reason=reason)
            elif (item["value"] == a and repeated == b and _dollar_pair(a,b)
                    and independent in (None, b) and not item.get("contested")
                    and not finance.IDS.fullmatch(finance.label(first[0][c]))
                    and not finance.IDS.fullmatch(finance.label(first[r][0]))
                    and not any(finance._units(text) - {"USD"} for text in
                                (first[0][c], checks[0][c], *first[r], *checks[r]) if text)
                    and any(i and i != c and v and v.startswith("$ ") and finance.parse(v,finance.US)
                            for i,v in enumerate(checks[r]))):
                item.update(value=b, uncertain=True, targetedRetry=True,
                            reason="The enlarged crops show a dollar sign. Check the printed currency.")
            elif (a == repeated+" $" and b == repeated and
                    re.fullmatch(r"\$ ?[1-9][0-9]{0,2}(?:,[0-9]{3}){1,4}",b)):
                item.update(value=b,uncertain=True,targetedRetry=True,
                            reason="The crop shows a single dollar mark. Check the neighboring column.")
            elif (repeated == "$ "+a and detached_mark(a,b) and len(first[r]) <= 64
                    and finance._us_context(first)
                    and not finance.IDS.fullmatch(finance.label(first[r][0]))
                    and not any(finance._units(v)-{"USD"} for v in first[r])
                    and any(i and i != c and v and v.startswith("$ ") for i,v in enumerate(checks[r]))):
                replace_check(checks,decisions,r,c,repeated,
                              "Two full-width crops show a dollar sign. Check the printed unit.")
            elif (a == repeated == independent and GROUPED.fullmatch(a)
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


def _equation_cells(first, result):
    # Both digit retries run after reconciliation. Never invalidate a reported check.
    rows = finance.selected(first, result["decisions"])
    masks = {int(k.split(":")[0]) for k in result.get("redacted",())}
    return {(r,c) for eq in finance.relations(rows,masks) for r,c,_ in eq}


def _digit_pair(a, b):
    """One glyph confused consistently, with the rest of the amount unchanged."""
    if not (2 <= len(a) == len(b) <= 24):
        return False
    if not all(re.fullmatch(r"(?:[$€£¥] ?)?[0-9][0-9.,]*%?", v)
               and not re.fullmatch(r"(19|20)[0-9]{2}", v) and finance.parse(v,finance.US)
               for v in (a,b)):
        return False
    differences = {(x,y) for x,y in zip(a,b) if x != y}
    return (len(differences) == 1 and all(x.isdigit() and y.isdigit() for x,y in differences)
            and any(x == y and x.isdigit() for x,y in zip(a,b)))


def _amount_context(first, checks, header, r, c):
    if len(first[r]) > 2:
        return any(j and j != c and finance.parse(v, finance.US) for j,v in enumerate(first[r][:64]))
    # With no adjacent amount, require a matching row label and two
    # distinct amounts in other labeled rows below the heading.
    label = first[r][0]
    if checks[r][0] != label or not any(ch.isalpha() for ch in label):
        return False
    amounts = {abs(p[0]) for i,row in enumerate(first[:301]) if i > header and i != r
               and row[0] and (p := finance.parse(row[c], finance.US))}
    return len(amounts) >= 2


def _digit_views(tables, results, jobs, deadline):
    """Give the third reader a larger view in its existing slot, with no answer hint."""
    retries = set()
    until = min(deadline-.35, time.monotonic()+.05)
    if not jobs or len(tables) != 1 or time.monotonic() >= until:
        return retries
    table, result = tables[0], results[0]
    first = table["cells"]
    # A layout warning still requires review. It does not change the pixels
    # of an original cell. Only enlarge crops from intact, native grids.
    if (len(first)*len(first[0]) > 4096 or result.get("redacted")
            or any(table.get(flag) for flag in ("fallback","recovered","estimated"))
            or any(None in row for row in result["checks"])):
        return retries
    protected = None
    header = finance._header_index(first)
    size = sum(map(len, jobs.values()))
    for i,key in jobs:
        if len(retries) >= 8 or time.monotonic() >= until:
            break
        r,c = map(int,key.split(":"))
        a,b = first[r][c], result["checks"][r][c]
        item = result["decisions"][key]
        if (r <= header or not c or item["value"] != b or not _digit_pair(a, b)
                or "previousCheck" in item or any(item.get(k) for k in
                    ("targetedRetry", "signRetry", "reviewConflict", "cropConfirmed", "crossCheck"))
                or not _amount_context(first, result["checks"], header, r, c)
                or any(finance.IDS.fullmatch(finance.label(v)) for grid in (first, result["checks"])
                       for v in (grid[header][c], grid[r][0]))):
            continue
        if protected is None:
            protected = _equation_cells(first, result)
            protected.update((y,x) for eq in finance.row_totals(first, header) for y,x,_ in eq)
        if (r,c) in protected:
            continue
        try:
            views = crops.verification_views(result["snippets"][key])
            if not views or views[-1].width > 1024 or views[-1].height > 320:
                continue
            png = crops.encode(views[-1])
        except (OSError, ValueError, IndexError):
            continue
        delta = len(png)-len(jobs[i,key])
        if (len(png) <= third_reader.MAX_BASE64 and size+delta <= third_reader.MAX_BYTES
                and time.monotonic() < until):
            jobs[i,key] = png
            retries.add((i,key))
            size += delta
    return retries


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
            if (not c or not GROUPED.fullmatch(a) or not GROUPED.fullmatch(b)
                    or len(a) != len(b) or sum(x!=y for x,y in zip(a,b)) != 1
                    or decision["value"] not in (a,b)):
                continue
            if protected is None:
                protected = _equation_cells(first, result)
            if (r,c) not in protected:
                yield i,key


def retry_fallback(results, pending, deadline):
    """Only switch existing choices if an independent and a larger crop agree."""
    start = time.monotonic()
    until = min(deadline, start+.24)
    if not pending or until-start < .12:
        return
    try:
        with crops.line_reader() as api:
            for (i,key),reading in pending.items():
                if time.monotonic() >= until:
                    break
                item = results[i]["decisions"][key]
                text,score = crops.recognize(api, crops.enlarged_preview(results[i]["snippets"][key]))
                item["passes"] += 1
                if text == reading and score >= 90 and time.monotonic() < until:
                    if item.get("contested"):
                        # Earlier crop evidence applied to the other reading.
                        for flag in ("cropConfirmed", "cropRepeat", "crossCheck", "corroborated"):
                            item.pop(flag, None)
                        item.update(targetedRetry=True, reviewConflict=True)
                    else:
                        item["fallbackDigitRetry"] = True
                    item.update(value=reading, uncertain=True,
                                reason="PP-OCRv5 and a larger crop agree. Verify the digit in the image.")
    except (RuntimeError, OSError, ValueError):
        pass  # Optional work cannot invalidate the original OCR.


def _review_pair(a, b):
    if not b or not re.fullmatch(r"(?:[1-9]\d{0,7}|[1-9]\d{0,2}(?:,\d{3}){1,3})(?:\.\d{1,2})?", a, re.ASCII):
        return False
    if "|" in b and b.removeprefix("|").removesuffix("|").strip() == a:
        return True
    if b == "[" + a:
        return len(a) >= 2 and a.isdigit()
    return (bool(re.fullmatch(r"[A-Za-z|\[ ]{1,6}", b)) and any(ch.isalpha() for ch in b)
            and not finance._units(b))


def _detached_number(a, b):
    return (2 <= len(a) <= 24 and b in ("| " + a, a + " |")
            and finance.parse(a, finance.US) is not None)


def check_review_conflict(item, a, b, *readings):
    """A disputed number must remain in review even if later crops agree."""
    if (_review_pair(a, b) or _detached_number(a, b)) and any(
            v and v != b and v.strip("| ") != a and any(ch.isdigit() for ch in v) for v in readings):
        item["reviewConflict"] = True


def _grid_candidates(table, result, until, match):
    """Keep only unedited original amounts without competing evidence or identifiers."""
    if (not result or result.get("redacted") or any(table.get(flag) for flag in
            ("estimated", "recovered", "fallback", "layoutWarning"))):
        return
    first = table["cells"]
    for key, snippet in result["snippets"].items():
        if time.monotonic() >= until:
            break
        item = result["decisions"].get(key)
        if not item or "previousCheck" in item or any(item.get(k) for k in
                ("targetedRetry", "signRetry", "separatorRetry", "contested", "reviewConflict")):
            continue
        r, c = map(int, key.split(":"))
        a, b = first[r][c], result["checks"][r][c]
        if (r and c and item["value"] == a and match(a, b)
                and not any(finance.IDS.fullmatch(finance.label(v)) for grid in (first, result["checks"])
                            for v in (grid[0][c], grid[r][0]) if v)):
            yield item, snippet, a, b


def _measure_rules(table, result, until):
    """Record a separate, nearly full-height border without changing or retrying OCR."""
    if len(table["cells"]) < 3:
        return
    # Publish only after reading the crops so an invalid image cannot
    # leave partial evidence behind before the final votes are checked.
    measured = [(item, b) for item, snippet, _, b in _grid_candidates(table, result, until, _detached_number)
                if crops.verification_views(snippet, ruled=b)]
    for item, b in measured:
        item["detachedRule"] = b


def _grid_reviews(table, result, deadline):
    """Only inspect original, fully checked grids. Keep both raw readings."""
    if not result or any(None in row for row in result["checks"]):
        return
    shadows = []
    for item, snippet, a, b in _grid_candidates(table, result, deadline, _review_pair):
        if ("|" in b and a in b and (item.get("corroborated") or item.get("cropConfirmed")
                                     or item.get("cropRepeat") == a)):
            continue
        views = crops.verification_views(snippet, ruled=b)
        if len(views) == 2:
            yield item, views
        elif (len(shadows) < 12 and not any(ch.isdigit() for ch in b)
              and (item.get("corroborated") or item.get("cropConfirmed"))):
            shadows.append((item, snippet, b))

    # Blurred borders may use spare checks only. Never displace a standard
    # retry or reconsider a competing number with stronger preprocessing.
    for item, snippet, token in shadows:
        if time.monotonic() >= deadline:
            return
        views = crops.verification_views(snippet, ruled=token, shadow=True)
        if len(views) == 2:
            yield item, views


def _grid_votes(table, result, until, allowance):
    if allowance[0] <= 0 or until - time.monotonic() < .10:
        return []
    jobs = list(islice(_grid_reviews(table, result, until), min(12, allowance[0])))
    if not jobs or time.monotonic() >= until:
        return []
    attempts = []
    with crops.line_reader() as api:
        for item, views in jobs:
            if time.monotonic() >= until:
                break
            allowance[0] -= 1
            votes = []
            for view in views:
                if time.monotonic() >= until:
                    break
                votes.append(crops.recognize(api, view))
            attempts.append((item, votes))
    return attempts


def review_grid_amounts(tables, results, deadline, allowance):
    """Spend only unused retry time. These repeats cannot choose or replace a value."""
    start = time.monotonic()
    until = min(deadline - .15, start + .30)
    if len(tables) != 1 or len(results) != 1:
        return
    try:
        attempts = _grid_votes(tables[0], results[0], min(until, start + allowance[1]), allowance)
        # Measure borders only after the existing OCR work, within the same deadline.
        _measure_rules(tables[0], results[0], min(until, time.monotonic() + .05))
        for item, votes in attempts:
            item["passes"] += len(votes)
            if item.get("detachedRule"):
                check_review_conflict(item, item["value"], item["detachedRule"],
                                      *(v for v, score in votes if score >= 85))
            if len(votes) == 2 and all(text == item["value"] and score >= 85 for text, score in votes):
                # Separate from cropRepeat, which can affect automatic insertion.
                item["reviewRepeat"] = item["value"]
    except (OSError, RuntimeError, ValueError, IndexError, KeyError, TypeError):
        return
    finally:
        allowance[1] = max(0, allowance[1] - (time.monotonic() - start))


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
                views = crops.verification_views(snippet,isolated=True,zero=True)
                if views:
                    jobs[i,key] = crops.encode(views[0])
            elif (decision.get("cropRepeat") and GROUPED.fullmatch(a)
                    and b == a.replace(",", ".")):
                # Preserve antialiasing at the bottom of a small separator.
                # Use one neutral view regardless of which token won.
                views = crops.verification_views(snippet)
                if views:
                    jobs[i,key] = crops.encode(views[0])
            if len(jobs) == third_reader.MAX_CROPS:
                break
        if len(jobs) == third_reader.MAX_CROPS:
            break
    digits = _digit_views(tables, results, jobs, deadline)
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
            if (i,key) in digits and reading == first and time.monotonic() < deadline:
                # A font can fool Tesseract at several scales. The independent
                # reader must agree with the entire Vision string, including units.
                item.pop("cropRepeat", None)
                item.update(value=first, uncertain=True, targetedRetry=True, reviewConflict=True,
                            reason="The enlarged crop supports the original amount. Verify the disputed digits.")
            if item.get("signRetry") and reading == second:
                # The unmodified crop must independently confirm every digit and sign.
                item.update(value=second, uncertain=True,
                            reason="An enlarged crop shows a minus sign. Verify the sign before inserting.")
            record_confirmation(item, first, second, reading)
            check_review_conflict(item, first, second, reading)
            # A reconstructed statement can lose a correct native digit to
            # a crop. Only recheck the original when PP-OCRv5 supports it.
            # Share the existing retry budget and keep the dispute visible.
            if (len(pending) < 4 and tables[i].get("_statement") and r and c
                    and reading == first and item.get("contested") and item["value"] == second
                    and not result.get("redacted") and not item.get("targetedRetry")
                    and GROUPED.fullmatch(first) and GROUPED.fullmatch(second)
                    and len(first) == len(second) and sum(x != y for x,y in zip(first,second)) == 1
                    and time.monotonic() + .15 < deadline
                    and (r,c) not in _equation_cells(tables[i]["cells"], result)):
                pending[i,key] = first
            if item.get("targetedRetry"):
                item["uncertain"] = True
            if item.get("corroborated") and item.get("cropRepeat")==reading:
                item["crossCheck"] = reading
    retry_fallback(results,pending,deadline)
