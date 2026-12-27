# Public camera photos, collection 34

The [test manifest](photos.json) pins **40 new photographs with 415 numeric targets**. They come from two public archives also used in earlier collections. We selected new originals and checked references without OCR or access to LocalTable results.

| Cases | Layout | Photos | Numeric targets |
| --- | --- | ---: | ---: |
| 001–010 | TabRecSet, two numeric columns | 10 | 44 |
| 011–018 | TabRecSet, wider numeric sections | 8 | 69 |
| 019–024 | TabRecSet, wider sections with negatives or percentages | 6 | 63 |
| 025–032 | TabRecSet, labeled tables | 8 | 188 |
| 033–040 | CORD v2, five summaries and three item lists | 8 | 51 |

Report tables (364 targets) and receipts (51) separately, with image counts alongside cell counts. These crops favor short, ruled tables. Twenty photos have only two rows and 33 lack a full header. Two long tables, 025 and 028, supply 101 targets. Three photos contain all nine negatives, and three contain all six explicit percentages. The [sampling plan](selection.md) gives several layouts a place in this small test. It provides limited evidence about whole pages, the mix of formats users encounter, or unfamiliar publishers. Pretrained models may have seen these public archives.

## Selection and reference conventions

We screened the document annotations from [TabRecSet v9](https://github.com/MaxKinny/TabRecSet) and reviewed candidates within each group in hash order. We used the original paper images, omitting generated border variants, apparent screens, personal records, handwriting in place of printed values, and ambiguous or clipped grids. Capture method is a visual judgment. We retained perspective, shadows, and weak print. Cases 001–024 use numeric regions of the Chinese folder. Cases 025–032 come from the English folder, which also includes Indonesian labels. This test measures numeric extraction.

We reviewed unused [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) orders in the fourth training file by ascending zero-based row. We preferred items, taking the first longest run with a consistent layout, at least three consecutive single-line rows, and at least four targets. Three distinct item lists qualified, so a fifth summary filled the open slot. The final rows were 25, 38, 45, 51, 52, 131, 150, and 166. The images retain fading and source redactions. We skipped cases with obscured amounts.

- Use the top-left cell for merged content. Preserve blanks, including missing answers in 010, 020, and 031. Ignore partial text outside the grid
- `headerRows` and `labelColumns` exclude headings, serial numbers, and leading labels from the [numeric score](../independent.py). Paired rows of measurements both count. In 026 repeated stock counts are printed as shown. In 030 the formulas are text and only their printed results count
- A percentage sign in a heading does not rescale the entries below it. In 032 the entries starting with ≤ are text. Count explicit percentages in 020, 021, and 024 at their printed precision
- Retain the one-rupiah differences between subtotal plus tax and the final total in 034, 035, and 036. Include quantities and line amounts in 038–040. Only a section of the items is visible in 039

## Reference checks

One agent checked all source grids and separately transcribed the final numeric values in reading order. An enlarged view confirmed the three consecutive −6 entries in 022 after one was missed in the second pass. Another agent independently reviewed 12 cases covering 157 retained targets. In 038 the CORD `menu.cnt` fields confirmed that the three leading ones are quantities. In 027 the annotation and one reviewer read a smudged count as 5, while another read 6. Before locking, we ended the crop at the previous section boundary. This removed seven targets, reducing the draft total from 422 to 415. Both reviewers confirmed the 12 remaining amounts in 027. These were agent checks, with no independent human review.

The [tests](test_photos34.py) check printed relationships, including the 56,865 debit and credit totals in 025 and the 20,943.77 subtotal printed outside the service quote in 029. They compare 1,288 earlier photo and textbook grids, reject reused photo IDs, filenames, original hashes, crop hashes, and numeric sequences, and check other archived textbook, filing, and scan hashes. We reject overlaps covering at least two rows and 65% of the smaller set of distinct rows containing two or more numbers. For equal-length sequences of at least ten targets, we also reject 80% or greater positional agreement.

During preparation we checked the local archive of 4,490 earlier image names and all 4,496 known PNG hashes, including collections 32 and 33. We compared numeric sequences and rows, inspected close matches, and removed a variant of an earlier exercise with the same first row and three changed values. Layouts and common prices still recur.

We also compared full orders, including items outside the crop. We sorted item names after uppercasing and retaining only English letters and digits. Across 170 distinct orders, the largest `SequenceMatcher` ratio involving a new order was 0.08 on lists and 0.57143 on concatenated names, below cutoffs of 0.50 and 0.84. We used the verified fourth file and the ground-truth columns of five older files. The optional command below verifies all six full downloads.

## Rebuild locally

Use a fresh output directory and keep source files, generated crops, and the Python environment outside version control. The manifest tests need only Python. To rebuild with Python 3.13 and macOS `sips` 316, extract `english_all-line` and `chinese_all-line` from [TabRecSet v9](https://ndownloader.figshare.com/files/40332520) into `dist/TabRecSet (CurveTabSet)/image/`. Put the [fourth CORD training file](https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/7f0115a4b758a71d6473b8d085751692da2fef98/data/train-00003-of-00004-2d0cd200555ed7fd.parquet) in the same folder. Run from the repository root.

```sh
base=dist/benchmarks/accuracy-211
suite=Tests/PublicFilings/photos34
out="$base/datasets/photos-test"
sources='dist/TabRecSet (CurveTabSet)/image'
python3.13 -IBS "$suite/test_photos34.py"
python3.13 -m venv "$base/photo-env"
python="$base/photo-env/bin/python"
"$python" -m pip install pyarrow==27.0.0 numpy==2.5.5
"$python" -IB "$suite/rebuild.py" photos-test --sources "$sources" --work "$out"
(cd "$out" && shasum -a 256 -c LOCK.sha256)
```

The [builder](rebuild.py) reuses the [receipt extractor](../photos27/rebuild.py) and [image checks](../photo_source.py). Crops give x, y, width, and height in pixels from the top left. Other renderer versions can change PNG bytes.

To repeat the full-order comparison, add the five earlier CORD files from [collection 27](../photos27/README.md#rebuild-offline) and [collection 28](../photos28/README.md#rebuild-locally) to the same folder.

```sh
"$python" -IB "$suite/test_photos34.py" --cord "$sources"
```

## Credits and changes

- [TabRecSet](https://doi.org/10.6084/m9.figshare.20647788.v9), Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu (2023). We corrected and normalized cell text, line breaks, symbols, and merged cells. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors' license](https://github.com/MaxKinny/TabRecSet#license)
- [CORD](https://github.com/clovaai/cord), Seunghyun Park, Seung Shin, Bado Lee, Junyeop Lee, Jaeheung Surh, Minjoon Seo, and Hwalsuk Lee (2019). We adapted NAVER CLOVA's [v2 data](https://huggingface.co/datasets/naver-clova-ix/cord-v2) into receipt grids and corrected the transcriptions against the photos. Adapted annotations are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
