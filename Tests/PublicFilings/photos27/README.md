# Public camera photos for 2.7

The [manifest](photos.json) pins 140 new crops and 1,820 numeric targets. Half the photos are Indonesian receipts from CORD, a new collection for LocalTable. The other half come from TabRecSet. **Report each collection separately.** Receipts contain fewer numbers per crop and have different layouts from ruled tables. Compare readers on these same images before drawing conclusions about accuracy.

| Reference data | Development | Held-out test |
| --- | ---: | ---: |
| TabRecSet | 20 tables, 369 numbers | 50 tables, 934 numbers |
| CORD | 20 receipts, 121 numbers | 50 receipts, 396 numbers |
| Combined | 40 crops, 490 numbers | 100 crops, 1,330 numbers |
| Negative targets | 10 across 4 crops | 21 across 10 crops |
| Percentage targets | 21 across 2 crops | 25 across 5 crops |

## How we selected and checked the crops

We used public annotations and visually checked the printed figures and row boundaries. We froze references and image hashes before running the reader. Use development data for tuning. Once test results inform changes, use fresh data for the next independent comparison.

- **TabRecSet** contributes financial statements, invoices, prices, statistics, and technical exercises. We used 31 crops from the English folder and 39 numeric grids from the Chinese folder. These grids do not test Chinese text recognition. We screened out apparent displays, screenshots, personal records, and handwritten answers. Identifying printed paper from a photo is a visual judgment. We sorted the approved photos by SHA-256 of the UTF-8 string `localtable-27:` followed by the filename stem. The first two in each group of seven went to development
- **CORD** contributes one contiguous grid per selected receipt. Development uses 11 item lists and 9 summaries from the validation file. Test uses 30 item lists and 20 summaries from separate files (21 from the original test set and 29 from the first training file). These are held out from LocalTable tuning. The public dataset may be familiar to pretrained models. We selected grids with readable quantities and prices compatible with the [scorer](../independent.py). Crops retain shadows, skew, faded print, and occasional source redactions
- **Overlap checks** cover the new images, 750 earlier photo and textbook cases, and [80 new textbook cases](../textbooks27/). The [tests](test_photos27.py) reject repeated images, photo IDs, numeric sequences, and excerpts sharing at least two rows and 65% of the smaller set of distinct numeric rows. This last check only considers rows with two or more numbers. The tests also compare crop hashes with the filing and scan manifests. Different photos may share a merchant, publisher, or template
- **Scope** is legible table crops. Nine have just two rows and 105 have no header. The sample cannot estimate whole-page performance or represent a typical user's document mix. Headers and leading label columns are excluded from numeric counts. Indian grouping such as `2,49,032` remains text under the US numeric convention. We kept reported rounding differences, e.g., `photo27-110` prints a subtotal of 29,090, tax of 2,909, and total of 32,000

## Rebuild offline

Download the sources once. Keep the originals, crops, and benchmark environment outside version control.

1. Extract the `english_all-line` and `chinese_all-line` directories from the [TabRecSet v9 archive](https://ndownloader.figshare.com/files/40332520) into `dist/TabRecSet (CurveTabSet)/image/`
2. Place the [validation](https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/7f0115a4b758a71d6473b8d085751692da2fef98/data/validation-00000-of-00001-cc3c5779fe22e8ca.parquet), [test](https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/7f0115a4b758a71d6473b8d085751692da2fef98/data/test-00000-of-00001-9c204eb3f4e11791.parquet), and [first training](https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/7f0115a4b758a71d6473b8d085751692da2fef98/data/train-00000-of-00004-b4aaeceff1d90ecb.parquet) Parquet files directly inside the same `image/` directory, alongside the two folders
3. Use Python 3.13 and macOS `sips` 316. Only the benchmark rebuild needs PyArrow. The manifest tests require just Python. Install the optional dependencies once, then run offline from the repository root

```sh
base=dist/benchmarks/2.7.0
suite=Tests/PublicFilings/photos27
python3.13 -IBS "$suite/test_photos27.py"
python3.13 -m venv "$base/photo-env"
python="$base/photo-env/bin/python"
"$python" -m pip install pyarrow==27.0.0 numpy==2.5.5

for group in photos-dev photos-test; do
  "$python" -IB "$suite/rebuild.py" "$group" \
    --sources 'dist/TabRecSet (CurveTabSet)/image' --work "$base/datasets/$group" || exit 1
  (cd "$base/datasets/$group" && shasum -a 256 -c LOCK.sha256) || exit 1
done
```

The [builder](rebuild.py) checks the Parquet hashes before extracting images by zero-based row into temporary storage. The [shared builder](../photo_source.py) verifies the original images, rendered PNGs, and locks. Each crop gives x, y, width, and height in pixels from the upper left. Use fresh output directories. Other renderer versions may produce different bytes.

## Credits and changes

- [TabRecSet](https://doi.org/10.6084/m9.figshare.20647788.v9), Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu (2023). We corrected and normalized cell text, line breaks, symbols, and merged cells. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors' license](https://github.com/MaxKinny/TabRecSet#license)
- [CORD](https://github.com/clovaai/cord), Seunghyun Park, Seung Shin, Bado Lee, Junyeop Lee, Jaeheung Surh, Minjoon Seo, and Hwalsuk Lee (2019). We adapted NAVER CLOVA's [v2 data](https://huggingface.co/datasets/naver-clova-ix/cord-v2) into receipt grids and corrected the transcriptions against the photos. Adapted annotations are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
