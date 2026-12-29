"""Resolve heading spans from the original page before committing to an Excel grid.

The source IDs below are indices in the immutable list of positioned OCR lines.
No amount, including repeated amounts, is matched by its string or by row offset.
"""
from dataclasses import dataclass
import re
import time

from PIL import Image

import amount_rows
import fast_layout
import statement_grid


@dataclass(frozen=True)
class Region:
    text: str
    box: tuple | None
    ids: tuple


@dataclass(frozen=True)
class Layout:
    rows: tuple
    start: int  # first row containing a repeated numeric baseline

    def render(self):
        return ([[v.text for v in row] for row in self.rows],
                [[list(v.box) if v.box else None for v in row] for row in self.rows])

    def covered(self):
        return [i for row in self.rows for v in row for i in v.ids]


def _region(text, box, lines):
    if not box:
        return Region(text, None, ())
    l, t, r, b = box
    ids = tuple(i for i, (_, x, y) in enumerate(lines) if l <= x < r and t <= y < b)
    return Region(text, tuple(box), ids)


def _track(bands, edges, height, index):
    """Track complete numeric rows by printed right edge, independent of any grid."""
    for band in bands:
        slots = [[] for _ in edges]
        for text, x, y, box in band:
            if not amount_rows._number(text):
                continue
            j = min(range(len(edges)), key=lambda c: abs(edges[c]-box[2]))
            if abs(edges[j]-box[2]) <= height:
                slots[j].append(index[text, x, y])
        if all(len(slot) == 1 for slot in slots):
            yield tuple(slot[0] for slot in slots)


def _link(table, lines, track):
    """All physical anchors must land in the same lanes and in reading order."""
    cells, boxes = table['cells'], table.get('boxes') or []
    if not 3 <= len(cells) == len(boxes) <= 100 or any(
            len(row) != len(band) or len(row) != len(track[0])+1 for row, band in zip(cells, boxes)):
        return
    rows = tuple(tuple(_region(text, box, lines) for text, box in zip(row, band))
                 for row, band in zip(cells, boxes))
    anchors = {i: (r, c) for r, row in enumerate(rows) for c, v in enumerate(row) for i in v.ids}
    indices = []
    for group in track:
        if any(i not in anchors or anchors[i][1] != c for c, i in enumerate(group, 1)):
            return
        r = anchors[group[0]][0]
        if (indices and r <= indices[-1]) or any(anchors[i][0] != r for i in group):
            return
        indices.append(r)
    if not indices[0] or indices[0] > 14:
        return
    # A late anchor must never turn a financial line into a header.
    if any(amount_rows._number(v.text) for row in rows[:indices[0]] for v in row[1:]):
        return
    return Layout(rows, indices[0])


def _prefix(layout, bands, lines, height):
    """Include isolated printed captions. Never infer a title from the document name."""
    top = min(v.box[1] for row in layout.rows for v in row if v.box)
    titles = []
    for band in bands:
        if not any(p[2] < top for p in band):
            break
        if (len(band) > 2 or any(p[3][3] > top+.25*height or amount_rows._number(p[0]) for p in band)
                or len(titles) >= 5):
            return
        text = ' '.join(p[0] for p in band)
        if not any(c.isalpha() for c in text) or len(text) > 512:
            return
        titles.append(_region(text, amount_rows._span(band), lines))
    if not titles:
        return layout
    if (top-titles[-1].box[3] > 6*height or any(
            title.text.casefold() in v.text.casefold() for row in layout.rows[:layout.start]
            for v in row for title in titles)):
        return
    # A caption needs words, not just a column label, a year or a page number.
    if not any(len(re.findall(r"[^\W\d_]+", v.text)) >= 2 for v in titles):
        return
    empty = (Region('', None, ()),)*(len(layout.rows[0])-1)
    return Layout(tuple((v, *empty) for v in titles)+layout.rows, len(titles)+layout.start)


def _ruled(image, layout, height):
    """Require a physical rule between header tiers and one above the numeric body."""
    def boundary(y, left, right):
        if not (0 <= left < right <= image.width and 0 <= y <= image.height):
            return False
        d = max(2, round(height*.22))
        patch = image.crop((left, max(0, y-d), right, min(image.height, y+d+1)))
        black = patch.point(lambda value: 255 if value < 150 else 0)
        return black.resize((1, patch.height), Image.Resampling.BOX).getextrema()[1] >= 150

    rows = layout.rows[:layout.start]
    top = [v.box for v in rows[0][1:] if v.box]
    bottom = [v.box for v in rows[-1][1:] if v.box]
    if not top or not bottom:
        return False
    # A spanning cell must have children on the next tier. A horizontal rule
    # under that cell alone is enough. Tall neighboring labels can cross it.
    if len(rows) == 1:
        # Wrapped leaf labels enclosed by two full-width rules are a single
        # tier even if OCR split them into several baselines.
        left, right = min(b[0] for b in top), max(b[2] for b in top)
        return (sum(len(v.ids) >= 2 for v in rows[0][1:]) >= 2
                and boundary(min(b[1] for b in top), left, right)
                and boundary(max(b[3] for b in bottom), left, right))
    splits = [(b, [v.box for v in rows[1][1:] if v.box and b[0] <= (v.box[0]+v.box[2])/2 < b[2]])
              for b in top]
    return (any(len(children) >= 2 and boundary(b[3], b[0], b[2]) for b, children in splits)
            and boundary(max(b[3] for b in bottom), min(b[0] for b in top), max(b[2] for b in top)))


def _same_headings(prior, proposal, lines):
    """Retain every word and column-specific number, scale, and sign in the headers."""
    def text(layout):
        return [[v.text for v in row] for row in layout.rows[:layout.start]]
    old, new = text(prior), text(proposal)
    if amount_rows._tokens(old) - amount_rows._tokens(new):
        return False
    cues = re.compile(r"\d+(?:[.,]\d+)*|[$€£¥₹%‰−+-]|\b(?:USD|CAD|EUR|GBP|thousands?|millions?|billions?)\b", re.I)
    # Every regrouped heading must be backed by its own printed words.
    # A unit alone in the stub may move to its observed physical column.
    for row in proposal.rows[:proposal.start]:
        for v in row:
            if amount_rows._tokens([[v.text]]) != amount_rows._tokens([[lines[i][0] for i in v.ids]]):
                return False
    for col, (left, right) in enumerate(zip(zip(*old), zip(*new))):
        if col == 0:
            left = [v for v in left if not re.fullmatch(r"\(?(?:thousands?|millions?|billions?)\)?", v, re.I)]
        available = iter(cues.findall(" ".join(right)))
        if any(token not in available for token in cues.findall(" ".join(left))):
            return False
    return True


@dataclass(frozen=True)
class Evidence:
    lines: tuple
    bands: tuple
    height: float
    anchors: tuple
    ruled: Layout | None


def observe(image, request):
    """Build the competing interpretation directly from pixels and located words."""
    native = request.get('tables', [])
    geometry = amount_rows._geometry(image, request, native, 6_000_000)
    if not geometry:
        return
    bands, height, (first, edges, _) = geometry
    lines = tuple(map(tuple, request['lines']))
    index = {p: i for i, p in enumerate(lines)}
    if len(index) != len(lines):
        return
    bands = tuple(tuple((s, x, y, tuple(box)) for s, x, y, box in band) for band in bands)
    anchors = tuple(_track(bands[first:], edges, height, index))
    if len(anchors) < 3:
        return
    source = None
    if not native[0].get('estimated'):
        linked = _link(native[0], lines, anchors)
        if linked and _ruled(image, linked, height):
            source = _prefix(linked, bands, lines, height)
    return Evidence(lines, bands, height, anchors, source)


def choose(image, request, tables, evidence, deadline):
    """Prefer a ruled heading, then a clearly omitted caption, otherwise abstain."""
    if not evidence or time.monotonic() >= deadline or len(tables) != 1:
        return
    original = tables[0]
    if any(original.get(k) for k in ('redacted', 'fallback', '_headerParts', '_image')):
        return
    prior = _link(original, evidence.lines, evidence.anchors)
    if not prior:
        return
    options = []
    source = evidence.ruled
    if source and source.start != prior.start:
        options.append(Layout(source.rows[:source.start]+prior.rows[prior.start:], source.start))
    expanded = _prefix(prior, evidence.bands, evidence.lines, evidence.height)
    if expanded and expanded != prior:
        options.append(expanded)
    for proposal in options:
        if time.monotonic() >= deadline:
            return
        if (sorted(proposal.covered()) != list(range(len(evidence.lines)))
                or not _same_headings(prior, proposal, evidence.lines) or fast_layout.solid_bar(image)):
            continue
        cells, boxes = proposal.render()
        draft = statement_grid.reviewed_grid(image, request, original, cells, boxes)
        if draft and time.monotonic() < deadline:
            return draft
