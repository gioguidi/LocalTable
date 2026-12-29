# Public camera photos, collection 36

The [frozen manifest](photos.json) contains **20 previously unused photographs with 184 numeric targets**. We followed the [sampling plan](selection.md) before viewing any LocalTable readings. The source archives also appeared in earlier collections.

| Cases | Layout | Photos | Numeric targets |
| --- | --- | ---: | ---: |
| 001–005 | Two numeric columns | 5 | 20 |
| 006–009 | Wider numeric sections | 4 | 43 |
| 010–012 | Wider sections with percentages or negatives | 3 | 35 |
| 013–016 | Tables with labels | 4 | 70 |
| 017–020 | Two item lists and two receipt summaries | 4 | 16 |

Report the 168 table targets and 16 receipt targets separately. Eleven images contain only two rows and 17 have no complete heading. Case 013 repeats the same value 21 times, so a misplaced figure can still match by chance. Cases 011 and 012 contain all seven negatives, and 010 has the only explicit percentage. These results have limited relevance to complete financial statements. Capture type was judged visually. Pretrained readers may have encountered the archives.

## Selection and scoring

We screened the original all-line paper photographs in [TabRecSet v9](https://github.com/MaxKinny/TabRecSet) using its annotations. Within each group we inspected candidates in hash order. We omitted grids with ambiguous sample identifiers, handwriting in the selected cells, or too little numeric variation to distinguish rows. We kept visible fading, paper texture, skew, and shadows.

- Cases 001–012 use contiguous numeric sections from the Chinese folder. Ignore partial text above the top border. Match the merged `62.5%` in 010 to the top cell of its column
- Cases 013–016 use the English folder. Preserve empty columns and section titles in 013, the trial balance totals on both sides in 014, and the empty enthalpy in 015. In 016 score the page numbers only, excluding the section identifiers and descriptions
- Cases 017–020 use zero-based rows 19, 22, 31, and 48 of the [CORD v2 test file](https://huggingface.co/datasets/naver-clova-ix/cord-v2). We excluded unsupported price formats, including periods used as thousands separators, because the [scorer](../independent.py) would misread their scale. We counted quantities as well as prices in 017 and 018
- The subtotal of 160,000 below the faded excerpt in 017 supports the two line amounts. In 019 the service and tax percentages use the price before the discount. Only the four complete rows starting with the subtotal are scored. The crop in 020 ends before an obscured line

## Reference checks

One agent verified the selected grids visually. Another agent independently confirmed 140 numbers in 13 retained examples (004, 006, 008, 010–015, and 017–020). We did not perform a separate human review. We retained the source transcription of the faint final letter in the second item of 017.

The [offline tests](test_photos36.py) check printed totals, distinct photo identifiers, original image hashes, crop hashes, numeric sequences, and repeated rows. An original-image match rejected a membership schedule already used in collection 25 under another filename and a different crop. We also screened against 4,850 earlier image names and hashes and found no matching or proportionally scaled target sequence in the earlier structured references.

We compared all 178 full orders using the verified test file and the ground-truth columns of five earlier Parquet files. Item names were uppercased, stripped to English letters and digits, and sorted. The highest similarity involving a new order was 0.33333 for item lists and 0.69565 for concatenated names, below cutoffs of 0.50 and 0.84. The optional command below verifies all six full downloads.

## Rebuild locally

Use a fresh output directory and keep source files, generated crops, and the Python environment outside version control. The manifest tests need only Python. To rebuild with Python 3.13 and macOS `sips` 316, extract `english_all-line` and `chinese_all-line` from [TabRecSet v9](https://ndownloader.figshare.com/files/40332520) into `dist/TabRecSet (CurveTabSet)/image/`. Put the [CORD v2 test file](https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/7f0115a4b758a71d6473b8d085751692da2fef98/data/test-00000-of-00001-9c204eb3f4e11791.parquet) in the same folder. Run from the repository root.

```sh
base=dist/benchmarks/accuracy-213
suite=Tests/PublicFilings/photos36
out="$base/datasets/photos-test"
sources='dist/TabRecSet (CurveTabSet)/image'
python3.13 -IBS "$suite/test_photos36.py"
python3.13 -m venv "$base/photo-env"
python="$base/photo-env/bin/python"
"$python" -m pip install pyarrow==27.0.0 numpy==2.5.5
"$python" -IB "$suite/rebuild.py" photos-test --sources "$sources" --work "$out"
(cd "$out" && shasum -a 256 -c LOCK.sha256)
```

The [builder](rebuild.py) reuses the [receipt extractor](../photos27/rebuild.py) and [image checks](../photo_source.py). Crops give x, y, width, and height in pixels from the top left. Other renderer versions can change PNG bytes.

To repeat the full-order comparison, add the five other CORD files from [collection 27](../photos27/README.md#rebuild-offline), [collection 28](../photos28/README.md#rebuild-locally), and [collection 29](../photos29/README.md#rebuild-locally) to the same folder.

```sh
"$python" -IB "$suite/test_photos36.py" --cord "$sources"
```

## Credits and changes

- [TabRecSet](https://doi.org/10.6084/m9.figshare.20647788.v9), Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu (2023). We corrected and normalized cell text, line breaks, symbols, and merged cells. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors' license](https://github.com/MaxKinny/TabRecSet#license)
- [CORD](https://github.com/clovaai/cord), Seunghyun Park, Seung Shin, Bado Lee, Junyeop Lee, Jaeheung Surh, Minjoon Seo, and Hwalsuk Lee (2019). We adapted NAVER CLOVA's [v2 data](https://huggingface.co/datasets/naver-clova-ix/cord-v2) into receipt grids and corrected the transcriptions against the photos. Adapted annotations are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
