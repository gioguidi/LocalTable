# Ruled table photos, collection 30

This follow-up asks how well the reader handles visible grid lines in a photograph of a printed table. The [manifest](photos.json) pins 30 new TabRecSet crops and 475 numeric targets. All 30 belong to a single held-out comparison. Report this result separately from [collection 29](../photos29/), which sampled a different mix and included receipts.

## What we selected

We screened the archive's document annotations for ruled tables, excluded prior sources, and looked for readable rectangular regions with several numeric columns. We prioritized business examples and varying number formats. Final selection required at least three data rows containing numbers, two columns with at least two numbers each, and six numeric targets. We inspected the photographs for visible rules and printed values, excluding apparent screen captures, personal records, and handwritten answers. We used no LocalTable output or OCR to select cases or set the reference values.

- Three tables have English labels, including a trial balance. The other 27 are numeric regions of tables in the Chinese folder. These crops exercise numeric extraction and cannot measure recognition of Chinese labels
- Twenty-two crops have no header. The [scorer](../independent.py) excludes eight header rows and the leading label columns, including the year and day indices in `photo30-015` and `photo30-025`
- The crops retain shadows, skew, sparse sections, merged cells, and occasional marks or fragments at the edges. We kept both identical printed rows in `photo30-022` and the two empty separator rows in the numeric part of `photo30-008`
- Four tables contain one negative each. Three contain percentages, with 21 percentage targets altogether

This is a deliberately selected sample from one public archive. Cropping often removes context and simplifies the layout. The results cannot estimate whole-page performance, unruled tables, receipts, or a typical user's document mix. Distinct photos can share templates, and pretrained models may have seen public images. Use fresh cases for independent testing if these results inform later changes.

## How we checked the references

We compared the archive annotations with the print in each photograph and inspected the final crops. A second agent read the cropped images without seeing the references. After removing thousands separators, 509 of 510 numeric entries agreed in reading order, including numeric headers and labels. We checked the positions of blank cells separately against the photographs. The one ambiguous figure in `photo30-008` is 8,950. The enlarged photo, archive annotation, sum of 576 and 8,374, and [original April 2013 retail report](https://www.stats.gov.cn/english/PressRelease/201305/t20130514_72296.html) agree. This was a reference check before evaluation.

The [offline tests](test_photos30.py) verify selected totals, rounded products and rates, and the final lock. They compare 1,170 earlier photo and textbook grids, reject repeated filenames, parent identifiers, source and crop hashes, and numeric sequences, and check for similar excerpts. They reject excerpts sharing at least two rows and at least 65% of the smaller set of distinct numeric rows. Only rows with two or more numbers count toward this check. We also screened the reconstructed grids of [textbooks28](../textbooks28/) and [textbooks29](../textbooks29/) during selection. Offline comparisons use image hashes for the newer textbook manifests, and image and grid hashes for filings and scans.

## Rebuild locally

Extract the `english_all-line` and `chinese_all-line` folders from [TabRecSet v9](https://ndownloader.figshare.com/files/40332520) into `dist/TabRecSet (CurveTabSet)/image/`. Keep the photographs and generated files outside version control. From the repository root, use a fresh output directory and Python 3.13 with macOS `sips` 316. No additional Python packages are needed.

```sh
suite=Tests/PublicFilings/photos30
out=dist/benchmarks/accuracy-28/replication/photos-test
sources='dist/TabRecSet (CurveTabSet)/image'
python3.13 -IBS "$suite/test_photos30.py"
python3.13 -IBS "$suite/rebuild.py" photos-test --sources "$sources" --work "$out"
(cd "$out" && shasum -a 256 -c LOCK.sha256)
```

The [builder](rebuild.py) uses the [shared image checks](../photo_source.py) to verify each original JPEG, cropped PNG, and final lock. Each crop gives x, y, width, and height in pixels from the top left. Other renderer versions can change the PNG bytes.

## Credits and changes

[TabRecSet](https://doi.org/10.6084/m9.figshare.20647788.v9), Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu (2023). We corrected and normalized cell text, line breaks, symbols, and merged cells. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors' license](https://github.com/MaxKinny/TabRecSet#license).
