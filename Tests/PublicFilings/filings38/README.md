# Public annual reports, collection 38

The [frozen manifest](financial-test.json) covers 20 additional US issuers. It contains **327 numeric targets in 135 populated financial rows**, including 53 negatives and six percentages. Nine printed dashes stay distinct from zeros and blanks.

This set measures recognition on digital annual report excerpts. The selection favors regular annual columns, readable native PDF text, and complete rows. Use separate paper scans and photos to evaluate those conditions. Compare readers on the same images, estimate uncertainty by issuer, and use fresh sources to evaluate any changes prompted by these results.

| Coverage | Count |
| --- | ---: |
| Tables with one, two, or three heading rows | 3, 14, 3 |
| Tables with three annual periods | 11 |
| Standalone section headings | 19 across 10 tables |
| Labels or unit legends spanning two lines | 3 across 2 tables |
| Numbers with thousands separators | 178 |
| Numbers with decimal points | 72 |
| Tables with negatives | 13 |
| Tables with percentages | 1 |

## Reproduce the sample

Save the [source PDFs](#source-reports) under `dist/filings38-reports/` with the filenames below. Keep downloads and generated images outside Git. Only the rebuild needs PDFs and Poppler. We used Python 3.13.18 and Poppler 26.12.0 on macOS. Run from the repository root with a fresh output directory.

```sh
python3.13 -IBS Tests/PublicFilings/filings38/test_filings38.py
python3.13 -IBS Tests/PublicFilings/filings38/rebuild.py \
  --sources dist/filings38-reports --work dist/filings38-test
(cd dist/filings38-test && shasum -a 256 -c LOCK.sha256)
```

The [shared extractor](../filings23/rebuild.py) checks each PDF, reference grid, image, and index against the manifest. Two builds produced identical files. The SHA-256 digest of `LOCK.sha256` was `79afc67a9e638f907f67f2b279012d7211b857d43f1464a548c058e3eb6254de`. Poppler warned about a font weight in AES and shared object groups in Federal Realty. Both passed the independent text checks and visual inspection. Other report revisions, fonts, or renderer versions may change the digests.

## Selection and verification

We used the [collection 36 selection rules](../filings36/README.md#selection-and-limits) and the same [US issuer index](https://companiesmarketcap.com/usa/largest-companies-in-the-usa-by-market-cap/) snapshot. Excluding all 80 tickers screened in collection 36 and all 80 in [collection 37](../filings37/) left 494 candidates. We ranked them by the SHA-256 of `LocalTable filings38/` followed by the ticker. The index and available reports can change. This was the order through the twentieth qualifying issuer.

WELL, INSP, BTU, STC, NOV, TRS, ODFL, QCRH, GWRE, SWK, AMLX, MET, PRK, TNGX, FNB, AES, ANRO, FRT, DOV, DCO, WT, BBWI, CVLT, MTSI, LITE, ARHS, EVRG, MTCH, HLIO, CSGP, TNET, HRI, NN, SNOW, ALGM, FFBC, ARQT, LHX, BWXT, LPG, GSHD, TRMK, VC, MYRG, GEF, TEX, ANT, BGC, XHR, ASIC, CBOE, LECO, ATO, RRR, GLP, HRMY, ROG, CROX, MAN, APO, CTY, CNP, SOFI, DNOW

Of these 64 candidates, ten returned 2024 PDFs on the initial 20-second attempt. We retried 21 timeouts once, recovering 18 more PDFs. We capped transfers at 21 MB. INSP, WT, HLIO, LHX, TRMK, TEX, and ATO had no qualifying layout. QCRH combined a section label and a separate unit legend or amount headings on the same line, which the shared extractor could not represent. The same batch screened 16 additional candidates beyond the cutoff.

COMP, NESR, HOS, HPQ, IRT, HSIC, YETI, WING, WCC, MWH, WLTH, USAC, ECPG, BBNX, L, CFG

For each report we took the first valid table in SHA-256 order of `LocalTable filings38/TICKER/PAGE/START`, using the one-based PDF page and the zero-based line index of the year heading. We required one label column, two or three consecutive periods ending in 2024, three to ten populated financial rows, at least five amounts, and a dollar sign. Crops preserve the nearest period caption and units within the table. They can omit earlier statement titles, surrounding notes, or subsequent rows.

- Welltower’s first candidate had a section label alongside a separate unit legend. We used the next qualifying table
- We compared image digests, case names, normalized reference grids, and overlapping pairs of nonzero absolute amounts from the first two periods. At least two shared pairs covering 40% or more of the smaller set triggered exclusion. MetLife’s first candidate triggered this conservative rule, so we used its next qualifying table
- None of the final 20 matched another selected excerpt or any of the 5,090 prior image records and 5,049 distinct prior grids
- Stanley Black & Decker has two wrapped labels. CenterPoint Energy’s unit legend spans two lines. Allegro MicroSystems has three different fiscal year-end dates. Herc Holdings combines amounts and rates in separate sections

Every crop received a visual check. Poppler word positions and layout mode agreed on the complete text. All 573 populated physical entries matched an independent character-position check with PyMuPDF 1.26.5 (MuPDF 1.26.10) after aligning page origins and normalizing Unicode, whitespace, and decorative dot leaders. Three joins left 570 populated reference cells. No LocalTable predictions informed selection or reference preparation.

## Source reports

These issuer-published reports are hosted by [CompaniesMarketCap](https://companiesmarketcap.com/). Rights remain with the respective owners. Page numbers start at one and include covers.

| Report | Local filename | PDF page |
| --- | --- | ---: |
| [Welltower](https://companiesmarketcap.com/annual-reports/540.ar.en.2024.pdf) | `WELL.pdf` | 121 |
| [Stanley Black & Decker](https://companiesmarketcap.com/annual-reports/365.ar.en.2024.pdf) | `SWK.pdf` | 98 |
| [MetLife](https://companiesmarketcap.com/annual-reports/293.ar.en.2024.pdf) | `MET.pdf` | 178 |
| [Tango Therapeutics](https://companiesmarketcap.com/annual-reports/78363.ar.en.2024.pdf) | `TNGX.pdf` | 127 |
| [F.N.B. Corporation](https://companiesmarketcap.com/annual-reports/3171.ar.en.2024.pdf) | `FNB.pdf` | 97 |
| [AES](https://companiesmarketcap.com/annual-reports/72.ar.en.2024.pdf) | `AES.pdf` | 8 |
| [Federal Realty Investment Trust](https://companiesmarketcap.com/annual-reports/201.ar.en.2024.pdf) | `FRT.pdf` | 99 |
| [Dover Corporation](https://companiesmarketcap.com/annual-reports/177.ar.en.2024.pdf) | `DOV.pdf` | 85 |
| [Evergy](https://companiesmarketcap.com/annual-reports/194.ar.en.2024.pdf) | `EVRG.pdf` | 211 |
| [Herc Holdings](https://companiesmarketcap.com/annual-reports/7453.ar.en.2024.pdf) | `HRI.pdf` | 78 |
| [Allegro MicroSystems](https://companiesmarketcap.com/annual-reports/52245.ar.en.2024.pdf) | `ALGM.pdf` | 102 |
| [First Financial Bancorp](https://companiesmarketcap.com/annual-reports/2215.ar.en.2024.pdf) | `FFBC.pdf` | 113 |
| [BWX Technologies](https://companiesmarketcap.com/annual-reports/3036.ar.en.2024.pdf) | `BWXT.pdf` | 65 |
| [MYR Group](https://companiesmarketcap.com/annual-reports/6126.ar.en.2024.pdf) | `MYRG.pdf` | 75 |
| [Greif](https://companiesmarketcap.com/annual-reports/7477.ar.en.2024.pdf) | `GEF.pdf` | 28 |
| [Xenia Hotels & Resorts](https://companiesmarketcap.com/annual-reports/620.ar.en.2024.pdf) | `XHR.pdf` | 105 |
| [Cboe Global Markets](https://companiesmarketcap.com/annual-reports/130.ar.en.2024.pdf) | `CBOE.pdf` | 116 |
| [Lincoln Electric Holdings](https://companiesmarketcap.com/annual-reports/1862.ar.en.2024.pdf) | `LECO.pdf` | 172 |
| [CenterPoint Energy](https://companiesmarketcap.com/annual-reports/134.ar.en.2024.pdf) | `CNP.pdf` | 159 |
| [DNOW Inc.](https://companiesmarketcap.com/annual-reports/7171.ar.en.2024.pdf) | `DNOW.pdf` | 57 |
