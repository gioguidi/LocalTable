# US annual reports, collection 47

The [eight excerpts](financial-test.json) cover **120 numeric targets in 56 rows from eight issuers**. There are 19 negatives and 24 amounts with decimal points. Thirteen printed dashes remain separate from zero, including eleven from Esquire. Four tables compare two years and four compare three.

Each report provides one table. Use eight report groups when estimating uncertainty. This small sample favors digital US filings with regular columns and readable native text. It provides little evidence about paper scans, photos, or irregular layouts.

## Rebuild

Save these 2024 reports in `dist/filings47-reports/` using the filenames below. PDF page numbers include covers. Keep PDFs and generated images out of Git.

| Issuer | File | Page |
| --- | --- | --- |
| [ONE Gas](https://companiesmarketcap.com/annual-reports/7115.ar.en.2024.pdf) | `OGS.pdf` | 78 |
| [Morningstar](https://companiesmarketcap.com/annual-reports/6144.ar.en.2024.pdf) | `MORN.pdf` | 138 |
| [Esquire Financial Holdings](https://companiesmarketcap.com/annual-reports/141042.ar.en.2024.pdf) | `ESQ.pdf` | 59 |
| [Eastern Bankshares](https://companiesmarketcap.com/annual-reports/52315.ar.en.2024.pdf) | `EBC.pdf` | 167 |
| [MasTec](https://companiesmarketcap.com/annual-reports/3272.ar.en.2024.pdf) | `MTZ.pdf` | 79 |
| [Veralto](https://companiesmarketcap.com/annual-reports/92207.ar.en.2024.pdf) | `VLTO.pdf` | 79 |
| [Walker & Dunlop](https://companiesmarketcap.com/annual-reports/6751.ar.en.2024.pdf) | `WD.pdf` | 55 |
| [YETI Holdings](https://companiesmarketcap.com/annual-reports/615.ar.en.2024.pdf) | `YETI.pdf` | 80 |

Run from the repository root with a fresh output folder. We used Python 3.13.18 and Poppler 26.12.0 on macOS. The tests need only Python.

```sh
python3.13 -IBS Tests/PublicFilings/filings47/test_filings47.py
python3.13 -IBS Tests/PublicFilings/filings47/rebuild.py \
  --sources dist/filings47-reports --work dist/filings47-test
(cd dist/filings47-test && shasum -a 256 -c LOCK.sha256)
```

The [shared extractor](../filings23/rebuild.py) checks the PDFs, grids, images, and indexes. Poppler warned about embedded fonts. Two builds matched byte for byte. The SHA-256 of `LOCK.sha256` is `02138029f5145cdbb95689d760cc726ef245b6cb7deb0c552ce60116419ad2fc`. Other fonts, renderer versions, or PDF revisions can change the hashes.

## Selection and validation

We revisited candidates screened in collections 36–43, excluding earlier test issuers and report IDs through 46. We ranked each batch by SHA-256 of `LocalTable filings47/TICKER`. The first 13 reports yielded three eligible issuers. We screened another 50 candidates, then used the first eight qualifying issuers overall. No reader predictions informed selection.

<details>
<summary>Screening order</summary>

First batch from [collection 36](../filings36/README.md), 25 MB and 185 seconds per file

LOB, OGS, HE, CORZ, AAT, MORN, CAH, FFIN, DOCU, ONC, ESQ, JBLU, EMR

Second batch from collections 37–43, 16 MB and 80 seconds per file

TILE, TRN, PGR, HPQ, A, NRIX, EBC, MTZ, FISV, KHC, GFS, NSIT, BMRN, VLTO, COMP, HCSG, RIOT, AAOI, EHC, MBIN, TMDX, MGRC, LDOS, CPK, CPNG, FLNC, PCTY, WD, YETI, VSEC, CLOV, ANDE, MLI, NBTB, DD, UBSI, SNDK, ALMR, XYZ, MRP, EFOR, TRS, URBN, WOR, FHB, RAL, GENB, LSCC, SGI, CALM

</details>

We followed [collection 45’s selection rules](../filings45/README.md#selection-and-validation) with the seed `LocalTable filings47/TICKER/PAGE/START`. Across both batches, we preferred two years for odd issuer ranks and three for even ranks. No case repeated a name, image hash, or normalized grid within this set or against 6,051 archived images and 6,010 distinct normalized grids through collection 46. The shared amount-pair screen excluded two Veralto candidates.

[Heading and section coordinates](../filings40/README.md#heading-and-section-annotations) are zero-based. YETI’s three fiscal years end on different days. We kept each caption above its matching year and the repeated labels under the current and deferred tax headings. Units outside the excerpts are excluded.

We checked every crop visually. Poppler word positions and layout mode agreed. A separate PyMuPDF 1.26.5 character-position check matched all 230 populated cells after normalizing Unicode, spacing, and decorative leaders. All 23 selected arithmetic checks with fully numeric terms across six tables reconciled exactly.
