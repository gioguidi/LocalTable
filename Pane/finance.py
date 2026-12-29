"""Check OCR readings and converted Excel values. Never calculate a replacement cell."""
from collections import Counter
from decimal import Decimal
import re

from finance_amounts import (
    AUTO, IDS, IT, MONEY, SIGNS, US, conversion_cells, label, parse, _CODES, _ISO, _NOT_AMOUNT, _OTHER_METRIC,
    _RATE_LABEL, _STATEMENT, _SYMBOLS, _US_GROUPED, _VALUE_LABEL, _numeric_text, _units,
)
from finance_relations import (
    balance, convention, relations, row_totals, _NON_AMOUNT, _ROLE, _YEAR, _evaluate, _header_index,
    _same_attribution, _year_heading,
)
from finance_formats import hints, infer, _context, _masked_blocks, _unit_layout, _us_context


def _report(equations, evaluate, probes=0, caution=None):
    """Only complete, numeric comparisons count toward the result."""
    counts = Counter()
    issues = []
    for eq in equations:
        state = evaluate(eq)
        if state:
            counts[state] += 1
            if state == "different" and len(issues) < 8:
                issues.append(list(eq[-1][:2]))
    return {"exact":counts["exact"], "rounded":counts["rounded"],
            "different":counts["different"], "issues":issues, "probes":probes,
            "caution":caution or []}


def _converted_reading(raw, value, percent, numbers):
    # Excel stores 4.10% as 0.041. Evaluate the actual number, converting
    # back to percentage points only for comparison with the printed unit.
    if type(value) not in (int,float) or not raw or len(raw)>64:
        return None
    number = Decimal(str(value))
    if not number.is_finite():
        return None
    if percent:
        number *= 100
    # Numeric JSON loses trailing zeros and grouping. Use the source text
    # only for its unit and precision. For ambiguous punctuation the actual
    # typed value distinguishes, for example, 1,200 from 1.200.
    if numbers == AUTO:
        us, it = parse(raw,US), parse(raw,IT)
        printed = us or it
        if us and it and us != it:
            if abs(number) == abs(it[0]):
                printed = it
            elif abs(number) != abs(us[0]):
                return None
    else:
        printed = parse(raw,numbers)
    if not printed or (printed[2] == "%") != percent:
        return None
    return number, printed[1], printed[2]


_UNSUPPORTED_VALUE = re.compile(
    r"0\d+|(?=.*\d)[\d\s.,'’()+−‐‑‒–—%$€£¥-]+(?:e[+-]?\d+\)?|cr|dr)",re.I)


def _conversion_warnings(rows, values, percent, numbers, ids, header):
    warnings = {"ambiguous":[], "unconverted":[], "mixedPercent":[],
                "mixedCurrency":[], "scaleRisk":[]}
    if numbers == "text":
        return warnings
    _,risky,multi = _context(rows)
    warnings["scaleRisk"] = [list(p) for p in sorted(risky)]
    warnings["mixedCurrency"] = [list(p) for p in sorted(multi)]
    columns = [[] for _ in rows[0]]
    mixed = set()
    heads = rows[header]
    years = _year_heading(heads)
    currency = _units(heads[0])
    value_columns = {c for c,h in enumerate(heads) if
                     _VALUE_LABEL.search(h) or _STATEMENT.search(h) or _NOT_AMOUNT.search(h)
                     or _units(h) or (years and c and _YEAR.fullmatch(label(h)))}
    for r,row in enumerate(rows):
        if r > header and IDS.fullmatch(label(row[0])):
            continue
        value_row = _VALUE_LABEL.search(row[0]) or _STATEMENT.search(row[0])
        numeric = []
        for c,raw in enumerate(row):
            if c in ids or not raw:
                continue
            value = values[r][c]
            if isinstance(value,str):
                # An unsupported scientific amount, debit/credit notation
                # or padded amount would be omitted from SUM. Keep it as
                # printed and ask for review, without guessing a sign.
                unsupported = (c in value_columns or c and value_row) and _UNSUPPORTED_VALUE.fullmatch(
                    raw.strip().translate(SIGNS))
                # A damaged leading mark in a currency table can hide a
                # whole amount from SUM. Don't guess the missing character.
                damaged = (c and (currency or c in value_columns) and raw.strip().startswith("·")
                           and _numeric_text(raw.strip()[1:]))
                if _numeric_text(raw) or unsupported or damaged:
                    us,it = parse(raw,US),parse(raw,IT)
                    key = "ambiguous" if numbers == AUTO and us and it and us != it else "unconverted"
                    warnings[key].append([r,c])
            elif type(value) in (int,float) and not (r == header and years and c and _YEAR.fullmatch(label(raw))):
                columns[c].append(r)
                if c:
                    numeric.append(c)
        # A row explicitly identified as a rate may run across fiscal years.
        if _RATE_LABEL.search(row[0]) and any(percent[r][c] for c in numeric):
            mixed.update((r,c) for c in numeric if not percent[r][c])
    for c,positions in enumerate(columns):
        rates = sum(percent[r][c] for r in positions)
        if 0 < rates < len(positions) and (
                _RATE_LABEL.search(heads[c]) or rates >= len(positions)*.8):
            mixed.update((r,c) for r in positions if not percent[r][c])
    warnings["mixedPercent"] = [list(point) for point in sorted(mixed)]
    return warnings


def _grouped_amounts(rows, header, offset, inferred, values, percent, warnings):
    """Report conversion evidence only. OCR agreement is checked separately in the pane."""
    heads = rows[header]
    units, measures, _ = _unit_layout(rows,header)
    if units or not _us_context(rows):
        return []

    def excluded(s):
        return (IDS.fullmatch(label(s)) or _NON_AMOUNT.fullmatch(label(s)) or _NOT_AMOUNT.search(s)
                or _RATE_LABEL.search(s) or _OTHER_METRIC.search(s) or _units(s) - {"USD"})

    def money(s):
        return _VALUE_LABEL.search(s) or _STATEMENT.search(s) or _units(s) == {"USD"}

    # Period columns in a financial statement may include labels such as
    # "Research and development" without an explicit monetary unit.
    statement = len({label(row[0]) for row in rows[header+1:] if _STATEMENT.search(row[0])}) >= 2
    columns = [c for c,s in enumerate(heads) if c and not excluded(s)]
    monetary = [c for c in columns if money(heads[c]) or (statement and _YEAR.fullmatch(label(heads[c])))]
    flagged = {tuple(p) for points in warnings.values() for p in points}
    grouped = []
    for r,row in enumerate(rows):
        if r <= header or r in measures or not row[0].strip() or excluded(row[0]):
            continue
        i = offset+r
        modes = inferred.get("columnModes") or inferred["rowModes"][i]
        for c in columns if money(row[0]) else monetary:
            raw = row[c].strip()
            if modes[c] != US or percent[i][c] or (r,c) in flagged or not _US_GROUPED.fullmatch(raw):
                continue
            # Require the full signed amount, including the closing parenthesis.
            printed = parse(raw,US)
            if printed and type(values[i][c]) in (int,float) and values[i][c] == printed[0]:
                grouped.append([r,c])
    return grouped


def confirmed_formats(cells, inferred, selections, block_heights=None, redacted=None):
    """Apply explicit separator choices to ambiguous numbers only, never to a whole mode matrix."""
    if not isinstance(selections, list) or not 0 < len(selections) <= len(cells)*len(cells[0]):
        raise ValueError("Invalid column format selection")
    selected = {}
    for entry in selections:
        if not isinstance(entry, list) or len(entry) != 3:
            raise ValueError("Invalid column format entry")
        r, c, mode = entry
        if (type(r) is not int or type(c) is not int or not 0 <= r < len(cells)
                or not 0 <= c < len(cells[r]) or mode not in (US, IT) or (r, c) in selected):
            raise ValueError("Invalid column format cell")
        selected[r, c] = mode

    # Inferred rows may share the same list. Never mutate a neighboring row.
    original = inferred.get("rowModes") or [inferred["columnModes"]]*len(cells)
    modes = [row[:] for row in original]
    manual = set()
    for offset, rows, masked in _masked_blocks(cells, block_heights, redacted):
        header = _header_index(rows)
        proposed = {tuple(p) for p in inferred.get("groupingReview", {}).get(offset, [])}
        columns = {}
        for r, row in enumerate(rows):
            for c, raw in enumerate(row):
                mode = selected.pop((offset+r, c), None)
                if mode is None:
                    continue
                if columns.setdefault(c, mode) != mode:
                    raise ValueError("Conflicting choices for one column")
                us, it = parse(raw, US), parse(raw, IT)
                if (r <= header or (r, c) in masked or IDS.fullmatch(label(rows[header][c]))
                        or IDS.fullmatch(label(row[0])) or not us or not it or us[0] == it[0]
                        or us[2] == "%" or modes[offset+r][c] == "text"
                        or (modes[offset+r][c] != AUTO and (r, c) not in proposed)):
                    raise ValueError("Cell is not an ambiguous amount")
                modes[offset+r][c] = mode
                manual.add(offset)
    if selected:
        raise ValueError("Cannot format a separator row")
    result = dict(inferred, rowModes=modes, manual=manual)
    result.pop("columnModes", None)
    return result


def validate_converted(cells, values, percent, numbers, block_heights=None, redacted=None, *, inferred=None):
    """Recheck the exact Excel payload, preserving the source's rounding intervals.

    Return one arithmetic report per table. Coordinates are zero-based within
    that table. OCR warnings are separate and must be retained by the caller.
    """
    if (numbers not in (AUTO,US,IT,"text") or not isinstance(cells,list) or not cells
            or not isinstance(cells[0],list) or not cells[0]):
        raise ValueError("Invalid table or number mode")
    height,width = len(cells),len(cells[0])
    if height*width > 30000:
        raise ValueError("Too many cells")
    for matrix in (cells,values,percent):
        if (not isinstance(matrix,list) or len(matrix)!=height
                or any(not isinstance(row,list) or len(row)!=width for row in matrix)):
            raise ValueError("Mismatched table dimensions")
    if (any(not isinstance(s,str) for row in cells for s in row)
            or any(type(v) is not bool for row in percent for v in row)):
        raise ValueError("Invalid printed cells or percentage flags")

    # Use the same reviewed spelling to recover precision and units for
    # arithmetic only. Keep the original text for warnings and evidence.
    printed = conversion_cells(cells,inferred) if numbers == AUTO and inferred else cells
    reports = []
    for offset,rows,masked in _masked_blocks(cells,block_heights,redacted):
        if offset and (any(v not in ("",None) for v in values[offset-1]) or any(percent[offset-1])):
            raise ValueError("Nonempty converted separator")
        if any(values[offset+r][c] != "" or percent[offset+r][c] for r,c in masked):
            raise ValueError("Converted masked cells must remain blank")
        header = _header_index(rows)
        ids = {c for c,s in enumerate(rows[header]) if IDS.fullmatch(label(s))}
        cache = {}
        warnings = _conversion_warnings(rows,values[offset:offset+len(rows)],
                                        percent[offset:offset+len(rows)],numbers,ids,header)
        if numbers == AUTO and inferred:
            proposed = inferred.get("groupingReview",{}).get(offset)
            if proposed:
                warnings["groupingReview"] = proposed
        mixed = {tuple(point) for point in warnings["mixedCurrency"]}

        def reading(r,c):
            if (r,c) in mixed or c in ids or (c and IDS.fullmatch(label(rows[r][0]))):
                return None
            if (r,c) not in cache:
                cache[r,c] = _converted_reading(printed[offset+r][c], values[offset+r][c],
                                               percent[offset+r][c], numbers)
            return cache[r,c]

        # Evidence for the pane is stricter than a validation check. It
        # requires exact *printed* amounts, not two rounded, edited values
        # that happen to cancel or a percentage derived from other fields.
        balanced = set()
        verify = numbers == AUTO and inferred and not masked and not any(warnings.values())

        def evaluate(eq):
            state = _evaluate(eq,reading)
            if verify and state == "exact" and len(eq) >= 3 and eq[-1][2] == -1:
                for r,c,_ in eq:
                    line = inferred.get("columnModes") or inferred["rowModes"][offset+r]
                    if parse(rows[r][c],line[c]) != reading(r,c) or not reading(r,c)[0]:
                        break
                else:
                    balanced.update((r,c) for r,c,_ in eq)
            return state

        equations = () if numbers == "text" else relations(rows,{r for r,c in masked})
        report = _report(equations,evaluate)
        # Supplemental checks cannot change a reading, its scale, or
        # supply evidence for an automatic write.
        if numbers != "text" and not masked:
            totals = _report(row_totals(rows,header), lambda eq: _evaluate(eq,reading))
            for key in ("exact","rounded","different"):
                report[key] += totals[key]
            report["issues"] = (report["issues"] + totals["issues"])[:8]
        report.update(warnings)
        # A proposed separator cannot confirm itself or another reading.
        # _grouped_amounts excludes every warning coordinate. Keep its
        # independent evidence for unrelated cells in the same grid.
        if (numbers == AUTO and inferred and offset not in inferred.get("manual", ()) and not report["different"] and not mixed
                and not warnings["mixedPercent"]):
            grouped = _grouped_amounts(rows,header,offset,inferred,values,percent,warnings)
            if grouped:
                report["groupedUS"] = grouped
            if balanced:
                report["balanced"] = [list(p) for p in sorted(balanced)]
        reports.append(report)
    return reports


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
            if text and confidence>=85:
                # Both readers can make the same mistake. Do not overwrite a
                # consensus or change the sign just because a close-up differs.
                original = parse(rows[r][c],modes[c])
                nearby = parse(text,modes[c])
                if not original or not nearby:
                    continue
                a,b = (_SYMBOLS.get(v[2],v[2]) for v in (original,nearby))
                if original[0]!=nearby[0] or (a!=b and (a and b or "%" in (a,b))):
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
                and not any(mark in rows[r][c] for mark in "()（）+-−%"+MONEY)):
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
    return _report(equations, lambda eq: balance(rows,eq,modes), len(probes), caution)
