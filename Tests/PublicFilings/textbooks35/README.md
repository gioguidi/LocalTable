# Public teaching examples, collection 35

This [test set](textbook.json) contains **20 table excerpts with 333 numeric targets** from ten previously unused public documents. The exercises include seasonal budgets, trial balances, business costs, loan returns, and discounted cash flows.

| Source PDF | Tables | Numeric targets | Negative | Explicit % |
| --- | ---: | ---: | ---: | ---: |
| [SQA Advanced Higher Accounting, 2025](https://www.sqa.org.uk/pastpapers/papers/papers/2025/NAH_Accounting_QP_2025.pdf) (`sqa.pdf`) | 3 | 48 | 3 | 0 |
| [NCAT, Basic Accounting, Guidance for Beginning Farmers](https://sustainagga.caes.uga.edu/content/dam/caes-subsite/sustainable-agriculture/documents/basicaccounting.pdf) (`ga.pdf`) | 3 | 68 | 0 | 0 |
| [Purdue Extension, Measuring and Analyzing Farm Financial Performance](https://www.extension.purdue.edu/extmedia/EC/EC-712-W.pdf) (`purdue.pdf`) | 1 | 21 | 0 | 0 |
| [Purdue Extension, Estimating Breakeven Sales for Your Small Business](https://www.extension.purdue.edu/extmedia/EC/EC-725.pdf) (`ext.pdf`) | 1 | 42 | 2 | 6 |
| [SOAS, Investment Appraisal Techniques I](https://www.soas.ac.uk/sites/default/files/2023-02/M475_unit-01_sample.pdf) (`soas.pdf`) | 3 | 47 | 6 | 0 |
| [Federal Reserve Banks of St. Louis and Philadelphia, Worth!](https://www.stlouisfed.org/-/media/project/frbstl/stlouisfed/Files/PDFs/Education/Lessons/Worth.pdf) (`worth.pdf`) | 1 | 27 | 0 | 0 |
| [South Africa, Grade 12 Accounting, November 2019](https://www.education.gov.za/Portals/0/CD/2019%20November%20past%20papers/Non-Languages%20Nov%202019%20PDF/Accounting/Accounting%20Nov%202019%20Eng.pdf) (`za.pdf`) | 2 | 13 | 0 | 0 |
| [NZQA Accounting 91406, 2022](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/exams/2022/91406-res-2022.pdf) (`nz.pdf`) | 3 | 44 | 2 | 0 |
| [ACCA Management Information and Costing, F2 specimen 1](https://www.accaglobal.com/content/dam/accarelaunch/ila/exam-artefacts/foundations/f2/F2%20-%20Specimen%20Exam.pdf) (`acca.pdf`) | 2 | 17 | 0 | 0 |
| [ACCA Management Accounting, FMA specimen, June 2014](https://www.accaglobal.com/content/dam/acca/global/PDF-students/fia/specimen/j14_fma_specimen_exam.pdf) (`fma.pdf`) | 1 | 6 | 0 | 0 |
| **Total** | **20** | **333** | **13** | **6** |

## Sampling and limits

We selected documents for topic coverage, availability, and usable PDF text. We screened each PDF for clusters of at least two lines with multiple spaced fields, including at least one numeric field per line and four per cluster. Up to two lines could separate successive matches. This identified 76 candidate pages in the ten documents.

We shuffled each document’s sorted candidate pages separately with `random.Random(35).shuffle` in Python 3.13. We took the first eligible excerpts in that order, one per page and up to three per document. Each excerpt had to show a grid or a contiguous portion of one with at least four numeric targets. The two skips in the reviewed prefixes were a contents page and a multiple-choice answer list. The [tests](test_textbooks35.py) replay the order from the recorded candidate lists. We excluded candidate documents with potentially repeated examples during source screening, including another accounting exam and a lecture by an author in earlier sets.

We used no reader results. Document selection, quotas, excerpt boundaries, and eligibility involved judgment. Treat these cases as a test of clean digital excerpts. They cannot establish accuracy on photos, physical scans, or student submissions. Some publishers also appear in previous collections. Cases 004–006 share a farm scenario, and 015–016 report some of the same figures in notes and an income statement. Six tables contain negative targets, and all six explicit percentage targets come from one table. Report table and document counts alongside cell-level results. After tuning on the results, use this set for regression tests.

## Reading the grids

- The 223 logical rows contain 630 populated positions and 166 blanks. Four excerpts lack a leading header, five have two header tiers, seven have wrapped text, and nine include sections. Wrapped text continues in its column. Separate unit lines remain header tiers. The grids retain section titles, blank cells, and printed dashes. Fully empty spacer rows are omitted
- Excerpts include the cash inflow section of a 14-column budget in 004, a single income statement beside explanatory prose in 005, and the debit side of a trial balance in 017. For 006 we kept the adjacent asset and liability columns together. In 011 the rate qualifiers belong to the headings. In 012 the loan principals are numeric inputs, while the column rates are headings
- [Scoring](../independent.py) excludes headings and leading identifiers such as year numbers. Amounts retain their printed scale when a unit appears in the header. The references keep one rand amount prefixed with R in 013 and four amounts with the word “million” in 020. The existing scorer treats those five cells as text. Among the 333 targets, 127 have grouping commas, 37 have space grouping, and 87 include a dollar sign. These categories overlap
- Case 004 prints 50 in May and 150 in the total column for the flower program. The May total exceeds the displayed components by 100. We kept both figures. Case 008 shows a loss of $20,000 on $150,000 in sales and rounds the margin to −13%. The arithmetic tests preserve the printed precision

## Verification

We reviewed all 20 crops visually and checked that each contained exactly the selected word centers. Poppler and macOS PDFKit agreed by position on all 630 populated cells and on whole-crop character counts after normalizing Unicode, whitespace, and punctuation variants. Both use the same PDF text layer, which can contain shared mistakes. Tight spacing can join words in headings. We checked all five parenthesized negatives, six negative amounts with an en dash, and two with a hyphen, including a negative percentage.

A second reviewer independently checked 013, 002, 019, 010, 005, and 003, drawn with `random.Random(212).sample(sorted(stems), 6)` in Python 3.13. The checks agreed on 83 numeric targets across 114 body positions. Three additional checks of 012, 011, and 004 covered 89 targets in 135 positions. These confirmed the loan principals, initial negative cash flows, rate headings, and the discrepancy in the May budget. This review checked numeric value, sign, and placement.

The tests compare source hashes and URLs with 83 earlier PDFs, plus keys and image hashes with 1,676 earlier photo and textbook cases. The full archive check through [collection 34](../textbooks34/README.md) covered 4,730 historical image entries and 4,219 structured references. No duplicates were found under the exact image, numeric sequence, [overlapping numeric row](../photo_checks.py), or repeated labeled amount checks. We also screened for entire sequences reprinted at a different scale by dividing numeric targets by the first nonzero amount and preserving percentage markers. All 20 new grids contain at least four distinct nonzero values and passed this check. Related exercises with other changes can still escape detection.

## Rebuild locally

Save the ten linked PDFs in `dist/textbooks35-sources/` under the filenames shown above. From the repository root, use Python 3.13 and Poppler 26.12.0. The first command checks the manifest, selection order, geometry, and lock with Python alone.

```sh
python3.13 -IBS Tests/PublicFilings/textbooks35/test_textbooks35.py
work=dist/textbook35-test
python3.13 -IBS Tests/PublicFilings/textbooks35/rebuild.py textbook-test \
  --sources dist/textbooks35-sources --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS Tests/PublicFilings/textbooks35/test_textbooks35.py --work "$work"
```

Append `--prior dist/benchmarks` to the last command to check the full historical archive. Otherwise, numeric overlap checks use 1,328 earlier grids in repository manifests.

Use a new output directory. The [builder](rebuild.py) checks PDF hashes, [reconstructs the cells](../textbooks29/rebuild.py), and verifies the output hashes. Changes to a PDF or Poppler may prevent byte-for-byte reproduction. Poppler may print `no word list` for pages without text. Check all 22 entries in the final lock. Two builds produced the same SHA-256 digest for `LOCK.sha256`, `f00872779a4c7fcad3abb276208a317f538ec69d37bc91fcee10d5a80771946a`.

Page numbers start at one. Crops give x, y, width, and height from the top left at 144 dpi. Word indexes start at zero on each page. The `continuations` list gives physical lines to append to the preceding row. The `sections` list gives logical section rows after joining. Both use zero-based indexes.

## Credits and terms

The [manifest](textbook.json) credits the authors, institutions, and hosts for each source. The repository stores only metadata, hashes, and code. Keep the PDFs, crops, and transcriptions local. Consult source-specific terms and page-level credits before reuse.
