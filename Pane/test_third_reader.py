"""Unit checks: python3.13 -I -B -S Pane/test_third_reader.py

Optional on-device benchmark: add --benchmark /path/to/installed/LocalTable
to exercise real isolated imports against the bundled synthetic inputs.
"""
import argparse
import base64
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

PANE = Path(__file__).resolve().parent
sys.path.insert(0, str(PANE))
import setup_third_reader
import third_reader


class ThirdReaderTests(unittest.TestCase):
    def test_disabled(self):
        with patch.object(third_reader, "available", return_value=False), \
                patch.object(subprocess, "run") as worker:
            self.assertEqual(third_reader.confirm({"A": "test"}, time.monotonic()+5), {})
            worker.assert_not_called()

    @patch.object(third_reader, "available", return_value=True)
    def test_bounds_and_keys(self, _):
        payload = ["0", "", None] + ["x"] * (third_reader.MAX_CROPS - 3)
        results = subprocess.CompletedProcess([], 0, stdout=json.dumps(payload).encode())
        with patch.object(subprocess, "run", return_value=results) as worker:
            inputs = {(4, str(i)): "eA==" for i in range(100)}
            output = third_reader.confirm(inputs, time.monotonic()+5)
            self.assertEqual(output[(4, "0")], "0")
            self.assertNotIn((4, "1"), output)
            self.assertNotIn((4, "2"), output)
            self.assertEqual(len(output), third_reader.MAX_CROPS - 2)
            call = worker.call_args.kwargs
            self.assertLessEqual(call["timeout"], third_reader.TIMEOUT)
            self.assertNotIn("4:", str(call["input"]))
            self.assertEqual(json.loads(call["input"]), ["eA=="] * third_reader.MAX_CROPS)
            self.assertEqual(worker.call_args.args[0][:4], [sys.executable, "-I", "-B", "-S"])

    @patch.object(third_reader, "available", return_value=True)
    def test_timeout_and_alignment(self, _):
        with patch.object(subprocess, "run") as worker:
            self.assertEqual(third_reader.confirm({"a": "eA=="}, time.monotonic()-.01), {})
            self.assertEqual(third_reader.confirm({"a": "a"*300_000}, time.monotonic()+5), {})
            worker.assert_not_called()
            worker.side_effect = [subprocess.TimeoutExpired("worker", 1),
                                  subprocess.CompletedProcess([], 0, stdout=b'["1","2"]')]
            for _ in range(2):
                self.assertEqual(third_reader.confirm({"a": "eA=="}, time.monotonic()+5), {})

    def test_offline_setup_rejects_invalid_archive(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(subprocess, "run") as fetch:
            root = Path(tmp)
            (root / setup_third_reader.ASSETS[0][0]).write_bytes(b"bad asset")
            with self.assertRaisesRegex(SystemExit, "Checksum mismatch"):
                setup_third_reader.populate(root / "test", root)
            fetch.assert_not_called()
            self.assertFalse((root / "test/.ready").exists())


class MigrationTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.home = Path(scratch.name)
        self.previous = self.home / "previous"
        self.staged = self.home / "staged"
        self.staged.mkdir()
        self.vendor = self.previous / "third-vendor"
        self.vendor.mkdir(parents=True)
        (self.vendor / ".version").write_text(setup_third_reader.LEGACY_VERSION)
        (self.vendor / "old.so").touch()
        self.ready = self.vendor / ".ready"

    @staticmethod
    def rebuild(vendor, offline, previous):
        vendor.mkdir()
        (vendor / ".version").write_text(setup_third_reader.VERSION)

    def test_legacy_rebuild_preserves_ready(self):
        assets = self.home / "assets"
        for enabled in (False, True):
            stage = self.staged / str(enabled)
            stage.mkdir()
            if enabled:
                self.ready.touch()
            with self.subTest(enabled=enabled), \
                    patch.dict(os.environ, {"LOCALTABLE_THIRD_ASSETS": str(assets)}), \
                    patch.object(setup_third_reader, "populate", side_effect=self.rebuild) as rebuild, \
                    patch.object(setup_third_reader, "verify") as verify:
                setup_third_reader.prepare_upgrade(self.previous, stage)
                self.assertEqual(rebuild.call_args.args[1:], (assets, self.vendor))
                verify.assert_called_once()
                new = stage / "third-vendor"
                self.assertEqual(setup_third_reader.state(new), (setup_third_reader.VERSION, enabled))
                self.assertFalse((new / "old.so").exists())
                self.assertTrue((self.vendor / "old.so").exists())
                self.assertEqual(self.ready.exists(), enabled)

    def test_migration_failure_preserves_live_reader(self):
        self.ready.touch()
        with patch.object(setup_third_reader, "populate", side_effect=self.rebuild), \
                patch.object(setup_third_reader, "verify", side_effect=SystemExit("test failed")), \
                self.assertRaisesRegex(SystemExit, "test failed"):
            setup_third_reader.prepare_upgrade(self.previous, self.staged)
        self.assertEqual(setup_third_reader.state(self.vendor), (setup_third_reader.LEGACY_VERSION, True))
        self.assertEqual(list(self.staged.iterdir()), [])

    def test_current_reader_reuses_assets_when_disabled(self):
        (self.vendor / ".version").write_text(setup_third_reader.VERSION)
        with patch.object(setup_third_reader, "populate") as rebuild, \
                patch.object(setup_third_reader, "verify") as verify:
            setup_third_reader.prepare_upgrade(self.previous, self.staged)
            rebuild.assert_not_called()
            verify.assert_called_once()
            self.assertFalse((self.staged / "third-vendor/.ready").exists())

    def test_unrecognized_or_linked_vendor_rejected(self):
        (self.vendor / ".version").write_text("0" * 64)
        with self.assertRaisesRegex(SystemExit, "Unsupported"):
            setup_third_reader.prepare_upgrade(self.previous, self.staged)
        self.ready.symlink_to(self.home / "outside")
        with self.assertRaisesRegex(SystemExit, "Unrecognized"):
            setup_third_reader.prepare_upgrade(self.previous, self.staged)
        self.assertEqual(list(self.staged.iterdir()), [])

    def test_altered_payload_is_not_executed(self):
        (self.vendor / ".version").write_text(setup_third_reader.VERSION)
        self.ready.touch()
        with patch.object(subprocess, "run") as worker, self.assertRaisesRegex(SystemExit, "pinned release"):
            setup_third_reader.prepare_upgrade(self.previous, self.staged)
        worker.assert_not_called()
        self.assertTrue(self.ready.exists())
        self.assertEqual(list(self.staged.iterdir()), [])

    def test_cli_respects_shared_lock(self):
        import installer
        with installer.setup_lock(self.home), patch.object(Path, "home", return_value=self.home), \
                patch.object(sys, "argv", ["setup_third_reader.py", "--disable"]), \
                patch.object(os, "umask"), patch.object(setup_third_reader, "setup") as run:
            with self.assertRaisesRegex(SystemExit, "Another LocalTable setup"):
                setup_third_reader.main()
            run.assert_not_called()


def benchmark(root):
    """Measure crop transcription, independent of end-to-end extraction and ranking."""
    sys.path[:0] = [str(root), str(root / "ocr-vendor")]
    from PIL import Image
    import fast_layout
    with patch.object(third_reader, "HERE", root), \
            patch.object(third_reader, "VENDOR", root / "third-vendor"), \
            patch.object(third_reader, "MODEL", root / "third-vendor" / third_reader.MODEL.name):
        if not third_reader.available():
            raise SystemExit("The optional model is disabled or missing.")
        samples = []
        skipped = []
        for folder in ("ReaderFixtures", "AutomaticFixtures"):
            for path in sorted((PANE.parent / "Tests" / folder).glob("*.png")):
                truth = json.loads(path.with_suffix(".json").read_bytes())["cells"]
                with Image.open(path) as pic:
                    image = pic.convert("L")
                grids = fast_layout.detect(image)
                if len(grids) != 1 or list(map(len, grids[0])) != list(map(len, truth)):
                    skipped.append(path.stem)
                    continue
                for r, row in enumerate(grids[0]):
                    for c, box in enumerate(row):
                        text = truth[r][c]
                        if not text:
                            continue
                        snippet = image.crop(tuple(box))
                        snippet.thumbnail((384, 96), Image.Resampling.LANCZOS)
                        encoded = BytesIO()
                        snippet.save(encoded, "PNG", compress_level=1)
                        samples.append((text, base64.b64encode(encoded.getvalue()).decode("ascii")))
        matches = errors = abstained = 0
        times = []
        for i in range(0, len(samples), third_reader.MAX_CROPS):
            part = samples[i:i+third_reader.MAX_CROPS]
            start = time.monotonic()
            out = third_reader.confirm({j: png for j, (_, png) in enumerate(part)}, start+2)
            times.append(time.monotonic()-start)
            for j, (text, _) in enumerate(part):
                if j not in out:
                    abstained += 1
                elif text == out[j]:
                    matches += 1
                else:
                    errors += 1
        print("Nonblank synthetic crops", len(samples), "exact", matches, "different", errors,
              "abstentions", abstained, "unmatched layouts skipped", skipped)
        if not times or not matches:
            raise SystemExit("No successful crop readings.")
        print("Seconds per batch (including process startup), mean %.2f, max %.2f" %
              (sum(times) / len(times), max(times)))


if __name__ == "__main__":
    args = argparse.ArgumentParser(add_help=False)
    args.add_argument("--benchmark", type=Path)
    params, rest = args.parse_known_args()
    if params.benchmark:
        benchmark(params.benchmark.resolve())
    else:
        unittest.main(argv=[sys.argv[0]] + rest)
