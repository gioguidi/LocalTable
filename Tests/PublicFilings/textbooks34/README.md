# Accounting and finance teaching examples, collection 34

This [test set](textbook.json) contains **40 table excerpts with 701 numeric targets** from 15 previously unused public documents. It covers trial balances, departmental costs, T-accounts, cash flow forecasts, investment decisions, and financial statement analysis. The documents include teaching slides, past exam papers, worked examples, and farm planning guides.

| Source PDF | Tables | Numeric targets | Negative | Explicit % |
| --- | ---: | ---: | ---: | ---: |
| [MIT OpenCourseWare, Finance Theory I, Recitation 8](https://ocw.mit.edu/courses/15-401-finance-theory-i-fall-2008/9762eeb6e5ddad7fb5cf78b235ccba35_MIT15_401F08_rec08.pdf) (`mit.pdf`) | 2 | 60 | 19 | 0 |
| [SQA Higher Accounting, 2023](https://www.sqa.org.uk/pastpapers/papers/papers/2023/NH_Accounting_QP_2023.pdf) (`sqa.pdf`) | 4 | 65 | 0 | 0 |
| [SQA Advanced Higher Accounting, 2022](https://www.sqa.org.uk/pastpapers/papers/papers/2022/NAH_Accounting_QP_2022.pdf) (`high.pdf`) | 4 | 74 | 1 | 0 |
| [NZQA Accounting 91177, 2023](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/exams/2023/91177-res-2023.pdf) (`nzr.pdf`) | 1 | 14 | 0 | 0 |
| [Illinois Extension, Getting Started with Farm Financial Planning](https://extension.illinois.edu/sites/default/files/2025-12/accessibledocuments/urban-farms-financial-planning.pdf) (`ill.pdf`) | 2 | 64 | 1 | 0 |
| [British Columbia, Mixed Vegetable and Berry Crops](https://rvs.umn.edu/Uploads/EducationalMaterials/2c1c5c12-69ea-40c2-914b-6b451bffb5cf.pdf) (`profit.pdf`) | 5 | 125 | 0 | 0 |
| [CSUN, Capital Budgeting lecture notes](https://www.csun.edu/~zz1802/Finance%20303/Web-New/Lecture-Notes-Final.pdf) (`csun.pdf`) | 1 | 6 | 0 | 0 |
| [South Africa, Grade 12 Accounting Paper 1, November 2022](https://www.education.gov.za/Portals/0/CD/2022NovExams/Non-Languages%20Nov%202022%20PDF/Accounting/P1/Accounting%20P1%20Nov%202022%20Eng.pdf) (`za.pdf`) | 5 | 53 | 0 | 0 |
| [Baptista, Cambridge Accounting Workbook answers](https://www.hachettelearning.com/getmedia/8b27e95e-0cc0-4945-b930-1bde193a5ccf/accounting-workbook-answers-combined-files.pdf) (`workbook.pdf`) | 5 | 35 | 0 | 0 |
| [University of Colorado, Writing a Successful Business Plan](https://leeds-faculty.colorado.edu/moyes/html/documents/writingasuccessfulbusinessplan2009.pdf) (`biz.pdf`) | 1 | 8 | 0 | 0 |
| [NZQA Accounting 91176, 2021](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/exams/2021/91176-res-2021.pdf) (`nza.pdf`) | 1 | 20 | 0 | 0 |
| [Purdue Extension, Capital Investment Analysis and Project Assessment](https://www.extension.purdue.edu/extmedia/ec/ec-731.pdf) (`purs.pdf`) | 3 | 72 | 3 | 0 |
| [CSUN, Capital Budgeting problem set](https://www.csun.edu/~jpd45767/303/Capital%20Budgeting%20Problem%20Set.pdf) (`cap.pdf`) | 2 | 23 | 3 | 0 |
| [NCERT, Analysis of Financial Statements](https://ncert.nic.in/textbook/pdf/leac204.pdf) (`ncert.pdf`) | 2 | 70 | 6 | 2 |
| [McGraw-Hill, Managerial Accounting and Cost Concepts](https://fae.uprrp.edu/wp-content/uploads/sites/18/2022/01/Capitulo-6-Managerial-Accounting-and-Cost-Concepts_compressed.pdf) (`cost.pdf`) | 2 | 12 | 0 | 0 |
| **Total** | **40** | **701** | **33** | **2** |

## Sampling and limits

We selected documents for topic coverage, usable text layers, and availability. Within each PDF we screened for at least two lines with multiple spaced fields, including at least one numeric field per line and four per cluster. Matches could have up to two intervening lines. The 15 PDFs produced 152 candidate pages.

We shuffled the sorted page numbers separately for each document using Python 3.13 and `random.Random(34).shuffle`. We took the first eligible excerpts in that order, one per page and up to five per document. Each had to show a grid or a contiguous part of one with at least four numeric targets. The manifest records 11 skips within the reviewed prefixes. These were exam instructions, answers or fragments with too few relevant amounts, contents pages, worked equations, and lookup factors. We stopped the MIT series after two slides because the next slide had a duplicated text layer. We dropped two other prospective titles during screening for overlap with older material.

Choosing titles, quotas, excerpt boundaries, and eligibility involved judgment. The [tests](test_textbooks34.py) replay the order from the recorded candidate lists. We used no recognition results. Keep the reader and [scorer](../independent.py) fixed for the initial evaluation. After tuning on the results, use this set for regression tests.

These are clean digital PDF excerpts. They cannot establish accuracy on photos, physical scans, or student submissions. A few documents come from the same institution, and some examples are linked. The first two cases share an operating profit row. Cases `textbook34-032` and `textbook34-034` use the same project cash flows in different schedules. Eight tables contain negative targets, and 19 of the 33 negatives come from the MIT pair. Both explicit percentages occur in one table. Report table and document counts alongside cell-level results.

## References and checks

- The 437 logical rows contain 1,339 populated positions and 403 blanks. Five excerpts lack a leading header, eight have two header tiers, 13 have wrapped lines, and 13 contain sections. A wrapped cell continues in its column. Distinct header tiers, section rows, and both sides of each T-account retain their positions
- Headings, including unit symbols and period labels, and leading label columns stay outside the targets. Numeric cells under a percent heading count as plain numbers unless a percent sign is printed in the cell. The transcription retains 19 amounts prefixed with £, three prefixed with R, and two amounts grouped in the Indian style. The existing scorer excludes these, along with mixed text such as debit and credit suffixes or rates per week
- Of the 701 targets, 278 use comma grouping, 105 use spaces, and 128 include a dollar sign. These categories overlap. We checked the 27 parenthesized negatives and six with a leading minus or hyphen, including one with a dollar sign before the minus. We preserved zeros, printed precision, dashes, question marks, and the original totals. The printed expenses in `textbook34-018` add up to one dollar more than the displayed total
- We reviewed every crop visually and checked that each contained exactly the selected word centers. We compared Poppler text against macOS PDFKit by position for all 1,339 populated cells and compared whole-crop character counts after normalizing Unicode, whitespace, and punctuation variants. Three selection rectangles needed widening to capture one heading and two underline strings. The checks then agreed. Both libraries use the source text layer, which can contain shared mistakes. Tight spacing in some headings can join adjacent words

The tests compare source URLs and hashes with 68 earlier PDFs and keys and image hashes with 1,596 earlier photo and textbook cases. We checked the complete local archive through the 2.10 replication, including [collection 33](../textbooks33/README.md), for 4,490 historical image entries and 3,979 structured grids. No duplicates were found under the exact image, numeric sequence, [overlapping numeric row](../photo_checks.py), or repeated labeled amount checks. The row checks flag at least two common multi-amount rows spanning at least 65% of the smaller set, or at least two common single amounts with matching labels. Related examples can still escape detection.

## Rebuild locally

Save the 15 linked PDFs in `dist/textbooks34-sources/` under the filenames shown above. From the repository root, use Python 3.13 and Poppler 26.12.0. The first command checks the manifest, selection order, geometry, and lock with Python alone.

```sh
python3.13 -IBS Tests/PublicFilings/textbooks34/test_textbooks34.py
work=dist/textbook34-test
python3.13 -IBS Tests/PublicFilings/textbooks34/rebuild.py textbook-test \
  --sources dist/textbooks34-sources --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS Tests/PublicFilings/textbooks34/test_textbooks34.py --work "$work"
```

Append `--prior dist/benchmarks` to the last command to check the full historical archive. Otherwise, numeric overlap checks use 1,288 earlier grids in repository manifests.

Use a new output directory. The [builder](rebuild.py) checks PDF hashes, [reconstructs the cells](../textbooks29/rebuild.py), and verifies the output hashes. Changes to a PDF or Poppler may prevent byte-for-byte reproduction. Poppler may print `no word list` for pages without text. Check all 42 entries in the final lock.

Page numbers start at one. Crops give x, y, width, and height from the top left at 144 dpi. Word indexes start at zero on each page. The `continuations` list gives physical lines to append to the preceding row. The `sections` list gives logical section rows after joining. Both use zero-based indexes.

## Credits and terms

The [manifest](textbook.json) credits the authors, institutions, and hosts for each source. The MIT slides credit Bart Raeymaekers for the example. The workbook answers credit June Baptista. The managerial accounting chapter carries a McGraw-Hill copyright notice. The repository stores only metadata, hashes, and code. Keep the PDFs, crops, and transcriptions local. Consult source-specific terms and page-level credits before reuse.
