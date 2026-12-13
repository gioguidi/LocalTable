"""Read clipboard tables as inert text. No browser, file loading, or formula evaluation."""
import base64
import binascii
import csv
from html.parser import HTMLParser
import io
import re

_MAX_BYTES = 2_000_000
_MAX_CELLS = 30_000
_MAX_COLUMNS = 16_384
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_VOID = set("area base br col embed hr img input link meta param source track wbr".split())
_SKIP = set("script style noscript template iframe svg object head canvas".split())


def _check(value):
    if not value:
        raise ValueError("Unsupported clipboard selection")


def _cell(text):
    _check(len(text) <= 32767 and len(text.encode("utf-16-le")) <= 65534 and not _CONTROL.search(text))
    return text


def _tsv(text):
    _check(isinstance(text, str) and len(text) <= _MAX_BYTES and "\t" in text)
    _check(len(text.encode("utf-8")) <= _MAX_BYTES)
    reader = csv.reader(io.StringIO(text.removeprefix("\ufeff"), newline=""), delimiter="\t", strict=True)
    rows = []
    for row in reader:
        if not rows:
            _check(2 <= len(row) <= _MAX_COLUMNS)
        width = len(rows[0]) if rows else len(row)
        _check((len(rows) + 1) * width <= _MAX_CELLS)
        # Preserve blank rows between blocks and empty trailing fields.
        _check(not row or len(row) == width)
        rows.append([_cell(s) for s in row] if row else [""] * width)
    _check(len(rows) >= 2 and sum(any(v.strip() for v in row) for row in rows) >= 2)
    return {"source": "tsv", "cells": rows, "styles": []}


def _fill(value):
    if re.fullmatch(r"#[0-9a-f]{3}", value):
        return "#" + "".join(c * 2 for c in value[1:]).upper()
    if re.fullmatch(r"#[0-9a-f]{6}", value):
        return value.upper()
    m = re.fullmatch(r"rgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)", value)
    if m and max(map(int, m.groups())) <= 255:
        return "#%02X%02X%02X" % tuple(map(int, m.groups()))


def _appearance(tag, attrs, inherited):
    # Whitelist only scalar properties. Never return CSS, links, or raw attributes.
    css = {}
    for declaration in attrs.get("style", "").lower().split(";"):
        name, _, value = declaration.partition(":")
        css[name.strip()] = value.split("!")[0].strip()
    if ("hidden" in attrs or attrs.get("aria-hidden", "").lower() == "true" or
            css.get("display") == "none" or css.get("visibility") in ("hidden", "collapse") or
            css.get("mso-hide") == "all" or css.get("opacity") == "0"):
        return None
    style = inherited.copy()
    weight = css.get("font-weight")
    if tag in ("b", "strong", "th") or weight in ("bold", "bolder", "600", "700", "800", "900"):
        style["bold"] = True
    if weight in ("normal", "400"):
        style.pop("bold", None)
    fill = _fill(css.get("background-color", css.get("background", attrs.get("bgcolor", "").lower())))
    if fill:
        style["fill"] = fill
    for side in ("top", "bottom"):
        border = css.get("border-" + side + "-style", css.get("border-" + side, css.get("border", "")))
        if "double" in border.split():
            style[side] = "double"
        elif set(border.split()).intersection(("solid", "dashed", "dotted", "single")):
            style[side] = "single"
    for prop in ("text-indent", "padding-left", "mso-char-indent-count"):
        value = css.get(prop, "")
        match = re.fullmatch(r"(\d{1,4}(?:\.\d+)?)(px|pt|em|rem)?", value)
        if match and float(match[1]) >= (8 if prop == "padding-left" and match[2] in ("px", "pt") else 1):
            style["indent"] = 1
    return style


def _span(value):
    _check(re.fullmatch(r"[0-9]{1,5}", value) and int(value) > 0)
    return int(value)


def _expand(rows, remaining):
    # A spanned value appears only in its top-left cell. Reserve the other
    # positions so a subsequent row cannot silently slide into a merged column.
    height = len(rows)
    occupied, styles = {}, []
    width = 0
    for r, row in enumerate(rows):
        c = 0
        for value, down, across, style in row:
            while (r, c) in occupied:
                c += 1
            width = max(width, c + across)
            _check(r + down <= height and width <= _MAX_COLUMNS and width * height <= remaining)
            for i in range(r, r + down):
                for j in range(c, c + across):
                    _check((i, j) not in occupied)
                    occupied[i, j] = ""
            occupied[r, c] = value
            if style:
                styles.append(dict(r=r, c=c, **style))
            c += across
    if sum(bool(v.strip()) for v in occupied.values()) < 2:
        return None
    cells = [[occupied.get((r, c), "") for c in range(width)] for r in range(height)]
    return {"source": "html", "cells": cells, "styles": styles}


class _Tables(HTMLParser):
    """Parse explicit, non-nested tables only. Unclosed table fragments fail closed."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.tables = []
        self.rows = self.row = self.parts = None
        self.remaining = _MAX_CELLS
        self.tags = 0

    def _close(self, names):
        for index in range(len(self.stack) - 1, -1, -1):
            ancestor, visible = self.stack[index]
            if ancestor in names:
                while len(self.stack) > index:
                    tag, style = self.stack.pop()
                    if style is None or self.rows is None:
                        continue
                    if tag in ("td", "th") and self.parts is not None:
                        text = "".join(self.parts)
                        lines = [re.sub(r"\s+", " ", line).strip() for line in text.split("\0")]
                        self.row.append((_cell("\n".join(lines).strip()), *self.span, self.formatting))
                        self.parts = None
                    elif tag == "tr" and self.row is not None:
                        _check(len(self.rows) < self.remaining)
                        self.rows.append(self.row)
                        self.row = None
                    elif tag == "table":
                        table = _expand(self.rows, self.remaining)
                        self.rows = None
                        if table:
                            _check(len(self.tables) < 64)
                            self.tables.append(table)
                            self.remaining -= len(table["cells"]) * len(table["cells"][0])
                break
            # An optional row/cell ending inside hidden content must never
            # close an outer visible row and expose the rest of the subtree.
            if ancestor == "table" or (visible is None and ancestor not in
                                       ("tr", "td", "th", "thead", "tbody", "tfoot")):
                break

    def handle_starttag(self, tag, attrs):
        self.tags += 1
        _check(self.tags <= 100_000 and len(self.stack) < 64 and len(attrs) <= 128)
        # HTML allows optional closing tags for row groups, rows and cells.
        if tag in ("thead", "tbody", "tfoot"):
            self._close(("tr",))
            self._close(("thead", "tbody", "tfoot"))
        elif tag == "tr":
            self._close(("tr",))
        elif tag in ("td", "th"):
            self._close(("td", "th"))
        inherited = self.stack[-1][1] if self.stack else {}
        attrs = {name: value or "" for name, value in attrs}
        style = None if inherited is None or tag in _SKIP else _appearance(tag, attrs, inherited)
        if tag not in _VOID:
            self.stack.append((tag, style))
        if style is None:
            return
        if tag == "table":
            _check(self.rows is None)
            self.rows = []
        elif self.rows is not None:
            if tag == "tr":
                self.row = []
            elif tag in ("td", "th"):
                _check(self.row is not None and len(self.row) < _MAX_COLUMNS)
                self.parts = []
                self.formatting = style.copy()
                self.span = (_span(attrs.get("rowspan", "1")), _span(attrs.get("colspan", "1")))
            elif self.parts is not None:
                if tag == "br" or (tag in ("div", "p") and self.parts):
                    self.parts.append("\0")
                self.formatting.update(style)

    def handle_endtag(self, tag):
        if tag not in _VOID:
            self._close((tag,))

    def handle_data(self, data):
        if self.parts is not None and self.stack and self.stack[-1][1] is not None:
            self.parts.append(data)


def _html(encoded):
    _check(isinstance(encoded, str) and len(encoded) <= ((_MAX_BYTES + 2) // 3) * 4)
    raw = base64.b64decode(encoded, validate=True)
    _check(len(raw) <= _MAX_BYTES)
    markup = raw.decode("utf-8-sig").rstrip("\0")
    _check("\x00" not in markup and "<table" in markup.lower())
    parser = _Tables()
    parser.feed(markup)
    parser.close()
    _check(parser.rows is None)
    return parser.tables


def extract(snapshot):
    """Return structured tables or None to let the caller try image recognition."""
    if not isinstance(snapshot, dict):
        return None
    try:
        text = _tsv(snapshot.get("clipboardTSV"))
    except (ValueError, csv.Error):
        text = None
    try:
        tables = _html(snapshot.get("clipboardHTML"))
    except (ValueError, binascii.Error, AssertionError, OverflowError, RecursionError):
        tables = []
    if text:
        # Tabs preserve identifiers and spaces that HTML presentation may lose.
        # Only transfer formatting when every row and position agrees.
        if len(tables) == 1 and tables[0]["cells"] == text["cells"]:
            return {"tables": tables}
        return {"tables": [text]}
    return {"tables": tables} if tables else None
