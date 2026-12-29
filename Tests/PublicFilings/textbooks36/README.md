# Public teaching examples, collection 36

**This test set contains 20 excerpts from 12 public PDFs with 263 numeric targets.** It covers income statements, an invoice, a cash budget, a bank statement, and cash flows. These are digital PDF crops. Use the separate historical scans and photographs to evaluate camera and paper quality.

| Source PDF and local filename | Tables | Numeric targets | Negative | Explicit % |
| --- | ---: | ---: | ---: | ---: |
| [SQA Advanced Higher Accounting, 2024](https://www.sqa.org.uk/pastpapers/papers/papers/2024/NAH_Accounting_QP_2024.pdf) (`sqa.pdf`) | 3 | 38 | 0 | 2 |
| [NZQA Level 2 Accounting 91177 resources, 2024](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/exams/2024/91177-res-2024.pdf) (`nz.pdf`) | 2 | 43 | 1 | 0 |
| [NZQA Level 3 Accounting 91406 resources, 2023](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/exams/2023/91406-res-2023.pdf) (`nzh.pdf`) | 2 | 33 | 6 | 0 |
| [University of Texas at El Paso, Project Analysis](https://utminers.utep.edu/zwei/Fin5311/Project%20analysis_sol.pdf) (`ut.pdf`) | 2 | 17 | 3 | 0 |
| [Adams and Ray, Preparing Effective Lesson Plans](https://www.in.gov/dA/ce23a5e2f9/lesson-planning-final.pdf?language_id=1) (`ind.pdf`) | 1 | 8 | 0 | 0 |
| [ACCA Financial Management F9, December 2013 answers](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f9/exampapers/f9-2013-dec-a.pdf) (`acca.pdf`) | 1 | 12 | 3 | 0 |
| [CSUN Gateway Managerial Accounting Study Guide](https://www.csun.edu/sites/default/files/gateway%20managerial%20accounting%20master.pdf) (`gateway.pdf`) | 3 | 24 | 1 | 0 |
| [NZQA Level 2 Accounting 91176 resources, 2024](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/exams/2024/91176-res-2024.pdf) (`nzc.pdf`) | 1 | 24 | 0 | 0 |
| [NZQA Level 3 Accounting 91408 schedule, 2023](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/schedules/2023/91408-ass-2023.pdf) (`nzs.pdf`) | 1 | 30 | 0 | 0 |
| [South Africa, Grade 12 Accounting Paper 2, November 2023](https://www.education.gov.za/Portals/0/CD/2023%20NovPapers/Non-Languages%20November%202023%20PDF/Accounting/P2/Accounting%20P2%20Nov%202023%20Eng.pdf) (`za.pdf`) | 2 | 16 | 0 | 0 |
| [Cerritos College, Accounting 102 capital budgeting project](https://www.cerritos.edu/dljohnson/_includes/docs/Accounting_102_Group_Project_on_Capital_Budgeting.pdf) (`cer.pdf`) | 1 | 12 | 2 | 0 |
| [NZQA Level 2 Accounting 91174, 2024](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/exams/2024/91174-exm-2024.pdf) (`nzm.pdf`) | 1 | 6 | 0 | 0 |
| **Total** | **20** | **263** | **16** | **2** |

## Selection and limits

We selected new documents by topic, accessibility, and usable PDF text. For each PDF, we screened the output of Poppler’s `pdftotext -layout` for four lines within a span of nine consecutive lines. Each qualifying line had at least two fields separated by two or more spaces and a field resembling a number. The screen identified 42 pages across the selected documents.

Each document’s sorted candidate pages were shuffled separately with `random.Random(36).shuffle` in Python 3.13. We used the first eligible pages in that order, one excerpt per page and up to three per document. Two early pages were skipped, one containing narrative notes and the other a list of grading points. The [manifest](textbook.json) records the candidates, skips, credits, and word locations. The [tests](test_textbooks36.py) replay the order. The choice of documents, quotas, and table boundaries involved judgment. We did not consult reader predictions.

The five NZQA documents contribute 136 of the 263 figures, including many space-grouped amounts. Several source institutions also appear in earlier collections. Report results by document alongside the overall score. Use these examples for regression testing after seeing the results.

## Reference decisions

- The grids contain 204 logical rows, 511 populated cells, and 110 blanks. We keep standalone section headings, repeated labels, and unit tiers, join wrapped text in place, and omit fully empty spacer rows. Three excerpts have no header, four have two header tiers, and five contain sections
- In 008 the unfilled horizontal rules above totals remain blank. In 010 the last balance reads “None”. In 015 we use the debit side of the trial balance. In 017 both matching fee entries are printed. In 018 the eight quantities with an “m” suffix remain text under the [existing scorer](../independent.py). Both question marks remain visible
- In 019 we use the year and both annual value columns from the first proposal. Year numbers are identifiers. In 020 the first column holds a quantity that counts as a numeric target. Among all numeric targets, 77 contain grouping commas, 100 use space grouping, and 46 include a dollar sign. These categories overlap
- Case 013 prints a subtotal of 15 even though the components sum to 25. We kept the printed value. Cases 007 and 019 account for eight of the 16 negative amounts. Both percentages come from 003

## Cross-checks

We visually reviewed all 20 crops. We checked the list of selected PDF word centers against each rectangle, excluding the three horizontal rules represented by underscores in 008. Poppler and macOS PDFKit agreed on 514 of 515 populated positions before joining wrapped lines. This comparison ignored whitespace and normalized Unicode. In 012 PDFKit dropped a zero from the first sales amount. The printed image shows 50,000, matching Poppler. Both libraries use the source text layer and can share mistakes.

A second reviewer independently transcribed 002, 004, 007, 008, 012, 013, and 019 from images alone. The 95 numeric targets agreed in value, sign, and position. These checks included the sales amount and the inconsistent subtotal.

Document hashes and URLs were new against 93 earlier PDFs. The image digests and case keys differed from all 1,716 earlier photo and textbook cases. The full local check compared 4,850 historical images and 4,339 structured references through [collection 35](../textbooks35/README.md). No overlaps triggered the tests for exact or scaled numeric sequences, repeated numeric rows, or matching labeled amounts. Modified examples can still escape these checks.

## Rebuild locally

Save the linked PDFs in `dist/textbooks36-sources/` under the filenames shown above. Use Python 3.13 and Poppler 26.12.0 from the repository root. Start with a new output directory.

```sh
python3.13 -IBS Tests/PublicFilings/textbooks36/test_textbooks36.py
work=dist/textbook36-test
python3.13 -IBS Tests/PublicFilings/textbooks36/rebuild.py textbook-test \
  --sources dist/textbooks36-sources --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS Tests/PublicFilings/textbooks36/test_textbooks36.py --work "$work"
```

Append `--prior dist/benchmarks` to the last command if you have the full historical archive. Otherwise the numeric checks use 1,348 earlier grids in repository manifests.

The [builder](rebuild.py) checks each PDF digest, recovers cell contents from the specified word positions, and checks the output hashes. Page numbers start at one. Crop positions and sizes are in pixels at 144 dpi from the upper left. Word indices, continuation lines, and section rows start at zero. Sections refer to logical rows after joining.

The two local builds matched all 22 lock entries. The SHA-256 digest of `LOCK.sha256` is `44dec5eb293bc8688a04f31d08f6acab86e18b3e16437ca970b093487d2ea6ab`. Poppler may report `no word list` or `Invalid Font Weight`. Changed source files or renderer versions can prevent exact reproduction.

Only metadata, hashes, and code belong in the repository. Keep source PDFs, rendered images, and reference text local. Check the publishers’ terms before reuse.
