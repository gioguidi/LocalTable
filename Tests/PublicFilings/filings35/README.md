# Public annual reports, collection 35

The [test manifest](financial-test.json) fixes 20 excerpts from 20 new issuers. They contain 314 numeric values and 21 printed dashes. We selected one excerpt per report and verified it against the source before OCR evaluation.

Freeze both readers and the [scorer](../independent.py) before comparing versions. Estimate uncertainty by issuer. If the results inform a change, use these cases for regression tests and evaluate the change on fresh reports.

| Coverage | Count |
| --- | ---: |
| Tables with one, two, or three heading rows | 5, 14, 1 |
| Shared caption above the annual periods | 12 tables |
| Separate dates above each year | 2 tables |
| Three annual periods | 9 tables |
| Section headings | 10 tables |
| Wrapped labels | 3 across 2 tables |
| Values with grouping commas | 197 |
| Negative amounts | 54 across 11 tables |
| Values with decimal points | 15 |
| Explicit percentages in numeric columns | 0 |
| Printed dashes, scored as text | 21 |

## Reproduce the sample

Save the reports linked below to `dist/filings35-reports/` using the listed filenames. Run the following from the project root. Only the rebuild needs PDFs and Poppler. We used Python 3.13.18 and Poppler 26.12.0 on macOS.

```sh
python3.13 -IBS Tests/PublicFilings/filings35/test_filings35.py
python3.13 -IBS Tests/PublicFilings/filings35/rebuild.py \
  --sources dist/filings35-reports --work dist/filings35-test
(cd dist/filings35-test && shasum -a 256 -c LOCK.sha256)
```

Choose a fresh output directory. The [shared extractor](../filings23/rebuild.py) checks the source PDFs, reference grids, rendered PNGs, and both indexes before publishing the dataset. Report bytes, fonts, and renderer versions can change. Poppler warned of a font mismatch and invalid shared object counts. Two builds still produced identical files, with a SHA-256 digest of `4776d87216591c2063a6ae52de4055ac75c15df07d8f7fcdffe2f8c60e302b82` for `LOCK.sha256`. Keep downloads and generated files outside Git.

## Selection and limits

We followed [collection 34](../filings34/), starting with uppercase alphabetic tickers from the first 18 pages of the [CompaniesMarketCap US index](https://companiesmarketcap.com/usa/largest-companies-in-the-usa-by-market-cap/). We screened earlier tickers and report IDs and excluded the published candidate lists of collections 28, 29, and 30. We also excluded the first 175, 160, 75, and 145 candidates in the respective orders for collections 31, 32, 33, and 34, including those screened beyond the published cutoffs.

We ranked the remaining 739 tickers by the SHA-256 of `LocalTable filings35/` followed by the ticker. Rankings and file availability change, so this list records the order through the final qualifying issuer.

AGIO, FRPT, VIRT, CENT, PATK, MTDR, URGN, BCO, ABNB, TR, PATH, RBLX, OII, AVPT, PCG, MD, PRM, UPBD, MSGE, IDCC, VOYG, NXST, OKLO, JKHY, DOCN, CWST, ENPH, WGS, FTRE, SMA, USPH, BFH, SDGR, OWL, AMTM, VMI, ABBV, CBL, GRND, NSC, EWBC, OLED, NGVT, SBGI, CALX, XRAY, KNSL, GEHC, MC, CMC, AZTA, MPLX, SPSC, TRVI, SEPN, RUM, WTFC, DX, MOH, XE, CHE, ITT, ARLP

Of those 63 candidates, 26 returned 2024 annual report PDFs within the 21 MB transfer limit and 20-second timeout. Six had no eligible excerpt. For future exclusions, the 22 further candidates screened in the same batch were BANR, INFQ, FBIN, ABM, RVLV, BROS, NCNO, FHN, MKC, ISRG, PRAX, AAMI, ICFI, CDW, SSD, TDG, FOUR, COLM, LION, SAFT, PAYO, USAR.

- Require one label column and two or three consecutive annual periods ending in 2024. Starting at the dates, take up to ten populated financial rows, allowing intervening section headings. Require at least three populated rows, five numeric values, and a dollar sign
- Rank candidate excerpts within a report by the SHA-256 of `LocalTable filings35/TICKER/PAGE/START`, using the one-based PDF page and the zero-based line index of the years, both in decimal. Take the first eligible excerpt that passes the checks
- Skip clipped text, intertwined prose, additional label columns, ambiguous amounts, and unsupported headings. The first choices on Pediatrix page 92 and InterDigital page 65 failed text or cell alignment checks. Their next eligible excerpts were pages 88 and 81
- Compare nonzero magnitudes in pairs across the first two periods. Skip a table when at least two distinct pairs repeat and cover at least 40% of the smaller set. No PNG digest, filename stem, or reference grid digest matched the 4,730 earlier cases

This sample covers digital annual reports in English with US number formats. Some reports include proxy materials. The crops can show only part of a statement and omit preceding captions, units, or notes. Requiring complete numeric rows, visible currency, and readable native text favors regular financial layouts. These results cannot establish performance on whole pages, sparse tables, other locales, photographs, or scanned paper.

## Reference checks

Each `crop` records the left offset, top offset, width, and height in pixels at 110 dpi. The `lineCount` includes the year line and subsequent physical lines. A `before` array assigns words by column on the immediately preceding line. Shared captions start in the first covered column. On Valmont page 42, `[0, 2, 2, 2]` places each month and day above its own year. A `unit` line below the dates also counts as a heading.

The `joins` indices count from the year line. Each continuation joins the preceding label while keeping its printed amounts in place. SmartStop has one continuation and Alliance Resource Partners has two. Standalone section titles retain a row. Printed footnote markers remain with labels. Empty spacer lines and decorative dot leaders are omitted. The references preserve printed signs and magnitudes, including the negative actuarial gain in AbbVie’s table. Dashes remain distinct from zeros and blanks.

Poppler word boxes and a second extraction in layout mode agreed on the complete text of each clip. During preparation we independently checked MuPDF 1.26.5 character positions for every nonempty cell. All 563 physical entries matched after normalizing Unicode, whitespace, and dot leaders. The resulting grids have 560 nonempty cells after joining continuations.

Apple PDFKit matched 518 of the 563 entries. Two Roblox cell selections included extra text from outside the table, and Chemed returned no text for its 43 entries. We checked these against the renderings and the other parsers. Only Poppler is needed to reproduce the references.

We inspected every crop for clipping, column alignment, heading spans, and wrapped labels. A separate transcription of the rendered numbers and dashes matched all 335 positions, including signs, grouping commas, currency symbols, and decimal precision. A second reviewer also checked the five excerpts from Alliance Resource Partners, AbbVie, Valmont, SmartStop, and InterDigital, including all 130 body positions after the label column. Those positions include 16 blanks in section rows. Reviewers could see the reference grids and had no access to reader results.

## Source reports

The issuers published these reports. [CompaniesMarketCap](https://companiesmarketcap.com/) hosts the linked copies. The rights to each report remain with its owner. Page numbers start at one and include covers.

| Report | Local filename | PDF page |
| --- | --- | ---: |
| [Virtu Financial](https://companiesmarketcap.com/annual-reports/780.ar.en.2024.pdf) | `VIRT.pdf` | 144 |
| [The Brink's Company](https://companiesmarketcap.com/annual-reports/7832.ar.en.2024.pdf) | `BCO.pdf` | 107 |
| [Tootsie Roll Industries](https://companiesmarketcap.com/annual-reports/6854.ar.en.2024.pdf) | `TR.pdf` | 45 |
| [Roblox](https://companiesmarketcap.com/annual-reports/69146.ar.en.2024.pdf) | `RBLX.pdf` | 271 |
| [Pediatrix Medical Group](https://companiesmarketcap.com/annual-reports/7275.ar.en.2024.pdf) | `MD.pdf` | 88 |
| [Upbound Group](https://companiesmarketcap.com/annual-reports/80151.ar.en.2024.pdf) | `UPBD.pdf` | 155 |
| [InterDigital](https://companiesmarketcap.com/annual-reports/6161.ar.en.2024.pdf) | `IDCC.pdf` | 81 |
| [Jack Henry & Associates](https://companiesmarketcap.com/annual-reports/257.ar.en.2024.pdf) | `JKHY.pdf` | 61 |
| [Casella Waste Systems](https://companiesmarketcap.com/annual-reports/6467.ar.en.2024.pdf) | `CWST.pdf` | 128 |
| [Fortrea](https://companiesmarketcap.com/annual-reports/81087.ar.en.2024.pdf) | `FTRE.pdf` | 103 |
| [SmartStop Self Storage REIT](https://companiesmarketcap.com/annual-reports/140588.ar.en.2024.pdf) | `SMA.pdf` | 179 |
| [Bread Financial](https://companiesmarketcap.com/annual-reports/72305.ar.en.2024.pdf) | `BFH.pdf` | 149 |
| [Valmont Industries](https://companiesmarketcap.com/annual-reports/6774.ar.en.2024.pdf) | `VMI.pdf` | 42 |
| [AbbVie](https://companiesmarketcap.com/annual-reports/41.ar.en.2024.pdf) | `ABBV.pdf` | 95 |
| [Sinclair, Inc.](https://companiesmarketcap.com/annual-reports/1167.ar.en.2024.pdf) | `SBGI.pdf` | 51 |
| [Dentsply Sirona](https://companiesmarketcap.com/annual-reports/469.ar.en.2024.pdf) | `XRAY.pdf` | 121 |
| [Commercial Metals Company](https://companiesmarketcap.com/annual-reports/7.ar.en.2024.pdf) | `CMC.pdf` | 106 |
| [MPLX LP](https://companiesmarketcap.com/annual-reports/7237.ar.en.2024.pdf) | `MPLX.pdf` | 109 |
| [Chemed](https://companiesmarketcap.com/annual-reports/7763.ar.en.2024.pdf) | `CHE.pdf` | 19 |
| [Alliance Resource Partners](https://companiesmarketcap.com/annual-reports/2677.ar.en.2024.pdf) | `ARLP.pdf` | 156 |
