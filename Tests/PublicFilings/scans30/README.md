# Public paper scans, collection 30

The [annual heading follow-up](scans-test.json) has **30 excerpts from 15 previously unused reports** with 436 numeric targets, including 27 negatives. Every table has at least two header rows and two separate year columns. The excerpts come from original paper scans in [McGill University’s Canadian corporate reports collection](https://archive.org/details/canadian-corporate-reports). Each issuer contributes two pages.

| Coverage | Excerpts |
| --- | ---: |
| Two header rows | 6 |
| Three header rows | 13 |
| Four header rows | 11 |
| Two years | 25 |
| Three to five years | 5 |
| One or more negative numeric targets | 8 |

**Use this as a separate test of annual headings.** The sample deliberately favors annual dates and captions. It has only 15 issuer groups, all from one historical archive. It cannot establish typical recognition accuracy across all tables. Compare readers on paired inputs, group uncertainty by issuer, and keep the results separate from the primary benchmark. There is no development split. Once results inform a change, that change needs a fresh test.

## Selection

We fixed the [follow-up plan](selection.md) before viewing new pages. The [candidate order](../scans29/order.txt) was already fixed for the earlier sample. Collection 29 stopped at line 80. We skipped lines 81–82 because both reports had preliminary checks during that work. The next 39 candidates supplied 15 eligible reports, reaching line 121. Four came from the 1950s, six from 1970–1980, four from 1981–1988, and one from 1989–1998.

The manifest indices start at zero. The excluded line numbers below start at one. Where two reasons apply, the size limit takes precedence.

| Lines in the original order | Reason |
| --- | --- |
| 92, 98, 100, 106, 110, 114, 118 | Original PDF exceeded 22 MB |
| 84, 85, 86, 88, 91, 93, 94, 103, 108, 111, 112, 115 | Possible issuer, alias, or affiliation overlap |
| 97, 101, 102, 113, 117 | Fewer than two suitable comparative financial schedules on separate pages |

The [tests](test_scans30.py) check for reused identifiers, exact issuer names, PDFs, and crops against earlier paper collections. Screening also considered historical names and affiliations, including [North American Life’s merger](https://www.osfi-bsif.gc.ca/en/supervision/financial-institutions/canadian-foreign-insurance-companies-fraternal-benefits-societies), [Empire Life’s parent](https://www.empire.ca/about-us/fast-facts), and [United Corporations’ ownership](https://www.ucorp.ca/sites/default/files/pdfs/annual-reports/UNCAnnualReport2025.pdf#page=15). We cannot rule out every historical link.

## Reference checks

- We transcribed the printed pages visually and inspected the final crops. Existing archive search text helped locate schedules and flag amounts for closer inspection. We used no new OCR or LocalTable results during preparation. There was no second independent annotator
- We joined wrapped labels and captions, omitted decorative leaders, and preserved dashes, blank positions, and printed signs. Shared headings occupy the first cell of their span. The 70 year positions in the headers exclude years repeated in captions. Asbestos Corporation has two component and total column pairs. Dejour Mines has dated opening and closing balances with two movement columns between them
- Each grid has three to nine numeric rows. The tests check at least one arithmetic relation on every excerpt, including cross-page checks. Those relations cannot validate every digit, heading, or position
- [Eaton Bay, PDF page 6](https://archive.org/download/McGillLibrary-633841-35324/633841.pdf#page=6) prints an investment income subtotal of `2,281,450` for 1984. The three components and the subsequent earnings both imply `2,821,450`. The reference preserves the printed subtotal. Page 5 supplies the second excerpt because page 7 fell outside the earlier collection’s exact 200 ppi source check

## Reproduce the inputs

Run the offline tests with Python 3.13 from the repository root. To audit and rebuild, put the [original PDFs](#source-pdfs) in `dist/scans30-reports/` under their six-digit filenames, totaling about 129 MB. Use Poppler 26.12.0 as on the original Mac and a fresh output directory. None of these commands runs OCR.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans30/test_scans30.py
  python3.13 -IBS Tests/PublicFilings/scans30/verify_sources.py \
    --sources dist/scans30-reports
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set scans30-test --sources dist/scans30-reports --work dist/scans30-test
  (cd dist/scans30-test && shasum -a 256 -c LOCK.sha256)
)
```

The [source audit](verify_sources.py) uses the [McGill page checks](../scans27/verify_sources.py) to verify each PDF hash, one raster covering at least 97.5% of each selected page in both dimensions, and no extractable text. The `scan` field gives raster width and height in pixels and effective horizontal and vertical resolution in the PDF, both 200 ppi. The `crop` field gives left and top offsets, width, and height in pixels at 160 dpi. [Rebuilding](../archival/rebuild.py) renders original colors with `pdftoppm` without enhancement, then checks the references, PNGs, and final lock. The repository stores the metadata and references. All source PDFs and PNGs stay outside Git.

## Source PDFs

Page numbers refer to one-based PDF positions in manifest order. The [manifest](scans-test.json) pins SHA-256 digests for every source and rendered crop.

| Report | Archive year | PDF pages |
| --- | ---: | --- |
| [Scottish & York Holdings Limited](https://archive.org/download/McGillLibrary-639437-47398/639437.pdf) | 1979 | 8, 9 |
| [Newfoundland Light & Power Co. Limited](https://archive.org/download/McGillLibrary-630690-43568/630690.pdf) | 1980 | 12, 13 |
| [Canadian Wirebound Boxes, Ltd.](https://archive.org/download/McGillLibrary-636886-32215/636886.pdf) | 1954 | 5, 6 |
| [Algonquin Mercantile Corporation](https://archive.org/download/McGillLibrary-631789-24646/631789.pdf) | 1990 | 7, 9 |
| [MICC Investments Ltd.](https://archive.org/download/McGillLibrary-634534-42493/634534.pdf) | 1973 | 10, 11 |
| [Dejour Mines Limited](https://archive.org/download/McGillLibrary-638828-34151/638828.pdf) | 1981 | 17, 18 |
| [Canadian Institute of Chartered Accountants](https://archive.org/download/McGillLibrary-638567-30796/638567.pdf) | 1979 | 14, 13 |
| [Standard Industries Ltd.](https://archive.org/download/McGillLibrary-635424-48628/635424.pdf) | 1981 | 12, 20 |
| [Brantford Cordage Company Limited](https://archive.org/download/McGillLibrary-631041-27512/631041.pdf) | 1953 | 9, 8 |
| [Sulpetro Limited](https://archive.org/download/McGillLibrary-630709-49030/630709.pdf) | 1980 | 26, 34 |
| [Commercial Alcohols Ltd.](https://archive.org/download/McGillLibrary-637263-32773/637263.pdf) | 1952 | 10, 8 |
| [Numac Oil & Gas Ltd.](https://archive.org/download/McGillLibrary-640090-44369/640090.pdf) | 1983 | 24, 25 |
| [Sterisystems Ltd.](https://archive.org/download/McGillLibrary-634949-48952/634949.pdf) | 1980 | 9, 12 |
| [Eaton Bay International Fund Ltd.](https://archive.org/download/McGillLibrary-633841-35324/633841.pdf) | 1985 | 6, 5 |
| [Asbestos Corporation Limited](https://archive.org/download/McGillLibrary-637102-25759/637102.pdf) | 1959 | 13, 14 |
