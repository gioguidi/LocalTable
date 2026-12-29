# Public teaching examples, collection 38

**20 excerpts from 16 public PDFs provide 386 numeric targets.** These examples cover trial balances, financial statements, cash flows, stock records, product costs, and an agricultural budget. They are digital crops. Use the separate historical scans and photographs to test paper and camera quality.

| Source PDF and local filename | Tables | Numeric targets | Negative | Explicit % |
| --- | ---: | ---: | ---: | ---: |
| [NZQA 91176 resources, 2022](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/exams/2022/91176-res-2022.pdf) (`nza.pdf`) | 2 | 29 | 0 | 0 |
| [NZQA 91177 resources, 2022](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/exams/2022/91177-res-2022.pdf) (`nzb.pdf`) | 1 | 9 | 0 | 0 |
| [NZQA 91177 resources, 2021](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/exams/2021/91177-res-2021.pdf) (`nzc.pdf`) | 1 | 20 | 0 | 0 |
| [NZQA 91408 assessment schedule, 2022](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/schedules/2022/91408-ass-2022.pdf) (`nzd.pdf`) | 1 | 26 | 2 | 0 |
| [SQA Advanced Higher Accounting, 2023](https://www.sqa.org.uk/pastpapers/papers/papers/2023/NAH_Accounting_QP_2023.pdf) (`sqa.pdf`) | 1 | 34 | 15 | 0 |
| [SQA National 5 Accounting, 2022](https://www.sqa.org.uk/pastpapers/papers/papers/2022/N5_Accounting_QP_2022.pdf) (`sqc.pdf`) | 1 | 24 | 0 | 0 |
| [SQA Higher Accounting, 2022](https://www.sqa.org.uk/pastpapers/papers/papers/2022/NH_Accounting_QP_2022.pdf) (`sqd.pdf`) | 2 | 35 | 0 | 0 |
| [SQA Higher Accounting, 2024](https://www.sqa.org.uk/pastpapers/papers/papers/2024/NH_Accounting_QP_2024.pdf) (`sqx.pdf`) | 1 | 25 | 0 | 0 |
| [South Africa, Accounting Paper 2, November 2022](https://www.education.gov.za/Portals/0/CD/2022NovExams/Non-Languages%20Nov%202022%20PDF/Accounting/P2/Accounting%20P2%20Nov%202022%20Eng.pdf) (`za.pdf`) | 1 | 17 | 0 | 3 |
| [South Africa, Accounting Paper 2, May/June 2022](https://www.education.gov.za/Portals/0/CD/2022MayJuneExamPapers/Non-Languages%20May-June%202022%20PDF/Accounting/P2/Accounting%20P2%20May-June%202022%20QP%20Eng.pdf) (`zb.pdf`) | 1 | 24 | 0 | 0 |
| [South Africa, Accounting Paper 1, May/June 2022](https://www.education.gov.za/Portals/0/CD/2022MayJuneExamPapers/Non-Languages%20May-June%202022%20PDF/Accounting/P1/Accounting%20P1%20May-June%202022%20QP%20Eng.pdf) (`zc.pdf`) | 1 | 13 | 0 | 0 |
| [South Africa, Accounting Paper 1, November 2024](https://www.education.gov.za/Portals/0/CD/2024%20November%20past%20papers/Accounting%20P1%20Nov%202024%20Eng.pdf) (`zd.pdf`) | 2 | 32 | 0 | 0 |
| [South Africa, Accounting Paper 2, November 2024](https://www.education.gov.za/Portals/0/CD/2024%20November%20past%20papers/Accounting%20P2%20Nov%202024%20Eng.pdf) (`ze.pdf`) | 1 | 4 | 0 | 0 |
| [ACCA F5 Performance Management, December 2014](https://www.accaglobal.com/content/dam/ACCA_Global/Students/fun/f5/f5-2014-dec-a.pdf) (`pmd.pdf`) | 1 | 20 | 0 | 0 |
| [ACCA F5 Performance Management, March/June 2016](https://www.accaglobal.com/content/dam/ACCA_Global/Students/fun/f5/J16_Hybrid_F5_Ans.pdf) (`pme.pdf`) | 2 | 50 | 0 | 0 |
| [Crane, Using Enterprise Budgets to Make Planning Decisions, March 2023](https://rvs.umn.edu/Uploads/EducationalMaterials/983c9b02-d28e-4375-a5e7-50bef0b3fdbe..pdf) (`um.pdf`) | 1 | 24 | 0 | 0 |
| **Total** | **20** | **386** | **17** | **3** |

## Selection and limits

We chose public teaching PDFs by topic, accessibility, and usable text layers. South Africa publishes the 2024 papers in its [public archive](https://www.education.gov.za/2024NSCNovemberpastpapers.aspx). The page screen looked for at least four qualifying lines within nine consecutive lines of Poppler’s `pdftotext -layout` output. Each qualifying line had at least two fields separated by two or more spaces and a field resembling a number.

In the 16 retained PDFs, 84 pages passed that screen. For each PDF we shuffled its sorted page list separately with `random.Random(38).shuffle` in Python 3.13. We used one or two eligible pages in that order. The [manifest](textbook.json) records the candidates, nine early skips, and their reasons. Documents, quotas, and table boundaries were chosen by judgment. No recognition results informed those choices.

Some publishers recur across collections. Case 006 accounts for 15 of 17 negatives. All three scored percentages are in 011. Report results by document alongside the overall score. Once scored, use this set for regression checks.

## Reference decisions

- The grids contain 298 logical rows, 783 populated cells, and 201 blanks. Six excerpts have two header tiers. Ten have standalone sections. We omit fully empty spacer rows and keep printed units. Among numeric targets, 140 use spaces for grouping and 63 use commas
- In 001 and 002 we use opposite sides of different tables. The debit entries in 001 sum to 523,550, the total shown below the crop. In 005 we omit the grading column. In 006 each year spans two columns and sits in the first of its pair. The scale is millions of pounds. Cases 008–010 use thousands of pounds
- In 011 the exercise asks about a stock shortage. It prints 148 for KING’s closing quantity, even though the recorded movements imply 188. We keep 148. The question marks and printed zeroes are distinct. In 012 the two model rows share a single sales label and a single gross profit label
- In 017 batches are measured quantities, with 1,000 units per batch. All five counts are numeric targets. In 019 the numbered lines identify rows. The publisher’s red annotation is visible, and the quantity times the unit price for seed rounds to 2.81
- The [existing scorer](../independent.py) counts 386 of the 404 printed amounts in the data cells as numbers. It treats two pound-prefixed totals in 008, nine rand-prefixed amounts in 011, two debit and credit annotations in 014, and five centered-dot decimals in 017 as text. These remain in the grids. The tests separately check arithmetic involving the pound totals and centered-dot decimals

## Verification

We reviewed all 20 images and checked each crop against the centers of the selected PDF words, excluding horizontal rules. A second reviewer independently transcribed the numbers in every image without consulting the references. The two readings agreed on the values, signs, and positions of all 386 numeric targets and the 18 amounts scored as text. This checks the references only. It does not measure recognition accuracy.

We also compared character counts from macOS PDFKit with the Poppler references by crop after Unicode normalization and removal of whitespace and rules. All 20 matched. This comparison checks character content only. Both libraries use the same PDF text layer.

The [tests](test_textbooks38.py) verify selection order, table structure, source identity, hashes, and selected financial calculations. The 16 documents have distinct URLs and file hashes against 119 earlier PDFs. The image hashes and case keys differ from 1,796 photo and teaching cases through [collection 37](../textbooks37/README.md). The full local archive check covered 5,090 images and 4,579 structured references. No selected table triggered the checks for exact or scaled numeric sequences, repeated numeric rows, or matching labeled amounts. Modified examples can still escape these checks.

## Rebuild locally

Save the linked PDFs in `dist/textbooks38-sources/` under the filenames shown above. Use Python 3.13 and Poppler 26.12.0 from the repository root. Start with a new output directory.

```sh
python3.13 -IBS Tests/PublicFilings/textbooks38/test_textbooks38.py
work=dist/textbook38-test
python3.13 -IBS Tests/PublicFilings/textbooks38/rebuild.py textbook-test \
  --sources dist/textbooks38-sources --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS Tests/PublicFilings/textbooks38/test_textbooks38.py --work "$work"
```

Append `--prior dist/benchmarks` to the last command if you have the full historical archive. Otherwise the numeric checks use 1,388 earlier grids in repository manifests.

The [builder](rebuild.py) checks each PDF digest, recovers cell contents from the specified word positions, and checks the output hashes. Page numbers start at one. Crop positions and sizes are in pixels at 144 dpi from the upper left. Word indices, continuation lines, and section rows start at zero. Sections refer to logical rows after joining.

The two local builds matched all 22 lock entries. The SHA-256 digest of `LOCK.sha256` is `9c6ac996ba0c93ada5e994d0fb01eac1649b44b5cccff4c777b98a9c91fbdfa1`. Changed source files or renderer versions can prevent exact reproduction.

Only metadata, hashes, and code belong in the repository. Keep source PDFs, rendered images, and reference text local. Check the publishers’ terms before reuse.
