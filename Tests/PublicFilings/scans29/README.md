# Public paper scans, collection 29

The [independent test](scans-test.json) has **100 excerpts from 50 previously unused annual reports**, with 1,513 numeric targets, including 102 negatives. Each issuer contributes two tables from different pages of a [McGill University Canadian corporate report](https://archive.org/details/canadian-corporate-reports). All 100 tables come from unenhanced paper scans. The repository stores source links, page coordinates, transcriptions, and checksums. The PDFs and PNGs stay outside Git.

| Coverage | Excerpts |
| --- | ---: |
| Income or operations | 45 |
| Funds or changes in financial position | 20 |
| Assets | 12 |
| Other schedules including segments, premiums, and multi-year summaries | 23 |
| Multiple header rows | 68 |
| Three to ten data columns | 26 |
| One or more negative numeric targets | 36 |

There is no development split. Freeze the readers and scoring rules before viewing results. Compare readers on paired inputs, group uncertainty by issuer, and use fresh data for another blind comparison if these results inform changes.

**Limits.** The 100 crops share one archive and contain legible comparative schedules. Whole pages, handwriting, modern filings, and phone photos require separate tests. Selection favors subtotals and opening sections. Figures can repeat between two pages in a report. Narrow layouts dominate, with two data columns in 74 excerpts. The set includes offset totals, bilingual text, multi-line labels, unit lines, uneven backgrounds, skew, and faded ink.

## Reproduce the inputs

Run the offline tests with Python 3.13 from the repository root. To audit and rebuild, put the [original PDFs](#source-pdfs) in `dist/scans29-reports/` under their six-digit filenames, totaling about 507 MB. Use Poppler 26.12.0 as on the original Mac and a fresh output directory. None of these commands runs OCR.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans29/test_scans29.py
  python3.13 -IBS Tests/PublicFilings/scans29/verify_sources.py \
    --sources dist/scans29-reports
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set scans29-test --sources dist/scans29-reports --work dist/scans29-test
  (cd dist/scans29-test && shasum -a 256 -c LOCK.sha256)
)
```

The [source audit](verify_sources.py) uses the [McGill page checks](../scans27/verify_sources.py). It checks the PDF hashes, one raster covering at least 97.5% of each selected page in both dimensions, and no extractable text. The `scan` field gives the raster width and height in pixels and effective horizontal and vertical resolution in the PDF, both 200 ppi. The `crop` field gives left and top offsets, width, and height in pixels at 160 dpi. [Rebuilding](../archival/rebuild.py) renders the original colors with `pdftoppm` and verifies the references, PNGs, and final lock.

## Selection

We fixed the [sampling plan](selection.md) and [candidate list](order.txt) before transcription. The catalogue counts below are a snapshot. Later changes in catalogue metadata can affect the search.

| Catalogue years | Records found | After name and title filters | In frozen order | Selected reports |
| --- | ---: | ---: | ---: | ---: |
| 1950–1959 | 813 | 71 | 48 | 8 |
| 1989–1998 | 541 | 68 | 48 | 14 |
| 1970–1980 | 1,836 | 223 | 48 | 14 |
| 1981–1988 | 2,076 | 79 | 48 | 14 |

We reached 50 eligible reports after 80 candidates. Manifest indices start at zero. The excluded line numbers below start at one.

| Lines in order.txt | Reason |
| --- | --- |
| 14, 19, 42, 54, 57, 64, 66, 75 | Original PDF exceeded 22 MB |
| 6, 9, 13, 15, 25, 28, 44, 72 | Possible overlap by historical name, issuer, or affiliation |
| 35, 51 | No qualifying English schedules |
| 1, 4, 17, 33, 37, 45, 53, 61, 63, 65, 68, 78 | Fewer than two suitable comparative financial schedules on separate pages |

The [tests](test_scans29.py) check for reused report IDs, issuer names, PDF hashes, and crop hashes against earlier paper collections. Screening cannot rule out every historical ownership link. The manifest keeps catalogue names separate from issuer names. In particular, the catalogue creator for Les Réseaux Premier Choix is unrelated to the report. The title and scanned pages identify the company. Computertime shows a six-month period alongside the prior year.

## Reference checks

- We transcribed the printed grids visually. Existing archive search text helped locate schedules and flag figures to recheck against enlarged crops. We checked the original PDF sizes and hashes against archive metadata. We used no LocalTable outputs or new OCR. There was no second independent annotator
- Each grid has three to nine numeric rows. We joined wrapped labels, omitted decorative leaders, and counted note columns as labels. Empty cells and printed dashes remain separate. Only signed amounts and accounting parentheses produce negative numeric targets. La Vérendrye prints a loss without a sign. The Crown Assets credit `(Cr) $7,003` stays text in scoring and counts as a credit only in arithmetic checks
- The tests check at least one arithmetic relation on 98 tables, including subtotals, deductions, offset columns, and rounded rates of change. The Roynat and Oxford history excerpts have no suitable subtotal. Arithmetic cannot validate every digit, heading, or position

## Source PDFs

Page numbers refer to one-based PDF positions in manifest order. The [manifest](scans-test.json) pins SHA-256 digests for every source and rendered crop.

| Report | Archive year | PDF pages |
| --- | ---: | --- |
| [Weldwood of Canada Limited](https://archive.org/download/McGillLibrary-631394-51377/631394.pdf) | 1992 | 22, 32 |
| [Labrador Mining and Exploration Company Limited](https://archive.org/download/McGillLibrary-639078-41263/639078.pdf) | 1978 | 9, 13 |
| [Du Pont Company of Canada (1956) Limited](https://archive.org/download/McGillLibrary-630918-34847/630918.pdf) | 1956 | 21, 23 |
| [Corby Distilleries Limited](https://archive.org/download/McGillLibrary-637218-33454/637218.pdf) | 1980 | 15, 16 |
| [The Prudential Assurance Group of Companies](https://archive.org/download/McGillLibrary-630106-45341/630106.pdf) | 1983 | 3, 13 |
| [Enterprise P.E.I. Inc.](https://archive.org/download/McGillLibrary-636733-35663/636733.pdf) | 1996 | 26, 27 |
| [Brunswick Mining and Smelting Corporation Limited](https://archive.org/download/McGillLibrary-631599-28334/631599.pdf) | 1979 | 12, 13 |
| [Mavtech Holdings Inc.](https://archive.org/download/McGillLibrary-640378-42331/640378.pdf) | 1988 | 7, 8 |
| [Roynat Inc.](https://archive.org/download/McGillLibrary-638514-46855/638514.pdf) | 1985 | 8, 4 |
| [Prairie Oil Royalties Company, Ltd.](https://archive.org/download/McGillLibrary-639627-45221/639627.pdf) | 1990 | 24, 15 |
| [Coseka Resources Limited](https://archive.org/download/McGillLibrary-637189-33538/637189.pdf) | 1981 | 25, 22 |
| [The Goodyear Tire and Rubber Company of Canada, Limited](https://archive.org/download/McGillLibrary-632160-38272/632160.pdf) | 1952 | 14, 12 |
| [Algoma Central Corporation](https://archive.org/download/McGillLibrary-631815-24511/631815.pdf) | 1990 | 14, 16 |
| [National Petroleum Corporation Limited](https://archive.org/download/McGillLibrary-632839-43264/632839.pdf) | 1978 | 4, 6 |
| [Hammerson Canada Inc.](https://archive.org/download/McGillLibrary-631342-38845/631342.pdf) | 1985 | 9, 8 |
| [Les Réseaux Premier Choix Inc.](https://archive.org/download/McGillLibrary-630203-45707/630203.pdf) | 1996 | 28, 25 |
| [Union Carbide Canada Limited](https://archive.org/download/McGillLibrary-632842-50270/632842.pdf) | 1980 | 13, 22 |
| [Anglin-Norcross Corp. Ltd.](https://archive.org/download/McGillLibrary-637543-25270/637543.pdf) | 1956 | 6, 7 |
| [Héroux Inc.](https://archive.org/download/McGillLibrary-635880-39038/635880.pdf) | 1993 | 12, 13 |
| [Oxford Development Group Ltd.](https://archive.org/download/McGillLibrary-639373-44738/639373.pdf) | 1976 | 10, 8 |
| [Doman Industries Limited](https://archive.org/download/McGillLibrary-631975-34247/631975.pdf) | 1981 | 12, 18 |
| [Dionne Textiles Inc.](https://archive.org/download/McGillLibrary-635181-34202/635181.pdf) | 1989 | 11, 12 |
| [Peerless Carpet Corporation](https://archive.org/download/McGillLibrary-639501-44897/639501.pdf) | 1986 | 7, 8 |
| [Cobi Foods Inc.](https://archive.org/download/McGillLibrary-638882-32698/638882.pdf) | 1993 | 7, 8 |
| [Investors Mutual of Canada Ltd.](https://archive.org/download/McGillLibrary-638109-40762/638109.pdf) | 1980 | 16, 2 |
| [Majestic Contractors Limited](https://archive.org/download/McGillLibrary-639585-42082/639585.pdf) | 1985 | 18, 22 |
| [Canadian Cottons Limited](https://archive.org/download/McGillLibrary-636402-30416/636402.pdf) | 1958 | 9, 10 |
| [Total Petroleum (North America) Ltd.](https://archive.org/download/McGillLibrary-634624-49829/634624.pdf) | 1974 | 17, 20 |
| [Boralex, Inc.](https://archive.org/download/McGillLibrary-637596-27347/637596.pdf) | 1995 | 12, 14 |
| [Harvey Woods Limited](https://archive.org/download/McGillLibrary-631347-38966/631347.pdf) | 1978 | 8, 4 |
| [New Frontier Petroleum Corporation](https://archive.org/download/McGillLibrary-630699-43529/630699.pdf) | 1982 | 17, 16 |
| [Crown Assets Disposal Corporation (Canada)](https://archive.org/download/McGillLibrary-636180-33658/636180.pdf) | 1955 | 11, 10 |
| [Computertime Network Corporation](https://archive.org/download/McGillLibrary-637225-32824/637225.pdf) | 1993 | 7, 8 |
| [La Vérendrye Management Corporation](https://archive.org/download/McGillLibrary-639227-50849/639227.pdf) | 1985 | 19, 20 |
| [Giant Yellowknife Mines Limited](https://archive.org/download/McGillLibrary-635660-38179/635660.pdf) | 1978 | 15, 14 |
| [Banister Continental Ltd.](https://archive.org/download/McGillLibrary-637025-26258/637025.pdf) | 1983 | 26, 28 |
| [Metro-Richelieu Inc.](https://archive.org/download/McGillLibrary-634552-42487/634552.pdf) | 1990 | 15, 18 |
| [Canadian Javelin Limited](https://archive.org/download/McGillLibrary-632688-30841/632688.pdf) | 1979 | 10, 29 |
| [Central Trust Company (Canada)](https://archive.org/download/McGillLibrary-637310-32545/637310.pdf) | 1986 | 11, 16 |
| [DMR Group Inc.](https://archive.org/download/McGillLibrary-631993-34241/631993.pdf) | 1989 | 25, 26 |
| [Monenco Limited](https://archive.org/download/McGillLibrary-635119-42640/635119.pdf) | 1980 | 10, 11 |
| [Holt Renfrew & Co. Ltd.](https://archive.org/download/McGillLibrary-634379-39155/634379.pdf) | 1954 | 8, 6 |
| [Atlantique Video & Sound Inc.](https://archive.org/download/McGillLibrary-632023-26168/632023.pdf) | 1989 | 10, 11 |
| [Gesco Distributing Limited](https://archive.org/download/McGillLibrary-635686-38140/635686.pdf) | 1978 | 4, 5 |
| [Canada Northern Power Corporation Ltd.](https://archive.org/download/McGillLibrary-631943-29351/631943.pdf) | 1950 | 7, 5 |
| [Spar Aerospace Ltd.](https://archive.org/download/McGillLibrary-638158-48337/638158.pdf) | 1991 | 23, 25 |
| [Becker Milk Company Ltd.](https://archive.org/download/McGillLibrary-630503-26852/630503.pdf) | 1985 | 7, 8 |
| [Anglo-Canadian Pulp and Paper Mills, Ltd.](https://archive.org/download/McGillLibrary-637570-25585/637570.pdf) | 1953 | 12, 10 |
| [Corporate Investors, Limited](https://archive.org/download/McGillLibrary-637223-33487/637223.pdf) | 1976 | 4, 6 |
| [Dynex Petroleum Ltd.](https://archive.org/download/McGillLibrary-631526-35168/631526.pdf) | 1982 | 19, 23 |
