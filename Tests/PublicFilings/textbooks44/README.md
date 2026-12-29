# Public classroom tables, collection 44

**70 tables from 64 pages of 18 previously unused PDFs contain 1,268 numeric targets, including 76 negatives and 123 percentages.** The excerpts cover one to six data columns, with sparse trial balances, journals, financial statements, and valuation exercises.

These are 144 dpi crops of digital course materials. They cannot establish accuracy on paper scans. The sample is clustered. Seven NYU chapters contribute 552 targets, and some exercises share layouts or figures. For example, 013 and 014 show an appraisal and its workings. Treating every figure as an independent observation would understate uncertainty.

| Cases | Source | Local file | PDF pages in case order | Numeric targets |
| --- | --- | --- | --- | ---: |
| 001–005 | [South Africa, Accounting, November 2014](https://www.education.gov.za/Portals/0/CD/Computer/Accounting%20Nov%202014%20Eng.pdf) | `s1.pdf` | 8, 11, 12, 15, 16 | 100 |
| 006–008 | [Cambridge IGCSE Accounting 0452/21, May/June 2024](https://www.cambridgeinternational.org/Images/520149-june-2024-question-paper-21.pdf) | `c3.pdf` | 10, 15, 15 | 26 |
| 009–012 | [Cambridge IGCSE Accounting 0985/01, specimen for 2020](https://www.cambridgeinternational.org/Images/519963-2020-specimen-paper-1.pdf) | `c4.pdf` | 5, 8, 8, 9 | 17 |
| 013–014 | [ACCA FM, March/June 2019](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f9/exampapers/fm-2019-marjun-sample-a%20updated.pdf) | `f1.pdf` | 4, 4 | 76 |
| 015–016, 057–060 | [ICAN Nigeria, Foundation Level, May 2022](https://www.icanig.org/students/documents/MAY-2022-PATHFINDER-FOUNDATION-LEVEL.pdf) | `i2.pdf` | 9, 13, 14, 37, 38, 38 | 117 |
| 017–022 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 3](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch3.pdf) | `v5.pdf` | 11, 19, 24, 26, 32, 39 | 132 |
| 023–027 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 10](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch10.pdf) | `v4.pdf` | 23, 24, 26, 31, 19 | 148 |
| 028–033 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 9](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch9.pdf) | `v3.pdf` | 4, 8, 13, 15, 25, 26 | 124 |
| 034 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 6](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch6.pdf) | `v1.pdf` | 22 | 79 |
| 035 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 8](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch8.pdf) | `v2.pdf` | 62 | 15 |
| 036–041 | [ICAN Nigeria, Financial Accounting mock, 2019](https://icanig.org/nacitest/assets/docs/mock/ICAN-A3-FA-MOCK-Qs-2019-V2.pdf) | `i1.pdf` | 7, 9, 10, 14, 16, 18 | 84 |
| 042–043 | [Cambridge IGCSE Accounting 0452/11, May/June 2024](https://www.cambridgeinternational.org/Images/520147-june-2024-question-paper-11.pdf) | `c6.pdf` | 9, 12 | 9 |
| 044–056 | [NCERT, Accountancy II, chapter 6, Cash Flow Statement](https://ncert.nic.in/textbook/pdf/leac206.pdf) | `m1.pdf` | 12, 14, 14, 28, 29, 31, 32, 33, 34, 35, 38, 41, 45 | 183 |
| 061 | [Aswath Damodaran, Applied Corporate Finance, 3rd ed., ch. 12](https://pages.stern.nyu.edu/~adamodar/pdfiles/acf3E/book/ch12.pdf) | `y2.pdf` | 52 | 45 |
| 062 | [Aswath Damodaran, Applied Corporate Finance, 3rd ed., ch. 10](https://pages.stern.nyu.edu/~adamodar/pdfiles/acf3E/book/ch10.pdf) | `y1.pdf` | 19 | 9 |
| 063–067 | [ICAN Nigeria, Financial Accounting, 2021](https://icanig.org/nacitest/assets/docs/pro-study-texts-2021/FA.pdf) | `i3.pdf` | 93, 113, 133, 133, 151 | 72 |
| 068, 070 | [NCERT, Accountancy I, ch. 2, Admission of a Partner](https://ncert.nic.in/textbook/pdf/leac102.pdf) | `m3.pdf` | 11, 22 | 24 |
| 069 | [NCERT, Accountancy II, ch. 5, Accounting Ratios](https://ncert.nic.in/textbook/pdf/leac205.pdf) | `m2.pdf` | 47 | 8 |

## How we chose and checked the tables

The [page screen](../textbooks39/test_textbooks39.py) identified 490 candidate pages across the selected PDFs. We chose crops by hand to vary layouts, units, and print styles. We excluded candidate documents from Georgia and NYU that repeated exercises from collections 27 and 29. No recognition results informed selection or annotation.

The [tests](test_textbooks44.py) check source hashes, crop boundaries, word indices, and selected accounting relationships. A second Poppler extraction compares the sequence of digits, signs, punctuation, and currency symbols in physical or joined line order against each reference. We also checked each rendered crop visually. A second reviewer verified all 46 amounts in 001, 024, 047, and 070, including placement and signs.

A separate one-time check with macOS PDFKit compared the unordered digit groups in each crop. All 70 agreed after accounting for omitted thousands spaces in 042 and 043 and fivefold overprinting in 049 and 050. Both parsers read the same PDF text layer, so visual checks matter. The overlap screen found no duplicate image or source URL, identical or scaled target sequence, or matching rows above its thresholds across 5,607 prior images and 5,096 structured references. Modified exercises can still evade detection.

## Reading the references

- The [locator conventions](../textbooks40/README.md) keep heading tiers, join wrapped labels, and skip empty spacer rows, including the ruled gap in 024. The final row in 029 has a printed year offset and a blank amount. Dates, note numbers, and journal identifiers remain labels. The first column in 034 is a measured percentage
- The grid follows the print even when arithmetic or dates disagree. Both cash balances in 038 appear in the right column, leaving each column 5,700 away from its printed total. In 066 the statement date is July 31 and the capital line says June 30
- The [scorer](../independent.py) treats 68 populated data cells as text. These include 40 dashes, five question marks, three letters, one exercise reference, 12 centered-dot decimals, six amounts with Indian digit grouping, and a malformed percentage in 034. They fall outside the numeric count

## Rebuild offline

Save the linked PDFs under their local filenames in `dist/textbooks44-sources/`. Run from the repository root with Python 3.13 and Poppler 26.12.0. Use a new output directory. Keep source PDFs, cropped images, and reference text outside Git and follow each publisher’s reuse terms.

```sh
tests=Tests/PublicFilings/textbooks44
work=dist/textbook44-test
sources=dist/textbooks44-sources
python3.13 -IBS "$tests/test_textbooks44.py"
python3.13 -IBS "$tests/rebuild.py" textbook-test --sources "$sources" --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS "$tests/test_textbooks44.py" --work "$work" --sources "$sources"
```

Append `--prior dist/benchmarks` to the last command to check the full historical archive if available. Otherwise the tests compare against available references in repository manifests. Both local rebuilds matched all 72 lock entries. The SHA-256 digest of `LOCK.sha256` is `7d9d7e3425516faed16e2916d96222f3b337efa4e4b422854da6bc62e95ca119`. Updated PDFs or renderer versions may change the output.
