"""Parse printed amounts, currency tokens, and locale-independent labels."""
from decimal import Decimal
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
_SCALE = re.compile(r"\b(?:thousands?|millions?|billions?|(?<![.,])000s?|[km] units|"
                    r"(?:in\s+|units?\s*\()(?:k|m|mn|mm|bn))\b", re.I)
_IDENTIFIER = re.compile(r"\b(?:codes?|identifiers?|ids?|serials?|invoices?|postal|skus?|zip)\b", re.I)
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


_OTHER_METRIC = re.compile(
    r"\b(?:id|codes?|identifiers?|sku|per|bps?|pct|employees?|headcount|shares outstanding|"
    r"counts?|number of|production|orders?|customers?|basis points?)\b", re.I)
_RATE_LABEL = re.compile(r"%|\b(?:yields?|growth|margin|irr|yoy|rates?|returns?|percentage|percent|rendimento|"
                         r"margen|margem|margine|marge|rendite|taux|tass[oi]|wachstum|crecimiento|croissance|crescimento)\b",re.I)
_NUMBER_TEXT = re.compile(r"[\d\s.,'’()+−‐‑‒–—%‰$€£¥₹₩₽¢-]+")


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


_US_GROUPED = re.compile(r"(?:\$ ?)?\(?[1-9][0-9]{0,2}(?:,[0-9]{3}){1,4}\)?")


def _compact_decimal(raw):
    return raw.replace(". ",".").replace(", ",",")


def _dense_decimal_grid(rows):
    """Repeated sub-unit values can establish a decimal even in a noisy grid."""
    if not 3<=len(rows)<=150 or len(rows[0])>16:
        return set()
    points,marks,fractions,anchors = set(),set(),set(),set()
    damaged = False
    for r,row in enumerate(rows):
        for c,raw in enumerate(row):
            if not raw or (c==0 and len(raw)==1 and raw.isalpha()):
                continue
            match = re.fullmatch(r"([0-9])([.,])( ?)([0-9]{1,2})",raw)
            if not match:
                # A single broken token can be left intact. Never join
                # neighbouring values or edit signs, digits or letters.
                if (damaged or not re.fullmatch(r"[0-9][.,] (?:[A-Za-z]|[0-9., ]{1,15})",raw)
                        or parse(_compact_decimal(raw),US) or parse(_compact_decimal(raw),IT)):
                    return set()
                marks.update(ch for ch in raw if ch in ".,")
                damaged = True
                continue
            marks.add(match[2])
            if match[1]=="0":
                fractions.add(match[4])
            if match[3]:
                points.add((r,c))
            else:
                anchors.add(raw)
    if (len(points)>=6 and len(marks)==1 and (len(fractions)>=2 or fractions and anchors)
            and len({r for r,c in points})>=3 and len({c for r,c in points})>=2):
        return points
    return set()


def _column_spaces(rows):
    """Check unsigned decimal series beside a column of distinct counts."""
    if not 3<=len(rows)<=150 or len(rows[0])>16:
        return set()
    points,marks,anchors = set(),set(),set()
    counts = False
    for c,col in enumerate(zip(*rows)):
        places,values,spaced,unbroken = set(),set(),set(),set()
        for r,raw in enumerate(col):
            if not raw:
                continue
            if re.fullmatch(r"(?:0|[1-9][0-9]{0,9})",raw):
                places.add(0)
            else:
                match = re.fullmatch(r"(0|[1-9][0-9]{0,2})([.,])( ?)([0-9]{1,6})",raw)
                if not match:
                    return set()
                whole,mark,space,tail = match.groups()
                marks.add(mark)
                places.add(len(tail))
                # Only a leading zero rules out grouping at high precision.
                if len(tail)>=3 and whole!="0":
                    continue
                if space:
                    spaced.add((r,c))
                else:
                    unbroken.add(raw)
            values.add(_compact_decimal(raw))
        if len(places)==1:
            anchors.update(unbroken)
        if len(places)==1 and len(values)>=3:
            counts |= places=={0}
            points |= spaced
    return points if counts and len(marks)==1 and len(anchors)>=2 else set()


def _decimal_spaces(rows):
    """Propose repairs from a consistent grid of decimals in the same table."""
    if len(rows)<2 or len(rows[0])<2 or not any(". " in s or ", " in s for row in rows for s in row):
        return set()
    return _dense_decimal_grid(rows) or _grid_spaces(rows) or _column_spaces(rows)


def _grid_spaces(rows):
    shapes,anchors,points = set(),set(),set()
    rates = {}
    spaced_group = False
    for r,row in enumerate(rows):
        for c,raw in enumerate(row):
            if not raw or raw in ("—","–","?"):
                continue
            if len(raw)>32:
                return set()
            text = _compact_decimal(raw)
            rate = text.endswith("%")
            if rates.setdefault(c,rate) != rate:
                return set()
            if re.fullmatch(r"(?:[+-] ?)?(?:0|[1-9][0-9]{0,14})%?",text):
                continue
            # Split once at the last separator. The amount parser still
            # validates grouping, sign, and precision in the original token.
            number = text.removesuffix("%")
            if number.startswith(("- ","+ ")):
                number = number[0]+number[2:]
            separator = "." if number.rfind(".") > number.rfind(",") else ","
            whole, _, fraction = number.rpartition(separator)
            if (not re.fullmatch(r"[0-9]{1,2}",fraction)
                    or not re.fullmatch(r"[+-]?[0-9][0-9.,]*",whole)
                    or not parse(text,AUTO) or re.match(r"(?:19|20)[0-9]{2}[.,]",text)):
                return set()
            shapes.add((separator,len(fraction)))
            if text == raw:
                anchors.add(text)
            else:
                points.add((r,c))
                spaced_group |= (", " if separator=="." else ". ") in raw
    # A fully grouped decimal establishes both separators. Otherwise
    # insist on two different unbroken examples with the same decimal mark.
    # A single spaced row needs more support. Signed neighbours can
    # indicate a missing sign, which a separator repair cannot address.
    if len({r for r,c in points})<2:
        if len(anchors)<3 or len(shapes)!=1 or any(s.startswith("-") for row in rows for s in row):
            return set()
    if (len({mark for mark,_ in shapes})!=1
            or ((len(shapes)>1 or len(set(rates.values()))>1) and len(rows)<3)
            or (spaced_group or len(anchors)<2) and not any("," in s and "." in s for s in anchors)):
        return set()
    return points


def _review_text(raw):
    """Preserve the printed sign and amount while preparing the reviewed reading."""
    if raw.startswith("$") and raw.endswith(" $"):
        return raw[:-2]
    return _compact_decimal(raw)


def conversion_cells(rows, inferred):
    """Prepare a separate parse candidate, preserving the original in the preview."""
    if not inferred.get("groupingReview"):
        return rows
    result = [row[:] for row in rows]
    for start,points in inferred["groupingReview"].items():
        for r,c in points:
            result[start+r][c] = _review_text(rows[start+r][c])
    return result
