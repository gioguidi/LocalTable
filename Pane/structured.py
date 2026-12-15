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
_SKIP = set("script style noscript template iframe svg object head canvas title datalist rp".split())
_ROW_TAGS = {"tr", "thead", "tbody", "tfoot"}
_CONTROLS = {"input", "textarea", "button", "meter", "progress", "output"}
# CSS column and column-group boxes suppress their contents. Decline these
# and unknown display modes even if a parallel TSV copy includes the text.
_SUPPORTED_DISPLAY = {
    "none", "inline", "block", "inline-block", "table", "table-caption", "table-cell",
    "table-row", "table-row-group", "table-header-group", "table-footer-group",
}
_MARKER = re.compile(rb"<!--\s*(start|end)fragment\s*-->", re.I)
_SAFE_CSS = re.compile(
    r"(?:background(?:-color)?|color|font-(?:size|weight|style|family)|border(?:-[a-z-]+)?|"
    r"padding(?:-[a-z]+)?|text-(?:indent|align|decoration)|vertical-align|white-space|"
    r"width|height|display|visibility|opacity|mso-(?:hide|char-indent-count))"
)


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
    if value in ("black", "white"):
        return "#000000" if value == "black" else "#FFFFFF"
    if re.fullmatch(r"#[0-9a-f]{3}", value):
        return "#" + "".join(c * 2 for c in value[1:]).upper()
    if re.fullmatch(r"#[0-9a-f]{6}", value):
        return value.upper()
    m = re.fullmatch(r"rgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)", value)
    if m and max(map(int, m.groups())) <= 255:
        return "#%02X%02X%02X" % tuple(map(int, m.groups()))


def _appearance(tag, attrs, inherited):
    # This is not a CSS engine. Decline rules that would require a cascade,
    # layout, or external styles to decide which financial values are visible.
    _check(not attrs.get("class") and tag not in ("details", "dialog", "select") and "popover" not in attrs)
    _check(not any(token in attrs.get("style", "") for token in ("\\", "/*", "{", "}")))
    css = {}
    for declaration in attrs.get("style", "").lower().split(";"):
        if not declaration.strip():
            continue
        name, _, value = declaration.partition(":")
        name = name.strip()
        value = re.sub(r"!\s*important\s*$", "", value).strip()
        _check(_SAFE_CSS.fullmatch(name) and name not in css and value and "!" not in value)
        css[name] = value
    _check(css.get("visibility", "visible") in ("visible", "hidden", "collapse"))
    _check(css.get("display", "inline") in _SUPPORTED_DISPLAY)
    _check(css.get("mso-hide", "none") in ("none", "all"))
    _check(re.fullmatch(r"(?:0+(?:\.0+)?%?|\.0+%?|1(?:\.0+)?|100%)", css.get("opacity", "1")))
    _check(re.fullmatch(r"[1-9][0-9]*(?:\.\d+)?(?:px|pt|em|rem|%)|(?:x-)?(?:small|medium|large)",
                        css.get("font-size", "medium")))
    _check(re.fullmatch(r"\d{1,4}(?:\.\d+)?(?:px|pt|em|rem)?", css.get("text-indent", "0")))
    removed = ("hidden" in attrs or css.get("display") == "none" or css.get("mso-hide") == "all"
               or (tag == "input" and attrs.get("type","").lower() == "hidden"))
    concealed = (removed or attrs.get("aria-hidden", "").strip().lower() == "true" or
                 css.get("visibility") in ("hidden", "collapse") or
                 not css.get("opacity", "1").startswith("1"))
    if tag in ("col", "colgroup"):
        _check(not concealed and not {"background", "background-color", "color"}.intersection(css)
               and "bgcolor" not in attrs)
    if removed and tag not in _ROW_TAGS and tag not in ("td", "th"):
        return None
    style = inherited.copy()
    _check(not (style.get("_concealed") and css.get("visibility") == "visible"))
    if removed and tag in _ROW_TAGS:
        style["_removedRow"] = True
    if concealed:
        style["_concealed"] = True
    if tag in ("sup", "sub") or css.get("vertical-align") in ("super","sub"):
        style["_raised"] = True
    foreground = css.get("color", attrs.get("text" if tag == "body" else "color", "").strip().lower())
    if foreground:
        style["_ink"] = _fill(foreground)
        _check(style["_ink"])
    weight = css.get("font-weight")
    if tag in ("b", "strong", "th") or weight in ("bold", "bolder", "600", "700", "800", "900"):
        style["bold"] = True
    if weight in ("normal", "400"):
        style.pop("bold", None)
    _check(not ("background" in css and "background-color" in css))
    background = css.get("background-color", css.get("background", attrs.get("bgcolor", "").strip().lower()))
    if background and background != "transparent" and not re.fullmatch(r"url\([^()]*\)", background):
        style["fill"] = _fill(background)
        _check(style["fill"])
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
    top, left, bottom, right = height, _MAX_COLUMNS, 0, 0
    for r, (row, removed) in enumerate(rows):
        c = 0
        for value, down, across, style, selected in row:
            while (r, c) in occupied:
                c += 1
            width = max(width, c + across)
            _check(r + down <= height and width <= _MAX_COLUMNS and width * height <= remaining)
            for i in range(r, r + down):
                for j in range(c, c + across):
                    _check((i, j) not in occupied)
                    occupied[i, j] = ""
            if selected and not removed:
                top, left = min(top, r), min(left, c)
                bottom, right = max(bottom, r + down), max(right, c + across)
                occupied[r, c] = value
                safe = {k: v for k, v in style.items() if not k.startswith("_")}
                if safe:
                    styles.append(dict(r=r, c=c, **safe))
            c += across
    # Count work on unselected tables too. A short colspan declaration can
    # otherwise trigger repeated expansion of thousands of empty positions.
    remaining -= width * height
    if sum(bool(v.strip()) for v in occupied.values()) < 2:
        return None, remaining
    # A hidden row still consumes a rowspan. Remove it only after placing
    # every cell, including spans crossing a selection edge.
    visible = [r for r in range(top, bottom) if not rows[r][1]]
    positions = {r: i for i, r in enumerate(visible)}
    cells = [[occupied.get((r, c), "") for c in range(left, right)] for r in visible]
    for style in styles:
        style["r"] = positions[style["r"]]
        style["c"] -= left
    return {"source": "html", "cells": cells, "styles": styles}, remaining


class _Tables(HTMLParser):
    """Parse explicit, non-nested tables only. Unclosed table fragments fail closed."""
    def __init__(self, fragment):
        super().__init__(convert_charrefs=True)
        self.active = not fragment
        self.phase = 0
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
                    if (tag in ("div", "p") and self.active and self.parts
                            and self.parts[-1] != "\0" and not style.get("_concealed")):
                        self.parts.append("\0")
                    elif tag in ("td", "th") and self.parts is not None:
                        text = "".join(self.parts)
                        lines = [re.sub(r"\s+", " ", line).strip() for line in text.split("\0")]
                        self.row.append((_cell("\n".join(lines).strip()), *self.span,
                                         self.formatting, self.selected))
                        self.parts = None
                    elif tag == "tr" and self.row is not None:
                        _check(len(self.rows) < self.remaining)
                        self.rows.append((self.row, bool(style.get("_removedRow"))))
                        self.row = None
                    elif tag == "table":
                        table, self.remaining = _expand(self.rows, self.remaining)
                        self.rows = None
                        if table:
                            _check(len(self.tables) < 64)
                            self.tables.append(table)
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
        _check(len(attrs) == len(dict(attrs)))
        attrs = {name: value or "" for name, value in attrs}
        _check(tag != "link" or "stylesheet" not in attrs.get("rel", "").lower())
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
                self.selected = self.active
                self.formatting = style.copy()
                self.span = (_span(attrs.get("rowspan", "1")), _span(attrs.get("colspan", "1")))
            elif self.parts is not None and self.active and not style.get("_concealed"):
                # The displayed value of a form control can differ from its
                # initial HTML attributes, or be absent from the text nodes.
                _check(tag not in _CONTROLS)
                if tag == "br" or (tag in ("div", "p") and self.parts and self.parts[-1] != "\0"):
                    self.parts.append("\0")
                self.formatting.update(style)

    def handle_endtag(self, tag):
        if tag not in _VOID:
            self._close((tag,))

    def handle_comment(self, data):
        marker = data.strip().lower()
        if marker == "startfragment":
            _check(self.phase == 0 and not self.active)
            self.active, self.phase = True, 1
        elif marker == "endfragment":
            _check(self.phase == 1)
            self.active, self.phase = False, 2

    def handle_data(self, data):
        if not self.stack:
            return
        tag, style = self.stack[-1]
        if tag == "style":
            _check("{" not in data and "@" not in data)
        if self.active and self.parts is not None and style is not None:
            if data.strip():
                self.selected = True
            # Check at the text node so a span can inherit its background
            # from the enclosing cell. Do not expose concealment metadata.
            if (style.get("_concealed") or
                    style.get("_ink", "#000000") == style.get("fill", "#FFFFFF")):
                # Accessibility markup can suppress a visible inline minus,
                # percent sign or digit. Never join the remaining pieces.
                if not self.formatting.get("_concealed") and tag not in ("td", "th"):
                    _check(not re.search(r"[\d+−–—()%‰$€£¥-]", data))
                return
            # A footnote digit adjoining an amount is not another digit of it.
            _check(not (style.get("_raised") and data.strip()))
            self.parts.append(data)


def _selection(raw):
    """Keep enclosing table and style context while clipping to the selection.

    CF_HTML offsets count bytes, not Unicode characters. Intersect all supplied
    selection boundaries and require the parser to see both markers as comments.
    """
    start, end = 0, len(raw)
    markers = list(_MARKER.finditer(raw))
    _check(len(markers) == len(re.findall(rb"<!--\s*(?:start|end)fragment", raw, re.I)))
    if markers:
        _check([m[1].lower() for m in markers] == [b"start", b"end"])
        start, end = markers[0].end(), markers[1].start()
    prefix = raw.partition(b"<")[0].lower()
    offsets = False
    for kind in (b"fragment", b"selection"):
        if b"start" + kind + b":" not in prefix and b"end" + kind + b":" not in prefix:
            continue
        bounds = []
        for side in (b"start", b"end"):
            matches = re.findall(rb"(?m)^" + side + kind + rb":[ \t]*(-?\d{1,12})[ \t]*\r?$", prefix)
            _check(len(matches) == 1)
            bounds.append(int(matches[0]))
        if bounds == [-1, -1]:
            continue
        _check(0 <= bounds[0] < bounds[1] <= len(raw))
        start, end = max(start, bounds[0]), min(end, bounds[1])
        offsets = True
    if offsets or markers:
        _check(start < end)
        # Original markers are outside the clipped interval by construction.
        raw = (_MARKER.sub(b"", raw[:start]) + b"<!--StartFragment-->" + raw[start:end] +
               b"<!--EndFragment-->" + _MARKER.sub(b"", raw[end:]))
        return raw, True
    return raw, False


def _html(encoded):
    _check(isinstance(encoded, str) and len(encoded) <= ((_MAX_BYTES + 2) // 3) * 4)
    raw = base64.b64decode(encoded, validate=True)
    _check(len(raw) <= _MAX_BYTES)
    raw, fragment = _selection(raw)
    markup = raw.decode("utf-8-sig").rstrip("\0")
    _check("\x00" not in markup and "<table" in markup.lower())
    parser = _Tables(fragment)
    parser.feed(markup)
    parser.close()
    _check(parser.phase == (2 if fragment else 0))
    truncated = parser.rows is not None
    if truncated:
        parser._close(("table",))
    _check(parser.rows is None)
    return parser.tables, truncated, fragment


def extract(snapshot):
    """Return structured tables or None to let the caller try image recognition."""
    if not isinstance(snapshot, dict) or snapshot.get("clipboardHTMLUnavailable"):
        return None
    # The plain-text copy may include cells absent from the visible selection.
    # Establish visibility before even parsing that parallel representation.
    has_html = "clipboardHTML" in snapshot
    if has_html:
        try:
            tables, truncated, fragment = _html(snapshot["clipboardHTML"])
        except (ValueError, binascii.Error, AssertionError, OverflowError, RecursionError):
            return None
        if not tables:
            return None
    try:
        text = _tsv(snapshot.get("clipboardTSV"))
    except (ValueError, csv.Error):
        text = None
    if not has_html:
        return {"tables": [text]} if text else None
    if text and len(tables) == 1:
        visible, plain = tables[0]["cells"], text["cells"]
        # A plain-text flavor can include concealed and out-of-selection data.
        # Preserve extra TSV whitespace only when all visible values agree.
        if len(visible) == len(plain) and len(visible[0]) == len(plain[0]):
            pairs = [(v, t) for a, b in zip(visible, plain) for v, t in zip(a, b)]
            if all(v.split() == t.split() for v, t in pairs):
                if truncated or visible != plain:
                    return {"tables": [text]}
            # Fragment boundaries determine the selected cells. They do not
            # resolve disagreements about the values in those same cells.
            elif any(v and v.split() != t.split() for v, t in pairs):
                return None
        elif not fragment:
            return None
    elif text and not fragment:
        return None
    return None if truncated else {"tables": tables}
