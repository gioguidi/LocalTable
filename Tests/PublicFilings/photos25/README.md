# Public photos and textbooks for 2.5

These 180 tables add 2,964 numeric targets. We selected the examples and fixed the references without running OCR or consulting model output. Keep the test groups out of tuning. If test results inform a code change, use fresh data for the next independent comparison.

| Reference data | Development | Held-out test |
| --- | ---: | ---: |
| [Printed-page photographs](photos.json) | 30 images, 555 numbers | 60 images, 756 numbers |
| [Textbook excerpts](textbook.json) | 30 images, 637 numbers | 60 images, 1,016 numbers |
| Negative targets | 28 across 7 tables | 119 across 34 tables |
| Percentage targets | 63 | 113 |

These counts describe the inputs. A negative percentage can fall into both categories. Report performance separately by source. The mix was chosen for coverage, so pooled accuracy cannot estimate an individual user's success rate.

## Selection and limits

- **Photos.** We screened original TabRecSet all-line photographs for legible printed values. We prioritized financial and business tables, including trial balances, a cash ledger, fees, and price lists. We also included technical data and quantitative exercises. We excluded apparent screenshots, photographed displays, private records, handwritten answers as primary data, and altered-line variants. Paper classification is a visual judgment. Crops retain skew, shadows, wrinkles, blur, and blank cells
- **Photo mix.** We used 56 photos from the archive's English folder and 34 from its Chinese folder. The latter contain numbers, units, letters, and mathematical symbols in the grid. They do not test Chinese text recognition. Twenty-five crops have only two rows. Both splits draw from the same archive, which lacks consistent publication IDs across photos. Distinct page photos can share a template
- **Photo split.** The initial filter allowed 2–80 rows, 2–20 columns, and up to 450 positions. We checked the archive annotations visually and corrected cell text, spans, and crop boundaries before scoring. We sorted the accepted images by the SHA-256 of the UTF-8 string `localtable-25:` followed by the original filename stem. The first of each three went to development, the other two to test
- **Textbooks.** We selected one grid per page from ruled or aligned numeric tables. Development includes 15 business statistics and 15 food service management tables from BCcampus. Testing includes 30 tables from each of two Lyryx accounting volumes. The test books share authors and editorial style. Examples within a book can be related. These are clean PDF crops at 144 dpi and provide no evidence about camera performance
- **Textbook verification.** All 3,104 grid positions, including blanks, were compared with PDFKit selections and checked with Poppler text extraction and visual inspection. Typography and whitespace were normalized. Thin separators between rows count as whitespace. The grids preserve printed figures, including errors
- **Independence.** Each grid has at least four numeric targets under the [existing scorer](../independent.py). Across releases 2.2–2.5 the offline tests check 550 grids for repeated case IDs, PNG hashes, and numeric sequences. They also check photo and PDF hashes. For a new grid the tests flag two or more shared numeric rows covering at least 65% of the smaller set of distinct numeric rows. This check can miss related fragments or rows containing only one number

## Reading the references

The reference builder uses no OCR. Source annotations and printed totals can disagree. Tests check debit and credit sums, a running ledger balance, rounded weekly taxes, and selected textbook totals. They also preserve these printed discrepancies.

| Table | Printed value | Calculated from the table |
| --- | ---: | ---: |
| `textbook25-20`, inventory total | $593.68 | $287.63 |
| `textbook25-27`, current year sales | $279,000 | $280,000 |
| `textbook25-28`, projected sales | $306,910 | $306,930 |
| `textbook25-53`, year 5 depreciation | 8.192 | 8,192 |

The scorer treats 21 body decimals without a leading zero in the development books (e.g., `.75` and `-.5`) and the annotated amount `8,422*` in the test books as text. They are outside the numeric counts.

## Rebuild offline

Use Python 3.13 for the manifest tests. The full rebuild also needs the source files below, macOS `sips` 316, and Poppler `pdftoppm` 26.12.0. Other renderer versions may change PNG bytes. Keep source images, PDFs, and outputs outside version control.

1. Download the [TabRecSet archive](https://ndownloader.figshare.com/files/40332520) from [Figshare version 9](https://doi.org/10.6084/m9.figshare.20647788.v9). Extract under `dist/`, retaining both `english_all-line` and `chinese_all-line` inside `TabRecSet (CurveTabSet)/image/`. The manifest names the 90 required JPEGs
2. Save the four eCampusOntario PDFs below in `dist/books25/` using the listed filenames
3. Run from the repository root with fresh output directories

```sh
set -e
script=Tests/PublicFilings/photos25
python3.13 -IBS "$script/test_photos25.py"
for part in dev test; do
    python3.13 -IBS "$script/rebuild.py" "photos-$part" \
        --sources 'dist/TabRecSet (CurveTabSet)/image' --work "dist/rebuilt25/photos-$part"
    python3.13 -IBS "$script/rebuild.py" "textbook-$part" \
        --sources dist/books25 --work "dist/rebuilt25/textbook-$part"
    for kind in photos textbook; do
        (cd "dist/rebuilt25/$kind-$part" && shasum -a 256 -c LOCK.sha256)
    done
done
```

The [shared loader](../photo_source.py) checks manifest, source file, rendered PNG, and lock hashes before publishing each group. The lock covers `images.json`, `references.json`, and all PNGs. No network calls are made during a rebuild.

## Credits and source files

The adapted annotations have separate licenses from the code. Each manifest includes source and adaptation details.

- [TabRecSet](https://doi.org/10.1038/s41597-023-01985-8) by Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu. The adapted photo annotations are distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) per the [authors' license](https://github.com/MaxKinny/TabRecSet#license)
- [oc371.pdf](https://openlibrary-repo.ecampusontario.ca/jspui/bitstream/123456789/371/1/IntroductoryBusinessStatisticswithInteractiveSpreadsheets1stCdnEdition.pdf), *Introductory Business Statistics with Interactive Spreadsheets*, 1st Canadian Edition. Original © 2010 Thomas K. Tiemann, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Canadian changes and additions © 2015 Mohammad Mahbobi, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Download this book for free at [BCcampus](http://open.bccampus.ca)
- [oc522.pdf](https://openlibrary-repo.ecampusontario.ca/jspui/bitstream/123456789/522/2/Basic-Kitchen-and-Food-Service-Management-1539194242._print.pdf), [*Basic Kitchen and Food Service Management*](https://opentextbc.ca/basickitchenandfoodservicemanagement/), © 2015 BC Cook Articulation Committee, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- [la1.pdf](https://openlibrary-repo.ecampusontario.ca/jspui/bitstream/123456789/891/3/ArnoldKyle-IntermFinAcct-Vol1-2021A.pdf) and [la2.pdf](https://openlibrary-repo.ecampusontario.ca/jspui/bitstream/123456789/892/3/ArnoldKyle-IntermFinAcct-Vol2-2021A.pdf), *Intermediate Financial Accounting*, volumes 1 and 2, G. Arnold, S. Kyle, and Lyryx Learning, 2021A, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Section 6.6 of volume 1 is excluded
