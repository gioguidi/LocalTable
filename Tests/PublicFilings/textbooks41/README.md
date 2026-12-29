# Public classroom pilot, collection 41

Eight new PDFs supply **142 numeric targets**, including 26 negatives and no percentages. All are digital accounting exercises. The two publishers recur in earlier collections. Case 003 alone supplies 45 targets and 15 negatives. Treat the results as a small test of familiar layouts.

| Case | Source | Filename | PDF page | Targets |
| --- | --- | --- | ---: | ---: |
| 001 | [ACCA F7 International, December 2013](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f7/exampapers/int/f7int-2013-dec-a.pdf) | `a1.pdf` | 2 | 14 |
| 002 | [ACCA F7 International, December 2012](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f7/exampapers/int/f7int_2012_dec_a.pdf) | `a2.pdf` | 2 | 11 |
| 003 | [ACCA F9, September 2016](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/f9/exampapers/S16_F9_Ans.pdf) | `b1.pdf` | 6 | 45 |
| 004 | [ACCA F5, June 2014](https://www.accaglobal.com/content/dam/ACCA_Global/Students/fun/f5/f5-2014-jun-a.pdf) | `b2.pdf` | 2 | 21 |
| 005 | [ACCA P4, September/December 2015](https://www.accaglobal.com/content/dam/acca/global/PDF-students/acca/p4/exampapers/P4_2015_dec-a.pdf) | `c4.pdf` | 3 | 24 |
| 006 | [South Africa, Accounting P1, May/June 2025](https://www.education.gov.za/Portals/0/CD/2025%20May-June%20Exam%20Past%20Papers/Non-Languages%20May-June%202025%20PDF/Accounting/P1/Accounting%20P1%20May-June%202025%20Eng.pdf) | `e1.pdf` | 8 | 15 |
| 007 | [South Africa, Accounting, November 2018](https://www.education.gov.za/Portals/0/CD/2018%20November%20Past%20Papers/Non-Languages%20Nov%202018%20PDF/Accounting/Accounting%20Nov%202018%20Eng.pdf) | `e2.pdf` | 17 | 6 |
| 008 | [South Africa, Accounting P2, May/June 2025](https://www.education.gov.za/Portals/0/CD/2025%20May-June%20Exam%20Past%20Papers/Non-Languages%20May-June%202025%20PDF/Accounting/P2/Accounting%20P2%20May-June%202025%20Eng.pdf) | `e3.pdf` | 3 | 6 |

South Africa published the formerly confidential 2025 papers in its [public archive](https://www.education.gov.za/Curriculum/NationalSeniorCertificate%28NSC%29Examinations/2025MayJuneExamPapers.aspx). The [collection 39 page screen](../textbooks39/test_textbooks39.py) identified 67 candidate pages in these PDFs. We shuffled each document's sorted list separately with `random.Random(41).shuffle` in Python 3.13. The [manifest](textbook.json) records eight skipped pages and why. Document and excerpt selection involved judgment. No recognition results informed selection or annotation.

## Reading the references

- In 001 and 002 the title supplies the date. Both use dollar thousands, as does 003. In 005 the title specifies dollar millions. Numbers in explanations remain in the row label
- We join wrapped headings and descriptions. In 006 the second cost row stays blank. In 007 the empty ruled spacer is omitted, and the returns are positive as printed. In 008 the item number and description are separate label columns
- Two independent readings agreed on the amounts, signs, and positions. The [scorer](../independent.py) treats 19 additional printed amounts as text, including seven centered-dot decimals, eleven rand-prefixed values, and one asterisk-prefixed value
- The [tests](test_textbooks41.py) found no duplicated images, matching source URLs, repeated or scaled target sequences, or matching rows above the overlap thresholds across 5,369 previous images and 4,858 reference grids. These checks cannot rule out every adaptation

## Offline rebuild

Use the [collection 40 locator conventions](../textbooks40/README.md), Python 3.13, and Poppler 26.12.0. Save the eight PDFs under the filenames above. Choose a new output directory. Keep source files, images, and reference text out of Git.

```sh
tests=Tests/PublicFilings/textbooks41
work=dist/textbook41-test
sources=dist/textbooks41-sources
python3.13 -IBS "$tests/rebuild.py" textbook-test --sources "$sources" --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS "$tests/test_textbooks41.py" --work "$work" --sources "$sources"
```

Append `--prior dist/benchmarks` to check against the complete archive through collection 40. Two builds matched all ten entries. The SHA-256 digest of `LOCK.sha256` is `0215013f55e008c875824ab71e7166b11ce4e4d5fd6522a5e1317fa5289d303d`.
