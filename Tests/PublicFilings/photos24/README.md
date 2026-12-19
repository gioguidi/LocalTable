# Public photo and textbook benchmarks for 2.4

These 120 new tables contain 2,085 numeric targets. The six groups separate development, testing, and a fallback reserve. Keep the test and reserve inputs out of tuning. If test observations lead to a code change, report that the test set informed development and keep the reserve for a fresh comparison.

| Source | Development | Test | Reserve |
| --- | ---: | ---: | ---: |
| TabRecSet photographs | 20 tables, 447 numbers | 30 tables, 657 numbers | 10 tables, 112 numbers |
| OpenStax exercises | 19 tables, 253 numbers | 30 tables, 496 numbers | 11 tables, 120 numbers |

These are **reference counts**. Negative examples are sparse and clustered. The photo test group includes 17 negative targets in two tables. The textbook development group includes seven. The remaining four groups contain no negative targets. Use a larger financial benchmark to assess signs and accounting formats.

## What the groups cover

- [Photos](photos.json) include balance sheets, fares, prices, production costs, inventory, loan payments, and technical measurements. We used original English all-line images from TabRecSet. We widened the initial filter to 2–10 columns, 3–25 rows, and at most 160 grid positions, with at least four candidate amounts. We screened for legible printed numbers, visible camera artifacts, and distinct content. We excluded private records, obvious digital screenshots, handwritten answers, and altered-line variants. The final crops retain natural skew, page curvature, shadows, blur, markings, and blanks
- The photo order prioritizes shapes outside the earlier compact filter, then sorts by the SHA-256 of `localtable-24` followed by the original filename stem. We checked business and financial examples first within the pool of smaller tables. After visual screening, each block of six accepted images contributed its first two to development, next three to test, and last one to reserve. Only one table per image was used
- [Textbooks](textbook.json) use one separate PDF per split. *College Algebra* includes sales, imports, tips, employment, and paired measurements. *Statistics* includes hotel prices, tax schedules, income, survey counts, and contingency tables. *Introduction to Business* includes an income statement, company revenues, franchise investments, consolidated assets, and financial exercises. Some crops are page excerpts
- The tests check all 370 cases across this folder, [2.3](../photos23/README.md), and [2.2](../photos22/README.md) for duplicate case IDs, source photos, rendered hashes, and complete numeric sequences. A separate check flags substantial overlap of rows with two or more numbers. It requires at least two shared rows and 65% of the smaller set of distinct numeric rows. Textbook crops on a shared page must be disjoint

This is a curated sample of legible, ruled tables. TabRecSet includes photographs and scans. Capture method is inferred visually. Different images can share a publication, and some OpenStax titles share authors and layouts. Compare reader versions on the **same frozen inputs**. Report photographs and native PDF crops separately.

## Reference checks

The reference builder used no reader output. We checked the photo annotations against the crops, corrected transcription and alignment errors, normalized line breaks and symbols, and placed spanning values at the upper left. For the textbooks we aligned embedded PDF text to grid lines, inspected the crops, and compared the inventory of printed numbers and characters against a separate layout extraction.

The [fixed-position scorer](../independent.py) uses each case’s header and label boundaries. Dashes, units embedded in values, and unsupported groupings such as `1,32,000` or `9'852.50` are text under its US amount convention. Blank cells stay blank. The reference preserves printed totals even when they disagree with arithmetic.

| Case | Printed evidence |
| --- | --- |
| `photo24-08` | Rounded daily averages sum to 1,291. The published regional average is 1,289 |
| `textbook24-41` | The 2010 components are 3,413 and 7,164. The printed row total is 10,557 |
| `textbook24-49` | The drink counts sum to 30. The printed column total is 330 |

## Rebuild and verify

Only the annotated manifests, tests, and rebuild script are tracked. The tests use Python 3.13 and need no downloaded material. The offline rebuild uses macOS `sips` 316 for photos and Poppler `pdftoppm` 26.12.0 for books. Different renderer versions may change PNG bytes. Check any mismatch before comparing runs.

1. Obtain the [original TabRecSet archive](https://ndownloader.figshare.com/files/40332520) from [Figshare](https://doi.org/10.6084/m9.figshare.20647788.v9). Under `dist/`, keep the JPEGs named in `photos.json` under `TabRecSet (CurveTabSet)/image/english_all-line/`
2. Save the pinned public textbooks to `dist/openstax/` as [alg.pdf](https://archive.org/download/cnx-org-col11759/college-algebra.pdf), [hs.pdf](https://archive.org/download/openstax-hs-statistics/Statistics-WEB.pdf), and [biz.pdf](https://archive.org/download/openstax-introduction-to-business/IntroductionToBusiness-OP_8D04gAa.pdf)
3. From the repository root, use a new output directory for every group

```sh
set -e
script=Tests/PublicFilings/photos24
python3.13 -IBS "$script/test_photos24.py"
for part in dev test reserve; do
    python3.13 -IBS "$script/rebuild.py" "photos-$part" \
        --sources 'dist/TabRecSet (CurveTabSet)/image/english_all-line' \
        --work "dist/rebuilt24/photos-$part"
    python3.13 -IBS "$script/rebuild.py" "textbook-$part" \
        --sources dist/openstax --work "dist/rebuilt24/textbook-$part"
    for kind in photos textbook; do
        (cd "dist/rebuilt24/$kind-$part" && shasum -a 256 -c LOCK.sha256)
    done
done
```

The script verifies both the original files and the rendered PNGs. It publishes the output directory only after every check passes. Each `LOCK.sha256` covers `images.json`, `references.json`, and all PNGs in `images/`. The script does not invoke OCR or make network requests.

## Credits

The adapted grids have separate licenses from the code.

- [TabRecSet](https://doi.org/10.6084/m9.figshare.20647788) by Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu. See the [article](https://doi.org/10.1038/s41597-023-01985-8) and [authors’ license](https://github.com/MaxKinny/TabRecSet#license). Adapted annotations in `photos.json` are distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
- The adapted grids from three OpenStax textbooks in `textbook.json` are distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- [College Algebra](https://archive.org/details/cnx-org-col11759), OpenStax College Algebra, lead author Jay Abramson
- [Statistics](https://archive.org/details/openstax-hs-statistics), Barbara Illowsky and Susan Dean, © 2020 Texas Education Agency
- [Introduction to Business](https://archive.org/details/openstax-introduction-to-business), Lawrence J. Gitman, Carl McDaniel, Amit Shah, Monique Reece, Linda Koffel, Bethann Talsma, and James C. Hyatt, © 2018 Rice University. Download for free at <https://openstax.org/details/books/Introduction-Business>
