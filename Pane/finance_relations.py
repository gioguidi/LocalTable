"""Identify printed financial relationships and check exact and rounded amounts."""
from collections import Counter
from decimal import Decimal, localcontext
import re

from finance_amounts import (
    IDS, IT, SIGNS, US, label, parse, _CURRENCY, _MONTH, _SYMBOLS, _numeric_text,
    _FX, _NOT_AMOUNT, _RATE_LABEL, _units, _SCALE, _IDENTIFIER,
)


# Recognize complete labels, never a keyword inside an unrelated metric such
# as "cost of sales as a percentage of revenue" or "adjusted operating income".
_LABELS = {
    "sales": ("revenue", "revenues", "total revenue", "total revenues", "net revenue",
              "net revenues", "sales", "total sales", "total net sales", "net sales", "ricavi", "ricavi netti"),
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
             "balance, beginning of year", "balance, beginning of period",
             "balance at start of year", "saldo iniziale"),
    "close": ("closing balance", "ending balance", "closing cash balance",
              "ending cash balance", "balance at end of year",
              "balance at end of period", "balance at the end of the year",
              "balance, end of year", "balance, end of period", "saldo finale"),
    "change": ("net movement", "net change", "net cash flow", "net change in cash",
               "net increase (decrease) in cash", "net increase in cash",
               "net increase (decrease) in cash and cash equivalents",
               "net change in cash and cash equivalents", "net increase in cash and cash equivalents"),
}
# Match entire localized line items. Keep the visible labels intact, and
# never use their language to choose a decimal separator.
for _role, _terms in {
    "sales": ("ventes", "chiffre daffaires", "chiffre daffaires net", "umsatz", "umsatzerlöse",
              "ventas", "ventas netas", "ingresos", "receita", "receita líquida", "vendas", "fatturato"),
    "cost": ("cost of goods", "coût des ventes", "coût des produits vendus", "umsatzkosten",
             "herstellungskosten des umsatzes", "coste de ventas", "costo de ventas", "costes",
             "custo das vendas", "custos"),
    "gross": ("résultat brut", "bénéfice brut", "bruttoergebnis", "bruttogewinn",
              "beneficio bruto", "utilidad bruta", "resultado bruto", "lucro bruto"),
    "opex": ("charges dexploitation", "betriebskosten", "betriebsaufwand", "gastos operativos",
             "despesas operacionais"),
    "operating": ("résultat dexploitation", "betriebsergebnis", "resultado operativo", "resultado operacional"),
    "net": ("résultat net", "jahresüberschuss", "nettogewinn", "resultado neto", "utilidad neta",
            "lucro líquido", "resultado líquido"),
    "assets": ("totale attività", "total de lactif", "total actif", "summe aktiva", "bilanzsumme",
               "total activos", "total del activo", "total do ativo"),
    "liabilities": ("total des dettes", "summe verbindlichkeiten", "total pasivos", "total del pasivo"),
    "equity": ("capitaux propres", "eigenkapital", "patrimonio neto", "patrimônio líquido", "capital próprio"),
    "open": ("solde initial", "anfangsbestand", "saldo inicial"),
    "close": ("solde final", "endbestand", "saldo final"),
}.items():
    _LABELS[_role] += _terms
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
_MARGINS.update({
    "margine lordo":"gross", "marge brute":"gross", "bruttomarge":"gross",
    "margen bruto":"gross", "margem bruta":"gross", "margine operativo":"operating",
    "marge opérationnelle":"operating", "operative marge":"operating",
    "margen operativo":"operating", "margem operacional":"operating",
    "margine netto":"net", "marge nette":"net", "nettomarge":"net",
    "margen neto":"net", "margem líquida":"net"
})
_PROFITS = frozenset(_MARGINS.values())
_OPEX_ITEMS = {"sg&a", "selling, general and administrative",
               "selling, general and administrative expenses", "r&d",
               "research and development", "research and development expenses",
               "sales and marketing", "general and administrative",
               "depreciation and amortization", "other operating expenses"}
_OUTFLOWS = {"withdrawals", "payments", "cash paid", "dividends paid", "repayments",
             "write-offs", "bad debt write-offs"}
_YEAR = re.compile(r"(?:fy\s*)?((?:19|20)\d\d)\s*(?:a|e|f|actual|estimate|forecast)?")
_TOTAL = re.compile(r"(?:total|subtotal|grand total|totale|subtotale|sous-total|summe|gesamtsumme|"
                    r"zwischensumme|insgesamt|totalt)(?:\s|$)")
_CASH = re.compile(r"cash(?: and cash equivalents)?(?: at|,) (?:the )?(beginning|end) of (?:the )?(?:year|period)")
_NON_AMOUNT = re.compile(r"(?:notes?|refs?|variance|growth|yoy|%|% change|change %|change \(%\)|bps|mix|share)")


def _name(text):
    text = text.replace("’", "").replace("'", "").replace(" & ", " and ")
    return text.removesuffix(" (%)").removesuffix(" %")


def _year_heading(row):
    # A branch can have an ordinary payment of 2,025. Only a header made
    # up of periods and optional metadata identifies unpunctuated years.
    fields = [label(s) for s in row[1:] if s.strip()]
    return (not _CURRENCY.fullmatch(row[0].strip()) and any(_YEAR.fullmatch(s) for s in fields) and
            all(_YEAR.fullmatch(s) or _NON_AMOUNT.fullmatch(s) or IDS.fullmatch(s)
                for s in fields))


def _header_index(rows):
    """Find the column labels beneath leading titles without skipping any data."""
    for i,row in enumerate(rows[:4]):
        fields = [s for s in row if s.strip()]
        if _year_heading(row):
            return i
        # A period heading can put the month on one line and the years
        # on the next. Do not skip ID or unit labels.
        if (not row[0].strip() and i+1 < len(rows) and any(_MONTH.search(s) for s in fields)
                and _year_heading(rows[i+1])
                and not any(IDS.fullmatch(label(s)) or _CURRENCY.search(s)
                            or label(s) in ("currency","ccy","valuta") for s in fields)):
            return i+1
        if any(_numeric_text(s) or s.strip().translate(SIGNS).isdigit() for s in fields):
            break
        if len(fields) >= 2:
            return i
    return 0


_COUNT_LABEL = re.compile(
    r"(?:(?:total |number of )?units (?:sold|produced|shipped|manufactured|purchased)|"
    r"number of units|total units|unit sales|(?:annual )?production in units|(?:sales|production) \(units\))")
_HOURS = r"(?:machine|(?:direct )?labou?r)[ ‐‑–-]hours"
_TOTAL_HOURS = re.compile(rf"(?:total {_HOURS}|{_HOURS} \(total\))")


_PRICE_LABEL = re.compile(r"\b(?:prices?|costs?|revenues?|sales)\b", re.I)


def _product_metric(name):
    if _COUNT_LABEL.fullmatch(name):
        return "count"
    if _TOTAL_HOURS.fullmatch(name):
        return "hours"
    if _PRICE_LABEL.search(name):
        return "price"


_INCOME_KIND = r"((?:consolidated )?(?:net|(?:other )?comprehensive))"
_INCOME = re.compile(_INCOME_KIND + r" income(?: \(loss\))?(?:,? net of (?:income )?tax(?:es)?)?")
_INCOME_MINORITY = re.compile(_INCOME_KIND + r" \(income\) loss attributable to non[- ]?controlling interests?")
_INCOME_PARENT = re.compile(_INCOME_KIND + r" income(?: \(loss\))? attributable to \w.+")


def _same_attribution(title, adjustment, owner):
    # Match fixed grammars and compare literal kinds. An adjustment to net
    # income never explains a difference in *other* comprehensive income.
    kind = _INCOME.fullmatch(title)
    minority = _INCOME_MINORITY.fullmatch(adjustment)
    parent = _INCOME_PARENT.fullmatch(owner)
    return (kind and minority and parent and "controlling interest" not in owner
            and kind[1] == minority[1] == parent[1])


def _income_checks(names, columns):
    for r in range(2,len(names)):
        if _same_attribution(names[r-2],names[r-1],names[r]):
            for c in columns:
                yield ((r-2,c,1),(r-1,c,1),(r,c,-1))
    # Net income plus the printed total for other comprehensive income.
    # Its components may be incomplete. Never count a blank or dash as zero.
    if names.count("net income") == 1 and names.count("comprehensive income") == 1:
        a,z = names.index("net income"), names.index("comprehensive income")
        if a < z-1 and names[z-1] in ("total other comprehensive income",
                                     "total other comprehensive income (loss)",
                                     "total other comprehensive income/(loss)"):
            for c in columns:
                yield ((a,c,1),(z-1,c,1),(z,c,-1))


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
        if name in ("growth","yoy growth","y/y growth","growth yoy","crescita","croissance","wachstum","crecimiento","crescimento"):
            growth = previous
        elif name.endswith(" yoy growth"):
            growth = _ROLE.get(name[:-11])
        elif name.endswith(" growth"):
            growth = _ROLE.get(name[:-7])
        if growth in unique and (growth in _PROFITS or growth == "sales"):
            base = unique[growth]
            for prior,current in years:
                yield ((base,current,1),(base,prior,1),(r,current,"growth"))


def _unpadded(rows):
    """Stacking grids in one Excel range can append empty columns on the right."""
    width = len(rows[0])
    while width > 1 and not any(row[width-1].strip() for row in rows):
        width -= 1
    return rows if width == len(rows[0]) else [row[:width] for row in rows]


def row_totals(rows, header):
    """Check explicitly labeled horizontal totals without assuming missing cells are zero."""
    rows = _unpadded(rows)
    heads = [label(s.strip("| ")) for s in rows[header]]
    if not 4 <= len(heads) <= 12 or heads[-1] not in ("total", "row total", "totale"):
        return
    def unsuitable(s):
        return (IDS.fullmatch(label(s)) or _IDENTIFIER.search(s) or _NOT_AMOUNT.search(s)
                or _RATE_LABEL.search(s) or _FX.search(s) or _SCALE.search(s))

    parts = heads[1:-1]
    captions = [s for row in rows[:header+1] for s in row if s.strip()]
    units = set().union(*(_units(s) for s in captions))
    if (not all(parts) or len(set(parts)) != len(parts) or len(units) > 1
            or any(unsuitable(s) for s in captions)
            or any(_NON_AMOUNT.fullmatch(s) or re.search(r"\b(?:sub)?total(?:e)?\b", s) for s in parts)):
        return
    for r in range(header+1, len(rows)):
        row = rows[r]
        if (all(s.strip() for s in row) and not unsuitable(row[0])
                and len(units.union(*(_units(s) for s in row))) <= 1):
            yield tuple((r,c,1) for c in range(1,len(heads)-1)) + ((r,len(heads)-1,-1),)


def relations(rows, masked_rows=()):
    """Identify labelled checks. The final coordinate is the result to flag."""
    if not rows or len(rows) < 2 or len(rows[0]) < 2:
        return
    header = _header_index(rows)
    if header and not any(r < header for r in masked_rows):
        for equation in _relations(rows[header:], {r-header for r in masked_rows}):
            yield tuple((r+header,c,sign) for r,c,sign in equation)
    else:
        yield from _relations(rows, masked_rows)


def _relations(rows, masked_rows):
    heads = [label(s) for s in rows[0]]
    labels = [label(row[0]) for row in rows]
    width = len(heads)
    names = [_name(s) for s in labels]
    roles = [_ROLE.get(s) for s in names]
    # A year can sit beside a Notes column, estimates, or blank stack padding.
    # Do not drop genuine headerless rows that also contain ordinary amounts.
    years_header = _year_heading(rows[0])
    if roles[0] and roles[0] in roles[1:] and years_header:
        roles[0] = None
    for r,name in enumerate(names):
        cash = _CASH.fullmatch(name)
        if cash:
            roles[r] = "open" if cash[1]=="beginning" else "close"
        if roles[r] in ("assets","liabilities","equity","current assets","current liabilities",
                        "long-term assets","long-term liabilities") and not any(rows[r][1:]):
            roles[r] = None  # A section heading, not its measured total.
    years = _annual_pairs(rows, roles)
    columns = [c for c in range(1,width) if not _NON_AMOUNT.fullmatch(heads[c])
               and not IDS.fullmatch(heads[c])]
    yield from _statement(names, roles, years, columns)
    yield from _income_checks(labels, columns)
    # A lease schedule deducts the interest portion from future payments.
    if (re.search(r"\bleases?\b",heads[0]) and len(names)>=4 and names[-3] in ("total payments","total lease payments")
            and names[-2] in ("interest","imputed interest","less interest") and names[-1] == "present value"):
        z = len(names)-1
        for c in columns:
            yield ((z-2,c,1),(z-1,c,"deduct"),(z,c,-1))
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
            if 2 <= len(terms) <= 30 and not any(_TOTAL.match(labels[t]) for t in terms):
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
            # A scan may split at Total current assets, leaving the parent
            # heading in this block and Total assets in the next.
            if (text in ("assets","liabilities") and r+1 < len(rows)
                    and labels[r+1] == "current "+text and not any(rows[r+1][1:])):
                title = True
            # A named expense breakdown can follow the revenue line.
            # Its matching printed subtotal starts a new, independent check.
            section = (text in ("costs and expenses","operating expenses")
                       and any(s == "total "+text for s in labels[r+1:r+32]))
            incomplete |= r in masked_rows or (r > start and not section) or (r>0 and not title)
            start = r+1
            continue
        if _TOTAL.match(text):
            terms = list(range(start,r)) if 2 <= r-start <= 30 else []
            if not terms and r == start and 2 <= len(subtotals) <= 30:
                terms = subtotals
                subtotals = []
            # After a printed current subtotal, the remaining lines alone
            # cannot represent all assets or liabilities. Include that subtotal
            # once, without counting its individual components again.
            category = roles[r]
            if category in ("assets","liabilities"):
                prior = start-1
                if prior >= 0 and not any(rows[prior][1:]) and _ROLE.get(names[prior]) == "long-term "+category:
                    prior -= 1
                if prior >= 0 and names[prior] == "total current "+category:
                    terms = list(range(start,r)) if 1 <= r-start < 30 else []
                    if not incomplete and terms and not any(roles[i] for i in terms) and prior not in masked_rows:
                        for c in columns:
                            yield ((prior,c,1),) + tuple((i,c,1) for i in terms) + ((r,c,-1),)
                    terms = []
                elif prior >= 0 and _TOTAL.match(names[prior]):
                    terms = []  # A different subtotal may be an omitted component.
            # Named statement totals can start a new section or repeat an
            # identity checked above. Never sum across an unrelated section.
            unrelated = (roles[r] == "combined" or (roles[r] and any(roles[i] for i in terms))
                         or any(roles[i] in _PROFITS for i in terms))
            # In a product comparison, totals for one metric do not add
            # the unit prices, costs, and quantities of other metrics.
            if _product_metric(text) in ("count","hours"):
                unrelated |= any(_product_metric(labels[i]) == "price" and
                                 any(_CURRENCY.search(s) for s in rows[i][1:]) for i in terms)
            if not incomplete and not unrelated and 2 <= len(terms) <= 30 and all(labels[i] for i in terms):
                for c in columns:
                    yield tuple((i,c,1) for i in terms) + ((r,c,-1),)
                subtotals.append(r)
            else:
                subtotals = []
            incomplete = False
            start = r+1
        elif r == 0 and (years_header or not any(parse(s,US) or parse(s,IT) for s in rows[0][1:])):
            start = 1


def _rate_balance(terms, growth):
    """Compare the full rounding intervals without dividing by a tiny figure.

    For a margin, profit = revenue × margin / 100. For growth, the multiplier
    is 100 plus the growth rate. Cross-products keep boundary comparisons exact.
    """
    (amount, a_half, a_unit), (base, b_half, b_unit), (rate, r_half, unit) = terms
    a_unit,b_unit = _SYMBOLS.get(a_unit,a_unit),_SYMBOLS.get(b_unit,b_unit)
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
    def reading(r,c):
        raw = edit[2] if edit and (r,c) == edit[:2] else rows[r][c]
        return parse(raw, modes[c])
    return _evaluate(equation, reading)


def _evaluate(equation, reading):
    """Each displayed term, including the result, may be rounded independently.

    Half a displayed unit on each side gives a conservative interval. Use
    decimal arithmetic so e.g. a boundary of 0.15 cannot drift outside it.
    """
    rate = equation[-1][2] in ("margin","growth")
    terms = []
    residual = tolerance = Decimal(0)
    units = set()
    # A 15-digit integer plus 14 fractional places and the half-unit
    # tolerance can exceed Decimal's default 28 digits of precision.
    with localcontext() as ctx:
        ctx.prec = 40
        for r,c,sign in equation:
            value = reading(r,c)
            if not value:
                return None
            if rate:
                terms.append(value)
                continue
            number, half, unit = value
            if unit:
                units.add(_SYMBOLS.get(unit,unit))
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
