"""Prefer corroborated readings. Never manufacture or calculate missing cell values."""
import re
import calendar
import unicodedata
from collections import Counter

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
           peers=(), neighbors=(), fallback=False):
    """Multiple runs of one engine are correlated, so don't treat them as equal votes."""
    a, b = clean(vision), clean(second)
    rerun = clean(retry) if retry is not None else None
    other = clean(local) if local else None
    passes = int(retry is not None) + int(local is not None)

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
    # Currency format, decimal placement and leading zeroes must come from OCR.
    if any(n and a in (n + " " + b, b + " " + n) for n in neighbors):
        return pick(second, "Removed text captured from the next cell.")
    if (is_number(a) and is_number(b) and ("%" in a) != ("%" in b)
            and a.replace("%","") == b.replace("%","")):
        rates = sum("%" in p and is_number(p) for p in peers)
        if rates >= 3 and rates >= .8*len(peers):
            return pick(vision if "%" in a else second,
                        "This printed percentage matches the other rates in the column.", True)
    # Punctuation is especially fragile at small font sizes. Prefer the
    # document reading if only the thousands/decimal separator differs.
    if (is_number(a) and is_number(b)
            and a.replace(",", ".") == b.replace(",", ".")):
        return pick(vision, "Kept the document’s separator. Check the number format.", True)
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
