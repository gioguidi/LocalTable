# Historical paper statements

This set contains **22 distinct tables from 11 public reports**. There is one balance sheet excerpt and one income statement excerpt per issuer, each cropped once at native scan resolution. The set tests old typefaces, wrapped text, dot leaders, staggered subtotals, and columns containing blanks. It includes 226 printed amounts, 113 header positions, 159 row label positions, 88 blank body cells, and five printed dashes. Every amount in these fixed excerpts is positive. The [additional 16 scans](#income-and-cash-flows) test negative figures, faint columns, and skewed grids.

## Rebuild locally

Save the linked PDFs in a local directory such as `dist/archive-reports`, using the filenames below. The [manifest](scans.json) pins the original PDFs and rendered crops by SHA-256. The repository contains only the selection, reference data, and test code for this set.

| Archived report | Local filename | Balance sheet page | Income statement page |
| --- | --- | ---: | ---: |
| [Hershey](https://archive.org/download/hersheycompanyannualreports/hershey1960.pdf) | `hershey1960.pdf` | 7 | 9 |
| [American Airlines](https://archive.org/download/americanairlinesannualreports/americanairlines1970.pdf) | `american1970.pdf` | 12 | 11 |
| [Sears](https://archive.org/download/searsannualreports/sears1960.pdf) | `sears1960.pdf` | 22 | 24 |
| [Hormel](https://archive.org/download/hormelfoodsannualreports/hormel1960.pdf) | `hormel1960.pdf` | 6 | 8 |
| [Boeing](https://archive.org/download/boeingairplanecompanyannualreports/boeing1960.pdf) | `boeing1960.pdf` | 28 | 30 |
| [General Mills](https://archive.org/download/generalmillsincannualreports/generalmills1960.pdf) | `mills1960.pdf` | 18 | 17 |
| [Kroger](https://archive.org/download/krogercoannualreports/kroger1960.pdf) | `kroger1960.pdf` | 10 | 12 |
| [J. C. Penney](https://archive.org/download/jcpenneyannualreports/jcpenney1960.pdf) | `penney1960.pdf` | 16 | 15 |
| [Safeway](https://archive.org/download/safewaystoresannualreports/safeway1960.pdf) | `safeway1960.pdf` | 20 | 22 |
| [H. J. Heinz](https://archive.org/download/hjheinzcompanyannualreports/heinz1970.pdf) | `heinz1970.pdf` | 26 | 28 |
| [Anheuser-Busch](https://archive.org/download/anheuserbuschcompanyannualreports/anheuserbusch1960.pdf) | `busch1960.pdf` | 14 | 16 |

Use Python 3.13, Poppler (`brew install poppler`), and macOS `sips`. The reference renders used Poppler 26.12.0 and sips 316. Other versions can produce different bytes. Run from the repository root. The first command tests the references without any PDFs. The second verifies the reports and builds `images/`, `images.json`, and `references.json` in a new directory. Neither command runs OCR or downloads anything.

```sh
python3.13 -I -B -S Tests/PublicFilings/archival/test_fixtures.py
python3.13 -I -B -S Tests/PublicFilings/archival/rebuild.py --sources dist/archive-reports --work dist/archival
```

For a full benchmark, use the [independent benchmark prerequisites](../independent/README.md#rebuild-and-run) and stage the matching reader. Add `--run` to the second command and choose a fresh `--work` directory. The [shared benchmark](../benchmark.py) receives only the PNG bytes and replays the sidebar in a simulated host. The existing [fixed-grid scorer](../independent.py) checks signed amounts, positions, headers, labels, blanks, dashes, and missing currency marks. No alignment or reference is adjusted using the reader output.

## How the set was chosen

The [selection](selection.json) fixes the issuer order, archive year preference, and excerpt boundaries before recognition. The first eleven available issuers qualified. American Airlines had no 1960 file in this archive. The 1960 Heinz and 1970 McDonald’s files returned HTTP 500 on two attempts each. Heinz qualified with the next edition. McDonald’s had no other eligible year, so Anheuser-Busch filled the last slot. The year in each filename identifies the archive entry. Some statements end in the next calendar year, as shown by their printed headings.

PDF pages start at one. Each `crop` lists x, y, width, and height in native pixels measured from the top left. Eighteen crops come from embedded color scans. The four monochrome pages from General Mills and J. C. Penney use the page stencil's own horizontal and vertical scale. Single-period statements preserve the separate detail and total columns. The General Mills balance sheet continues directly from current assets into current liabilities. A line with only printed dashes stays in the grid and does not consume one of the six numeric rows.

The grids were transcribed visually, then compared again with the cropped pixels. Section labels, unlabeled totals, and dollar marks remain in place. Wrapped text forms one logical cell, and a caption spanning several columns appears in the first applicable cell. Dot leaders, rules, and line-break hyphenation are decoration. The offline tests verify 49 arithmetic relationships, including several subtotals visible just below the crop. Arithmetic checks the transcription only. The scorer uses the printed figures and keeps blank positions separate from dashes.

Treat the results as an independent check only for a version fixed before the set was run. Any later changes informed by these cases make them development examples.

## Income and cash flows

The separate `--field` set contains 16 paper statement excerpts from eight other issuers. The [selection](field-selection.json) fixes a target year per collection and takes the closest available original scan, with earlier editions first on ties. The [manifest](field.json) records the chosen files, native dimensions, crop coordinates, image checksums, and transcribed cells.

| Archived report | Local filename | Income page | Cash or funds page |
| --- | --- | ---: | ---: |
| [Borden](https://archive.org/download/bordencompanyannualreports/borden1988.pdf) | `borden1988.pdf` | 44 | 45 |
| [Dr Pepper](https://archive.org/download/drpeppercompanyannualreports/drpepper1981.pdf) | `drpepper1981.pdf` | 43 | 44 |
| [Boots](https://archive.org/download/walgreensWBAannualreports/boots1992.pdf) | `walgreens1992.pdf` | 42 | 45 |
| [Woolworth](https://archive.org/download/woolworthvenatorfootlockerannualreports/woolworth1995.pdf) | `woolworth1995.pdf` | 21 | 24 |
| [A&P](https://archive.org/download/gaptqannualreports/a&p1989.pdf) | `gap1989.pdf` | 20 | 22 |
| [Dollar General](https://archive.org/download/dollargeneralannualreports/dollargeneral1996.pdf) | `dollar1996.pdf` | 21 | 23 |
| [The Limited](https://archive.org/download/thelimitedincannualreports/thelimited1991.pdf) | `limited1991.pdf` | 71 | 75 |
| [Tandy](https://archive.org/download/tandyradioshackannualreports/tandy1994.pdf) | `tandy1994.pdf` | 25 | 27 |

Save the files under the local names above. Use the same dependencies and optional `--run` as for the first set.

```sh
python3.13 -I -B -S Tests/PublicFilings/archival/test_field.py
python3.13 -I -B -S Tests/PublicFilings/archival/rebuild.py --field --sources dist/archive-reports --work dist/field
```

The first six income and eight cash flow rows with figures include all comparative columns and intervening headings. Dr Pepper uses its statement of changes in financial position. Its pages combine separate image layers, so Poppler renders them at the text stencil's 200 dpi. All other crops use embedded page images directly. No deskewing, contrast adjustment, or artificial degradation was applied. The references were transcribed and checked visually before recognition. Arithmetic tests check signed totals, including some printed below the crop.

Dr Pepper and Tandy lacked the target edition. Woolworth's 1994 and 1993 downloads timed out, so the next candidate was 1995. [Berkshire's collection](https://archive.org/details/berkshirehathawayannualreports) ended before 1975, so Tandy took the eighth slot. The Walgreens collection supplied the Boots report. Its printed columns are 1993 and 1992, and the pale comparative figures and separate notes column are intentional. Borden's category and detail columns and Boots' description and notes columns each count as two label columns.

The grids contain 356 printed figures, including 93 negatives, plus 22 dashes and 85 blank body positions outside the label columns. Two Boots cells print `(.6)` without a leading zero. The arithmetic tests interpret both as negative six tenths. The fixed-grid scorer treats these two as text, leaving 354 numeric targets including 91 negatives. In columns headed as percentages, only cells with a printed percent sign use Excel's percent scale. The other entries remain in printed percentage points.

These are targeted examples of accounting layouts and physical scan defects. Two excerpts from one report share typography and scan conditions. Results on these 16 crops alone cannot establish the rate of silent errors on unrelated images.
