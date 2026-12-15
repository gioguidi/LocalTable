"""Local checks on printed financial values. Never calculate a replacement cell."""
from collections import Counter
from decimal import Decimal, localcontext
from itertools import combinations
import re

US, IT, AUTO = "us", "italian", "automatic"
AMOUNT = re.compile(r"(?:0|[1-9][0-9]*|[1-9][0-9]{0,2}(?:,[0-9]{3})+)(?:\.[0-9]+)?")
SWAP = str.maketrans(".,", ",.")
SIGNS = str.maketrans("（）−－‒–＋％０１２３４５６７８９，．＄￥￡", "()----+%0123456789,.$¥£")
SIGNS.update({n:n-0xfee0 for n in range(0xff21,0xff3b)})  # Full-width ISO letters.
SIGNS.update(str.maketrans("＇￦","'₩"))
MONEY = "$€£¥₹₩₽"
_CODES = "USD EUR GBP JPY CNY CAD AUD CHF INR HKD NZD SGD SEK NOK DKK MXN BRL ZAR PLN CZK HUF RON KRW RUB".split()
_ISO = "(?:" + "|".join(_CODES) + ")"
_SYMBOLS = {"$":"USD", "€":"EUR", "£":"GBP", "¥":"JPY", "₹":"INR", "₩":"KRW", "₽":"RUB", "R$":"BRL"}
_APOSTROPHE = re.compile(r"[1-9][0-9]{0,2}(?:(?:'[0-9]{3})+|(?:’[0-9]{3})+)(?:[.,][0-9]+)?")
SPACED = re.compile(r"[1-9][0-9]{0,2}(?:[ \u00a0\u2009\u202f][0-9]{3})+(?:[.,][0-9]+)?")
IDS = re.compile(r"(?:id|identifier|code|codice|invoice(?: no\.?| number| id| #)?|fattura|sku|lot|account (?:no\.?|number|id)|zip|postal code|cusip|isin|"
                 r"código|codigo|referencia|référence|número de cuenta|número de conta|nummer|kontonummer|"
                 r"numéro de compte|numero di conto|postleitzahl|code postal|código postal|"
                 r"facture|factura|rechnungsnummer|kundennummer|artikelnummer)")
UNIT = Decimal("0.5")
_ATTACHED_SUFFIX = re.compile(r"[()+-]?[1-9]\d{0,2}[.,]\d{1,2}[$€£¥₹₩₽]\)?")


def _take_currency(s):
    """A three-letter code is a separate token. Do not turn EUR123 into 123."""
    if s.startswith("R$"):
        return "R$", s[2:].strip()
    if s and s[0] in MONEY:
        return s[0], s[1:].strip()
    if s and s[-1] in MONEY:
        return s[-1], s[:-1].strip()
    spaces = " \u00a0\u2009\u202f"
    if len(s) > 3:
        if s[3] in spaces and s[:3] in _CODES:
            return s[:3], s[3:].strip()
        if s[-4] in spaces and s[-3:] in _CODES:
            return s[-3:], s[:-3].strip()
    return "", s


def _bare_group(text):
    return _take_currency(text.strip(" ()+-"))[1].strip(" ()+-")


def parse(raw, mode):
    """Return signed value in printed units, half the last place, and unit marker."""
    if not raw or len(raw) > 64 or len(raw.encode("utf-8")) > 64 or mode == "text":
        return None
    s = raw.strip().translate(SIGNS)
    if mode == AUTO and _ATTACHED_SUFFIX.fullmatch(s):
        return None
    currency,s = ("%",s[:-1].strip()) if s.endswith("%") else _take_currency(s)
    negative = s.startswith("(") and s.endswith(")")
    if negative:
        s = s[1:-1].strip()
    elif s.startswith(("-", "+")):
        negative, s = s[0] == "-", s[1:].strip()
    if not currency:
        currency,s = ("%",s[:-1].strip()) if s.endswith("%") else _take_currency(s)
    if not s or sum(ch.isdigit() for ch in s) > (14 if s.startswith((".",",")) else 15):
        return None
    if mode == AUTO:
        us, it = parse(raw, US), parse(raw, IT)
        return None if us and it and us != it else us or it
    # Keep the grammar in sync with Workbook.numeric. A space between
    # arbitrary digits is not enough evidence to join them into one amount.
    if SPACED.fullmatch(s):
        s = "".join(s.split())
    elif _APOSTROPHE.fullmatch(s):
        s = s.replace("'","").replace("’","")
    if s.startswith((".", ",")):
        s = "0" + s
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


_CURRENCY = re.compile(rf"R\$|[$€£¥₹₩₽]|\b{_ISO}\b", re.I)
_FX = re.compile(rf"\b(?:[A-Z]{{3}}\s*/\s*[A-Z]{{3}}|{_ISO}[- ]?{_ISO}|exchange rates?|"
                 r"fx(?: rates?)?|tass[oi] di cambio|cambio|taux de change|wechselkurs|tipo de cambio|taxa de câmbio)\b", re.I)


def _units(text):
    if _FX.search(text):
        return {"fx"}
    return {_SYMBOLS.get(m.upper(), m.upper()) for m in _CURRENCY.findall(text)}


_STATEMENT = re.compile(
    r"\b(?:assets?|liabilit(?:y|ies)|income|cash|receivables?|payables?|inventories|equity|"
    r"revenues?|sales|earnings|expenses?|amortization|depreciation|goodwill|securities|"
    r"attivo|passivo|ricavi|utile|spese|crediti|debiti)\b", re.I)
_NOT_AMOUNT = re.compile(
    r"\b(?:per (?:share|unit)|eps|growth|margins?|ratios?|yields?|rates?|prices?|quotes?|"
    r"beta|dps|mw|mwh|kwh|volumes?|units?|quantit(?:y|ies|à)|qty|weights?|mass|length|distance|area|"
    r"duration|hours?|minutes?|kg|lbs?|tons?|tonnes?|gallons?|liters?|litres?|meters?|metres?|"
    r"marges?|margen|margem|bruttomarge|nettomarge|taux|zins|rendite|precio|prix|preis|preço|"
    r"croissance|wachstum|crecimiento|crescimento|quantité|menge|cantidad|quantidade|poids|gewicht|peso|"
    r"heures?|stunden|horas?|par action|por acción|por ação|je aktie|per azione|"
    r"multiples?|tass[oi]|prezz[oi]|margine|crescita|rendimento|pes[oi]|ore|unità)\b|%|\(x\)", re.I)
_VALUE_LABEL = re.compile(r"\b(?:amounts?|costs?|prices?|values?|payments?|balances?|totals?|"
                          r"montants?|beträge|betrag|importe|valor|import[oi]|cost[oi]|valor[ei]|sald[oi]|total[ei])\b",re.I)
_MONTH = re.compile(r"\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
                    r"aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b",re.I)
_ITALIAN = re.compile(r"\b(?:euro|valori|milioni|migliaia|ricavi|utile|spese|attivo|passivo|debiti|crediti)\b",re.I)
_GROUP = re.compile(r"[1-9]\d{0,2}(?:[.,]\d{3})+")
_SPLIT = re.compile(r"\(?[-+]?\d{1,3}[.,]")
_UNIT_HEADER = re.compile(r"\b(?:currency|ccy|valuta|units?|uom|unità|währung|devise|moneda|divisa|moeda|unité|einheit|unidad|unidade)\b", re.I)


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
    labels, repeats = set(), Counter()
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
                    repeats[mode] += 1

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
    if (not pattern and shared_currency and (statement or years or dollar)
            and votes[US] and votes[IT] and sum(votes.values()) >= 4):
        # A small scan can turn nearly half the commas into dots. Neither
        # the largest group nor an unrelated dollar amount settles the scale.
        # Keep conflicting three-place strings available for manual review.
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
    if years and not (hints or risky or mixed or unit_columns or ids) and shared_currency:
        hints, review = _annual_formats(rows,header)
        if review:
            risky.update(hints)
    return hints, risky, mixed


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


_COUNT_LABEL = re.compile(
    r"(?:(?:total |number of )?units (?:sold|produced|shipped|manufactured|purchased)|"
    r"number of units|total units|unit sales|(?:annual )?production in units|(?:sales|production) \(units\))")
_HOURS = r"(?:machine|(?:direct )?labou?r)[ ‐‑–-]hours"
_TOTAL_HOURS = re.compile(rf"(?:total {_HOURS}|{_HOURS} \(total\))")
_SCALE = re.compile(r"\b(?:thousands?|millions?|billions?|(?<![.,])000s?|[km] units|"
                    r"(?:in\s+|units?\s*\()(?:k|m|mn|mm|bn))\b", re.I)
_COUNT_GROUP = re.compile(r"[1-9][0-9]{0,2},[0-9]{3}")
_PRICE_LABEL = re.compile(r"\b(?:prices?|costs?|revenues?|sales)\b", re.I)


def _product_metric(name):
    if _COUNT_LABEL.fullmatch(name):
        return "count"
    if _TOTAL_HOURS.fullmatch(name):
        return "hours"
    if _PRICE_LABEL.search(name):
        return "price"


def _product_groups(rows, header, modes, excluded):
    """Resolve grouped counts only within a corroborated product comparison.

    A dollar sign alone cannot distinguish 5,500 from 5.500. Require the
    same grouping on multiple products and independent dollar prices for
    each. Only explicit *total* hours can follow those counts, never rates.
    """
    metrics = [_product_metric(label(row[0])) for row in rows]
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


def hints(cells, sizes, redacted=None):
    """Keep separate grids independent when a single Excel range stacks several."""
    width = len(cells[0])
    row_modes = []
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
                    continue
                if line is modes:
                    line = modes[:]
                line[c] = hint
            row_modes.append(line)
        if masked or risky or mixed or unit_columns or not _us_context(block):
            previous = None
        else:
            _gross_amounts(cells,row_modes,offset,previous)
            previous = offset
    if sizes is None and all(m is row_modes[0] for m in row_modes):
        return {"columnModes":row_modes[0]}
    return {"rowModes":row_modes}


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


_RATE_LABEL = re.compile(r"%|\b(?:yields?|growth|margin|irr|yoy|rates?|returns?|percentage|percent|rendimento|"
                         r"margen|margem|margine|marge|rendite|taux|tass[oi]|wachstum|crecimiento|croissance|crescimento)\b",re.I)
_NUMBER_TEXT = re.compile(r"[\d\s.,'’()+−‐‑‒–—%‰$€£¥₹₩₽¢-]+")
_UNSUPPORTED_VALUE = re.compile(
    r"0\d+|(?=.*\d)[\d\s.,'’()+−‐‑‒–—%$€£¥-]+(?:e[+-]?\d+\)?|cr|dr)",re.I)


def _numeric_text(raw):
    # Do not warn for intentional codes, ordinary dates, or a dash by itself.
    if not raw or len(raw)>128:
        return False
    s = raw.strip().translate(SIGNS)
    if not re.search("[0-9]",s) or re.fullmatch(r"0\d+",s):
        return False
    if re.fullmatch(r"\d{1,2}\.\d{1,2}\.\d{4}",s):
        return False
    return bool(_NUMBER_TEXT.fullmatch(_CURRENCY.sub("",s)))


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
                if _numeric_text(raw) or unsupported:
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


_US_GROUPED = re.compile(r"(?:\$ ?)?\(?[1-9][0-9]{0,2}(?:,[0-9]{3}){1,4}\)?")
_OTHER_METRIC = re.compile(
    r"\b(?:id|codes?|identifiers?|sku|per|bps?|pct|employees?|headcount|shares outstanding|"
    r"counts?|number of|production|orders?|customers?|basis points?)\b", re.I)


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
        mixed = {tuple(point) for point in warnings["mixedCurrency"]}

        def reading(r,c):
            if (r,c) in mixed or c in ids or (c and IDS.fullmatch(label(rows[r][0]))):
                return None
            if (r,c) not in cache:
                cache[r,c] = _converted_reading(rows[r][c], values[offset+r][c],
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
        report.update(warnings)
        if numbers == AUTO and inferred and not report["different"] and not mixed and not warnings["mixedPercent"]:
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
