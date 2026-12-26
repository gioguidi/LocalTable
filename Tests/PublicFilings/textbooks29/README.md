# Public finance textbooks, collection 29

This [blind set](textbook.json) contains 40 tables from six new titles, with one table per physical PDF page. It includes **979 numeric targets**, 140 negative values in 14 tables, and 129 percentages in 11 tables. Freeze the reader and [scorer](../independent.py) before evaluating. Once results influence a change, reserve these cases for regression tests.

| Source PDF | Tables | Numeric targets | Negative | Percentages |
| --- | ---: | ---: | ---: | ---: |
| [Introduction to Investments](https://storage.downloads.libretexts.org/pdf/biz-79426/Full.pdf) (`inv.pdf`) | 8 | 208 | 56 | 67 |
| [Risk Management for Enterprises and Individuals](https://storage.downloads.libretexts.org/pdf/biz-24464/Full.pdf) (`risk.pdf`) | 9 | 218 | 12 | 1 |
| [Finance, Banking, and Money](https://storage.downloads.libretexts.org/pdf/biz-510/Full.pdf) (`bank.pdf`) | 6 | 190 | 20 | 0 |
| [International Finance](https://storage.downloads.libretexts.org/pdf/biz-20206/Full.pdf) (`intl.pdf`) | 6 | 166 | 46 | 0 |
| [Managerial Accounting](https://storage.downloads.libretexts.org/pdf/biz-5177/Full.pdf) (`mao.pdf`) | 2 | 19 | 0 | 7 |
| [Applied Corporate Finance, chapter 5](https://pages.stern.nyu.edu/~adamodar/pdfiles/acf3E/book/ch5.pdf) (`acf.pdf`) | 5 | 72 | 6 | 4 |
| [Applied Corporate Finance, chapter 8](https://pages.stern.nyu.edu/~adamodar/pdfiles/acf3E/book/ch8.pdf) (`mix.pdf`) | 4 | 106 | 0 | 50 |

## Selection and limits

We selected exercises, worked examples, historical data, and excerpts of longer financial tables. Twelve grids contain wrapped cells, four have multiple header tiers, and five contain section rows. Other cases include sparse balance sheets, parenthesized losses, and missing values in an exercise. No reader output informed selection or transcription.

The 31 LibreTexts excerpts share some typography. Nine excerpts come from one corporate finance manuscript. Tables within a book can share business scenarios or layouts. Two investments tables account for 54 of the 140 negative values. Report results by book and by layout. These clean PDF crops cannot estimate accuracy for arbitrary student work, photos, or physical scans.

## Verification

We inspected each crop and mapped the printed words to cells. Poppler and macOS PDFKit agreed on all 1,502 populated cells after normalizing spacing and typography. We verified word coverage and whole-crop character counts, including grids with 109 blank positions. Both libraries use the same PDF text layer. We kept four printed dashes as text, preserved signs and units as printed, and distinguished line wrapping from separate header tiers. Spanning labels occupy their first cell. Case `textbook29-038` retains two one-unit differences between printed totals and the arithmetic on the displayed operands.

We compared the seven PDF hashes and URLs with 26 earlier sources. The [tests](test_textbooks29.py) check keys and image hashes against 1,270 previous textbook and photo cases. With both local reference sets they also check [repeated numeric sequences and rows](../photo_checks.py) and pairs of labels with single amounts. Before locking, we checked the crops against 3,690 prior image hashes and 3,179 available structured references through collection 28. Such comparisons can miss excerpts with changed labels and numbers.

## Rebuild locally

Save the seven linked PDFs under the filenames above in `dist/textbooks29-sources/`. Run from the repository root with Python 3.13 and Poppler 26.12.0. The first command checks the manifest and lock offline using Python alone.

```sh
python3.13 -IBS Tests/PublicFilings/textbooks29/test_textbooks29.py
work=dist/textbook29-test
python3.13 -IBS Tests/PublicFilings/textbooks29/rebuild.py textbook-test \
  --sources dist/textbooks29-sources --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS Tests/PublicFilings/textbooks29/test_textbooks29.py --work "$work"
```

Append `--textbooks28 dist/textbook28-test` to the last command to include the 150 [collection 28 textbook references](../textbooks28/) in numeric overlap checks. Without this option it checks numeric overlap against the other 1,120 cases.

Use a new output directory. The [builder](rebuild.py) checks each PDF before extracting text. Different publisher snapshots at the same URLs or a different Poppler version can change the bytes and prevent reproduction. Pages start at one. Crops use x, y, width, and height from the top left at 144 dpi, or 216 dpi for the smaller two-page spreads from NYU Stern. Word indexes start at zero on each page. The `continuations` list marks physical lines to append to the preceding row. The `sections` list marks logical section rows after joining. Both lists use zero-based indexes.

## Credits and terms

The repository stores only metadata, hashes, and code. Keep the cropped images and normalized transcriptions local. Consult each source's page-level terms and third-party credits before reuse.

- `inv.pdf` by Frank Paiano via LibreTexts, compiled December 8, 2026. [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)
- `risk.pdf` by Anonymous via LibreTexts, compiled August 26, 2026. [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/)
- `bank.pdf` and `intl.pdf` by Anonymous via LibreTexts, compiled August 19, 2026. [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/)
- `mao.pdf` by OpenStax via LibreTexts, compiled August 19, 2026. [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The [OpenStax volume](https://openstax.org/books/principles-managerial-accounting/pages/preface) is distinct from the anonymous title in collection 28
- `acf.pdf` and `mix.pdf` by Aswath Damodaran, NYU Stern, [Applied Corporate Finance, third edition manuscript](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/ACF3E/manuscript.htm). No redistribution license is assumed
