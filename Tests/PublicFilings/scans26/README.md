# Public paper scans for LocalTable 2.6

These are 100 table excerpts from 100 scanned pages of 50 corporate reports in the [University of Alberta Library collection](https://archive.org/details/larc). The reports span 1980 to 1988 and include faded print, uneven lighting, colored pages, a handwritten circle, and small multi-column figures. Git contains references and checksums. PDFs and images stay outside Git.

| Measure | [Development](scans-dev.json) | [Blind test](scans-test.json) |
| --- | ---: | ---: |
| Issuers | 15 | 35 |
| Excerpts | 30 | 70 |
| Income, loss, or operations | 15 | 33 |
| Funds or changes in financial position | 10 | 28 |
| Assets | 5 | 7 |
| Other schedules | 0 | 2 |
| Numeric targets | 288 | 710 |
| Of which negative | 17 | 62 |

Use development for tuning. Freeze the reader and scoring method before examining test outcomes. Pair comparisons by issuer because pages share printing and scan conditions. Once test results guide further changes, use a fresh sample for the next blind estimate.

The sample covers short, upright excerpts from one historical archive, mostly in Canada. We selected readable English-language tables with comparative periods. Results describe recognition after cropping. They cannot establish accuracy for full-page detection, phone photos, handwriting, or modern filings. The 62 negative test amounts are a small sample.

## Reproduce the inputs

From the repository root, run the offline tests with Python 3.13. To rebuild either group, download its linked PDFs below under their original names in `dist/scans26-reports/` and use Poppler 26.12.0 on macOS. Pick a fresh output directory for each rebuild.

```sh
python3.13 -IBS Tests/PublicFilings/scans26/test_scans26.py
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set scans26-dev \
  --sources dist/scans26-reports --work dist/scans26-dev
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set scans26-test \
  --sources dist/scans26-reports --work dist/scans26-test
(cd dist/scans26-dev && shasum -a 256 -c LOCK.sha256)
(cd dist/scans26-test && shasum -a 256 -c LOCK.sha256)
```

The [rebuild script](../archival/rebuild.py) checks the source PDFs, references, rendered images, and checksum files. Both groups reproduced byte for byte. None of these commands runs OCR.

## Sampling and exceptions

The [sampling protocol](selection.md) and [candidate list](order.txt) preceded transcription. The catalogue query returned 1,030 entries. The first 65 candidates in the frozen order yielded the 50 reports. These exclusions use one-based line numbers from the candidate list. Manifests use zero-based indices.

| Lines | Reason |
| --- | --- |
| 2, 11, 12, 16 | Downloads timed out or the archive returned an error |
| 6, 30, 42, 60 | Precautionary exclusions during overlap screening for General Motors, Campbell Soup, and Du Pont. We did not establish a duplicate for each |
| 7, 39, 40, 51 | Known or likely overlap with Genstar, Canadian Pacific, Campbell Red Lake (Dome subsidiary), or Canada Development Corporation (Polysar) |
| 26 | English and French schedules interleaved |
| 48 | Meeting circular without the statements |
| 53 | Only one suitable comparative page. The earnings statement has one period |

We checked issuer identifiers against the earlier paper samples and excluded known affiliates. Corporate ownership can change over time, and separate issuers may still be connected. The [offline tests](test_scans26.py) check order, report identifiers, source hashes, distinct pages, counts, locked outputs, and selected printed arithmetic.

## Transcription and checks

- Every selected page contains a large raster image. We used `pdftoppm` at 160 dpi without cleanup. Crop coordinates are left, top, width, and height in pixels
- We transcribed the printed grids visually, then checked enlarged figures and printed subtotals. Existing archive text helped locate pages and flag digit sequences for reinspection. The printed image takes precedence. Neither eligibility nor transcription used LocalTable results
- Wrapped labels and adjacent row headings share one label cell. We omitted decorative leaders. Printed dashes and blanks remain distinct. A deduction is unsigned unless the print marks it negative
- Massey-Ferguson uses annual columns beside a separate quarterly panel. Scurry-Rainbow compares a nine-month transition period and a full year. Scintrex uses assets and retained earnings because the earnings page has a blurred column
- [Edmonton Northlands, PDF page 26](https://archive.org/download/Edmo0240_1984/Edmo0240_1984.pdf) has two one-dollar differences for 1983. Lounges and dining facilities prints 723,515 against 723,514 by subtraction. Rodeos prints (4,899) against (4,898). The references preserve both printed values

## Source PDFs

Page numbers refer to one-based PDF positions in manifest order. The links use the archive catalogue names.

### Development

| Report | Archive year | Pages |
| --- | ---: | --- |
| [GHI Mortgage Investors](https://archive.org/download/GHIM1825_1980/GHIM1825_1980.pdf) | 1980 | 7, 6 |
| [GM Resources Ltd](https://archive.org/download/GMRe2158_1980/GMRe2158_1980.pdf) | 1980 | 14, 15 |
| [Peregrine Petroleum Ltd](https://archive.org/download/Pere0310_1983/Pere0310_1983.pdf) | 1983 | 8, 9 |
| [Trapper Resources Lyd](https://archive.org/download/Trap0296_1986/Trap0296_1986.pdf) | 1986 | 10, 11 |
| [Mercantile Bank of Canada](https://archive.org/download/Merc2314_1982/Merc2314_1982.pdf) | 1982 | 26, 24 |
| [Canadian Pacific Ltd](https://archive.org/download/Cana2045_1982/Cana2045_1982.pdf) | 1982 | 21, 23 |
| [Tombill Mines Ltd](https://archive.org/download/Tomb1259_1981/Tomb1259_1981.pdf) | 1981 | 19, 21 |
| [TransAlta Utilities Corporation](https://archive.org/download/Tran0446_1983/Tran0446_1983.pdf) | 1983 | 19, 22 |
| [Church's Fried Chicken Inc](https://archive.org/download/Chur2277_1980/Chur2277_1980.pdf) | 1980 | 34, 32 |
| [BASF Aktiengesellschaft](https://archive.org/download/BASF2741_1981/BASF2741_1981.pdf) | 1981 | 52, 50 |
| [Sklar Manufacturing Ltd](https://archive.org/download/Skla1149_1980/Skla1149_1980.pdf) | 1980 | 12, 13 |
| [British Columbia Telephone Company](https://archive.org/download/Brit1186_1986/Brit1186_1986.pdf) | 1986 | 35, 38 |
| [Popular Industries Ltd](https://archive.org/download/Popu1431_1980/Popu1431_1980.pdf) | 1980 | 10, 11 |
| [Extendicare Ltd.](https://archive.org/download/Exte4498_1981/Exte4498_1981.pdf) | 1981 | 16, 17 |
| [Grafton Group Ltd](https://archive.org/download/Graf2152_1980/Graf2152_1980.pdf) | 1980 | 20, 22 |

### Blind test

| Report | Archive year | Pages |
| --- | ---: | --- |
| [Dofasco Inc.](https://archive.org/download/Dofa2048_1980/Dofa2048_1980.pdf) | 1980 | 17, 19 |
| [Molson Companies Ltd](https://archive.org/download/Mols0529_1981/Mols0529_1981.pdf) | 1981 | 24, 26 |
| [Ontario Energy Corporation](https://archive.org/download/Onta1577_1980/Onta1577_1980.pdf) | 1980 | 18, 19 |
| [Phoenix Canada Oil Company](https://archive.org/download/Phoe1432_1980/Phoe1432_1980.pdf) | 1980 | 13, 14 |
| [Imasco Limited](https://archive.org/download/Imas1454_1987/Imas1454_1987.pdf) | 1987 | 40, 42 |
| [Beneficial Corporation](https://archive.org/download/Bene1647_1986/Bene1647_1986.pdf) | 1986 | 20, 32 |
| [Knee Hill Energy Canada Ltd](https://archive.org/download/Knee0266_1987/Knee0266_1987.pdf) | 1987 | 13, 14 |
| [Petromines Ltd](https://archive.org/download/Petr3352_1988/Petr3352_1988.pdf) | 1988 | 9, 10 |
| [Telstar Resources Ltd](https://archive.org/download/Tels3245_1983/Tels3245_1983.pdf) | 1983 | 17, 18 |
| [Dylex Ltd](https://archive.org/download/Dyle2771_1980/Dyle2771_1980.pdf) | 1980 | 28, 30 |
| [Massey-Ferguson Ltd](https://archive.org/download/Mass2860_1983/Mass2860_1983.pdf) | 1983 | 19, 20 |
| [Edmonton Northlands](https://archive.org/download/Edmo0240_1984/Edmo0240_1984.pdf) | 1984 | 26, 30 |
| [Canada Development Corporation](https://archive.org/download/Cana2817_1983/Cana2817_1983.pdf) | 1983 | 30, 31 |
| [Dominion Stores Ltd](https://archive.org/download/Domi2255_1980/Domi2255_1980.pdf) | 1980 | 16, 17 |
| [Sobeys Stores Ltd](https://archive.org/download/Sobe1131_1980/Sobe1131_1980.pdf) | 1980 | 10, 8 |
| [Standard Life](https://archive.org/download/Stan1077_1982/Stan1077_1982.pdf) | 1982 | 15, 14 |
| [Dow Chemical Canada Inc](https://archive.org/download/DowC2760_1980/DowC2760_1980.pdf) | 1980 | 27, 30 |
| [Savanna Resources Ltd](https://archive.org/download/Sava3306_1985/Sava3306_1985.pdf) | 1985 | 9, 12 |
| [Goldlund Mines Ltd](https://archive.org/download/Gold2137_1981/Gold2137_1981.pdf) | 1981 | 4, 6 |
| [Czar Resources Ltd](https://archive.org/download/Czar2454_1980/Czar2454_1980.pdf) | 1980 | 24, 25 |
| [Brascan Ltd](https://archive.org/download/Bras1519_1984/Bras1519_1984.pdf) | 1984 | 36, 37 |
| [Halifax Developments Ltd](https://archive.org/download/Hali0019_1980/Hali0019_1980.pdf) | 1980 | 5, 8 |
| [Goldmark Minerals Ltd.](https://archive.org/download/Gold3954_1984/Gold3954_1984.pdf) | 1984 | 8, 9 |
| [United Siscoe Mines Limited](https://archive.org/download/Unit0118_1981/Unit0118_1981.pdf) | 1981 | 12, 13 |
| [Eldorado Nuclear Ltd](https://archive.org/download/Eldo4477_1981/Eldo4477_1981.pdf) | 1981 | 23, 25 |
| [Federal Kirkland Mines Ltd](https://archive.org/download/Fede0248_1985/Fede0248_1985.pdf) | 1985 | 7, 8 |
| [Baton Broadcasting Inc](https://archive.org/download/Bato0110_1981/Bato0110_1981.pdf) | 1981 | 14, 15 |
| [Scintrex Ltd](https://archive.org/download/Scin2696_1980/Scin2696_1980.pdf) | 1980 | 12, 10 |
| [NOVA, AN ALBERTA CORPORATION](https://archive.org/download/NOVA0928_1986/NOVA0928_1986.pdf) | 1986 | 28, 33 |
| [Edmonton International Industries Ltd](https://archive.org/download/Edmo0243_1984/Edmo0243_1984.pdf) | 1984 | 8, 9 |
| [Unicorp Financial Corporation](https://archive.org/download/Unic1788_1980/Unic1788_1980.pdf) | 1980 | 13, 15 |
| [Canadian Imperial Bank of Commerce](https://archive.org/download/Cana1498_1981/Cana1498_1981.pdf) | 1981 | 22, 20 |
| [Donohue Inc](https://archive.org/download/Dono2281_1980/Dono2281_1980.pdf) | 1980 | 10, 11 |
| [North Continental Energy Ltd](https://archive.org/download/Nort0278_1987/Nort0278_1987.pdf) | 1987 | 7, 8 |
| [Scurry-Rainbow Oil Ltd](https://archive.org/download/Scur2710_1980/Scur2710_1980.pdf) | 1980 | 10, 11 |
