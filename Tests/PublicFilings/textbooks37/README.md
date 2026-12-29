# Public teaching examples, collection 37

**20 excerpts from 14 public PDFs provide 309 numeric targets.** The set covers financial statements, cash flows, trial balances, sales variances, and farm budgets. These are digital PDF crops. Use the separate historical scans and photographs to test paper and camera quality.

| Source PDF and local filename | Tables | Numeric targets | Negative | Explicit % |
| --- | ---: | ---: | ---: | ---: |
| [NZQA 91406 resources, 2025](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/exams/2025/91406-res-2025.pdf) (`nza.pdf`) | 2 | 30 | 5 | 0 |
| [NZQA 91177 resources, 2025](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/exams/2025/91177-res-2025.pdf) (`nzb.pdf`) | 2 | 40 | 0 | 0 |
| [NZQA 91176 resources, 2023](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/exams/2023/91176-res-2023.pdf) (`nzc.pdf`) | 1 | 7 | 0 | 0 |
| [NZQA 91408 assessment schedule, 2025](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/schedules/2025/91408-ass-2025.pdf) (`nzd.pdf`) | 1 | 14 | 0 | 0 |
| [NZQA 91176 resources, 2025](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/exams/2025/91176-res-2025.pdf) (`nze.pdf`) | 2 | 33 | 0 | 0 |
| [SQA National 5 Accounting, 2025](https://www.sqa.org.uk/pastpapers/papers/papers/2025/N5_Accounting_QP_2025.pdf) (`sqc.pdf`) | 1 | 18 | 0 | 0 |
| [South Africa, Accounting Paper 2, November 2021](https://www.education.gov.za/Portals/0/CD/2021NovemberExamPapers/Non-Languages%20Nov%202021%20PDF/Accounting/P2/Accounting%20P2%20Nov%202021%20Eng.pdf) (`za.pdf`) | 1 | 17 | 0 | 0 |
| [South Africa, Accounting Paper 1, November 2021](https://www.education.gov.za/Portals/0/CD/2021NovemberExamPapers/Non-Languages%20Nov%202021%20PDF/Accounting/P1/Accounting%20P1%20Nov%202021%20Eng.pdf) (`zb.pdf`) | 2 | 23 | 0 | 0 |
| [South Africa, Accounting Paper 1, November 2023](https://www.education.gov.za/Portals/0/CD/2023%20NovPapers/Non-Languages%20November%202023%20PDF/Accounting/P1/Accounting%20P1%20Nov%202023%20Eng.pdf) (`zc.pdf`) | 1 | 5 | 0 | 0 |
| [ACCA Performance Management, March/June 2021](https://www.accaglobal.com/content/dam/ACCA_Global/Students/resourceFinder/PM_MJ21_a.pdf) (`pm.pdf`) | 1 | 6 | 0 | 2 |
| [ACCA Performance Management, September/December 2019](https://www.accaglobal.com/content/dam/ACCA_Global/Students/fun/pm-2019-sepdec-sample-a.pdf) (`pm2.pdf`) | 1 | 21 | 12 | 0 |
| [ACCA Performance Management, March/July 2020](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f5/exampapers/MJ20%20PM%20Sample%20-%20Suggested%20Solutions%20and%20Marking%20Schemes%20v1.0.pdf) (`pm3.pdf`) | 2 | 21 | 4 | 3 |
| [Carkner, Using Enterprise Budgets to Make Decisions about Your Farm](https://wpcdn.web.wsu.edu/wp-extension/uploads/sites/2056/2023/05/Using-Enterprise-Budgets-to-Make-Decisions-about-Your-Farm.pdf) (`wsu.pdf`) | 1 | 34 | 0 | 1 |
| [Lessley, Johnson, and Hanson, Enterprise Budgets in Farm Management](https://www.arec.umd.edu/sites/arec.umd.edu/files/files/documents/Archive/Enterprise%20Budgets%20in%20Farm%20Management_0.pdf) (`umd.pdf`) | 2 | 40 | 0 | 0 |
| **Total** | **20** | **309** | **21** | **6** |

## Selection and limits

We selected accessible teaching PDFs by topic and availability of a text layer. The page screen looked for at least four lines within nine consecutive lines of Poppler’s `pdftotext -layout` output. Each qualifying line had at least two fields separated by two or more spaces and a field resembling a number.

We found 56 candidate pages in the retained documents. For each PDF we shuffled its sorted page list separately with `random.Random(37).shuffle` in Python 3.13 and took one or two eligible pages in order. The [manifest](textbook.json) records five skipped pages with unsupported number formats, units, formulas, or marking points. A separate candidate from the University of North Georgia matched the numeric sequence of `textbook27-056` despite a different PDF. We dropped that source and used the next qualifying page from NZQA 91176 (2025) for 020.

Document choice, quotas, and table boundaries involved judgment. Selection and verification used no recognition results. Several publishers recur across collections. The five NZQA papers supply 124 of 309 targets. Case 014 supplies 12 of 21 negative amounts. Report results by document alongside the overall score. Once scored, use this set for regression checks.

## Reference decisions

- The grids have 231 logical rows, 628 populated cells, and 156 blanks. Seven excerpts have two header tiers, ten have standalone sections, and six join wrapped lines. Amounts retain the printed units. Among numeric targets, 126 use spaces for grouping and 58 use commas
- In 001 and 002 the amounts are in thousands. The periods in 002 identify sections. In 003 and 004 each year spans two columns and sits in the first of the pair. In 007 the first column groups several transactions under each source document. The wrapped labels stay with the first transaction in each group
- In 005 we use the credit side of a trial balance. In 020 we use the debit side and omit fully empty spacer rows before the printed total. The same convention omits an empty row in 015
- The [existing scorer](../independent.py) treats two rand-prefixed values in 009, four debit or credit annotations in 010 and 012, and the footnoted quantity in 017 as text. The zero in 010 remains a number. The missing entries shown with letters, question marks, and shaded blanks stay as printed
- In 017 the custom-hire row prints a unit price of 350.00, a quantity of 10, and a total of 350.00. We kept all three figures. In 018 the first quantity times its unit price rounds to 181.69

## Verification

We reviewed all 20 images and checked each crop against the centers of the selected PDF words, excluding horizontal rules. A second check compared character counts from macOS PDFKit with the Poppler references after Unicode normalization and removal of whitespace and rules. Eighteen matched. In 003 PDFKit duplicated two figures in the vans row. In 004 it duplicated four figures in two expense rows. The images confirm one copy per position, and the subtotals reconcile. Both libraries read the same underlying text layer.

A second reviewer independently transcribed the numbers in all 20 images without consulting the references. All 309 scored amounts agreed in value, sign, and position. This checks the references only. It does not measure recognition accuracy.

The [tests](test_textbooks37.py) check selection order, table structure, source identity, and hashes. The 14 PDFs have distinct file hashes and URLs against 105 earlier documents. The case keys and image hashes differ from 1,756 photo and textbook cases through [collection 36](../textbooks36/README.md). The full local archive check covered 4,970 images and 4,459 structured references. No retained table triggered the checks for exact or scaled numeric sequences, repeated numeric rows, or matching labeled amounts. Modified examples can still escape these checks.

## Rebuild locally

Save the linked PDFs in `dist/textbooks37-sources/` under the filenames shown above. Use Python 3.13 and Poppler 26.12.0 from the repository root. Start with a new output directory.

```sh
python3.13 -IBS Tests/PublicFilings/textbooks37/test_textbooks37.py
work=dist/textbook37-test
python3.13 -IBS Tests/PublicFilings/textbooks37/rebuild.py textbook-test \
  --sources dist/textbooks37-sources --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS Tests/PublicFilings/textbooks37/test_textbooks37.py --work "$work"
```

Append `--prior dist/benchmarks` to the last command if you have the full historical archive. Otherwise the numeric checks use 1,368 earlier grids in repository manifests.

The [builder](rebuild.py) checks each PDF digest, recovers cell contents from the specified word positions, and checks the output hashes. Page numbers start at one. Crop positions and sizes are in pixels at 144 dpi from the upper left. Word indices, continuation lines, and section rows start at zero. Sections refer to logical rows after joining.

The two local builds matched all 22 lock entries. The SHA-256 digest of `LOCK.sha256` is `8dfcbe1069c1a7c8c1dd2acd4e736b6713a53a57bcfe7e2cbd8f9fbc112c8cf0`. Poppler may report `no word list`. Changed source files or renderer versions can prevent exact reproduction.

Only metadata, hashes, and code belong in the repository. Keep source PDFs, rendered images, and reference text local. Check the publishers’ terms before reuse.
