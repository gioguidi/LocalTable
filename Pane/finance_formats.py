"""Infer numeric formats from independent evidence within each table block."""
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import combinations
import re

from finance_amounts import (
    AUTO, IDS, IT, MONEY, SIGNS, UNIT, US, label, parse, _ATTACHED_SUFFIX, _CURRENCY, _FX, _MONTH,
    _NOT_AMOUNT, _OTHER_METRIC, _RATE_LABEL, _STATEMENT, _SYMBOLS, _US_GROUPED, _VALUE_LABEL,
    _bare_group, _compact_decimal, _review_text, _decimal_spaces, _numeric_text, _units, _SCALE, _IDENTIFIER,
)
from finance_relations import (
    balance, convention, relations, row_totals, _ROLE, _YEAR, _evaluate, _header_index, _product_metric,
    _rate_balance, _same_attribution, _year_heading, _unpadded,
)


_ITALIAN = re.compile(r"\b(?:euro|valori|milioni|migliaia|ricavi|utile|spese|attivo|passivo|debiti|crediti)\b",re.I)
_GROUP = re.compile(r"[1-9]\d{0,2}(?:[.,]\d{3})+")
_SPLIT = re.compile(r"\(?[-+]?\d{1,3}[.,]")
_UNIT_HEADER = re.compile(r"\b(?:currency|ccy|valuta|units?|uom|unità|währung|devise|moneda|divisa|moeda|unité|einheit|unidad|unidade)\b", re.I)


_COUNT_GROUP = re.compile(r"[1-9][0-9]{0,2},[0-9]{3}")


def _unit_layout(rows, header):
    """Read unit metadata separately from the values governed by it.

    A column called 'Local currency' may itself contain amounts. Require
    textual metadata, or repeated standalone currency codes in an otherwise
    unnamed column. Physical units must not vote on a monetary convention.
    """
    columns = set()
    for c,h in enumerate(rows[header]):
        if IDS.fullmatch(label(h)):
            continue
        entries = [s[c].strip() for s in rows[header+1:] if s[c].strip()]
        if not entries or any(_numeric_text(s) or s.isdigit() for s in entries):
            continue
        if _UNIT_HEADER.search(h) or (len(entries) >= 2 and all(_CURRENCY.fullmatch(s) for s in entries)):
            columns.add(c)
    measures = {r for r,row in enumerate(rows) if _NOT_AMOUNT.search(row[0])}
    metadata = {}
    for r,row in enumerate(rows):
        if r <= header:
            continue
        units = set()
        for c in columns:
            token = row[c].strip()
            if not token:
                continue
            marks = _units(token)
            units.update(marks)
            if not marks or _NOT_AMOUNT.search(token):
                measures.add(r)
        if units:
            metadata[r] = units
    return columns, measures, metadata


def _row_units(row, columns):
    return set() if 0 in columns or _numeric_text(row[0]) else _units(row[0])


def _unrelated_columns(rows, header):
    """An unlabelled measure next to dollars might be a price or a quantity.

    In a table with identifiable payments, let other columns establish their
    own convention. Periods of a statement can still corroborate one another.
    """
    heads = rows[header]
    money = {c for c,h in enumerate(heads) if _CURRENCY.search(h)
             or (c and (_VALUE_LABEL.search(h) or _STATEMENT.search(h)))}
    for row in rows:
        for c,text in enumerate(row):
            if c not in money and _CURRENCY.search(text.translate(SIGNS)) and _numeric_text(text):
                money.add(c)
    if not money:
        return set()
    return {c for c,h in enumerate(heads) if c not in money and not _YEAR.fullmatch(label(h))
            and not _numeric_text(h) and not (_MONTH.search(h) and re.search(r"\d",h))
            and (c or any(_numeric_text(row[0]) for row in rows))}


def _us_context(rows):
    # A dollar sign cannot override an international heading, and a lone
    # damaged suffix must not determine the scale of the rest of a report.
    for r,row in enumerate(rows):
        for s in row if r < 4 else row[:1]:
            if _ITALIAN.search(s) or (_units(s) - {"USD","fx"} and
                                      not _ATTACHED_SUFFIX.fullmatch(s.strip().translate(SIGNS))):
                return False
    return True


def _context(rows):
    """Collect independent, block-local evidence. Never synthesize a missing digit."""
    header = _header_index(rows)
    headers = rows[header]
    ids = {i for i,h in enumerate(headers) if IDS.fullmatch(label(h))}
    unit_columns, measure_rows, metadata = _unit_layout(rows,header)
    currencies = [_units(h) for h in headers]
    money = {}
    risky, grouped, fragments = set(), {}, Counter()
    labels, repeated = set(), {}
    summary = False
    dollar = False
    year_heading = _year_heading(headers)
    years = year_heading and sum(bool(_YEAR.fullmatch(label(s))) for s in headers[1:]) >= 2
    excluded = {c for c,h in enumerate(headers) if _NOT_AMOUNT.search(h) or _FX.search(h)}
    excluded.update(_unrelated_columns(rows,header))
    for r,row in enumerate(rows):
        name = label(row[0])
        if r > header and IDS.fullmatch(name):
            continue
        # A numeric first column may itself carry currencies. Never let
        # those markers leak into the payment in the adjoining column.
        units = _row_units(row,unit_columns)
        metadata_units = metadata.get(r,set())
        ordinary = r not in measure_rows and "fx" not in units and "fx" not in metadata_units
        if ordinary and _STATEMENT.search(name):
            labels.add(name)
        summary |= name.startswith(("total ", "net cash ", "cash generated "))
        dollar |= "USD" in units
        for c,raw in enumerate(row):
            if not raw or c in ids or len(raw)>64:
                continue
            text = raw.strip().translate(SIGNS)
            if "%" in text or not any(ch.isdigit() for ch in text):
                continue
            if _ATTACHED_SUFFIX.fullmatch(text):
                risky.add((r,c))
            if c in unit_columns:
                continue
            if _SPLIT.fullmatch(text) and c+1<len(row) and re.search(r"\d",row[c+1]):
                fragments[c] += 1
            if r == header and year_heading and c and _YEAR.fullmatch(label(text)):
                continue
            if not _numeric_text(text):
                continue
            # A reporting column explicitly labelled 'Net assets (USD)'
            # supersedes the fund's local currency, never an inline €.
            marks = ((currencies[c] or metadata_units) | units | _units(text)) - {"fx"}
            if marks:
                money[r,c] = marks
                dollar |= "USD" in marks
            if not c or not ordinary or c in excluded:
                continue
            bare = _bare_group(text)
            if not _GROUP.fullmatch(bare):
                continue
            sep = "," if "," in bare else "."
            mode = US if sep == "," else IT
            # Mixed punctuation in a single amount is never a vote for
            # grouping, even when the final component has three digits.
            if parse(text,mode):
                grouped[r,c] = mode
                if bare.count(sep) > 1:
                    repeated[r,c] = mode

    distinct = {}
    for (_,c),units in money.items():
        distinct.setdefault(c,set()).update(units)
    mixed = {(r,c) for r,c in money if len(distinct[c]) > 1}
    # A mixed KPI list can be legitimate. A single printed total across
    # dollars and kilograms cannot be verified, even if the digits add up.
    if money and unit_columns and measure_rows:
        for equation in relations(rows):
            if equation[-1][2] in ("margin","growth"):
                continue
            points = {(r,c) for r,c,_ in equation}
            if (points & money.keys() and any(
                    r in measure_rows and (r,c) not in money and _numeric_text(rows[r][c])
                    and any(rows[r][i].strip() for i in unit_columns) for r,c in points)):
                mixed.update(points)
    shared_currency = len(set().union(*distinct.values())) <= 1
    votes = Counter(m for p,m in grouped.items() if p not in mixed)
    repeats = Counter(repeated.values())
    # An isolated "1.234.567" in a series of "1,234,567" totals must
    # not turn 12,345 in that column into a decimal on its own.
    if shared_currency and repeats[US] and repeats[IT]:
        for mode,other in ((US,IT),(IT,US)):
            peers = {r for (r,_),m in repeated.items() if m == mode}
            disputed = {c for (r,c),m in repeated.items() if m == other and r in peers}
            risky.update(p for p,m in grouped.items()
                         if m == mode and p[1] in disputed and p not in repeated)
    # Repeated groups in several monetary rows corroborate each other.
    # A list of three-place quotes, a year heading, or a single total
    # alone cannot establish a scale.
    statement = len(labels) >= 2
    mode = None
    for candidate,other in ((US,IT),(IT,US)):
        points = [p for p,m in grouped.items() if m == candidate and p not in mixed]
        wide = sum(bool(re.search(r"\d{2,3}[,.]",rows[r][c])) for r,c in points)
        if (len(points) >= 6 and statement and (years and dollar or summary)
                and len({r for r,c in points}) >= 3
                and len({c for r,c in points}) >= 2 and wide >= 2
                and len(points) >= 3*votes[other] and not repeats[other]
                and candidate == US and _us_context(rows)):
            mode = candidate
        if repeats[candidate] >= 2 and not repeats[other]:
            mode = candidate
    # A small annual statement can still show conflicting punctuation.
    # Flag the outliers, but never use this weaker signal to convert values.
    pattern = mode
    if not pattern and statement and years and votes[US] >= 3 and votes[US] >= 2*votes[IT]:
        pattern = US
    if (not pattern and shared_currency and (statement or years or dollar or money)
            and votes[US] and votes[IT] and sum(votes.values()) >= 4):
        # A single damaged multi-group amount can flip an entire currency
        # table to the wrong scale. This risk applies to every currency.
        risky.update(grouped)
    if pattern:
        for point,m in grouped.items():
            if m != pattern and point not in mixed:
                risky.add(point)
        # A value like 60,034.216 amidst 3,500,000 and 15,100,000
        # could be a damaged thousands group. Leave the original visible.
        for r,row in enumerate(rows):
            if IDS.fullmatch(label(row[0])) or r in measure_rows or _FX.search(row[0]):
                continue
            for c,raw in enumerate(row):
                if not c or c in ids or c in excluded or len(raw)>64:
                    continue
                text = raw.strip().translate(SIGNS)
                if _GROUP.fullmatch(_bare_group(text)) and "." in text and "," in text:
                    risky.add((r,c))
    for c,count in fragments.items():
        if count >= 2 and statement:
            for r,row in enumerate(rows):
                if row[c] and row[c+1] and not (r == header and year_heading and _YEAR.fullmatch(label(row[c]))):
                    risky.add((r,c))
                    if _SPLIT.fullmatch(row[c].strip().translate(SIGNS)):
                        risky.add((r,c+1))
    hints = {p:m for p,m in grouped.items() if shared_currency and m == mode and p not in mixed and p not in risky}
    if not (hints or risky or mixed or unit_columns or ids) and shared_currency:
        if years:
            hints, review = _annual_formats(rows,header)
            if review:
                risky.update(hints)
        if not hints and labels:
            hints = _scaled_schedule(rows,header,grouped)
    return hints, risky, mixed


def _annual_periods(heads):
    periods = {}
    for c,text in enumerate(heads[1:],1):
        s = label(text)
        if year := _YEAR.fullmatch(s):
            periods[c] = year[1]
        elif _MONTH.match(s) and re.fullmatch(r"[a-z]+ \d{1,2}, (?:19|20)\d\d",s):
            periods[c] = s[-4:]
    return periods


def _scaled_schedule(rows, header, grouped):
    """Infer grouping only for repeated amounts in a scaled annual report."""
    title = rows[header][0]
    if (len(grouped) < 6 or IT in grouped.values()
            or not re.search(r"\b(?:thousands|millions|billions)\b",title,re.I)
            or not _us_context(rows)):
        return {}
    # Require explicit dollar units or American month-day-year headings
    # and financial labels. A year by itself does not determine a locale.
    periods = _annual_periods(rows[header])
    if len(periods) < 2 or len(set(periods.values())) != len(periods):
        return {}
    if not (re.search(r"\b(?:dollars?|USD)\b|\$",title,re.I)
            or all(_MONTH.match(rows[header][c]) for c in periods)):
        return {}
    whole = set()
    for r,row in enumerate(rows[header:],header):
        if (not row[0].strip() or IDS.fullmatch(label(row[0])) or _NOT_AMOUNT.search(row[0])
                or _RATE_LABEL.search(row[0]) or _OTHER_METRIC.search(row[0]) or _FX.search(row[0])):
            return {}
        for c,raw in enumerate(row[1:],1):
            text = raw.strip().translate(SIGNS)
            if _units(text) - {"USD"} or "%" in text:
                return {}
            if r == header:
                continue
            if ("." in text or "," in text) and (r,c) not in grouped and parse(text,IT):
                return {}
            if c in periods and re.fullmatch(r"\(?[1-9]\d{1,2}\)?",text) and parse(text,US):
                whole.add(r)
    # Corroborate the scale with integer amounts on independent rows.
    points = {p:m for p,m in grouped.items() if p[0] > header and p[1] in periods}
    if (len(whole) < 2 or len(points) < 6 or len({r for r,c in points}) < 3
            or len({c for r,c in points}) < 2):
        return {}
    return points


def _annual_formats(rows, header):
    """Suggest a scale for a complete, explicitly labelled annual schedule.

    A uniform change of scale can preserve every sum. Keep those suggestions
    in review unless the figures also supply independent decimal evidence.
    """
    heads = rows[header]
    years = [c for c,s in enumerate(heads) if c and _YEAR.fullmatch(label(s))]
    if len({_YEAR.fullmatch(label(heads[c]))[1] for c in years}) != len(years) or len(years)<2:
        return {}, False
    lines = range(header+1,len(rows))
    if len(lines)<3 or any(not rows[r][0].strip() or IDS.fullmatch(label(rows[r][0])) for r in lines):
        return {}, False
    points = [(r,c) for r in lines for c in years]
    title = label(heads[0])
    if re.fullmatch(r"(?:(?:annual|bond|market) )?(?:yields?|interest rates?)",title):
        # A yield is different from a growth rate, where 1,250% may be
        # entirely plausible. Require the same three-place style throughout.
        for mode,mark in ((US,"."),(IT,",")):
            anchor = False
            for r,c in points:
                s = rows[r][c].strip().translate(SIGNS)
                p = parse(s,mode)
                if not p or p[2] != "%" or p[1] != Decimal(".0005") or abs(p[0]) >= 100 or s.count(mark)!=1:
                    break
                anchor |= 0 < abs(p[0]) < 1
            else:
                return dict.fromkeys(points,mode), not anchor
        return {}, False

    if not _us_context(rows) or _annual_amounts(rows):
        return {}, False
    if (not (_STATEMENT.search(title) or _SCALE.search(title) or re.search(r"\bleases?\b",title))
            or any(_NOT_AMOUNT.search(rows[r][0]) or _FX.search(rows[r][0]) for r in lines)
            or not any(_STATEMENT.search(rows[r][0]) or _VALUE_LABEL.search(rows[r][0]) for r in lines)):
        return {}, False
    if not all(_US_GROUPED.fullmatch(rows[r][c].strip()) and parse(rows[r][c],US) for r,c in points):
        return {}, False
    covered = set()
    modes = [US]*len(heads)
    for eq in relations(rows):
        if len(eq)<3 or eq[-1][2] != -1 or any(c not in years for _,c,_ in eq):
            continue
        if balance(rows,eq,modes) not in ("exact","rounded"):
            return {}, False
        covered.update((r,c) for r,c,_ in eq)
    if covered.issuperset(points):
        return dict.fromkeys(points,US), True
    return {}, False


def _annual_amounts(rows):
    """A standalone statement line needs its own evidence for grouping.

    Require at least three year columns and repeated large figures on an
    explicitly monetary line, never a ratio or a generic list of numbers.
    """
    for r,row in enumerate(rows[:4]):
        if not _year_heading(row):
            continue
        years = [i for i,v in enumerate(row) if i and _YEAR.fullmatch(label(v))]
        if len(years) < 3:
            continue
        for line in rows[r+1:]:
            name = label(line[0])
            if (not re.search(r"\b(?:income|expenses?|profits?|taxes|revenue|sales|assets|liabilities|cash)\b",name)
                    or _NOT_AMOUNT.search(name) or re.search(r"\b(?:per|change)\b",name)
                    or _FX.search(name)):
                continue
            figures = [line[c].strip().translate(SIGNS) for c in years]
            if all(re.fullmatch(r"\(?[1-9]\d{0,2},\d{3}\)?",s) and parse(s,US) for s in figures) and sum(
                    bool(re.match(r"\(?\d{2,},",s)) for s in figures) >= 2:
                return US
    return None


def infer(rows, equations=None):
    """Infer conventions from independent numeric evidence. A lone 1,234 is ambiguous."""
    width = len(rows[0])
    per_column = [Counter() for _ in range(width)]
    header = _header_index(rows)
    heads = rows[header]
    ids = {c for c,s in enumerate(heads) if IDS.fullmatch(label(s))}
    # Measurements, prices and ratios may use a different precision and
    # convention from payments, even in a single fiscal-year column.
    measures = {c for c,s in enumerate(heads) if _NOT_AMOUNT.search(s)}
    unit_columns, measure_rows, metadata = _unit_layout(rows,header)
    unrelated = _unrelated_columns(rows,header)
    votes = Counter()
    # A decimal rate and a grouped amount can share a row. A monetary column
    # formatted as 1.234,00 does not establish that 4.105% means 4105%.
    unsafe_rate = set()
    currencies = [_units(s) for s in heads]
    fx_columns = {c for c,units in enumerate(currencies) if "fx" in units}
    fx_votes = [Counter() for _ in range(width)]
    reporting = {c for c,units in enumerate(currencies) if units}
    rates, amounts = set(), set()
    rate_votes = [Counter() for _ in range(width)]
    dollars = groups = 0
    foreign = False
    for r,row in enumerate(rows):
        if r > header and IDS.fullmatch(label(row[0])):
            continue
        units = _row_units(row,unit_columns) if r > header else set()
        for c,raw in enumerate(row):
            if c in ids or len(raw)>64:
                continue
            raw = raw.translate(SIGNS)
            if not any(mark in raw for mark in ".,%"+MONEY) and not _CURRENCY.search(raw):
                continue
            if _ATTACHED_SUFFIX.fullmatch(raw.strip()):
                continue
            us, it = parse(raw,US), parse(raw,IT)
            if not us and not it:
                continue
            row_units = units if c in reporting else units | metadata.get(r,set())
            value,_,unit = us or it
            if unit != "%" and not (c in fx_columns or "fx" in row_units) and (
                    r in measure_rows or c in measures):
                continue
            if unit == "%":
                rates.add(c)
                if us and it and us != it:
                    unsafe_rate.add((c, US if "," in raw else IT))
            else:
                amounts.add(c)
                currencies[c].update(row_units)
                if unit:
                    currencies[c].add(_SYMBOLS.get(unit,unit))
                if (c in fx_columns or "fx" in row_units) and us and it and us != it:
                    unsafe_rate.add((c, US if "," in raw else IT))
            # A printed zero is still a value, but cannot settle the scale
            # of a different cell. It may just be a formatting placeholder.
            if not value:
                continue
            if c not in unrelated:
                dollars += int(unit in ("$","USD"))
                foreign |= unit not in ("","%","$","USD")
                groups += int(unit != "%" and bool(us) and "," in raw)
            if bool(us) != bool(it):
                mode = US if us else IT
                weight = 2 if raw.count(",")+raw.count(".") >= 2 else 1
                if unit == "%":
                    rate_votes[c][mode] += weight
                elif c in fx_columns or "fx" in row_units:
                    fx_votes[c][mode] += weight
                else:
                    if c not in unrelated:
                        votes[mode] += weight
                    per_column[c][mode] += weight

    def strong(counts):
        if len(counts) == 1 and max(counts.values()) >= 2:
            return next(iter(counts))
    common = strong(votes)
    if not common and not votes:
        checks = equations if equations is not None else relations(rows)
        # An attribution can establish the scale of its own signed amounts
        # without proving a missing component or an unrelated line nearby.
        # Keep these checks out of blanket locale inference. The stricter
        # _attribution_groups validates distinct, exact period comparisons.
        common = convention(rows, (eq for eq in checks
            if not (len(eq) == 3 and _same_attribution(*(label(rows[r][0]) for r,c,_ in eq)))
            and not any(r in measure_rows or c in measures or c in unrelated for r,c,_ in eq)))
        us_context = not foreign and _us_context(rows)
        if not common and dollars and groups >= 2 and us_context and not any(v[IT] for v in rate_votes):
            common = US
        if not common and us_context:
            common = _annual_amounts(rows)
        # A cash roll-forward with ordinary whole payments mixed with
        # grouped payments can corroborate a thousands separator. Never
        # assume a blank operating line was a zero in order to get a tie.
        headings = {label(row[0]) for row in rows}
        if not common and {"opening balance","closing balance","net movement"} <= headings:
            payments = [s for r,row in enumerate(rows) if r > header and r not in measure_rows
                        for c,s in enumerate(row) if c and c not in ids and c not in measures and c not in unrelated]
            grouped = [s for s in payments if "%" not in s.translate(SIGNS) and parse(s,US) and parse(s,IT)
                       and ("." in s or "," in s)]
            units = [s for s in payments if re.fullmatch(r"(?:[1-9]\d{1,2}|\([1-9]\d{1,2}\))",s)]
            if len(grouped) >= 4 and len(units) >= 2:
                if all("," in s for s in grouped):
                    common = US
                elif all("." in s for s in grouped):
                    common = IT
    modes = []
    mixed_currency = len(set().union(*currencies)) > 1
    for c, column in enumerate(per_column):
        # A column mixing units cannot safely use one blanket convention.
        # Unambiguous amounts still parse normally with an automatic hint.
        isolated = mixed_currency or "fx" in currencies[c] or c in unrelated or (c in measures and c not in rates)
        borrowed = None if isolated else common
        mode = strong(column) or borrowed or AUTO
        if "fx" in currencies[c]:
            # A year column can contain both Net income and EUR/USD.
            # The amount's punctuation says nothing about the quote.
            mode = (strong(fx_votes[c]) or AUTO) if not column else AUTO
        if c in rates and c not in amounts:
            mode = strong(rate_votes[c]) or mode
        if len(currencies[c]) > 1:
            mode = AUTO
        if (c,mode) in unsafe_rate:
            mode = AUTO
        modes.append("text" if c in ids else mode)
    return modes


def _blocks(cells, sizes):
    if sizes is None:
        yield 0, cells
        return
    if (not isinstance(sizes,list) or not sizes or any(type(n) is not int or n < 1 for n in sizes)
            or sum(sizes)+len(sizes)-1 != len(cells)):
        raise ValueError("Invalid table boundaries")
    offset = 0
    for n in sizes:
        if offset and any(cells[offset-1]):
            raise ValueError("Missing separator")
        yield offset, cells[offset:offset+n]
        offset += n+1


def _masked_blocks(cells, sizes, redacted):
    blocks = list(_blocks(cells,sizes))
    if redacted is None:
        redacted = [[] for _ in blocks]
    if not isinstance(redacted,list) or len(redacted) != len(blocks):
        raise ValueError("Invalid table masks")
    for (offset,block), keys in zip(blocks, redacted):
        if not isinstance(keys,list) or len(keys) > len(block)*len(block[0]):
            raise ValueError("Invalid table mask")
        masked = set()
        for key in keys:
            if not isinstance(key,str) or not re.fullmatch(r"[0-9]{1,5}:[0-9]{1,5}",key):
                raise ValueError("Invalid masked cell")
            r,c = map(int,key.split(":"))
            if r >= len(block) or c >= len(block[r]) or block[r][c] != "":
                raise ValueError("Masked cells must remain blank")
            masked.add((r,c))
        yield offset, block, masked


def _product_groups(rows, header, modes, excluded, *, quantity_names=()):
    """Resolve grouped counts only within a corroborated product comparison.

    A dollar sign alone cannot distinguish 5,500 from 5.500. Require the
    same grouping on multiple products and independent dollar prices for
    each. Only explicit *total* hours can follow those counts, never rates.
    """
    metrics = ["count" if name in quantity_names else _product_metric(name)
               for name in (label(row[0]) for row in rows)]
    if "count" not in metrics[header+1:] or not _us_context(rows):
        return set()
    columns = [c for c,h in enumerate(rows[header]) if c and modes[c] in (AUTO,US)
               and h.strip() and not (_NOT_AMOUNT.search(h) or _units(h))]
    if len(columns) < 2:
        return set()
    groups = {}
    prices = Counter()
    for r,row in enumerate(rows):
        if any(_SCALE.search(s) or _units(s) - {"USD"} for s in row):
            return set()
        if r <= header or IDS.fullmatch(label(row[0])):
            continue
        grouped = set()
        for c in columns:
            s = row[c].strip().translate(SIGNS)
            if metrics[r] in ("count","hours"):
                if (r,c) in excluded:
                    return set()
                if _COUNT_GROUP.fullmatch(s):
                    grouped.add(c)
                elif not re.fullmatch(r"0|[1-9][0-9]*",s):
                    return set()
            elif s.startswith("$") or "," in s:
                us = parse(s,US)
                if not us and parse(s,IT):
                    return set()
                # One unambiguous dollar decimal or two whole-dollar rows.
                if metrics[r] == "price" and s.startswith("$") and us and us[0] > 0 and (r,c) not in excluded:
                    if "." in s and not parse(s,IT):
                        prices[c] += 2
                    elif "," not in s and "." not in s:
                        prices[c] += 1
        if len(grouped) >= 2:
            groups[r] = grouped
    priced = {c for c in columns if prices[c] >= 2}
    supported = set()
    for r,cols in groups.items():
        if metrics[r] == "count" and len(cols & priced) >= 2:
            supported.update(cols & priced)
    return {(r,c) for r,cols in groups.items() if len(cols & supported) >= 2 for c in cols & supported}


def _attribution_groups(rows, modes):
    """Disambiguate only printed amounts supported by a signed attribution.

    Require a self-contained statement section: a title repeated as a
    subtotal, the signed minority adjustment, and the parent's share.
    Two distinct columns must balance exactly and reject decimal commas.
    """
    if len(rows)<4 or len(rows[0])<3 or any(rows[0][1:]):
        return set()
    title = label(rows[0][0])
    if (label(rows[-3][0]) != title or not _us_context(rows)
            or not _same_attribution(title,label(rows[-2][0]),label(rows[-1][0]))):
        return set()
    if any(not row[0].strip() or IDS.fullmatch(label(row[0])) or _NOT_AMOUNT.search(row[0])
           or _FX.search(row[0]) or _RATE_LABEL.search(row[0]) for row in rows):
        return set()
    # A decimal point, explicit currency, or percentage needs its own
    # convention. Don't spread this evidence to a different block.
    if any(re.search(r"[.％%]",s) or _CURRENCY.search(s) for row in rows for s in row[1:]):
        return set()
    end = len(rows)-3
    wins, points = set(), set()
    verified, partial = set(), set()
    for c in range(1,len(modes)):
        column = [line[c].strip() for line in rows[1:]]
        if not any(column):
            continue  # Empty padding of a stacked range.
        if modes[c] != AUTO:
            return set()
        terms = column[-3:]
        us = [parse(s,US) for s in terms]
        it = [parse(s,IT) for s in terms]
        if not all(us+it) or any(p[2] for p in us+it):
            return set()
        a,b,total = (p[0] for p in us)
        if a+b != total:
            return set()
        if abs(it[0][0]+it[1][0]-it[2][0]) <= sum(p[1] for p in it):
            continue
        wins.add((a,b,total))
        start = end
        # Only include preceding components when they independently tie.
        # Never count a dash, an OCR fragment or a blank as zero.
        parts = [parse(s,US) for s in column[:-3]]
        if len(parts)>=2 and all(parts) and sum(p[0] for p in parts)==a:
            alternate = [parse(s,IT) for s in column[:-3]]
            if all(alternate) and (abs(sum(p[0] for p in alternate)-it[0][0]) >
                                   sum(p[1] for p in alternate)+it[0][1]):
                start = 1
                verified.add(c)
        elif (len(parts) >= 4 and parts.count(None) == 1 and
              all(p or s in ("–","—") for p,s in zip(parts,column))):
            partial.add(c)
        for r in range(start,len(rows)):
            if _US_GROUPED.fullmatch(rows[r][c].strip()):
                points.add((r,c))
    # A dash is never a zero. A partial schedule may inherit the scale
    # of that same line if another period fully reconciles it, a third
    # period prints a smaller whole amount, and the signed totals agree.
    if verified and partial and len(wins)>=2:
        for r,row in enumerate(rows[1:end],1):
            if (any((r,c) in points for c in verified) and
                    any(re.fullmatch(r"\(?[1-9][0-9]{0,2}\)?",s.strip()) and parse(s,US)
                        for s in row[1:])):
                points.update((r,c) for c in partial if _US_GROUPED.fullmatch(row[c].strip()))
    return points if len(wins)>=2 else set()


def _checked_groups(rows, equations, modes, risky, measures):
    """Interpret a suspect mark only when one scale fits every complete check.

    Limit the search to three suspect tokens per equation. A second plausible
    scale within the printed rounding intervals vetoes a change, even if the
    integer reading balances exactly. Retain scaleRisk in the final report.
    """
    if (not risky or not _us_context(rows) or
            not any("$" in s and parse(s,US) for row in rows for s in row[1:])):
        return {}
    accepted, veto = {}, set()
    signed, pending = {}, []
    for eq in equations:
        points = {(r,c) for r,c,_ in eq}
        targets = points & risky
        if (not 1 <= len(targets) <= 3 or eq[-1][2] != -1 or
                any(r in measures or modes[c] != US or IDS.fullmatch(label(rows[r][0]))
                    or _FX.search(rows[r][0]) for r,c in points)):
            continue
        if not any(_STATEMENT.search(rows[r][0]) or _VALUE_LABEL.search(rows[r][0]) for r,c in points):
            continue
        whole, decimal, hints = {}, {}, {}
        for r,c in points:
            raw = rows[r][c].strip().translate(SIGNS)
            if (r,c) in targets:
                bare = raw.strip(" $()+-")
                if not re.fullmatch(r"[1-9][0-9]{0,2}[.,][0-9]{3}",bare):
                    break
                mode = US if "," in bare else IT
                hints[r,c] = mode
                decimal[r,c] = parse(raw,IT if mode == US else US)
                if not decimal[r,c]:
                    break
            reading = parse(raw,hints.get((r,c),US))
            if not reading or reading[1] != UNIT or reading[2] not in ("","$"):
                break
            whole[r,c] = reading
        else:
            state = _evaluate(eq,lambda r,c: whole[r,c])
            ambiguous = any(_evaluate(eq,lambda r,c: decimal[r,c] if (r,c) in subset else whole[r,c])
                            != "different" for n in range(1,len(targets)+1)
                            for subset in combinations(targets,n))
            # A signed attribution may have one uniformly grouped period.
            # Require two other distinct periods on these exact same lines
            # whose ungrouped adjustments independently rule out decimals.
            section = tuple(r for r,c,_ in eq)
            if (state == "exact" and len(eq) == 3 and
                    _same_attribution(*(label(rows[r][0]) for r in section))):
                if not ambiguous:
                    signed.setdefault(section,set()).add(tuple(whole[r,c][0] for r,c,_ in eq))
                elif (len(targets) == 3 and set(hints.values()) == {US}
                      and any(p[2] == "$" for p in whole.values())):
                    pending.append((section,hints))
                    continue
            if state == "different" or ambiguous:
                veto.update(targets)
            else:
                accepted.update(hints)
    for section,hints in pending:
        if len(signed.get(section,())) >= 2:
            accepted.update(hints)
    return {p:m for p,m in accepted.items() if p not in veto}


def _gross_amounts(rows, styles, start, previous):
    """Distinguish a monetary gross margin from a rate without a printed %.

    Some statements split sales and cost of sales into adjacent tables.
    Require the same component labels in each split section. Both subtotals
    must already have independent grouping evidence. Never borrow a locale.
    """
    gross = len(styles)-1
    cost = gross-1
    if (cost < start or label(rows[gross][0]) != "gross margin" or
            _ROLE.get(label(rows[cost][0])) != "cost"):
        return
    sales = cost-1
    if sales < start or _ROLE.get(label(rows[sales][0])) != "sales":
        sales = start-2
        count = cost-start-1
        if (previous is None or count < 2 or sales-count-1 < previous or
                _ROLE.get(label(rows[start][0])) != "cost" or any(rows[start][1:]) or
                _ROLE.get(label(rows[sales-count-1][0])) != "sales" or any(rows[sales-count-1][1:]) or
                _ROLE.get(label(rows[sales][0])) != "sales"):
            return
        for i in range(1,count+1):
            name = label(rows[cost-i][0])
            if not name or name != label(rows[sales-i][0]):
                return
    wins = set()
    columns = []
    for c in range(1,len(rows[gross])):
        raw = [rows[r][c].strip() for r in (sales,cost,gross)]
        if not any(raw):
            continue
        if (styles[sales][c] != US or styles[cost][c] != US or
                not all(_US_GROUPED.fullmatch(s) for s in raw)):
            return
        parts = [parse(s,US) for s in raw]
        rate = parse(raw[-1],IT)
        if not rate or not all(parts) or any(p[0] <= 0 for p in parts):
            return
        amounts = [p[0] for p in parts]
        if (abs(amounts[0]-amounts[1]-amounts[2]) > sum(p[1] for p in parts) or
                _rate_balance((parts[2],parts[0],(rate[0],rate[1],"%")),False) != "different"):
            return
        wins.add(tuple(amounts))
        columns.append(c)
    if len(wins) >= 2:
        styles[gross] = styles[gross][:]
        for c in columns:
            styles[gross][c] = US


# These are draft suggestions, never evidence for an unattended insert.
# Preserve the original tokens and require confirmation of the separator.
_MONEY_HEADING = re.compile(r"\b(?:fares?|fees?|tuition|salar(?:y|ies)|dollars?|USD)\b|\$", re.I)


# Whole numbers in a financial grid can all be off by 1,000 and still
# reconcile. These checks only justify showing a proposal, never a write.
_FINANCIAL_COLUMN = re.compile(r"\b(?:book value|carrying (?:amount|value)|balances?|"
                               r"premiums?|principal|depreciation|tax)\b", re.I)


def _schedule_groups(rows, header, modes):
    """Recognize a recurring balance by matching successive transactions."""
    body = range(header+1,len(rows))
    labels = [label(s) for s in rows[header][1:]]
    if (len(body)<4 or len(set(labels)) != len(labels) or not all(labels)
            or any(not rows[r][0].strip() for r in body)):
        return set()
    amounts = {}
    groups = set()
    for c,head in enumerate(rows[header][1:],1):
        # A qualifier such as "interest income @ 4%" describes a cash
        # amount. A rate or a per-unit quotation is never a payment.
        # Match only the space immediately before @. Trim earlier padding
        # once, so the search never rescans a run of spaces at each offset.
        term, *qualifier = re.split(r"\s@\s*\d+(?:\.\d+)?%", head, maxsplit=1)
        if qualifier:
            term = term.rstrip()
            suffix = re.sub(r"\brates?\b","",qualifier[0],flags=re.I)
            if _NOT_AMOUNT.search(suffix) or _RATE_LABEL.search(suffix):
                continue
        if (modes[c] not in (US,AUTO) or _NOT_AMOUNT.search(term) or _RATE_LABEL.search(term)
                or _SCALE.search(head) or _OTHER_METRIC.search(head)
                or not (_STATEMENT.search(term) or _FINANCIAL_COLUMN.search(term))):
            continue
        column = {}
        for r in body:
            raw = rows[r][c].strip()
            if not raw:
                continue
            number = parse(raw,US)
            if not number or number[1] != UNIT or number[2] == "%":
                break
            column[r] = number[0]
        else:
            if len(column) >= max(4,len(body)-1):
                amounts[c] = column
                if modes[c] == AUTO:
                    groups.update((r,c) for r in column if _COUNT_GROUP.fullmatch(_bare_group(rows[r][c])))
    if len(amounts) < 3 or len(groups) < 6:
        return set()
    # Either the next opening is the previous closing, or the next
    # balance changes by a separately printed movement. Require *all*
    # consecutive balances to agree and at least three distinct matches.
    for values in amounts.values():
        for other in amounts.values():
            if values is other:
                continue
            pairs = [(values[r-1], values[r], other[r]) for r in body
                     if r in values and r-1 in values and r in other]
            if len(pairs) < len(body)-2 or len({a for a,b,x in pairs}) < 3:
                continue
            if (all(a == x for a,b,x in pairs)
                    or all(a - b == x for a,b,x in pairs)
                    or all(b - a == x for a,b,x in pairs)):
                return groups
    return set()


def _subtotal_groups(rows, header, modes, annual):
    """Recognize paired year totals or the two sides of a trial balance."""
    if len(rows[0]) != 3 or any(m not in (US,AUTO) for m in modes[1:3]):
        return set()
    end = len(rows)-1
    while end > header and not any(rows[end]):
        end -= 1
    total = label(rows[end][0])
    if total not in ("total","totals","grand total") and (total or not annual):
        return set()
    first = header+1
    if not annual:
        heads = rows[header][1:]
        if any(_numeric_text(s) for s in heads):
            first = header
        elif {label(s).removesuffix("s") for s in heads} != {"debit","credit"}:
            return set()
    if end-first < 3 or len({label(row[0]) for row in rows[first:end] if _STATEMENT.search(row[0])}) < 2:
        return set()
    # A damaged column supplies no arithmetic evidence. The other side
    # of a ledger can still have an independently verifiable printed sum.
    columns = {1:{},2:{}}
    damaged = set()
    for r in range(first,end+1):
        if r < end and not rows[r][0].strip():
            return set()
        for c in columns:
            raw = rows[r][c].strip()
            if not raw:
                continue
            parsed = parse(raw,US)
            if not parsed:
                if annual or any(x in raw for x in ",.") or _numeric_text(raw):
                    return set()
                damaged.add(c)
            elif _COUNT_GROUP.fullmatch(_bare_group(raw)) or re.fullmatch(r"[1-9]\d{0,2}", raw):
                columns[c][r] = parsed[0]
            else:
                return set()
    left,right = columns.values()
    if any(end not in col or len(set(col.values())) < 4 for col in columns.values()):
        return set()
    if annual:
        if left.keys() != right.keys():
            return set()
    elif left[end] != right[end] or left.keys() & right.keys() != {end}:
        return set()
    for c,values in columns.items():
        if c not in damaged and sum(value for r,value in values.items() if r != end) != values[end]:
            return set()
    return {(r,c) for c in columns if modes[c] == AUTO and c not in damaged
            for r in columns[c] if _COUNT_GROUP.fullmatch(_bare_group(rows[r][c]))}


_DISCRETE = re.compile(r"(?:populations?|headcount|people|households?|employees|students|residents|visitors|attendees)")


def _count_columns(rows, header, modes):
    """Offer integer counts, never infer a convention for the price alongside."""
    heads = [label(s) for s in rows[header]]
    quantity = {"units","qty","quantity","quantities"}
    yearly = heads[0]=="year" and all(_YEAR.fullmatch(label(row[0])) or label(row[0])=="total"
                                      for row in rows[header+1:])

    def discrete(s):
        return (_DISCRETE.fullmatch(s) or
                (yearly and re.fullmatch(r"(?:total )?(?:count|number) of [a-z]+",s)
                 and not _NOT_AMOUNT.search(s) and not _RATE_LABEL.search(s)))

    columns = [c for c,s in enumerate(heads) if c and modes[c] == AUTO and
               (s in quantity or discrete(s) or _product_metric(s) == "count")]
    if not columns or any(_NOT_AMOUNT.search(s) or _RATE_LABEL.search(s) for c,s in enumerate(heads)
                          if c not in columns):
        return set()
    for row in rows:
        if any(_IDENTIFIER.search(s) or IDS.fullmatch(label(s)) or _SCALE.search(s)
               or _units(s) - {"USD"} or ("." in s and _GROUP.fullmatch(_bare_group(s)))
               or ("," in s and parse(s,IT) and not parse(s,US)) for s in row):
            return set()
    body = range(header+1,len(rows))
    if len({rows[r][0] for r in body if rows[r][0].strip()}) < 3:
        return set()

    def priced(c):
        if _product_metric(heads[c]) != "price" or not any("$" in rows[r][c] for r in body):
            return False
        for r in body:
            price = parse(rows[r][c],US)
            if not price or price[2] == "%" or price[1] < Decimal(".005"):
                return False
        return True

    inventory = any(priced(c) for c in range(len(heads)))
    result = set()
    for c in columns:
        values = {r:rows[r][c].strip() for r in body}
        points = {r for r,s in values.items() if _COUNT_GROUP.fullmatch(s)}
        if (len({values[r] for r in points}) < 4
                or any(not re.fullmatch(r"0|[1-9][0-9]{0,2}",s) for r,s in values.items() if r not in points)
                or all(_YEAR.fullmatch(values[r].replace(",","")) for r in points)):
            continue
        # A bare "quantity" can measure something divisible. Insist on
        # repeated round lots and an independently priced inventory.
        if heads[c] in quantity and (not inventory or not all(values[r].endswith("0") for r in points)):
            continue
        result.update((r,c) for r in points)
    return result


def _section_groups(rows, header, modes, annual):
    """Check full financial sections with explicit titles and exact printed sums."""
    width = len(rows[0])
    if not 3 <= width <= 8 or any(m != AUTO for m in modes[1:width]):
        return set()
    first = header+1 if annual else header
    if first >= len(rows):
        return set()
    # Do not mistake a heading merged into the first transaction for a
    # separate title. A headerless list must end in a printed Total.
    captions = [r for r in range(first,len(rows)) if not any(rows[r][1:])]
    if not captions:
        if annual or label(rows[-1][0]) not in ("total","totals"):
            return set()
        captions = [first]
    if captions[0] != first:
        return set()

    result = set()
    for start,end in zip(captions,captions[1:]+[len(rows)]):
        title = label(rows[start][0])
        if not (_STATEMENT.search(title) or _VALUE_LABEL.search(title) or _MONEY_HEADING.search(title)):
            return set()
        body = start if any(rows[start][1:]) else start+1
        if end-body < 3:
            return set()
        amounts,groups = [],set()
        for r in range(start,end):
            name = rows[r][0]
            if (IDS.fullmatch(label(name)) or _IDENTIFIER.search(name) or _NOT_AMOUNT.search(name)
                    or _RATE_LABEL.search(name) or _OTHER_METRIC.search(name)
                    or _SCALE.search(name) or _units(name) - {"USD"}):
                return set()
            if r < body:
                continue
            if not name.strip() and r < end-1:
                return set()
            numbers = []
            for c,raw in enumerate(rows[r][1:],1):
                printed = parse(raw,US)
                if not printed or printed[1] != UNIT or printed[2] not in ("","$","USD"):
                    return set()
                if _COUNT_GROUP.fullmatch(_bare_group(raw)):
                    groups.add((r,c))
                elif not re.fullmatch(r"0|[1-9][0-9]{0,2}",_bare_group(raw)):
                    return set()
                numbers.append(printed[0])
            amounts.append(tuple(numbers))
        if (len(set(amounts)) < 3 or len(groups) < 4 or len({c for r,c in groups}) < 2):
            return set()
        if label(rows[end-1][0]) in ("","total","totals",title):
            columns = list(zip(*amounts))
            if len(set(columns)) < 2 or not all(sum(col[:-1]) == col[-1] for col in columns):
                return set()
        elif annual or width < 4 or not all(sum(row[:-1]) == row[-1] for row in amounts):
            return set()
        # Even exact sums can hold at a scale 1,000 times smaller.
        result.update(groups)
    return result


def _complete_groups(values, *, round_lots=False):
    """Require distinct intact figures, with no gaps or column of calendar years."""
    unique = set(values)
    return (len(unique)>=3 and all(_COUNT_GROUP.fullmatch(s) for s in unique)
            and not all(_YEAR.fullmatch(s.replace(",","")) for s in unique)
            and (not round_lots or all(s.endswith("00") for s in unique)))


def _series_groups(rows, header, modes):
    """Propose whole amounts only within a consistent labeled series."""
    rows = _unpadded(rows)
    if (not 4 <= len(rows) <= 150 or len(rows[0]) > 16
            or any(len(s)>256 for row in rows for s in row) or not _us_context(rows)):
        return set()
    heads = rows[header]
    # A caption can occupy a separate line above the years.
    if (header + 1 < len(rows) and not any(s.strip() for s in heads[1:])
            and _year_heading(rows[header+1])):
        header += 1
        heads = rows[header]
    years = [match[1] for s in heads[1:] if (match := _YEAR.fullmatch(label(s)))]
    annual = (len(set(years)) >= 2 and len(years) == len(set(years)) == len(heads)-1)
    labels = [s for row in rows[:header] for s in row] + [heads[0]]
    if any(_NOT_AMOUNT.search(s) or _RATE_LABEL.search(s) or _SCALE.search(s) for s in labels):
        return set()
    if any(_IDENTIFIER.search(s) or _FX.search(s) or _units(s) - {"USD"} for s in labels + heads[1:]):
        return set()
    added = _section_groups(rows,header,modes,annual)
    if added:
        return added
    schedule = len(heads)>3 and label(heads[0]) in ("date","year","years","period","month","quarter")
    if len(heads) == 3 or schedule:
        for row in rows[header+1:]:
            if (_IDENTIFIER.search(row[0]) or _NOT_AMOUNT.search(row[0]) or _SCALE.search(row[0])
                    or _RATE_LABEL.search(row[0]) or any(_units(s) - {"USD"} for s in row)
                    or any("," in s and parse(s,IT) and not parse(s,US) for s in row[1:])):
                break
        else:
            proposals = (_schedule_groups(rows,header,modes) if schedule
                         else _subtotal_groups(rows,header,modes,annual))
            if proposals:
                return proposals
    # A damaged year or money heading can be read as an amount itself.
    # A dollar sign on that cell cannot establish a monetary column.
    if any((_numeric_text(h) and not _YEAR.fullmatch(label(h)))
           or (_SCALE.search(h) and re.search(r"\b(?:19|20)\d{2}\b",h)) for h in heads[1:]):
        return set()
    columns = defaultdict(list)
    wholes = Counter()
    for r in range(header+1, len(rows)):
        row = rows[r]
        if (not row[0].strip() or _IDENTIFIER.search(row[0]) or _NOT_AMOUNT.search(row[0])
                or _RATE_LABEL.search(row[0]) or _FX.search(row[0]) or _SCALE.search(row[0])
                or _units(row[0]) - {"USD"}):
            continue
        for c,raw in enumerate(row[1:],1):
            if modes[c] != AUTO or not heads[c].strip() or not raw:
                continue
            if _units(raw) - {"USD"} or "%" in raw:
                return set()
            if _RATE_LABEL.search(heads[c]) or _NOT_AMOUNT.search(heads[c]) or _SCALE.search(heads[c]):
                continue
            if _COUNT_GROUP.fullmatch(_bare_group(raw)) and parse(raw,US):
                columns[c].append((r,c))
            elif re.fullmatch(r"\(?[1-9][0-9]{1,2}\)?",raw):
                wholes[c] += 1
            elif _COUNT_GROUP.fullmatch(raw.strip("| ").removesuffix(".")):
                continue  # Never convert the damaged cell or use it as a vote.
            elif any(ch.isdigit() for ch in raw) and ("." in raw or "," in raw):
                # Conflicting decimal or damaged grouping evidence.
                return set()
    result = set()
    for c,points in columns.items():
        values = {_bare_group(rows[r][c]) for r,c in points}
        if len(values) < 3:
            continue
        if _MONEY_HEADING.search(heads[c]) and (wholes[c] >= 2 or len(values) >= 4):
            result.update(points)
    points = {p for col in columns.values() for p in col}
    # A dollar caption can support other financial headings on a
    # complete grid. Unrelated columns keep their original interpretation.
    money = [c for c in columns if _STATEMENT.search(heads[c]) and not _OTHER_METRIC.search(heads[c])]
    if (len(money)>=2 and any(_units(heads[c])=={"USD"} for c in money)
            and len({label(heads[c]) for c in money})==len(money)
            and len({label(row[0]) for row in rows[header+1:]})==len(rows)-header-1
            and all(len(columns[c])==len(rows)-header-1 and
                    _complete_groups(rows[r][c] for r,_ in columns[c]) for c in money)):
        result.update(p for c in money for p in columns[c])
    if annual and len(columns) >= 2:
        pairs = Counter(r for r,c in points)
        # Two annual columns rounded to tens over many distinct categories
        # suggest grouped counts. Measurements, quotes and IDs never qualify.
        if (sum(n >= 2 for n in pairs.values()) >= 5
                and len({rows[r][0] for r in pairs}) >= 5
                and len({rows[r][c] for r,c in points}) >= 8
                and all(_bare_group(rows[r][c]).endswith("0") for r,c in points)):
            result.update(points)
    # A total can also work at a scale 1,000 times smaller. Even a
    # consistent series needs explicit review of the proposed grouping.
    if points:
        checks = set()
        support = set()
        for eq in row_totals(rows,header):
            state = _evaluate(eq, lambda r,c: parse(rows[r][c],US))
            if state == "different" and _evaluate(eq, lambda r,c: parse(rows[r][c],IT)) in ("exact", "rounded"):
                return set()  # Another convention fits a conflicting total.
            if state == "exact":
                checks.add(tuple(rows[r][c] for r,c,_ in eq))
                support.update((r,c) for r,c,_ in eq)
        if len(columns) >= 2 and len(checks) >= 3 and len(points & support) >= 4:
            result.update(points & support)
    return result | _count_columns(rows,header,modes)


def _whole_amount(value):
    return value is not None and value[1] == UNIT and value[2] in ("","$","USD")


def _unit_count_heading(text):
    count, _, unit = text.partition(" ")
    return (unit == "units" and bool(count) and count[0] in "123456789"
            and all(c in "0123456789," for c in count))


def _statement_lines(rows, header):
    """Match complete printed subtotals to their own components."""
    result = set()
    for r in range(2,len(rows)):
        first,second,third = rows[r-2:r+1]
        a,b,c = [label(row[0]) for row in (first,second,third)]
        deduct = (re.fullmatch(r"(?:sales|revenue|(?:gross|manufacturing|contribution) (?:profit|margin))",a)
                  and re.search(r"\b(?:cost|costs|expenses)\b",b)
                  and re.fullmatch(r"(?:(?:gross|manufacturing|contribution) (?:profit|margin)|operating income)",c))
        # A dollar numerator used in EPS is an amount. EPS itself is a rate.
        basis = c.removesuffix(" earnings per share") if " used in " in c else c
        numerator = (a.startswith("net income") and b.startswith("less") and c.startswith("net income")
                     and not any(_NOT_AMOUNT.search(s) or _RATE_LABEL.search(s) or _OTHER_METRIC.search(s)
                                 for s in (a,basis)))
        rates = [re.search(r"\(([1-9][0-9]?)%\)$",s) for s in (b,c)]
        split = (all(rates) and sum(int(x[1]) for x in rates)==100
                 and all(_STATEMENT.search(s) and not _NOT_AMOUNT.search(s.split("(")[0]) for s in (a,b,c)))
        if not split and (not (deduct or numerator) or _NOT_AMOUNT.search(b) or _OTHER_METRIC.search(b)):
            continue
        for j in range(1,len(first)):
            heading = rows[header][j]
            if header < r-2 and not _unit_count_heading(label(heading)):
                if _RATE_LABEL.search(heading) or _OTHER_METRIC.search(heading) or _NOT_AMOUNT.search(heading):
                    continue
            raw = [row[j] for row in (first,second,third)]
            values = [parse(s,US) for s in raw]
            if not all(_whole_amount(v) for v in values):
                continue
            x,y,z = [v[0] for v in values]
            if not x or not y or not z:
                continue
            if split:
                exact = "$" in raw[0] and y+z == x and x*int(rates[0][1]) == y*100
            else:
                exact = "$" in raw[2] and (y<0 or deduct and "$" in raw[0]) and x-abs(y) == z
            if exact:
                result.update((r-2+i,j) for i in range(3))
    return result


def _parallel_groups(rows, header):
    """Require the same operation across distinct, independently priced rows."""
    if len(rows[0])<4 or len(rows)-header<4 or _year_heading(rows[header]):
        return set()
    heads = rows[header][1:4]
    body = range(header+1,len(rows))
    if (len({label(rows[r][0]) for r in body if rows[r][0].strip()}) < 3
            or _OTHER_METRIC.search(heads[2]) or _NOT_AMOUNT.search(heads[2])):
        return set()
    positions = [(r,c) for r in body for c in (1,2,3)]
    if not any("$" in rows[r][c] for r in range(header,len(rows)) for c in (1,2,3)):
        return set()
    values = {p:parse(rows[p[0]][p[1]],US) for p in positions}
    if (not _NOT_AMOUNT.search(heads[1]) and label(heads[2])=="change in "+label(heads[1].split("(")[0])
            and label(rows[body.start][0])=="base" and rows[body.start][3] in ("—","–","")):
        changes = [values[r,2] for r in body]+[values[r,3] for r in body[1:]]
        if (len(set(changes))>=3 and all(_whole_amount(p) for p in changes)
                and all(values[r,2][0]-values[body.start,2][0]==values[r,3][0] for r in body[1:])):
            return {(r,c) for r,c in positions if c!=1}
    if (any(_NOT_AMOUNT.search(rows[r][0]) or _RATE_LABEL.search(rows[r][0]) for r in body)
            or not all(v and v[0] and v[2] in ("","$","USD") for v in values.values())):
        return set()
    printed = [tuple(values[r,c][0] for c in (1,2,3)) for r in body]
    if len(set(printed))<3:
        return set()
    if (label(heads[0])=="quantity" and _VALUE_LABEL.search(heads[1]) and _VALUE_LABEL.search(heads[2])
            and all(_whole_amount(values[r,1]) and values[r,1][2]=="" and _whole_amount(values[r,3]) for r in body)
            and all(x>0 and y>0 and x*y==z for x,y,z in printed)):
        return {(r,c) for r,c in positions if c!=2}
    if (re.search(r"\bfactor\b",heads[1],re.I) and not _NOT_AMOUNT.search(heads[0])
            and all(_whole_amount(values[r,c]) for r in body for c in (1,3))
            and len({y for x,y,z in printed if 0<y<1})>=2
            and all(values[r,2][2]=="" for r in body)
            and all(0<y<=1 and abs(x*y-z)<=abs(x)*values[r,2][1]+values[r,3][1]
                    for r,(x,y,z) in zip(body,printed))):
        return set(positions)
    if (any(_NOT_AMOUNT.search(s) or _RATE_LABEL.search(s) or _OTHER_METRIC.search(s) for s in heads)
            or any(v[1]!=UNIT for v in values.values())):
        return set()
    if all(x+y==z for x,y,z in printed) or all(x-y==z for x,y,z in printed):
        return set(positions)
    return set()


def _receipt_groups(rows):
    """Check receipt arithmetic without inferring any missing price or tax."""
    if len(rows[0])!=2:
        return set()
    names = [label(row[0]) for row in rows]
    if names[0] not in ("subtotal","sub total"):
        return set()
    total = next((r for r,s in enumerate(names) if r and (s in ("total","due") or s.endswith(" total"))),None)
    if not total or any(_NOT_AMOUNT.search(s.replace("%","")) for s in names[:total]):
        return set()
    values = [parse(_compact_decimal(row[1]),US) for row in rows]
    amounts = [v[0] if _whole_amount(v) else None for v in values]
    result = set()
    if (amounts[total] or 0)<=0 or (amounts[0] or 0)<=0:
        return set()
    if total+1<len(rows) and amounts[total+1]:
        tender = names[total+1]
        if total+2<len(rows) and names[total+2] in ("change","cash change"):
            if (not tender.startswith(("cash","paid","payment")) or amounts[total+2] is None
                    or amounts[total]+abs(amounts[total+2])!=amounts[total+1]):
                return set()
            result.update((r,1) for r in range(total,total+3))
        elif tender.startswith(("paid","payment","cash","charge","card","debit","credit")):
            if amounts[total]!=amounts[total+1]:
                return set()
            result.add((total+1,1))
    # A rounded receipt must also agree with the separate payment.
    if all(x is not None for x in amounts[:total]):
        tolerance = 1 if result else 0
        if abs(sum(amounts[:total])-amounts[total])>tolerance:
            return set()
        result.update((r,1) for r in range(total+1))
    if total>1 and "%" in names[1]:
        pct = re.search(r"(?<![0-9.,+-])([1-9][0-9]?)%",names[1])
        if not pct or not amounts[1] or abs(amounts[0]*int(pct[1])-amounts[1]*100)>50:
            return set()
        if result and abs(amounts[0]+amounts[1]-amounts[total])<=1:
            result.update(((0,1),(1,1)))
    return result if len(result)>=3 else set()


def _item_groups(rows):
    """Match printed quantities beside or attached to the item names."""
    if len(rows[0])!=3:
        return set()
    prices = [_compact_decimal(row[2]) for row in rows]
    if len(set(prices))<3 or not all(_COUNT_GROUP.fullmatch(s) and s.endswith("00") for s in prices):
        return set()
    for q,name in ((0,1),(1,0)):
        seen,quantities = set(),{}
        for r,row in enumerate(rows):
            text = row[name]
            count = row[q]
            if not count:
                prefix,_,rest = text.partition(" ")
                if re.fullmatch(r"[1-9][0-9]?",prefix):
                    count,text = prefix,rest
            if re.fullmatch(r"[1-9][0-9]?",count):
                quantities[r] = int(count)
            elif count and count!="?" and not (len(count)==1 and count.isalpha()):
                break
            if "%" in text:
                continue
            if (_NOT_AMOUNT.search(text) or _OTHER_METRIC.search(text) or _RATE_LABEL.search(text)
                    or sum(ch.isalpha() for ch in text)<3):
                break
            seen.add(label(text))
        else:
            if len(seen)<3 or (len(quantities)<len(rows) and len(set(quantities.values()))<2):
                continue
            # A unit price and a line total can look alike. Offer only
            # the rows backed by an actual count and round price lots.
            points = {(r,2) for r,n in quantities.items()
                      if "%" not in rows[r][name] and int(prices[r].replace(",",""))%(100*n)==0}
            if len(points)>=3 and len(points)*3>=len(rows)*2:
                return points
    return set()


def _spaced_integer_groups(rows):
    """Repeated, fully grouped numbers establish a separator in a numeric grid."""
    if not any(", " in s and s.count(",")>=2 for row in rows for s in row):
        return set()
    anchors,points = set(),set()
    for r,row in enumerate(rows):
        for c,raw in enumerate(row):
            if not raw or raw in ("—","–"):
                continue
            text = _compact_decimal(raw)
            if not _whole_amount(parse(text,US)):
                return set()
            if text.count(",")>=2:
                anchors.add(_bare_group(text))
            if text!=raw:
                points.add((r,c))
    return points if len(anchors)>=2 and len({r for r,c in points})>=2 else set()


def _period_groups(rows, header):
    """Use complete dollar cash-flow or priced activity series, never unit rates."""
    heads = rows[header]
    body = range(header+1,len(rows))
    if len(body)<3 or len({label(rows[r][0]) for r in body if rows[r][0].strip()})!=len(body):
        return set()
    if (len(heads)>=5 and label(heads[0]) in ("period","year","month")
            and heads[1:]==[str(i) for i in range(len(heads)-1)]):
        # A separate initial outflow and positive flows for each project.
        points = set()
        for r in body:
            row = rows[r]
            if (not _units(row[0]) or _numeric_text(row[0]) or _NOT_AMOUNT.search(row[0])
                    or _OTHER_METRIC.search(row[0]) or _RATE_LABEL.search(row[0])):
                return set()
            values = {c:parse(raw,US) for c,raw in enumerate(row[1:],1) if raw not in ("","-","—","–")}
            if (len(values)<4 or 1 not in values or not all(_whole_amount(v) for v in values.values())
                    or values[1][0]>=0 or any(v[0]<=0 for c,v in values.items() if c!=1)):
                return set()
            points.update((r,c) for c in values)
        return points
    if (len(heads)!=3 or len(body)<6 or _NOT_AMOUNT.search(heads[0])
            or not re.search(r"\b(?:month|year|period)\b",heads[0],re.I)):
        return set()
    for money,measure in ((1,2),(2,1)):
        metric = label(heads[measure]).removeprefix("level of activity ").strip("()")
        activity = _product_metric(metric)=="count" or metric in (
            "machine hours","labour hours","labor hours","miles driven")
        total = re.fullmatch(r"total (?:production |operating )?(?:costs?|expenses?)",label(heads[money]))
        if not activity or not total:
            continue
        amounts = [parse(rows[r][money],US) for r in body]
        counts = [rows[r][measure] for r in body]
        if (len(set(amounts))>=3 and all(_whole_amount(v) and v[2] in ("$","USD") and v[0]>0 for v in amounts)
                and len(set(counts))>=4 and all(s.endswith("0") and _COUNT_GROUP.fullmatch(s) for s in counts)
                and not all(_YEAR.fullmatch(s.replace(",","")) for s in counts)):
            return {(r,measure) for r in body}
    return set()


def _quantity_heading(text):
    """Allow one optional lowercase ASCII word on each side of quantity."""
    if text in ("qd", "qs", "quantity"):
        return True
    words = text.split(" ", 3)
    positioned = ((len(words) == 2 and "quantity" in words)
                  or (len(words) == 3 and words[1] == "quantity"))
    return positioned and all(w.isascii() and w.isalpha() and w.islower() for w in words)


def _priced_groups(rows, header):
    """Use an independently printed price or service amount to constrain the item count."""
    heads = [label(s) for s in rows[header]]
    body = range(header+1,len(rows))
    if len(heads)<3 or len(body)<3:
        return set()
    price_columns = [j for j,s in enumerate(heads) if re.fullmatch(r"(?:unit )?(?:price|cost)",s)]
    points = set()
    # A schedule can pair one column of prices with several quantities.
    # Require a full grid of round lots at distinct dollar prices.
    if (len(body)>=5 and not _RATE_LABEL.search(heads[0]) and not _OTHER_METRIC.search(heads[0])
            and (heads[0]=="price" or (_MONEY_HEADING.search(heads[0]) and not _NOT_AMOUNT.search(heads[0])))
            and len(set(heads))==len(heads)
            and all(_quantity_heading(s)
                    and not _NOT_AMOUNT.search(s.replace("quantity",""))
                    and not _OTHER_METRIC.search(s) and not _RATE_LABEL.search(s) for s in heads[1:])):
        prices = [parse(rows[r][0],US) for r in body]
        if (all(v and v[0]>0 and v[2]=="$" and v[1]>=Decimal(".005") for v in prices)
                and len({v[0] for v in prices})==len(body)
                and all(_complete_groups((rows[r][c] for r in body),round_lots=True)
                        for c in range(1,len(heads)))):
            points.update((r,c) for r in body for c in range(1,len(heads)))
    for c,head in enumerate(heads):
        if not (head.rstrip(".") in ("qty","quantity") or _product_metric(head)=="count"):
            continue
        counts = {r:rows[r][c] for r in body if rows[r][c]}
        if (len(counts)<3 or
                not all(re.fullmatch(r"[1-9][0-9]{0,2}(?:[, ][0-9]{3})?",n) for n in counts.values())):
            continue
        grouped = {r for r,n in counts.items() if "," in n}
        if grouped and all(_YEAR.fullmatch(counts[r].replace(",","")) for r in grouped):
            continue
        repeated = heads.count(head)>=2 and _product_metric(head)=="count"
        # Repeated price/count pairs must use their own matching price.
        neighbours = (c-1,c+1)
        if repeated:
            if len(price_columns)!=heads.count(head):
                continue
            partner = price_columns[heads[:c].count(head)]
            neighbours = (partner,) if partner in neighbours else ()
        for j in neighbours:
            if j<0 or j>=len(heads):
                continue
            prices = [parse(rows[r][j],US) for r in body]
            if any(not v or v[0]<=0 or v[2]=="%" for v in prices):
                continue
            if (not grouped and len(body)>=6 and len(counts)*2>=len(body) and len(set(prices))>=5
                    and not _NOT_AMOUNT.search(heads[j]) and not _OTHER_METRIC.search(heads[j])
                    and re.fullmatch(r"(?:charges?|amounts?|totals?)(?: [a-z]{2,3})?",heads[j])
                    and all(_whole_amount(v) for v in prices)
                    and sum(v[0]<1000 for v in prices)>=2 and sum(v[0]>=1000 for v in prices)>=3):
                points.update((r,j) for r in body)
            if (len(counts)==len(body) and len({counts[r] for r in grouped})>=(2 if repeated else 3)
                    and j in price_columns
                    and all(v[2]=="$" and v[1]==Decimal(".005") for v in prices)
                    and (repeated or all(counts[r].endswith("0") for r in grouped))):
                points.update((r,c) for r in grouped)
        if c==0 and len(heads)==3 and _product_metric(head)=="count" and len(grouped)>=2:
            totals = [parse(rows[r][1],US) for r in body]
            prices = [parse(rows[r][2],US) for r in body]
            if (heads[1].startswith("total ") and heads[2].startswith("per unit ")
                    and _VALUE_LABEL.search(heads[1]) and _VALUE_LABEL.search(heads[2])
                    and len(counts)==len(body) and len(set(totals))>=3
                    and all(t and p and t[2]==p[2]=="$" and p[0]>0 and t[0]==p[0]*parse(counts[r],US)[0]
                            for r,t,p in zip(body,totals,prices))):
                points.update((r,c) for r in grouped)
    return points


def _line_balances(rows):
    """Offer only displayed amounts that reconcile to a labeled balance or tax charge."""
    if len(rows[0]) not in (2,3):
        return set()
    c = len(rows[0])-1
    labels = [label(row[0]).rstrip(".") for row in rows]
    prices = [parse(_compact_decimal(row[c]),US) for row in rows]
    if c==1 and labels[-1].startswith("total ") and _VALUE_LABEL.search(labels[-1][6:]):
        heading = rows[0][1]
        if (not _VALUE_LABEL.search(heading) or not _STATEMENT.search(rows[0][0])
                or _NOT_AMOUNT.search(heading) or _OTHER_METRIC.search(heading) or _RATE_LABEL.search(heading)):
            return set()
        if (len(set(prices[1:-1]))>=4 and all(_whole_amount(v) for v in prices[1:])
                and all(s and not _NOT_AMOUNT.search(s) and not _OTHER_METRIC.search(s) for s in labels)
                and sum(v[0] for v in prices[1:-1])==prices[-1][0]):
            return {(r,c) for r in range(1,len(rows))}
    start = next((r for r,s in enumerate(labels) if s in ("sub total","subtotal")),None)
    if start is None or not _whole_amount(prices[start]) or prices[start][0]<=0:
        return set()
    total = prices[start][0]
    if c==1:
        # A summary starting at row zero has its own payment and change
        # checks. Never override a failed tender check.
        if (start<3 or len(set(prices[:start]))<3 or not all(_whole_amount(v) and v[0]>0 for v in prices[:start])
                or any(not s or _NOT_AMOUNT.search(s) or _OTHER_METRIC.search(s) for s in labels[:start])
                or sum(v[0] for v in prices[:start])!=total):
            return set()
    elif start or rows[0][1]:
        return set()
    checked = 0
    for r in range(start+1,len(rows)):
        v = prices[r]
        if not _whole_amount(v) or v[0]<=0:
            break
        if labels[r] in ("total","grandtotal","grand total","due"):
            if not checked or v[0]!=total or (c==2 and rows[r][1]):
                return set()
            return {(i,c) for i in range(r+1)}
        if not labels[r] or _NOT_AMOUNT.search(labels[r].split("%")[0]) or _OTHER_METRIC.search(labels[r]):
            return set()
        token = rows[r][1] if c==2 else labels[r].rpartition(" ")[2]
        rate = parse(token,US)
        if rate and rate[2]=="%" and 0<rate[0]<100:
            if abs(rate[0]*total-v[0]*100)>50:
                return set()
            checked = r
        elif c==2 or labels[r] not in ("service charge","service fee"):
            return set()
        total+=v[0]
    # An independently balanced subtotal also supports a printed tax.
    return {(i,c) for i in range(checked+1)} if start and checked else set()


def _paired_statement(rows):
    """Require two independent printed balances across the same complete entries."""
    if len(rows[0])!=3:
        return set()
    captions = [r for r,row in enumerate(rows) if not any(row[1:]) and _STATEMENT.search(row[0])]
    if not captions:
        return set()
    start = captions[0]
    # The standalone section must be the first amount grid. Ignore
    # period headings, but never a transaction before the caption.
    if any(_numeric_text(raw) and not _YEAR.fullmatch(label(raw))
           and (row[0].strip() or parse(raw,US) or parse(raw,IT)) for row in rows[:start] for raw in row[1:]):
        return set()
    positions = []
    figures = []
    for r in range(start,len(rows)):
        row = rows[r]
        if (_NOT_AMOUNT.search(row[0]) or _OTHER_METRIC.search(row[0]) or _RATE_LABEL.search(row[0])
                or _SCALE.search(row[0]) or label(row[0]).endswith((" and"," or",",","-"))):
            return set()
        if not any(row[1:]):
            continue
        if not row[0] and r != len(rows)-1:
            return set()
        values = [parse(s,US) for s in row[1:]]
        if not all(_whole_amount(v) for v in values):
            return set()
        positions.append(r)
        figures.append(tuple(v[0] for v in values))
    if len(set(figures))<4 or all(a==b for a,b in figures):
        return set()
    last = label(rows[-1][0])
    if last in ("","total") or any(last==label(rows[k][0]) for k in captions):
        balanced = all(sum(col[:-1])==col[-1] for col in zip(*figures))
    elif ("cash" in last and "end" in last and positions[-3:]==list(range(len(rows)-3,len(rows)))
          and "beginning" in label(rows[-2][0]) and "increase" in label(rows[-3][0])):
        balanced = all(sum(col[:-3])==col[-3] and col[-3]+col[-2]==col[-1] for col in zip(*figures))
    else:
        return set()
    return {(r,c) for r in positions for c in (1,2)} if balanced else set()


def _money_columns(rows, header):
    """Separate whole dollar amounts from rate axes and independent percentage columns."""
    heads = rows[header]
    body = range(header+1,len(rows))
    if len(body)<3 or not any("$" in s or "USD" in s for row in rows for s in row):
        return set()
    for r in body:
        name = rows[r][0]
        if _NOT_AMOUNT.search(name) or _OTHER_METRIC.search(name) or _RATE_LABEL.search(name):
            rate = parse(name,AUTO)
            if not rate or rate[2]!="%":
                return set()
    columns = [c for c,h in enumerate(heads) if c and h.strip() and not _numeric_text(h) and not (
        _NOT_AMOUNT.search(h) or _OTHER_METRIC.search(h) or _RATE_LABEL.search(h))]
    tagged,bands,points = set(),set(),set()
    for c in columns:
        values = {r:parse(rows[r][c],US) for r in body if rows[r][c]}
        if not values or not all(_whole_amount(v) for v in values.values()):
            continue
        if len(values)==len(body) and all(v[2] for v in values.values()):
            tagged.add(c)
            # Require independently readable amounts both below and above
            # the grouping boundary, not just repeated dollar signs.
            bands.update(abs(v[0])>=1000 for r,v in values.items() if v[0] and parse(rows[r][c],AUTO))
        # A printed 100% total can confirm a complete series. A rounded
        # or missing percentage cannot validate a particular amount.
        if (c+1<len(heads) and heads[c+1].strip()=="%" and _units(heads[c])
                and len(values)>=4 and body[-1] in values):
            total = values[body[-1]][0]
            rates = {r:parse(rows[r][c+1],AUTO) for r in body if rows[r][c+1]}
            if (total>0 and values.keys()==rates.keys()
                    and sum(v[0] for r,v in values.items() if r!=body[-1])==total
                    and all(p and p[2] in ("","%") and 0<p[0]<=100 and p[0]*total==values[r][0]*100
                            for r,p in rates.items())):
                points.update((r,c) for r in values)
    if len(tagged)>=2 and len(bands)==2:
        points.update((r,c) for r in body for c in tagged)
    return points | _money_balances(rows,body,columns,heads)


def _money_balances(rows, body, columns, heads):
    points = set()
    # Check the same signed equation in distinct rows, ignoring the rate
    # columns. Neither damaged totals nor unlabelled rows supply evidence.
    for i in range(len(columns)-2):
        group = columns[i:i+3]
        if sum(bool(_units(heads[c])) for c in group)<2:
            continue
        matches = {}
        for r in body:
            values = [parse(rows[r][c],US) for c in group]
            if rows[r][0].strip() and all(_whole_amount(v) for v in values):
                matches[r] = tuple(v[0] for v in values)
        triples = set(matches.values())
        if sum(1 for triple in triples if all(triple))<3:
            continue
        if (all(a+b==c for a,b,c in triples) or all(a-b==c for a,b,c in triples)
                or all(b-a==c for a,b,c in triples)):
            points.update((r,c) for r in matches for c in group)
    return points


def _dated_groups(rows, header):
    """A split month-day heading needs distinct years and a single reporting scale."""
    heads = rows[header]
    if not header or len(heads)<3:
        return set()
    years = {m[1] for s in heads[1:] if (m:=_YEAR.fullmatch(label(s)))}
    if len(years)!=len(heads)-1 or not any(
            (m:=_MONTH.search(s)) and re.fullmatch(r" (?:0?[1-9]|[12][0-9]|3[01]),?",s[m.end():])
            for s in rows[header-1]):
        return set()
    scales = [r for r,row in enumerate(rows) if any(_SCALE.search(s) for s in row)]
    if scales!=[header] and not (scales==[header+1] and not any(rows[header+1][1:])):
        return set()
    scale = rows[scales[0]][0]
    if (_NOT_AMOUNT.search(scale) or _RATE_LABEL.search(scale) or _OTHER_METRIC.search(scale)
            or not re.search(r"\b(?:thousands|millions|billions)\b|\$000",scale,re.I)):
        return set()
    points = set()
    for r in range(header+1,len(rows)):
        name = rows[r][0]
        if any("." in s and parse(s,IT) for s in rows[r][1:]):
            return set()
        if not name or _NOT_AMOUNT.search(name) or _OTHER_METRIC.search(name) or _RATE_LABEL.search(name):
            continue
        if all(not s or s=="—" or _whole_amount(parse(s,US)) for s in rows[r][1:]):
            points.update((r,c) for c in range(1,len(heads)) if _COUNT_GROUP.fullmatch(_bare_group(rows[r][c])))
    return points if len(points)>=4 and len({c for r,c in points})>=2 else set()


def _annual_subtotals(rows, header, periods):
    """Offer only independently reconciled columns of a scaled dollar statement."""
    scales = [(r,s) for r,row in enumerate(rows) for s in row if _SCALE.search(s)]
    if (len(scales)!=1 or scales[0][0]>header+1
            or not re.search(r"\b(?:thousands|millions|billions)\b",scales[0][1],re.I)
            or not any(re.search(r"\b(?:dollars?|USD)\b|\$",s,re.I) for row in rows for s in row)
            or any(_NOT_AMOUNT.search(s) or _OTHER_METRIC.search(s) or _RATE_LABEL.search(s)
                   for s in [scales[0][1]]+[row[0] for row in rows])):
        return set()
    points = set()
    start = header+1
    for end in range(start,len(rows)):
        if end!=len(rows)-1 and label(rows[end][0]) not in ("subtotal","total"):
            continue
        matched,totals = set(),set()
        for c in periods:
            total = parse(rows[end][c],US)
            if not _whole_amount(total) or not total[0]:
                continue
            # Blanks and dashes supply no evidence. Any damaged amount
            # invalidates the check for that column and section.
            values = {r:parse(rows[r][c],US) for r in range(start,end)
                      if rows[r][c].strip() not in ("","$","—","–","-")}
            if (all(_whole_amount(v) for v in values.values()) and len({v[0] for v in values.values()})>=3
                    and sum(v[0] for v in values.values())==total[0]):
                totals.add(total[0])
                matched.add((end,c))
                matched.update((r,c) for r in values)
        if len(totals)>=2:
            points |= matched
        start = end+1
    return points


def _trailing_dollars(rows, header, periods):
    """A second dollar sign can belong to the next printed annual figure."""
    points = set()
    for r in range(header+1,len(rows)):
        name = rows[r][0]
        if not name or _NOT_AMOUNT.search(name) or _RATE_LABEL.search(name) or _OTHER_METRIC.search(name):
            continue
        for c in periods:
            raw = rows[r][c]
            if c+1 not in periods or not raw.startswith("$") or not raw.endswith(" $"):
                continue
            other = rows[r][c+1]
            amount,peer = parse(raw[:-2],US),parse(other,US)
            if (amount and peer and amount[2]=="$" and peer[2] in ("","$") and not other.startswith("$")
                    and amount[1]==peer[1] and amount[1] in (UNIT,Decimal("0.005"))
                    and (parse(raw[:-2],AUTO) or _COUNT_GROUP.fullmatch(_bare_group(other)))):
                points.add((r,c))
    return points


def _verified_groups(rows, header, risky):
    """Offer changes only for the ambiguous cells in a supported calculation."""
    rows = _unpadded(rows)
    if (not 2<=len(rows)<=150 or not 2<=len(rows[0])<=16
            or any(len(s)>256 for row in rows for s in row) or not _us_context(rows)):
        return set()
    for row in rows:
        if any(_units(s)-{"USD"} or _IDENTIFIER.search(s) or IDS.fullmatch(label(s))
               or ("," in s and parse(s,IT) and not parse(s,US)) for s in row):
            return set()
    periods = _annual_periods(rows[header])
    doubled,subtotals = set(),set()
    if (len(periods)>=2 and len(set(periods.values()))==len(periods)
            and all(c in periods or not h for c,h in enumerate(rows[header][1:],1))
            and not any(_NOT_AMOUNT.search(row[0]) or _OTHER_METRIC.search(row[0])
                        or _RATE_LABEL.search(row[0]) for row in rows[:header+1])):
        subtotals = _annual_subtotals(rows,header,periods)
        if not risky:
            doubled = _trailing_dollars(rows,header,periods)
    if len(rows)<3:
        return doubled
    # Arithmetic often survives a 1,000x scale error. This evidence can
    # only support a local suggestion requiring explicit confirmation.
    spaced = set() if risky else _spaced_integer_groups(rows)
    points = set() if risky else (_paired_statement(rows) | _dated_groups(rows,header))
    points |= subtotals
    if not any(_SCALE.search(_compact_decimal(s)) for row in rows for s in row):
        points |= _statement_lines(rows,header)
        if not risky:
            points |= _parallel_groups(rows,header) | _receipt_groups(rows) | _item_groups(rows)
            points |= _money_columns(rows,header)
            points |= _period_groups(rows,header) | _priced_groups(rows,header) | _line_balances(rows)
    # A decimal point with three trailing places is useful for a printed
    # factor such as 1.000, never as the default for surrounding amounts.
    return doubled | spaced | {
        (r,c) for r,c in points
        if _COUNT_GROUP.fullmatch(_bare_group(_compact_decimal(rows[r][c])))
        or "." in rows[r][c] and parse(rows[r][c],US) and parse(rows[r][c],IT)
    }


def _scaled_money(rows):
    """Offer, never silently accept, grouped integers under matching dollar headings."""
    if not 5 <= len(rows) <= 150 or not 3 <= len(rows[0]) <= 16:
        return set()
    if any(len(s) > 256 for row in rows for s in row) or not _us_context(rows):
        return set()
    axes = [i for i, row in enumerate(rows[:5])
            if len(set(row[1:])) == 1 and re.fullmatch(r"\$[’' ]?000s?", row[1].strip())]
    if len(axes) != 1:
        return set()
    start = axes[0] + 1
    if any(_IDENTIFIER.search(s) or IDS.fullmatch(label(s)) or _NOT_AMOUNT.search(s)
           or _RATE_LABEL.search(s) or _FX.search(s) for row in rows[:start] for s in row[1:]):
        return set()
    points = defaultdict(list)
    for r, row in enumerate(rows):
        if (any(_units(s) - {"USD"} for s in row)
                or _IDENTIFIER.search(row[0]) or IDS.fullmatch(label(row[0])) or _FX.search(row[0])):
            return set()
        if r < start or _RATE_LABEL.search(row[0]) or _NOT_AMOUNT.search(row[0]):
            continue
        for c, value in enumerate(row[1:], 1):
            raw = value.strip().translate(SIGNS)
            if raw.lower() in ("", "-", "nil"):
                continue
            if re.fullmatch(r"\(?[0-9]{1,3}\)?", raw) and parse(raw, US):
                continue
            if not (re.fullmatch(r"(?:-?[1-9][0-9]{0,2},[0-9]{3}|\([1-9][0-9]{0,2},[0-9]{3}\))", raw)
                    and parse(raw, US) and parse(raw, IT)):
                return set()
            points[c].append((r,c))
    supported = [group for group in points.values() if len(group) >= 3]
    if len(supported) < 2:
        return set()
    return {p for group in supported for p in group}


def hints(cells, sizes, redacted=None):
    """Keep separate grids independent when a single Excel range stacks several."""
    width = len(cells[0])
    row_modes = []
    suggestions = {}
    previous = None
    for offset,block,masked in _masked_blocks(cells,sizes,redacted):
        equations = list(relations(block,{r for r,c in masked}))
        modes = infer(block,equations)
        evidence,risky,mixed = _context(block)
        header = _header_index(block)
        unit_columns,measure_rows,_ = _unit_layout(block,header)
        quotes = {c for c,h in enumerate(block[header]) if _NOT_AMOUNT.search(h)}
        product_groups = set() if unit_columns else _product_groups(block,header,modes,risky | mixed | masked)
        attribution = set() if (unit_columns or measure_rows or risky or mixed or masked) else _attribution_groups(block,modes)
        checked = {} if unit_columns or mixed or masked else _checked_groups(
            block,equations,modes,risky,measure_rows)
        blocked = masked or unit_columns or mixed or risky
        proposed = set() if blocked else _series_groups(block,header,modes)
        spaced = set() if blocked else _decimal_spaces(block)
        verified = set() if (masked or unit_columns or mixed) else _verified_groups(block,header,risky)
        if not blocked:
            verified.update(_scaled_money(block))
        # Wider quantity labels only support suggestions, including for any
        # related total-hours rows. Keep the automatic rule unchanged.
        quantities = ("sales quantity","quantity sold")
        if not blocked and any(label(row[0]) in quantities for row in block):
            proposed.update(_product_groups(block,header,modes,set(),quantity_names=quantities))
        if row_modes:
            row_modes.append([AUTO]*width)
        for r,row in enumerate(block):
            if r > header and IDS.fullmatch(label(row[0])):
                row_modes.append(["text"]*width)
                continue
            line = modes
            quote = r in measure_rows
            for c,raw in enumerate(row):
                point = r,c
                if point in risky:
                    hint = checked.get(point,evidence.get(point,"text"))
                elif point in product_groups or point in attribution:
                    hint = US
                elif point in spaced or (point in proposed and point not in evidence):
                    hint = AUTO if point in spaced else US
                    suggestions.setdefault(offset, []).append([r,c])
                elif ((quote or c in quotes) and modes[c] != "text" and len(raw) <= 64
                      and _GROUP.fullmatch(_bare_group(raw.strip().translate(SIGNS)))):
                    # A price or a margin may legitimately have three
                    # decimal places. Neighbouring payments cannot decide.
                    hint = AUTO
                elif point in mixed:
                    hint = AUTO
                elif point in evidence and modes[c] == AUTO:
                    hint = evidence[point]
                else:
                    # Even a known convention needs review before
                    # repairing the original printed token.
                    if point not in verified:
                        continue
                    if modes[c]!=AUTO and not (modes[c]==US and raw!=_review_text(raw)):
                        continue
                    hint = AUTO
                if (point in verified and modes[c] in (AUTO,US)
                        and (hint == AUTO or (point in risky and hint == "text"))):
                    hint = US
                    suggestions.setdefault(offset, []).append([r,c])
                if line is modes:
                    line = modes[:]
                line[c] = hint
            row_modes.append(line)
        if masked or risky or mixed or unit_columns or offset in suggestions or not _us_context(block):
            previous = None
        else:
            _gross_amounts(cells,row_modes,offset,previous)
            previous = offset
    if sizes is None and all(m is row_modes[0] for m in row_modes):
        return {"columnModes":row_modes[0]}
    if suggestions:
        return {"rowModes":row_modes, "groupingReview":suggestions}
    return {"rowModes":row_modes}
