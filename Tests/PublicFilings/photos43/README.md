# Public camera photos, collection 43

The [manifest](photos.json) contains **20 previously unused documents with 239 numeric targets**. It tests short excerpts from ruled paper tables. Two agents checked the printed figures visually. The second read the crops without seeing the references. Both readings agreed on all 239 numbers. There was no independent human review.

| Cases | Content | Photos | Numeric targets |
| --- | --- | ---: | ---: |
| 001–010 | Quantities, frequencies, prices, and a sparse exercise | 10 | 98 |
| 011–017 | Negative values or explicit percentages | 7 | 62 |
| 018–020 | Retail prices, production costs, and output with English headers | 3 | 79 |

Report document counts alongside cell counts. Two photos (018 and 019) contribute 65 values and contain repeated amounts that can mask placement errors. Eleven crops have only two scored rows. Five photos account for all 12 negatives and two for all six percentages. This sample offers little evidence about unruled tables, receipts, or whole financial statements. Earlier collections used this archive, and pretrained readers may have seen the images.

## Selection and scoring

We followed the [selection plan](selection.md) before running any reader. We screened the source grid annotations and inspected images in hash order within each group. The first 17 cases use numeric regions from the Chinese folder. The last three use the English folder. We chose the original all-line images, excluding generated border variants, apparent screen captures, private records, and unreadable values. We judged paper capture visually. The rectangular crops preserve blur, shadows, paper texture, and perspective.

- Skip the numeric column headings in 002, 004, 005, and 009. Preserve the sparse rows of 006, placing the printed 6 in the last row at the left edge of the three-column merge per the source annotation
- In 007 the faint mark below 28 does not change the unit price. Both readings and the annotation agree, and the printed revenue of 504 corresponds to 18 books
- Keep the plus signs in 011 and the ellipses in 015. Use the x and y labels in 015 to identify rows. Ignore text fragments outside the grid
- In 018 exclude the serial and product labels. Keep the different final prices on the first two lines despite identical preceding amounts
- In 019 retain only the printed columns from fixed cost through average total cost. Ignore handwritten marks beside the totals. A dashed cell indicates missing average cost at zero output. In 020 the crop ends before the blank answer columns

The [tests](test_photos43.py) check original identifiers and hashes, grid dimensions, row overlap, and arithmetic. The optional archive check found no matching crop hashes among 5,447 earlier images and no identical or proportionally scaled target sequences among 4,936 earlier references with header counts. These checks cover earlier datasets through collection 42.

## Rebuild locally

From the repository root, run the tests with Python 3.13. No extra packages are needed.

```sh
suite=Tests/PublicFilings/photos43
python3.13 -IBS "$suite/test_photos43.py"
# Optional, with the archived local datasets through collection 42
python3.13 -IBS "$suite/test_photos43.py" --prior-root dist/benchmarks
```

For the offline [builder](rebuild.py), extract the `image/chinese_all-line` and `image/english_all-line` folders from the [TabRecSet v9 ZIP](https://ndownloader.figshare.com/files/40332520) under `dist/TabRecSet (CurveTabSet)/`. Use a fresh output directory. We used macOS `sips` 316. Other versions may produce different PNG bytes.

```sh
sources='dist/TabRecSet (CurveTabSet)/image'
out=dist/benchmarks/selection43/datasets/photos-test
python3.13 -IBS "$suite/rebuild.py" photos-test --sources "$sources" --work "$out"
(cd "$out" && shasum -a 256 -c LOCK.sha256)
```

The [shared builder](../photo_source.py) verifies the image hashes before cropping. Each crop gives x, y, width, and height in pixels measured from the top left. The final SHA-256 of `LOCK.sha256` is `67542847bc9a75ca51dae518fa907dd63fdb74a3ae82db491460a0d84071d3a3`. Both local rebuilds matched. Keep the original photos and generated files outside version control.

## Credit and changes

[TabRecSet v9](https://doi.org/10.6084/m9.figshare.20647788.v9), Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu ([2023 paper](https://doi.org/10.1038/s41597-023-01985-8)). We selected rectangular excerpts, corrected cell text against the photos, normalized line breaks and symbols, and represented merged content in its top-left cell. The adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors’ license](https://github.com/MaxKinny/TabRecSet#license).
