# Public accounting and finance textbooks for 2.7

These [80 excerpts](textbook.json) come from five published textbooks. The 20 development tables cover managerial accounting. The 60 blind tables cover financial management, inventory costing, budgeting, public finance, and related topics. They test clean PDF crops. Use the separate photo and scan samples to assess physical documents.

| Input | Development | Blind test |
| --- | ---: | ---: |
| Books | 1 | 4 |
| Tables | 20 | 60 |
| Numeric targets | 303 | 778 |
| Negative targets | 13 in 5 tables | 65 in 17 tables |
| Percentages | 30 in 5 tables | 55 in 10 tables |
| Printed dashes, scored as text | 4 | 7 |
| Excerpts without headers | 4 | 13 |

Use development cases for tuning. Freeze the reader and [scorer](../independent.py) before evaluating the blind set. If test results inform changes, use those tables for regression checks and find fresh examples for the next independent comparison.

## Selection and limits

We selected one rectangular grid per page, including full exercises and excerpts of longer tables. We looked for published examples with aligned amounts, signed values, percentages, and legible labels. We excluded ambiguous columns, clipped rows, and repeated grids. We used no reader results to select tables or determine expected values.

Books and authors are distinct across the two groups. Four PDFs use LibreTexts, so the groups can share typography and layouts. Some exercises within a book share figures. The two Jonick titles account for 35 of the 60 blind tables. Carr's book contributes 56 of the 65 blind negative values. Report results by book and keep these concentration limits in mind. The sample includes illustrative business scenarios and cannot estimate accuracy for arbitrary student work.

We grouped printed text by position with Poppler and inspected the crops. PDFKit selections matched all 1,626 populated cells after normalizing spacing and typography. We also checked 39 empty header regions covering 69 blank positions. Both extractors use the same PDF text layer. Thin separators count as whitespace. Where a heading spans columns, the first cell holds the heading and the rest are blank.

The [offline tests](test_textbooks27.py) check source identity, crop geometry, group locks, and overlap against 750 earlier photo and textbook cases. The [shared checks](../photo_checks.py) flag repeated numeric sequences and at least two matching numeric rows covering 65% or more of the smaller set. This can miss related excerpts or rows with just one number. We also compared the new images with 2,540 previous PNG hashes and the numeric grids with 2,029 structured references available locally from 2.2 through 2.6.

### Printed values take precedence

Tests verify costs and balances, and preserve these examples without recalculating the reference.

| Table | Printed | Calculated from displayed values |
| --- | ---: | ---: |
| `textbook27-019`, expense share | 77.29% | 77.30% |
| `textbook27-020`, net present value in both columns | $5,000 | −$5,000 |
| `textbook27-047`, first expense total | $348,000 | $350,000 |

## Rebuild locally

Save the linked PDFs under the filenames below in `dist/textbooks27-sources/`. Development needs only `mgr.pdf`. The test set needs the other four. Run the following from the repository root with Python 3.13 and Poppler 26.12.0. The first command needs only Python.

```sh
python3.13 -IBS Tests/PublicFilings/textbooks27/test_textbooks27.py
group=textbook-dev
python3.13 -IBS Tests/PublicFilings/textbooks27/rebuild.py "$group" \
  --sources dist/textbooks27-sources --work "dist/$group"
(cd "dist/$group" && shasum -a 256 -c LOCK.sha256)
```

Set `group=textbook-test` to rebuild the other sample. Use a fresh output directory for each run. The [builder](../photo_source.py) works offline and verifies the PDF, reference data, PNGs, and full lock digest. Later LibreTexts compilations at the same URLs or a different renderer can produce different bytes. Use the original snapshots to repeat the comparison. The manifest uses one-based PDF pages and crop rectangles in pixels from the top left at 144 dpi, in x, y, width, height order.

## Credits and terms

The crops and transcriptions are adapted excerpts with spacing and typography normalized. Each excerpt retains its source license. The two Jonick adaptations are distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

| PDF | Tables | Source |
| --- | ---: | --- |
| [mgr.pdf](https://storage.downloads.libretexts.org/pdf/biz-45722/Full.pdf) | 20 | *Accounting for Managers*, Lumen Learning via LibreTexts, compiled May 5, 2026. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [pfm.pdf](https://storage.downloads.libretexts.org/pdf/biz-140052/Full.pdf) | 20 | *Principles of Financial Management*, Andrew T. Carr, Aurora University, via LibreTexts, compiled June 10, 2026. Pages 73, 77, and 83 use the author's BrightFuture Tech Inc. case. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [ung.pdf](https://web.ung.edu/media/university-press/Principles-of-Financial-Accounting.pdf) | 12 | *Principles of Financial Accounting*, Christine Jonick, University System of Georgia, University of North Georgia Press, ISBN 978-1-940771-15-1. [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| [ungm.pdf](https://storage.downloads.libretexts.org/pdf/biz-44202/Full.pdf) | 23 | *Principles of Managerial Accounting*, Christine Jonick, University System of Georgia, via LibreTexts, compiled August 19, 2026. [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| [gov.pdf](https://storage.downloads.libretexts.org/pdf/biz-9059/Full.pdf) | 5 | [Financial Strategy for Public Managers](https://press.rebus.community/financialstrategy/) by Sharon Kioko and Justin Marlowe is licensed under a [Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/), except where otherwise noted. LibreTexts, compiled May 5, 2026 |
