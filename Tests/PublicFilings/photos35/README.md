# Public camera photos, collection 35

The [test manifest](photos.json) contains **20 new photographs with 298 numeric targets**. We followed the [sampling plan](selection.md) without running OCR or viewing LocalTable results. The originals are new to this benchmark. Both public archives appeared in previous collections.

| Cases | Layout | Photos | Numeric targets |
| --- | --- | ---: | ---: |
| 001–005 | TabRecSet, two numeric columns | 5 | 26 |
| 006–009 | TabRecSet, wider numeric sections | 4 | 48 |
| 010–012 | TabRecSet, wider sections with negatives or percentages | 3 | 26 |
| 013–016 | TabRecSet, labeled tables | 4 | 177 |
| 017–020 | CORD v2, two summaries and two item lists | 4 | 21 |

Report tables (277 targets) and receipts (21) separately. Include photo counts alongside cell counts. Case 016 alone contributes 79 targets. Seven photos show just two rows and 17 have no complete header. Two photos contain all five negative numbers and one contains both explicit percentages. This small, deliberately mixed sample offers limited evidence about whole pages, unfamiliar publishers, and the prevalence of each layout. Pretrained models may have seen the source archives.

## Selection and reference conventions

We screened [TabRecSet v9](https://github.com/MaxKinny/TabRecSet) annotations and inspected original paper photos in hash order within each group. We excluded generated border variants, apparent screens, personal records, handwritten answers, and unresolved values. We judged the capture method visually and kept shadows, fading, and perspective. Cases 001–012 show numeric regions from the Chinese folder. Cases 013–016 use the English folder, which also includes Indonesian labels.

For [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2), we took rows 2, 4, 6, and 8 of the test file in ascending zero-based order. We preferred item lists within a receipt and selected the first longest run with a consistent layout, three or more consecutive single-line rows, and at least four targets. We omitted identifying details and obscured prices.

- Anchor merged content at the top left. Preserve blanks in 007, 009, and 011, including two completely blank rows in 009. Ignore partial text outside the grid
- Use `headerRows` and `labelColumns` to exclude headings and leading labels from the [numeric score](../independent.py). The rates in the mortgage headings of 014 do not rescale the printed payments
- In 015 retain the first 27 menu prices above the masked section. In 016 exclude three header rows and the row labels. The footnoted `1000*` remains text
- Count quantities and amounts in 018 and 019 even though the quantity columns differ. Keep the printed zero for rounding in 020

## Reference checks

One agent checked all source grids, then transcribed the final numeric values separately in reading order. Another agent independently read 13 retained cases with 219 targets. These comprised a six-case sample (013, 002, 019, 010, 005, and 003) and seven additional checks (004, 008, 009, 011, 015, 016, and 018). Both readings agreed on the retained values. No independent human review took place.

- We dropped two candidate tables with unresolved digits in truck capacities and shutter prices. We also dropped a variant of a previously used heights exercise
- In 008 both readers saw 108 where the source annotation had 198. The printed measurements agree with 40 × 2.7 = 108
- In 011 both readers judged a faint speck to the left of the student count 12 to be a stain. The source annotation had a negative sign
- In 018 the first price on the wrinkled receipt reads 82,000. The other prices of 61,000 and 51,000 bring the sum to the subtotal of 194,000 printed outside the crop

The [tests](test_photos35.py) verify printed relationships, including the 832,000 trial balance totals and 12 rounded mortgage payments. They compare 1,328 earlier photo and textbook grids, reject reused photo IDs, filenames, original hashes, crop hashes, and numeric sequences, and check other archived textbook, filing, scan, bank, and history hashes. We reject overlaps covering at least two rows and 65% of the smaller set of distinct rows containing two or more numbers. For equal-length sequences of at least ten targets, we also reject 80% or greater positional agreement.

During preparation we checked 4,730 earlier image names and 4,736 known PNG hashes against the local archive, compared numeric rows and sequences, and reviewed similar cases. Layouts and common values can recur.

We compared full orders, including items outside each crop. We sorted item names after uppercasing and retaining only English letters and digits. Across 174 distinct orders, the largest `SequenceMatcher` ratio involving a new order was 0.33333 on lists and 0.56098 on concatenated names, below cutoffs of 0.50 and 0.84. We used the verified test file and the ground-truth columns of five older files. The optional command below verifies all six full downloads.

## Rebuild locally

Use a fresh output directory and keep source files, generated crops, and the Python environment outside version control. The manifest tests need only Python. To rebuild with Python 3.13 and macOS `sips` 316, extract `english_all-line` and `chinese_all-line` from [TabRecSet v9](https://ndownloader.figshare.com/files/40332520) into `dist/TabRecSet (CurveTabSet)/image/`. Put the [CORD v2 test file](https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/7f0115a4b758a71d6473b8d085751692da2fef98/data/test-00000-of-00001-9c204eb3f4e11791.parquet) in the same folder. Run from the repository root.

```sh
base=dist/benchmarks/accuracy-212
suite=Tests/PublicFilings/photos35
out="$base/datasets/photos-test"
sources='dist/TabRecSet (CurveTabSet)/image'
python3.13 -IBS "$suite/test_photos35.py"
python3.13 -m venv "$base/photo-env"
python="$base/photo-env/bin/python"
"$python" -m pip install pyarrow==27.0.0 numpy==2.5.5
"$python" -IB "$suite/rebuild.py" photos-test --sources "$sources" --work "$out"
(cd "$out" && shasum -a 256 -c LOCK.sha256)
```

The [builder](rebuild.py) reuses the [receipt extractor](../photos27/rebuild.py) and [image checks](../photo_source.py). Crops give x, y, width, and height in pixels from the top left. Other renderer versions can change PNG bytes.

To repeat the full-order comparison, add the five other CORD files from [collection 27](../photos27/README.md#rebuild-offline), [collection 28](../photos28/README.md#rebuild-locally), and [collection 29](../photos29/README.md#rebuild-locally) to the same folder.

```sh
"$python" -IB "$suite/test_photos35.py" --cord "$sources"
```

## Credits and changes

- [TabRecSet](https://doi.org/10.6084/m9.figshare.20647788.v9), Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu (2023). We corrected and normalized cell text, line breaks, symbols, and merged cells. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors' license](https://github.com/MaxKinny/TabRecSet#license)
- [CORD](https://github.com/clovaai/cord), Seunghyun Park, Seung Shin, Bado Lee, Junyeop Lee, Jaeheung Surh, Minjoon Seo, and Hwalsuk Lee (2019). We adapted NAVER CLOVA's [v2 data](https://huggingface.co/datasets/naver-clova-ix/cord-v2) into receipt grids and corrected the transcriptions against the photos. Adapted annotations are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
