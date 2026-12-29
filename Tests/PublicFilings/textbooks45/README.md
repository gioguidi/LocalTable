# Public classroom tables, collection 45

**16 tables from 16 pages of 10 new public PDFs contain 303 numeric targets, including 26 negatives and 27 percentages.** The 144 dpi crops cover valuation, journals, financial statements, inventory, and cash budgeting. The sources are digital. Four NYU chapters contribute 148 targets, and three Nigerian exam papers contribute 124. Results will be sensitive to those layouts and cannot establish performance on paper scans.

| Cases | Source | Local file | PDF pages | Targets |
| --- | --- | --- | --- | ---: |
| 001, 006 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 11](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch11.pdf) | `v1.pdf` | 5, 51 | 35 |
| 002 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 14](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch14.pdf) | `v2.pdf` | 22 | 27 |
| 003 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 18](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch18.pdf) | `v3.pdf` | 31 | 27 |
| 004, 005 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 16](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch16.pdf) | `v4.pdf` | 12, 13 | 59 |
| 007 | [NCERT, Accountancy I, ch. 3](https://ncert.nic.in/textbook/pdf/leac103.pdf) | `n1.pdf` | 33 | 6 |
| 008 | [NCERT, Accountancy I, ch. 4](https://ncert.nic.in/textbook/pdf/leac104.pdf) | `n2.pdf` | 7 | 9 |
| 009 | [NCERT, Accountancy II, ch. 1](https://ncert.nic.in/textbook/pdf/leac201.pdf) | `n3.pdf` | 60 | 16 |
| 010, 011 | [ICAN Nigeria, Foundation Level, November 2024](https://icanig.org/students/documents/NOV_2024_PATHFINDER-FOUNDATION_LEVEL.pdf) | `i1.pdf` | 26, 31 | 20 |
| 012, 013, 014 | [ICAN Nigeria, Foundation Level, May 2024](https://icanig.org/students/documents/MAY_2024_PATHFINDER_FOUNDATION_LEVEL.pdf) | `i2.pdf` | 16, 30, 49 | 58 |
| 015, 016 | [ICAN Nigeria, Foundation Level, May 2025](https://icanig.org/students/documents/20251_PATHFINDER-FOUND_LEVEL.pdf) | `i3.pdf` | 11, 36 | 46 |

## Selection and validation

We chose one crop per selected page from [278 candidates](../textbooks39/test_textbooks39.py), varying the number of columns and the use of rules, titles, and watermarks. No OCR results informed selection or annotation. The [tests](test_textbooks45.py) check source hashes, word positions, printed symbols, and accounting relationships. The overlap screen found no duplicate image, source URL, identical or scaled target sequence, or matching rows above the thresholds across 5,907 previous images and 5,396 structured references through collection 44. Related exercises can still share figures.

We checked all 16 grids visually. A separate PDFKit pass matched the unordered digit groups in every crop. Both PDFKit and Poppler use the source text layer. A second reviewer independently confirmed all 88 numeric targets in 002, 008, 013, and 014 from the images.

- The [locator conventions](../textbooks40/README.md) keep years and journal identifiers as labels. In 005, `headingSpan` marks the shared heading over gains and losses. In 009, two ruled label columns are empty throughout the excerpt. The [scorer](../independent.py) treats 11 dashes as text
- In 014 the printed September net exceeds inflows minus outflows by 2,500. The printed closing balance falls 2,000 below opening balance plus printed net. The reference preserves both discrepancies

## Rebuild offline

Save the linked PDFs under the listed filenames in `dist/textbooks45-sources/`. Run from the repository root with Python 3.13 and Poppler 26.12.0. Use a new output directory. Keep PDFs, crops, and reference text outside Git.

```sh
tests=Tests/PublicFilings/textbooks45
work=dist/textbook45-test
sources=dist/textbooks45-sources
python3.13 -IBS "$tests/rebuild.py" textbook-test --sources "$sources" --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS "$tests/test_textbooks45.py" --work "$work" --sources "$sources"
```

Append `--prior dist/benchmarks` to the final command if the historical archive is available. Otherwise the tests compare against available references in repository manifests. Both local rebuilds matched all 18 lock entries. The SHA-256 digest of `LOCK.sha256` is `6ba56ca87ffe183146d34564e59e23f199b85e975965c89e933ccd2b8f156a68`. Changed PDFs or renderer versions may change the output.
