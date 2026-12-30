# Public classroom tables 46

Eight tables contain 213 numeric targets, including 21 negatives and 18 percentages. Each comes from a different PDF. Four chapters of the same valuation textbook supply 107 targets, and three ICAN reports supply another 100. These are digital page crops at 144 dpi. They test classroom layouts and provide limited evidence about paper scans or unfamiliar publishers.

| Case | Source | Local file | PDF page | Targets |
|---|---|---|---:|---:|
| 001 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 13](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch13.pdf) | `v1.pdf` | 16 | 42 |
| 002 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 19](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch19.pdf) | `v2.pdf` | 40 | 24 |
| 003 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 21](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch21.pdf) | `v3.pdf` | 33 | 11 |
| 004 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 22](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch22.pdf) | `v4.pdf` | 30 | 30 |
| 005 | [NCERT, Accountancy II, ch. 2](https://ncert.nic.in/textbook/pdf/leac202.pdf) | `n1.pdf` | 41 | 6 |
| 006 | [ICAN Nigeria, Foundation Level, November 2023](https://icanig.org/students/documents/NOV_2023_PATHFINDER-FOUNDATION_LEVEL.pdf) | `i1.pdf` | 46 | 53 |
| 007 | [ICAN Nigeria, Foundation Level, May 2023](https://icanig.org/students/documents/MAY_23_PATHFINDER-FOUNDATION.pdf) | `i2.pdf` | 40 | 22 |
| 008 | [ICAN Nigeria, Skills Level, May 2025](https://icanig.org/students/documents/20251_PATHFINDER-%20SKILLS_LEVEL.pdf) | `i3.pdf` | 13 | 25 |

## Selection and validation

We chose one crop per document from [267 candidate pages](../textbooks39/test_textbooks39.py), varying title placement, column counts, and row spacing before running OCR. We visually checked all eight grids. An independent PDFKit pass matched the unordered digit groups in every crop. PDFKit and Poppler both read the PDF text layer.

The [tests](test_textbooks46.py) check source hashes, word positions, accounting relationships, and overlap through collection 45. Across 6,003 prior images and 5,492 prior structured references, we found no duplicate image, repeated source URL, identical or scaled target sequence, or matching rows above the screening thresholds. Related exercises could still share individual figures.

The [locator conventions](../textbooks40/README.md) keep years, quarters, and journal identifiers as labels. Empty spacer lines are omitted. Three cases need special care.

- In 004, displayed cash flows differ from calculations using rounded inputs by up to one cent
- In 006, four-quarter averages fall between quarters. The source prints +375 for year 2 Q1 even though 3,200 minus 2,875 gives 325. The reference keeps +375
- In 008, the 2024 heading spans four columns. The last column contains the 2023 total

## Rebuild offline

Save the linked PDFs under the listed filenames in `dist/textbooks46-sources/`. Run from the repository root with Python 3.13 and Poppler 26.12.0. Use a new output directory. Keep PDFs, crops, and reference text outside Git.

```sh
tests=Tests/PublicFilings/textbooks46
work=dist/textbook46-test
sources=dist/textbooks46-sources
python3.13 -IBS "$tests/rebuild.py" textbook-test --sources "$sources" --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS "$tests/test_textbooks46.py" --work "$work" --sources "$sources"
```

Append `--prior dist/benchmarks` to the final command if the historical archive is available. Otherwise the tests compare against available references in repository manifests. Both local rebuilds matched all 10 lock entries. The SHA-256 digest of `LOCK.sha256` is `1c24661d00d90888160889f7779325d2d4aae7fe67331dbfe444b1696be454b2`. Changed PDFs or renderer versions may change the output.
