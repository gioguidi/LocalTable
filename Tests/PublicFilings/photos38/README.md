# Public camera photos, collection 38

The [frozen manifest](photos.json) contains **20 previously unused documents and 222 numeric targets**. Two agents independently read the photos and agreed on all 222 values. No separate human review took place. We used the [sampling plan](selection.md) to choose inputs without inspecting LocalTable readings.

| Cases | Layout | Photos | Numeric targets |
| --- | --- | ---: | ---: |
| 001–005 | Two numeric columns | 5 | 20 |
| 006–009 | Wider numeric sections | 4 | 52 |
| 010–012 | Wider sections with negatives or percentages | 3 | 52 |
| 013–016 | Tables with labels | 4 | 80 |
| 017–020 | Two item lists and two receipt summaries | 4 | 18 |

Report the 204 table targets and 18 receipt targets separately. Eleven crops contain only two rows. All eleven negatives come from 010 and 012. All nine scored percentages come from 011. Repeated figures can hide placement mistakes. This deliberately mixed sample gives limited evidence about complete statements or other cameras. Earlier collections used these public archives, which pretrained models may also have seen.

## What the crops show

We screened [TabRecSet v9](https://github.com/MaxKinny/TabRecSet) annotations for numeric sections, varied amounts, and previous documents. We reviewed candidates in hash order by group. We excluded apparent screen captures, handwriting in place of printed values, sensitive records, and ambiguous figures. Capture type was judged visually. The selected crops preserve the original blur, shadows, skew, and paper texture.

- Cases 001–012 are numeric excerpts from the Chinese folder. In 007 both hours and distance are data. In 009 the month numbers are headers above temperature and rainfall. In 011 we count the measured concentration levels, including the percentages. The photo shows 0.6 in the last row, third column, correcting an archive annotation of 6.6
- Cases 013–016 come from the English folder. In 013 only the final column of the print catalog is scored. No currency is specified. Case 014 is a trial balance dated December 31, 2018 on the original sheet. The crop starts at Cash and ends below the total of 807,800 on each side. In 015 the delivery schedule uses kilograms and euros. The boundary labels `<5` and `400+` stay as text. Only page numbers count in 016
- Cases 017–020 use zero-based rows 82, 93, 95, and 96 of the [CORD v2 test file](https://huggingface.co/datasets/naver-clova-ix/cord-v2). We excluded unsupported price formats, multiline items, and obscured figures. In source row 95 the skew would include part of the total in an item crop, so we took its separate summary. In 017 quantity labels like 2x remain text and we score unit prices and line amounts. In 018 the item count sits left of the three amounts. In 019 the tax rate belongs to the label. In 020 a modifier has a printed zero price

## Reference checks

The [offline tests](test_photos38.py) verify original image identifiers and hashes, repeated grids and rows, and arithmetic relationships. One candidate with a different filename repeated the numeric grid from photo24-06 and was dropped. We screened the selected crops against 5,090 earlier image names and hashes and 5,049 earlier reference grids. No normalized grid matched. Among grids with explicit header and label counts, no numeric sequence matched exactly or after proportional scaling.

We compared all 186 orders using the verified test file and the ground-truth columns of five earlier Parquet files. The [comparison](../photos28/test_photos28.py) sorts item names after uppercasing and retaining only English letters and digits. Maximum similarity involving a new order was 0.28571 for lists and 0.53846 for concatenated names, below cutoffs of 0.50 and 0.84. The optional command below verifies all six full downloads.

## Rebuild locally

Use a fresh output directory and keep source files, generated crops, and the Python environment outside version control. The manifest tests need only Python. To rebuild with Python 3.13 and macOS `sips` 316, extract `english_all-line` and `chinese_all-line` from [TabRecSet v9](https://ndownloader.figshare.com/files/40332520) into `dist/TabRecSet (CurveTabSet)/image/`. Put the [CORD v2 test file](https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/7f0115a4b758a71d6473b8d085751692da2fef98/data/test-00000-of-00001-9c204eb3f4e11791.parquet) in the same folder. Run from the repository root.

```sh
base=dist/benchmarks/accuracy-215
suite=Tests/PublicFilings/photos38
out="$base/datasets/photos-test"
sources='dist/TabRecSet (CurveTabSet)/image'
python3.13 -IBS "$suite/test_photos38.py"
python3.13 -m venv "$base/photo-env"
python="$base/photo-env/bin/python"
"$python" -m pip install pyarrow==27.0.0 numpy==2.5.5
"$python" -IB "$suite/rebuild.py" photos-test --sources "$sources" --work "$out"
(cd "$out" && shasum -a 256 -c LOCK.sha256)
```

The [builder](rebuild.py) reuses the [receipt extractor](../photos27/rebuild.py) and [image checks](../photo_source.py). Crops give x, y, width, and height in pixels from the top left. Other renderer versions can change PNG bytes.

To repeat the full-order comparison, add the five other CORD files from [collection 27](../photos27/README.md#rebuild-offline), [collection 28](../photos28/README.md#rebuild-locally), and [collection 29](../photos29/README.md#rebuild-locally) to the same folder.

```sh
"$python" -IB "$suite/test_photos38.py" --cord "$sources"
```

## Credits and changes

- [TabRecSet](https://doi.org/10.6084/m9.figshare.20647788.v9), Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu (2023). We corrected and normalized cell text, line breaks, symbols, and merged cells. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors' license](https://github.com/MaxKinny/TabRecSet#license)
- [CORD](https://github.com/clovaai/cord), Seunghyun Park, Seung Shin, Bado Lee, Junyeop Lee, Jaeheung Surh, Minjoon Seo, and Hwalsuk Lee (2019). We adapted NAVER CLOVA's [v2 data](https://huggingface.co/datasets/naver-clova-ix/cord-v2) into receipt grids and corrected the transcriptions against the photos. Adapted annotations are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
