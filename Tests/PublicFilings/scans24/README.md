# Public paper scans for LocalTable 2.4

These 80 excerpts come from 80 different pages of 40 printed company reports in the [Internet Archive annual reports collection](https://archive.org/details/annual-reports-archive). Each issuer contributes an earnings or operations schedule and one other statement. The manifests contain the references, source links, crop settings, and checksums. The PDFs and images stay outside Git.

| Group | Issuers | Pages | Numeric targets | Of which negative |
| --- | ---: | ---: | ---: | ---: |
| [Development](scans-dev.json) | 13 | 26 | 273 | 16 |
| [Test](scans-test.json) | 20 | 40 | 454 | 20 |
| [Reserve](scans-reserve.json) | 7 | 14 | 133 | 5 |

Tune on development and freeze the reader before testing. Keep the reserve separate for a later decision. If a group informs changes, treat it as development evidence in future comparisons. Report groups separately and compare by issuer, since the two pages often share typography.

The sample emphasizes historical US retailers, industrial companies, and railroads. It tests short, preselected, upright English tables with the original paper colors, skew, and digitization defects. Results say little about full-page detection, phone photographs, handwriting, or other languages. The test group has only 20 explicit negatives.

## Rebuild from the original PDFs

The first command runs offline tests with Python 3.13. For the other commands, save the desired group's linked PDFs under the **local filenames** below in `dist/scans24-reports/`. Three filenames differ from the archive spelling. Use Poppler 26.12.0 on macOS to match the reference renders and choose a fresh output directory each time.

```sh
python3.13 -IBS Tests/PublicFilings/scans24/test_scans24.py
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set scans24-dev \
  --sources dist/scans24-reports --work dist/scans24-dev
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set scans24-test \
  --sources dist/scans24-reports --work dist/scans24-test
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set scans24-reserve \
  --sources dist/scans24-reports --work dist/scans24-reserve
```

The [rebuild script](../archival/rebuild.py) verifies every PDF, reference grid, crop, and final checksum file before publishing `images/`, `images.json`, `references.json`, and `LOCK.sha256`. Check a prepared directory with `shasum -a 256 -c LOCK.sha256` from inside it. Poppler printed a syntax warning for two test pages. Independent renders of all 80 images matched byte for byte. OCR requires an explicit [reader run](../independent/README.md#rebuild-and-run).

## Sampling and transcription

The [selection rule](selection.md) and [ordered candidate list](order.txt) were fixed before transcription. This is a convenience sample. The [offline tests](test_scans24.py) check the order, exclusion of previous scan collections and PDFs, distinct pages, source assignments, checksums, and printed subtotals.

- Development uses zero-based indices 0–13, test uses 14–34, and reserve uses 35–43, with four exclusions
- Commodore (5) and Konami (25) exceeded the 55 MB original file limit. Nintendo (35) had no PDF
- The selected file from collection 41 was a Gamble-Skogmo report. [Red Owl’s 1970 report](https://archive.org/download/redowlstoresannualreports/redowl1970.pdf), PDF page 11, identifies Gamble-Skogmo as its majority owner. Skipping that collection keeps this known relationship out of the reserve
- Fiscal years on the page can differ from the years in archive filenames. References use the printed headings
- Each crop is `[x, y, width, height]` in pixels from the upper left of a one-based PDF page. The New Yorker’s small PDF page size triggered the planned width adjustment to 230 dpi. All others use 160 dpi

Each page passed visual inspection and a raster check with `pdfimages -list`. No image enhancement or generated degradation was applied. The reference grids were transcribed visually without using reader output. They join wrapped labels, put spanning headings in the first covered cell, omit dot leaders and rules, preserve blanks, and use printed signs and parentheses.

The [fixed-grid scorer](../independent.py) checks numeric values at their original positions. Its separate text checks cover dashes, decorated zeros, starred figures, leading-dot decimals such as `.89`, and the Paramount Motors amount with an attached note. Italics alone can indicate a decrease in the Baltimore and Ohio report. The transcription retains the printed magnitude in those cells. Numeric accuracy therefore measures printed values and explicit signs, with limited evidence about interpretation of accounting conventions.

## Sources

| Group | Local filename linked to original | First page | Second page | Second schedule |
| --- | --- | ---: | ---: | --- |
| dev | [kayjewelry1973.pdf](https://archive.org/download/kayjewelerscorpannualreports/kayjewelry1973.pdf) | 18 | 20 | funds |
| dev | [missouripacific1977.pdf](https://archive.org/download/missouripacificrailroadannualreports/missouripacific1977.pdf) | 11 | 15 | funds |
| dev | [bakerraulang1953.pdf](https://archive.org/download/bakerraulangcompanyannualreports/bakerraulang1953.pdf) | 14 | 12 | assets |
| dev | [1989networkgeneralannualreport.pdf](https://archive.org/download/1993-network-general-annual-report/1989_NetworkGeneral_Annual_Report.pdf) | 17 | 19 | cash |
| dev | [richs1973.pdf](https://archive.org/download/richsincorporatedannualreports/richs1973.pdf) | 24 | 25 | funds |
| dev | [newyorker1974.pdf](https://archive.org/download/newyorkermagazineannualreports/newyorker1974.pdf) | 7 | 8 | funds |
| dev | [baldwinlimahamilton1964.pdf](https://archive.org/download/baldwinlimahamiltoncorpannualreports/baldwinlimahamilton1964.pdf) | 14 | 12 | assets |
| dev | [mangelstores1971.pdf](https://archive.org/download/mangelstorescorporationannualreport/mangelstores1971.pdf) | 20 | 21 | funds |
| dev | [nationaltool1958.pdf](https://archive.org/download/nationaltoolcompanyannualreports/nationaltool1958.pdf) | 7 | 8 | assets |
| dev | [foodfair1977.pdf](https://archive.org/download/unionpremierfoodfairpantryprideannualreports/foodfair1977.pdf) | 19 | 22 | funds |
| dev | [vornado1969.pdf](https://archive.org/download/vornadofoodgiantannualreports/vornado1969.pdf) | 11 | 14 | funds |
| dev | [bluecrossneohio1979.pdf](https://archive.org/download/bluecrossnortheastohioannualreports/bluecrossneohio1979.pdf) | 23 | 24 | funds |
| dev | [bethlehem1975.pdf](https://archive.org/download/bethlehemcorpannualreports/bethlehem1975.pdf) | 7 | 8 | funds |
| test | [korvette1965.pdf](https://archive.org/download/ejkorvetteannualreports/korvette1965.pdf) | 14 | 12 | assets |
| test | [sooline1960.pdf](https://archive.org/download/soolinerailwayannualreports/sooline1960.pdf) | 8 | 12 | assets |
| test | [cromptonandknowles1977.pdf](https://archive.org/download/cromptonandknowlescorporationannualreports/cromptonandknowles1977.pdf) | 12 | 14 | funds |
| test | [centranbancshares1977.pdf](https://archive.org/download/centralnationalbankcentranbancsharesannualreports/centranbancshares1977.pdf) | 14 | 16 | funds |
| test | [redowl1970.pdf](https://archive.org/download/redowlstoresannualreports/redowl1970.pdf) | 8 | 10 | funds |
| test | [monongahelarailway1968.pdf](https://archive.org/download/monongahelarailwaycompanyannualreports/monongahelarailway1968.pdf) | 2 | 3 | assets |
| test | [anchorsteelandconveyorannualreport1966.pdf](https://archive.org/download/AnchorSteelAndConveyorAnnualReport1966/AnchorSteelAndConveyorAnnualReport1966.pdf) | 12 | 10 | assets |
| test | [apiinstruments1968.pdf](https://archive.org/download/apiinstrumentsannualreports/apiinstruments1968.pdf) | 10 | 8 | assets |
| test | [elmorestores1961.pdf](https://archive.org/download/vjelmorestoresannualreports/elmorestores1961.pdf) | 10 | 5 | assets |
| test | [1977teledyneincannualreport.pdf](https://archive.org/download/1969-teledyne-inc.-annual-report/1977-Teledyne-Inc.-Annual-Report.pdf) | 17 | 20 | funds |
| test | [baltimoreandohio1943.pdf](https://archive.org/download/baltimoreandohiorailroadannualreports/baltimoreandohio1943.pdf) | 20 | 22 | assets |
| test | [atlantawestpoint1977.pdf](https://archive.org/download/atlantawestpointrailroadcompanyannualreports/atlantawestpoint1977.pdf) | 8 | 9 | funds |
| test | [rhodeswestern1968.pdf](https://archive.org/download/rhodeswesterndepartmentstoresannualreports/rhodeswestern1968.pdf) | 6 | 4 | assets |
| test | [zales1977.pdf](https://archive.org/download/zalesjewelersannualreports/zales1977.pdf) | 25 | 28 | funds |
| test | [delawarelackawanna1957.pdf](https://archive.org/download/delawarelackawannawesternrailroadannualreports/delawarelackawanna1957.pdf) | 18 | 16 | assets |
| test | [centralrailroadnj1966.pdf](https://archive.org/download/centralrailroadcompanyofnewjerseyannualreports/centralrailroadnj1966.pdf) | 19 | 20 | assets |
| test | [perfectfilm1968.pdf](https://archive.org/download/unitedcigarwhelanperfectfilmannualreports/perfectfilm1968.pdf) | 25 | 28 | funds |
| test | [genesco1977.pdf](https://archive.org/download/shkressgeneralshoegenescoannualreports/genesco1977.pdf) | 9 | 12 | funds |
| test | [philadelphiaelectric1976a.pdf](https://archive.org/download/philadelphiaelectriccompanyannualreports/philadelphiaelectric1976a.pdf) | 14 | 23 | funds |
| test | [acmecleveland1977.pdf](https://archive.org/download/acmeclevelandannualreports/acmecleveland1977.pdf) | 30 | 31 | funds |
| reserve | [winndixie1977.pdf](https://archive.org/download/winnlovettwinndixieannualreports/winndixie1977.pdf) | 7 | 10 | funds |
| reserve | [graydrug1975.pdf](https://archive.org/download/weinbergergraydrugstoresannualreports/graydrug1975.pdf) | 12 | 14 | funds |
| reserve | [wieboldtstores1975.pdf](https://archive.org/download/wieboldtstoresannualreports/wieboldtstores1975.pdf) | 10 | 12 | funds |
| reserve | [gcmurphy1975.pdf](https://archive.org/download/gcmurphycompanyannualreports/gcmurphy1975.pdf) | 23 | 25 | funds |
| reserve | [paramountmotors1971.pdf](https://archive.org/download/paramountmotorscompanyannualreports/paramountmotors1971.pdf) | 1 | 2 | assets |
| reserve | [marshallfield1976.pdf](https://archive.org/download/marshallfieldandcoannualreports/marshallfield1976.pdf) | 22 | 23 | funds |
| reserve | [castleandcooke1975.pdf](https://archive.org/download/castleandcookeltdannualreports/castleandcooke1975.pdf) | 17 | 21 | funds |
