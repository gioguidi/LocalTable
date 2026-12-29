"""Recover a single two-period statement from its printed rows.

The dates identify the columns. Repeated right edges, separate gutters, and a
single destination for every observation must corroborate them. This is a
layout decision only. Values still pass through the normal crop verification.
"""

import re

import amount_rows as amounts
import fast_layout
import statement_grid as grid


def _year(text):
    """Allow a printed month and day or 'Year' before the year."""
    if len(text) > 40:
        return
    match = re.fullmatch(r"(?:(.+) )?((?:19|20)[0-9]{2})[*†]?", text)
    if not match:
        return
    prefix = (match[1] or "").replace(".", "").replace(",", "").strip()
    if not prefix or prefix.casefold() == "year" or grid.MONTH_DAY.fullmatch(prefix):
        return int(match[2])


def _periods(rows, first, cuts, height):
    dates = []
    for i, marks in enumerate(rows):
        pair = [m for m in marks if _year(m[0])]
        if len(pair) < 2:
            continue
        if i >= first or len(pair) != 2 or abs(_year(pair[0][0]) - _year(pair[1][0])) != 1:
            return
        left, right = pair
        if not (
            cuts[0] < left[1] < cuts[1] < right[1]
            and right[3][0] > left[3][2]
            and abs(left[2] - right[2]) < 0.5 * height
        ):
            return
        dates.append(i)
    if len(dates) == 1:
        return dates[0]


def _labels(rows, old, year, cuts, height):
    """Retain a second label column only with independent support from the native grid."""
    if len(old[0]) != 4:
        return 1, None
    periods = [p[0] for p in rows[year] if _year(p[0])]
    if not any(row[2:] == periods for row in old):
        return 1, None
    marks = [
        p for row in rows[year + 1 :] for p in row if p[1] < cuts[0] and any(c.isalpha() for c in p[0])
    ]
    if not marks:
        return
    start = min(p[3][0] for p in marks)
    # Repeated left edges distinguish a second label column from scattered
    # fragments of the same line. At least one native cell must corroborate it.
    edge = next(
        (
            p[3][0]
            for p in marks
            if p[3][0] > start + 5 * height
            and sum(abs(q[3][0] - p[3][0]) < 0.4 * height for q in marks) >= 3
        ),
        None,
    )
    if edge is None:
        # A sparse second stub can contain only one or two section names.
        # Do not project it away just because its left edge repeats too rarely.
        if any(row[1] and any(c.isalnum() for c in row[1]) for row in old):
            return
        return 1, None
    edge = min(p[3][0] for p in marks if p[3][0] >= edge - 0.4 * height)
    outer = max(p[3][2] for p in marks if p[3][0] < edge)
    if edge - outer < 2 * height or not any(
        p[3][0] >= edge and p[0] in row[1] for p in marks for row in old
    ):
        return
    return 2, (edge + outer) / 2


def _join_labels(cells, bounds, year, height):
    """Join tightly wrapped prose, stopping at section breaks or an indent reset."""
    right = max((band[0][2] for band in bounds[year + 1 :] if band[0]), default=0)
    for i in reversed(range(year + 1, len(cells) - 1)):
        upper, lower = cells[i], cells[i + 1]
        a, b = upper[0], lower[0]
        if not a or not b or any(upper[1:]) or a.endswith((":", ".", "—")):
            continue
        prev, curr = bounds[i][0], bounds[i + 1][0]
        step = (curr[0] - prev[0]) / height
        if not (0 < curr[1] - prev[1] < 1.5 * height and -0.3 < step < 1.8):
            continue
        if (len(a.split()) >= 4 or a.endswith("-")) and (
            step > 0.4 or b[0].islower() or a.endswith(("-", ",")) or prev[2] >= 0.95 * right
        ):
            lower[0] = a[:-1] + b if a.endswith("-") and b[0].islower() else a + " " + b
            bounds[i + 1][0] = [min(prev[0], curr[0]), prev[1], max(prev[2], curr[2]), curr[3]]
            del cells[i], bounds[i]


def _check_body(cells, bounds, first, edges, height, image):
    """Validate visible amounts and keep the gap between columns in the crops."""
    full = 0
    lanes = [[], []]
    for row, band in zip(cells[first:], bounds[first:]):
        if not any(row[-2:]):
            continue
        full += all(amounts._number(s) for s in row[-2:])
        for col, (text, box) in enumerate(zip(row[-2:], band[-2:])):
            if text in ("", "-", "–", "—", "−"):
                continue
            if not amounts._number(text) or abs(box[2] - edges[col]) > height:
                return False
            ink = image.crop(tuple(box)).point(lambda p: int(p < 145)).getbbox()
            if not ink or abs(box[0] + ink[2] - edges[col]) > height:
                return False
            lanes[col].append(box)
    if full < 3:
        return False
    # Include detached signs and punctuation in the second reading.
    left = max(box[2] for box in lanes[0])
    right = min(box[0] for box in lanes[1])
    if right - left < 0.15 * height:
        return False
    cut = round((left + right) / 2)
    for band in bounds[first:]:
        for j, box in enumerate(band[-2:]):
            if box:
                if (j and box[0] < cut) or (not j and box[2] > cut):
                    return False
                box[0] = max(cut if j else 0, box[0] - round(0.25 * height))
                box[2] = min(image.width if j else cut, box[2] + round(0.25 * height))
    return True


def propose(image, request, *, collapsed=None):
    """Replace a conflicting draft only. Never authorize insertion."""
    tables = request.get("tables", [])
    if len(tables) != 1 or max(image.size) > 4096:
        return
    old = tables[0].get("cells", [])
    if not old or not old[0] or sum(map(len, old)) > 500 or any(len(row) != len(old[0]) for row in old):
        return
    if collapsed is not None and (
        len(old[0]) != 3 or not tables[0].get("estimated") or tables[0].get("boxes")
    ):
        return
    geometry = amounts._geometry(image, request, tables, 4_000_000)
    if not geometry:
        return
    rows, height, (first, edges, cuts) = geometry
    if len(edges) != 2 or any(len(m[0]) > 512 for row in rows for m in row):
        return
    year = _periods(rows, first, cuts, height)
    if year is None:
        return
    labels = _labels(rows, old, year, cuts, height)
    draft = amounts._project(*geometry)
    if not labels or not draft:
        return
    cells, bounds = draft
    count, gutter = labels
    # Wide dates can extend left of a body gutter. Place the two distinct
    # date observations by their centers, without splitting any other text.
    axis = rows[year]
    if not all(_year(m[0]) for m in axis[-2:]) or any(m[1] >= cuts[0] for m in axis[:-2]):
        return
    cells[year] = [" ".join(m[0] for m in axis[:-2]), axis[-2][0], axis[-1][0]]
    bounds[year] = [amounts._span(axis[:-2]) if axis[:-2] else None, *[list(m[3]) for m in axis[-2:]]]
    if count == 2:
        for i, marks in enumerate(rows):
            if i <= year:
                cells[i].insert(1, "")
                bounds[i].insert(1, None)
                continue
            parts = [m for m in marks if m[1] < cuts[0]]
            left = [m for m in parts if m[1] < gutter]
            right = [m for m in parts if m not in left]
            for group in (left, right):
                if group and not any(c.isalpha() for m in group for c in m[0]):
                    return
            cells[i][:1] = [" ".join(m[0] for m in group) for group in (left, right)]
            bounds[i][:1] = [amounts._span(group) if group else None for group in (left, right)]
    if amounts._tokens(cells) != amounts._tokens([[m[0] for m in row] for row in rows]):
        return
    if any(not any(row) for row in cells) or any(
        amounts._number(text) for row in cells[first:] for text in row[:-2]
    ):
        return
    if not _check_body(cells, bounds, first, edges, height, image):
        return
    if count == 1 and collapsed is None:
        _join_labels(cells, bounds, year, height)
    if collapsed is not None:
        # A fallback can merge both years into one column. Keep the two
        # columns only when the unboxed native draft and the physical rows
        # agree on every cell from the dates down, including the blanks.
        if (
            len(old) != len(cells)
            or old[year:] != cells[year:]
            or any(
                " ".join(filter(None, a)) != " ".join(filter(None, b))
                for a, b in zip(old[:year], cells[:year])
            )
            or not any(row[1:] == [" ".join(cells[year][1:])] for row in collapsed)
        ):
            return
    elif len(old[0]) == len(cells[0]):
        # A complete amount sequence wins over a different interpretation of
        # title or label wrapping. Do not shift it to make headings line up.
        def sequence(matrix):
            return [row[-2:] for row in matrix if any(amounts._number(s) for s in row[-2:])]

        if len(cells) == len(old) or sequence(cells) == sequence(old):
            # In a split stub missing a caption, restore context only if the
            # original numeric columns stay exactly at their printed indices.
            if (
                count != 2
                or not amounts._tokens(cells[:year]) - amounts._tokens(old)
                or [r[-2:] for r in cells[year:]] != [r[-2:] for r in old[year:]]
            ):
                return
    if not amounts.retains_printed_values(old, cells) or fast_layout.solid_bar(image):
        return
    return grid.reviewed_grid(image, request, {"boxes": []}, cells, bounds)
