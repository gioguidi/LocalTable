# Public accounting and finance textbooks, collection 28

These [150 tables](textbook.json) are a test set. Freeze the reader and [scorer](../independent.py) before evaluating them. Once results inform a change, use these examples for regression checks and reserve fresh examples for the next independent comparison.

| Source PDF | Tables | Numeric targets | Negative | Percentages |
| --- | ---: | ---: | ---: | ---: |
| [Introduction to Financial Accounting](https://openlibrary-repo.ecampusontario.ca/jspui/bitstream/123456789/1963/1/DauderisAnnand-IntroFinAcct.pdf) (`ann.pdf`) | 40 | 459 | 28 | 21 |
| [Business Finance Essentials](https://storage.downloads.libretexts.org/pdf/biz-108434/Full.pdf) (`pit.pdf`) | 15 | 233 | 20 | 67 |
| [Business Math](https://openlibrary-repo.ecampusontario.ca/jspui/bitstream/123456789/898/2/Olivier-BusinessMath-2021A.pdf) (`bus.pdf`) | 26 | 305 | 7 | 76 |
| [Managerial Accounting](https://storage.downloads.libretexts.org/pdf/biz-821/Full.pdf) (`ma.pdf`) | 32 | 310 | 8 | 0 |
| [Principles of Finance](https://storage.downloads.libretexts.org/pdf/biz-90764/Full.pdf) (`fin.pdf`) | 30 | 538 | 46 | 85 |
| [Accounting in the Finance World](https://storage.downloads.libretexts.org/pdf/biz-24733/Full.pdf) (`world.pdf`) | 7 | 47 | 0 | 0 |
| **Total** | **150** | **1,892** | **109** | **249** |

## What this measures

These are clean digital PDF crops of published exercises, worked examples, and sections of longer tables. We selected one grid per physical page with aligned amounts, readable labels, and unambiguous rows. We kept 46 excerpts without headers. A total of 38 tables contain negative targets, and 30 contain percentages. Seven printed dashes count as text. No reader output informed selection or transcription.

The sample favors rectangular tables. Four titles use LibreTexts, and examples within a book can share a layout or business scenario. Report results by book as well as overall. Use separate photo and scan samples to assess physical documents. Textbook results alone cannot estimate performance on student work.

## How we checked the references

We grouped the PDF text by position with Poppler and inspected the crops. Selections made separately with macOS PDFKit matched all 3,015 printed cells after normalizing spacing and typography. We checked 44 empty header regions covering 47 blank cells and compared the characters across each full crop. Both extractors rely on the same PDF text layer. A spanning heading occupies the first cell of its region.

The [tests](test_textbooks28.py) check six distinct source hashes and URLs against 20 earlier books. With local references, they compare the new grids with 970 earlier textbook and photo cases. The [shared checks](../photo_checks.py) flag repeated numeric sequences and matching sets of numeric rows. We also flag two or more repeated label and amount pairs on rows with a single amount. This helped identify reused material in a different title during selection. We excluded the affected examples. These checks can miss excerpts with changed labels or amounts.

Before locking we also compared the new images against 3,040 earlier PNG hashes and the numeric grids against 2,529 structured references available locally from 2.2 through 2.7.

## Rebuild locally

The repository contains source links, page and crop locations, word indexes, and hashes. The PDFs, images, and reference text stay local. Save the six linked editions with the filenames above under `dist/textbooks28-sources/`. Use Python 3.13 and Poppler 26.12.0. The first command needs only Python.

```sh
python3.13 -IBS Tests/PublicFilings/textbooks28/test_textbooks28.py
work=dist/textbook28-test
python3.13 -IBS Tests/PublicFilings/textbooks28/rebuild.py textbook-test \
  --sources dist/textbooks28-sources --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS Tests/PublicFilings/textbooks28/test_textbooks28.py --work "$work"
```

Use a new output directory. The [offline builder](rebuild.py) checks each PDF before reading its text layer. Page numbers start at one. Crop rectangles use x, y, width, and height in pixels measured from the top left at 144 dpi. Each cell points to zero-based word indexes on its page in Poppler's bounding-box output. Blank cells use empty lists. Fragments separated by at most 1.3 PDF points are joined. Text uses Unicode NFKC normalization. The [shared builder](../photo_source.py) verifies the references, PNGs, and full lock digest before publishing the local directory.

Poppler can report missing word lists on blank pages and bounding-box warnings for Type 3 glyphs. Verify the hashes even if the rendering looks correct. Updated compilations at the same URLs or changes to Poppler can produce different bytes. Reproduction requires the pinned editions and rendering environment.

## Source credits

Use the original sources for local, noncommercial evaluation. The source terms apply to the excerpts and normalized text. Check page-level credits and any third-party exceptions before reusing them.

- `ann.pdf` by Henry Dauderis and David Annand, adapted by T. Jensen and M. Morpurgo, Lyryx Learning, 2023A. [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/)
- `pit.pdf` by Kevin Bracker, Fang Lin, and Jennifer Pursley, Pittsburg State University via LibreTexts, compiled May 8, 2026. Chapter credits include [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Some pages have no declared license
- `bus.pdf`, *Business Math: A Step-by-Step Handbook* by J. Olivier, Red River College, Lyryx Learning, 2021A. [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)
- `ma.pdf` by Anonymous via LibreTexts, compiled August 26, 2026. [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/)
- `fin.pdf` by Julie Dahlquist and Rainford Knight, OpenStax via LibreTexts, compiled May 5, 2026. This edition's chapter credits cite [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See individual tables for third-party data sources
- `world.pdf` by Anonymous via LibreTexts, compiled August 19, 2026. [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/)
