# Public paper scans for LocalTable 2.7

This sample covers **160 scanned pages from 80 reports** in the [McGill University Canadian corporate reports collection](https://archive.org/details/canadian-corporate-reports). Each issuer contributes two comparative financial tables from different pages. The excerpts include faded type, skew, patterned backgrounds, white figures on black, and offset columns. Git stores the transcriptions, page coordinates, and hashes. The PDFs and crops stay outside Git.

| Measure | [Development](scans-dev.json) | [Blind test](scans-test.json) |
| --- | ---: | ---: |
| Reports from 1970–1980 | 9 | 32 |
| Reports from 1989–1998 | 11 | 28 |
| Excerpts | 40 | 120 |
| Income, revenue, loss, or operations | 19 | 55 |
| Funds or changes in financial position | 19 | 53 |
| Other financial schedules | 2 | 12 |
| Numeric targets | 482 | 1,248 |
| Of which negative | 46 | 124 |

Use only development to tune the reader. Freeze the reader and scoring method before opening the test results. Compare readers on paired inputs and group uncertainty estimates by issuer. Both pages share printing and scan conditions. Once test results guide further changes, use fresh sources for another blind estimate.

The sample measures recognition of legible English-language excerpts after cropping. The reports share one archive and 103 of 120 test tables have only two amount columns. The results cannot establish accuracy for full-page detection, modern filings, phone photos, or handwriting. Report these scans separately from other sources.

## Reproduce the inputs

Run the offline tests from the repository root with Python 3.13. For a rebuild, download the source PDFs linked below under their original six-digit filenames to `dist/scans27-reports/`. The development group takes about 265 MB and the test group takes about 832 MB. Use the same Poppler version as the original render, 26.12.0 on macOS, and new output directories.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans27/test_scans27.py
  for group in scans27-dev scans27-test; do
    python3.13 -IBS Tests/PublicFilings/scans27/verify_sources.py \
      --set "$group" --sources dist/scans27-reports
    python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
      --set "$group" --sources dist/scans27-reports --work "dist/$group"
    (cd "dist/$group" && shasum -a 256 -c LOCK.sha256)
  done
)
```

The [source audit](verify_sources.py) checks the PDF hashes, then checks every selected page with `pdfimages`, `pdfinfo`, and `pdftotext`. Each page has one raster covering at least 97.5% of both page dimensions and no extractable text. Some other pages in the PDFs contain text. The manifest field `scan` records raster width and height in pixels and effective horizontal and vertical resolution in the PDF, both 200 ppi. The archive's scanner metadata can differ.

The [rebuild script](../archival/rebuild.py) checks the original PDFs, reference grids, rendered images, and checksum files. Both groups reproduced byte for byte. None of these commands runs OCR.

## Sampling and exceptions

The [sampling plan](selection.md) and [candidate list](order.txt) preceded transcription. The older window returned 1,836 catalogue records, and the newer one returned 541. The first 110 candidates yielded 80 reports. Exclusions below use one-based line numbers in the candidate list. Manifests use zero-based indices.

| Lines | Reason |
| --- | --- |
| 3, 31, 51, 55, 67, 96, 97 | French schedules without two qualifying English excerpts |
| 14, 72, 75 | Only one reporting period or insufficient comparative financial schedules |
| 16, 18, 25, 37, 87, 93, 106 | Source PDFs above the 28 MB limit |
| 24, 29, 46, 60 | Earlier issuers or name matches for Brascan, Imasco, Handy Andy, and Harding Carpets |
| 35, 66, 83, 86, 102 | Overlap screening for Loblaw, Enamel and Heating, Crown Investments, Price Brothers, and George Weston |
| 41, 62, 69, 88 | Precautionary exclusions for possible historical links to Brascan, Canadian Pacific, Maritime Telegraph and Telephone, or Dominion Stores |

We screened issuer names and known affiliates. The [tests](test_scans27.py) also compare source and crop hashes against earlier paper sets. Distinct issuers can have later ownership links. For example, the [Simpsons](https://archive.org/details/McGillLibrary-635984-47920) statements predate its acquisition by Hudson’s Bay, which also owned [Markborough](https://archive.org/details/McGillLibrary-633072-42295). We cannot rule out every historical corporate connection.

## Transcription and checks

- We used `pdftoppm` at 160 dpi without cleanup. Each crop gives the left and top offsets, width, and height in pixels
- We transcribed the printed grids visually and checked enlarged figures and printed arithmetic. The archive’s existing text helped locate pages and identify digits to recheck. The image takes precedence. Selection and transcription used no LocalTable results
- We joined wrapped labels and omitted decorative leaders. Printed blanks and dashes remain separate. Only explicitly marked negatives count as negative amounts. We standardized Loblaw’s `(.7)` to `(0.7)` and Langis’s `-0-` to `0`
- The grids keep separate note columns as labels on four pages. Midcon uses staggered amount columns. The arithmetic tests also cover horizontal subtotals and unsigned printed losses
- Most excerpts contain three to six numeric rows. Nine extend through a printed subtotal or total, with up to nine numeric rows. We used alternate schedules for Federal Industries, Liberian Iron Ore, and Hamilton Group where skew would have cut through rows. Suncor’s archive entry contains an annual information form
- The archive year describes the catalogue entry. Markborough’s selected statements end in January 1988, Bramalea’s in January 1981, Hartco’s in January 1993, and Simpsons’ in January 1975. Abitibi Asbestos includes interim statements for March 1976. The archive lists Enheat under a later name and assigns the Fairview report to Falconbridge Copper. The manifests preserve both creator and issuer fields

## Source PDFs

Page numbers are one-based PDF positions in manifest order. The links point to the exact original documents. Each manifest includes the catalogue identifier in the source URL and SHA-256 checksums for the PDF and both crops.

### Development

| Report | Archive year | PDF pages |
| --- | ---: | --- |
| [Loblaw Companies Limited](https://archive.org/download/McGillLibrary-639908-41761/639908.pdf) | 1992 | 24, 26 |
| [Montreal City and District Savings Bank](https://archive.org/download/McGillLibrary-634091-42712/634091.pdf) | 1977 | 16, 18 |
| [Kelsey-Hayes Canada Limited](https://archive.org/download/McGillLibrary-638260-41002/638260.pdf) | 1980 | 5, 7 |
| [Markborough Properties Limited](https://archive.org/download/McGillLibrary-633072-42295/633072.pdf) | 1989 | 24, 26 |
| [Francana Development Corporation Limited](https://archive.org/download/McGillLibrary-635640-37810/635640.pdf) | 1970 | 10, 12 |
| [Imperial Oil Limited](https://archive.org/download/McGillLibrary-640477-39740/640477.pdf) | 1994 | 30, 31 |
| [Aluminium Company of Canada](https://archive.org/download/McGillLibrary-631734-25483/631734.pdf) | 1970 | 2, 3 |
| [Saskatchewan Wheat Pool](https://archive.org/download/McGillLibrary-630424-47296/630424.pdf) | 1993 | 30, 32 |
| [Enamel & Heating Products Limited](https://archive.org/download/McGillLibrary-636744-35615/636744.pdf) | 1973 | 9, 10 |
| [Suncor Inc.](https://archive.org/download/McGillLibrary-640568-49129/640568.pdf) | 1990 | 28, 10 |
| [Midcon Oil & Gas Limited](https://archive.org/download/McGillLibrary-637270-42535/637270.pdf) | 1975 | 15, 16 |
| [TransCanada Pipelines Limited](https://archive.org/download/McGillLibrary-636029-50084/636029.pdf) | 1993 | 33, 34 |
| [Ocelot Industries Ltd.](https://archive.org/download/McGillLibrary-640157-44501/640157.pdf) | 1992 | 28, 30 |
| [Inter-City Products Corporation](https://archive.org/download/McGillLibrary-638559-40075/638559.pdf) | 1994 | 28, 30 |
| [Alberta Wheat Pool](https://archive.org/download/McGillLibrary-631502-24397/631502.pdf) | 1994 | 25, 26 |
| [East Sullivan Mines Limited](https://archive.org/download/McGillLibrary-630995-35195/630995.pdf) | 1980 | 7, 8 |
| [Insurance Corporation of British Columbia](https://archive.org/download/McGillLibrary-634112-40052/634112.pdf) | 1993 | 17, 19 |
| [Voyager Petroleums Ltd.](https://archive.org/download/McGillLibrary-640235-50927/640235.pdf) | 1972 | 16, 17 |
| [B.C. Hydro](https://archive.org/download/McGillLibrary-632592-27884/632592.pdf) | 1990 | 34, 37 |
| [The Fairview Corporation of Canada Limited](https://archive.org/download/McGillLibrary-633675-35813/633675.pdf) | 1974 | 5, 8 |

### Blind test

| Report | Archive year | PDF pages |
| --- | ---: | --- |
| [Robert Mitchell Co. Limited](https://archive.org/download/McGillLibrary-632475-46231/632475.pdf) | 1995 | 11, 12 |
| [Cassidy's Ltd.](https://archive.org/download/McGillLibrary-637327-32326/637327.pdf) | 1974 | 7, 8 |
| [Cassiar Asbestos Company](https://archive.org/download/McGillLibrary-636272-32317/636272.pdf) | 1979 | 12, 13 |
| [Emco Limited](https://archive.org/download/McGillLibrary-629960-35486/629960.pdf) | 1979 | 17, 19 |
| [Atlantic Lottery Corporation Inc.](https://archive.org/download/McGillLibrary-632042-26027/632042.pdf) | 1997 | 18, 19 |
| [Price Brothers & Company, Ltd.](https://archive.org/download/McGillLibrary-639328-45284/639328.pdf) | 1980 | 4, 5 |
| [Bow Valley Industries Limited](https://archive.org/download/McGillLibrary-637744-27380/637744.pdf) | 1978 | 20, 22 |
| [Westeel-Rosco Limited](https://archive.org/download/McGillLibrary-632292-52064/632292.pdf) | 1978 | 10, 11 |
| [St. Lawrence Seaway Authority (Canada)](https://archive.org/download/McGillLibrary-635458-48466/635458.pdf) | 1993 | 19, 20 |
| [Corporate Foods Limited](https://archive.org/download/McGillLibrary-637209-33472/637209.pdf) | 1980 | 10, 11 |
| [Langis Silver & Cobalt Mining Co. Ltd.](https://archive.org/download/McGillLibrary-632918-41392/632918.pdf) | 1978 | 11, 12 |
| [Canadian Commercial Corporation](https://archive.org/download/McGillLibrary-637131-30209/637131.pdf) | 1993 | 19, 20 |
| [Federal Industries Ltd.](https://archive.org/download/McGillLibrary-636109-36083/636109.pdf) | 1979 | 8, 9 |
| [Crown Investments Corporation of Saskatchewan](https://archive.org/download/McGillLibrary-636136-33865/636136.pdf) | 1989 | 18, 19 |
| [National Sea Products Limited](https://archive.org/download/McGillLibrary-632812-43279/632812.pdf) | 1997 | 16, 17 |
| [Crestbrook Forest Industries Ltd.](https://archive.org/download/McGillLibrary-637833-33628/637833.pdf) | 1979 | 12, 13 |
| [Trans Mountain Pipe Line Company](https://archive.org/download/McGillLibrary-635379-49967/635379.pdf) | 1990 | 16, 17 |
| [McIntyre Mines Ltd.](https://archive.org/download/McGillLibrary-632622-42382/632622.pdf) | 1980 | 14, 18 |
| [Rolland Paper Company Limited](https://archive.org/download/McGillLibrary-634293-46312/634293.pdf) | 1977 | 16, 20 |
| [Great-West Lifeco Inc.](https://archive.org/download/McGillLibrary-633663-38488/633663.pdf) | 1992 | 25, 29 |
| [Commonwealth Holiday Inns of Canada Limited](https://archive.org/download/McGillLibrary-637228-32815/637228.pdf) | 1975 | 8, 9 |
| [Westinghouse Canada, Limited](https://archive.org/download/McGillLibrary-633141-51593/633141.pdf) | 1980 | 24, 27 |
| [Sherritt Inc.](https://archive.org/download/McGillLibrary-639779-47722/639779.pdf) | 1994 | 30, 31 |
| [Trizec Corporation Ltd.](https://archive.org/download/McGillLibrary-631113-50129/631113.pdf) | 1971 | 20, 21 |
| [Municipal Finance Authority of British Columbia](https://archive.org/download/McGillLibrary-633493-43168/633493.pdf) | 1993 | 18, 20 |
| [Faraday Resources Inc.](https://archive.org/download/McGillLibrary-636584-35921/636584.pdf) | 1989 | 12, 14 |
| [Greyhound Lines of Canada Ltd.](https://archive.org/download/McGillLibrary-635327-38515/635327.pdf) | 1989 | 17, 18 |
| [Cochrane-Dunlop Limited](https://archive.org/download/McGillLibrary-638905-32704/638905.pdf) | 1978 | 5, 7 |
| [Deposit Insurance Corporation of Ontario](https://archive.org/download/McGillLibrary-635192-34178/635192.pdf) | 1994 | 18, 19 |
| [Canadian Utilities Limited](https://archive.org/download/McGillLibrary-638465-31807/638465.pdf) | 1979 | 26, 28 |
| [British Columbia Railway Company](https://archive.org/download/McGillLibrary-637357-28046/637357.pdf) | 1979 | 12, 13 |
| [International Semi-Tech Microelectronics Inc.](https://archive.org/download/McGillLibrary-634823-40324/634823.pdf) | 1991 | 29, 30 |
| [Liberian Iron Ore Limited](https://archive.org/download/McGillLibrary-632865-41665/632865.pdf) | 1989 | 9, 8 |
| [Bramalea Limited](https://archive.org/download/McGillLibrary-631059-27461/631059.pdf) | 1980 | 29, 31 |
| [Abitibi Asbestos Mining Company Limited](https://archive.org/download/McGillLibrary-636295-23169/636295.pdf) | 1975 | 17, 19 |
| [Magna International, Inc.](https://archive.org/download/McGillLibrary-640423-42040/640423.pdf) | 1993 | 33, 34 |
| [Sherwin-Williams Company of Canada Limited](https://archive.org/download/McGillLibrary-639787-47818/639787.pdf) | 1974 | 8, 10 |
| [Scott Paper Limited](https://archive.org/download/McGillLibrary-632205-47383/632205.pdf) | 1991 | 13, 15 |
| [Multiple Access Limited](https://archive.org/download/McGillLibrary-630658-43120/630658.pdf) | 1978 | 12, 14 |
| [Laidlaw Inc.](https://archive.org/download/McGillLibrary-639047-41296/639047.pdf) | 1993 | 27, 30 |
| [Banque canadienne nationale](https://archive.org/download/McGillLibrary-636357-26681/636357.pdf) | 1976 | 16, 17 |
| [CCL Industries Inc.](https://archive.org/download/McGillLibrary-633431-32413/633431.pdf) | 1980 | 13, 16 |
| [MPG Investment Corporation Limited](https://archive.org/download/McGillLibrary-634664-43108/634664.pdf) | 1992 | 15, 17 |
| [Fletcher Challenge of Canada Limited](https://archive.org/download/McGillLibrary-633973-36392/633973.pdf) | 1996 | 44, 45 |
| [Shell Canada Limited](https://archive.org/download/McGillLibrary-634203-47647/634203.pdf) | 1978 | 24, 26 |
| [Denison Mines Limited](https://archive.org/download/McGillLibrary-635200-34175/635200.pdf) | 1989 | 20, 21 |
| [Campbell Chibougamau Mines Ltd.](https://archive.org/download/McGillLibrary-636205-28805/636205.pdf) | 1977 | 18, 19 |
| [S.B. McLaughlin Associates Limited](https://archive.org/download/McGillLibrary-640405-42421/640405.pdf) | 1979 | 8, 9 |
| [Hartco Enterprises Inc.](https://archive.org/download/McGillLibrary-631344-38960/631344.pdf) | 1992 | 11, 13 |
| [Cima Resources Limited](https://archive.org/download/McGillLibrary-630630-32632/630630.pdf) | 1979 | 11, 12 |
| [Société de transport de la Communauté urbaine de Montréal](https://archive.org/download/McGillLibrary-633406-48097/633406.pdf) | 1996 | 32, 33 |
| [Teck Corporation Limited](https://archive.org/download/McGillLibrary-633103-49421/633103.pdf) | 1977 | 22, 23 |
| [T.G. Bright & Co., Limited](https://archive.org/download/McGillLibrary-631425-49309/631425.pdf) | 1993 | 25, 27 |
| [Silcorp Limited](https://archive.org/download/McGillLibrary-633225-47863/633225.pdf) | 1995 | 22, 23 |
| [Standard Brands Limited](https://archive.org/download/McGillLibrary-635435-48511/635435.pdf) | 1978 | 30, 31 |
| [New Brunswick Electric Power Commission](https://archive.org/download/McGillLibrary-639178-43496/639178.pdf) | 1991 | 22, 24 |
| [B.C. Sugar Refinery, Ltd.](https://archive.org/download/McGillLibrary-630466-28163/630466.pdf) | 1993 | 21, 23 |
| [Simpsons Limited](https://archive.org/download/McGillLibrary-635984-47920/635984.pdf) | 1974 | 7, 10 |
| [Hamilton Group Limited](https://archive.org/download/McGillLibrary-632620-38842/632620.pdf) | 1992 | 13, 14 |
| [Investment Foundation Limited](https://archive.org/download/McGillLibrary-638071-40612/638071.pdf) | 1975 | 4, 5 |
