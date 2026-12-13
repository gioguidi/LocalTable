"""Test only on this Mac. Never reads a worksheet or the clipboard."""
from http.client import HTTPSConnection
from pathlib import Path
import json
import ssl
import sys
import time

root = Path(sys.argv[1])
origin = "https://localhost:43827"
token = (root / "token").read_text("ascii").strip()
tls = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
# Pin the self-signed leaf. The macOS Python 3.9 LibreSSL binding lacks the named constant.
tls.verify_flags |= getattr(ssl, "VERIFY_X509_PARTIAL_CHAIN", 0x80000)
tls.load_verify_locations(cafile=str(root / "localhost.pem"))


def request(path, body=None):
    client = HTTPSConnection("localhost", 43827, timeout=255, context=tls)
    try:
        client.request("GET" if body is None else "POST", path, body,
                       {"Origin": origin, "X-LocalTable-Token": token})
        response = client.getresponse()
        assert response.status == 200, "LocalTable did not respond correctly"
        return response.read()
    finally:
        client.close()


for _ in range(20):
    try:
        page = request("/" + token + "/taskpane.html?source=file")
        break
    except ConnectionRefusedError:
        time.sleep(.25)
else:
    raise SystemExit("LocalTable did not start")
assert b"<title>LocalTable</title>" in page
for name in ("pane.css", "pane.js", "excel.js", "policy.js", "icons/32.png", "office/index.js",
             "office/excel/index.js", "office/excel/lib/excelapis.js", "office/excel/lib/officebase.js"):
    assert request("/" + name) == (root / "public" / name).read_bytes()
print("Local scripts and styles verified. Checking an example picture…", flush=True)
example = request("/example.png")
result = json.loads(request("/api/read", example))
# Keep any first-time Vision preparation in setup. No user image is read.
if result.get("tables", [{}])[0].get("fallback") or "error" in result:
    print("Preparing the Mac’s recognition model with the bundled example…", flush=True)
    for _ in range(24):
        time.sleep(4)
        result = json.loads(request("/api/read", example))
        if result.get("tables") and not result["tables"][0].get("fallback"):
            break
table = result["tables"][0]
grid = table["cells"]
assert "scanPNG" not in result and "boxes" not in table and "lines" not in result
assert not table.get("fallback") and "decisions" in table
assert table.get("checkStatus") == "complete", "The second local reader is unavailable."
assert table["checks"][1][1] == "1250" and all(
    isinstance(value, str) for row in table["checks"] for value in row
), "Check the bundled Tesseract model."
assert len(grid) == 5 and grid[1] == ["Milan", "1250", "750", "40%"]
converted = json.loads(request("/api/convert", json.dumps({"numbers":"automatic", "cells":grid}).encode()))
assert converted["values"][1] == ["Milan", 1250, 750, 0.4] and converted["percent"][1][-1]
print("Local HTTPS, Vision, Tesseract, and cell conversion passed.")
