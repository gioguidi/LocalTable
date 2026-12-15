"""Check one per-user installation using only the bundled example and loopback."""
from http.client import HTTPSConnection, HTTPException
import json
from pathlib import Path
import ssl
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PORT = 43827
ASSETS = ("pane.css", "pane.js", "excel.js", "document.js", "policy.js", "validation.js", "icons/32.png",
          "office/index.js", "office/excel/index.js", "office/excel/lib/excelapis.js",
          "office/excel/lib/officebase.js")
RETRY = "Wait for preparation to finish, then run localtable check or rerun the installer."


class Busy(Exception):
    pass


class Helper:
    def __init__(self, root):
        self.token = (root / "token").read_text("ascii").strip()
        self.deadline = time.monotonic() + 220
        self.tls = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        # Pin only the installation's SSL leaf, even when the system trusts other roots.
        self.tls.verify_flags |= getattr(ssl, "VERIFY_X509_PARTIAL_CHAIN", 0x80000)
        self.tls.load_verify_locations(cafile=str(root / "localhost.pem"))

    def request(self, path, body=None):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise ValueError("The helper check timed out. " + RETRY)
        client = HTTPSConnection("localhost", PORT, timeout=min(25, remaining), context=self.tls)
        try:
            client.request("GET" if body is None else "POST", path, body,
                           {"Origin": f"https://localhost:{PORT}", "X-LocalTable-Token": self.token})
            response = client.getresponse()
            if response.status in (503, 504):
                raise Busy()
            if response.status != 200:
                raise ValueError(f"Local helper returned HTTP {response.status}. Reinstall the sidebar.")
            return response.read()
        finally:
            client.close()


def sample(request, picture, deadline, *, clock=time.monotonic, pause=time.sleep):
    """During a cold start, poll a small status response instead of repeating OCR."""
    start = clock()
    log_at = start
    for attempt in range(2):
        try:
            result = json.loads(request("/api/read", picture))
        except Busy:
            result = {}
        tables = result.get("tables") or []
        if tables and not tables[0].get("fallback"):
            return tables[0]
        if attempt:
            break
        while clock() < deadline:
            if clock() >= log_at:
                print(f"Preparing Apple Vision on this Mac ({int(clock()-start)}s). "
                      "The installer uses a sample picture.", flush=True)
                log_at = clock() + 15
            pause(min(2, max(0, deadline-clock())))
            if clock() >= deadline:
                break
            try:
                if json.loads(request("/api/status", b"")).get("preparing") is False:
                    break
            except Busy:
                continue
        if clock() >= deadline:
            break
    raise ValueError("Apple Vision is not ready. " + RETRY)


def check_conversion(request, grid):
    data = json.dumps({"numbers": "automatic", "cells": grid}).encode()
    converted = json.loads(request("/api/convert", data))
    if (converted["values"][1] != ["Milan", 1250, 750, 0.4] or
            not converted["percent"][1][-1] or len(converted.get("reports", [])) != 1):
        raise ValueError("The helper did not verify number conversion. Reinstall the sidebar.")


def ready(root, helper):
    """Probe the registered service and Swift conversion without starting OCR."""
    from registration import verify
    version = verify(root, HERE / "manifest.xml.in")
    print(f"LocalTable {version} registration, login helper and certificate verified.", flush=True)
    request = helper.request
    for _ in range(20):
        try:
            page = request("/" + helper.token + "/taskpane.html?source=file")
            break
        except ConnectionRefusedError:
            time.sleep(.25)
    else:
        raise ValueError("LocalTable did not start. Rerun the sidebar installer.")
    version_label = f'<small id="version">LocalTable v{version}</small>'.encode()
    if (b"<title>LocalTable</title>" not in page or version_label not in page
            or page != (root / "public/taskpane.html").read_bytes()):
        raise ValueError("Unexpected sidebar page. Reinstall LocalTable.")
    for name in ASSETS:
        if request("/" + name) != (root / "public" / name).read_bytes():
            raise ValueError("Local scripts do not match. Reinstall the sidebar.")
    if not isinstance(json.loads(request("/api/status", b"")).get("preparing"), bool):
        raise ValueError("The LocalTable helper did not return its startup status.")
    check_conversion(request, [["City", "Sales", "Cost", "Margin"], ["Milan", "1250", "750", "40%"]])
    print("Local scripts, styles, and number conversion verified.", flush=True)


def check_sample(helper):
    request = helper.request
    table = sample(request, request("/example.png"), helper.deadline)
    grid = table.get("cells") or []
    checks = table.get("checks") or []
    if (table.get("checkStatus") != "complete" or "decisions" not in table or len(checks) != 5
            or len(checks[1]) != 4 or checks[1][1] != "1250" or
            not all(isinstance(v, str) for row in checks for v in row)):
        raise ValueError("The bundled Tesseract reader did not pass its sample. Reinstall LocalTable.")
    if len(grid) != 5 or grid[1] != ["Milan", "1250", "750", "40%"]:
        raise ValueError("Apple Vision could not verify the sample table. " + RETRY)
    check_conversion(request, grid)
    print("Local HTTPS, Vision, Tesseract, and cell conversion passed.")


def check(root, mode=None):
    if mode not in (None, "--ready", "--sample"):
        raise ValueError("Expected a LocalTable installation and optional --ready or --sample.")
    if mode is None:
        # Install already verifies staging and the copy immediately before launch.
        from integrity import verify_installed
        from third_integrity import WARNING, verify_install
        verify_installed(root, HERE.parent / "dist/pane/stage")
        try:
            enabled = verify_install(root / "third-vendor")
        except (ValueError, OSError) as error:
            raise ValueError(WARNING) from error
        if enabled is not None:
            print("Optional PP-OCRv5 files verified (" + ("enabled" if enabled else "disabled") + ").", flush=True)
    helper = Helper(root)
    if mode != "--sample":
        if mode == "--ready":
            helper.deadline = time.monotonic() + 17
        ready(root, helper)
    if mode != "--ready":
        check_sample(helper)


def run_check(root, mode=None):
    """Offer a specific next step on failure, without running registration or repeating OCR."""
    try:
        check(root, mode)
    except Busy:
        return "LocalTable is busy. " + RETRY
    except (ValueError, OSError, HTTPException, KeyError, IndexError, TypeError, AttributeError) as error:
        # Never recurse into diagnostics during an installer's own --ready or
        # --sample probe. Only inspect the current user's standard profile.
        if mode is None and root == Path.home() / "Library/Application Support/LocalTable":
            import installer
            print("Checking the local setup for a cause…", flush=True)
            home = Path.home()
            try:
                installer.check_mac(home)
                installer.Registration(home, HERE.parent, installer.Mac(home)).diagnose(probe=False)
            except installer.Problem as reason:
                return str(reason)
            except (OSError, ValueError, subprocess.SubprocessError):
                return "Could not inspect the local setup. Check file access and run localtable doctor."
        if isinstance(error, ValueError):
            return str(error)
        return "Could not verify the local helper. Check the installation and retry."


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit("Run localtable check to verify the installation.")
    sys.exit(run_check(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) == 3 else None))
