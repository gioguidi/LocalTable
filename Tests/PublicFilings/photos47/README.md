# Public camera photos, collection 47

The [eight locked photos](photos.json) contain **177 scored numbers in 43 rows**. Each has a column header, row labels, and at least four rows of amounts. Two agents visually checked all figures before recognition. The second transcribed the images without seeing the references. Both readings agreed on the retained values. There was no human audit.

| Case | Printed section | Rows | Numbers |
| --- | --- | ---: | ---: |
| 001 | College admission thresholds | 9 | 63 |
| 002 | Employee incentive plan by role | 4 | 8 |
| 003 | Bus fare limits and ticket prices | 7 | 21 |
| 004 | Device shipments and market share | 4 | 8 |
| 005 | Historical totals by year | 4 | 20 |
| 006 | Class sizes by grade range | 6 | 12 |
| 007 | League standings | 4 | 20 |
| 008 | Clothing measurements by size | 5 | 25 |

## Selection and validation

We screened the original TabRecSet v9 all-line photographs using source annotations. We prioritized contiguous runs of four or more rows and two or more numeric columns with headings and labels. Within each folder and heading group we screened candidates in SHA-256 order of `localtable-47:` plus the original filename stem. The final choice was deliberate. We excluded apparent screens, handwritten values, personal records, receipts, and repeated tables. We used one crop per photo and retained blur, curvature, shadows, and fragments along the edges. No recognition results or user screenshots informed the sample.

- Case 001 starts at the column headings below a partly visible caption. Both readings give 86 for B.Com (H) under ST, correcting the source annotation of 85
- In 003 the last four vehicle class labels are blank. Case 004 preserves the printed total of `1395` even though the components add to 1395.2
- We joined wrapped headings with spaces. The numeric score excludes the header and first column. Case 001 accounts for 36% of all targets and the other seven tables have Chinese headings. All are ruled, with no negative values. Report document counts alongside cell scores

The [checks](test_photos47.py) verify the lock, source identities, numeric row overlap, and printed relationships. No crop matched any of 6,051 earlier image hashes. No sequence of target values matched any of 5,540 prior references with explicit header counts through collection 46, including proportional rescalings. Common small-number pairs can recur in unrelated tables. Earlier sets used the same public archive.

## Rebuild

Extract the `image/english_all-line` and `image/chinese_all-line` folders from the [TabRecSet v9 ZIP](https://ndownloader.figshare.com/files/40332520) under `dist/TabRecSet (CurveTabSet)/`. Crop rectangles give x, y, width, and height from the top left. Run from the repository root with Python 3.13 and macOS `sips` 316. The [builder](rebuild.py) checks JPEG and PNG hashes and requires a fresh output directory.

```sh
suite=Tests/PublicFilings/photos47
out=dist/benchmarks/grid47/datasets/photos-test
python3.13 -IBS "$suite/test_photos47.py"
# Optional, with the earlier local datasets
python3.13 -IBS "$suite/test_photos47.py" --prior-root dist/benchmarks
python3.13 -IBS "$suite/rebuild.py" photos-test --sources 'dist/TabRecSet (CurveTabSet)/image' --work "$out"
(cd "$out" && shasum -a 256 -c LOCK.sha256 && shasum -a 256 LOCK.sha256)
```

Two builds produced identical files. The SHA-256 of `LOCK.sha256` is `5473785042e126cea2a23318aeb83dfdaa1bda48668f2631b56a263a6cbf81a5`.

[TabRecSet v9](https://doi.org/10.6084/m9.figshare.20647788.v9) by Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu ([2023 paper](https://doi.org/10.1038/s41597-023-01985-8)). We adapted rectangular sections and checked printed values and labels against the photographs. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors’ license](https://github.com/MaxKinny/TabRecSet#license).
