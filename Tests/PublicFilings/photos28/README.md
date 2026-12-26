# Camera benchmark, collection 28

The [manifest](photos.json) lists 150 new crops and 1,854 numeric targets for one held-out comparison. There is no development split. Report table and receipt results separately. The two sources have different layouts, print quality, and numbers of cells per image.

| Measure | TabRecSet | CORD v2 | Combined |
| --- | ---: | ---: | ---: |
| Case numbers | 001–100 | 101–150 | 001–150 |
| Photos | 100 | 50 | 150 |
| Numeric targets | 1,454 | 400 | 1,854 |
| Negative targets | 43 | 5 | 48 |
| Percentage targets | 64 | 2 | 66 |

## Selection and limits

We selected legible printed tables and receipt sections from public image annotations, checked the figures against the photos, and locked the references and crop hashes before reader evaluation. We retained perspective, shadows, bleed-through, faded print, and source redactions. We used one rectangular crop per selected photo, with no synthetic degradation or enhancement.

- TabRecSet contributes 30 tables from its English folder and 70 numeric regions from its Chinese folder. Examples include fees, financial statements, statistics, and technical exercises. The latter regions do not measure Chinese text recognition. We screened out apparent screen captures, personal records, and handwritten answers. Identifying printed paper from a photo requires judgment
- CORD contributes 30 item lists and 20 summaries from Indonesian receipts. We used 25 images apiece from two previously unused training files. They are held out from LocalTable tuning. Pretrained models may have encountered the public images
- The sample favors legible numeric grids compatible with the [scorer](../independent.py). Headers and leading label columns do not count as numeric targets. Fourteen crops have only two rows and 111 have no header. The benchmark cannot estimate accuracy for entire pages or a typical user's document mix
- Printed arithmetic takes precedence over recomputation. For example, `photo28-036` has percentages totaling 99.99%, and `photo28-104` shows two items at 20,455 with a line total of 40,909. The [checks](test_photos28.py) preserve these differences and also verify selected totals, quantities, percentages, and signs

## Independence checks

The tests compare against 970 earlier photo and textbook cases. They reject reused photo IDs, original image hashes, crop hashes, numeric sequences, and excerpts sharing at least two rows and 65% of the smaller set of distinct numeric rows. The last check considers rows with at least two numbers. They also compare image and grid hashes with the filing and scan manifests, and image hashes with [the new textbook collection](../textbooks28/).

We also checked the rightmost amounts independently of the quantities. A new image can show another part of an earlier receipt. We excluded apparent repeat transactions by comparing the full annotated orders, including items outside the crop. All 120 selected CORD receipts across [collection 27](../photos27/) and this one have distinct lists of item names after sorting, uppercasing, and removing nonalphanumeric characters. This check can miss transcription differences. Templates and publishers can recur, e.g., `photo28-099` and `photo26-002` are separate daily reports on the same form.

Once these results inform changes, use fresh data for the next independent comparison.

## Rebuild locally

Download the sources once. Keep the archives, extracted images, and benchmark environment out of version control.

1. Extract the `english_all-line` and `chinese_all-line` folders from [TabRecSet v9](https://ndownloader.figshare.com/files/40332520) into `dist/TabRecSet (CurveTabSet)/image/`
2. Place the [second](https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/7f0115a4b758a71d6473b8d085751692da2fef98/data/train-00001-of-00004-7dbbe248962764c5.parquet) and [third](https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/7f0115a4b758a71d6473b8d085751692da2fef98/data/train-00002-of-00004-688fe1305a55e5cc.parquet) CORD training files alongside those folders
3. Use Python 3.13 and macOS `sips` 316. Install PyArrow in a benchmark environment for receipt extraction. The manifest tests use just the Python standard library

Run from the repository root with a fresh output directory.

```sh
base=dist/benchmarks/accuracy-27
suite=Tests/PublicFilings/photos28
sources='dist/TabRecSet (CurveTabSet)/image'
python3.13 -IBS "$suite/test_photos28.py"
python3.13 -m venv "$base/photo-env"
python="$base/photo-env/bin/python"
"$python" -m pip install pyarrow==27.0.0 numpy==2.5.5
"$python" -IB "$suite/rebuild.py" photos-test \
  --sources "$sources" --work "$base/datasets/photos-test"
(cd "$base/datasets/photos-test" && shasum -a 256 -c LOCK.sha256)
```

The [builder](rebuild.py) uses the [existing receipt extractor](../photos27/rebuild.py) and [image checks](../photo_source.py). It verifies the Parquet files before extracting images by zero-based row. It checks hashes for the originals, cropped PNGs, and final lock. Each crop gives x, y, width, and height in pixels from the top left. Renderer versions can change the PNG bytes.

To repeat the full-order comparison, also place the three [collection 27 CORD files](../photos27/README.md#rebuild-offline) in the same source folder. The optional check verifies each of the five archive hashes before reading its annotations.

```sh
"$python" -IB "$suite/test_photos28.py" --cord "$sources"
```

## Credits and changes

- [TabRecSet](https://doi.org/10.6084/m9.figshare.20647788.v9), Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu (2023). We corrected and normalized cell text, line breaks, symbols, and merged cells. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors' license](https://github.com/MaxKinny/TabRecSet#license)
- [CORD](https://github.com/clovaai/cord), Seunghyun Park, Seung Shin, Bado Lee, Junyeop Lee, Jaeheung Surh, Minjoon Seo, and Hwalsuk Lee (2019). We adapted NAVER CLOVA's [v2 data](https://huggingface.co/datasets/naver-clova-ix/cord-v2) into receipt grids and corrected the transcriptions against the photos. Adapted annotations are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
