# Public paper scans, collection 28

The [independent test](scans-test.json) contains **200 financial table excerpts from 101 reports**, with 2,049 amounts, including 120 negatives. Each excerpt comes from a different scanned page in the [McGill University Canadian corporate reports collection](https://archive.org/details/canadian-corporate-reports). The repository stores the references, crop coordinates, provenance, and hashes. The PDFs and PNGs stay outside Git.

| Coverage | Count |
| --- | ---: |
| Reports catalogued in 1960–1969 | 53 |
| Reports catalogued in 1981–1988 | 48 |
| Income or operations excerpts | 93 |
| Funds or changes in financial position | 50 |
| Assets | 40 |
| Other financial schedules | 17 |

This collection has no development split. Freeze the readers and scoring rules before opening results. Compare readers on paired inputs and group uncertainty by issuer. Ninety-nine reports contribute two pages each. Burlington Steel and Gatineau Power contribute one each. If results inform further changes, use fresh data for the next blind comparison.

**Limits.** This measures recognition of cropped, legible historical tables from one archive. The selection favors comparative schedules and printed subtotals. Only 16 excerpts have more than two amount columns. The inputs include skew, faded print, staggered columns, and bilingual headings. They do not measure table detection on full pages or represent modern filings, handwriting, or phone photos. Report these results separately.

## Reproduce the inputs

Run the offline tests from the repository root with Python 3.13. For a full rebuild, place the [source PDFs](#source-pdfs) in `dist/scans28-reports/` under their original six-digit filenames, totaling about 834 MB. Use Poppler 26.12.0 as on the original Mac and a fresh output directory. None of these commands runs OCR.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans28/test_scans28.py
  python3.13 -IBS Tests/PublicFilings/scans28/verify_sources.py \
    --sources dist/scans28-reports
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set scans28-test --sources dist/scans28-reports --work dist/scans28-test
  (cd dist/scans28-test && shasum -a 256 -c LOCK.sha256)
)
```

The [source audit](verify_sources.py) uses the [McGill page checks](../scans27/verify_sources.py) to verify each PDF hash, one raster covering at least 97.5% of each selected page in both dimensions, and no extractable text on those pages. The `scan` field gives raster width and height in pixels and effective horizontal and vertical resolution in the PDF, both 200 ppi. The `crop` field gives left and top offsets, width, and height in pixels at 160 dpi. [Rebuilding](../archival/rebuild.py) renders the original colors with `pdftoppm` without enhancement, then checks the references, PNGs, and final lock.

## Selection

We fixed the [sampling plan](selection.md) and [candidate list](order.txt) before transcribing the tables. The catalogue returned 562 records for the older window and 2,076 for the newer one. After the name and title filters, 89 older and 120 newer records entered the list. We reached 200 excerpts after the first 152 candidates. The manifest uses zero-based indices. The exclusions below use one-based line numbers in the candidate list.

| Lines | Reason |
| --- | --- |
| 1, 5, 7, 27, 37, 61, 85, 88, 95, 101, 119, 123, 127, 135, 143, 149 | PDF exceeded the 20 MB limit |
| 3, 19, 21, 29, 60, 64, 112, 121 | French schedules without a qualifying English excerpt |
| 18, 124 | Extractable text or multiple rasters on candidate pages |
| 70, 72, 80, 87, 116, 130, 148 | No suitable comparative financial schedule |
| 9, 13, 23, 31, 34, 38, 42, 46, 56, 71, 78, 104, 107, 110, 113, 114, 122, 128 | Possible issuer, historical name, or affiliate overlap with earlier selections |

The [tests](test_scans28.py) check for reused report identifiers, issuer names, PDF hashes, and crop hashes against earlier paper sets. The name screening cannot rule out every historical ownership link. The catalogue year and creator can differ from the printed report. Federal Grain's 1961 entry contains 1951 statements, and Glendale's 1969 entry shows 1970 statements. The manifest keeps catalogue and printed names separately.

## Reference checks

- We transcribed the printed grids visually. The archive's existing search text helped locate pages and flag figures to recheck against enlarged crops. We used no LocalTable outputs or new OCR during preparation. There was no second independent annotator
- The tests check at least one arithmetic relation on 183 excerpts. A subtotal check caught a transcription error in Alberta Labour's Communications estimate. The source shows `64 510`. We corrected the reference and regenerated the lock before seeing any reader results. Arithmetic checks cover only part of each grid and cannot establish every digit independently
- We joined wrapped labels, omitted decorative leaders, and kept blanks separate from dashes. Only explicit negative signs or accounting parentheses make a value negative. Aquitaine's loss is printed unsigned. Southam prints `+33.5` under a percentage heading without a percent sign
- The excerpts contain three to nine numeric rows. Separate note and reference columns count as labels. Normick Perron gives the French label on the left and English on the right. Burlington Steel compares two accounts, and Alberta Labour compares estimates with spending. Some headings span staggered component and subtotal columns

## Source PDFs

Page numbers refer to one-based PDF positions in manifest order. The [manifest](scans-test.json) includes a SHA-256 hash for each source and rendered crop.

| Report | Archive year | PDF pages |
| --- | ---: | --- |
| [Mattagami Lake Mines Limited](https://archive.org/download/McGillLibrary-640380-42325/640380.pdf) | 1963 | 10, 8 |
| [Industrial Development Bank (Canada)](https://archive.org/download/McGillLibrary-632242-39899/632242.pdf) | 1964 | 12, 10 |
| [Metropolitan Stores of Canada Limited](https://archive.org/download/McGillLibrary-634544-42463/634544.pdf) | 1964 | 10, 8 |
| [Gamble Macleod Limited](https://archive.org/download/McGillLibrary-633457-38014/633457.pdf) | 1967 | 12, 10 |
| [Farm Credit Corporation (Canada)](https://archive.org/download/McGillLibrary-636601-35936/636601.pdf) | 1961 | 19, 20 |
| [Dickenson Mines Limited](https://archive.org/download/McGillLibrary-635179-34190/635179.pdf) | 1981 | 14, 15 |
| [Burlington Steel Co. Ltd.](https://archive.org/download/McGillLibrary-631578-28643/631578.pdf) | 1960 | 11 |
| [Export Credits Insurance Corporation (Canada)](https://archive.org/download/McGillLibrary-634376-35765/634376.pdf) | 1967 | 14, 18 |
| [British Columbia Forest Products Limited](https://archive.org/download/McGillLibrary-632616-27809/632616.pdf) | 1983 | 29, 32 |
| [Southern Canada Power Co. Ltd.](https://archive.org/download/McGillLibrary-638213-48265/638213.pdf) | 1960 | 9, 10 |
| [Sun Life Assurance Company of Canada](https://archive.org/download/McGillLibrary-630734-49075/630734.pdf) | 1986 | 25, 27 |
| [Gatineau Power Company](https://archive.org/download/McGillLibrary-634467-38032/634467.pdf) | 1961 | 12 |
| [Bell Telephone Company of Canada](https://archive.org/download/McGillLibrary-630576-27185/630576.pdf) | 1965 | 18, 19 |
| [Building Products Limited](https://archive.org/download/McGillLibrary-631531-28430/631531.pdf) | 1962 | 7, 11 |
| [Hayes-Dana Inc.](https://archive.org/download/McGillLibrary-635884-38990/635884.pdf) | 1981 | 14, 13 |
| [Frobex Limited](https://archive.org/download/McGillLibrary-633901-37927/633901.pdf) | 1963 | 7, 8 |
| [Foundation Company of Canada Ltd.](https://archive.org/download/McGillLibrary-633922-37741/633922.pdf) | 1961 | 13, 17 |
| [United Funds Management Ltd.](https://archive.org/download/McGillLibrary-634008-50648/634008.pdf) | 1969 | 9, 10 |
| [United Amusement Corporation](https://archive.org/download/McGillLibrary-639720-50399/639720.pdf) | 1963 | 2, 3 |
| [First City Financial Corporation Ltd.](https://archive.org/download/McGillLibrary-630760-36347/630760.pdf) | 1982 | 17, 20 |
| [Intercan Leasing Inc.](https://archive.org/download/McGillLibrary-639876-40060/639876.pdf) | 1987 | 13, 14 |
| [Glendale Mobile Homes Limited](https://archive.org/download/McGillLibrary-635656-38203/635656.pdf) | 1969 | 14, 17 |
| [Revenue Properties Company Limited](https://archive.org/download/McGillLibrary-630212-45749/630212.pdf) | 1982 | 15, 17 |
| [Federal Grain Limited](https://archive.org/download/McGillLibrary-636075-36047/636075.pdf) | 1961 | 10, 11 |
| [Slater Steel Industries Limited](https://archive.org/download/McGillLibrary-634373-47971/634373.pdf) | 1981 | 12, 14 |
| [Reichhold Limited](https://archive.org/download/McGillLibrary-630386-45677/630386.pdf) | 1981 | 9, 12 |
| [Belding Corticelli Ltd.](https://archive.org/download/McGillLibrary-630567-26882/630567.pdf) | 1961 | 6, 8 |
| [First Maritime Mining Corporation Limited](https://archive.org/download/McGillLibrary-633790-36380/633790.pdf) | 1984 | 5, 6 |
| [Dominion Citrus & Drugs Ltd.](https://archive.org/download/McGillLibrary-633562-34484/633562.pdf) | 1982 | 10, 11 |
| [Central Mortgage and Housing Corporation (Canada)](https://archive.org/download/McGillLibrary-632097-32494/632097.pdf) | 1962 | 26, 27 |
| [Canadian Marconi Company](https://archive.org/download/McGillLibrary-632637-30952/632637.pdf) | 1983 | 16, 17 |
| [Barringer Research Inc.](https://archive.org/download/McGillLibrary-636626-26699/636626.pdf) | 1969 | 16, 17 |
| [Plains Petroleums Limited](https://archive.org/download/McGillLibrary-634530-45107/634530.pdf) | 1981 | 4, 5 |
| [David & Frère Limitée](https://archive.org/download/McGillLibrary-638823-34078/638823.pdf) | 1965 | 4, 6 |
| [Lake Shore Mines, Limited](https://archive.org/download/McGillLibrary-632916-41389/632916.pdf) | 1983 | 4, 5 |
| [Manufacturers Life Insurance Company](https://archive.org/download/McGillLibrary-639611-42136/639611.pdf) | 1963 | 7, 15 |
| [Culinar Inc.](https://archive.org/download/McGillLibrary-638771-33889/638771.pdf) | 1985 | 12, 13 |
| [Inco Limited](https://archive.org/download/McGillLibrary-635148-39785/635148.pdf) | 1987 | 27, 29 |
| [United Fuel Investments Limited](https://archive.org/download/McGillLibrary-634981-50642/634981.pdf) | 1962 | 12, 10 |
| [Excelsior Life Insurance Company](https://archive.org/download/McGillLibrary-636723-35687/636723.pdf) | 1983 | 11, 12 |
| [Zeller's Limited](https://archive.org/download/McGillLibrary-633565-52055/633565.pdf) | 1961 | 10, 8 |
| [International Paints (Canada) Limited](https://archive.org/download/McGillLibrary-635077-40258/635077.pdf) | 1983 | 4, 6 |
| [TIW Industries Ltd.](https://archive.org/download/McGillLibrary-635216-49718/635216.pdf) | 1981 | 6, 8 |
| [MacMillan Bloedel and Powell River Limited](https://archive.org/download/McGillLibrary-640408-42007/640408.pdf) | 1960 | 18, 19 |
| [Northern and Central Gas Corporation Limited](https://archive.org/download/McGillLibrary-640439-44114/640439.pdf) | 1983 | 7, 9 |
| [Forano Limited](https://archive.org/download/McGillLibrary-633744-36527/633744.pdf) | 1964 | 6, 8 |
| [Québec-Téléphone](https://archive.org/download/McGillLibrary-634742-45494/634742.pdf) | 1982 | 19, 20 |
| [Heritage Group Inc.](https://archive.org/download/McGillLibrary-631300-39035/631300.pdf) | 1985 | 14, 15 |
| [Aquitaine Company of Canada Ltd.](https://archive.org/download/McGillLibrary-637530-25696/637530.pdf) | 1965 | 14, 15 |
| [Kerr Addison Mines Limited](https://archive.org/download/McGillLibrary-634944-41107/634944.pdf) | 1988 | 19, 22 |
| [Bruck Mills Limited](https://archive.org/download/McGillLibrary-630221-28280/630221.pdf) | 1969 | 8, 9 |
| [Laurentide Financial Corporation Limited](https://archive.org/download/McGillLibrary-632898-41533/632898.pdf) | 1981 | 6, 8 |
| [Nordair Ltd.](https://archive.org/download/McGillLibrary-640065-43772/640065.pdf) | 1982 | 18, 19 |
| [Alberta Labour](https://archive.org/download/McGillLibrary-635828-23150/635828.pdf) | 1984 | 14, 15 |
| [J. M. Schneider, Limited](https://archive.org/download/McGillLibrary-635815-40804/635815.pdf) | 1968 | 8, 9 |
| [Newfoundland and Labrador Hydro](https://archive.org/download/McGillLibrary-639161-43553/639161.pdf) | 1987 | 24, 26 |
| [Dupuis Frères limitée](https://archive.org/download/McGillLibrary-630960-35138/630960.pdf) | 1963 | 4, 7 |
| [Anglo-Newfoundland Development Company Ltd.](https://archive.org/download/McGillLibrary-637534-25678/637534.pdf) | 1961 | 2, 3 |
| [Spooner Mines and Oils Limited](https://archive.org/download/McGillLibrary-635495-48382/635495.pdf) | 1984 | 7, 8 |
| [Sterling Trusts Corporation](https://archive.org/download/McGillLibrary-634948-48955/634948.pdf) | 1962 | 6, 7 |
| [Blackwood Hodge (Canada) Limited](https://archive.org/download/McGillLibrary-631283-27263/631283.pdf) | 1984 | 6, 7 |
| [Howard Smith Paper Mills Limited](https://archive.org/download/McGillLibrary-635572-39233/635572.pdf) | 1960 | 10, 12 |
| [Noma Industries Limited](https://archive.org/download/McGillLibrary-639349-43703/639349.pdf) | 1986 | 14, 15 |
| [C-I Credit Corp. Limited](https://archive.org/download/McGillLibrary-630614-32617/630614.pdf) | 1965 | 6, 8 |
| [Granisle Copper Limited](https://archive.org/download/McGillLibrary-632132-38356/632132.pdf) | 1966 | 6, 9 |
| [Coopérative fédérée de Québec](https://archive.org/download/McGillLibrary-636490-33382/636490.pdf) | 1985 | 13, 16 |
| [Lower St. Lawrence Power Company](https://archive.org/download/McGillLibrary-639474-41917/639474.pdf) | 1961 | 10, 12 |
| [Daon Development Corporation](https://archive.org/download/McGillLibrary-638793-33964/638793.pdf) | 1982 | 3, 5 |
| [Fruehauf Trailer Company of Canada Limited](https://archive.org/download/McGillLibrary-633438-37921/633438.pdf) | 1968 | 7, 10 |
| [Empire Life Insurance Company](https://archive.org/download/McGillLibrary-636785-35501/636785.pdf) | 1969 | 1, 5 |
| [Reitmans (Canada) Limited](https://archive.org/download/McGillLibrary-630194-45689/630194.pdf) | 1982 | 10, 11 |
| [Lake Ontario Cement Ltd.](https://archive.org/download/McGillLibrary-639060-41371/639060.pdf) | 1981 | 22, 23 |
| [Stedman Bros. Limited](https://archive.org/download/McGillLibrary-640491-48736/640491.pdf) | 1960 | 2, 3 |
| [Ocean Fisheries Ltd.](https://archive.org/download/McGillLibrary-640183-44495/640183.pdf) | 1966 | 10, 11 |
| [Woodward Stores Limited](https://archive.org/download/McGillLibrary-631166-51950/631166.pdf) | 1982 | 6, 7 |
| [Temagami Oil & Gas Ltd.](https://archive.org/download/McGillLibrary-639281-49502/639281.pdf) | 1982 | 8, 9 |
| [Crown Life Insurance Company](https://archive.org/download/McGillLibrary-636124-33811/636124.pdf) | 1981 | 12, 13 |
| [Penn West Petroleum Ltd.](https://archive.org/download/McGillLibrary-639486-44951/639486.pdf) | 1985 | 21, 22 |
| [Dominion Oilcloth and Linoleum Company Limited](https://archive.org/download/McGillLibrary-633506-34652/633506.pdf) | 1960 | 10, 11 |
| [Huron and Erie Mortgage Corporation](https://archive.org/download/McGillLibrary-631216-39341/631216.pdf) | 1968 | 14, 15 |
| [Normick Perron Inc.](https://archive.org/download/McGillLibrary-634270-43790/634270.pdf) | 1983 | 14, 18 |
| [Couvrette & Provost Ltée](https://archive.org/download/McGillLibrary-637845-33559/637845.pdf) | 1968 | 10, 12 |
| [Magnetics International Ltd.](https://archive.org/download/McGillLibrary-639574-42070/639574.pdf) | 1985 | 7, 8 |
| [MDS Health Group Ltd.](https://archive.org/download/McGillLibrary-633095-42433/633095.pdf) | 1982 | 15, 17 |
| [Supertest Petroleum Corporation, Limited](https://archive.org/download/McGillLibrary-632987-49192/632987.pdf) | 1968 | 12, 13 |
| [Webb & Knapp (Canada)](https://archive.org/download/McGillLibrary-635254-51341/635254.pdf) | 1985 | 4, 6 |
| [Mindustrial Corporation Ltd.](https://archive.org/download/McGillLibrary-637282-42568/637282.pdf) | 1963 | 6, 8 |
| [Canadian Food Products Limited](https://archive.org/download/McGillLibrary-636397-30461/636397.pdf) | 1961 | 2, 5 |
| [Canada Tungsten Mining Corporation Limited](https://archive.org/download/McGillLibrary-630182-29678/630182.pdf) | 1984 | 12, 14 |
| [Consolidated Paper Corporation Limited](https://archive.org/download/McGillLibrary-630375-32995/630375.pdf) | 1964 | 14, 16 |
| [Third Canadian General Investment Trust Ltd.](https://archive.org/download/McGillLibrary-630324-49670/630324.pdf) | 1987 | 7, 8 |
| [G. Tamblyn Limited](https://archive.org/download/McGillLibrary-630888-49400/630888.pdf) | 1969 | 8, 10 |
| [Levy Industries Limited](https://archive.org/download/McGillLibrary-632873-41623/632873.pdf) | 1985 | 5, 8 |
| [Riverside Yarns Limited](https://archive.org/download/McGillLibrary-634339-46165/634339.pdf) | 1963 | 6, 8 |
| [Fairbanks Morse (Canada) Ltd.](https://archive.org/download/McGillLibrary-633709-35789/633709.pdf) | 1968 | 4, 5 |
| [Pagurian Corporation Limited](https://archive.org/download/McGillLibrary-639543-44810/639543.pdf) | 1981 | 6, 7 |
| [Vulcan Containers (Canada) Limited](https://archive.org/download/McGillLibrary-640255-50984/640255.pdf) | 1969 | 12, 13 |
| [Southam Inc.](https://archive.org/download/McGillLibrary-638174-48154/638174.pdf) | 1981 | 17, 18 |
| [West Canadian Oil & Gas Ltd.](https://archive.org/download/McGillLibrary-631393-51389/631393.pdf) | 1960 | 14, 18 |
| [Avco Financial Services Canada Limited](https://archive.org/download/McGillLibrary-636343-26225/636343.pdf) | 1986 | 8, 9 |
| [Northern Quebec Power Co. Ltd.](https://archive.org/download/McGillLibrary-639829-44195/639829.pdf) | 1962 | 4, 5 |
