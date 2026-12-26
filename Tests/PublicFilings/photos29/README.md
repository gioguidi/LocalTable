# Camera benchmark, collection 29

The [manifest](photos.json) lists 50 crops, each from a different public photograph. All 50 belong to one held-out comparison. Report the two groups separately because the tables contain more numbers per photograph.

| Measure | TabRecSet | CORD v2 | Combined |
| --- | ---: | ---: | ---: |
| Case numbers | 001–030 | 031–050 | 001–050 |
| Photos | 30 | 20 | 50 |
| Numeric targets | 444 | 141 | 585 |
| Negative targets | 14 | 3 | 17 |
| Percentage targets | 32 | 0 | 32 |

## What the sample covers

We selected new examples from two public archives using their annotations and the visible print. We inspected the final crops against the reference grids and locked the inputs before reader evaluation. We did not run OCR during selection, enhance the photos, or generate examples.

- TabRecSet contributes 11 tables from its English folder and 19 numeric excerpts from its Chinese folder. Examples include quarterly shares, public spending, a budget with subtotals, retail prices, rates, and printed exercises. The latter folder tests numeric grids, with no claim about Chinese text recognition
- CORD contributes ten item lists and ten summaries from Indonesian receipts. They come from a previously unused training file. LocalTable held them out from tuning, though pretrained models could have seen these public images
- Each input is a rectangular crop. We kept visible shadows, faded printing, perspective, and redactions. We screened out apparent screen captures, private records, and handwritten answers. Judging the capture method from the photo can be imperfect

This is a small, deliberately selected sample of legible tables. Four crops have just two rows and 37 have no header. The [scorer](../independent.py) excludes header rows and leading label columns from the numeric counts. Only seven images contain negative targets, and five contain percentages. Results do not estimate accuracy for entire documents or the average Excel user's workload. Once these results inform changes, use fresh data for the next independent comparison.

## Reference checks

Printed figures take priority over recomputed values. In `photo29-003`, the first quarter's free float differs from the subtraction by 1,000. In `photo29-026`, the category amounts sum to 44,295 but the printed total is 44,395. In `photo29-046`, subtotal and tax sum to 83,496 while the receipt shows 83,497. The [tests](test_photos29.py) preserve those differences and verify selected totals, products, percentages, and signed adjustments.

The offline tests compare 1,120 previous photo and textbook grids. They reject repeated source filenames, parent identifiers, source and crop hashes, and numeric sequences. They also reject excerpts sharing at least two rows and at least 65% of the smaller set of distinct numeric rows. This last check uses rows with at least two numbers. The tests compare crop hashes with the newer locator-only textbook manifests and compare image and grid hashes with prior filing and scan manifests. During selection, we also checked the reconstructed grids from [textbooks28](../textbooks28/) and [textbooks29](../textbooks29/).

We checked rightmost amounts separately from quantities. To catch a second photo of the same receipt, we also compared the complete annotated orders, even for cropped totals. Across collections 27–29 all 140 lists of item names are distinct after sorting, uppercasing, and stripping nonalphanumeric characters. We excluded new examples with a `SequenceMatcher` ratio of 0.80 or higher on lists, or 0.84 or higher on concatenated names. The selection check used the full new file and the ground-truth columns of the five older files. The optional command below verifies all six full downloads. Vendors and templates can recur, and transcription differences may hide some overlap.

## Rebuild locally

Keep source downloads, the Python environment, and rendered images outside version control.

1. Extract `english_all-line` and `chinese_all-line` from [TabRecSet v9](https://ndownloader.figshare.com/files/40332520) into `dist/TabRecSet (CurveTabSet)/image/`
2. Place the [fourth CORD training file](https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/7f0115a4b758a71d6473b8d085751692da2fef98/data/train-00003-of-00004-2d0cd200555ed7fd.parquet) in the same folder
3. Use Python 3.13 and macOS `sips` 316. The manifest tests use the standard library. The rebuild needs PyArrow for receipt extraction

From the repository root, use a fresh output directory.

```sh
base=dist/benchmarks/accuracy-28
suite=Tests/PublicFilings/photos29
sources='dist/TabRecSet (CurveTabSet)/image'
python3.13 -IBS "$suite/test_photos29.py"
python3.13 -m venv "$base/photo-env"
python="$base/photo-env/bin/python"
"$python" -m pip install pyarrow==27.0.0 numpy==2.5.5
"$python" -IB "$suite/rebuild.py" photos-test \
  --sources "$sources" --work "$base/datasets/photos-test"
(cd "$base/datasets/photos-test" && shasum -a 256 -c LOCK.sha256)
```

The [builder](rebuild.py) reuses the [receipt extractor](../photos27/rebuild.py) and [image checks](../photo_source.py). It checks the Parquet hash before reading the specified zero-based rows, then verifies each original, cropped PNG, and final lock. Crops give x, y, width, and height in pixels from the top left. Renderer versions can change the PNG bytes.

To repeat the full-order comparison, add the five earlier CORD files from [collection 27](../photos27/README.md#rebuild-offline) and [collection 28](../photos28/README.md#rebuild-locally) to the same folder.

```sh
"$python" -IB "$suite/test_photos29.py" --cord "$sources"
```

## Credits and changes

- [TabRecSet](https://doi.org/10.6084/m9.figshare.20647788.v9), Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu (2023). We corrected and normalized cell text, line breaks, symbols, and merged cells. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors' license](https://github.com/MaxKinny/TabRecSet#license)
- [CORD](https://github.com/clovaai/cord), Seunghyun Park, Seung Shin, Bado Lee, Junyeop Lee, Jaeheung Surh, Minjoon Seo, and Hwalsuk Lee (2019). We adapted NAVER CLOVA's [v2 data](https://huggingface.co/datasets/naver-clova-ix/cord-v2) into receipt grids and corrected the transcriptions against the photos. Adapted annotations are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
