"""Offline Excel task pane. Run python3.13 -I -B -S server.py from the install."""
import base64
from functools import lru_cache
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import socket
import socketserver
import ssl
import stat
import signal
import struct
import subprocess
import sys
import threading
import time
from urllib.parse import parse_qs
sys.path.insert(0,str(Path(__file__).resolve().parent))
import finance
import structured
import third_integrity

PORT = 43827
SCAN_SECONDS = 8
REPLY_MARGIN = .25
PRIMARY_MIN = 2.10
FALLBACK_RESERVE = 4.25
ENLARGE_LIMIT = .75
MAX_FILE_BYTES = 80_000_000
LIMITS = {"/api/clipboard": 0, "/api/paste": 6_000_000, "/api/read": MAX_FILE_BYTES,
          "/api/pdf": MAX_FILE_BYTES, "/api/page": MAX_FILE_BYTES,
          "/api/convert": 8_000_000, "/api/status": 0}
MIME = {
    "html": "text/html; charset=utf-8", "css": "text/css; charset=utf-8",
    "js": "text/javascript; charset=utf-8", "json": "application/json",
    "png": "image/png", "woff": "font/woff", "woff2": "font/woff2",
}
# Only the bundled resources are public. A URL selects a fixed tuple of
# components and never supplies a filename. The pane itself requires the token.
PUBLIC_ASSETS = {
    "/" + name: tuple(name.split("/"))
    for name in (
        "pane.css", "pane.js", "excel.js", "policy.js", "validation.js", "document.js", "example.png",
        "icons/16.png", "icons/32.png", "icons/64.png", "icons/80.png",
        "office/index.js", "office/excel/index.js",
        "office/excel/lib/officebase.js", "office/excel/lib/excelapis.js",
    )
}
CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "connect-src 'self'; worker-src 'self'; font-src 'self'; img-src 'self' data: blob:; "
    "frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
)


def _read_asset(root, parts):
    # Open each component relative to its parent. Never follow a symlink, even
    # if a file changes while servicing a request. Only vetted names get here.
    *folders, file = parts
    directory = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    base = os.open(root / "public", directory)
    try:
        for part in folders:
            subdir = os.open(part, directory, dir_fd=base)
            os.close(base)
            base = subdir
        fd = os.open(file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=base)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise FileNotFoundError()
            return stream.read()
    finally:
        os.close(base)


class OptionalReader:
    """Keep the known-good inventory in the helper, never in the vendor folder."""
    def __init__(self, root):
        self.vendor = root / "third-vendor"
        self.lock = threading.Lock()
        self.checked = None
        self.stamp = third_integrity.DISABLED
        self.warning = None

    def refresh(self):
        with self.lock:
            current = None
            try:
                version, enabled = third_integrity.state(self.vendor)
                if not enabled:
                    self.checked = self.warning = None
                    self.stamp = third_integrity.DISABLED
                else:
                    if version != third_integrity.VERSION:
                        raise ValueError("Update the optional reader.")
                    current = third_integrity.fingerprint(self.vendor)
                    if current != self.checked:
                        self.stamp = third_integrity.verify_payload(self.vendor)
                        self.checked = self.stamp
                        self.warning = None
            except (OSError, ValueError):
                self.checked = current
                self.stamp = third_integrity.DISABLED
                if not self.warning:
                    self.warning = third_integrity.WARNING
                    print(self.warning, file=sys.stderr, flush=True)
            return self.stamp


@lru_cache(maxsize=4)
def optional_reader(root):
    return OptionalReader(root)


def _run_secondary(command, raw, environment, deadline):
    # Start a separate group so an overrun cannot leave crop readers behind.
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, env=environment, start_new_session=True) as job:
        try:
            output, _ = job.communicate(raw, timeout=max(.001, deadline-time.monotonic()))
        except subprocess.TimeoutExpired:
            try:
                os.killpg(job.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            job.wait()
            raise
        if job.returncode:
            raise subprocess.CalledProcessError(job.returncode, command)
        return output


def _unplaced_content(table, lines):
    """Ask before writing if a native table omits print or has an empty left edge."""
    rows = table.get("cells", [])
    if rows and all(row and not row[0].strip() for row in rows):
        return True
    boxes = [b for row in table.get("boxes") or [] for b in row if b]
    if not boxes or not lines:
        return False
    left = min(b[0] for b in boxes)
    top = min(b[1] for b in boxes)
    right = max(b[2] for b in boxes)
    bottom = max(b[3] for b in boxes)
    return any(not (left <= x < right and top <= y < bottom)
               and any(c.isalnum() for c in text) for text, x, y in lines)


def add_second_reading(root, result, raw, deadline=None):
    """Share only the strings and preview with Excel. Never discard the Vision draft."""
    tables = result.get("tables", [])
    # Cell agreement cannot establish that the whole table was captured.
    # This applies to one native grid. A replacement has its own layout checks.
    if (len(tables) == 1 and not tables[0].get("estimated")
            and _unplaced_content(tables[0], result.get("lines"))):
        tables[0]["layoutWarning"] = True
        # Send the warning while the worker still has the original row boxes.
        raw = json.dumps(result, separators=(",", ":")).encode()
    image = result.pop("scanPNG", None)
    result.pop("lines", None)
    result.pop("lineRects", None)
    result.pop("factor", None)
    for table in tables:
        table.pop("boxes", None)
        table["checkStatus"] = "estimated" if table.get("estimated") else "unavailable"
    if not image:
        return
    reader = optional_reader(root)
    environment = os.environ.copy()
    environment[third_integrity.STAMP_ENV] = reader.refresh()
    if reader.warning:
        result["thirdReaderWarning"] = reader.warning
    try:
        # Native libraries stay outside the service. A crash or a timeout leaves
        # the original OCR editable, with an explicit warning in the task pane.
        cmd = [sys.executable, "-I", "-B", "-S", str(root / "second_reader.py")]
        if deadline is None:
            deadline = time.monotonic() + SCAN_SECONDS - REPLY_MARGIN
        # CLOCK_MONOTONIC has a common epoch across processes, even on
        # macOS versions of Python with process-relative time.monotonic().
        left = deadline - time.monotonic() - .18
        if left < .05:
            return
        environment["LOCALTABLE_SCAN_DEADLINE"] = str(time.clock_gettime(time.CLOCK_MONOTONIC) + left)
        output = _run_secondary(cmd, raw, environment, deadline)
        readings = json.loads(output)
    except (OSError, subprocess.SubprocessError, ValueError, RecursionError):
        return
    if isinstance(readings, dict):
        grids = readings.get("grids")
        readings = readings.get("readings")
        if (not isinstance(grids, list) or not grids or not isinstance(readings,list)
                or len(readings) != len(grids)):
            return
        rebuilt = []
        for grid in grids:
            cells = grid.get("cells") if isinstance(grid, dict) else None
            if (not isinstance(cells,list) or not cells or not cells[0]
                    or any(not isinstance(row,list) or len(row)!=len(cells[0])
                           or not all(isinstance(t,str) for t in row) for row in cells)):
                return
            rebuilt.append({"cells":cells, "estimated":True, "fallback":bool(grid.get("fallback")),
                            "layoutWarning":bool(grid.get("layoutWarning")),
                            "recovered":True, "checkStatus":"unavailable"})
        tables = result["tables"] = rebuilt
    if not isinstance(readings, list) or len(readings) != len(tables):
        return
    for table, reading in zip(tables, readings):
        if not isinstance(reading, dict):
            continue
        checks = reading.get("checks")
        cells = table["cells"]
        if (table.get("estimated") and not table.get("recovered")) or not isinstance(checks, list) or len(checks) != len(cells):
            continue
        if any(not isinstance(row, list) or len(row) != len(original)
               or any(value is not None and not isinstance(value, str) for value in row)
               for row, original in zip(checks, cells)):
            continue
        decisions = reading.get("decisions", {})
        masks = reading.get("redacted", [])
        table["redacted"] = []
        table["decisions"] = {}
        for r,row in enumerate(checks):
            for c,value in enumerate(row):
                key = f"{r}:{c}"
                if isinstance(masks, list) and key in masks:
                    table["redacted"].append(key)
                    cells[r][c] = checks[r][c] = ""
                    continue
                if value is None or value == cells[r][c]:
                    continue
                choice = decisions.get(key) if isinstance(decisions,dict) else None
                if (isinstance(choice,dict) and choice.get("value") in (value,cells[r][c])
                        and isinstance(choice.get("reason"),str)
                        and type(choice.get("uncertain")) is bool and type(choice.get("passes")) is int):
                    table["decisions"][key] = choice
        if table.get("recovered") or table.get("layoutWarning"):
            option = reading.get("titleOption")
            if (isinstance(option, dict) and len(tables) == 1 and not table["redacted"]
                    and table.get("layoutWarning")):
                count, lines = option.get("count"), option.get("lines")
                if (type(count) is int and count in (1, 2) and len(cells) > count
                        and isinstance(lines, list) and len(lines) == 3-count
                        and all(isinstance(s, str) and 0 < len(s) <= 512 for s in lines)
                        and not any(any(row[1:]) for row in cells[:count])
                        and " ".join(lines).split() == " ".join(row[0] for row in cells[:count]).split()):
                    table["titleOption"] = {"count": count, "lines": lines}
            first = -1
            for name in ("reviewRow", "reviewLastRow"):
                index = reading.get(name)
                if type(index) is not int or not first < index < len(cells):
                    break
                first = table[name] = index
                crop = reading.get(name + "Crop")
                if (not table["redacted"] and isinstance(crop, str) and len(crop) <= 200_000
                        and crop.startswith("data:image/png;base64,iVBORw0KGgo")):
                    table[name + "Crop"] = crop
        checked = sum(value is not None for row in checks for value in row)
        if checked:
            table["checks"] = checks
            if isinstance(reading.get("styles"),list):
                table["styles"] = reading["styles"]
            if type(reading.get("thirdChecks")) is int:
                table["thirdChecks"] = reading["thirdChecks"]
            report = reading.get("arithmetic")
            if (isinstance(report,dict) and all(type(report.get(k)) is int and report[k]>=0
                    for k in ("exact","rounded","different","probes"))):
                table["arithmetic"] = report
            if isinstance(reading.get("snippets"), dict):
                table["snippets"] = reading["snippets"]
            table["checkStatus"] = "complete" if checked == sum(map(len, cells)) else "partial"


def direct_result(result):
    """Do not echo the original clipboard, document bytes or source HTML."""
    out = {"tables":[]}
    count = 0
    skipped = result.get("skippedPages") or []
    for item in result.get("tables",[]):
        grid = item.get("cells")
        if (item.get("source") not in ("html","tsv","pdf") or not grid or not grid[0]
                or any(len(row)!=len(grid[0]) or not all(isinstance(s,str) for s in row) for row in grid)):
            return {"error":"Couldn’t read a rectangular table."}
        count += len(grid)*len(grid[0])
        if count>30000:
            return {"error":"Select fewer than 30,000 cells."}
        table = {k:item[k] for k in ("cells","source","page","styles","estimated","redacted") if k in item}
        table["checkStatus"] = "direct"
        if skipped:
            table["skippedPages"] = skipped
        table["arithmetic"] = finance.reconcile(grid,grid,{},lambda _: {},table.get("redacted",[]))
        out["tables"].append(table)
    if "pageCount" in result:
        out["pageCount"] = result["pageCount"]
        out["skippedPages"] = skipped
        if "page" in result:
            out["page"] = result["page"]
    if isinstance(result.get("preview"),str) and result["preview"].startswith("data:image/png;base64,"):
        out["preview"] = result["preview"]
    pages = result.get("pagePreviews")
    if isinstance(pages, dict):
        valid = {str(t["page"]) for t in out["tables"] if t.get("source") == "pdf" and "page" in t}
        safe = {k:v for k,v in pages.items() if k in valid and isinstance(v,str)
                and v.startswith("data:image/png;base64,")}
        if safe and sum(map(len,safe.values())) <= 12_000_000:
            out["pagePreviews"] = safe
    return out


_preparing = threading.Lock()


def prepare_vision(root):
    # A model update can make the first Vision request spend a minute compiling.
    # Let it finish on the bundled example, never retaining the user's picture.
    if not _preparing.acquire(blocking=False):
        return
    def warm():
        try:
            with (root / "public/example.png").open("rb") as sample:
                subprocess.run([str(root / "bin/LocalTableOCR"), "read"], stdin=sample,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               timeout=180, check=False)
        except (OSError, subprocess.SubprocessError):
            pass
        finally:
            _preparing.release()
    try:
        threading.Thread(target=warm, daemon=True).start()
    except (RuntimeError, OSError):
        # No worker took ownership. Keep this fallback usable and let the
        # next request try Vision again.
        _preparing.release()


def skipped_page(snapshot, reason):
    page = snapshot["page"]
    return {"tables": [], "page": page, "pageCount": snapshot["pageCount"],
            "skippedPages": [page], "skipReason": reason}


def execute(root, command, body, timeout, *, page=None):
    # A single budget includes capture, preprocessing, Vision and fallback.
    worker = str(root / "bin/LocalTableOCR")
    deadline = time.monotonic() + min(SCAN_SECONDS, timeout) - min(REPLY_MARGIN, .10*timeout)

    def remaining():
        seconds = deadline-time.monotonic()
        if seconds <= 0:
            raise subprocess.TimeoutExpired(command, timeout)
        return seconds

    def run(action, data):
        if action == "convert":
            limit = timeout
        else:
            left = remaining()
            reserve = 1.45 if action == "read" else .75 if action == "normalize" else 0.
            limit = left - min(reserve, left*.55)
            # A slow primary read can consume the time needed for a full
            # fallback plus one independent check. Keep both in the budget.
            if action == "read" and (root / "second_reader.py").is_file():
                # Give a slow but responsive Vision process more time only
                # when the snapshot left 4.25 s for normalization and fallback.
                limit = min(limit, max(PRIMARY_MIN, min(3.20, left - FALLBACK_RESERVE)))
        # Only constant operation names reach argv. Page selection is part of stdin.
        return subprocess.run([worker, action],input=data,stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL,timeout=limit,check=True).stdout
    def decode(raw):
        result = json.loads(raw)
        if not isinstance(result, dict):
            raise ValueError()
        return result

    if command == "paste":
        # Use the original event. A later native read could pick up a different copy.
        sample = decode(body)
        if (not sample or set(sample) - {"clipboardHTML","clipboardTSV"}
                or any(not isinstance(v,str) for v in sample.values())):
            return {"error":"Unsupported paste data. Copy the visible table again."}
        direct = structured.extract(sample)
        if direct and direct.get("tables"):
            return direct_result(direct)
        return {"error":"Couldn’t verify the copied cells. Paste a screenshot instead.",
                "allowImageFallback":True}

    # The pane resubmits the same local File object for each selected page.
    # Do not store a document, path, session identifier or text layer here.
    if command in ("pdf", "page"):
        if not body.startswith(b"%PDF-") or len(body) > MAX_FILE_BYTES:
            return {"error": "Choose a readable PDF up to 80 MB."}
        if command == "pdf":
            info = decode(run("pdf", body))
            if "error" in info:
                return {"error": info["error"]}
            if (type(info.get("pageCount")) is not int or not 1 <= info["pageCount"] <= 1_000_000
                    or type(info.get("maxPages")) is not int or not 1 <= info["maxPages"] <= 20):
                raise ValueError("Invalid PDF metadata")
            return {"pageCount": info["pageCount"], "maxPages": info["maxPages"]}
        if type(page) is not int or not 1 <= page <= 1_000_000:
            return {"error": "Choose a valid PDF page."}

    # Read the clipboard only once, even if a slow Vision model needs a fallback.
    snapshot = None
    pdf = command == "page" or (command == "read" and body.startswith(b"%PDF-"))
    if pdf or (command == "clipboard" and (root/"second_reader.py").is_file()):
        if command == "page":
            snapshot = decode(run("page", str(page).encode("ascii") + b"\n" + body))
        elif pdf:
            snapshot = decode(run("document", body))
        else:
            snapshot = decode(run("snapshot", body))
        if command == "page":
            if "error" in snapshot:
                return {"error": snapshot["error"]}
            if (type(snapshot.get("page")) is not int or snapshot["page"] != page
                    or type(snapshot.get("pageCount")) is not int or not page <= snapshot["pageCount"] <= 1_000_000
                    or not isinstance(snapshot.get("tables", []), list)
                    or any(not isinstance(t, dict) or t.get("source") != "pdf" or t.get("page") != page
                           for t in snapshot.get("tables", []))):
                raise ValueError("Invalid PDF page")
            if not snapshot.get("tables") and not snapshot.get("scanPNG"):
                return skipped_page(snapshot, "The page was blank or could not be rendered.")
            if snapshot.get("skippedPages") != []:
                raise ValueError("Inconsistent PDF page")
        direct = structured.extract(snapshot) if not pdf else None
        if direct and direct.get("tables"):
            return direct_result(direct)
        if "clipboardHTML" in snapshot or snapshot.get("clipboardHTMLUnavailable"):
            # A declined selection must not be replaced by a parallel text layer.
            if "scanPNG" not in snapshot:
                return {"error":"Couldn’t confirm the visible cells. Capture just the table as a screenshot."}
            snapshot = {"scanPNG":snapshot["scanPNG"]}
        snapshot.pop("clipboardHTML",None)
        snapshot.pop("clipboardTSV",None)
        if snapshot.get("tables"):
            return direct_result(snapshot)
        if "scanPNG" not in snapshot:
            return {"error":snapshot.get("error") or "Copy a table, picture or PDF first."}
        body = base64.b64decode(snapshot["scanPNG"],validate=True)
        command = "read"
    if command == "convert":
        request = json.loads(body)
        sizes = redacted = None
        inferred = None
        if isinstance(request,dict) and "cells" in request:
            rows = request.get("cells")
            if (not isinstance(rows,list) or not rows or not isinstance(rows[0],list)
                    or not rows[0] or len(rows)*len(rows[0]) > 30000
                    or not all(isinstance(row,list) and len(row)==len(rows[0])
                               and all(isinstance(s,str) for s in row) for row in rows)):
                return {"error":"Check the size and shape of the table."}
            sizes = request.pop("blockHeights",None)
            redacted = request.pop("redacted",None)
            request.pop("rowModes",None)
            request.pop("columnModes",None)
            if "confirmedFormats" in request and request.get("numbers") != "automatic":
                raise ValueError("Column choices require Automatic mode")
            if request.get("numbers") == "automatic":
                inferred = finance.hints(rows, sizes, redacted)
                if "confirmedFormats" in request:
                    inferred = finance.confirmed_formats(rows, inferred, request.pop("confirmedFormats"), sizes, redacted)
                request["cells"] = finance.conversion_cells(rows, inferred)
                request.update({k:v for k,v in inferred.items() if k in ("rowModes","columnModes")})
            body = json.dumps(request,ensure_ascii=False).encode()
        converted = decode(run("convert",body))
        if not isinstance(converted.get("values"), list):
            return converted
        # Validate the final Excel values in every mode, including user overrides.
        reports = finance.validate_converted(rows, converted["values"], converted["percent"],
                                             request["numbers"], sizes, redacted, inferred=inferred)
        converted["reports"] = reports
        if request["numbers"] == "automatic":
            converted["ambiguous"] = sum(len(report["ambiguous"]) for report in reports)
        return converted
    if command == "clipboard":
        return decode(run("clipboard",body))
    if command != "read":
        return {"error":"Choose a supported input method."}

    small_png = (len(body)>24 and body.startswith(b"\x89PNG\r\n\x1a\n")
                 and max(struct.unpack(">II",body[16:24]))<=800)
    # A previous request may be finishing preparation. Wait only out of
    # spare time, after capture, without reading the clipboard again.
    if _preparing.locked():
        spare = remaining() - PRIMARY_MIN - FALLBACK_RESERVE - (ENLARGE_LIMIT if small_png else 0)
        if spare > 0 and _preparing.acquire(timeout=min(.60, spare)):
            _preparing.release()

    # Only Vision consumes an enlargement. Skip it during background preparation.
    fallback = _preparing.locked()
    enlarged = b""
    scale_failed = False
    if not fallback and small_png:
        try:
            enlarged = subprocess.run([sys.executable,"-I","-B","-S",str(root/"fast_layout.py"),"--enlarge"],
                input=body, capture_output=True, check=True, timeout=min(ENLARGE_LIMIT, remaining()*.10)).stdout
        except (OSError,subprocess.SubprocessError):
            # A skipped scale decision can change the number of grids and
            # their row assignments. Allow a native read, but require review.
            scale_failed = True
    try:
        fallback = fallback or _preparing.locked()
        if fallback:
            raise subprocess.TimeoutExpired("read", timeout)
        raw = run("read", enlarged or body)
        result = decode(raw)
        # Both readers use the enlarged image for a tiny single table. For
        # separate grids use the original pixel coordinates for cell cuts.
        if (enlarged and result.get("lines") and struct.unpack(">II", enlarged[16:24])
                == tuple(3*d for d in struct.unpack(">II",body[16:24]))):
            # Map enlarged transcript centers back to the source image.
            result["scanPNG"] = base64.b64encode(body).decode("ascii")
            result["factor"] = 3
            result["preview"] = "data:image/png;base64," + result["scanPNG"]
            result["tables"] = []
            raw = json.dumps(result).encode()
    except subprocess.TimeoutExpired:
        if not (root/"second_reader.py").is_file():
            raise
        if not fallback:
            prepare_vision(root)
            fallback = True
        result = snapshot if snapshot and "tables" in snapshot and "preview" in snapshot else decode(run("normalize",body))
        raw = json.dumps(result).encode()
    add_second_reading(root, result, raw, deadline)
    preparing = fallback and _preparing.locked()
    for table in result.get("tables", []):
        if scale_failed:
            table["layoutWarning"] = True
        if fallback:
            # The service knows whether Vision ran, even if a partial
            # response from the second reader omitted the fallback flag.
            table["fallback"] = True
            if preparing:
                table["visionPreparing"] = True
    # Report preparation only if it still overlaps the fallback response.
    # An unlocked worker does not prove that Vision started successfully.
    if preparing and result.get("tables") == []:
        message = "Apple Vision was still preparing on this Mac. No table was found. Try again in a few minutes."
        if page is not None and snapshot:
            return dict(skipped_page(snapshot, message), visionPreparing=True)
        return {"error": message}
    if snapshot and snapshot.get("pageCount"):
        # OCR returns only the rendered crop. Recover its source page from the
        # trusted snapshot so that page numbers survive both reader fallbacks.
        if not result.get("tables"):
            if page is not None:
                return skipped_page(snapshot, "Couldn’t locate a table on this page.")
            return {"error": "No table found on the first PDF page. Use Open file to select pages."}
        if sum(len(row) for t in result["tables"] for row in t["cells"]) > 30_000:
            return {"error": "Select fewer than 30,000 cells."}
        result.update(page=snapshot["page"], pageCount=snapshot["pageCount"],
                      skippedPages=snapshot["skippedPages"])
        for t in result["tables"]:
            t.update(page=result["page"], source="pdf-ocr")
            if result["skippedPages"]:
                t["skippedPages"] = result["skippedPages"]
    if result.get("tables") == []:
        return {"error":"Couldn’t locate the cells. Try a tighter crop of one table."}
    return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # URLs contain the local secret. Never log them or the request body.

    def reply(self, code, data, mime="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def send_error(self, code, message=None, explain=None):
        # Never echo malformed requests or underlying exception messages.
        self.reply(code, json.dumps({"error": self.responses[code][0]}).encode())

    def parse_request(self):
        if not super().parse_request():
            return False
        if (self.headers.get_all("Host") != [self.server.host]
                or not self.path.startswith("/") or self.requestline.split()[1].startswith("//")):
            self.send_error(403)
            return False
        return True

    def do_GET(self):
        path, _, query = self.path.partition("?")
        entry = re.fullmatch(r"/([a-f0-9]{64})/taskpane\.html", path)
        if entry and hmac.compare_digest(entry[1], self.server.token):
            if parse_qs(query, keep_blank_values=True).get("source") not in (None, ["clipboard"], ["file"]):
                return self.send_error(404)
            parts = ("taskpane.html",)
        else:
            parts = PUBLIC_ASSETS.get(path)
            if parts is None:
                return self.send_error(404)
        try:
            data = _read_asset(self.server.root, parts)
        except OSError:
            return self.send_error(404)
        self.reply(200, data, MIME[parts[-1].rsplit(".", 1)[1]])

    do_HEAD = do_GET

    def do_POST(self):
        tokens = self.headers.get_all("X-LocalTable-Token", [])
        if (self.headers.get_all("Origin") != ["https://" + self.server.host]
                or len(tokens) != 1 or not tokens[0].isascii()
                or not hmac.compare_digest(tokens[0], self.server.token)):
            return self.send_error(403)
        if self.path not in LIMITS:
            return self.send_error(404)
        pages = self.headers.get_all("X-LocalTable-Page", [])
        if self.path == "/api/page":
            if len(pages) != 1 or not re.fullmatch(r"[1-9][0-9]{0,5}|1000000", pages[0]):
                return self.send_error(400)
        elif pages:
            return self.send_error(400)
        sizes = self.headers.get_all("Content-Length", ["0"])
        if ("Transfer-Encoding" in self.headers or len(sizes) != 1
                or not re.fullmatch("[0-9]{1,10}", sizes[0])):
            return self.send_error(400)
        size = int(sizes[0])
        if size > LIMITS[self.path]:
            return self.send_error(413)
        if not size and LIMITS[self.path]:
            return self.send_error(400)
        if self.path == "/api/status":
            status = {"preparing":_preparing.locked()}
            warning = optional_reader(self.server.root).warning
            if warning:
                status["thirdReaderWarning"] = warning
            return self.reply(200, json.dumps(status).encode())
        if not self.server.workers.acquire(blocking=False):
            return self.send_error(503)
        try:
            body = self.rfile.read(size)
            if len(body) != size:
                return self.send_error(400)
            try:
                payload = execute(self.server.root, self.path[5:], body, self.server.worker_timeout,
                                  page=int(pages[0]) if pages else None)
            except subprocess.TimeoutExpired:
                return self.send_error(504)
            except (OSError, subprocess.CalledProcessError, ValueError, RecursionError):
                return self.send_error(502)
            self.reply(200, json.dumps(payload, separators=(",", ":")).encode())
        finally:
            self.server.workers.release()


class LocalServer(ThreadingHTTPServer):
    request_queue_size = 16
    worker_timeout = SCAN_SECONDS

    def __init__(self, root, port=PORT):
        self.root = Path(root).resolve()
        self.token = (self.root / "token").read_text("ascii").strip()
        if not re.fullmatch("[a-f0-9]{64}", self.token):
            raise ValueError("Invalid LocalTable token")
        optional_reader(self.root).refresh()
        self.tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.tls.minimum_version = ssl.TLSVersion.TLSv1_2
        self.tls.load_cert_chain(self.root / "localhost.pem", self.root / "localhost.key")
        self.slots = threading.BoundedSemaphore(12)
        self.workers = threading.BoundedSemaphore(2)
        super().__init__(("127.0.0.1", port), Handler)
        self.host = "localhost:" + str(self.server_address[1])

    # Avoid the reverse-DNS lookup in HTTPServer.server_bind.
    server_bind = socketserver.TCPServer.server_bind

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        # Bound TLS handshakes independently so one slow connection cannot
        # block all other requests or allocate unlimited worker threads.
        try:
            request.settimeout(15)
            with self.tls.wrap_socket(request, server_side=True) as secure:
                self.finish_request(secure, client_address)
                secure.shutdown(socket.SHUT_WR)
        except OSError:
            pass  # Aborted WebKit requests and TLS errors carry no diagnostics to disk.
        finally:
            request.close()
            self.slots.release()


if __name__ == "__main__":
    with LocalServer(Path(__file__).parent) as server:
        server.serve_forever()
