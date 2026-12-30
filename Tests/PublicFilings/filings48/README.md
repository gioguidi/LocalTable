# US annual reports, collection 48

These [eight excerpts](financial-test.json) contain **149 numeric targets in 61 amount rows**, including 25 negatives and 81 decimals. Six printed dashes stay distinct from zero. Four tables compare two years and four compare three.

Each report supplies one table. Use eight report groups when estimating uncertainty. These digital filings favor regular columns, accessible PDFs, and readable native text. They provide little evidence about photographed tables or paper scans.

## Rebuild

Save the 2024 reports below in `dist/filings48-reports/` using the listed names. PDF page numbers include covers. Keep PDFs and generated images out of Git.

| Issuer | File | Page |
| --- | --- | --- |
| [Exelixis](https://companiesmarketcap.com/annual-reports/2266.ar.en.2024.pdf) | `EXEL.pdf` | 114 |
| [Lindsay Corporation](https://companiesmarketcap.com/annual-reports/7281.ar.en.2024.pdf) | `LNN.pdf` | 67 |
| [Neurocrine Biosciences](https://companiesmarketcap.com/annual-reports/1685.ar.en.2024.pdf) | `NBIX.pdf` | 204 |
| [Intuitive Surgical](https://companiesmarketcap.com/annual-reports/491.ar.en.2024.pdf) | `ISRG.pdf` | 101 |
| [Peoples Bancorp](https://companiesmarketcap.com/annual-reports/1489.ar.en.2024.pdf) | `PEBO.pdf` | 136 |
| [Snap-on](https://companiesmarketcap.com/annual-reports/362.ar.en.2024.pdf) | `SNA.pdf` | 127 |
| [Portland General Electric](https://companiesmarketcap.com/annual-reports/3371.ar.en.2024.pdf) | `POR.pdf` | 103 |
| [Avantor](https://companiesmarketcap.com/annual-reports/7931.ar.en.2024.pdf) | `AVTR.pdf` | 88 |

Run from the repository root with a fresh output folder. We used Python 3.13.18 and Poppler 26.12.0 on macOS. The tests need only Python.

```sh
python3.13 -IBS Tests/PublicFilings/filings48/test_filings48.py
python3.13 -IBS Tests/PublicFilings/filings48/rebuild.py \
  --sources dist/filings48-reports --work dist/filings48-test
(cd dist/filings48-test && shasum -a 256 -c LOCK.sha256)
```

The [shared extractor](../filings23/rebuild.py) checks PDFs, grids, images, and indexes. Two builds matched byte for byte. The SHA-256 of `LOCK.sha256` is `9053cfc00358f8c211f5cebfe540ccccca3dd5a1de08caaa38f9607c449ab0af`. Other fonts, renderer versions, or source revisions can change the hashes.

## Selection and validation

We screened pages 1–25 of the [US issuer index](https://companiesmarketcap.com/usa/largest-companies-in-the-usa-by-market-cap/) and excluded prior test tickers and report IDs through collection 47. We ranked 1,829 candidates by SHA-256 of `LocalTable filings48/TICKER`. The first 36 had transfer limits of 25 MB and 60 seconds each, the next 72 had 16 MB and 115 seconds. Seventeen reports downloaded. We used the first eight qualifying issuers.

<details>
<summary>Screened tickers in rank order</summary>

COO, ADIG, MAMA, VNT, WWW, XRPN, UMBF, QMCO, AAMI, POWW, CALX, BTU, ANAB, WRLD, EFSC, SHLS, KLRA, FSS, APA, ASPN, CPT, RCUS, PRTH, TILE, CNNE, CDP, SGMT, BXMT, MG, OBT, AMRX, ASIC, VMD, LRN, DAKT, CWT, CVSA, ANT, PPLI, LAW, EXEL, OPFI, PUBM, IART, PHAT, JAKK, GHM, L, LNN, DIN, DCO, WNC, WULF, SNEX, BBWI, IFF, APPS, QNT, OPK, NBIX, WBI, ISRG, ALB, CPAY, HIPO, PCB, DNA, STGW, DDI, SEPN, INOD, PEBO, LLY, SNA, WRB, POR, VREX, CELH, CRDO, CBL, CTS, TBI, ACDC, USPH, TMP, COAG, FORM, VSTM, OXY, ROG, AVTR, DVN, PGNY, INSP, COTY, SECZ, HTO, GBDC, CVBF, KBH, KRNY, ENPH, SI, KRYS, PLTR, ARCB, UNP, PLAY

</details>

We followed [collection 45’s criteria](../filings45/README.md#selection-and-validation), alternating the preferred column count by selected issuer and ranking excerpts by SHA-256 of `LocalTable filings48/TICKER/PAGE/START`. We excluded a mixed two-page spread and ended Avantor at its financing subtotal to avoid partial dotted leaders. We kept [heading and section coordinates](../filings40/README.md#heading-and-section-annotations) and joined five wrapped labels. No recognition results informed selection or transcription.

We checked all images visually. Poppler word positions and layout mode agreed. A separate PyMuPDF 1.26.5 character-position check matched all 255 populated cells after normalizing spacing, Unicode, and decorative leaders. Of 33 selected arithmetic checks with fully numeric terms, 32 matched exactly. Neurocrine’s 2024 components sum to 461.7 million. We kept the printed total of 461.6 million. The gap is consistent with rounding to tenths.

No case name, image hash, or normalized grid repeated within this set or against prior local reference archives. The [shared amount-pair screen](../filings45/README.md#selection-and-validation) also found no overlap.
