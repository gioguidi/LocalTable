# Public camera photos, collection 46

The [eight locked photos](photos.json) contain **100 scored numbers on 39 rows**. Each has at least four rows of amounts, seven have column headings, and five have row labels. Two agents visually checked all figures before recognition. The second worked from image crops without seeing the references. We excluded unclear figures, including one steel measurement with conflicting last digits. Neither reader predictions nor user screenshots entered selection or validation. No human audit was performed.

## Selection and scope

We screened TabRecSet v9 all-line photographs using the source annotations. We sought contiguous sections with at least two numeric columns and four rows, favoring a variety of headings and row labels. Within each folder and heading group we screened candidates in SHA-256 order of `localtable-46:` plus the original filename stem. The final choice was deliberate. We excluded apparent screen captures, handwriting, personal records, receipts, and repeated tables. One crop per photo preserves the original tilt, shadows, and print quality.

| Case | Printed section | Scored numbers |
| --- | --- | ---: |
| 001 | Model dimensions with a three-row header and repeated measurements | 10 |
| 002 | Water report, four complete rows below a clipped edge | 8 |
| 003–004 | English equipment quotation and French price schedule | 30 |
| 005 | University sports results, including the printed ranks and points | 24 |
| 006–007 | Production inputs and atomic masses | 20 |
| 008 | Room prices and occupancy, with the percent sign in the heading | 8 |

Cases 001–004 come from the English folder and 005–008 have Chinese headings. Merged headers use the top-left cell. The score excludes column headings and row labels. These ruled tables test placement with repeated numbers and varied labels. They provide no evidence about negative amounts, explicit percent signs in body cells, or borderless pages.

The [tests](test_photos46.py) verify the lock, identities, numeric row overlap, and printed relationships. No crop matched any of 6,003 prior image hashes. No sequence of target values matched any of 5,492 prior references with explicit header counts through collection 45, including proportional rescalings. Common small-number pairs can recur in unrelated tables. Earlier sets used the same archive.

## Rebuild

Extract the `image/english_all-line` and `image/chinese_all-line` folders from the [TabRecSet v9 ZIP](https://ndownloader.figshare.com/files/40332520) under `dist/TabRecSet (CurveTabSet)/`. Crop rectangles specify x, y, width, and height from the top left. Run from the repository root with Python 3.13 and macOS `sips` 316. The [builder](rebuild.py) checks JPEG and PNG hashes and requires a fresh output directory.

```sh
suite=Tests/PublicFilings/photos46
out=dist/benchmarks/alignment46/datasets/photos-test
python3.13 -IBS "$suite/test_photos46.py"
# Optional, with the earlier local datasets
python3.13 -IBS "$suite/test_photos46.py" --prior-root dist/benchmarks
python3.13 -IBS "$suite/rebuild.py" photos-test --sources 'dist/TabRecSet (CurveTabSet)/image' --work "$out"
(cd "$out" && shasum -a 256 -c LOCK.sha256 && shasum -a 256 LOCK.sha256)
```

Two builds produced identical files. The SHA-256 of `LOCK.sha256` is `c34033d1e8bd96a8f1520d6b3fc6d81fc83c8db62f14a4f8cf51571ddf2cc207`.

[TabRecSet v9](https://doi.org/10.6084/m9.figshare.20647788.v9) by Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu ([2023 paper](https://doi.org/10.1038/s41597-023-01985-8)). We adapted rectangular sections and checked printed values and labels against the photographs. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors’ license](https://github.com/MaxKinny/TabRecSet#license).
