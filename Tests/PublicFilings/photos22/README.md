# Photographed tables and textbook exercises

These two public sets exercise different parts of LocalTable. The photographs retain perspective, shadows, and curved paper. The textbook tables isolate grid layout, missing entries, and number formats on clean pages. Report each group separately. The exercises are digital originals and give no evidence about scan quality.

| Reference set | Development | First holdout | Fresh final sample |
| --- | ---: | ---: | ---: |
| [TabRecSet photographs](camera.json) | 16 tables, 168 numbers | 24 tables, 315 numbers | [30 tables, 389 numbers](camera-final.json) |
| [OpenStax exercises](education.json) | 16 tables, 239 numbers | 24 tables, 500 numbers | [30 tables, 580 numbers](education-final.json) |

The original holdout informed a change to the reader. Keep it as regression coverage. Only the last column was reserved for the revised candidate. Do not combine either holdout with the development results to estimate future accuracy.

Counts use the signed numeric cells defined by the [fixed-position scorer](../independent.py). It treats row labels and headings as text. A percentage sign in a heading alone leaves the entries in percentage points. The final sample has five negative figures in the photographs and 20 in the exercises. Use the paper financial statements for broader sign coverage.

## Rebuild offline

Only the reference grids, source identifiers, crops, and SHA-256 hashes are stored here. The original images and PDFs stay outside Git. Use Python 3.13, macOS `sips` (316), and Poppler `pdftoppm` (26.12.0). The offline unit tests need only Python.

1. For camera images, get [TabRecSet (CurveTabSet).zip](https://ndownloader.figshare.com/files/40332520) from [Figshare](https://doi.org/10.6084/m9.figshare.20647788.v9). Use the folder `TabRecSet (CurveTabSet)/image/english_all-line` as the source. Use the JPEGs listed in `camera.json` for the original split or `camera-final.json` for the final sample
2. For exercises, put the archived [business statistics PDF](https://archive.org/download/openstax-introductory-business-statistics/IntroductoryBusinessStatistics-OP.pdf) in `dist/openstax/stats.pdf` and the [microeconomics PDF](https://archive.org/download/openstax-ap-microeconomics-2e/APMicroeconomics2e-OP_0CGY3xk.pdf) in `dist/openstax/micro.pdf`. For the final sample, put the [macroeconomics PDF](https://archive.org/download/openstax-ap-macroeconomics-2e/APMacroeconomics2e-OP_7sE2Bz3.pdf) in `dist/openstax/macro.pdf`
3. From the repository root, use a fresh work directory per group. The suffix selects the group (`dev`, `blind`, or `final`)

```sh
python3.13 -IBS Tests/PublicFilings/photos22/test_photos22.py
python3.13 -IBS Tests/PublicFilings/photos22/rebuild.py camera-dev \
  --sources 'dist/TabRecSet (CurveTabSet)/image/english_all-line' --work dist/camera-dev
python3.13 -IBS Tests/PublicFilings/photos22/rebuild.py education-dev \
  --sources dist/openstax --work dist/education-dev
```

The script checks the reference manifest, source bytes, and rendered PNGs before publishing `images/`, `images.json`, and `references.json` in the work directory. Different renderer versions can produce different bytes. Investigate a mismatch before making comparisons. Add `--run --root dist/pane/stage` to run the local reader and scorer on a fresh rebuild.

## Selection and limitations

The sources, grids, and splits of each sample were frozen before the first run on that sample. Use development images for experiments. Once a held-out set has guided a change, count it as regression coverage and choose new independent examples for confirmation.

- **Photographs.** We ranked the original English all-line candidates by the SHA-256 of `localtable-22` followed by the filename stem. We screened annotated grids of 3–14 rows, 2–7 columns, at most 60 cells, and at least four numeric entries outside the first row and column. We looked for visible camera cues, legible figures, and distinct underlying tables, excluding personal records and altered-line variants. We took one crop per source image without straightening or scaling it. Of the first 40 accepted images, the first two of each five went to development and the next three to the initial holdout. Their last rank was 179, counting from zero. We started the fresh sample at rank 240, applied the same screening criteria, and set aside all 30 new images together
- **Photo references.** We used the archive’s English structure and content annotations as a draft, checked each grid against the pixels, fixed transcription errors, and normalized line wraps and symbols. Spanning cells use the upper-left position. The collection mixes scans and photos. Identification by sight cannot establish capture device, photographer, or independence of all original documents. The set favors readable, ruled tables
- **Exercises.** We selected published numeric grids in source order, using business statistics for development, microeconomics for the initial holdout, and macroeconomics for the fresh sample. We excluded the overlapping introductory chapters of the two economics books. The final sample only uses tables from chapters 5 through 18. A crop can cover just the visible portion of a continued table. We aligned native PDF text to printed cell borders, checked the rendered crops visually, and compared all non-whitespace characters and numeric tokens against a separate layout extraction. All three books share a publisher. The economics books also share authors and a layout, limiting the range of material covered

The tests check that no source photo, rendered PNG, or complete sequence of numeric targets repeats across the 140 tables. Related exercises can still share individual values. Reference figures preserve printed rounding and source inconsistencies, including the goods balance in macroeconomics table 9.1.

## Attribution and licenses

The reference data carry their source licenses separately from the project's code.

- [TabRecSet](https://doi.org/10.6084/m9.figshare.20647788) by Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu. [Research article](https://doi.org/10.1038/s41597-023-01985-8) and [authors’ license](https://github.com/MaxKinny/TabRecSet#license). The adapted annotations in `camera.json` and `camera-final.json` are licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
- The adapted grids in `education.json` and `education-final.json` use the [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) editions identified on the copyright pages of the pinned OpenStax PDFs. Line breaks were normalized
- *Introductory Business Statistics*, Alexander Holmes, Barbara Illowsky, and Susan Dean, © 2018 Rice University. Download for free at <https://openstax.org/details/books/introductory-business-statistics>
- *Principles of Microeconomics for AP® Courses 2e*, Steven A. Greenlaw and David Shapiro, © 2017 Rice University. Download for free at <https://openstax.org/details/books/principles-microeconomics-ap-courses-2e>
- *Principles of Macroeconomics for AP® Courses 2e*, Steven A. Greenlaw and David Shapiro, © 2017 Rice University. Download for free at <https://openstax.org/details/books/principles-macroeconomics-ap-courses-2e>
