"""Small ruled tables with synthetic ink and known observation centers."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

PANE = Path(__file__).resolve().parent
sys.path[:0] = [str(PANE), str(PANE.parent / "dist/pane/stage/ocr-vendor")]
from PIL import Image
import body_grid
import second_reader


def sample(skew=0):
    image = Image.new("L", (480, 246), 255)
    for y in (40, 100):
        image.paste(0, (0, y, 480, y + 1))
    image.paste(0, (180, 70, 480, 71))
    for x, y in [(180, 40), (280, 70), (380, 70)]:
        image.paste(0, (x, y, x + 1, 246))
    lines = [
        ("Output", 240, 12),
        ("(units)", 240, 30),
        ("Product", 90, 70),
        ("Fiscal year", 330, 54),
        ("2019", 230, 86),
        ("2020", 330, 86),
        ("2021", 430, 86),
        ("Total:", 60, 112),
    ]
    for i, y in enumerate((131, 161, 191, 221)):
        lines.append((f"Type {i}", 82, y))
        for j, x in enumerate((230, 330, 430)):
            lines.append((str(120 + i + j), x, y))
            for offset in (-10, 0, 10):
                image.paste(0, (x + offset, y - 5, x + offset + 4, y + 6))
    if skew:
        image = image.transform(
            image.size,
            Image.Transform.AFFINE,
            (1, skew, -skew * 123, -skew, 1, skew * 240),
            fillcolor=255,
        )
        lines = [(s, round(x - skew * (y - 123)), round(y + skew * (x - 240))) for s, x, y in lines]
    return image, dict(tables=[dict(cells=[["", ""]], estimated=True, boxes=[])], lines=lines)


class BodyGridTests(unittest.TestCase):
    def test_partial_dividers_tilt_sections_and_order(self):
        for tilt in (0, 0.012, -0.012):
            with self.subTest(tilt=tilt):
                image, data = sample(tilt)
                data["lines"].reverse()
                old = deepcopy(data)
                grid = body_grid.propose(image, data)
                self.assertEqual(data, old)
                self.assertTrue(grid["layoutWarning"] and grid["recovered"])
                self.assertEqual(
                    grid["cells"][2:6],
                    [
                        ["Product", "Fiscal year", "", ""],
                        ["", "2019", "2020", "2021"],
                        ["Total:", "", "", ""],
                        ["Type 0", "120", "121", "122"],
                    ],
                )
                self.assertEqual(grid["cells"][-1], ["Type 3", "123", "124", "125"])
                self.assertIsNone(grid["boxes"][2][2])
                self.assertIsNone(grid["boxes"][3][0])

    def test_wrong_grid_has_no_effect_on_cell_locations(self):
        image, data = sample()
        first = body_grid.propose(image, data)
        data["tables"][0]["cells"] = [[""] * 7] * 20
        self.assertEqual(body_grid.propose(image, data), first)

    def test_no_guessing_from_an_ambiguous_crop(self):
        image, data = sample()
        for extra in [("300", 230, 127), ("outside", -2, 144)]:
            self.assertIsNone(body_grid.propose(image, dict(data, lines=data["lines"] + [extra])))
        self.assertIsNone(body_grid.propose(image, dict(data, factor=3)))
        self.assertIsNone(body_grid.propose(image, dict(data, tables=data["tables"] * 2)))
        self.assertIsNone(body_grid.propose(Image.new("L", image.size, 255), data))

    def test_crossed_digit_and_two_title_fragments(self):
        image, data = sample()
        data["lineRects"] = [[x - 12, y - 5, x + 12, y + 5] for _, x, y in data["lines"]]
        self.assertIsNotNone(body_grid.propose(image, data))
        crossed = deepcopy(data)
        crossed["lineRects"][-1][0] = 330
        self.assertIsNone(body_grid.propose(image, crossed))
        data["lines"].append(("2021", 400, 12))
        data["lineRects"].append([380, 6, 420, 18])
        self.assertIsNone(body_grid.propose(image, data))

    def test_without_rectangle_evidence_a_title_is_required(self):
        image, data = sample()
        data["lines"] = data["lines"][2:]
        self.assertIsNone(body_grid.propose(image, data))
        image, data = sample()
        image.paste(255, (378, 64, 383, 246))
        self.assertIsNone(body_grid.propose(image, data))

    def test_no_title_needs_printed_headings_and_a_row_conflict(self):
        image, data = sample()
        data["lines"] = data["lines"][2:]
        data["lineRects"] = [[x - 12, y - 5, x + 12, y + 5] for _, x, y in data["lines"]]
        data["tables"][0]["cells"] = [["", "2019", "2020", "2021"]]
        grid = body_grid.propose(image, data)
        self.assertEqual(grid["cells"][1], ["", "2019", "2020", "2021"])
        for key in ("lines", "lineRects"):
            del data[key][3]
        self.assertIsNone(body_grid.propose(image, data))

    def test_reject_native_only_amount_on_untitled_table(self):
        image, data = sample()
        data["lines"] = data["lines"][2:]
        data["lineRects"] = [[x - 12, y - 5, x + 12, y + 5] for _, x, y in data["lines"]]
        data["tables"][0]["cells"] = [["", "2019", "2020", "2021"], ["", "-120", "121", "122"]]
        self.assertIsNone(body_grid.propose(image, data))

    def test_distinct_unit_labels_stay_separate(self):
        image, data = sample()
        data["lines"][1] = ("(in", 130, 31)
        data["lines"].append(("units)", 170, 29))
        data["lineRects"] = [[x - 12, y - 5, x + 12, y + 5] for _, x, y in data["lines"]]
        grid = body_grid.propose(image, data)
        self.assertEqual(grid["cells"][1][0], "(in units)")
        data["lines"][1] = ("(USD)", 130, 31)
        data["lines"][-1] = ("(EUR)", 170, 29)
        self.assertIsNone(body_grid.propose(image, data))

    def test_two_value_columns_with_visible_rules(self):
        image, data = sample()
        image = image.crop((0, 0, 379, 246))
        data["lines"] = [line for line in data["lines"] if line[1] < image.width]
        data["lineRects"] = [[x - 12, y - 5, x + 12, y + 5] for _, x, y in data["lines"]]
        grid = body_grid.propose(image, data)
        self.assertEqual(grid["cells"][-1], ["Type 3", "123", "124"])
        data["lines"][7] = ("continued prose", 60, 112)
        self.assertIsNone(body_grid.propose(image, data))

    def test_separate_subheadings_for_numbered_columns(self):
        image, data = sample()
        image.paste(255, (181, 41, 480, 99))
        for x in (280, 380):
            image.paste(0, (x, 40, x + 1, 100))
        data["lines"] = [t for t in data["lines"] if t[2] not in (54, 86)]
        for col, x in enumerate((230, 330, 430), 1):
            data["lines"].extend([(str(2018 + col), x, 55), (f"({col})", x, 86)])
        grid = body_grid.propose(image, data)
        self.assertEqual(
            grid["cells"][2:4], [["Product", "2019", "2020", "2021"], ["", "(1)", "(2)", "(3)"]]
        )

    def test_never_rebuild_over_a_mask(self):
        image, data = sample()
        data["tables"][0]["redacted"] = ["0:0"]
        self.assertIsNone(body_grid.propose(image, data))
        del data["tables"][0]["redacted"]
        image.paste(0, (266, 128, 304, 137))
        self.assertIsNone(body_grid.propose(image, data))

    def test_matching_dimensions_keep_existing_grid(self):
        image, data = sample()
        grid = body_grid.propose(image, data)
        data["tables"][0]["cells"] = grid["cells"]
        self.assertIsNone(body_grid.propose(image, data))

    def test_supported_grid_skips_legacy_repairs(self):
        image, data = sample()
        with patch.object(second_reader.geometry, "recover", side_effect=AssertionError):
            tables, evidence, allow_revision = second_reader._layout(image, data, float("inf"))
        self.assertTrue(tables[0]["layoutWarning"])
        self.assertIsNone(evidence)
        self.assertFalse(allow_revision)


if __name__ == "__main__":
    unittest.main()
