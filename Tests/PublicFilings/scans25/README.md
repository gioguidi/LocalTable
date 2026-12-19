# Public paper scans for LocalTable 2.5

These 100 table excerpts come from 100 pages in 50 corporate reports dated 1977. The [University of Alberta Library collection](https://archive.org/details/larc) contains physical scans, including color paper, skew, print defects, and occasional pen marks. The repository stores the transcriptions and checksums. Source PDFs and rendered images stay outside Git.

| Measure | [Development](scans-dev.json) | [Blind test](scans-test.json) |
| --- | ---: | ---: |
| Issuers | 15 | 35 |
| Pages | 30 | 70 |
| Income or operations | 14 | 32 |
| Changes in financial position or funds | 15 | 29 |
| Assets | 1 | 9 |
| Numeric targets | 291 | 687 |
| Of which negative | 9 | 28 |

Use development for changes. Freeze the reader and evaluation method before opening test results. Compare paired outcomes by issuer because both pages can share typography. Once results inform development, use a fresh sample for the next blind estimate.

This is a convenience sample of short, upright, English-language tables from one historical collection. It measures recognition after selecting a table. Full-page detection, phone photos, handwritten tables, and present-day documents require separate evaluation. The test includes only 28 negative amounts.

## Rebuild and verify

Run the offline tests from the repository root with Python 3.13. To recreate either group, save that group's linked PDFs under their original filenames in `dist/scans25-reports/`. Use Poppler 26.12.0 on macOS to reproduce the exact PNGs and choose an unused output directory.

```sh
python3.13 -IBS Tests/PublicFilings/scans25/test_scans25.py
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set scans25-dev \
  --sources dist/scans25-reports --work dist/scans25-dev
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set scans25-test \
  --sources dist/scans25-reports --work dist/scans25-test
(cd dist/scans25-test && shasum -a 256 -c LOCK.sha256)
```

The [rebuild script](../archival/rebuild.py) verifies every source PDF, reference grid, rendered image, and final checksum file. It prepares `images/`, `images.json`, `references.json`, and `LOCK.sha256`. No command above performs OCR. The [reader workflow](../independent/README.md#rebuild-and-run) is separate.

## Sampling and transcription

We fixed the [selection rule](selection.md) and [candidate order](order.txt) before transcription. The catalog query returned 5,460 records and yielded 508 candidates after filtering. We used the first 50 eligible reports in hash order. Of the first 52 candidates, [Fraser](https://archive.org/details/Fras0873_1977) was an illustrated company history without two qualifying statements, and [Toronto-Dominion](https://archive.org/details/Toro0451_1977) appeared in an earlier benchmark.

- Issuer separation uses the reporting companies at the time of the statements. Subsequent mergers can connect formerly separate companies (e.g., [Placer and Campbell Red Lake in 1987](https://digital.library.mcgill.ca/hrcorpreports/search/detail.php?ID=681&company=Placer+Dome+Inc.))
- We preferred income and funds statements. Where both appeared on the same PDF page, we used a different page for the second excerpt. In the United Canadian Shares report, both excerpts belong to its wholly owned subsidiary Canadian Indemnity (PDF page 6, note 1). Reed Stenhouse is printed as Reed Shaw Osler (PDF page 3 explains the proposed name change)
- Each source page contains large raster images. We rendered the crops with `pdftoppm` at 160 dpi, except Confederation Life at 280 dpi to compensate for the smaller PDF page dimensions. Both groups rebuilt byte-for-byte from the locked manifests
- Crop coordinates are the requested left, top, width, and height in pixels. Poppler stops at the right page edge on General Bakeries income (898 pixels wide) and Canadian Realty Investors assets (1,107 pixels wide). All figures remain visible
- We transcribed visible figures without using the PDF text layer or reader output. A second visual check covered all 70 test images. We joined wrapped text, omitted dotted leaders, and kept distinct printed columns for offset subtotals. Separate note numbers and section labels count as labels. Headers spanning two years occupy the left cell of the span
- Blanks and printed dashes are distinct. The Gulf Oil funds statement prints `.4`, recorded as `0.4` so the fixed scorer counts it as numeric. Kiena's funds excerpt has no repeated year header. Parentheses denote negative amounts, and an expense or deduction alone does not imply a printed minus sign

The [offline tests](test_scans25.py) check source order, distinct reports and pages, hashes, target counts, and printed arithmetic. They preserve two discrepancies in [Stuart House](https://archive.org/download/Stua1382_1977/Stua1382_1977.pdf). On PDF page 5 the 1977 gross margin and commission income sum to 3,769,131 while the page prints 3,679,131. On PDF page 8 the 1976 components sum to 336,434 while the page prints 336,364. Both reference grids retain the printed values.

## Source PDFs

Page numbers are one-based PDF positions in the order of the excerpts. The catalog names and original filenames match the manifests.

### Development

| Report | Filename | Pages |
| --- | --- | --- |
| [Maritime Telegraph and Telephone Company Ltd](https://archive.org/download/Mari2853_1977/Mari2853_1977.pdf) | `Mari2853_1977.pdf` | 14, 15 |
| [Texaco Canada Inc](https://archive.org/download/Texa1306_1977/Texa1306_1977.pdf) | `Texa1306_1977.pdf` | 19, 22 |
| [Drummond McCall and Company Ltd](https://archive.org/download/Drum2756_1977/Drum2756_1977.pdf) | `Drum2756_1977.pdf` | 11, 13 |
| [Page Petroleum Ltd.](https://archive.org/download/Page1628_1977/Page1628_1977.pdf) | `Page1628_1977.pdf` | 14, 15 |
| [Westburne International Industries Ltd.](https://archive.org/download/West2202_1977/West2202_1977.pdf) | `West2202_1977.pdf` | 7, 11 |
| [Federal Pioneer Limited](https://archive.org/download/Fede2310_1977/Fede2310_1977.pdf) | `Fede2310_1977.pdf` | 10, 14 |
| [Guaranty Trust Company of Canada](https://archive.org/download/Guar1784_1977/Guar1784_1977.pdf) | `Guar1784_1977.pdf` | 9, 12 |
| [Placer Development Ltd](https://archive.org/download/Plac1853_1977/Plac1853_1977.pdf) | `Plac1853_1977.pdf` | 23, 26 |
| [Canadian Hydrocarbons Ltd](https://archive.org/download/Cana1631_1977/Cana1631_1977.pdf) | `Cana1631_1977.pdf` | 14, 15 |
| [Witco Chemical Corp](https://archive.org/download/Witc0805_1977/Witc0805_1977.pdf) | `Witc0805_1977.pdf` | 16, 19 |
| [Bankeno Mines Ltd](https://archive.org/download/Bank2740_1977/Bank2740_1977.pdf) | `Bank2740_1977.pdf` | 4, 7 |
| [Dover Industries Ltd](https://archive.org/download/Dove2291_1977/Dove2291_1977.pdf) | `Dove2291_1977.pdf` | 7, 8 |
| [Conuco Ltd](https://archive.org/download/Conu1507_1977/Conu1507_1977.pdf) | `Conu1507_1977.pdf` | 6, 7 |
| [Genstar Limited](https://archive.org/download/Gens1809_1977/Gens1809_1977.pdf) | `Gens1809_1977.pdf` | 37, 40 |
| [Campeau Corporation](https://archive.org/download/Camp2802_1977/Camp2802_1977.pdf) | `Camp2802_1977.pdf` | 11, 13 |

### Blind test

| Report | Filename | Pages |
| --- | --- | --- |
| [Summit Resources Limited](https://archive.org/download/Summ1366_1977/Summ1366_1977.pdf) | `Summ1366_1977.pdf` | 10, 11 |
| [Simcoe Erie Investors Ltd](https://archive.org/download/Simc1158_1977/Simc1158_1977.pdf) | `Simc1158_1977.pdf` | 13, 14 |
| [Saskatchewan Co-operative Credit Society Ltd](https://archive.org/download/Sask2700_1977/Sask2700_1977.pdf) | `Sask2700_1977.pdf` | 26, 25 |
| [Kiena Gold Mines Limited](https://archive.org/download/Kien0455_1977/Kien0455_1977.pdf) | `Kien0455_1977.pdf` | 3, 4 |
| [Strathearn House Group Ltd](https://archive.org/download/Stra1378_1977/Stra1378_1977.pdf) | `Stra1378_1977.pdf` | 8, 9 |
| [Torstar Corporation](https://archive.org/download/Tors0448_1977/Tors0448_1977.pdf) | `Tors0448_1977.pdf` | 12, 13 |
| [United Canadian Shares Ltd](https://archive.org/download/Unit0135_1977/Unit0135_1977.pdf) | `Unit0135_1977.pdf` | 12, 13 |
| [Harding Carpets Ltd](https://archive.org/download/Hard0008_1977/Hard0008_1977.pdf) | `Hard0008_1977.pdf` | 13, 15 |
| [Gulf Oil Canada Limited](https://archive.org/download/Gulf1726_1977/Gulf1726_1977.pdf) | `Gulf1726_1977.pdf` | 24, 25 |
| [Wardair International Ltd.](https://archive.org/download/Ward2339_1977/Ward2339_1977.pdf) | `Ward2339_1977.pdf` | 8, 9 |
| [Q Broadcasting Ltd.](https://archive.org/download/QBro1858_1977/QBro1858_1977.pdf) | `QBro1858_1977.pdf` | 3, 6 |
| [IAC Ltd](https://archive.org/download/IACL1452_1977/IACL1452_1977.pdf) | `IACL1452_1977.pdf` | 12, 16 |
| [Confederation Life Insurance Company](https://archive.org/download/Conf2654_1977/Conf2654_1977.pdf) | `Conf2654_1977.pdf` | 11, 13 |
| [Silver Standard Mines Ltd](https://archive.org/download/Silv1155_1977/Silv1155_1977.pdf) | `Silv1155_1977.pdf` | 13, 14 |
| [Fathom Oceanology Ltd](https://archive.org/download/Fath2317_1977/Fath2317_1977.pdf) | `Fath2317_1977.pdf` | 8, 9 |
| [St. Lawrence Cement](https://archive.org/download/StLa2709_1977/StLa2709_1977.pdf) | `StLa2709_1977.pdf` | 8, 9 |
| [Cae Industries Ltd](https://archive.org/download/CaeI2810_1977/CaeI2810_1977.pdf) | `CaeI2810_1977.pdf` | 14, 15 |
| [Canadian National Railways](https://archive.org/download/Cana2042_1977/Cana2042_1977.pdf) | `Cana2042_1977.pdf` | 28, 29 |
| [Handy Andy Company](https://archive.org/download/Hand0015_1977/Hand0015_1977.pdf) | `Hand0015_1977.pdf` | 5, 8 |
| [Canadian Cellulose Company Ltd](https://archive.org/download/Cana4506_1977/Cana4506_1977.pdf) | `Cana4506_1977.pdf` | 13, 16 |
| [American Eagle Petroleums Ltd](https://archive.org/download/Amer2888_1977/Amer2888_1977.pdf) | `Amer2888_1977.pdf` | 10, 11 |
| [BM-RT Realty Investments](https://archive.org/download/BMRT2861_1977/BMRT2861_1977.pdf) | `BMRT2861_1977.pdf` | 9, 10 |
| [General Bakeries Ltd](https://archive.org/download/Gene1344_1977/Gene1344_1977.pdf) | `Gene1344_1977.pdf` | 10, 8 |
| [Somerville Belkin Industries Ltd](https://archive.org/download/Some0104_1977/Some0104_1977.pdf) | `Some0104_1977.pdf` | 9, 6 |
| [Bank of Nova Scotia](https://archive.org/download/Bank2735_1977/Bank2735_1977.pdf) | `Bank2735_1977.pdf` | 42, 41 |
| [Reed Stenhouse Companies Ltd](https://archive.org/download/Reed2420_1977/Reed2420_1977.pdf) | `Reed2420_1977.pdf` | 30, 32 |
| [Canadian Realty Investors](https://archive.org/download/Cana2028_1977/Cana2028_1977.pdf) | `Cana2028_1977.pdf` | 8, 9 |
| [Phillips Cables Ltd](https://archive.org/download/Phil1439_1977/Phil1439_1977.pdf) | `Phil1439_1977.pdf` | 9, 10 |
| [Enex Resources Ltd (N.P.L)](https://archive.org/download/Enex4450_1977/Enex4450_1977.pdf) | `Enex4450_1977.pdf` | 10, 11 |
| [Peoples Department Stores Ltd](https://archive.org/download/Peop1438_1977/Peop1438_1977.pdf) | `Peop1438_1977.pdf` | 14, 15 |
| [Canadian Cablesystems Limited](https://archive.org/download/Cana0510_1977/Cana0510_1977.pdf) | `Cana0510_1977.pdf` | 11, 12 |
| [Stuart House International Ltd](https://archive.org/download/Stua1382_1977/Stua1382_1977.pdf) | `Stua1382_1977.pdf` | 5, 8 |
| [Tara Exploration and Development Company Ltd](https://archive.org/download/Tara1185_1977/Tara1185_1977.pdf) | `Tara1185_1977.pdf` | 16, 18 |
| [Moore Corporation Ltd](https://archive.org/download/Moor0356_1977/Moor0356_1977.pdf) | `Moor0356_1977.pdf` | 12, 13 |
| [Campbell Red Lake Mines Ltd](https://archive.org/download/Camp2806_1977/Camp2806_1977.pdf) | `Camp2806_1977.pdf` | 9, 12 |
