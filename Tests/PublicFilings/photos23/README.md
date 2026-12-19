# Public photographs and textbook tables for 2.3

These 110 new tables test two kinds of input. The photographs retain camera artifacts. The textbook crops have sharp text but include incomplete exercises, accounting negatives, repeated columns, and tables without headings. Report each source group separately.

| Group | Tables | Numeric targets | Negative targets |
| --- | ---: | ---: | ---: |
| `photos-dev` | 20 | 224 | 5 |
| `photos-test` | 30 | 316 | 12 |
| `textbook-dev` | 20 | 494 | 14 |
| `textbook-test` | 40 | 729 | 8 |

These counts describe the reference grids. The [fixed-position scorer](../independent.py) treats headers and designated label columns as text. It tests a percentage as a fraction only when the cell includes a percent sign.

## How the inputs were chosen

The source lists, crops, and cell values were frozen before recognition on each group. Only use development cases to change the reader. Once test results guide a change, keep those cases for regression testing and reserve fresh material for the next evaluation.

- **[Photographs](photos.json)** continue the [2.2 selection procedure](../photos22/README.md) at zero-based candidate rank 460. We used the original TabRecSet English all-line images. We screened for legible printed figures, visible signs of camera capture, and distinct tables, including costs, forecasts, prices, and investment flows. We excluded private records, altered-line variants, and obvious screenshots. Each block of five accepted photographs contributed its first two to development and the remaining three to testing. One native-resolution crop per source image preserves skew, page curvature, lighting, blur, marks, and empty cells
- **Photo references** started with the authors’ cell annotations. Each accepted table was checked visually. We corrected transcription and alignment errors and normalized line wraps, superscripts, and subscripts. Spanning cells use their upper-left position. TabRecSet includes both scans and photographs. Capture method is inferred from visible clues, and two different images could share a photographer or publication
- **[Textbooks](textbook.json)** use *Principles of Economics 2e* for development and *Introductory Statistics* for testing. The first includes production costs, returns, income, and trade. The second includes price and frequency tables, survey counts, currency values, and paired measurements. We selected distinct printed grids, including some page excerpts. We rendered crops at 144 dpi, aligned embedded PDF text to printed rules, compared character and number inventories with a separate layout extraction, and inspected the crops visually. Printed rounding and incomplete exercises are preserved
- **Overlap checks** cover image hashes, source photograph and PDF hashes, and complete numeric sequences across all 250 cases here and in the 2.2 photo and textbook sets. The books share a publisher and some contributors with earlier material. Similar exercises and layouts can recur even when the complete figures differ

The sample favors readable, ruled tables. Its development and test books differ in subject and layout. A change in score between those groups alone cannot establish an improvement. Compare reader versions on the same frozen inputs.

## Rebuild from local files

Only manifests, references, and scripts are tracked. The rebuild makes no network requests. The offline tests need Python 3.13. To render the pinned PNG bytes, use macOS `sips` 316 and Poppler `pdftoppm` 26.12.0. Keep downloaded originals in an ignored directory.

1. For photos, obtain [TabRecSet (CurveTabSet).zip](https://ndownloader.figshare.com/files/40332520) from [Figshare](https://doi.org/10.6084/m9.figshare.20647788.v9). Use the JPEGs listed in `photos.json` from `TabRecSet (CurveTabSet)/image/english_all-line`
2. For textbooks, save the [archived economics draft](https://archive.org/download/cnx-org-col12122/principles-of-economics-2e-draft.pdf) as `dist/openstax/econ.pdf` and the [statistics edition](https://archive.org/download/introductory-statistics-op-i-6t-ai-7e/IntroductoryStatistics-OP_i6tAI7e.pdf) as `dist/openstax/stat.pdf`
3. Run from the project root with a fresh output directory for each group. Use `photos-test` or `textbook-test` in place of the corresponding development group for the reserved inputs

```sh
python3.13 -IBS Tests/PublicFilings/photos23/test_photos23.py
python3.13 -IBS Tests/PublicFilings/photos23/rebuild.py photos-dev \
  --sources 'dist/TabRecSet (CurveTabSet)/image/english_all-line' --work dist/photos-dev
python3.13 -IBS Tests/PublicFilings/photos23/rebuild.py textbook-dev \
  --sources dist/openstax --work dist/textbook-dev
(cd dist/photos-dev && shasum -a 256 -c LOCK.sha256)
```

The script verifies the manifests, original files, every PNG, and the combined input lock before publishing the output directory. The lock covers `images.json`, `references.json`, and `images/*.png`. A different renderer version can change bytes. Investigate a mismatch before comparing scores. To run the reader and scorer, add `--run --root dist/pane/stage` to a fresh rebuild.

## Credits

The adapted reference grids retain separate licenses from the code.

- [TabRecSet](https://doi.org/10.6084/m9.figshare.20647788) by Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu. See the [research article](https://doi.org/10.1038/s41597-023-01985-8) and [authors’ license](https://github.com/MaxKinny/TabRecSet#license). Adapted annotations in `photos.json` are distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
- The adapted OpenStax grids in `textbook.json` are distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Line breaks, symbols, and footnote placement were normalized
- *Principles of Economics 2e*, OpenStax Economics, Steven A. Greenlaw and David Shapiro. [Archived draft and license](https://archive.org/details/cnx-org-col12122)
- *Introductory Statistics*, Barbara Illowsky and Susan Dean, © 2018 Rice University. Download for free at <https://openstax.org/details/books/introductory-statistics>
