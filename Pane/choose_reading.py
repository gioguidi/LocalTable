"""Prefer corroborated readings. Never manufacture or calculate missing cell values."""
import re
import calendar
import unicodedata
from collections import Counter

import finance

MONTHS = frozenset(calendar.month_name[1:])


def clean(text):
    return unicodedata.normalize("NFKC", text).replace("−", "-").strip()


def is_number(text):
    return bool(re.fullmatch(r"(?:[A-Z]{3}\s+)?[+\-($€£¥\s]*\d[\d.,'’\s]*(?:[%xX×$€£¥])?\)?", text))


def _compact(raw):
    # Preserve the distinction between an annotation and a printed digit
    # before NFKC turns e.g. "12²" into "122".
    raw = re.sub(r"([⁰¹²³⁴⁵⁶⁷⁸⁹₀-₉]+)", r"[\1]", raw)
    # Preserve a split between digits unless it is a thousands group.
    text = re.sub(r"(\d)\s+(?=\d)(?!\d{3}(?!\d))", r"\1|", clean(raw))
    text = re.sub(r"\s", "", text).replace("’", "'")
    return re.sub(r"[‐‑‒–—]", "-", text)


def _amount(text):
    # Ignore a detached symbol only at the edge of a value, never inside it.
    text = re.sub(r"^([(+\-]?)[$£€¥]", r"\1", text)
    text = re.sub(r"[$£€¥](\)?)$", r"\1", text)
    return re.sub(r"^\((.+)\)$", r"-\1", text)


def _unit(text):
    # Units can be standalone or attached to a heading, e.g. Sales ($mm).
    suffix = re.search(r"\(([^()]+)\)$", text)
    token = (suffix[1] if suffix else text).lower()
    if re.fullmatch(r"[()+%‰$£€¥\-]+|(?:in)?(?:usd|eur|gbp|jpy|cny|cad|aud|chf|inr|[$£€¥])?"
                    r"(?:%|‰|bps?|pct|[kmbt]|mm|mn|bn|thousands?|millions?|billions?|trillions?)?", token):
        return token if token != "in" else ""
    return ""


def numeric_conflict(first, second):
    """Keep conflicting figures uncertain even when retries agree. See policy.js."""
    first, second = _compact(first), _compact(second)
    if not first or not second or first == second:
        return False
    left, right = ("".join(ch for ch in s if unicodedata.category(ch) == "Sc")
                   for s in (first, second))
    if left and right and left != right:
        return True
    a, b = _amount(first), _amount(second)
    if not re.search(r"\d", a+b):
        unit_a, unit_b = _unit(first), _unit(second)
        return bool(unit_a and unit_b and unit_a != unit_b)
    if a == b:
        return False
    if not re.search(r"\d", a) or not re.search(r"\d", b):
        return (bool(_unit(first) or _unit(second))
                or re.sub(r"[^()+%‰\-]", "", a) != re.sub(r"[^()+%‰\-]", "", b))
    # Compare tokens as printed. Financial periods, footnotes and unfamiliar
    # scales (e.g. 2024E, 12.5(a), 4m/s) need not parse as Excel numbers.
    return a.casefold() != b.casefold() or bool(re.search(r"\d[kmbt]$", a, re.I))


def record_confirmation(choice, first, second, reading):
    """A third reader can support an original answer but cannot supply a new one."""
    choice["passes"] += 1
    if reading == choice["value"] and reading in (first, second):
        choice["reason"] += " PP-OCRv5 agrees."
        choice["corroborated"] = True
        if not first or not second:
            choice["uncertain"] = False
    elif reading in (first, second):
        choice["reason"] += " PP-OCRv5 supports the other reading."
        choice["contested"] = True
        choice["uncertain"] = True


def choose(vision, second, confidence, retry=None, retry_conf=0, local=None,
           peers=(), neighbors=(), fallback=False, heading=""):
    """Multiple runs of one engine are correlated, so don't treat them as equal votes."""
    a, b = clean(vision), clean(second)
    # In fallback mode Tesseract supplies both choices. The first crop is
    # also passed as retry with its confidence. It cannot confirm itself.
    rerun = clean(retry) if retry is not None and not fallback else None
    other = clean(local) if local else None
    passes = int(rerun is not None) + int(local is not None)

    def pick(value, reason, weak=False):
        uncertain = weak or fallback or numeric_conflict(vision, second)
        return dict(value=value, reason=reason, uncertain=bool(uncertain), passes=passes)

    if not a or not b:
        printed = b or a
        source = second if b else vision
        # An empty OCR result is not a vote to erase text from another pass.
        if printed and (printed == other or printed == rerun):
            return pick(source, "The close-up confirms visible text.")
        if not b:
            return pick(vision, "Only the first reading found text.", True)
        if not any(x.isalnum() for x in b) and b not in ("-", "–", "—"):
            return pick(vision, "The mark may be a border.", True)
        if confidence >= 72 or is_number(b):
            return pick(second, "The cell crop contains a value.", True)
        return pick(vision, "The close-up was inconclusive.", True)

    if a == b:
        if numeric_conflict(vision, second):
            return pick(vision, "A raised or lowered digit may be a note.", True)
        return pick(second if a == second else vision, "The readings use equivalent characters.")
    # A tiny comma can be read as an ideographic comma. Use only the
    # complete observed alternative, never normalize a lone reading.
    if "、" in vision and re.fullmatch(r"[$ 0-9()、.,+-]{1,32}",vision):
        grouped = re.fullmatch(r"(?:\$ *)?([1-9][0-9]{0,2}(?:,[0-9]{3}){1,4})",second)
        if (not fallback and confidence >= 75 and grouped and vision.replace("、",",") == grouped[1]
                and sum(bool(re.fullmatch(r"(\()?[1-9][0-9]{0,2},[0-9]{3}(?(1)\))",p))
                        for p in peers) >= 2):
            return pick(second, "The crop confirms the digits. Verify the printed commas.", True)
        return pick(vision, "Check whether the separator divides two figures.", True)
    # A crop cut off at its right edge may lose the closing parenthesis
    # or leave only the left side of a digit. Keep the complete observed
    # number for review. Never append punctuation or infer a digit.
    for complete,short,source in ((a,b,vision),(b,a,second)):
        if (short.startswith("(") and complete == short+")" and is_number(complete)
                and complete.count("(") == 1 and complete.count(")") == 1):
            return pick(source,"One reading contains the complete accounting parentheses.",True)
        if (short.endswith("(") and short[:-1] == complete[:-1]
                and re.fullmatch(r"\d{1,3}[.,]\d{3}",complete)):
            return pick(source,"One reading contains a complete final group of digits.",True)
    if is_number(a) and is_number(b):
        # Preserve the actual symbol-bearing OCR string when the amount,
        # including its sign and every separator, is otherwise identical.
        x,y = _compact(vision), _compact(second)
        left,right = (re.findall(r"[$€£¥]", s) for s in (x,y))
        if len(left)+len(right) == 1 and _amount(x) == _amount(y):
            return pick(vision if left else second, "Kept the currency printed beside the amount.")
        if x.replace(",",".") == y.replace(",",".") and x != y:
            # A multi-million amount may have a smudged final comma.
            # Only choose an observed alternative with identical digits,
            # sign and units plus repeated groups elsewhere in the column.
            # A single separator could just as easily mark a decimal.
            for candidate,source in ((x,vision),(y,second)):
                for sep in (",","."):
                    grouped = r"-?[1-9]\d{0,2}(?:"+re.escape(sep)+r"\d{3}){2,4}"
                    if re.fullmatch(grouped,_amount(candidate)) and sum(
                            bool(re.fullmatch(grouped,_amount(_compact(p)))) for p in peers) >= 3:
                        return pick(source,"Repeated thousands groups support this reading. Check the separator.",True)
        # A clipped final digit can resemble a currency glyph. Do not
        # substitute that suffix for a full observed thousands group.
        for complete,short,source in ((x,y,vision),(y,x,second)):
            if (re.fullmatch(r"[1-9]\d{0,2}([.,])\d{3}",complete)
                    and short[:-1] == complete[:-1] and short[-1] in "$€£¥"
                    and sum(bool(re.fullmatch(r"\d{1,3}"+re.escape(complete[-4])+r"\d{3}",_compact(p)))
                            for p in peers) >= 3
                    and not any(re.search(r"[$€£¥]$",p) for p in peers)):
                return pick(source, "A possible currency mark conflicts with the final digit.", True)
    if ((a in MONTHS) != (b in MONTHS) and sum(p in MONTHS for p in peers)>=2):
        return pick(vision if a in MONTHS else second,"This reading matches the month column.")
    if (a.replace(" ","") == b.replace(" ","") and re.fullmatch(r"[A-Za-z]+ \d+",a)
            and sum(bool(re.fullmatch(r"[A-Za-z]+ \d+",p)) for p in peers)>=2):
        return pick(vision,"The spacing matches other codes in this column.")
    if a.casefold() == b.casefold():
        suffix = Counter(p[-1] for p in peers if p and p[-1].isalpha())
        if suffix[b[-1]] > suffix[a[-1]] and suffix[b[-1]] >= 2:
            return pick(second, "Matches the column’s capitalization.")
        return pick(vision, "Kept the original capitalization.")
    # The bundled English model often loses accents. Preserve the
    # document's spelling when the only difference is a diacritic.
    if (not fallback and not a.isascii() and b.isascii() and len(a) <= 100
            and re.fullmatch(r"[A-Za-z ]+", b)
            and "".join(ch for ch in unicodedata.normalize("NFD", a)
                        if not unicodedata.combining(ch)) == b):
        return pick(vision, "The cropped label lost an accent. Check the spelling.", True)
    # Currency format, decimal placement and leading zeroes must come from OCR.
    if any(n and a in (n + " " + b, b + " " + n) for n in neighbors):
        return pick(second, "Removed text captured from the next cell.")
    if (is_number(a) and is_number(b) and ("%" in a) != ("%" in b)
            and a.replace("%","") == b.replace("%","")):
        rates = sum("%" in p and is_number(p) for p in peers)
        if rates >= 3 and rates >= .8*len(peers):
            return pick(vision if "%" in a else second,
                        "This printed percentage matches the other rates in the column.", True)
    # Two passes on the same tiny crop can both lose the crossbar of an
    # 'e'. Preserve the original recognized statement label in that narrow
    # case. Never spell-correct an arbitrary name, identifier or amount.
    if (not fallback and other == b and 5 <= len(a) == len(b) <= 80
            and re.fullmatch(r"[A-Za-z ]+", a)
            and [(x,y) for x,y in zip(a,b) if x != y] == [("e","c")]
            and any(n and is_number(n) for n in neighbors)
            and (finance.label(a) in finance._ROLE
                 or finance.label(a) in ("total", "subtotal", "totale", "subtotale"))):
        return pick(vision, "Kept the statement label from the full image.")
    # In a dollar column, a narrow '$' can lose its vertical stroke.
    # Keep the observed dollar reading only when *every* digit and the
    # cents already match. The currency conflict still needs review.
    if (not fallback and re.fullmatch(r"S(?:0|[1-9]\d{0,8}|[1-9]\d{0,2}(?:,\d{3}){1,3})\.\d{2}", a)
            and b == "$" + a[1:] and not (finance._units(heading) - {"USD"})
            and (any(n and finance.label(n) in finance._ROLE for n in neighbors)
                 or finance._STATEMENT.search(heading))):
        def dollars(text):
            value = finance.parse(text, finance.US) if text and "$" in text else None
            return value and value[2] == "$"

        if any(dollars(n) for n in neighbors) and sum(bool(dollars(p)) for p in peers) >= 2:
            return pick(second, "The printed dollar amount matches this row and column. Check the unit.", True)
    # A currency mark can be reduced to a dot in low-resolution print.
    # A literal ISO header and a separate crop must support the mark.
    if (not fallback and a.startswith("·") and b[0] in "$€£¥"
            and a[1:] == b[1:] and re.fullmatch(r"[1-9]\d{0,2}(?:,\d{3}){1,4}", b[1:])
            and heading.strip().upper() == finance._SYMBOLS[b[0]]
            and (confidence >= 75 or rerun == b)):
        return pick(second, "The crop and currency heading agree. Check the symbol.", True)
    # Punctuation is especially fragile at small font sizes. Prefer the
    # document reading if only the thousands/decimal separator differs.
    if (is_number(a) and is_number(b)
            and a.replace(",", ".") == b.replace(",", ".")):
        return pick(vision, "Kept the first separator. Check the number format.", True)
    if a in ("S", "s", "l", "I", "O") and is_number(b) and any(is_number(p) for p in peers):
        return pick(second, "A single letter conflicts with the rest of this numeric column.", True)
    if other in (a, b):
        winning = second if other == b else vision
        return pick(winning, "A separate Vision pass on the crop agrees.",
                    (is_number(a) and is_number(b)) and rerun != other)
    if any(mark in b and mark not in a for mark in ("|", "�", "\\")):
        return pick(vision, "The second reading may include a gridline.", True)
    if is_number(a) != is_number(b):
        numeric = sum(is_number(clean(p)) for p in peers)
        if numeric >= 2 and numeric >= len(peers) * .6:
            if is_number(b) and (rerun == b or confidence >= 85):
                return pick(second, "The crop matches the column’s number format.", rerun != b)
            if is_number(a):
                return pick(vision, "Kept a number in a numeric column.", True)
    if rerun == a:
        return pick(vision, "A different contrast setting agrees with the first reading.")
    if is_number(a) and is_number(b):
        if rerun == b and min(confidence, retry_conf) >= 75:
            return pick(second, "Two crop readings agree, but the figures differ.", True)
        return pick(vision, "The readings disagree on a figure.", True)
    if not fallback and not a.isascii() and b.isascii() and any(x.isdigit() for x in b) and rerun == b:
        return pick(second, "Repeated readings support the alphanumeric label.", True)
    # English-only recognition is more likely to damage accented or mixed-case labels.
    if fallback and confidence >= 78 and confidence > retry_conf:
        return pick(second, "Used the clearer crop.", True)
    return pick(vision, "Kept the first reading. The text is uncertain.", True)
