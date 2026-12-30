"""Run python3 -I -B Pane/test_server.py. Uses a temporary fake worker and TLS leaf."""
import http.client
import importlib.util
import json
from pathlib import Path
import secrets
import ssl
import sys
import subprocess
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import base64

spec = importlib.util.spec_from_file_location("localtable", Path(__file__).with_name("server.py"))
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


class InputRoutingTests(unittest.TestCase):
    def test_column_formats_keep_blocks_separate_and_revalidate_original_cells(self):
        rows = [["Item", "Amount"], ["A", "5,634"], ["B", ""], ["", ""],
                ["Item", "Amount"], ["A", "(2,405)"], ["B", "6,782"]]
        payload = dict(numbers="automatic", cells=rows, blockHeights=[3, 3], redacted=[["2:1"], []],
                       confirmedFormats=[[1, 1, "us"], [5, 1, "italian"]], columnModes=["text", "us"])
        values = [row[:] for row in rows]
        values[1][1], values[5][1] = 5634, -2.405
        with patch.object(server.subprocess, "run") as worker:
            worker.return_value.stdout = json.dumps(dict(values=values, percent=[[False]*2]*7)).encode()
            result = server.execute(Path(__file__).parent, "convert", json.dumps(payload).encode(), 5)
            request = json.loads(worker.call_args.kwargs["input"])
        self.assertEqual(request["cells"], rows)
        self.assertEqual([row[1] for row in request["rowModes"]],
                         ["automatic", "us", "automatic", "automatic", "automatic", "italian", "automatic"])
        self.assertNotIn("columnModes", request)
        self.assertNotIn("confirmedFormats", request)
        self.assertEqual(result["ambiguous"], 1)
        self.assertEqual(result["reports"][1]["ambiguous"], [[2, 1]])
        for report in result["reports"]:
            self.assertNotIn("groupedUS", report)
            self.assertNotIn("balanced", report)

    def test_invalid_column_choices_never_reach_the_worker(self):
        root = Path(__file__).parent
        cells = [["Name", "Value"], ["A", "5,634"], ["B", "4,875"]]
        def convert(points, numbers="automatic", rows=cells, **options):
            data = dict(cells=rows, numbers=numbers, confirmedFormats=points, **options)
            return server.execute(root, "convert", json.dumps(data).encode(), 5)
        choice = [[1, 1, "us"]]
        with patch.object(server.subprocess, "run") as worker:
            for bad in (None, {}, [], ["1:1"], [[1, 1]], [[True, 1, "us"]], [[1, 1.0, "us"]],
                        [[1, -1, "us"]], [[3, 1, "us"]], [[1, 1, "text"]], [[1, 1, "automatic"]],
                        choice*2, choice+[[2, 1, "italian"]]):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    convert(bad)
            for value in ("=1+2", "1,234%", "001,234", "17.5", "1,000,000", "42", "1 234"):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    convert(choice, rows=[cells[0], ["A", value]])
            with self.assertRaises(ValueError):
                convert(choice, numbers="us")
            with self.assertRaises(ValueError):
                convert(choice, rows=[["Label","ID"],cells[1]])
            with self.assertRaises(ValueError):
                convert(choice, rows=[cells[0],["A",""]], redacted=[["1:1"]])
            with self.assertRaises(ValueError):
                convert(choice, rows=[cells[0],["",""],cells[1]], blockHeights=[1,1])
            worker.assert_not_called()

    def test_reviewed_grouping_can_be_overridden_without_erasing_the_warning(self):
        rows = [["Label", "Amount"], ["A", "5,634"]]
        inferred = {"rowModes":[["automatic", "us"]]*2, "groupingReview":{0:[[1, 1]]}}
        selected = server.finance.confirmed_formats(rows, inferred, [[1, 1, "italian"]])
        self.assertEqual(selected["rowModes"][1][1], "italian")
        self.assertEqual(inferred["rowModes"][1][1], "us")
        reports = server.finance.validate_converted(rows, [rows[0], ["A", 5.634]], [[False]*2]*2,
                                                     "automatic", inferred=selected)
        self.assertEqual(reports[0]["groupingReview"], [[1, 1]])

    def test_hidden_columns_do_not_fall_back_to_plain_text(self):
        root = Path(__file__).resolve().parent
        html = b'<table><tr><td>Item<td>Cost<tr><td>Sales<td style="display:table-column">123</table>'
        payload = json.dumps({"clipboardHTML": base64.b64encode(html).decode(),
                              "clipboardTSV": "Item\tCost\nSales\t123"}).encode()
        with patch.object(server.subprocess, "run") as native:
            pasted = server.execute(root, "paste", payload, 5)
            self.assertTrue(pasted["allowImageFallback"])
            native.assert_not_called()
            native.return_value.stdout = payload
            copied = server.execute(root, "clipboard", b"", 5)
            native.assert_called_once()
            for result in (pasted, copied):
                self.assertIn("error", result)
                self.assertNotIn("tables", result)
                self.assertNotIn("123", str(result))

    def test_paste_is_bound_to_event_and_never_reads_clipboard(self):
        source = {"clipboardTSV":"Item\tCost\nSales\t5"}
        with patch.object(server.subprocess, "run") as native:
            def post(payload):
                return server.execute(Path(__file__).parent, "paste", json.dumps(payload).encode(), 5)
            result = post(source)
            self.assertEqual(result["tables"][0]["cells"][1], ["Sales", "5"])
            self.assertTrue(post(dict(source,clipboardHTML="bad"))["allowImageFallback"])
            self.assertIn("error",post(dict(source,private="unexpected")))
            self.assertIn("error",post({"clipboardHTML":123}))
            native.assert_not_called()

    def test_pdf_previews_are_scoped_to_detected_pages(self):
        url = "data:image/png;base64,AAAA"
        data = {"tables":[{"source":"pdf","page":2,"cells":[["Item","Revenue"]]}],
                "pagePreviews":{"1":url,"2":url,"3":"bad"}}
        self.assertEqual(server.direct_result(data)["pagePreviews"],{"2":url})
        data["pagePreviews"]["2"] = "other"
        self.assertNotIn("pagePreviews",server.direct_result(data))

    def test_unavailable_selection_cannot_fall_back_to_unselected_text(self):
        raw = json.dumps({"clipboardHTMLUnavailable":True, "clipboardTSV":"A\tB\nEast\t12",
                          "tables":[{"source":"pdf", "cells":[["East","12"]]}]}).encode()
        with patch.object(server.subprocess,"run") as worker:
            worker.return_value.stdout = raw
            result = server.execute(Path(__file__).resolve().parent,"clipboard",b"",1)
            worker.assert_called_once()
            self.assertNotIn("tables",result)
            self.assertIn("screenshot",result["error"])

    def test_direct_inputs_do_not_start_ocr_or_return_source_data(self):
        markup = b"<table><tr><th>Item</th><th>Cost</th></tr><tr><td>A</td><td>12</td></tr></table>"
        grid = [["Item", "Cost"], ["A", "12"]]
        for source, fields in [
            ("tsv", {"clipboardTSV":"Item\tCost\nA\t12"}),
            ("html", {"clipboardHTML":base64.b64encode(markup).decode()}),
            ("pdf", {"tables":[{"source":"pdf", "cells":grid, "page":2}], "skippedPages":[1]})
        ]:
            cmd, body, action = ("read", b"%PDF-1.4", "document") if source=="pdf" else ("clipboard", b"", "snapshot")
            response = json.dumps(dict(fields, scanPNG="unused", private="unused")).encode()
            with self.subTest(source=source), patch.object(server.subprocess,"run") as worker:
                worker.return_value.stdout = response
                out = server.execute(Path(__file__).resolve().parent, cmd, body, 1)
                worker.assert_called_once()
                self.assertEqual(worker.call_args.args[0][-1],action)
                self.assertNotIn("unused",json.dumps(out))
                table = out["tables"][0]
                self.assertEqual((table["source"],table["cells"],table["checkStatus"]),(source,grid,"direct"))
                if source=="pdf":
                    self.assertEqual((table["page"],table["skippedPages"]),(2,[1]))


class PDFRoutingTests(unittest.TestCase):
    root = Path(__file__).resolve().parent
    body = b"%PDF-1.4"
    grid = [["Region","Sales"],["East","5500"]]
    page = {"page":23, "pageCount":40, "skippedPages":[]}

    def test_metadata_is_private_and_page_is_routed_as_one_index(self):
        table = {"source":"pdf", "page":23, "cells":self.grid}
        responses = [{"pageCount":40, "maxPages":20}, dict(self.page, tables=[table])]
        with patch.object(server.subprocess,"run") as worker:
            worker.side_effect = [subprocess.CompletedProcess([],0,json.dumps(dict(reply, private="secret")).encode())
                                  for reply in responses]
            info = server.execute(self.root,"pdf",self.body,8)
            result = server.execute(self.root,"page",self.body,8,page=23)
            self.assertEqual(info, responses[0])
            self.assertEqual([call.args[0][1:] for call in worker.call_args_list], [["pdf"],["page"]])
            self.assertEqual(worker.call_args_list[0].kwargs["input"], self.body)
            self.assertEqual(worker.call_args_list[1].kwargs["input"], b"23\n"+self.body)
            self.assertNotIn("secret",json.dumps(result))
            self.assertEqual(result["tables"][0]["cells"], self.grid)
            self.assertEqual(result["tables"][0]["checkStatus"], "direct")
            self.assertEqual({k:result[k] for k in self.page}, self.page)

    def test_unsupported_operation_never_starts_a_worker(self):
        with patch.object(server.subprocess, "run") as worker:
            for command in ("", "unknown", "snapshot", "normalize", "document", "recheck"):
                self.assertIn("error", server.execute(self.root, command, b"", 8))
            worker.assert_not_called()

    def test_bad_metadata_mismatched_pages_and_copy_restrictions_fail_closed(self):
        with patch.object(server.subprocess,"run") as worker:
            for number in (True,0,-2,3.0,None,"3"):
                self.assertIn("error",server.execute(self.root,"page",self.body,8,page=number))
            self.assertIn("error",server.execute(self.root,"pdf",b"not a PDF",8))
            worker.assert_not_called()
            for command,payload in [("pdf", {"pageCount":0,"maxPages":20}),
                                    ("page", dict(self.page,page=7)),
                                    ("page", dict(self.page,tables=[{"source":"pdf","page":22}]))]:
                worker.return_value.stdout = json.dumps(payload).encode()
                with self.assertRaises(ValueError):
                    server.execute(self.root,command,self.body,8,page=23)
            worker.return_value.stdout = b'{"error":"Copying denied","private":"secret"}'
            for command in ("pdf","page"):
                self.assertEqual(server.execute(self.root,command,self.body,8,page=23),{"error":"Copying denied"})

    def test_selected_ocr_and_legacy_clipboard_never_lose_source_pages(self):
        def native(cmd, **options):
            command = cmd[1]
            if command == "snapshot":
                result = {"page":1,"pageCount":3,"skippedPages":[2,3],"scanPNG":"cG5n"}
            elif command == "page":
                result = dict(self.page,scanPNG="cG5n")
            else:
                self.assertEqual((command, options["input"]), ("read",b"png"))
                result = {"tables":[{"cells":self.grid}],"preview":"data:image/png;base64,cG5n"}
            return subprocess.CompletedProcess(cmd,0,json.dumps(result).encode())
        with patch.object(server.subprocess,"run",side_effect=native) as worker:
            selected = server.execute(self.root,"page",self.body,8,page=23)
            clipboard = server.execute(self.root,"clipboard",b"",8)
            self.assertEqual([c.args[0][1] for c in worker.call_args_list], ["page","read","snapshot","read"])
        for result,page,skips in [(selected,23,[]),(clipboard,1,[2,3])]:
            self.assertEqual(result["skippedPages"],skips)
            table = result["tables"][0]
            self.assertEqual((table["source"], table["page"]),("pdf-ocr",page))
            self.assertEqual(table.get("skippedPages",[]),skips)

    def test_blank_and_failed_ocr_have_explicit_page_and_no_table(self):
        for jobs in [[dict(self.page,tables=[],skippedPages=[23])],
                     [dict(self.page,scanPNG="cG5n"),{"tables":[]}]]:
            responses = [subprocess.CompletedProcess([],0,json.dumps(x).encode()) for x in jobs]
            with patch.object(server.subprocess,"run",side_effect=responses):
                result = server.execute(self.root,"page",self.body,8,page=23)
            self.assertEqual((result["tables"],result["page"],result["skippedPages"]),([],23,[23]))
            self.assertTrue(result["skipReason"])


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sandbox = tempfile.TemporaryDirectory()
        cls.addClassCleanup(sandbox.cleanup)
        root = Path(sandbox.name)
        cls.token = secrets.token_hex(32)
        (root / "token").write_text(cls.token + "\n")
        (root / "bin").mkdir()
        worker = root / "bin/LocalTableOCR"
        worker.write_text("#!"+sys.executable+" -I\n"+"""
import json, sys, time
payload = sys.stdin.buffer.read()
if payload == b'broken':
    print('private data')
    sys.exit(0)
if payload == b'timeout':
    time.sleep(2)
print(json.dumps({'command': sys.argv[1:], 'size': len(payload)}))
""")
        worker.chmod(0o700)
        public = root / "public"
        (public / "icons").mkdir(parents=True)
        (public / "office/excel/lib").mkdir(parents=True)
        (public / "office/excel/lib/officebase.js").write_bytes(b"office")
        (public / "taskpane.html").write_bytes(b"pane")
        (public / "pane.js").write_bytes(b"script")
        (public / "document.js").write_bytes(b"pdf")
        (public / "example.png").write_bytes(b"example")
        (public / "icons/32.png").write_bytes(b"icon")
        (public / "icons/extra.png").write_bytes(b"unlisted")
        (public / "office/extra.js").write_bytes(b"unlisted")
        (public / "icons/64.png").symlink_to(root / "token")
        (public / "office/excel/lib/excelapis.js").symlink_to(root / "token")
        (public / "icons/leak.png").symlink_to(root / "token")
        (public / "office/link").symlink_to(public)
        cert = root / "localhost.pem"
        subprocess.run([
            "/usr/bin/openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-days", "1", "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost",
            "-addext", "basicConstraints=critical,CA:FALSE", "-addext", "extendedKeyUsage=serverAuth",
            "-out", str(cert), "-keyout", str(root / "localhost.key"),
        ], check=True, capture_output=True)
        cls.context = ssl.create_default_context(cafile=str(cert))
        cls.httpd = server.LocalServer(root, port=0)
        cls.addClassCleanup(cls.httpd.server_close)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.httpd.shutdown)
        cls.port = cls.httpd.server_address[1]
        cls.headers = {"X-LocalTable-Token": cls.token, "Origin": "https://localhost:%d" % cls.port}

    def request(self, path, method="GET", body=None, headers=None):
        client = http.client.HTTPSConnection("localhost", self.port, context=self.context, timeout=5)
        try:
            client.request(method, path, body, headers or {})
            response = client.getresponse()
            return response.status, response.headers, response.read()
        finally:
            client.close()

    def test_pane_and_policy(self):
        self.assertEqual(self.httpd.server_address[0], "127.0.0.1")
        for suffix in ["", "?source=clipboard", "?source=file"]:
            status, headers, body = self.request("/%s/taskpane.html%s" % (self.token, suffix))
            self.assertEqual((status, body), (200, b"pane"))
            self.assertEqual(headers["Referrer-Policy"], "no-referrer")
            self.assertEqual(headers["Cache-Control"], "no-store")
            self.assertNotIn("Access-Control-Allow-Origin", headers)
            self.assertIn("connect-src 'self'", headers["Content-Security-Policy"])
            self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
            self.assertNotIn("http", headers["Content-Security-Policy"])

    def test_public_assets(self):
        for path in ["/pane.js", "/document.js", "/example.png", "/icons/32.png", "/office/excel/lib/officebase.js"]:
            self.assertEqual(self.request(path)[0], 200)
            self.assertEqual(self.request(path, "HEAD")[2], b"")
        self.assertEqual(self.request("/pane.js?v=1")[2], b"script")

    def test_only_shipped_asset_names_reach_the_filesystem(self):
        with patch.object(server.os, "open", wraps=server.os.open) as opened:
            for path in ["/icons/extra.png", "/office/extra.js", "/office/excel//index.js",
                         "/office/" + "directory/" * 100 + "index.js", "/taskpane.html"]:
                for method in ("GET", "HEAD"):
                    self.assertEqual(self.request(path, method)[0], 404, path)
            opened.assert_not_called()

    def test_listed_assets_still_reject_symlinks(self):
        for path in ("/icons/64.png", "/office/excel/lib/excelapis.js"):
            self.assertEqual(self.request(path)[0], 404, path)

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "public").mkdir()
            (root / "public/icons").symlink_to(root)
            (root / "32.png").write_bytes(b"outside")
            with self.assertRaises(OSError):
                server._read_asset(root, server.PUBLIC_ASSETS["/icons/32.png"])

    def test_other_paths(self):
        for path in ["/", "/token", "/taskpane.html", "/office/", "/icons/leak.png",
                     "/office/link/pane.js", "/office/../pane.js", "/office/%2e%2e/pane.js",
                     "/%s/taskpane.html?source=unknown" % self.token,
                     "/%s/taskpane.html?source=file" % ("a" * 64)]:
            self.assertEqual(self.request(path)[0], 404, path)
        self.assertEqual(self.request("/pane.js", headers={"Host": "example.invalid"})[0], 403)

    def test_worker_commands(self):
        for command, body in [("clipboard", b""), ("read", b"\x00\xff"), ("convert", b'{"x":1}')]:
            status, headers, data = self.request("/api/" + command, "POST", body, self.headers)
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(data), {"command": [command], "size": len(body)})
            self.assertNotIn("Access-Control-Allow-Origin", headers)

    def test_pdf_routes_share_private_origin_size_and_page_guards(self):
        payload = b"%PDF-1.4"
        selected = {**self.headers, "X-LocalTable-Page":"3"}
        for path, headers in [("/api/pdf", self.headers), ("/api/page", selected)]:
            self.assertEqual(self.request(path, "POST", payload)[0], 403)
            for header in ("Origin", "X-LocalTable-Token"):
                self.assertEqual(self.request(path, "POST", payload, {**headers,header:"bad"})[0], 403)
            self.assertEqual(self.request(path, "POST", b"", headers)[0], 400)
            over = {**headers, "Content-Length":"80000001"}
            self.assertEqual(self.request(path, "POST", b"", over)[0], 413)
        for header in ("", "0", "01", "+1", "-1", "1,2", "1-3", "1000001", "1.0", "one"):
            request = {**selected, "X-LocalTable-Page":header}
            self.assertEqual(self.request("/api/page", "POST", payload, request)[0], 400)
        duplicate = {**selected, "x-localtable-page":"3"}
        self.assertEqual(self.request("/api/page", "POST", payload, duplicate)[0], 400)
        self.assertEqual(self.request("/api/page", "POST", payload, self.headers)[0], 400)
        self.assertEqual(self.request("/api/read", "POST", payload, selected)[0], 400)
        with patch.object(server, "execute", return_value={"page":3}) as execute:
            status, headers, data = self.request("/api/page", "POST", payload, selected)
            self.assertEqual((status, json.loads(data)), (200, {"page":3}))
            self.assertEqual(headers["Cache-Control"], "no-store")
            self.assertEqual(execute.call_args.args[1:3], ("page", payload))
            self.assertEqual(execute.call_args.kwargs, {"page":3})

    def test_origin_token_and_limits(self):
        self.assertEqual(self.request("/api/paste", "POST", b"{}")[0], 403)
        over = {**self.headers,"Content-Length":"6000001"}
        self.assertEqual(self.request("/api/paste", "POST", b"", over)[0], 413)
        for headers in [{}, {"Origin": "null"}, {"Origin": "https://example.invalid"},
                        {"X-LocalTable-Token": "no"}, {"Host": "127.0.0.1"}]:
            opts = {**self.headers, **headers} if headers else {}
            self.assertEqual(self.request("/api/clipboard", "POST", b"", opts)[0], 403)
        self.assertEqual(self.request("/api/clipboard", "POST", b"x", self.headers)[0], 413)
        self.assertEqual(self.request("/api/read", "POST", b"", self.headers)[0], 400)
        oversized = {**self.headers, "Content-Length": "8000001"}
        self.assertEqual(self.request("/api/convert", "POST", b"", oversized)[0], 413)
        self.assertEqual(self.request("/api/private", "POST", b"", self.headers)[0], 404)

    def test_status_is_private_and_does_not_run_another_scan(self):
        def status(body=b"", headers=None):
            return self.request("/api/status", "POST", body, self.headers if headers is None else headers)
        self.assertEqual(status(headers={})[0],403)
        self.assertEqual(status(b"x")[0],413)
        self.assertEqual(json.loads(status()[2]), {"preparing":False})
        with self.httpd.workers, self.httpd.workers, server._preparing, patch.object(server,"execute") as run:
            code, _, body = status()
            self.assertEqual((code,json.loads(body)),(200,{"preparing":True}))
            run.assert_not_called()

    def test_worker_limits_and_errors(self):
        status, _, data = self.request("/api/read", "POST", b"broken", self.headers)
        self.assertEqual(status, 502)
        self.assertNotIn(b"private", data)
        with self.httpd.workers, self.httpd.workers:
            self.assertEqual(self.request("/api/read", "POST", b"busy", self.headers)[0], 503)
        try:
            self.httpd.worker_timeout = 0.25
            self.assertEqual(self.request("/api/read", "POST", b"timeout", self.headers)[0], 504)
        finally:
            self.httpd.worker_timeout = 180


class DeadlineTests(unittest.TestCase):
    def test_capture_and_timeout_leave_one_shared_budget(self):
        # A synthetic snapshot and a stalled Vision call. Never read a device.
        for capture, budget, left in ((0., 3.20, 4.37), (.3, 3.20, 4.07), (.8, 2.70, 4.07),
                                      (2., 2.10, 3.47), (5.75, .90, .92)):
            with self.subTest(capture=capture):
                self.run_capture(capture, budget, left)

    def run_capture(self, capture, budget, left):
        now = [10.]
        snapshot = {"scanPNG":base64.b64encode(b"synthetic").decode(),
                    "tables":[], "preview":"thumb"}
        def native(cmd, **options):
            if cmd[-1] == "snapshot":
                now[0] += capture
                return subprocess.CompletedProcess(cmd, 0, json.dumps(snapshot).encode())
            self.assertEqual(cmd[-1], "read")
            self.assertAlmostEqual(options["timeout"], budget)
            now[0] += options["timeout"]
            raise subprocess.TimeoutExpired(cmd, options["timeout"])
        def secondary(cmd, raw, env, deadline):
            self.assertAlmostEqual(deadline, 17.75)
            self.assertAlmostEqual(float(env["LOCALTABLE_SCAN_DEADLINE"]), 100. + left)
            # Even a secondary worker that omits its flag must require review.
            return json.dumps({"grids":[{"cells":[["2"]]}],
                               "readings":[{"checks":[["2"]]}]}).encode()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/"second_reader.py").touch()
            with patch.object(server.time, "monotonic", side_effect=lambda: now[0]), \
                    patch.object(server.time, "clock_gettime", return_value=100.), \
                    patch.object(server.subprocess, "run", side_effect=native), \
                    patch.object(server, "_run_secondary", side_effect=secondary), \
                    patch.object(server, "prepare_vision") as warm:
                result = server.execute(root, "clipboard", b"", 180)
        warm.assert_called_once_with(root)
        self.assertTrue(result["tables"][0]["fallback"])
        self.assertNotIn("visionPreparing", result["tables"][0])

    def test_preparation_can_finish_after_capture_without_a_second_snapshot(self):
        png = b"\x89PNG\r\n\x1a\n" + bytes(20)
        for capture, wait, image in ((.1, .6, b"original"), (1.2, .2, b"original"), (1.8, 0, b"original"),
                                     (.45, .2, png), (1.2, 0, png)):
            snapshot = {"scanPNG":base64.b64encode(image).decode(), "tables":[], "preview":"thumb"}
            with self.subTest(capture=capture, wait=wait), patch.object(server, "_preparing") as lock, \
                    patch.object(server.time, "monotonic") as clock, \
                    patch.object(server.subprocess, "run") as worker, \
                    patch.object(server, "_run_secondary", return_value=b"[]") as secondary, \
                    patch.object(server, "prepare_vision") as warm:
                now = [10.]
                clock.side_effect = lambda: now[0]
                lock.locked.side_effect = lambda: not lock.release.called
                def finish(timeout):
                    self.assertAlmostEqual(timeout, wait)
                    now[0] += timeout
                    return True
                lock.acquire.side_effect = finish
                def native(cmd, **options):
                    if cmd[-1] == "snapshot":
                        now[0] += capture
                        return subprocess.CompletedProcess(cmd, 0, json.dumps(snapshot).encode())
                    self.assertEqual(options["input"], image)
                    if cmd[-1] == "--enlarge":
                        now[0] += options["timeout"]
                        return subprocess.CompletedProcess(cmd, 0, b"")
                    self.assertGreaterEqual(17.75 - now[0] - options["timeout"], 4.25 - 1e-8)
                    return subprocess.CompletedProcess(cmd, 0, b'{"scanPNG":"sample","tables":[{"cells":[["2"]]}]}')
                worker.side_effect = native
                result = server.execute(Path(__file__).parent, "clipboard", b"", 8)
                expected = ["snapshot"]
                if wait:
                    expected.extend(["--enlarge", "read"] if image == png else ["read"])
                self.assertEqual([call.args[0][-1] for call in worker.call_args_list], expected)
                self.assertEqual(lock.acquire.call_count, int(bool(wait)))
                self.assertEqual(lock.release.call_count, int(bool(wait)))
                self.assertAlmostEqual(secondary.call_args.args[-1], 17.75)
                warm.assert_not_called()
                if wait:
                    self.assertFalse(result["tables"][0].get("fallback"))

    def test_preparation_start_failure_does_not_disable_future_scans(self):
        root = Path(__file__).parent
        draft = b'{"tables":[{"cells":[["42"]]}]}'
        for error in (RuntimeError, OSError):
            with self.subTest(error=error), patch.object(server.threading.Thread, "start", side_effect=error), \
                    patch.object(server.subprocess, "run") as worker, \
                    patch.object(server, "_run_secondary", return_value=b'{"grids":[{"cells":[["2"]]}],"readings":[{}]}'):
                worker.side_effect = [subprocess.TimeoutExpired("read", 3.2),
                                      subprocess.CompletedProcess([], 0, b'{"tables":[],"scanPNG":"pixels"}'),
                                      subprocess.CompletedProcess([], 0, draft)]
                first = server.execute(root, "read", b"first", 8)["tables"][0]
                self.assertTrue(first["fallback"])
                self.assertNotIn("visionPreparing", first)
                self.assertFalse(server._preparing.locked())
                second = server.execute(root, "read", b"next", 8)["tables"][0]
                self.assertEqual(second["cells"], [["42"]])
                self.assertNotIn("fallback", second)
                self.assertEqual([call.args[0][-1] for call in worker.call_args_list], ["read","normalize","read"])

    def test_slow_native_read_finishes_once_without_starting_preparation(self):
        now = [10.]
        draft = {"scanPNG": "pixels", "tables": [{"cells": [["42"]]}]}

        def native(cmd, **options):
            self.assertEqual(cmd[-1], "read")
            self.assertEqual(options["input"], b"synthetic")
            self.assertAlmostEqual(options["timeout"], 3.2)
            now[0] += 3.1
            return subprocess.CompletedProcess(cmd, 0, json.dumps(draft).encode())

        with patch.object(server.time, "monotonic", side_effect=lambda: now[0]), \
                patch.object(server.subprocess, "run", side_effect=native) as worker, \
                patch.object(server, "prepare_vision") as warm, \
                patch.object(server, "_run_secondary", return_value=b'[{"checks":[["42"]]}]') as secondary:
            result = server.execute(Path(__file__).parent, "read", b"synthetic", 8)
        worker.assert_called_once()
        warm.assert_not_called()
        secondary.assert_called_once()
        self.assertAlmostEqual(secondary.call_args.args[-1], 17.75)
        self.assertEqual(result["tables"][0]["checkStatus"], "complete")

    def test_short_budget_includes_normalization_after_a_stalled_read(self):
        now = [10.]

        def native(cmd, **options):
            if cmd[-1] == "read":
                self.assertAlmostEqual(options["timeout"], .81)
                now[0] += options["timeout"]
                raise subprocess.TimeoutExpired(cmd, options["timeout"])
            self.assertEqual(cmd[-1], "normalize")
            self.assertAlmostEqual(options["timeout"], .4455)
            now[0] += .4
            return subprocess.CompletedProcess(cmd, 0, b'{"tables":[],"scanPNG":"pixels"}')

        with patch.object(server.time, "monotonic", side_effect=lambda: now[0]), \
                patch.object(server.time, "clock_gettime", return_value=100.), \
                patch.object(server.subprocess, "run", side_effect=native) as worker, \
                patch.object(server, "prepare_vision"), \
                patch.object(server, "_run_secondary", return_value=b"[]") as secondary:
            server.execute(Path(__file__).parent, "read", b"synthetic", 2)
        self.assertEqual([call.args[0][-1] for call in worker.call_args_list], ["read", "normalize"])
        secondary.assert_called_once()
        _, _, env, deadline = secondary.call_args.args
        self.assertAlmostEqual(deadline, 11.8)
        self.assertAlmostEqual(float(env["LOCALTABLE_SCAN_DEADLINE"]), 100.41)

    def test_small_image_preparation_overrun_blocks_automatic_write(self):
        png = b"\x89PNG\r\n\x1a\n" + bytes(20)
        for overrun in (False, True):
            def worker(cmd, **kwargs):
                if cmd[-1] == "--enlarge":
                    self.assertLessEqual(kwargs["timeout"], .75)
                    if overrun:
                        raise subprocess.TimeoutExpired(cmd, kwargs["timeout"])
                    return subprocess.CompletedProcess(cmd, 0, stdout=b"")
                self.assertEqual(kwargs["input"], png)
                return subprocess.CompletedProcess(cmd, 0, stdout=b'{"tables":[{"cells":[["23"]]}]}')

            with patch.object(server.subprocess, "run", side_effect=worker):
                data = server.execute(Path("."), "read", png, 8)
            self.assertEqual(bool(data["tables"][0].get("layoutWarning")), overrun)

    def test_preparing_skips_enlargement_and_returns_only_the_current_fallback(self):
        png = b"\x89PNG\r\n\x1a\n" + bytes(20)
        snapshot = dict(scanPNG=base64.b64encode(png).decode(), tables=[], preview="thumb")
        fallback = {"grids":[{"cells":[["2"]], "fallback":True}], "readings":[{"checks":[["2"]]}]}
        with tempfile.TemporaryDirectory() as temp, patch.object(server, "_preparing") as busy, \
                patch.object(server.subprocess, "run") as worker, patch.object(server, "prepare_vision") as warm, \
                patch.object(server, "_run_secondary", return_value=json.dumps(fallback).encode()) as secondary:
            busy.locked.return_value = True
            busy.acquire.return_value = False
            root = Path(temp)
            (root / "second_reader.py").touch()
            worker.return_value.stdout = json.dumps(snapshot).encode()
            result = server.execute(root, "clipboard", b"", 8)
            self.assertTrue(result["tables"][0]["visionPreparing"])
            self.assertNotIn("scanPNG", result)
            secondary.return_value = b"[]"
            error = server.execute(root, "read", png, 8)
            self.assertEqual(set(error), {"error"})
            self.assertIn("Vision was still preparing", error["error"])
            worker.return_value.stdout = json.dumps(dict(snapshot, page=2, pageCount=3, skippedPages=[])).encode()
            page = server.execute(root, "page", b"%PDF-1.4", 8, page=2)
            self.assertTrue(page["visionPreparing"])
            self.assertEqual((page["skippedPages"], page["skipReason"]), ([2], error["error"]))
            self.assertNotIn("preview", page)
            self.assertEqual([call.args[0][-1] for call in worker.call_args_list], ["snapshot", "normalize", "page"])
            warm.assert_not_called()

    def test_stalled_recheck_does_not_hold_open_secondary_pipes(self):
        code = "import subprocess, sys; subprocess.run([sys.executable, '-I', '-c', 'import time; time.sleep(4)'])"
        start = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            server._run_secondary([sys.executable, "-I", "-c", code], b"", {}, start+.35)
        self.assertLess(time.monotonic()-start, 1.5)

    def test_no_budget_keeps_vision_draft_unchecked(self):
        result = {"tables":[{"cells":[["3"]], "boxes":[[None]]}], "scanPNG":"pixels"}
        with patch.object(server, "_run_secondary") as secondary:
            server.add_second_reading(Path("/private/helper"), result, b"", time.monotonic())
        secondary.assert_not_called()
        self.assertEqual(result, {"tables":[{"cells":[["3"]], "checkStatus":"unavailable"}]})


class ReaderTests(unittest.TestCase):
    def sample(self):
        return {"scanPNG": "pixels", "preview": "thumb", "lineRects": [[0,0,9,10]], "tables": [
            {"cells": [["", "A", "0"]], "estimated": False,
             "boxes": [[[1, 2, 25, 50], None, [30, 2, 60, 50]]]},
            {"cells": [["header"]], "estimated": True},
        ]}

    def run_readers(self, result, readings):
        from unittest.mock import patch
        with patch.object(server, "_run_secondary", return_value=json.dumps(readings).encode()) as invoked:
            raw = json.dumps(result).encode()
            server.add_second_reading(Path("/private/helper"), result, raw)
            self.assertEqual(invoked.call_args.args[1], raw)
        self.assertNotIn("lineRects", result)
        self.assertNotIn("scanPNG", result)
        self.assertNotIn("boxes", result["tables"][0])
        self.assertEqual(result["tables"][1]["checkStatus"], "estimated")
        self.assertNotIn("checks", result["tables"][1])
        return result["tables"][0]

    def test_unplaced_print_blocks_a_fully_checked_table(self):
        for text, x, y in (("Units", 48, 5), ("5", 48, 70), ("other", 120, 35)):
            with self.subTest(text=text):
                cells = [["Parts", "200"], ["Labor", "100"]]
                boxes = [[[0,20,50,40],[50,20,100,40]], [[0,40,50,60],[50,40,100,60]]]
                result = {"scanPNG":"pixels", "lines":[[text,x,y]],
                          "tables":[{"cells":cells, "boxes":boxes}]}
                checked = json.dumps([{"checks":cells}]).encode()
                with patch.object(server, "_run_secondary", return_value=checked):
                    server.add_second_reading(Path("/private/helper"), result, json.dumps(result).encode())
                table = result["tables"][0]
                self.assertEqual(table["checkStatus"], "complete")
                self.assertTrue(table["layoutWarning"])
                self.assertEqual(table["cells"], cells)
                self.assertNotIn("lines", result)
                self.assertNotIn("boxes", table)

    def test_native_layout_warning_reaches_worker_and_preserves_row_zero(self):
        cells = [["Parts", "200", "100"]]
        boxes = [[[0,20,50,40],[50,20,100,40],[100,20,150,40]]]
        for index, masked in ((0, False), (0, True), (True, False), (-1, False), (1, False)):
            result = {"scanPNG":"pixels", "lines":[["Title", 40, 10]],
                      "tables":[{"cells":[row[:] for row in cells], "boxes":boxes}]}
            checked = json.dumps([{"checks":cells, "reviewRow":index,
                                   "redacted":["0:1"] if masked else [],
                                   "reviewRowCrop":"data:image/png;base64,iVBORw0KGgo="}]).encode()
            with patch.object(server, "_run_secondary", return_value=checked) as worker:
                server.add_second_reading(Path("/private/helper"), result, json.dumps(result).encode())
            request = json.loads(worker.call_args.args[1])
            self.assertTrue(request["tables"][0]["layoutWarning"])
            self.assertEqual(request["tables"][0]["boxes"], boxes)
            table = result["tables"][0]
            self.assertEqual("reviewRow" in table, type(index) is int and index == 0)
            self.assertEqual("reviewRowCrop" in table, type(index) is int and index == 0 and not masked)
            self.assertNotIn("boxes", table)

    def test_title_alternative_is_a_reversible_break_on_review_only(self):
        for count, lines, mask, warning, valid in (
            (1, ["Income", "and costs"], [], True, True),
            (1, ["Income", "and costs"], ["1:1"], True, False),
            (1, ["Income", "and costs"], [], False, False),
            (True, ["Income", "and costs"], [], True, False),
            (1, ["Income", "and sales"], [], True, False),
            (1, [None, "and costs"], [], True, False),
        ):
            cells = [["Income and costs", "", ""], ["Fees", "40", "30"]]
            result = {"scanPNG": "image", "tables": [{"cells": cells, "layoutWarning": warning}]}
            response = [{"checks": cells, "redacted": mask, "titleOption":{"count":count, "lines":lines}}]
            with patch.object(server, "_run_secondary", return_value=json.dumps(response).encode()):
                server.add_second_reading(Path("/private/helper"), result, json.dumps(result).encode())
            self.assertEqual("titleOption" in result["tables"][0], valid)

    def test_last_row_requires_a_later_valid_index_and_no_mask_for_preview(self):
        cells = [["Parts", "200", "100"], ["Labor", "50", "75"]]
        for last, masked in ((1, False), (1, True), (2, False), (True, False), (0, False)):
            result = {"scanPNG": "image", "tables": [{"cells": cells, "layoutWarning": True}]}
            response = [{"checks": cells, "reviewRow": 0, "reviewLastRow": last,
                         "redacted": ["0:1"] if masked else [],
                         "reviewLastRowCrop": "data:image/png;base64,iVBORw0KGgo="}]
            with patch.object(server, "_run_secondary", return_value=json.dumps(response).encode()):
                server.add_second_reading(Path("/private/helper"), result, json.dumps(result).encode())
            valid = type(last) is int and last == 1
            table = result["tables"][0]
            self.assertEqual("reviewLastRow" in table, valid)
            self.assertEqual("reviewLastRowCrop" in table, valid and not masked)

    def test_allow_blank_corner_but_review_an_empty_first_column(self):
        table = {"cells":[["", "Costs"], ["Parts", "20"]], "boxes":[[[0,10,120,90]]]}
        self.assertFalse(server._unplaced_content(table, [["Costs",80,20], ["—",60,95]]))
        table["cells"][1][0] = ""
        self.assertTrue(server._unplaced_content(table, [["Costs",80,20]]))

    def test_multiple_native_grids_do_not_inherit_other_tables_text(self):
        result = self.sample()
        result["lines"] = [["header", 2, 75]]
        self.assertNotIn("layoutWarning", self.run_readers(result, [None, None]))

    def test_partial_keeps_empty_and_zero_distinct(self):
        table = self.run_readers(self.sample(), [
            {"checks": [["0", None, ""]], "snippets": {"0:0": "snippet"}}, None])
        self.assertEqual(table["checkStatus"], "partial")
        self.assertEqual(table["cells"], [["", "A", "0"]])
        self.assertEqual(table["checks"], [["0", None, ""]])
        self.assertEqual(table["snippets"], {"0:0": "snippet"})

    def test_skip_unaligned_checks(self):
        for data in (None, [[1, "A", "0"]], [["0", "A"]], [[]]):
            table = self.run_readers(self.sample(), [{"checks": data}, None])
            self.assertEqual(table["checkStatus"], "unavailable")
            self.assertNotIn("checks", table)

    def test_no_secondary_when_layout_estimated(self):
        from unittest.mock import patch
        result = {"tables": [{"estimated": True, "cells": [["123"]]}]}
        with patch.object(server, "_run_secondary") as invoked:
            server.add_second_reading(Path("/private/helper"), result, b"")
            invoked.assert_not_called()
        self.assertEqual(result["tables"][0]["checkStatus"], "estimated")

    def test_optional_guard_caches_hashes_and_revokes_on_drift(self):
        import hashlib
        integrity = server.third_integrity
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            guard = server.optional_reader(root)
            vendor = root / "third-vendor"
            self.assertEqual(guard.refresh(),integrity.DISABLED)
            self.assertIsNone(guard.warning)
            vendor.mkdir()
            (vendor / ".version").write_text(integrity.VERSION)
            runtime = vendor / "reader.so"
            runtime.write_bytes(b"reader")
            ready = vendor / ".ready"
            digest = hashlib.sha256(runtime.read_bytes()).hexdigest()
            pin = hashlib.sha256(f"{digest}  reader.so\n".encode()).hexdigest()
            with patch.object(integrity,"UNPACKED_SHA256",pin), \
                    patch.object(integrity,"verify_payload",wraps=integrity.verify_payload) as verify, \
                    patch.object(server,"_run_secondary") as worker, patch("sys.stderr"):
                worker.return_value = b'[{"checks":[["","A","0"]]},null]'
                def scan():
                    result = self.sample()
                    server.add_second_reading(root,result,b"{}")
                    self.assertEqual(result["tables"][0]["checkStatus"],"complete")
                    return result,worker.call_args.args[2][integrity.STAMP_ENV]
                # No optional native loads or warnings for a disabled reader.
                result,proof = scan()
                self.assertEqual(proof,integrity.DISABLED)
                self.assertNotIn("thirdReaderWarning",result)
                verify.assert_not_called()
                ready.touch()
                expected = guard.refresh()
                self.assertNotEqual(expected,integrity.DISABLED)
                for _ in range(2):
                    result,proof = scan()
                    self.assertEqual(proof,expected)
                    self.assertNotIn("thirdReaderWarning",result)
                verify.assert_called_once()
                runtime.write_bytes(b"broken")
                for _ in range(2):
                    result,proof = scan()
                    self.assertEqual(proof,integrity.DISABLED)
                    self.assertEqual(result["thirdReaderWarning"],integrity.WARNING)
                self.assertEqual(verify.call_count,2)
                runtime.write_bytes(b"reader")
                result,proof = scan()
                self.assertNotEqual(proof,integrity.DISABLED)
                self.assertNotIn("thirdReaderWarning",result)
                self.assertEqual(verify.call_count,3)
                ready.unlink()
                result,proof = scan()
                self.assertEqual(proof,integrity.DISABLED)
                self.assertNotIn("thirdReaderWarning",result)

    def test_secondary_failure_preserves_draft(self):
        from unittest.mock import patch
        for problem in (OSError(), subprocess.TimeoutExpired("reader", 1),
                        subprocess.CalledProcessError(1, "reader")):
            result = self.sample()
            with patch.object(server, "_run_secondary", side_effect=problem):
                server.add_second_reading(Path("/private/helper"), result, b"")
            self.assertEqual(result["tables"][0]["checkStatus"], "unavailable")
            self.assertEqual(result["tables"][0]["cells"], [["", "A", "0"]])
            self.assertNotIn("scanPNG", result)
            self.assertNotIn("boxes", result["tables"][0])


if __name__ == "__main__":
    unittest.main()
