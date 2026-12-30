# Public classroom tables 47

Eight tables from seven new PDFs contain 201 numeric targets, including 18 negatives and 38 percentages. Five chapters of one valuation textbook supply 145 targets. The other tables cover a sales journal, a balance sheet, and cash payments. The 144 dpi crops test digital classroom material. The small number of publishers and absence of paper scans limit how far the results generalize.

| Case | Source | Local file | PDF page | Targets |
|---|---|---|---:|---:|
| 001 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 12](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch12.pdf) | `v1.pdf` | 17 | 8 |
| 002 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 17](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch17.pdf) | `v2.pdf` | 18 | 48 |
| 003 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 20](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch20.pdf) | `v3.pdf` | 38 | 30 |
| 004 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 23](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch23.pdf) | `v4.pdf` | 10 | 38 |
| 005 | [Aswath Damodaran, Investment Valuation, 2nd ed., ch. 24](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch24.pdf) | `v5.pdf` | 19 | 21 |
| 006 | [NCERT, Accountancy, ch. 6](https://ncert.nic.in/textbook/pdf/keac106.pdf) | `n1.pdf` | 19 | 5 |
| 007 | [ICAN Nigeria, Skills Level, May 2024](https://icanig.org/students/documents/MAY_2024_PATHFINDER_SKILLS_LEVEL.pdf) | `i1.pdf` | 5 | 40 |
| 008 | [ICAN Nigeria, Skills Level, May 2024](https://icanig.org/students/documents/MAY_2024_PATHFINDER_SKILLS_LEVEL.pdf) | `i1.pdf` | 15 | 11 |

## Selection and validation

We chose eight of [128 candidate pages](../textbooks39/test_textbooks39.py) across the seven PDFs to vary headings, spacing, and column counts. We checked each grid against the rendered crop before OCR. A separate PDFKit pass matched the unordered digit groups in every crop. PDFKit and Poppler both read the PDF text layer.

The [tests](test_textbooks47.py) check source hashes, word positions, selected arithmetic relationships, and overlap through collection 46. Against 6,051 prior images and 5,540 structured references, we found no duplicate image, repeated source URL, identical or scaled target sequence, or matching rows above the screening thresholds. Related chapters can share company names and layouts.

- The [locator conventions](../textbooks40/README.md) keep wrapped headings together. The two empty spacer rows in 004 are omitted. Columns with missing values retain their positions
- In 005, after-tax income differs from adjusted income less tax by $1 for each of the first two teams. We retained the printed amounts
- In 006 the date, invoice, and ledger columns are empty. The [rebuild script](rebuild.py) restores the printed ₹ and ₦ symbols in the headers of 006–008. The PDF text layers encode them as a backtick and the letter N

## Rebuild offline

Save the linked PDFs under the listed filenames in `dist/textbooks47-sources/`. Run from the repository root with Python 3.13 and Poppler 26.12.0. Use a new output directory. Keep PDFs, crops, and reference text outside Git.

```sh
tests=Tests/PublicFilings/textbooks47
work=dist/textbook47-test
sources=dist/textbooks47-sources
python3.13 -IBS "$tests/rebuild.py" textbook-test --sources "$sources" --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS "$tests/test_textbooks47.py" --work "$work" --sources "$sources"
```

Append `--prior dist/benchmarks` to the final command if the historical archive is available. Otherwise the tests compare against available references in repository manifests. All three local rebuilds matched all 10 lock entries. The SHA-256 digest of `LOCK.sha256` is `555b888db6dc0ec9ae51f7fbfaf613feeefdb74307633d9c05dcfe39ca537a40`. Changed PDFs or renderer versions may change the output.
