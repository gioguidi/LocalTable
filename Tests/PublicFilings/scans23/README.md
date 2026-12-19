# Scanned annual reports for LocalTable 2.3

The 60 excerpts come from 60 different pages of printed annual reports. Each issuer contributes one income statement and one other financial schedule. Visual inspection and Poppler’s `pdfimages -list` confirmed scan imagery on every selected page. The pictures retain the paper tint, skew, compression, and marks in the original scans. No synthetic noise, sharpening, or deskewing was applied.

| Group | Issuers | Excerpts | Amounts | Negative amounts |
| --- | ---: | ---: | ---: | ---: |
| [scans-dev](scans-dev.json) | 10 | 20 | 227 | 28 |
| [scans-test](scans-test.json) | 20 | 40 | 455 | 21 |

Use the development group to tune a reader. Freeze the candidate before scoring the test group. Report them separately and compare by issuer because two images from one report can share typography. A change prompted by test results needs new issuers for a fresh check.

These are short, upright English-language excerpts from 1964–1996 with an emphasis on US retailers. They measure recognition of visible tables within a supplied crop. They give limited evidence about full-page table detection, phone photos, other languages, or handwritten entries. The test group contains just 21 negative amounts.

## Rebuild locally

Use Python 3.13 and Poppler (reference version 26.12.0 on macOS). The first command checks the locked inputs offline. To regenerate pictures, save the PDFs for the desired group under the exact linked filenames in `dist/scans23-reports/`. From the repository root, use a fresh output directory for each run.

```sh
python3.13 -IBS Tests/PublicFilings/scans23/test_scans23.py
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set scans-dev \
  --sources dist/scans23-reports --work dist/scans-dev
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set scans-test \
  --sources dist/scans23-reports --work dist/scans-test
```

The [rebuild script](../archival/rebuild.py) verifies SHA-256 for each PDF, the reference grid, and every rendered crop before publishing `images/`, `images.json`, and `references.json`. Some historical PDFs cause syntax warnings in Poppler. Two renders of every image matched byte for byte on the reference version. A changed hash stops the rebuild. To run OCR, follow the [benchmark instructions](../independent/README.md#rebuild-and-run) and add `--run` to a fresh rebuild.

## Selection and transcription

The [selection rule](selection.md) and [candidate order](order.txt) were fixed before transcription. The list is a convenience sample of Internet Archive annual report collections. Zero-based indices 0–9 are development issuers. The next 20 eligible issuers, indices 10–30 excluding 14, form the test group. Both schedules from each issuer stay together.

- Kellogg at index 14 had already appeared in the [original benchmark](../README.md). A-T-O at index 30 was the next eligible issuer
- The Franklin Stores 1972 and 1971 files timed out twice each. Its 1970 edition was available
- The Northern Ohio Telephone funds schedule spans two pages. The second excerpt uses the assets schedule instead
- The [Carter Hawley Hale](https://archive.org/details/broadwayhalestoresCHHannualreports) PDF maps a 2,831 × 3,968 pixel scan to the same number of PDF points. Its two crops use 48 dpi to keep their width near 1,200 pixels. This is the sole exception to the planned 160 dpi, chosen before scoring
- The archive filename year may differ from the fiscal year on the printed page. The references retain the printed dates

Each manifest specifies a one-based PDF page and an `[x, y, width, height]` crop in pixels measured from the top left at the specified dpi. References were transcribed visually from the images and checked against printed subtotals where available. The [offline tests](test_scans23.py) check source separation, image counts, table shapes, and selected arithmetic identities. Only source links, crop instructions, hashes, and transcriptions are stored here.

The transcription joins wrapped labels, places spanning headings in their first cell, and omits rules, dot leaders, and detached superscript markers. Blank cells stay blank. Printed dashes and American Monorail’s `—0—` stay text. Accounting parentheses indicate negative amounts. The [scorer](../independent.py) measures numeric values at fixed row and column positions. Labels, headers, and other text have separate checks.

## Source PDFs

| Group | PDF filename | Income page | Second page |
| --- | --- | ---: | ---: |
| scans-dev | [carterhawleyhale1990.pdf](https://archive.org/download/broadwayhalestoresCHHannualreports/carterhawleyhale1990.pdf) | 17 | 19 |
| scans-dev | [aav1978.pdf](https://archive.org/download/americanautomaticvendingannualreports/aav1978.pdf) | 8 | 9 |
| scans-dev | [associatedbrewing1971.pdf](https://archive.org/download/associatedbrewingcompanyannualreports/associatedbrewing1971.pdf) | 5 | 7 |
| scans-dev | [bannerindustries1978.pdf](https://archive.org/download/bannerindustriesincannualreports/bannerindustries1978.pdf) | 15 | 16 |
| scans-dev | [bartonbrands1974.pdf](https://archive.org/download/bartonbrandsltdannualreports/bartonbrands1974.pdf) | 5 | 8 |
| scans-dev | [citystores1974.pdf](https://archive.org/download/citystorescompanyannualreports/citystores1974.pdf) | 5 | 8 |
| scans-dev | [generalcinema1991.pdf](https://archive.org/download/generalcinemacorpannualreports/generalcinema1991.pdf) | 32 | 33 |
| scans-dev | [franklinstores1970.pdf](https://archive.org/download/franklinstorescorporationannualreports/franklinstores1970.pdf) | 10 | 11 |
| scans-dev | [goldblattbros1975.pdf](https://archive.org/download/goldblattbrosannualreports/goldblattbros1975.pdf) | 7 | 10 |
| scans-dev | [bobbiebrooks1975.pdf](https://archive.org/download/bobbiebrooksannualreports/bobbiebrooks1975.pdf) | 6 | 7 |
| scans-test | [bigbearstores1974.pdf](https://archive.org/download/bigbearstoresincannualreports/bigbearstores1974.pdf) | 13 | 22 |
| scans-test | [colonialstores1977.pdf](https://archive.org/download/colonialstoresnationalfoodproductsannualreports/colonialstores1977.pdf) | 13 | 17 |
| scans-test | [americanmonorail1964.pdf](https://archive.org/download/americanmonorailcompanyannualreports/americanmonorail1964.pdf) | 6 | 7 |
| scans-test | [baldwinpiano1975.pdf](https://archive.org/download/baldwinpianocompanyannualreports/baldwinpiano1975.pdf) | 24 | 27 |
| scans-test | [dillards1986.pdf](https://archive.org/download/dillarddepartmentstoresannualreports/dillards1986.pdf) | 37 | 38 |
| scans-test | [edisonbros1996.pdf](https://archive.org/download/edisonbrosstoresannualreports/edisonbros1996.pdf) | 4 | 6 |
| scans-test | [lucky1987.pdf](https://archive.org/download/luckystoresannualreports/lucky1987.pdf) | 14 | 16 |
| scans-test | [fisherfoods1978.pdf](https://archive.org/download/fisherfoodsannualreports/fisherfoods1978.pdf) | 9 | 12 |
| scans-test | [goodyear1975.pdf](https://archive.org/download/goodyeartireandrubbercompanyofcanadaannualreports/goodyear1975.pdf) | 10 | 11 |
| scans-test | [melville1993.pdf](https://archive.org/download/melvillecorpCVSannualreports/melville1993.pdf) | 37 | 41 |
| scans-test | [northernohiotelephone1972.pdf](https://archive.org/download/northernohiotelephonecompanyannualreports/northernohiotelephone1972.pdf) | 4 | 2 |
| scans-test | [southland1991.pdf](https://archive.org/download/southlandcorp7elevenannualreports/southland1991.pdf) | 23 | 25 |
| scans-test | [kingsdeptstores1975.pdf](https://archive.org/download/mammothmartkingsstoresannualreports/kingsdeptstores1975.pdf) | 8 | 9 |
| scans-test | [neisner1974.pdf](https://archive.org/download/neisnerbrothersannualreports/neisner1974.pdf) | 11 | 15 |
| scans-test | [mercantilestores1975.pdf](https://archive.org/download/mercantilestorescompanyannualreports/mercantilestores1975.pdf) | 14 | 15 |
| scans-test | [thriftydrug1983.pdf](https://archive.org/download/thriftydrugstoresannualreports/thriftydrug1983.pdf) | 14 | 15 |
| scans-test | [cookunited1976.pdf](https://archive.org/download/cookunitedcookcoffeeannualreports/cookunited1976.pdf) | 17 | 21 |
| scans-test | [manpowerinc1975.pdf](https://archive.org/download/manpowerincannualreports/manpowerinc1975.pdf) | 30 | 31 |
| scans-test | [bancohio1975.pdf](https://archive.org/download/bancohiocorporationannualreports/bancohio1975.pdf) | 23 | 24 |
| scans-test | [atoinc1977.pdf](https://archive.org/download/automaticsprinklercorporationannualreports/atoinc1977.pdf) | 20 | 21 |
