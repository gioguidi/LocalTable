# Public camera photos for 2.6

The [reference manifest](photos.json) contains 100 new crops of printed tables with 1,445 numeric targets. We selected the images and checked the references against the photos without consulting OCR output. We locked the image hashes and reference grids before running the reader. Use development data for tuning. If test results inform a change, use fresh cases for the next independent comparison.

| Reference data | Development | Held-out test |
| --- | ---: | ---: |
| English folder | 21 tables, 257 numbers | 43 tables, 682 numbers |
| Chinese folder | 14 tables, 202 numbers | 22 tables, 304 numbers |
| All photos | 35 tables, 459 numbers | 65 tables, 986 numbers |
| Negative targets | 36 across 6 tables | 28 across 6 tables |
| Percentage targets | 27 across 4 tables | 51 across 8 tables |

## Coverage and limits

- We selected legible printed tables from the original TabRecSet all-line folders. The mix includes a loan schedule, income statement, invoices, price lists, public statistics, and technical exercises. The crops retain shadows, folds, skew, blur, and occasional marks. We screened out apparent screen captures, photographed displays, private records, and handwritten answers. Identifying paper from a photo is a visual judgment
- The Chinese folder contributes cropped numeric grids, sometimes with units or mathematical symbols. These cases do not evaluate Chinese text recognition. Twenty crops have only two rows and 42 have no header. The set measures reading individual table crops. It cannot establish performance on whole pages or a typical user's mix of documents
- After checking the references, we sorted by the SHA-256 of the UTF-8 string `localtable-26:` followed by the source filename without its extension. The first seven of each 20 went to development and the remaining 13 to test
- The [offline tests](test_photos26.py) check for reused photo names, source hashes, and matching segment identifiers. They compare case IDs, crop hashes, and numeric sequences across these 100 tables, the [100 new textbook tables](../textbooks26/), and 550 earlier cases from 2.2 through 2.5. Two or more matching numeric rows covering at least 65% of the smaller set of distinct numeric rows trigger a failure. Rows containing only one number do not count in this overlap check
- Both splits and prior releases draw from the same public archive. Different photos can share a layout or origin. The archive lacks consistent publication IDs and the overlap checks can miss related excerpts. Report these results separately from scans and clean PDF renders

## Reading the references

We used the source annotations as a starting point, visually checked the printed figures, and corrected transcription errors and grid boundaries. Whitespace, line breaks, and mathematical symbols are normalized. The [scorer](../independent.py) excludes heading rows and leading label columns from numeric targets. It treats mixed separators such as `1.525,586` in `photo26-044` as text.

The tests check printed totals and the loan's running balance. They also preserve discrepancies in the original. For example, the last row of `photo26-015` shows an increase from 10,303 to 20,276. That implies roughly 97% growth. The printed percentage remains 116%.

## Rebuild offline

Download the [TabRecSet archive](https://ndownloader.figshare.com/files/40332520) from [Figshare version 9](https://doi.org/10.6084/m9.figshare.20647788.v9). Extract the `english_all-line` and `chinese_all-line` folders under `dist/TabRecSet (CurveTabSet)/image/`. The manifest names the 100 required JPEGs and gives each crop in pixels from the top left as x, y, width, height. Keep the images and outputs outside version control.

Run from the repository root with Python 3.13 and macOS `sips` 316. The tests use only the manifests. The [builder](../photo_source.py) verifies the source JPEGs, rendered PNGs, and locks and needs fresh output directories. Other renderer versions may produce different bytes.

```sh
base=dist/benchmarks/2.6.0
suite=Tests/PublicFilings/photos26
python3.13 -IBS "$suite/test_photos26.py"
for group in photos-dev photos-test; do
  python3.13 -IBS "$suite/rebuild.py" "$group" \
    --sources 'dist/TabRecSet (CurveTabSet)/image' --work "$base/datasets/$group" || exit 1
  (cd "$base/datasets/$group" && shasum -a 256 -c LOCK.sha256) || exit 1
done
```

## Source credits

[TabRecSet](https://doi.org/10.1038/s41597-023-01985-8), Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu (2023). The adapted grid annotations are distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) per the [authors' license](https://github.com/MaxKinny/TabRecSet#license). The repository contains the adapted annotations and image hashes. Download original images from the source above.
