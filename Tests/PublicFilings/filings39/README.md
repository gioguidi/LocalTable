# Public annual reports, collection 39

The [frozen manifest](financial-test.json) covers 20 additional issuers. It contains **290 numeric targets across 123 populated financial rows**, including 32 negative values and two percentages. The references preserve 25 printed dashes separately from zeros and blanks.

This collection measures recognition on excerpts from digital annual reports. Selection favors regular annual columns, readable native PDF text, and complete rows. Only one table contains percentages. Evaluate paper scans and photos separately, compare readers on the same images, and estimate uncertainty by issuer. Use fresh reports for evaluating any changes suggested by these results.

| Coverage | Count |
| --- | ---: |
| Tables with one, two, or three heading rows | 4, 15, 1 |
| Tables with three annual periods | 11 |
| Standalone section headings | 18 across 8 tables |
| Labels or headings spanning two lines | 9 across 6 tables |
| Numbers with thousands separators | 187 |
| Numbers with decimal points | 58 |
| Tables with negatives | 8 |

## Reproduce the sample

Save the [source PDFs](#source-reports) under `dist/filings39-reports/` using the listed filenames. Run from the repository root with a fresh output directory. Only the rebuild needs PDFs and Poppler. We used Python 3.13.18 and Poppler 26.12.0 on macOS.

```sh
python3.13 -IBS Tests/PublicFilings/filings39/test_filings39.py
python3.13 -IBS Tests/PublicFilings/filings39/rebuild.py \
  --sources dist/filings39-reports --work dist/filings39-test
(cd dist/filings39-test && shasum -a 256 -c LOCK.sha256)
```

The [shared extractor](../filings23/rebuild.py) checks each PDF, reference grid, image, and index against the manifest. Two builds produced identical files, with a SHA-256 digest of `f722dde6dc1ce7fe8f4b597f1bafcb75bd9990000d870e469895725ad54b6f04` for `LOCK.sha256`. PDF revisions, fonts, or renderer versions may change the digests. Keep downloads and generated images outside Git.

## Selection and verification

We followed [collection 36](../filings36/README.md#selection-and-limits) using its original [US issuer index](https://companiesmarketcap.com/usa/largest-companies-in-the-usa-by-market-cap/) snapshot. Removing all 80 tickers screened in each of collections 36 through [38](../filings38/) left 414 candidates. We ranked them by the SHA-256 of `LocalTable filings39/` followed by the ticker. The index and available reports can change. This list records the order through the twentieth qualifying issuer.

DLR, OFG, AN, BLK, MSGK, IDT, GOLF, IMNM, CASY, IPGP, H, BNL, LFUS, FIVN, LTC, DT, IBOC, EFSC, MGM, IMKTA, FRME, FIS, VERA, CHCO, PRGS, PBT, VRSN, CXT, CPRT, BCC, TMO, ADM, HCSG, DRH, DMRA, EXPE, URBN, AMPL, SBH, KN, MKSI, HWM, VVX, LEA, UFPI, PRSU, BEPC, CCC, MTG, SMCI, PRCT, VRTX, CWEN, WST, CAVA, BR, BFC, SLS, KAI, FA, EXTR, WRBY

Of these 62 candidates, 26 returned 2024 PDFs within 20 seconds and the 21 MB transfer ceiling. The initial batch produced enough eligible reports to skip retries. We found no eligible excerpt in OFG, TMO, EXPE, SMCI, or BFC. We excluded BEPC because the [linked report](https://companiesmarketcap.com/annual-reports/52110.ar.en.2024.pdf) covered the consolidated parent, Brookfield Renewable Partners L.P. The same batch screened 18 additional candidates beyond the cutoff.

EBC, SAH, LYB, SJM, TLN, BKE, MIDD, ANIP, STUB, BEAM, WTTR, ADEA, BLDR, PBLS, RSG, FDXF, IFF, MCY

For each report we took the first qualifying excerpt by the SHA-256 of `LocalTable filings39/TICKER/PAGE/START`, using the one-based PDF page and the zero-based line index of the year heading. We required one label column, two or three consecutive periods ending in 2024, three to ten populated financial rows, at least five amounts, and a dollar sign. Crops preserve the nearest period captions and units within the table. They can omit earlier statement titles, surrounding notes, or subsequent rows.

- LTC Properties’ first candidate had additional columns for property type and yield. We used its next qualifying excerpt
- IDT’s left-aligned year-end caption stays above the units. International Bancshares has a centered unit legend above its years. UFP Industries has separate month and day headings for the two fiscal periods
- IDT, International Bancshares, First Advantage, and Warby Parker have wrapped row labels. Sally Beauty and West Pharmaceutical Services have wrapped section headings. Both retain separate rows above the figures
- Broadridge reports rounded amounts. Its displayed current tax components for 2024 add to 299.1 million while the stated total is 299.0 million. The references keep each printed value

We checked 5,210 prior image records and 5,169 distinct prior grids for duplicate case names, image digests, normalized grids, and overlapping pairs of nonzero absolute amounts from the first two periods. At least two shared pairs covering 40% or more of the smaller set triggered exclusion. No selected excerpt matched an earlier case or another selected excerpt.

Every crop received a visual check. Poppler word positions and layout mode agreed on the complete text. All 543 populated physical entries matched an independent character-position check with PyMuPDF 1.26.5 (MuPDF 1.26.10) after aligning page origins and normalizing Unicode, whitespace, and decorative dot leaders. Nine joins left 534 populated reference cells. No LocalTable predictions informed selection or reference preparation.

## Source reports

These issuer-published reports are hosted by [CompaniesMarketCap](https://companiesmarketcap.com/). Rights remain with the respective owners. Page numbers start at one and include covers.

| Report | Local filename | PDF page |
| --- | --- | ---: |
| [IDT Corporation](https://companiesmarketcap.com/annual-reports/7406.ar.en.2024.pdf) | `IDT.pdf` | 102 |
| [Acushnet Holdings](https://companiesmarketcap.com/annual-reports/8039.ar.en.2024.pdf) | `GOLF.pdf` | 124 |
| [Littelfuse](https://companiesmarketcap.com/annual-reports/1855.ar.en.2024.pdf) | `LFUS.pdf` | 78 |
| [LTC Properties](https://companiesmarketcap.com/annual-reports/3237.ar.en.2024.pdf) | `LTC.pdf` | 94 |
| [International Bancshares Corp](https://companiesmarketcap.com/annual-reports/6159.ar.en.2024.pdf) | `IBOC.pdf` | 81 |
| [MGM Resorts International](https://companiesmarketcap.com/annual-reports/295.ar.en.2024.pdf) | `MGM.pdf` | 63 |
| [Archer-Daniels-Midland](https://companiesmarketcap.com/annual-reports/101.ar.en.2024.pdf) | `ADM.pdf` | 165 |
| [DiamondRock Hospitality Company](https://companiesmarketcap.com/annual-reports/3104.ar.en.2024.pdf) | `DRH.pdf` | 61 |
| [Sally Beauty Holdings](https://companiesmarketcap.com/annual-reports/3437.ar.en.2024.pdf) | `SBH.pdf` | 74 |
| [Knowles](https://companiesmarketcap.com/annual-reports/7319.ar.en.2024.pdf) | `KN.pdf` | 64 |
| [MKS Instruments](https://companiesmarketcap.com/annual-reports/1717.ar.en.2024.pdf) | `MKSI.pdf` | 88 |
| [Howmet Aerospace](https://companiesmarketcap.com/annual-reports/7424.ar.en.2024.pdf) | `HWM.pdf` | 74 |
| [UFP Industries](https://companiesmarketcap.com/annual-reports/871.ar.en.2024.pdf) | `UFPI.pdf` | 25 |
| [CCC Intelligent Solutions](https://companiesmarketcap.com/annual-reports/72243.ar.en.2024.pdf) | `CCC.pdf` | 105 |
| [MGIC Investment](https://companiesmarketcap.com/annual-reports/7256.ar.en.2024.pdf) | `MTG.pdf` | 103 |
| [West Pharmaceutical Services](https://companiesmarketcap.com/annual-reports/6736.ar.en.2024.pdf) | `WST.pdf` | 67 |
| [Broadridge Financial Solutions](https://companiesmarketcap.com/annual-reports/122.ar.en.2024.pdf) | `BR.pdf` | 109 |
| [First Advantage](https://companiesmarketcap.com/annual-reports/72170.ar.en.2024.pdf) | `FA.pdf` | 96 |
| [Extreme Networks](https://companiesmarketcap.com/annual-reports/2257.ar.en.2024.pdf) | `EXTR.pdf` | 56 |
| [Warby Parker](https://companiesmarketcap.com/annual-reports/72125.ar.en.2024.pdf) | `WRBY.pdf` | 98 |
