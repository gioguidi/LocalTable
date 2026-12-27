"""Audit paper collection 33 and its transcriptions offline without any OCR."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from rebuild import MANIFESTS, SCAN_SETS_33, digest, references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class PaperScanTests(unittest.TestCase):
    prior_root = None

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS["scans33-test"].read_text())
        cls.cases = references(cls.data)

    def test_pinned_inputs_and_dataset_lock(self):
        self.assertEqual(SCAN_SETS_33, ("scans33-test",))
        for filename, expected in {
            "selection.md": "2bcf5cc4148c0f7130ad6cd52374fb902a5279c5552275d11fd6e93a61128e04",
            "order.txt": "586dc1677982cb46a8925e8891d6d29d8e9000b1f4a6ff0c7b88d3d9794c1bfe",
            "scans-test.json": "922d0fbbcba6a4805a7c1cf0e197742fa16ebe4c019291b0d60f0c5c20a4754b",
        }.items():
            self.assertEqual(digest(HERE / filename), expected, filename)

        images = {name + ".png": spec["pngSha256"] for name, spec in self.data["tables"].items()}
        checksums = []
        for filename, obj in (("images.json", images), ("references.json", self.cases)):
            raw = (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode()
            checksums.append(f"{sha256(raw).hexdigest()}  {filename}\n")
        checksums.extend(f"{images[name]}  images/{name}\n" for name in sorted(images))
        self.assertEqual(sha256("".join(checksums).encode()).hexdigest(), self.data["lockSha256"])

    def test_sampling_order_and_exclusions(self):
        entries = [line.split(" ", 1) for line in (HERE / "order.txt").read_text().splitlines()]
        ids = [key for key, _ in entries]
        previous = (HERE.parent / "scans32" / "order.txt").read_text().splitlines()
        self.assertEqual(entries, [row.split(" ", 1) for row in previous[75:]])
        self.assertEqual(len(ids), 79)
        self.assertEqual(len(set(ids)), 79)
        self.assertEqual(len({creator for _, creator in entries}), 79)
        windows = (range(1970, 1981), range(1940, 1950))
        groups = ([0, 0, 0, 1] * 34 + [0] * 18)[75:]
        # One-based positions in order.txt. See README.md for the reasons.
        excluded = {
            1, 2, 3, 5, 8, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 25, 28, 29,
            32, 33, 34, 37, 38, 39, 40, 41, 43, 44, 45, 46,
        }
        reports = self.data["reports"]
        expected = [i for i in range(47) if i + 1 not in excluded]
        self.assertEqual([report["index"] for report in reports.values()], expected)
        for key, report in reports.items():
            index = report["index"]
            identifier, creator = entries[index]
            self.assertEqual(key, identifier.split("-")[1])
            self.assertEqual(report["archiveCreator"], creator)
            self.assertIn(report["archiveYear"], windows[groups[index]])
            self.assertEqual(report["url"], f"https://archive.org/download/{identifier}/{key}.pdf")

    def test_disjoint_from_earlier_paper_sets(self):
        reports = self.data["reports"]
        issuers = {report["issuer"].casefold() for report in reports.values()}
        pdfs = {report["sha256"] for report in reports.values()}
        images = {spec["pngSha256"] for spec in self.data["tables"].values()}
        self.assertEqual((len(issuers), len(pdfs), len(images)), (16, 16, 32))
        prior = [HERE.parent / "archival" / filename for filename in ("scans.json", "field.json")]
        prior.extend(path for group, path in MANIFESTS.items() if group not in SCAN_SETS_33)
        for collection in ("scans27", "scans28", "scans29", "scans31"):
            old = (HERE.parent / collection / "order.txt").read_text().splitlines()
            self.assertTrue(reports.keys().isdisjoint(line.split("-")[1] for line in old))
        for path in prior:
            data = json.loads(path.read_text())
            for key, report in data["reports"].items():
                self.assertNotIn(key, reports)
                self.assertNotIn(report["sha256"], pdfs)
                self.assertNotIn(report.get("issuer", "").casefold(), issuers)
            for spec in data["tables"].values():
                self.assertNotIn(spec["pngSha256"], images)

        if self.prior_root:
            self.check_historical_inputs(images)

    def check_historical_inputs(self, images):
        # Only the input manifests and references are needed.
        roots = ["2.2.0/release", *(f"2.{i}.0/datasets" for i in range(3, 8)),
                 "accuracy-27/datasets", "accuracy-28/datasets", "accuracy-28/replication",
                 "accuracy-29/datasets", "accuracy-210/datasets"]
        hashes, prior = [], []
        for root in roots:
            pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
            for path in (self.prior_root / root).glob(pattern):
                hashes.extend(json.loads(path.read_bytes()).values())
                ref = path.with_name("references.json")
                if ref.is_file():
                    prior.extend((k, v) for k, v in json.loads(ref.read_bytes()).items()
                                 if "headerRows" in v)
        self.assertEqual((len(hashes), len(set(hashes)), len(prior)), (4410, 4410, 3899))
        self.assertTrue(images.isdisjoint(hashes))
        sources = {case["source"] for case in self.cases.values()}
        self.assertTrue(sources.isdisjoint(case["source"] for _, case in prior))

        def signature(case):
            rows = []
            for row in case["cells"][case["headerRows"]:]:
                values = [amount(text) for text in row[case["labelColumns"]:]]
                rows.append(tuple(value[0] for value in values if value and value[0]))
            sequence = tuple(n for row in rows for n in row)
            magnitudes = {tuple(map(abs, row)) for row in rows if len(row) >= 2}
            return sequence, magnitudes

        earlier = [(key, *signature(case)) for key, case in prior]
        for name, case in self.cases.items():
            seq, rows = signature(case)
            for key, old_seq, old_rows in earlier:
                self.assertLess(len(rows & old_rows), 2, (name, key))
                if len(seq) == len(old_seq):
                    matches = sum(x == y for x, y in zip(seq, old_seq, strict=True))
                    self.assertLessEqual(matches * 5, len(seq) * 4, (name, key))

    def test_distinct_pages_and_scoreable_cells(self):
        pages, counts, stats = set(), Counter(), Counter()
        for name, spec in self.data["tables"].items():
            report = name.split("-")[0]
            counts[report] += 1
            pages.add((report, spec["page"]))
            self.assertGreater(min(spec["page"], *spec["crop"]), 0)
            width, height, xppi, yppi = spec["scan"]
            self.assertEqual((xppi, yppi, spec["dpi"]), (200, 200, 160))
            left, top, w, h = spec["crop"]
            self.assertLessEqual((left + w) * xppi, width * spec["dpi"])
            self.assertLessEqual((top + h) * yppi, height * spec["dpi"])
            stats.update(evaluate(self.cases[name], {}))
            self.assertIn(len(self.figures(name)), range(3, 10), name)
        self.assertEqual(counts, {key: 2 for key in self.data["reports"]})
        self.assertEqual(len(pages), 32)
        self.assertEqual(sum(len(self.figures(name)) for name in self.cases), 215)
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (32, 434, 22))
        columns = Counter(len(case["cells"][0]) - case["labelColumns"] for case in self.cases.values())
        self.assertEqual(columns, {2: 26, 3: 4, 4: 1, 5: 1})
        headers = Counter(case["headerRows"] for case in self.cases.values())
        self.assertEqual(headers, {1: 4, 2: 6, 3: 1, 4: 11, 5: 8, 6: 1, 7: 1})

    def figures(self, name):
        case = self.cases[name]
        result = []
        for row in case["cells"][case["headerRows"]:]:
            # Dashes and blanks act as zero only in the arithmetic checks.
            cells = row[case["labelColumns"]:]
            amounts = [0 if cell in ("", "—", "-") else amount(cell)[0] for cell in cells]
            if any(amounts):
                result.append(amounts)
        return result

    def test_subtotals_and_net_amounts(self):
        # Numeric rows are zero-based. Each key gives the start, subtotal, and
        # coefficient for the rows in between (+1 for sums, -1 for deductions).
        subtotals = {
            (0, 2, -1): ("635751-income", "639123-income", "630751-income"),
            (0, 2, 1): ("636646-income", "630723-income", "638875-income"),
            (0, 3, 1): ("639123-assets", "640512-income", "633157-income"),
            (0, 4, 1): (
                "639937-funds", "635751-assets", "638782-assets", "640512-funds",
                "638875-assets", "633157-assets",
            ),
            (0, 5, 1): ("637288-funds", "637457-assets", "636646-assets", "635041-funds"),
            (0, 6, 1): ("635041-income", "630723-funds", "638036-assets"),
            (0, 7, 1): ("630751-assets",),
            (1, 5, 1): ("637457-income", "638036-income"),
            (1, 6, 1): ("637288-income",),
            (2, 6, 1): ("636957-income",),
            (3, 5, 1): ("635751-income", "639123-income", "636646-income", "636957-assets"),
            (3, 7, 1): ("638875-income",),
            (4, 8, 1): ("640512-funds",),
            (5, 7, -1): ("633157-assets",),
            (5, 7, 1): ("635041-funds",),
            (5, 8, 1): ("638875-assets",),
            (6, 8, -1): ("636646-income",),
            (6, 8, 1): ("639123-income",),
        }
        separate = {"638531-regions", "638531-premiums", "638782-income", "639937-assets"}
        self.assertEqual({name for names in subtotals.values() for name in names} | separate,
                         set(self.cases))
        for (start, end, sign), names in subtotals.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(column[start] + sign * sum(column[start + 1:end]), column[end], name)
        for (gross, cost, net), names in {
            (0, 5, 6): ("637457-income", "638036-income"),
            (0, 6, 7): ("637288-income",),
            (1, 6, 7): ("636957-income",),
            (2, 5, 6): ("639123-income", "636646-income"),
            (7, 2, 8): ("638875-income",),  # Loss shown as an unsigned amount.
        }.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(column[gross] - column[cost], column[net], name)
        for column in zip(*self.figures("635751-income"), strict=True):
            self.assertEqual(column[2] + column[5], column[6])
        self.assertEqual(self.figures("637288-income")[-1], self.figures("637288-funds")[0])

    def test_offset_component_columns(self):
        inventory, current, previous = zip(*self.figures("639937-assets"), strict=True)
        self.assertEqual(sum(inventory[1:4]), current[3])
        for column in (current, previous):
            self.assertEqual(sum(column[:5]), column[5])

        components, current, previous = zip(*self.figures("638782-income"), strict=True)
        self.assertEqual(components[0] - components[1], current[2])
        self.assertEqual(components[3] + components[4], current[5])
        for column in (current, previous):
            self.assertEqual(column[2] - column[5], column[6])

        components, current, previous = zip(*self.figures("636957-assets"), strict=True)
        self.assertEqual(components[5] - components[6], current[6])
        for column in (current, previous):
            self.assertEqual(sum(column[:8]), column[8])

        fireco = list(zip(*self.figures("630751-income"), strict=True))
        for components, column in zip(fireco[::2], fireco[1::2], strict=True):
            self.assertEqual(sum(components[3:7]), column[6])
            self.assertEqual(column[2] - column[6], column[7])

    def test_insurance_tables(self):
        # Only premiums and the underwriting result are additive across rows.
        for name in ("638531-regions", "638531-premiums"):
            rows = self.figures(name)
            for column in (0, -1):
                self.assertEqual(sum(row[column] for row in rows[:-1]), rows[-1][column])
        for _, loss, expense, ratio, _ in self.figures("638531-regions"):
            self.assertEqual(loss + expense, ratio)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    args, remainder = parser.parse_known_args()
    PaperScanTests.prior_root = args.prior
    unittest.main(argv=[sys.argv[0], *remainder])
