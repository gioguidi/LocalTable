# Public camera photos, collection 37

The [frozen manifest](photos.json) contains **20 previously unused documents and 222 numeric targets**. Two agents independently read all 222 values from the photos and agreed on the printed figures. No separate human review took place. We used the [sampling plan](selection.md) to select the inputs before consulting any LocalTable readings.

| Cases | Layout | Photos | Numeric targets |
| --- | --- | ---: | ---: |
| 001–005 | Two numeric columns | 5 | 20 |
| 006–009 | Wider numeric sections | 4 | 33 |
| 010–012 | Wider sections with negatives or percentages | 3 | 71 |
| 013–016 | Tables with labels | 4 | 81 |
| 017–020 | Two item lists and two receipt summaries | 4 | 17 |

Report the 205 table targets and 17 receipt targets separately. Eleven crops have only two rows. Cases 010 and 014 contain a third of all targets and repeat many values, which can hide placement mistakes. Six of eight negatives are in 012. All five explicit percentages are in 011. This small, deliberately mixed sample cannot establish accuracy on complete statements or other cameras. Earlier collections used these same public archives, which pretrained models may also have seen.

## What the crops show

We inspected candidates in hash order within each [TabRecSet v9](https://github.com/MaxKinny/TabRecSet) group after filtering the public annotations for usable numeric sections, distinct values, and previous documents. We excluded apparent screen captures, handwriting in selected cells, sensitive material, and ambiguous figures. Capture type was judged visually. The crops retain shadows, skew, blur, and paper texture.

- Cases 001–012 use numeric excerpts from the Chinese folder. Both rows of 006 are data. In 007 the middle reading in the second row is blank. In 008 and 012 we excluded the numbered axes or sample headings. Case 010 preserves spaces within thousands. In 011 the rates match the changes rounded to two decimal places
- Cases 013–016 use the English folder. The uniform form in 013 prints the final price as 01.00 and leaves the size, quantity, and total columns blank. The admissions table in 014 includes CLOSED entries and percent signs in headings only. We preserved the printed numbers without converting them to fractions. The two score columns of 015 refer to 2014-15 and 2015-16. In 016 only page numbers count. We treat chapter identifiers as labels
- Cases 017–020 use zero-based rows 23, 36, 49, and 58 of the [CORD v2 test file](https://huggingface.co/datasets/naver-clova-ix/cord-v2). The first two include quantities and prices, including a zero-price modifier in 018. In both summaries cash paid minus the total equals change. We skipped prices using periods for thousands, which the [scorer](../independent.py) would misinterpret

## Reference checks

The [offline tests](test_photos37.py) check source identifiers and hashes, repeated grids and rows, and arithmetic relationships. We also screened against 4,970 earlier image names and hashes and 4,929 earlier reference grids. No normalized grid matched. Among grids with explicit header and label counts, no numeric sequence matched exactly or after proportional scaling.

We compared all 182 orders using the verified test file and the ground-truth columns of five earlier Parquet files. The [comparison](../photos28/test_photos28.py) sorts item names after uppercasing and retaining only English letters and digits. Maximum similarity involving a new order was 0.40 for lists and 0.53571 for concatenated names, below cutoffs of 0.50 and 0.84. The optional command below verifies all six full downloads.

## Rebuild locally

Use a fresh output directory and keep source files, generated crops, and the Python environment outside version control. The manifest tests need only Python. To rebuild with Python 3.13 and macOS `sips` 316, extract `english_all-line` and `chinese_all-line` from [TabRecSet v9](https://ndownloader.figshare.com/files/40332520) into `dist/TabRecSet (CurveTabSet)/image/`. Put the [CORD v2 test file](https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/7f0115a4b758a71d6473b8d085751692da2fef98/data/test-00000-of-00001-9c204eb3f4e11791.parquet) in the same folder. Run from the repository root.

```sh
base=dist/benchmarks/accuracy-214
suite=Tests/PublicFilings/photos37
out="$base/datasets/photos-test"
sources='dist/TabRecSet (CurveTabSet)/image'
python3.13 -IBS "$suite/test_photos37.py"
python3.13 -m venv "$base/photo-env"
python="$base/photo-env/bin/python"
"$python" -m pip install pyarrow==27.0.0 numpy==2.5.5
"$python" -IB "$suite/rebuild.py" photos-test --sources "$sources" --work "$out"
(cd "$out" && shasum -a 256 -c LOCK.sha256)
```

The [builder](rebuild.py) reuses the [receipt extractor](../photos27/rebuild.py) and [image checks](../photo_source.py). Crops give x, y, width, and height in pixels from the top left. Other renderer versions can change PNG bytes.

To repeat the full-order comparison, add the five other CORD files from [collection 27](../photos27/README.md#rebuild-offline), [collection 28](../photos28/README.md#rebuild-locally), and [collection 29](../photos29/README.md#rebuild-locally) to the same folder.

```sh
"$python" -IB "$suite/test_photos37.py" --cord "$sources"
```

## Credits and changes

- [TabRecSet](https://doi.org/10.6084/m9.figshare.20647788.v9), Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu (2023). We corrected and normalized cell text, line breaks, symbols, and merged cells. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors' license](https://github.com/MaxKinny/TabRecSet#license)
- [CORD](https://github.com/clovaai/cord), Seunghyun Park, Seung Shin, Bado Lee, Junyeop Lee, Jaeheung Surh, Minjoon Seo, and Hwalsuk Lee (2019). We adapted NAVER CLOVA's [v2 data](https://huggingface.co/datasets/naver-clova-ix/cord-v2) into receipt grids and corrected the transcriptions against the photos. Adapted annotations are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
