# Public annual reports, collection 42

The [eight excerpts](financial-test.json) have two amount columns, 2024 and 2023. Four retain statement titles (55 numeric targets). Four start at the date headings (34 targets). The 89 amounts include eight decimals and no negatives or percentages. A printed dash stays separate from zeros. This small, deliberately balanced set tests digital layouts. Differences between the two groups can also reflect issuer and table contents.

## Rebuild

Save these issuer reports under `dist/filings42-reports/` using the listed names. CompaniesMarketCap hosts the linked copies. Page numbers include covers.

| Report | Local file | Page | Statement title | Scale in excerpt |
| --- | --- | ---: | --- | --- |
| [Acadia Pharmaceuticals](https://companiesmarketcap.com/annual-reports/3538.ar.en.2024.pdf) | `ACAD.pdf` | 96 | Yes | Thousands |
| [Globalstar](https://companiesmarketcap.com/annual-reports/2864.ar.en.2024.pdf) | `GSAT.pdf` | 80 | No | Unspecified |
| [Highwoods Properties](https://companiesmarketcap.com/annual-reports/7439.ar.en.2024.pdf) | `HIW.pdf` | 55 | Yes | Thousands |
| [Blackbaud](https://companiesmarketcap.com/annual-reports/6528.ar.en.2024.pdf) | `BLKB.pdf` | 99 | No | Thousands |
| [ADT](https://companiesmarketcap.com/annual-reports/8033.ar.en.2024.pdf) | `ADT.pdf` | 141 | Yes | Thousands |
| [AGNC Investment](https://companiesmarketcap.com/annual-reports/2713.ar.en.2024.pdf) | `AGNC.pdf` | 74 | No | Unspecified |
| [Euronet Worldwide](https://companiesmarketcap.com/annual-reports/2282.ar.en.2024.pdf) | `EEFT.pdf` | 83 | Yes | Millions |
| [Ventas](https://companiesmarketcap.com/annual-reports/536.ar.en.2024.pdf) | `VTR.pdf` | 87 | No | Unspecified |

Run from the repository root with a fresh output directory. We used Python 3.13.18 and Poppler 26.12.0. The unit tests require only Python.

```sh
python3.13 -IBS Tests/PublicFilings/filings42/test_filings42.py
python3.13 -IBS Tests/PublicFilings/filings42/rebuild.py \
  --sources dist/filings42-reports --work dist/filings42-test
(cd dist/filings42-test && shasum -a 256 -c LOCK.sha256)
```

Two builds matched byte for byte. The SHA-256 of `LOCK.sha256` is `af34fbcd79730fb388c86184c8f9ceecd99c0b8eecb63ce2e64f9a65c0ffdbda`. Changes to PDFs, fonts, or renderer versions can affect hashes.

## Selection and validation

We used [the prior issuer pool](../filings41/README.md#selection-and-validation), excluding all 80 candidates screened in collection 41. We ranked the remaining 174 tickers by SHA-256 of `LocalTable filings42/TICKER`. The first 35 yielded nine 2024 PDFs under the 42-second, 21 MB transfer limits. CPK lacked an eligible excerpt.

BBT, ACAD, CNR, GSAT, HIW, ALRM, RHLD, EQIX, MGRC, CALM, BLKB, ALH, RL, ADT, WU, AGNC, ABSI, TIC, TSLX, EEFT, CPK, ALMR, PCVX, MIR, IDYA, DIOD, WFRD, KBH, BULL, HYMC, FMCC, WTS, APPN, CRSR, VTR

The batches also screened 45 candidates after the cutoff.

HLI, HAPN, MSA, LSCC, BHRB, FPS, LCLN, MAC, AXTI, ESRT, RRX, MTD, EXEL, QS, OBK, HNGE, PNFP, DD, WOLF, GATX, HON, MLI, ACT, UBSI, AGX, NRIX, CLBK, DGII, FTNT, CNMD, VSEC, TSHA, PURR, RAL, PODD, SPHR, KR, FORM, GTLB, CG, BRZE, CPNG, AAL, INNV, ARE

We favored a balance sheet with its printed title where available, taking one excerpt per issuer. We ranked eligible excerpts within each group by SHA-256 of `LocalTable filings42/TICKER/PAGE/START`, using the one-based PDF page and the zero-based line index of the year heading. We required one label column, two annual periods, three to ten populated rows, five or more amounts, and a dollar sign. Excerpts may omit notes, surrounding prose, or later rows.

The extractor adds `prefixRows` physical lines above the [ordinary annual headings](../filings23/rebuild.py), including the issuer, title, and printed units where present. ADT retains its parent-company qualifier. Blackbaud repeats the date above both columns. Its `periodCell` marks the first date. Blank spacers are omitted. No units are inferred from outside an excerpt.

No earlier case names, image hashes, normalized grids, or amount pairs meeting the prior exclusion threshold matched among 5,408 archived images and 5,367 distinct reference grids. We visually checked all eight crops, verified each clip in two Poppler modes, and matched all 185 populated cells with PyMuPDF 1.26.5 after aligning page origins and normalizing Unicode, spacing, and decorative leaders. No recognition results informed preparation.
