"""Local checks on printed financial values. Never calculate a replacement cell."""
from collections import Counter
from decimal import Decimal, localcontext
import re

US, IT, AUTO = "us", "italian", "automatic"
AMOUNT = re.compile(r"(?:0|[1-9][0-9]*|[1-9][0-9]{0,2}(?:,[0-9]{3})+)(?:\.[0-9]+)?")
SWAP = str.maketrans(".,", ",.")
SIGNS = str.maketrans("（）−－＋％", "()--+%")
IDS = re.compile(r"(?:id|identifier|code|codice|invoice(?: no\.?| number| id| #)?|fattura|sku|lot|account (?:no\.?|number|id)|zip|postal code|cusip|isin)")
UNIT = Decimal("0.5")


def parse(raw, mode):
    """Return signed value in printed units, half the last place, and unit marker."""
    if not raw or len(raw) > 64 or mode == "text":
        return None
    s = raw.strip().translate(SIGNS)
    currency = ""
    if s and s[0] in "$€£":
        currency, s = s[0], s[1:].strip()
    negative = s.startswith("(") and s.endswith(")")
    if negative:
        s = s[1:-1].strip()
    elif s.startswith(("-", "+")):
        negative, s = s[0] == "-", s[1:].strip()
    if not currency and s and s[0] in "$€£":
        currency, s = s[0], s[1:].strip()
    if not currency and s and s[-1] in "$€£%":
        currency, s = s[-1], s[:-1].strip()
    if not s or sum(ch.isdigit() for ch in s) > 15:
        return None
    if mode == AUTO:
        us, it = parse(raw, US), parse(raw, IT)
        return None if us and it and us != it else us or it
    if mode == IT:
        s = s.translate(SWAP)
    if not AMOUNT.fullmatch(s):
        return None
    value = Decimal(s.replace(",", ""))
    return (-value if negative else value, UNIT.scaleb(value.as_tuple().exponent), currency)


def label(s):
    return " ".join(s.casefold().strip(" :").split())


# Recognize complete labels, never a keyword inside an unrelated metric such
# as "cost of sales as a percentage of revenue" or "adjusted operating income".
_LABELS = {
    "sales": ("revenue", "revenues", "total revenue", "total revenues", "net revenue",
              "net revenues", "sales", "total sales", "net sales", "ricavi", "ricavi netti"),
    "cost": ("cogs", "cost of goods sold", "cost of goods sold (cogs)", "cost of sales", "cost of revenue",
             "total cost of sales", "total cost of revenue", "total cost of revenues",
             "cost of revenues", "cost of products sold", "costo del venduto"),
    "gross": ("gross profit", "gross income", "utile lordo"),
    "opex": ("operating expenses", "total operating expenses", "operating costs", "opex",
             "total operating costs", "operating expenses (opex)",
             "spese operative", "costi operativi"),
    "operating": ("operating income", "operating profit", "operating loss",
                  "operating income (ebit)", "operating profit (ebit)",
                  "operating income (loss)", "income from operations", "risultato operativo"),
    "ebit": ("ebit",),
    "ebitda": ("ebitda",),
    "net": ("net income", "net income (loss)", "net loss", "net profit", "utile netto"),
    "assets": ("assets", "total assets", "totale attivo"),
    "liabilities": ("liabilities", "total liabilities", "totale passività"),
    "equity": ("equity", "total equity", "shareholders equity", "stockholders equity",
               "total shareholders equity", "total stockholders equity", "owners equity",
               "total owners equity", "patrimonio netto"),
    "combined": ("total liabilities and equity", "liabilities and equity",
                 "total liabilities and shareholders equity", "total liabilities and stockholders equity",
                 "liabilities and shareholders equity", "liabilities and stockholders equity"),
    "open": ("opening balance", "beginning balance", "opening cash balance",
             "beginning cash balance", "balance at beginning of year",
             "balance at beginning of period", "balance at the beginning of the year",
             "balance at start of year", "saldo iniziale"),
    "close": ("closing balance", "ending balance", "closing cash balance",
              "ending cash balance", "balance at end of year",
              "balance at end of period", "balance at the end of the year", "saldo finale"),
    "change": ("net movement", "net change", "net cash flow", "net change in cash",
               "net increase (decrease) in cash", "net increase in cash",
               "net increase (decrease) in cash and cash equivalents",
               "net change in cash and cash equivalents", "net increase in cash and cash equivalents"),
}
_ROLE = {name: key for key, names in _LABELS.items() for name in names}
for category in ("assets","liabilities"):
    for prefix in ("","total "):
        _ROLE[prefix+"current "+category] = "current "+category
        for term in ("non-current ", "noncurrent ", "long-term ", "long term "):
            _ROLE[prefix+term+category] = "long-term "+category
_MARGINS = {"gross margin": "gross", "gross profit margin": "gross",
            "operating margin": "operating", "operating profit margin": "operating",
            "ebit margin": "ebit", "ebitda margin": "ebitda", "net margin": "net",
            "net income margin": "net", "net profit margin": "net"}
_PROFITS = frozenset(_MARGINS.values())
_OPEX_ITEMS = {"sg&a", "selling, general and administrative",
               "selling, general and administrative expenses", "r&d",
               "research and development", "research and development expenses",
               "sales and marketing", "general and administrative",
               "depreciation and amortization", "other operating expenses"}
_OUTFLOWS = {"withdrawals", "payments", "cash paid", "dividends paid", "repayments",
             "write-offs", "bad debt write-offs"}
_YEAR = re.compile(r"(?:fy\s*)?((?:19|20)\d\d)\s*(?:a|e|f|actual|estimate|forecast)?")
_CASH = re.compile(r"cash(?: and cash equivalents)?(?: at|,) (?:the )?(beginning|end) of (?:the )?(?:year|period)")
_NON_AMOUNT = re.compile(r"(?:notes?|refs?|variance|growth|yoy|%|% change|change %|change \(%\)|bps|mix|share)")


def _name(text):
    text = text.replace("’", "").replace("'", "").replace(" & ", " and ")
    return text.removesuffix(" (%)").removesuffix(" %")


def _annual_pairs(rows, roles):
    """Read a unique year header, never assume the left column is the newest."""
    for i,row in enumerate(rows[:4]):
        years = {}
        for c,raw in enumerate(row[1:],1):
            match = _YEAR.fullmatch(label(raw))
            if match:
                year = int(match[1])
                if year in years:  # Real and budget columns for one year are ambiguous.
                    return []
                years[year] = c
        if len(years) >= 2 and not roles[i]:
            return [(years[y-1],c) for y,c in years.items() if y-1 in years]
        if roles[i] or any(parse(value,US) or parse(value,IT) for value in row[1:]):
            break
    return []


def _statement(names, roles, years, columns):
    # Repeated labels may belong to different business segments. Do not cross
    # those sections or choose a year/metric because it happens to balance.
    counts = Counter(roles)
    unique = {role:i for i,role in enumerate(roles) if role and counts[role] == 1}
    for top, expense, result in (("sales","cost","gross"), ("gross","opex","operating")):
        if {top,expense,result} <= unique.keys():
            a,b,z = (unique[k] for k in (top,expense,result))
            if a < b < z and all(names[i] in _MARGINS or names[i].endswith(" growth")
                    or (expense == "opex" and i < b and names[i] in _OPEX_ITEMS)
                    or names[i] in ("margin","growth","crescita","margine")
                    for i in range(a+1,z) if i != b):
                for c in columns:
                    # An expense is printed either as a deduction or a positive cost.
                    yield ((a,c,1),(b,c,"deduct"),(z,c,-1))

    if "gross" in unique and "operating" in unique and not counts["opex"]:
        a,z = unique["gross"], unique["operating"]
        items = [i for i in range(a+1,z) if names[i] not in _MARGINS]
        if (1 <= len(items) <= 10 and all(names[i] in _OPEX_ITEMS for i in items)
                and len({names[i] for i in items}) == len(items)):
            for c in columns:
                yield ((a,c,1),) + tuple((i,c,"deduct") for i in items) + ((z,c,-1),)

    for category in ("assets","liabilities"):
        parts = ("current "+category, "long-term "+category, category)
        if all(k in unique for k in parts):
            a,b,z = (unique[k] for k in parts)
            for c in columns:
                yield ((a,c,1),(b,c,1),(z,c,-1))

    if "assets" in unique or "combined" in unique:
        assets = unique.get("assets")
        combined = unique.get("combined")
        # Equity may exclude a separate minority interest, temporary equity,
        # or redeemable shares. In that case only compare the two grand totals.
        separate = any(re.search(r"non[- ]?controlling|minority interest|redeemable|mezzanine|temporary equity",
                                 name) for name in names)
        for c in columns:
            if combined is not None and assets is not None:
                yield ((assets,c,1),(combined,c,-1))
            if not separate and {"liabilities","equity"} <= unique.keys():
                target = assets if combined is None else combined
                yield ((unique["liabilities"],c,1),(unique["equity"],c,1),(target,c,-1))

    for r,name in enumerate(names):
        previous = roles[r-1] if r else None
        numerator = _MARGINS.get(name)
        if name in ("margin","margine") and previous in _PROFITS:
            numerator = previous
        if "sales" in unique and numerator in unique:
            for c in columns:
                yield ((unique[numerator],c,1),(unique["sales"],c,1),(r,c,"margin"))
        growth = None
        if name in ("growth","yoy growth","y/y growth","growth yoy","crescita"):
            growth = previous
        elif name.endswith(" yoy growth"):
            growth = _ROLE.get(name[:-11])
        elif name.endswith(" growth"):
            growth = _ROLE.get(name[:-7])
        if growth in unique and (growth in _PROFITS or growth == "sales"):
            base = unique[growth]
            for prior,current in years:
                yield ((base,current,1),(base,prior,1),(r,current,"growth"))


def relations(rows, masked_rows=()):
    """Identify labelled checks. The final coordinate is the result to flag."""
    if not rows or len(rows) < 2 or len(rows[0]) < 2:
        return
    heads = [label(s) for s in rows[0]]
    labels = [label(row[0]) for row in rows]
    width = len(heads)
    names = [_name(s) for s in labels]
    roles = [_ROLE.get(s) for s in names]
    # A column label may itself say "Revenue" in a two-row header.
    if (roles[0] and roles[0] in roles[1:] and any(_YEAR.fullmatch(label(s)) for s in rows[0][1:])
            and all(not s or _YEAR.fullmatch(label(s)) or _NON_AMOUNT.fullmatch(label(s))
                    for s in rows[0][1:])):
        roles[0] = None
    for r,name in enumerate(names):
        cash = _CASH.fullmatch(name)
        if cash:
            roles[r] = "open" if cash[1]=="beginning" else "close"
        if roles[r] in ("assets","liabilities","equity") and not any(rows[r][1:]):
            roles[r] = None  # A section heading, not its measured total.
    years = _annual_pairs(rows, roles)
    columns = [c for c in range(1,width) if not _NON_AMOUNT.fullmatch(heads[c])]
    yield from _statement(names, roles, years, columns)
    for a, b, dest, sign in (("in","out","net",1), ("actual","budget","variance",-1),
                             ("debit","credit","net",-1), ("inflow","outflow","net",1)):
        if all(heads.count(name) == 1 for name in (a,b,dest)):
            x,y,z = (heads.index(name) for name in (a,b,dest))
            for r in range(1, len(rows)):
                if sign == 1 and rows[r][y].strip() not in ("0","") and not any(
                        m in rows[r][y] for m in ("(","（","-","−")):
                    continue
                yield ((r,x,1),(r,y,sign),(r,z,-1))
    # A basic cash schedule may have sparse activity rows. Check the displayed
    # movement separately. Never interpret missing activity as zero.
    opening = movement = None
    start, subtotals = 0, []
    incomplete = False
    for r, text in enumerate(labels):
        if roles[r] == "open":
            opening, movement = r, None
        elif roles[r] == "change":
            movement = r
        elif roles[r] == "close" and opening is not None:
            terms = list(range(opening,r))
            if movement is not None:
                # Do not skip intervening lines such as an FX adjustment.
                terms = [opening] + list(range(movement,r))
            if 2 <= len(terms) <= 30 and not any(labels[t].startswith(("total ","subtotal ")) for t in terms):
                for c in columns:
                    yield tuple((i,c,"deduct" if names[i] in _OUTFLOWS else 1)
                                for i in terms) + ((r,c,-1),)
            for prior,current in years:
                yield ((r,prior,1),(opening,current,-1))
            opening = movement = None
        if not any(v.strip() for v in rows[r][1:]):
            # A label without figures *inside* a group can be a masked row.
            # Never silently shorten the sum to just the rows after it.
            # A section title typically repeats in the following subtotal.
            # An isolated blank row with a label may instead be a missing term.
            topic = re.sub(r" \((?:benefit|loss)\)$", "", text)
            title = rows[r][0].strip().endswith(":") or (topic and any(
                s.startswith(("total "+topic, "subtotal "+topic, "totale "+topic))
                for s in labels[r+1:r+32]))
            incomplete |= r in masked_rows or r > start or (r>0 and not title)
            start = r+1
            continue
        if re.match(r"^(?:total|subtotal|grand total|totale|subtotale)(?:\s|$)",text):
            terms = list(range(start,r)) if 2 <= r-start <= 30 else []
            if not terms and r == start and 2 <= len(subtotals) <= 30:
                terms = subtotals
                subtotals = []
            # Named statement totals can start a new section or repeat an
            # identity checked above. Never sum across an unrelated section.
            unrelated = (roles[r] == "combined" or (roles[r] and any(roles[i] for i in terms))
                         or any(roles[i] in _PROFITS for i in terms))
            if not incomplete and not unrelated and 2 <= len(terms) <= 30 and all(labels[i] for i in terms):
                for c in columns:
                    yield tuple((i,c,1) for i in terms) + ((r,c,-1),)
                subtotals.append(r)
            else:
                subtotals = []
            incomplete = False
            start = r+1
        elif r == 0 and not any(parse(s,US) or parse(s,IT) for s in rows[r][1:]):
            start = 1
        elif r == 0 and all(re.fullmatch(r"(?:19|20)\d{2}",s.strip()) for s in rows[r][1:]):
            start = 1


def _rate_balance(terms, growth):
    """Compare the full rounding intervals without dividing by a tiny figure.

    For a margin, profit = revenue × margin / 100. For growth, the multiplier
    is 100 plus the growth rate. Cross-products keep boundary comparisons exact.
    """
    (amount, a_half, a_unit), (base, b_half, b_unit), (rate, r_half, unit) = terms
    if (unit != "%" or "%" in (a_unit,b_unit) or (a_unit and b_unit and a_unit != b_unit)
            or base <= b_half):
        return None
    with localcontext() as ctx:
        ctx.prec = 64
        multiplier = 100 + rate if growth else rate
        if amount * 100 == base * multiplier:
            return "exact"
        products = [b * m for b in (base - b_half, base + b_half)
                    for m in (multiplier - r_half, multiplier + r_half)]
        if (amount + a_half) * 100 < min(products) or (amount - a_half) * 100 > max(products):
            return "different"
        return "rounded"


def balance(rows, equation, modes, edit=None):
    """Each displayed term, including the result, may be rounded independently.

    Half a displayed unit on each side gives a conservative interval. Use
    decimal arithmetic so e.g. a boundary of 0.15 cannot drift outside it.
    """
    rate = equation[-1][2] in ("margin","growth")
    terms = []
    residual = tolerance = Decimal(0)
    units = set()
    for r,c,sign in equation:
        raw = edit[2] if edit and (r,c) == edit[:2] else rows[r][c]
        value = parse(raw, modes[c])
        if not value:
            return None
        if rate:
            terms.append(value)
            continue
        number, half, unit = value
        if unit:
            units.add(unit)
        if len(units) > 1 or unit == "%":
            return None
        residual += -abs(number) if sign == "deduct" else sign * number
        tolerance += half
    if rate:
        return _rate_balance(terms, equation[-1][2] == "growth")
    return "exact" if not residual else "rounded" if abs(residual) <= tolerance else "different"


def convention(rows, equations):
    """Only use arithmetic to select a convention with multiple independent wins."""
    wins = Counter()
    width = len(rows[0])
    modes = {m:[m]*width for m in (US,IT)}
    for eq in dict.fromkeys(equations):
        us, it = (balance(rows,eq,modes[m]) for m in (US,IT))
        if us and it and (us=="different") != (it=="different"):
            wins[IT if us=="different" else US] += 1
    if len(wins)==1 and max(wins.values()) >= 2:
        return next(iter(wins))


def infer(rows, equations=None):
    """Infer conventions from independent numeric evidence. A lone 1,234 is ambiguous."""
    width = len(rows[0])
    per_column = [Counter() for _ in range(width)]
    ids = {c for c,s in enumerate(rows[0]) if IDS.fullmatch(label(s))}
    votes = Counter()
    dollars = groups = 0
    foreign = False
    for row in rows:
        for c,raw in enumerate(row):
            if c in ids or len(raw)>64 or not any(mark in raw for mark in ".$,€£"):
                continue
            us, it = parse(raw,US), parse(raw,IT)
            if not us and not it:
                continue
            dollars += int("$" in raw)
            foreign |= "€" in raw or "£" in raw
            groups += int(bool(us) and "," in raw)
            if bool(us) != bool(it):
                mode = US if us else IT
                weight = 2 if raw.count(",")+raw.count(".") >= 2 else 1
                votes[mode] += weight
                per_column[c][mode] += weight

    def strong(counts):
        if len(counts) == 1 and max(counts.values()) >= 2:
            return next(iter(counts))
    common = strong(votes)
    if not common and not votes:
        common = convention(rows, equations if equations is not None else relations(rows))
        if not common and dollars and groups >= 2 and not foreign:
            common = US
        # A cash roll-forward with ordinary whole payments mixed with
        # grouped payments can corroborate a thousands separator. Never
        # assume a blank operating line was a zero in order to get a tie.
        headings = {label(row[0]) for row in rows}
        if not common and {"opening balance","closing balance","net movement"} <= headings:
            amounts = [s for row in rows[1:] for c,s in enumerate(row) if c and c not in ids]
            grouped = [s for s in amounts if parse(s,US) and parse(s,IT)
                       and ("." in s or "," in s)]
            units = [s for s in amounts if re.fullmatch(r"(?:[1-9]\d{1,2}|\([1-9]\d{1,2}\))",s)]
            if len(grouped) >= 4 and len(units) >= 2:
                if all("," in s for s in grouped):
                    common = US
                elif all("." in s for s in grouped):
                    common = IT
    modes = []
    for c, column in enumerate(per_column):
        modes.append("text" if c in ids else strong(column) or common or AUTO)
    return modes


def hints(cells, sizes):
    """Keep separate grids independent when a single Excel range stacks several."""
    if not sizes:
        return {"columnModes":infer(cells)}
    if (not isinstance(sizes,list) or any(type(n) is not int or n < 1 for n in sizes)
            or sum(sizes)+len(sizes)-1 != len(cells)):
        raise ValueError("Invalid table boundaries")
    width = len(cells[0])
    groups = []
    offset = 0
    for n in sizes:
        if offset and any(cells[offset-1]):
            raise ValueError("Missing separator")
        block = cells[offset:offset+n]
        groups.append((block,infer(block)))
        offset += n+1
    # A companion grid may consist solely of years and grouped figures. Share
    # the document's convention only for repeated groups in that same layout.
    known = {m for _,modes in groups for m in modes if m in (US,IT)}
    row_modes = []
    for block,modes in groups:
        if row_modes:
            row_modes.append([AUTO]*width)
        if len(known)==1 and not any(m in (US,IT) for m in modes):
            style = next(iter(known))
            separator = "," if style == US else "."
            amounts = [s for row in block for c,s in enumerate(row) if modes[c] != "text"]
            ambiguous = [s for s in amounts if parse(s,US) and parse(s,IT)
                         and ("." in s or "," in s)]
            if (len(ambiguous) >= 2 and all(separator in s for s in ambiguous)
                    and not any(parse(s, IT if style==US else US) and not parse(s,style) for s in amounts)
                    and not any("€" in s or "£" in s for row in block for s in row)
                    and any(re.fullmatch(r"(?:19|20)[0-9]{2}",s) for s in block[0])):
                modes = [style if m==AUTO else m for m in modes]
        row_modes.extend([modes]*len(block))
    return {"rowModes":row_modes}


def punctuate(first, second, modes, decisions):
    """Prefer a valid, observed number only when the two digit sequences agree."""
    for key, item in decisions.items():
        r,c = map(int,key.split(":"))
        a,b = first[r][c],second[r][c]
        if modes[c]=="text" or len(a)>64 or len(b)>64:
            continue
        def digits(s):
            return re.sub(r"[.,()]", "", s.translate(SIGNS))
        if digits(a) != digits(b) or not any(ch.isdigit() for ch in a):
            continue
        # Do not change a negative into a positive, or vice versa. Resolve
        # broken punctuation, never a disagreement about a sign or digits.
        if any(ch in a for ch in "()（）") != any(ch in b for ch in "()（）"):
            continue
        va,vb = parse(a,modes[c]), parse(b,modes[c])
        if bool(va) != bool(vb):
            # "99.100" with unresolved locale is well-formed. A dropped
            # separator in "99100" is not evidence to multiply it by 1000.
            other = b if va else a
            if parse(other,US) or parse(other,IT):
                continue
            item.update(value=a if va else b, reason="The punctuation matches this column’s figures.",
                        uncertain=True)


def selected(first, decisions):
    rows = [row[:] for row in first]
    for key,item in decisions.items():
        r,c = map(int,key.split(":"))
        rows[r][c] = item["value"]
    return rows


def suspect_cells(rows, decisions, equations, modes):
    """Prioritize a few local close-ups. No further whole-page recognition."""
    targets = {}
    for eq in equations:
        if balance(rows,eq,modes) == "different":
            for r,c,_ in eq:
                targets[r,c] = None
    for key, item in decisions.items():
        r,c = map(int,key.split(":"))
        if item["uncertain"] and modes[c] != "text" and any(ch.isdigit() for ch in rows[r][c]):
            targets[r,c] = None
    for c,mode in enumerate(modes):
        if mode=="text":
            continue
        numbers = [(r,parse(row[c],mode)) for r,row in enumerate(rows)]
        numbers = [(r,v) for r,v in numbers if v]
        if len(numbers)<3:
            continue
        rates = sum(v[2]=="%" for _,v in numbers)
        for r, v in numbers:
            if ((rates >= len(numbers)*.8 and v[2]!="%") or
                    (rates==1 and v[2]=="%") or
                    (v[0]==0 and f"{r}:{c}" in decisions)):
                targets[r,c] = None
    return targets


def reconcile(first, second, decisions, closeups, redacted=()):
    """A different reading needs pixel evidence. Never force an exact sum."""
    rows = selected(first, decisions)
    masked_rows = {int(key.split(":")[0]) for key in redacted}
    equations = list(relations(rows, masked_rows))
    modes = infer(rows, equations)
    punctuate(first,second,modes,decisions)
    rows = selected(first,decisions)
    equations = list(relations(rows, masked_rows))
    modes = infer(rows,equations)
    old = [balance(rows,eq,modes) for eq in equations]
    protected = {(r,c) for eq,state in zip(equations,old) if state in ("rounded","exact")
                 for r,c,_ in eq}
    # A targeted crop may confirm only one of the two actual OCR strings.
    suspects = suspect_cells(rows, decisions, equations, modes)
    probes = closeups([cell for cell in suspects if cell not in protected])
    caution = []
    for (r,c), (text,confidence) in probes.items():
        key = f"{r}:{c}"
        if key not in decisions:
            if text and confidence>=85 and parse(text,modes[c]) and parse(rows[r][c],modes[c]):
                # Both readers can make the same mistake. Do not overwrite a
                # consensus or change the sign just because a close-up differs.
                original = parse(rows[r][c],modes[c])
                nearby = parse(text,modes[c])
                if original[0]!=nearby[0] or (original[2]=="%") != (nearby[2]=="%"):
                    caution.append([r,c])
            continue
        item = decisions[key]
        item["passes"] += 1
        if ((r,c) in protected or text not in (first[r][c], second[r][c])
                or not parse(text,modes[c]) or confidence < 80):
            continue
        # An isolated digit-only crop can strip a sign, currency or % marker.
        # Never let that alone override a complete reading.
        if (text != rows[r][c] and rows[r][c] and not parse(rows[r][c],US) and not parse(rows[r][c],IT)
                and not any(ch.isalpha() for ch in rows[r][c])
                and not any(mark in rows[r][c] for mark in "()（）+-−$€£%")):
            rows[r][c] = item["value"] = text
            item.update(reason="An enlarged crop confirms this printed number.", uncertain=True)

    # A mismatch can have any number of causes. Change at most one value per
    # check, only with independent crop confirmation and a unique viable choice.
    for eq in equations:
        if balance(rows,eq,modes) != "different":
            continue
        matches = []
        for r,c,_ in eq:
            key = f"{r}:{c}"
            if key not in decisions or (r,c) in protected:
                continue
            other = second[r][c] if rows[r][c]==first[r][c] else first[r][c]
            if balance(rows,eq,modes,(r,c,other)) in ("exact","rounded"):
                matches.append((r,c,other))
        if len(matches)==1:
            r,c,value = matches[0]
            text,confidence = probes.get((r,c),("",0))
            if text==value and confidence>=75:
                rows[r][c] = value
                decisions[f"{r}:{c}"].update(value=value, uncertain=True,
                    reason="The close-up confirms this reading and the total agrees within rounding.")
                protected.update((i,j) for i,j,_ in eq)
    # Report only checks on complete numeric rows. Never count skipped checks
    # or missing/redacted amounts as successes.
    counts = Counter()
    issues = []
    for eq in equations:
        state = balance(rows,eq,modes)
        if state:
            counts[state] += 1
            if state=="different":
                issues.append(list(eq[-1][:2]))
    return {"exact":counts["exact"],"rounded":counts["rounded"],
            "different":counts["different"],"issues":issues[:8],"probes":len(probes),
            "caution":caution}
