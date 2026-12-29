# Public classroom tables, collection 43

**40 tables across 33 pages from 16 previously unused PDFs contain 776 numeric targets, including 57 negatives and 230 percentages.** The 144 dpi crops represent digital course materials. They tell us little about paper scans. Six chapters of one NYU text supply 18 crops and 502 targets. Related examples can share layouts and figures, so a pooled accuracy score gives this textbook considerable weight.

| Cases | Source | Local file | PDF pages in case order | Numeric targets |
| --- | --- | --- | --- | ---: |
| 001 | [MIT OpenCourseWare, Financial Accounting, Fall 2003, Session 4](https://ocw.mit.edu/courses/15-515-financial-accounting-fall-2003/485b11fcec455af0584368c6ff5e83e8_lec4.pdf) | `mb.pdf` | 4 | 10 |
| 002–004 | [ACCA F7, September/December 2017](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f7/exampapers/int/f7-2017-sepdec-a.pdf) | `a5.pdf` | 3, 3, 3 | 35 |
| 005–006 | [ACCA FR, March/June 2019](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f7/exampapers/int/fr-2019-marjun-sample-a.pdf) | `a6.pdf` | 3, 4 | 17 |
| 007–008 | [ACCA F5, September 2016](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f5/exampapers/f5-2016-sep-a.pdf.pdf) | `b1.pdf` | 7, 8 | 26 |
| 009–010 | [ACCA F9, December 2012](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f9/exampapers/December%202012-Answers.pdf) | `b3.pdf` | 2, 2 | 70 |
| 011–013 | [ACCA P4, March/June 2016](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/p4/exampapers/P4%20Hybrid-2016-June-a.pdf) | `c1.pdf` | 3, 3, 4 | 23 |
| 014–015 | [ACCA P4, September/December 2017](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/p4/exampapers/p4-2017-sepdec-hybrid-a.pdf) | `c2.pdf` | 6, 10 | 39 |
| 016–020 | [NCERT, Accountancy I, Chapter 1](https://ncert.nic.in/textbook/pdf/leac101.pdf) | `n1.pdf` | 18, 23, 25, 25, 42 | 37 |
| 021 | [NCERT, Accountancy II, Chapter 3](https://ncert.nic.in/textbook/pdf/leac203.pdf) | `n3.pdf` | 27 | 9 |
| 022 | [Pearson Edexcel WAC11, summer 2017](https://qualifications.pearson.com/content/dam/pdf/International%20Advanced%20Level/Accounting/2015/Exam-materials/WAC11_01_rms_20170816.pdf) | `pc.pdf` | 11 | 8 |
| 023–027 | [Damodaran, Applied Corporate Finance, 3rd ed., ch. 9](https://pages.stern.nyu.edu/~adamodar/pdfiles/acf3E/book/ch9.pdf) | `y9.pdf` | 9, 12, 31, 32, 33 | 180 |
| 028–032 | [Damodaran, Applied Corporate Finance, 3rd ed., ch. 3](https://pages.stern.nyu.edu/~adamodar/pdfiles/acf3E/book/ch3.pdf) | `y3.pdf` | 24, 26, 26, 27, 27 | 84 |
| 033–034 | [Damodaran, Applied Corporate Finance, 3rd ed., ch. 4](https://pages.stern.nyu.edu/~adamodar/pdfiles/acf3E/book/ch4.pdf) | `y4.pdf` | 24, 52 | 50 |
| 035–037 | [Damodaran, Applied Corporate Finance, 3rd ed., ch. 6](https://pages.stern.nyu.edu/~adamodar/pdfiles/acf3E/book/ch6.pdf) | `y6.pdf` | 16, 19, 41 | 65 |
| 038 | [Damodaran, Applied Corporate Finance, 3rd ed., ch. 7](https://pages.stern.nyu.edu/~adamodar/pdfiles/acf3E/book/ch7.pdf) | `y7.pdf` | 34 | 77 |
| 039–040 | [Damodaran, Applied Corporate Finance, 3rd ed., ch. 11](https://pages.stern.nyu.edu/~adamodar/pdfiles/acf3E/book/ch11.pdf) | `y11.pdf` | 22, 30 | 46 |

## How we chose and checked the tables

The [page screen](../textbooks39/test_textbooks39.py) identified 148 candidate pages in these PDFs. We chose excerpts by hand to cover one to seven data columns, ruled and unruled layouts, watermarks, and sparse totals. None of the crops overlap. An early candidate from ACCA F9 June 2014 reused an exercise in collection 39, so we excluded that entire answer paper before freezing the set. We did not run OCR or consult any predictions to select or annotate cases.

- We checked each rendered crop against its grid. The [tests](test_textbooks43.py) also compare the sequence of digits, signs, punctuation, and currency symbols from a separate layout extraction with the indexed words. Both use Poppler, so a shared text-layer error can escape this check
- We checked selected accounting relationships and allowed rounding in the survey percentages. We kept figures as printed, including the annotated entries in 022. The overlap screen found no duplicate image, source URL, identical or scaled target sequence, or matching rows above the thresholds across 5,447 previous images and 4,936 structured references. Modified exercises can still evade detection
- The [locator conventions](../textbooks40/README.md) group wrapped text and omit empty spacer rows. Titles span the grid. In 038, `rankSpan` describes the shared heading over the six response columns. Dates, years, and project identifiers serve as row labels. In 023 and 033 the debt ratios and outcomes are all data columns. In 001 only the two values with a printed percent sign are scored as percentages
- The [scorer](../independent.py) treats 45 populated body cells as text. These include 22 centered-dot decimals, seven amounts in Indian digit grouping, seven amounts with grading annotations, five durations, two dashes, and two `Yes` answers. The numeric count excludes them

## Rebuild offline

Save the linked PDFs under their local filenames in `dist/textbooks43-sources/`. Run from the repository root with Python 3.13 and Poppler 26.12.0. Use a new output directory. Keep PDFs, cropped images, and reference text outside Git.

```sh
tests=Tests/PublicFilings/textbooks43
work=dist/textbook43-test
sources=dist/textbooks43-sources
python3.13 -IBS "$tests/test_textbooks43.py"
python3.13 -IBS "$tests/rebuild.py" textbook-test --sources "$sources" --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS "$tests/test_textbooks43.py" --work "$work" --sources "$sources"
```

Append `--prior dist/benchmarks` to the last command to compare against the full historical archive if available. Otherwise the tests use earlier references available in the repository. Three local rebuilds matched all 42 lock entries. The SHA-256 digest of `LOCK.sha256` is `8ce3b0932886e12536b1daa0634f78cbec8b57d940dd6389332844e894f57286`. Updated PDFs or renderer versions may change the output.
