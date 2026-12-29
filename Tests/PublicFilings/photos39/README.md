# Public camera photos, collection 39

The [frozen manifest](photos.json) contains **20 previously unused documents and 160 numeric targets**. Two agents independently read all 160 values from the photos and agreed on the printed figures. No separate human review took place. We used the [sampling plan](selection.md) to select inputs without inspecting LocalTable readings.

| Cases | Layout | Photos | Numeric targets |
| --- | --- | ---: | ---: |
| 001–005 | Two numeric columns | 5 | 22 |
| 006–009 | Wider numeric sections | 4 | 28 |
| 010–012 | Wider sections with negatives | 3 | 32 |
| 013–016 | Tables with labels | 4 | 60 |
| 017–020 | Two receipt summaries and two item lists | 4 | 18 |

Report the **142 table values** and **18 receipt values** separately. Ten photos contain only two rows. All ten negative entries come from three photos. No percentage is scored. Repeated amounts can hide placement errors, particularly in 013 and 018. The receipts share some layouts with prior collections. These results have limited relevance to complete financial statements, unfamiliar templates, and other cameras. Pretrained models may have encountered the public archives.

## Selection and scoring

We screened [TabRecSet v9](https://github.com/MaxKinny/TabRecSet) annotations for numeric sections, varied amounts, and previous documents. We reviewed candidates in hash order by group. We excluded apparent screen captures, handwriting in place of printed values, sensitive records, and ambiguous figures. Capture type was judged visually. The crops retain the original blur, shadows, skew, and paper texture.

- Cases 001–012 use numeric excerpts from the Chinese folder. In the blurred electricity table 002 both readers saw 6.4 where the source annotation says 4.4. The second row is especially soft. Both readers and the annotation agree on 16 and 8.8. The quantities and charges are consistent with the peak and off-peak shares in the original exercise
- In 003 we preserved both plus signs. In 008 the month numbers are headers. In 011 the first row gives measured differences from standard mass in grams, with −5 printed between +4 and +10. We kept that order. The counts in the second row sum to 40. In 012 the crop ends above a handwritten answer
- Cases 013–016 use the English folder. In 013 we score the pay grade and monthly salary in a public job listing. We exclude the serial and position identifiers. In 014 we retain the printed label “Trail” and the empty answer columns. In 015 we score eight fares in kip, stopping before a cell with two different fares. In 016 the printed 25% tolerance is part of the inductance heading
- Cases 017–020 use zero-based rows 2, 3, 25, and 36 in the [CORD v2 validation file](https://huggingface.co/datasets/naver-clova-ix/cord-v2). The remaining test-file candidates did not provide four suitable single-section crops. We excluded unsupported price formats, multiline entries, overlapping lines, obscured prices, and repeated numeric rows
- The summaries in 017 and 018 end before an obscured line. In 017 the printed total of 20,000 exceeds the sum of the printed subtotal (18,181) and tax (1,818) by one. The reference keeps all three. In 019 the first five complete lines end before a stamp crosses the text. The quantity marker 1Prs is a label. In 020 we score the leading quantity, the price, and three zero-price toppings despite the faded print

## Reference checks

The [offline tests](test_photos39.py) verify original image identifiers and hashes, repeated grids and rows, and arithmetic relationships. We rejected a rental schedule that repeated photo25-84 under a different filename. We also excluded a receipt that shared two numeric rows with photo27-127. The final set has no matching image names or hashes among 5,210 earlier images and no matching normalized grids among 5,169 earlier references. For references with explicit header and label counts we also ruled out identical and proportionally scaled target sequences.

We compared all 190 orders using the verified test and validation files and the ground-truth columns of four training files. The [comparison](../photos28/test_photos28.py) sorts item names after uppercasing and retaining only English letters and digits. Maximum similarity involving a new order was 0.18182 for lists and 0.53333 for concatenated names, below cutoffs of 0.50 and 0.84. The optional command below verifies all six full downloads.

## Rebuild locally

Use a fresh output directory and keep source files, generated crops, and the Python environment outside version control. The manifest tests need only Python. To rebuild with Python 3.13 and macOS `sips` 316, extract `english_all-line` and `chinese_all-line` from [TabRecSet v9](https://ndownloader.figshare.com/files/40332520) into `dist/TabRecSet (CurveTabSet)/image/`. Put the [CORD v2 validation file](https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/7f0115a4b758a71d6473b8d085751692da2fef98/data/validation-00000-of-00001-cc3c5779fe22e8ca.parquet) in the same folder. Run from the repository root.

```sh
base=dist/benchmarks/accuracy-216
suite=Tests/PublicFilings/photos39
out="$base/datasets/photos-test"
sources='dist/TabRecSet (CurveTabSet)/image'
python3.13 -IBS "$suite/test_photos39.py"
python3.13 -m venv "$base/photo-env"
python="$base/photo-env/bin/python"
"$python" -m pip install pyarrow==27.0.0 numpy==2.5.5
"$python" -IB "$suite/rebuild.py" photos-test --sources "$sources" --work "$out"
(cd "$out" && shasum -a 256 -c LOCK.sha256)
```

The [builder](rebuild.py) reuses the [receipt extractor](../photos27/rebuild.py) and [image checks](../photo_source.py). Crops give x, y, width, and height in pixels from the top left. Other renderer versions can change PNG bytes.

To repeat the full-order comparison, add the five other CORD files from [collection 27](../photos27/README.md#rebuild-offline), [collection 28](../photos28/README.md#rebuild-locally), and [collection 29](../photos29/README.md#rebuild-locally) to the same folder.

```sh
"$python" -IB "$suite/test_photos39.py" --cord "$sources"
```

## Credits and changes

- [TabRecSet](https://doi.org/10.6084/m9.figshare.20647788.v9), Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu (2023). We corrected and normalized cell text, line breaks, symbols, and merged cells. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors' license](https://github.com/MaxKinny/TabRecSet#license)
- [CORD](https://github.com/clovaai/cord), Seunghyun Park, Seung Shin, Bado Lee, Junyeop Lee, Jaeheung Surh, Minjoon Seo, and Hwalsuk Lee (2019). We adapted NAVER CLOVA's [v2 data](https://huggingface.co/datasets/naver-clova-ix/cord-v2) into receipt grids and corrected the transcriptions against the photos. Adapted annotations are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
