# Public annual reports, collection 37

The [frozen manifest](financial-test.json) contains 20 excerpts from 20 additional issuers. There are **341 numeric targets across 143 populated financial rows**, 53 negative values, two percentages, and 16 printed dashes. This is a control for native digital reports. It favors regular US financial layouts with readable text and complete rows. It cannot measure performance on photographs or paper scans.

| Coverage | Count |
| --- | ---: |
| Tables with one, two, or three heading rows | 7, 12, 1 |
| Tables with three annual periods | 9 |
| Standalone section headings | 22 across 13 tables |
| Wrapped headings or labels | 4 across 4 tables |
| Values with thousands separators | 202 |
| Values with decimal points | 37 |
| Tables with negatives | 8 |
| Tables with percentages | 1 |

## Reproduce the sample

Save the [source PDFs](#source-reports) under `dist/filings37-reports/` with the listed names. Use a fresh output directory and keep PDFs and images outside Git. Only the rebuild requires local PDF files and Poppler. We used Python 3.13.18 and Poppler 26.12.0 on macOS.

```sh
python3.13 -IBS Tests/PublicFilings/filings37/test_filings37.py
python3.13 -IBS Tests/PublicFilings/filings37/rebuild.py \
  --sources dist/filings37-reports --work dist/filings37-test
(cd dist/filings37-test && shasum -a 256 -c LOCK.sha256)
```

The [shared extractor](../filings23/rebuild.py) checks the source, grid, image, and index hashes. Two builds produced identical files, with a SHA-256 digest of `142fdc92b6d25e1e00765e158ad7b335b4ac297da77cf2576fdfbe6fd2549902` for `LOCK.sha256`. Different PDF revisions, fonts, or renderer versions can change the digests.

## Selection and verification

We used the [collection 36 selection rules](../filings36/README.md#selection-and-limits) and its original [US issuer index](https://companiesmarketcap.com/usa/largest-companies-in-the-usa-by-market-cap/) snapshot. Removing all 80 tickers screened in collection 36 left 574 previously unscreened candidates. We ranked them by the SHA-256 of `LocalTable filings37/` followed by the ticker. The index and report availability can change. The list below records the order through the twentieth qualifying report.

SNDK, SKYW, FISV, GH, FFIV, SOUN, NEU, NTLA, GHC, CDNA, HAL, RSI, PCTY, FSUN, TMDX, MXL, CENX, PGR, UPST, LBRT, HONA, NBTB, ATEN, ARMK, KD, COF, KOD, UUUU, ARCC, GL, FLR, AD, TXN, SAM, PRI, GENB, CNXN, TSCO, UCTT, GABC, NFG, PL, BMNR, ATRO, UE, VRNS, CTRI, EFOR, NSIT, ACIW, PFSI, OTTR, KALU, CSWC, POR, GNW, EFC, TFX, CHDN, HGTY, FERG, ETON, PTRN, GDYN, CNM, CR, PBF, TTAN, MRP, UFPT, ED, JOBY, AFG, APP, MMSI

Of those 75 candidates, 23 returned 2024 annual report PDFs within 20 seconds and the 21 MB transfer ceiling. We found no eligible excerpt in Fiserv or Insight Enterprises. Core & Main had separate acquisition headings below every year that the shared extractor could not represent. The five further candidates screened in the same batch were HOG, BANF, NBHC, VICR, BRBR.

We selected the first valid table in each report by the SHA-256 of `LocalTable filings37/TICKER/PAGE/START`, using the one-based PDF page and the zero-based line index of the year heading. We required one label column, two or three consecutive periods ending in 2024, three to ten populated financial rows, at least five amounts, and a dollar sign. The first Texas Instruments excerpt had a separate column for depreciable lives, so we used the next qualifying table. The images can omit earlier captions, notes, or subsequent rows of a statement.

We compared image digests, case names, normalized reference grids, and overlapping pairs of nonzero magnitudes in the first two periods, using the same 40% threshold and minimum of two pairs as collection 36. None of the selected excerpts matched a prior case. The checks covered 4,970 earlier images and 4,929 distinct normalized grids.

Every crop received a visual check. Poppler word positions and layout mode agreed on the complete text. All 601 populated physical entries matched a separate MuPDF 1.26.5 character-position check after aligning page origins and normalizing Unicode, whitespace, and decorative dot leaders. The final grids have 597 populated cells after four joins. No LocalTable predictions informed selection or reference preparation.

- NewMarket’s two-line unit legend occupies one header row below the years. PennyMac’s shared legend is also a header
- SkyWest and Aramark each have a section heading spanning two printed lines. Both keep a separate row above the following figures. Genworth’s two-line label stays with its dash and amount
- A10 Networks and Intellia show separate month and day captions above the two years. At A10 Networks the crop includes one extra pixel above the dates to preserve the letter tops
- Aramark’s three fiscal years end on different days. Consolidated Edison has two distinct sections with similar labels and several identical amounts. Each section retains its own rows
- Printed dashes remain separate from zero and blank values. The reported counts include no synthetic targets

Use issuer-level uncertainty estimates when comparing readers and reserve fresh reports for evaluating any changes suggested by these results.

## Source reports

These are issuer-published reports hosted by [CompaniesMarketCap](https://companiesmarketcap.com/). Rights remain with the respective owners. Page numbers start at one and include covers.

| Report | Local filename | PDF page |
| --- | --- | ---: |
| [SkyWest](https://companiesmarketcap.com/annual-reports/1160.ar.en.2024.pdf) | `SKYW.pdf` | 55 |
| [NewMarket Corporation](https://companiesmarketcap.com/annual-reports/3299.ar.en.2024.pdf) | `NEU.pdf` | 3 |
| [Intellia Therapeutics](https://companiesmarketcap.com/annual-reports/6166.ar.en.2024.pdf) | `NTLA.pdf` | 95 |
| [Graham Holdings](https://companiesmarketcap.com/annual-reports/7489.ar.en.2024.pdf) | `GHC.pdf` | 95 |
| [A10 Networks](https://companiesmarketcap.com/annual-reports/8054.ar.en.2024.pdf) | `ATEN.pdf` | 95 |
| [Aramark](https://companiesmarketcap.com/annual-reports/7966.ar.en.2024.pdf) | `ARMK.pdf` | 66 |
| [Kyndryl](https://companiesmarketcap.com/annual-reports/72171.ar.en.2024.pdf) | `KD.pdf` | 35 |
| [Fluor Corporation](https://companiesmarketcap.com/annual-reports/7556.ar.en.2024.pdf) | `FLR.pdf` | 86 |
| [Texas Instruments](https://companiesmarketcap.com/annual-reports/59.ar.en.2024.pdf) | `TXN.pdf` | 43 |
| [PC Connection](https://companiesmarketcap.com/annual-reports/1506.ar.en.2024.pdf) | `CNXN.pdf` | 79 |
| [Astronics Corporation](https://companiesmarketcap.com/annual-reports/6620.ar.en.2024.pdf) | `ATRO.pdf` | 67 |
| [PennyMac Financial Services](https://companiesmarketcap.com/annual-reports/7068.ar.en.2024.pdf) | `PFSI.pdf` | 131 |
| [Otter Tail](https://companiesmarketcap.com/annual-reports/1546.ar.en.2024.pdf) | `OTTR.pdf` | 71 |
| [Genworth Financial](https://companiesmarketcap.com/annual-reports/7511.ar.en.2024.pdf) | `GNW.pdf` | 194 |
| [Teleflex](https://companiesmarketcap.com/annual-reports/376.ar.en.2024.pdf) | `TFX.pdf` | 50 |
| [Ferguson Enterprises](https://companiesmarketcap.com/annual-reports/13130.ar.en.2024.pdf) | `FERG.pdf` | 91 |
| [Crane Company](https://companiesmarketcap.com/annual-reports/7691.ar.en.2024.pdf) | `CR.pdf` | 88 |
| [UFP Technologies](https://companiesmarketcap.com/annual-reports/870.ar.en.2024.pdf) | `UFPT.pdf` | 48 |
| [Consolidated Edison](https://companiesmarketcap.com/annual-reports/155.ar.en.2024.pdf) | `ED.pdf` | 161 |
| [Merit Medical Systems](https://companiesmarketcap.com/annual-reports/1755.ar.en.2024.pdf) | `MMSI.pdf` | 87 |
