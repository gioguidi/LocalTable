# Public annual reports, collection 41

Eight new report excerpts contain **117 numeric targets in 51 rows**, including six negative amounts and two percentages. The [manifest](financial-test.json) keeps eight dashes distinct from blanks and zeros. These digital reports favor regular US annual columns and readable PDF text. Use them as a control alongside genuine paper scans.

## Sources and rebuild

Save these issuer reports under `dist/filings41-reports/` using the listed filenames. Page numbers include covers. CompaniesMarketCap hosts the linked copies.

| Report | Local file | Page | Detail visible in the crop |
| --- | --- | ---: | --- |
| [Silgan Holdings](https://companiesmarketcap.com/annual-reports/1178.ar.en.2024.pdf) | `SLGN.pdf` | 106 | Thousands, eight dashes |
| [Prudential Financial](https://companiesmarketcap.com/annual-reports/336.ar.en.2024.pdf) | `PRU.pdf` | 56 | Millions below full dates |
| [Oshkosh](https://companiesmarketcap.com/annual-reports/7102.ar.en.2024.pdf) | `OSK.pdf` | 101 | Repeated labels across two sections |
| [Scotts Miracle-Gro](https://companiesmarketcap.com/annual-reports/7002.ar.en.2024.pdf) | `SMG.pdf` | 105 | September year-end |
| [Planet Fitness](https://companiesmarketcap.com/annual-reports/3363.ar.en.2024.pdf) | `PLNT.pdf` | 106 | Three periods with detached dollar signs |
| [Badger Meter](https://companiesmarketcap.com/annual-reports/2963.ar.en.2024.pdf) | `BMI.pdf` | 50 | Thousands below years |
| [Pebblebrook Hotel Trust](https://companiesmarketcap.com/annual-reports/7071.ar.en.2024.pdf) | `PEB.pdf` | 41 | Percentages above dollar amounts |
| [Cracker Barrel](https://companiesmarketcap.com/annual-reports/6385.ar.en.2024.pdf) | `CBRL.pdf` | 79 | Different fiscal dates and two inventory rows |

Run from the repository root with a fresh output directory. We used Python 3.13.18 and Poppler 26.12.0. The offline unit tests need only Python.

```sh
python3.13 -IBS Tests/PublicFilings/filings41/test_filings41.py
python3.13 -IBS Tests/PublicFilings/filings41/rebuild.py \
  --sources dist/filings41-reports --work dist/filings41-test
(cd dist/filings41-test && shasum -a 256 -c LOCK.sha256)
```

The [shared extractor](../filings23/rebuild.py) checks source files, images, grids, and indexes. Two runs produced byte-identical files. The SHA-256 of `LOCK.sha256` is `f93f89fa10a0fad00b615605d5129292435e7ce8441d9510986634c450649995`. PDF revisions, fonts, and renderer versions can affect hashes.

## Selection and validation

We followed [collection 40](../filings40/README.md#selection-and-checks), excluding all 80 screened candidates from each of collections 36 through 40. We ranked the remaining 254 tickers by SHA-256 of `LocalTable filings41/TICKER`. The first 36 produced eight 2024 PDFs within the 20-second, 21 MB transfer limits. Availability affects selection.

KKR, SLGN, PRU, ADSK, PLD, CART, OSK, GRAL, DECK, MBIN, DBD, NGL, ACHC, FWONK, NP, WSM, SMG, ASB, DKNG, BANC, XYZ, LNTH, CSQR, COTY, CRK, WLK, AR, PLNT, RELY, BMI, PEB, PAG, GPCR, FROG, PTCT, CBRL

The two batches screened 44 additional candidates beyond the cutoff.

CFR, VLTO, SPCX, HUM, RARE, PSNL, OLN, IONQ, WERN, WD, CF, SPH, NDAQ, HGV, PTGX, TTC, CXM, RBC, RIVN, BXMT, ALX, NHI, AMG, MTH, INDB, CIFR, ILMN, RIOT, MTZ, BRVE, POWI, EXLS, LKFN, EHC, JBTM, O, OLLI, VRT, HUBS, IRTC, FIGS, HAE, PWR, PPLI

Each excerpt ranked first among eligible tables by SHA-256 of `LocalTable filings41/TICKER/PAGE/START`, using the one-based PDF page and the zero-based line index of the year heading. We required one label column, two or three consecutive years ending in 2024, three to ten populated rows, five or more amounts, and a dollar sign. Crops may omit earlier titles or later rows.

The [heading annotations](../filings40/README.md#heading-and-section-annotations) use zero-based row and column coordinates. A null period or scale means no separate shared heading is visible. `sectionRows` marks standalone lines. Silgan's deduction list ends at its subtotal. The standard [association score](../ASSOCIATION.md) does not use this metadata, so repeated labels may remain unresolved.

No case names, image hashes, normalized grids, or overlapping amount pairs meeting the prior exclusion threshold matched the 5,369 archived images or 5,328 distinct reference grids. We visually checked all eight crops, reconciled 22 printed subtotals, and verified each clip with two Poppler extraction modes. A separate PyMuPDF 1.26.5 character-position check matched all 207 populated entries after normalizing Unicode, spacing, and decorative leaders. No recognition results informed selection or annotation.
