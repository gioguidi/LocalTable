# Public teaching examples, collection 39

**20 excerpts from 17 public PDFs provide 303 numeric targets.** The tables include cash budgets, departmental costs, inventory, overheads, division results, and investment cash flows. These are digital crops. Use the separate historical scans and photographs to test paper and camera quality.

| Source PDF and local filename | Tables | Numeric targets | Negative | Explicit % |
| --- | ---: | ---: | ---: | ---: |
| [NZQA 91408 assessment schedule, 2021](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/schedules/2021/91408-ass-2021.pdf) (`nza.pdf`) | 2 | 52 | 5 | 0 |
| [SQA National 5 Accounting, 2024](https://www.sqa.org.uk/pastpapers/papers/papers/2024/N5_Accounting_QP_2024.pdf) (`sqn.pdf`) | 1 | 4 | 0 | 0 |
| [SQA Higher Accounting, 2025](https://www.sqa.org.uk/pastpapers/papers/papers/2025/NH_Accounting_QP_2025.pdf) (`sqh.pdf`) | 1 | 18 | 0 | 0 |
| [South Africa, Accounting Paper 1, November 2025](https://www.education.gov.za/Portals/0/CD/2025%20Nov%20QP/Non-Languages%20Nov%202025%20PDF/Accounting/P1/Accounting%20P1%20Nov%202025%20Eng.pdf) (`za.pdf`) | 2 | 14 | 0 | 0 |
| [South Africa, Accounting Paper 1, May/June 2023](https://www.education.gov.za/Portals/0/CD/2023MayJune%20Exam%20Papers/Non-Languages%20May-June%202023%20PDF/Accounting/P1/Accounting%20P1%20May-June%202023%20Eng.pdf) (`zb.pdf`) | 1 | 14 | 6 | 0 |
| [South Africa, Accounting Paper 2, May/June 2023](https://www.education.gov.za/Portals/0/CD/2023MayJune%20Exam%20Papers/Non-Languages%20May-June%202023%20PDF/Accounting/P2/Accounting%20P2%20May-June%202023%20Eng.pdf) (`zbb.pdf`) | 1 | 18 | 0 | 0 |
| [South Africa, Accounting Paper 2, May/June 2024](https://www.education.gov.za/Portals/0/CD/2024May-June%20papers/Accounting%20P2%20May-June%202024%20Eng.pdf) (`zc.pdf`) | 1 | 10 | 0 | 0 |
| [South Africa, Accounting Paper 1, November 2020](https://www.education.gov.za/Portals/0/CD/2020%20NSC%20Exam%20papers/Non-Languages%20Nov%202020%20PDF/Accounting%20NSC%20%282%29/P1/Accounting%20P1%20NSC%20Nov%202020%20Eng%20%282%29.pdf) (`zd.pdf`) | 1 | 11 | 3 | 0 |
| [South Africa, Accounting Paper 2, November 2025](https://www.education.gov.za/Portals/0/CD/2025%20Nov%20QP/Non-Languages%20Nov%202025%20PDF/Accounting/P2/Accounting%20P2%20Nov%202025%20Eng.pdf) (`zab.pdf`) | 1 | 12 | 0 | 4 |
| [Cambridge Accounting 9706/21, May/June 2024](https://www.cambridgeinternational.org/Images/566475-june-2024-question-paper-21.pdf) (`b4.pdf`) | 1 | 4 | 0 | 0 |
| [Cambridge Accounting 9706/01, 2016 specimen](https://www.cambridgeinternational.org/images/166881-2016-paper-1-specimen-paper.pdf) (`b5.pdf`) | 2 | 10 | 0 | 0 |
| [Cambridge Accounting 9706/03, 2018 specimen](https://www.cambridgeinternational.org/images/375739-2018-specimen-paper-3.pdf) (`b8.pdf`) | 1 | 5 | 0 | 0 |
| [Damodaran, NYU Stern, Corporate Finance Practice Midterms and Solutions](https://pages.stern.nyu.edu/~adamodar/pdfiles/mtsoln.pdf) (`b10.pdf`) | 1 | 7 | 0 | 0 |
| [ACCA F9 Financial Management, June 2014](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f9/exampapers/F9-2014-jun-q.pdf) (`b15.pdf`) | 1 | 16 | 0 | 0 |
| [ACCA F5 Performance Management, December 2013](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f5/exampapers/F5_2013_dec_q.pdf) (`b18.pdf`) | 1 | 40 | 20 | 4 |
| [ACCA F5 Performance Management, December 2012 answers](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f5/exampapers/f5_2012_dec_a.pdf) (`b17.pdf`) | 1 | 27 | 12 | 0 |
| [ACCA F9 Financial Management, June 2015 answers](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f9/exampapers/F9_2015_Jun_A.pdf) (`b12.pdf`) | 1 | 41 | 12 | 0 |
| **Total** | **20** | **303** | **58** | **8** |

## Selection and limits

We chose public teaching PDFs by topic, accessibility, and usable text layers. South Africa publishes the papers labeled confidential at the time of the exams in its [May/June 2024](https://www.education.gov.za/Curriculum/NationalSeniorCertificate%28NSC%29Examinations/2024MayJuneExamPapers.aspx) and [November 2025](https://www.education.gov.za/Curriculum/NationalSeniorCertificate%28NSC%29Examinations/2025NovemberExamPapers.aspx) archives.

The [page screen](test_textbooks39.py) looks for at least four qualifying lines within nine consecutive lines of Poppler’s `pdftotext -layout` output. Each qualifying line has at least two fields separated by two or more spaces and a field resembling a number.

In the 17 retained PDFs, 119 pages passed that screen. For each PDF we shuffled its sorted page list separately with `random.Random(39).shuffle` in Python 3.13 and took one or two eligible pages in that order. The [manifest](textbook.json) records seven early skips and their reasons. We passed over a trial balance where two vehicle amounts already appeared with the same labels in `textbook38-020`. Document selection, quotas, and table boundaries involved judgment. We did not consult recognition results.

Several publishers recur across collections. Cases 018–020 supply 44 of 58 negative amounts, and cases 011 and 018 supply all eight percentages. Report results by document alongside the overall score. Once scored, use this set for regression checks.

## Reference decisions

- The grids contain 176 logical rows, 583 populated cells, and 66 blanks. Eight have two header tiers, two have three, and two have no headers. Three include section headings. Five labeled rows have entirely blank data areas in 007, 008, and 010. The manifest distinguishes those rows from headings
- In 002 we omit the grading column. The March surplus reads 5,600. Receipts of 244,800 less payments of 239,150 imply 5,650, as does the movement between the two printed bank balances. We keep 5,600 and test the discrepancy explicitly
- In 006 the per-unit column is shaded and blank. In 011 each product heading spans two years and sits in the first column of its pair. The dates in 014 and year indices in 015 are labels. In 016 the minus and equals signs belong to the row labels
- In 017 fixed costs are in thousands. In 018 and 020 the dollar figures are in thousands. The present values in 020 round to whole thousands using the printed discount factors
- The [existing scorer](../independent.py) treats 303 of 338 printed amounts in data cells as numbers. The other 35 remain text, including 15 pound-prefixed amounts in 003 and 004, 16 rand-prefixed amounts in 011, and four centered-dot decimals in 020. Among numeric targets, 117 use spaces for grouping and 96 use commas

## Verification

We reviewed all 20 images and checked each crop against the centers of the selected PDF words, excluding horizontal rules. A second reviewer independently transcribed every image without consulting references. The readings agreed on values, signs, and positions for all 303 numeric targets and all 35 amounts scored as text. This checks the references only. It does not measure recognition accuracy.

We also compared character counts by crop between macOS PDFKit and the Poppler references after Unicode normalization and removal of whitespace and rules. All 20 matched. This comparison checks character content only. Both libraries read the same PDF text layer.

The tests verify selection order, table structure, source identity, hashes, and selected financial calculations. The 17 PDFs have distinct URLs and file hashes against 135 earlier documents. Case keys and image hashes differ from 1,836 photo and teaching cases through [collection 38](../textbooks38/README.md). The full local archive check covered 5,210 images and 4,699 structured references. No selected table triggered the checks for exact or scaled numeric sequences, repeated numeric rows, or matching labeled amounts. Modified examples can still escape these checks.

## Rebuild locally

Save the linked PDFs in `dist/textbooks39-sources/` under the filenames shown above. Use Python 3.13 and Poppler 26.12.0 from the repository root. Start with a new output directory.

```sh
python3.13 -IBS Tests/PublicFilings/textbooks39/test_textbooks39.py
work=dist/textbook39-test
python3.13 -IBS Tests/PublicFilings/textbooks39/rebuild.py textbook-test \
  --sources dist/textbooks39-sources --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS Tests/PublicFilings/textbooks39/test_textbooks39.py --work "$work" --sources dist/textbooks39-sources
```

The final command also reproduces the page screen. Append `--prior dist/benchmarks` to the last command if you have the full historical archive. Otherwise the numeric checks use 1,408 earlier grids in repository manifests.

The [builder](rebuild.py) checks each PDF digest, recovers cell contents from the specified word positions, and checks the output hashes. Page numbers start at one. Crop positions and sizes are in pixels at 144 dpi from the upper left. Word indices, continuation lines, and section rows start at zero. Sections and blank data rows refer to logical rows after joining.

The two local builds matched all 22 lock entries. The SHA-256 digest of `LOCK.sha256` is `4e38b60fba976bc9465cb0c4004eba6a8522c7609f490e3eb1a360e53b95b4de`. Changed source files or renderer versions can prevent exact reproduction.

Only metadata, hashes, and code belong in the repository. Keep source PDFs, rendered images, and reference text local. Check the publishers’ terms before reuse.
