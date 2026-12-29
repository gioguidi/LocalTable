# Public annual reports, collection 40

Eight new issuers contribute **113 numeric targets in 44 populated rows**. The [manifest](financial-test.json) preserves 23 negative amounts and three printed dashes. These excerpts provide a small control group for the architecture pilot. They cover digital US financial reports with regular columns, readable native text, and visible dollar signs. There are no percentages. Keep results separate from paper scans and reserve new sources for testing subsequent changes.

## Rebuild

Save the eight linked PDFs using the filenames below in `dist/filings40-reports/`. The page numbers include the cover. The issuers published these reports and retain their rights. CompaniesMarketCap hosts the linked copies.

| Report | Local file | Page | Printed scale in crop |
| --- | --- | ---: | --- |
| [Spire](https://companiesmarketcap.com/annual-reports/3448.ar.en.2024.pdf) | `SR.pdf` | 39 | Unspecified |
| [Par Pacific Holdings](https://companiesmarketcap.com/annual-reports/7083.ar.en.2024.pdf) | `PARR.pdf` | 134 | Unspecified |
| [Impinj](https://companiesmarketcap.com/annual-reports/2020.ar.en.2024.pdf) | `PI.pdf` | 83 | Unspecified |
| [The St. Joe Company](https://companiesmarketcap.com/annual-reports/3457.ar.en.2024.pdf) | `JOE.pdf` | 53 | Millions |
| [Tidewater](https://companiesmarketcap.com/annual-reports/6861.ar.en.2024.pdf) | `TDW.pdf` | 49 | Thousands |
| [Douglas Emmett](https://companiesmarketcap.com/annual-reports/7651.ar.en.2024.pdf) | `DEI.pdf` | 53 | Thousands |
| [Ormat Technologies](https://companiesmarketcap.com/annual-reports/7103.ar.en.2024.pdf) | `ORA.pdf` | 104 | Thousands |
| [Biglari Holdings](https://companiesmarketcap.com/annual-reports/7893.ar.en.2024.pdf) | `BH.pdf` | 40 | Unspecified |

Run from the repository root with a fresh output directory. We used Python 3.13.18 and Poppler 26.12.0 on macOS. The tests alone require only Python.

```sh
python3.13 -IBS Tests/PublicFilings/filings40/test_filings40.py
python3.13 -IBS Tests/PublicFilings/filings40/rebuild.py \
  --sources dist/filings40-reports --work dist/filings40-test
(cd dist/filings40-test && shasum -a 256 -c LOCK.sha256)
```

The [shared extractor](../filings23/rebuild.py) checks source files, images, grids, and indexes. Two runs produced byte-identical files. The SHA-256 of `LOCK.sha256` is `4b10dd119351ee3776913c9c69ee9e11df8fc1cb177607a7fe999e1d96091118`. Different PDF revisions, fonts, or renderer versions can change the hashes. Keep reports and generated images out of Git.

## Heading and section annotations

The manifest records zero-based coordinates in the rebuilt reference grids. These annotations are for evaluation only.

- `yearRow` identifies the year above each amount column. The first two reports cover 2024 and 2023. The other six also include 2022
- `periodCell` and `unitCell` identify shared headings by row and column. Each applies to all amount columns. A null means the excerpt supplies no separate caption or scale. Do not infer a multiplier from surrounding prose
- `sectionRows` lists headings governing the following rows until the next section. Impinj uses the same operating lease label in two distinct sections. The two wrapped section headings join into one row each. The shared extractor keeps the printed hyphen and inserts a space at the line break
- Tidewater separates the upper-left scale from the year-end caption. St. Joe and Ormat center the scale below the years. Ormat's final amount row has a two-line label

The standard [association score](../ASSOCIATION.md) uses the existing grid fields. It does not consume these additional annotations. Impinj's repeated labels can therefore remain unresolved even with the correct section order.

## Selection and checks

We used [collection 36's](../filings36/README.md#selection-and-limits) [US issuer index](https://companiesmarketcap.com/usa/largest-companies-in-the-usa-by-market-cap/) snapshot. Removing the 80 candidates screened in each of collections 36 through 39 left 334 tickers. We ranked these by SHA-256 of `LocalTable filings40/` followed by the ticker. The first 54 candidates were

OKE, BJ, KYMR, IMVT, SR, TKO, UEC, VRSK, MKL, HLMN, KHC, IRDM, LGN, LUNR, PRG, JAN, DCOM, DBX, FLNC, PARR, BFLY, PI, JOE, AGCO, POOL, FRMI, FUL, FHB, TDW, RF, SITM, DEI, STBA, SGI, ALKT, SFNC, AMR, CRCT, ZION, RYTM, NEO, PVH, IOSP, CE, TRN, LQDA, HOPE, TILE, BATRA, ORA, CERT, MKTX, MARA, BH

Of these, 13 returned a 2024 PDF within 20 seconds and the 21 MB transfer ceiling. BJ, FHB, ZION, TRN, and TILE had no eligible excerpt. Availability and timing affect the sample. The same batch screened another 26 candidates beyond the cutoff.

AVTR, NUVB, ULCC, TXG, HOOD, WS, TXCP, WFC, FDS, ANDE, GRC, KRYS, ZS, INSW, BYD, PSMT, EAT, AX, CRC, GNRC, ATR, FCFS, ALSN, AUR, MSM, NTRS

Within each report, we took the first eligible excerpt ranked by SHA-256 of `LocalTable filings40/TICKER/PAGE/START`, using the one-based PDF page and the zero-based line index of the year heading. We required one label column, two or three consecutive years ending in 2024, three to ten populated rows, five or more amounts, and a dollar sign. The crop can omit titles, notes, or later rows.

We checked 5,330 earlier image records and 5,289 distinct normalized grids. No case names, image hashes, or normalized grids matched. No table repeated two or more pairs of absolute nonzero amounts in the first two years covering at least 40% of the smaller set. The same checks passed within this collection.

We checked all eight crops visually. Poppler word positions and layout mode agreed on each clip. A separate PyMuPDF 1.26.5 character-position check matched all 199 populated physical entries after normalizing Unicode, spacing, and decorative leaders. Three line joins left 196 populated reference cells. No recognition results informed selection or transcription.
