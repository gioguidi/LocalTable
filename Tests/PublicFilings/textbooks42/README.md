# Public classroom pilot, collection 42

**Eight digital tables from eight new PDFs contain 171 numeric targets, including 28 negatives.** Five have two numeric columns, two with a separate title and three without. The other three test wider layouts. Seven PDFs are from ACCA, so this group gives limited evidence about unseen typography or paper scans.

| Case | Source | Filename | PDF page | Data columns | Title | Targets |
| --- | --- | --- | ---: | ---: | --- | ---: |
| 001 | [ACCA F7 International, June 2013](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f7/exampapers/int/f7int_2013_jun_a.pdf) | `a1.pdf` | 4 | 2 | Yes | 21 |
| 002 | [ACCA F7, September 2016](https://www.accaglobal.com/content/dam/ACCA_Global/Students/fun/f7/s16_f7_a.pdf) | `a2.pdf` | 4 | 2 | No | 18 |
| 003 | [ACCA F7 International, June 2014](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f7/exampapers/int/J14_F7INT_Ans.pdf) | `a3.pdf` | 7 | 2 | No | 18 |
| 004 | [ACCA P4, December 2013](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/p4/exampapers/p4-2013-dec-a.pdf) | `c3.pdf` | 5 | 2 | Yes | 10 |
| 005 | [South Africa, Accounting, November 2017](https://www.education.gov.za/Portals/0/CD/2017%20November%20past%20papers/Non%20Languages/Accounting%20Nov%202017%20Eng.pdf) | `e1.pdf` | 15 | 2 | No | 17 |
| 006 | [ACCA FR, September/December 2021](https://www.accaglobal.com/content/dam/ACCA_Global/Students/resourceFinder/FR_SD21_As.pdf) | `a4.pdf` | 2 | 3 | Yes | 12 |
| 007 | [ACCA F9, June 2013](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f9/exampapers/f9_2013_jun_a.pdf) | `b2.pdf` | 4 | 5 | No | 45 |
| 008 | [ACCA P4, September/December 2016](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/p4/exampapers/sd16_hybrid_p4_a.pdf) | `c5.pdf` | 4 | 3 | Yes | 30 |

## Scope and labels

The [page screen](../textbooks39/test_textbooks39.py) identified 52 pages in the selected documents. We deliberately chose excerpts to cover titles, sparsity, and different numbers of columns. Selection was by inspection of the original pages, without consulting predictions. Independent visual readings agreed on values, signs, and positions in all eight images. This design cannot isolate the effect of titles because the documents also differ.

- In 001 and 002 the columns contain detail and total amounts in dollar thousands. The crop in 002 starts at the units. In 003 the extra calculations to the right of Item B are outside the crop
- In 004 the two exercise prices identify their respective columns. In 005 the years are 2017 and 2016, in rand. In 008 the unit line applies across the table and wrapped column names form one heading row
- The [scorer](../independent.py) treats nine centered-dot decimals, including two percentages, and two amounts with credit or debit annotations as text. No percentage is scored numerically. Dashes, question marks, and literal `nil` remain distinct from zeros and blanks
- The [tests](test_textbooks42.py) detected no duplicated images, matching source URLs, repeated or scaled target sequences, or matching rows above the overlap thresholds across 5,408 prior images and 4,897 structured references. Modified examples can evade these checks

## Offline rebuild

Use the [collection 40 locator conventions](../textbooks40/README.md), Python 3.13, and Poppler 26.12.0. The optional `unitSpan` uses the same coordinates as the title span. Save the original PDFs under the filenames above. Choose a new output directory. Keep source files, images, and reference text outside Git.

```sh
tests=Tests/PublicFilings/textbooks42
work=dist/textbook42-test
sources=dist/textbooks42-sources
python3.13 -IBS "$tests/rebuild.py" textbook-test --sources "$sources" --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS "$tests/test_textbooks42.py" --work "$work" --sources "$sources"
```

Append `--prior dist/benchmarks` for the complete archive check through collection 41. Both rebuilds matched all ten lock entries. The SHA-256 digest of `LOCK.sha256` is `7eb58307720a19473d87f3def05f889d4a3b0cc128aaa13a485db0444cafd15c`.
