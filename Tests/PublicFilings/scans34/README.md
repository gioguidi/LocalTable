# Public paper scans, collection 34

This [test set](scans-test.json) contains **64 scanned excerpts from 32 additional issuers** in [McGill University’s Canadian corporate reports collection](https://archive.org/details/canadian-corporate-reports). Each issuer contributes two pages from one report. The 452 rows of figures contain 862 amount targets, including 26 negatives.

| Coverage | Excerpts |
| --- | ---: |
| Income or operations | 30 |
| Assets | 26 |
| Funds or changes in financial position | 7 |
| Mine development costs | 1 |
| One header row | 10 |
| Two to seven header rows | 54 |
| At least one negative amount | 11 |

**Scope.** All excerpts have two amount columns. The archive years range from 1972 through 1989, with 18 of 32 reports dated 1979 or 1980. The sample favors legible, upright English-language schedules with opening sections and printed subtotals. It includes faded ink, colored paper, crowded labels, and uneven alignment. It gives little evidence about wide tables, entire pages, handwriting, or camera photos. Use paired comparisons and group uncertainty by issuer. Some figures repeat between pages. There is no development split. Reserve fresh cases for another blind comparison if these results inform changes.

## Selection

We fixed the [sampling plan](selection.md) and [255-candidate order](order.txt) before transcription. We continued the unused ends of previous lists in descending collection order. The last selected report is at line 67. The manifest uses zero-based indices. Line numbers below start at one.

| Lines in order.txt | Reason for exclusion |
| --- | --- |
| 25, 43, 53, 55, 66 | Original PDF exceeded 22 MB |
| 1, 3, 4, 15, 19, 20, 22, 24, 26, 28, 33, 36, 37, 40, 46, 47, 48, 51, 52, 56, 58, 59, 65 | Potential overlap by issuer, historical name, or affiliation |
| 2, 6, 10, 14, 38 | Could not identify two suitable English-language comparative schedules on different pages |
| 27, 29 | Mistaken language exclusions based on French catalogue names |

**Sampling deviation.** During documentation after the lock, a check of the archive text showed that [Agropur](https://archive.org/download/McGillLibrary-631878-24124/631878.pdf#page=22) and [General Security](https://archive.org/download/McGillLibrary-634240-38131/634240.pdf#page=10) had English schedules. We had incorrectly inferred language from the creator names. We retained the frozen sample and recorded both omissions. The sample cannot be described as exactly the first 32 eligible reports. For future screening, check the page language directly.

The affiliation screen included possible links across time. Examples include [General Distributors and Metropolitan Stores](https://archive.org/download/McGillLibrary-634449-38101/634449.pdf#page=2), [Celanese’s earlier name](https://www.osc.ca/sites/default/files/pdfs/bulletins/oscb_20000218_2307.pdf#page=22), [New Harding and Harding Carpets](https://archive.org/download/McGillLibrary-630678-43538/630678.pdf#page=3), [Hollinger Argus and Dominion Stores](https://archive.org/download/McGillLibrary-635865-39074/635865.pdf#page=6), [Northwestern Utilities and Canadian Utilities](https://archive.org/download/McGillLibrary-639848-44276/639848.pdf#page=6), and [Domtar’s acquisitions of Standard Chemical and Howard Smith](https://publications.gc.ca/collections/collection_2020/bcp-pco/Z1-1975-1-41/Z1-1975-1-41-6-eng.pdf#page=100). We excluded drafts for [Asamera](https://www.upi.com/amp/Archives/1988/04/12/Gulf-Canada-wins-control-of-Asamera/7877576820800/), [Hugh Russel](https://www.russelmetals.com/en/about/history/), and [Lornex](https://propertyfile.gov.bc.ca/reports/PF896245.pdf#page=4) before locking. Lornex had an ownership link to Teck in [collection 27](../scans27/scans-test.json). The [Highland Valley operations](https://www.teck.com/media/HVC2040-Project-Description.pdf#page=226) also included Bethlehem Copper. Screening cannot rule out every historical ownership link.

## Reference checks

- We transcribed the printed grids visually. Existing archive search text helped locate pages and flagged figures for reinspection. A second agent reviewed all 64 images and references, including signs, units, and corrections. This was a review of the draft references, without a separate human transcription. We used no new OCR or LocalTable results during preparation
- We kept dates, units, and titles on separate header rows when printed on separate lines. Shared captions use the first cell of their span. We joined wrapped body labels, kept section rows, and omitted decorative leaders. Captions, header figures, and numbers embedded in labels fall outside the amount targets
- Two Carma grids retain a separate note column. R.L. Crain’s assets retain a second label column. The oversized orange section captions outside the boxes in the Québec Industrial Development report occupy their own rows. The English UAP income excerpt retains a fragment of the adjacent French heading at its left edge. We kept the English label column intact
- We preserved blank cells, printed dashes, and explicit accounting signs. Blanks and dashes count as zero only in arithmetic tests. We kept figures in their printed scale. All but one excerpt contain three to nine rows of amounts. We retained the 13-row Sungate development schedule because its prior-year amounts begin near the end
- The archive title for [Marks & Spencer](https://archive.org/download/McGillLibrary-633065-42298/633065.pdf#page=6) refers to the group and December 1980. The report names Marks & Spencer Canada Inc. and the balance sheet date is January 31, 1980. For [Ogilvie](https://archive.org/download/McGillLibrary-640214-44570/640214.pdf#page=2), the report describes a name change after the fiscal year. The manifest records the archive title, creator, and issuer separately
- The [tests](test_scans34.py) check printed subtotals or net amounts on every excerpt. Two pairs of draft transcription errors balanced arithmetically. Enlarged page inspection confirmed [Canbra’s 750,610 and 39,356,650](https://archive.org/download/McGillLibrary-636884-32224/636884.pdf#page=5) and [Waterloo’s 129,815 and (90,657)](https://archive.org/download/McGillLibrary-630590-30721/630590.pdf#page=17). We corrected both pairs before locking and checked Canbra against total assets outside the crop
- The [overlap checks](../archival/check_scans.py) found no reused image hashes among 4,490 earlier inputs and no matching grids among 3,979 structured references. They flag equal nonzero amount sequences, more than 80% positional agreement in equal-length sequences, or at least two shared distinct rows containing multiple nonzero magnitudes. All 64 new sequences are distinct. We also screened them against the other paper sets in this round and each other, with no matches. These checks cannot exclude all partial reuse

## Reproduce the inputs

Run the offline tests with Python 3.13 from the repository root. To audit and rebuild, put the [original PDFs](#source-pdfs) in `dist/scans34-reports/` under their six-digit filenames, totaling about 310 MB. Use Poppler 26.12.0 as on the original Mac and a fresh output directory. None of these commands runs OCR.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans34/test_scans34.py
  python3.13 -IBS Tests/PublicFilings/scans34/verify_sources.py \
    --sources dist/scans34-reports
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set scans34-test --sources dist/scans34-reports --work dist/scans34-test
  (cd dist/scans34-test && shasum -a 256 -c LOCK.sha256)
)
```

The [source audit](verify_sources.py) uses the [McGill page checks](../scans27/verify_sources.py) to verify each PDF hash, one raster covering at least 97.5% of each selected page in both dimensions, and no extractable text. The `scan` field gives raster width and height in pixels and effective horizontal and vertical resolution in the PDF, both 200 ppi. The `crop` field gives left and top offsets, width, and height in pixels at 160 dpi. [Rebuilding](../archival/rebuild.py) renders original colors with `pdftoppm` without enhancement, then checks the references, PNGs, and final lock. The repository stores the metadata and references. All source PDFs and PNGs stay outside Git.

To repeat the full overlap check with all historical input manifests available, run `python3.13 -IBS Tests/PublicFilings/scans34/test_scans34.py --prior dist/benchmarks`. The default tests need only the tracked files.

## Source PDFs

Page numbers refer to one-based PDF positions in manifest order. The [manifest](scans-test.json) pins SHA-256 digests for every source and rendered crop.

| Report | Archive year | PDF pages |
| --- | ---: | --- |
| [Carma Developers Ltd.](https://archive.org/download/McGillLibrary-636270-32290/636270.pdf) | 1980 | 22, 23 |
| [R.L. Crain Limited](https://archive.org/download/McGillLibrary-632493-45509/632493.pdf) | 1979 | 8, 7 |
| [Automotive Hardware Limited](https://archive.org/download/McGillLibrary-632020-26174/632020.pdf) | 1979 | 14, 12 |
| [Benson & Hedges (Canada) Inc.](https://archive.org/download/McGillLibrary-631293-27230/631293.pdf) | 1980 | 9, 8 |
| [TD Realty Investments](https://archive.org/download/McGillLibrary-632967-49412/632967.pdf) | 1980 | 12, 13 |
| [Budd Canada Inc.](https://archive.org/download/McGillLibrary-631594-28352/631594.pdf) | 1980 | 8, 9 |
| [Nova Scotia Power Commission](https://archive.org/download/McGillLibrary-639525-44327/639525.pdf) | 1972 | 17, 14 |
| [Cyprus Anvil Mining Corporation](https://archive.org/download/McGillLibrary-638766-33907/638766.pdf) | 1979 | 20, 18 |
| [Silverwood Industries Limited](https://archive.org/download/McGillLibrary-635990-47902/635990.pdf) | 1979 | 17, 18 |
| [Inland Natural Gas Co. Ltd.](https://archive.org/download/McGillLibrary-634132-39971/634132.pdf) | 1979 | 9, 10 |
| [Vulcan Industrial Packaging Limited](https://archive.org/download/McGillLibrary-640256-50987/640256.pdf) | 1979 | 12, 10 |
| [Whonnock Industries Limited](https://archive.org/download/McGillLibrary-631209-51740/631209.pdf) | 1979 | 15, 16 |
| [Marks & Spencer Canada Inc.](https://archive.org/download/McGillLibrary-633065-42298/633065.pdf) | 1980 | 8, 6 |
| [Systems Dimensions Ltd.](https://archive.org/download/McGillLibrary-632955-49222/632955.pdf) | 1978 | 9, 12 |
| [Sceptre Resources Limited](https://archive.org/download/McGillLibrary-630442-47347/630442.pdf) | 1980 | 20, 19 |
| [Consumers Packaging Inc.](https://archive.org/download/McGillLibrary-636503-33208/636503.pdf) | 1986 | 19, 20 |
| [WCI Canada Limited](https://archive.org/download/McGillLibrary-635277-51269/635277.pdf) | 1979 | 6, 4 |
| [Alberta Energy Company Ltd.](https://archive.org/download/McGillLibrary-635838-24181/635838.pdf) | 1980 | 35, 36 |
| [Continental Can Company of Canada Limited](https://archive.org/download/McGillLibrary-636498-33220/636498.pdf) | 1972 | 10, 8 |
| [Canbra Foods Ltd.](https://archive.org/download/McGillLibrary-636884-32224/636884.pdf) | 1985 | 6, 5 |
| [Canadian Industrial Innovation Centre/Waterloo](https://archive.org/download/McGillLibrary-630590-30721/630590.pdf) | 1987 | 17, 16 |
| [Economic Investment Trust Limited](https://archive.org/download/McGillLibrary-632419-35372/632419.pdf) | 1979 | 7, 6 |
| [Crown Trust Company](https://archive.org/download/McGillLibrary-633796-33874/633796.pdf) | 1980 | 10, 8 |
| [UAP Inc.](https://archive.org/download/McGillLibrary-633615-50207/633615.pdf) | 1980 | 14, 12 |
| [Québec Industrial Development Corporation](https://archive.org/download/McGillLibrary-630741-45464/630741.pdf) | 1976 | 23, 22 |
| [Scott-LaSalle Ltd.](https://archive.org/download/McGillLibrary-632209-47416/632209.pdf) | 1978 | 5, 6 |
| [Ogilvie Mills Ltd.](https://archive.org/download/McGillLibrary-640214-44570/640214.pdf) | 1975 | 3, 4 |
| [Hardee Farms International Ltd.](https://archive.org/download/McGillLibrary-632544-38875/632544.pdf) | 1977 | 10, 8 |
| [Industrial-Alliance Life Insurance Company](https://archive.org/download/McGillLibrary-634835-39944/634835.pdf) | 1989 | 16, 18 |
| [Ashland Oil Canada Limited](https://archive.org/download/McGillLibrary-637083-25805/637083.pdf) | 1978 | 14, 12 |
| [Sungate Resources Ltd.](https://archive.org/download/McGillLibrary-640577-49144/640577.pdf) | 1981 | 8, 7 |
| [Bridger Petroleum Corporation Ltd.](https://archive.org/download/McGillLibrary-631422-27737/631422.pdf) | 1975 | 17, 18 |
