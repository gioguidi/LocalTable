# Public classroom pilot, collection 40

Eight digital excerpts from eight public accounting PDFs contain **119 scored figures**, including nine negatives and no percentages. They exercise wrapped headings, missing entries, embedded calculations, repeated units, and separate totals. These are digital cases. Five of eight use similar ACCA financial reporting typography, so report results by source as well as by figure.

| Case | Public source | Local file | PDF page | Numeric targets |
| --- | --- | --- | ---: | ---: |
| 001 | [SQA, National 5 Accounting, 2023](https://www.sqa.org.uk/pastpapers/papers/papers/2023/N5_Accounting_QP_2023.pdf) | `sq.pdf` | 8 | 11 |
| 002 | [South Africa, Accounting Paper 1, May/June 2024](https://www.education.gov.za/Portals/0/CD/2024May-June%20papers/Accounting%20P1%20May-June%202024%20Eng.pdf) | `z1.pdf` | 7 | 8 |
| 003 | [ACCA F5 Performance Management, June 2015](https://www.accaglobal.com/content/dam/ACCA_Global/Students/fun/f5/f5-2015-jun-a.pdf) | `a5.pdf` | 4 | 12 |
| 004 | [ACCA F7 Financial Reporting, September/December 2015](https://www.accaglobal.com/content/dam/ACCA_Global/Students/fun/f7/d15_hybrid_F7_a.pdf) | `a7.pdf` | 4 | 20 |
| 005 | [ACCA F7 Financial Reporting, June 2015](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f7/exampapers/int/F7_2015_Jun_A.pdf) | `r1.pdf` | 6 | 15 |
| 006 | [ACCA F7 International, June 2012](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f7/exampapers/int/F7INT_2012_jun_a.pdf) | `r2.pdf` | 4 | 20 |
| 007 | [ACCA F7 Financial Reporting, March/June 2016](https://www.accaglobal.com/content/dam/ACCA_Global/Students/fun/f7/j16_hybrid_F7_q.pdf.pdf) | `r3.pdf` | 4 | 16 |
| 008 | [ACCA F7 Financial Reporting, December 2014](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f7/exampapers/int/D14_F7INT_Qns.pdf) | `r4.pdf` | 21 | 17 |

## Selection and reference conventions

We chose accessible public sources with usable text layers, excluding companion answers to previously sampled exams. South Africa publishes the formerly confidential paper in its [public archive](https://www.education.gov.za/Curriculum/NationalSeniorCertificate%28NSC%29Examinations/2024MayJuneExamPapers.aspx). The [collection 39 page screen](../textbooks39/test_textbooks39.py) identified 61 candidate pages. We shuffled each document's sorted list separately with `random.Random(40).shuffle` in Python 3.13. The [manifest](textbook.json) records seven skipped pages and the reasons. Selection of documents, excerpts, and table boundaries involved judgment. No OCR predictions informed selection or annotation.

Each grid has one label column. There are 108 logical rows, 258 populated cells, and 95 blanks. All coordinates in the manifest are zero-based except PDF pages, which start at one. Crops give the left edge, top edge, width, and height in pixels at 144 dpi. Word indices refer to Poppler's page-level bounding box output. The `continuations` list joins physical lines into the previous logical row. The `sections` entries identify standalone labels after joining. A `span` gives the logical title row, starting column, and number of columns covered. This extra metadata documents the source and does not change the existing scorer.

- **001–003** use the printed category, year, or procedure above each data column. In 001, currency and physical units vary by row. In 002, 2024 precedes 2023, and two question marks are intentional. The [scorer](../independent.py) treats eight pound-prefixed and two rand-prefixed amounts as text. The exercises contain 129 printed amounts in total
- **004–007** use the date in the title across the entire grid. All numeric columns are in thousands of dollars. In 005 and 007, each two-line column name forms one heading above the scale. In 006 the two identically labeled columns hold details and totals
- **008** shares two dollar-thousands columns across two calculations. Dates, fractions, and percentages inside descriptions stay in the label column. Unlabeled totals retain a blank label, and the dash in 001 and both `nil` entries in 007 remain text

We inspected all eight crops against the printed headings, labels, and amounts. A second reviewer independently transcribed their numeric cells from pixels. Both readings agreed on values, signs, and positions for the 119 scored targets and the ten currency-prefixed amounts. The [tests](test_textbooks40.py) also check selected accounting relationships. The archive comparison found no duplicate image or source URL, identical or scaled target sequence, or matching numeric or labeled rows above the overlap thresholds across 5,330 previous images and 4,819 structured references. Layout reuse and modified exercises remain possible.

## Rebuild locally

Save the eight linked PDFs using the filenames above under `dist/textbooks40-sources/`. Run from the repository root with Python 3.13 and Poppler 26.12.0. Choose a new output directory.

```sh
tests=Tests/PublicFilings/textbooks40
work=dist/textbook40-test
sources=dist/textbooks40-sources
python3.13 -IBS "$tests/test_textbooks40.py"
python3.13 -IBS "$tests/rebuild.py" textbook-test --sources "$sources" --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS "$tests/test_textbooks40.py" --work "$work" --sources "$sources"
```

Append `--prior dist/benchmarks` to the final command if the historical archive is available. Otherwise, the comparison uses available grids in repository manifests. Both local rebuilds matched all ten lock entries. The SHA-256 digest of `LOCK.sha256` is `3e139ff9f8b0db8880798ec1a15f16a61562e9fe1f10b7e16c8c7ce0414b5616`. A changed PDF or renderer can break reproduction. Keep the PDFs, images, and reference text outside Git and check the publishers’ reuse terms.
