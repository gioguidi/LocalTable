# Public classroom tables 48

Eight tables from eight new PDFs contain 200 numeric targets, including 48 negatives and 33 percentages. Five chapters of one valuation textbook supply 163 targets. The other tables cover a bank reconciliation, a tax calculation, and a cash flow statement. The 144 dpi crops test digital classroom material. The small number of publishers and absence of paper scans limit how far the results generalize.

| Case | Source | Local file | PDF page | Targets |
|---|---|---|---:|---:|
| 001 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 26](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch26.pdf) | `v2.pdf` | 8 | 45 |
| 002 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 27](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch27.pdf) | `v3.pdf` | 15 | 22 |
| 003 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 29](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch29.pdf) | `v5.pdf` | 19 | 24 |
| 004 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 32](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch32.pdf) | `v8.pdf` | 11 | 51 |
| 005 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 34](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch34.pdf) | `v10.pdf` | 9 | 21 |
| 006 | [NCERT, Accountancy, ch. 5](https://ncert.nic.in/textbook/pdf/keac105.pdf) | `n1.pdf` | 12 | 9 |
| 007 | [NCERT, Accountancy, ch. 3](https://ncert.nic.in/textbook/pdf/keac103.pdf) | `n2.pdf` | 27 | 9 |
| 008 | [ICAN Nigeria, Skills Level, November 2024](https://icanig.org/students/documents/NOV_2024_PATHFINDER-SKILLS_LEVEL.pdf) | `i1.pdf` | 26 | 19 |

## Selection and validation

We chose eight of [143 candidate pages](../textbooks39/test_textbooks39.py) across the eight PDFs to vary headings, spacing, and column counts. We checked each grid against the rendered crop before OCR. A separate PDFKit pass matched the unordered digit groups in every crop. PDFKit and Poppler both read the PDF text layer.

The [tests](test_textbooks48.py) check source hashes, word positions, selected arithmetic relationships, and overlap through collection 47. Against 6,099 prior images and 5,588 structured references, we found no duplicate image, repeated source URL, identical or scaled target sequence, or matching rows above the screening thresholds. Related chapters can share company names and layouts.

- 001 is a lower triangular correlation matrix. Its upper triangle stays empty. In 002 and 004, the printed totals differ by one dollar from sums of rounded displayed values. Both totals stay as printed
- 003 covers 1989–1994 on the first page of a longer table. In 004, the final caption spans columns C–E and starts in C. The three lines of column headings in 005 form one logical row
- 006 includes a printed watermark. The [rebuild helper](../textbooks47/rebuild.py) restores ₹ and ₦ in the headers of 006 and 008. In 007 the word NIL stays text. In 008 the first amount column holds details and the second holds totals

## Rebuild offline

Save the linked PDFs under the listed filenames in `dist/textbooks48-sources/`. Run from the repository root with Python 3.13 and Poppler 26.12.0. Use a new output directory. Keep PDFs, crops, and reference text outside Git.

```sh
tests=Tests/PublicFilings/textbooks48
work=dist/textbook48-test
sources=dist/textbooks48-sources
python3.13 -IBS "$tests/rebuild.py" textbook-test --sources "$sources" --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS "$tests/test_textbooks48.py" --work "$work" --sources "$sources"
```

Append `--prior dist/benchmarks` to the final command if the historical archive is available. Otherwise the tests compare against available references in repository manifests. All three local rebuilds matched all 10 lock entries. The SHA-256 digest of `LOCK.sha256` is `2fbd8012463dc3165e271dbeebccdc311bd169ce83bdbfb825672acfb59c4dd1`. Changed PDFs or renderer versions may change the output.
