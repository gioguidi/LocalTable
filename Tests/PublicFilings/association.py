"""Score the meaning of signed amounts independently of the fixed-grid score.

See ASSOCIATION.md for the frozen reference assumptions and risk definitions.
"""
from collections import Counter
from decimal import Decimal
import re

if __package__:
    from .independent import amount, at, norm
else:
    from independent import amount, at, norm


# Only a redundant first line can disappear. Never discard arbitrary heading
# text, a section, a date, an entity qualifier, or a unit as a "title".
CAPTION = re.compile(
    r"(?:comparative )?(?:statements? of (?:condition|income|earnings and expenses|profit and loss)"
    r"|balance sheets?|income statements?|earnings and expenses)", re.I)
LEADERS = re.compile(r"(?:[.·•] *){2,}$| [·•.]$")
CURRENCY = re.compile(r"[$£€¥₹]")
SCALE = re.compile(r"[$£€¥₹%]|\b(?:USD|CAD|EUR|GBP|dollars?|thousands?|millions?|billions?|"
                   r"trillions?|percent(?:age)?|basis points?|per share|000)\b", re.I)
PERIOD = re.compile(r"\b(?:[12]\d{3}(?:[-/]\d{1,2}[-/]\d{1,2})?|FY\s*\d{2,4}|Q[1-4]|"
                    r"years?|months?|quarters?|weeks?|(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|"
                    r"Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|"
                    r"Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)(?:\.? \d{1,2})?)\b", re.I)


def clean(value):
    return "" if value is None else LEADERS.sub("", norm(value)).rstrip().replace("“", '"').replace("”", '"')


def rows(grid):
    """Keep actual indices for orange flags even after skipping blank spacers."""
    for i, row in enumerate(grid):
        key = tuple(map(clean, row))
        if any(key):
            yield i, key


def unique_columns(header, left):
    # A single centered heading may be stored in just one cell. Its anchor
    # alone cannot disambiguate two columns with the same printed period.
    dense = [row for row in header if all(row[left:])]
    paths = {i: path for i, path in enumerate(zip(*dense)) if i >= left}
    counts = Counter(paths.values())
    return {i for i, path in paths.items() if path and counts[path] == 1}


def changed_cues(expected, actual):
    def cues(grid, pattern):
        return [(c, token) for row in grid for c, text in enumerate(row)
                for token in pattern.findall(text)]

    return {key for key, pattern in (("scale", SCALE), ("period", PERIOD))
            if cues(expected, pattern) != cues(actual, pattern)}


def headings(ref, output, top, left):
    expected = [row for i, row in ref if i < top]
    observed = [row for _, row in output]
    if (expected and CAPTION.fullmatch(expected[0][0]) and not any(expected[0][1:])
            and observed[:1] != expected[:1]):
        expected = expected[1:]
    actual = observed[:len(expected)]
    if expected != actual:
        # Stop before a recognizable body label. A dollar amount cannot
        # replace a lost unit or a printed period.
        body = {row[:left] for i, row in ref if i >= top and any(row[:left])}
        end = next((i for i, row in enumerate(actual) if row[:left] in body), len(actual))
        actual = actual[:end]
    columns = unique_columns(expected, left) & unique_columns(actual, left)
    if len(actual) != len(expected):
        columns.clear()
    for a, b in zip(expected, actual):
        # A change in the shared corner or a sparse, possibly spanning
        # heading can affect the entire table. Dense columns stand alone.
        if len(a) != len(b) or a[:left] != b[:left] or (a != b and not all(a[left:])):
            columns.clear()
        else:
            columns = {c for c in columns if a[c] == b[c]}

    return len(actual), columns, changed_cues(expected, actual)


def labels(body, left):
    """Identify rows by label alone, retaining the preceding section sequence."""
    unique, sections = {}, []
    for i, row in body:
        key = row[:left]
        if any(key):
            unique[key] = None if key in unique else (i, tuple(sections))
            if not any(row[left:]):
                sections.append(key)
    return {key: pair for key, pair in unique.items() if pair is not None}


def match(case, record, values):
    cells, top, left = case["cells"], case["headerRows"], case["labelColumns"]
    ref, output = list(rows(cells)), list(rows(values))
    start, columns, lost = headings(ref, output, top, left)
    if not top or not left or len(record.get("result", {}).get("tables", [])) > 1:
        columns = set()
    before = labels(((i, row) for i, row in ref if i >= top), left)
    after = labels(output[start:], left)
    aligned, checked, sections_changed = {}, set(), {}
    for key in before.keys() & after.keys():
        r, sections = before[key]
        s, actual = after[key]
        aligned[r] = s
        if sections == actual and len(values[s]) == len(cells[r]):
            checked.add(r)
        elif sections != actual:
            sections_changed[r] = changed_cues(sections, actual)
    return aligned, checked, columns, lost, sections_changed


def assess(case, record):
    auto = record.get("automatic", {})
    payload = auto.get("payload", {})
    values = payload.get("values", [])
    if values and "orange" not in auto:
        raise ValueError("Missing orange preview evidence")
    flags = {tuple(p) for p in auto.get("orange", [])}
    display = auto.get("request", {}).get("cells", [])
    aligned, checked, columns, lost, sections_changed = match(case, record, values)

    # Only now read the target digits. Include the whole output so a body
    # starting above the original heading boundary remains visible.
    cells, top, left = case["cells"], case["headerRows"], case["labelColumns"]
    targets = {(r, c): x for r, row in enumerate(cells) if r >= top
               for c, v in enumerate(row) if c >= left and (x := amount(v)) is not None}
    numbers = {(r, c): (Decimal(str(v)), at(payload.get("percent", []), r, c))
               for r, row in enumerate(values) for c, v in enumerate(row) if type(v) in (float, int)}
    fixed = {p for p in numbers if p[0] >= top and p[1] >= left} - flags
    wrong = sum(numbers[p] != targets[p] for p in fixed & targets.keys())
    extra = len(fixed - targets.keys())
    stats = Counter(images=1, amounts=len(targets), covered=0, correct=0, flagged=0,
                    unmarkedWrong=wrong, unmarkedExtra=extra, unmarked=wrong+extra, unmarkedValue=0)
    risks = {key: set() for key in ("sign", "period", "scale", "context")}
    for p, expected in targets.items():
        r, c = p
        # A fixed-position fallback only screens for possible hidden risks.
        # It never establishes a match or earns credit.
        q = aligned.get(r, r), c
        found = numbers.get(q)
        currency = CURRENCY.findall(str(cells[r][c])) == CURRENCY.findall(str(at(display, *q)))
        covered = r in checked and c in columns and currency
        stats["covered"] += covered
        if covered and found == expected:
            stats["correct"] += 1
            stats["flagged"] += q in flags
        elif found is not None and q not in flags:
            if covered:
                stats["unmarkedValue"] += 1
            else:
                risks["context"].add(p)
                if c not in columns:
                    for kind in lost:
                        risks[kind].add(p)
                before = [tuple(map(clean, cells[r][:left]))]
                after = [tuple(map(clean, values[q[0]][:left]))]
                for kind in changed_cues(before, after) | sections_changed.get(r, set()):
                    risks[kind].add(p)
            if expected[0] * found[0] < 0:
                risks["sign"].add(p)
            if not currency or expected[1] != found[1]:
                risks["scale"].add(p)
    for key, positions in risks.items():
        stats["unmarked"+key.title()] = len(positions)
    return stats, risks


def evaluate(case, record):
    """Return additive counts. Divide both covered and correct by amounts."""
    return assess(case, record)[0]


def risks(case, record):
    """Return unmarked risks keyed by kind, in zero-based reference positions."""
    return assess(case, record)[1]
